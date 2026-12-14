"""
=============================================================================
SERVEUR WEB UNIFIE AVEC API D'EXTRACTION OCR, RECHARGEMENT DYNAMIQUE,
INSERTION ET SUPPRESSION EN BASE DE DONNEES SQL SERVER
Assurever x MyBakup
=============================================================================
Sert l'interface Angular sur http://localhost:4200/ (et http://127.0.0.1:4200/)
et fournit les endpoints API :
- GET    /api/documents        : Scanne et retourne tous les documents (avec scores)
- GET    /api/scores           : Tableau recapitulatif des scores de confiance
- POST   /api/upload           : Receptionne un nouveau PDF/DOCX, l'extrait,
                                 l'enregistre sur disque ET l'insere en base SQL Server
- DELETE /api/documents        : Supprime un contrat (base SQL Server + disque)
- POST   /api/documents/delete : Supprime un contrat (base SQL Server + disque)
Compatible Python 3.14+ (sans cgi obsolete)
"""

import os
import sys
import json
import re
import shutil
from http.server import SimpleHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(WORKSPACE_DIR, "assurance-ocr-web", "dist", "assurance-ocr-web", "browser")

# --- Configuration SQL Server ---
SERVER_NAME = r"MOH\MSSQLSERVER01"
SQL_USER = "sa"
SQL_PWD = "123456"
DB_NAME = "Assurever_OCR_DB"

sys.path.insert(0, WORKSPACE_DIR)

# --- Chargement de l'extracteur OCR ---
try:
    from ocr_extractor_model import DocumentOCRExtractor
    extractor = DocumentOCRExtractor()
    print("[OK] Modele OCR charge.")
except Exception as e:
    extractor = None
    print(f"[Avertissement] Impossible d'importer DocumentOCRExtractor : {e}")

# --- Chargement du connecteur SQL ---
try:
    import pyodbc
    SQL_AVAILABLE = True
    print("[OK] pyodbc disponible - insertion et suppression SQL Server activees.")
except ImportError:
    SQL_AVAILABLE = False
    print("[Avertissement] pyodbc non installe - gestion SQL Server desactivee.")


# =============================================================================
# CONNEXION SQL SERVER & INITIALISATION AUTOMATIQUE
# =============================================================================
def get_db_connection(database=None):
    """Retourne une connexion a SQL Server (sa:123456 ou Windows Auth, avec plusieurs pilotes ODBC)."""
    if not SQL_AVAILABLE:
        return None
    db_target = database if database else DB_NAME
    drivers = ["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"]

    for drv in drivers:
        # Essai 1: Mot de passe sa
        try:
            extra = ";TrustServerCertificate=yes" if "18" in drv else ""
            conn_str = f"DRIVER={{{drv}}};SERVER={SERVER_NAME};DATABASE={db_target};UID={SQL_USER};PWD={SQL_PWD}{extra};"
            return pyodbc.connect(conn_str, timeout=4)
        except Exception:
            pass

        # Essai 2: Windows Authentication (Trusted_Connection)
        try:
            extra = ";TrustServerCertificate=yes" if "18" in drv else ""
            conn_str = f"DRIVER={{{drv}}};SERVER={SERVER_NAME};DATABASE={db_target};Trusted_Connection=yes{extra};"
            return pyodbc.connect(conn_str, timeout=4)
        except Exception:
            pass

    return None


def ensure_db_and_tables_exist():
    """Garantit que la base Assurever_OCR_DB et ses 5 tables existent."""
    if not SQL_AVAILABLE:
        return False

    # 1. Verification / creation de la base de donnees master
    try:
        conn_master = get_db_connection("master")
        if conn_master:
            conn_master.autocommit = True
            cursor = conn_master.cursor()
            cursor.execute(f"IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = '{DB_NAME}') CREATE DATABASE [{DB_NAME}];")
            conn_master.close()
            print(f"[SQL] Base de donnees [{DB_NAME}] verifiee / creee.")
    except Exception as e:
        print(f"[SQL MASTER] {e}")

    # 2. Verification / creation des tables dans Assurever_OCR_DB
    conn = get_db_connection()
    if not conn:
        print("[SQL] Impossible d'etablir la connexion pour l'initialisation des tables.")
        return False

    try:
        cursor = conn.cursor()
        cursor.execute("""
        IF OBJECT_ID('dbo.Documents_Fichiers', 'U') IS NULL
        BEGIN
            CREATE TABLE dbo.Documents_Fichiers (
                id_document INT IDENTITY(1,1) PRIMARY KEY,
                nom_fichier NVARCHAR(255) NOT NULL,
                numero_doc NVARCHAR(50),
                type_fichier NVARCHAR(20),
                score_confiance DECIMAL(5,2),
                qualite_ocr NVARCHAR(50),
                titre_document NVARCHAR(500),
                cas_teste NVARCHAR(MAX),
                resultat_attendu NVARCHAR(MAX),
                objet_email NVARCHAR(500),
                taille_fichier_octets BIGINT,
                fichier_binaire VARBINARY(MAX),
                date_import DATETIME DEFAULT GETDATE()
            );
        END

        IF OBJECT_ID('dbo.Contrats_Assurance', 'U') IS NULL
        BEGIN
            CREATE TABLE dbo.Contrats_Assurance (
                id_contrat INT IDENTITY(1,1) PRIMARY KEY,
                id_document INT NOT NULL FOREIGN KEY REFERENCES dbo.Documents_Fichiers(id_document) ON DELETE CASCADE,
                reference_contrat NVARCHAR(100),
                reference_dossier NVARCHAR(100),
                partenaire NVARCHAR(100),
                date_souscription NVARCHAR(50),
                produit_assurance NVARCHAR(200),
                statut_contrat NVARCHAR(100),
                formule NVARCHAR(100),
                debut_couverture NVARCHAR(50),
                fin_couverture NVARCHAR(50),
                anciennes_dates_couverture NVARCHAR(100),
                nouvelles_dates_couverture NVARCHAR(100),
                date_modification NVARCHAR(50),
                date_annulation NVARCHAR(50),
                motif_annulation NVARCHAR(500),
                date_retractation NVARCHAR(50),
                code_activation_concerne NVARCHAR(100),
                date_envoi_code NVARCHAR(50),
                expiration_code NVARCHAR(50),
                type_demande NVARCHAR(200),
                duree_maximale_par_voyage NVARCHAR(100),
                identifiant_notification NVARCHAR(100),
                numero_envoi NVARCHAR(50),
                nombre_beneficiaires INT DEFAULT 1
            );
        END

        IF OBJECT_ID('dbo.Voyageurs_Beneficiaires', 'U') IS NULL
        BEGIN
            CREATE TABLE dbo.Voyageurs_Beneficiaires (
                id_voyageur INT IDENTITY(1,1) PRIMARY KEY,
                id_contrat INT NOT NULL FOREIGN KEY REFERENCES dbo.Contrats_Assurance(id_contrat) ON DELETE CASCADE,
                id_document INT NOT NULL FOREIGN KEY REFERENCES dbo.Documents_Fichiers(id_document),
                identifiant_beneficiaire NVARCHAR(100),
                role_voyageur NVARCHAR(100),
                civilite NVARCHAR(20),
                nom NVARCHAR(100),
                prenom NVARCHAR(100),
                nom_complet NVARCHAR(200),
                date_naissance NVARCHAR(50),
                email NVARCHAR(255),
                statut_email NVARCHAR(50),
                telephone NVARCHAR(50),
                pays_residence NVARCHAR(100),
                langue_preferee NVARCHAR(50)
            );
        END

        IF OBJECT_ID('dbo.Voyages', 'U') IS NULL
        BEGIN
            CREATE TABLE dbo.Voyages (
                id_voyage INT IDENTITY(1,1) PRIMARY KEY,
                id_contrat INT NOT NULL FOREIGN KEY REFERENCES dbo.Contrats_Assurance(id_contrat) ON DELETE CASCADE,
                destination NVARCHAR(255),
                ville_arrivee NVARCHAR(100),
                date_depart NVARCHAR(50),
                date_retour NVARCHAR(50),
                nombre_voyageurs INT DEFAULT 1,
                agence_distributrice NVARCHAR(255),
                reference_reservation NVARCHAR(100)
            );
        END

        IF OBJECT_ID('dbo.Services_MyBakup', 'U') IS NULL
        BEGIN
            CREATE TABLE dbo.Services_MyBakup (
                id_service INT IDENTITY(1,1) PRIMARY KEY,
                id_contrat INT NOT NULL FOREIGN KEY REFERENCES dbo.Contrats_Assurance(id_contrat) ON DELETE CASCADE,
                acces_inclus NVARCHAR(100),
                frais_acces NVARCHAR(50),
                paiement_consultations NVARCHAR(255),
                activation_automatique NVARCHAR(100),
                invitation_voyageur NVARCHAR(100)
            );
        END
        """)
        conn.commit()
        conn.close()
        print("[SQL] Toutes les tables relationnelles sont verifiees et pretes.")
        return True
    except Exception as e:
        print(f"[SQL INIT TABLES ERREUR] {e}")
        try:
            conn.close()
        except Exception:
            pass
        return False


# =============================================================================
# INSERTION / MISE A JOUR D'UN DOCUMENT EN BASE (OCR & WEB FORM)
# =============================================================================
def insert_document_to_db(data, file_path=None):
    """
    Insere ou met a jour un document extrait dans les 5 tables SQL Server :
    Documents_Fichiers, Contrats_Assurance, Voyageurs_Beneficiaires,
    Voyages, Services_MyBakup.
    Gere aussi bien les cles du modele OCR (francais accentue) que de l'interface Angular (camelCase).
    """
    conn = get_db_connection()
    if not conn:
        print("[SQL] Pas de connexion disponible - insertion ignoree.")
        return None

    try:
        cursor = conn.cursor()

        # Donnees du fichier
        fname = data.get("filename") or (os.path.basename(file_path) if file_path else f"Document_{data.get('id', '01')}.docx")

        bin_data = b""
        file_size = 0
        real_path = file_path
        if not real_path or not os.path.exists(real_path):
            test_paths = [
                os.path.join(WORKSPACE_DIR, "document", fname),
                os.path.join(WORKSPACE_DIR, fname)
            ]
            for tp in test_paths:
                if os.path.exists(tp):
                    real_path = tp
                    break
        if real_path and os.path.exists(real_path):
            try:
                with open(real_path, "rb") as bf:
                    bin_data = bf.read()
                file_size = len(bin_data)
            except Exception:
                pass

        ext = os.path.splitext(fname)[1].lower()
        m_num = re.search(r'Doc_?(\d+)', fname, re.I)
        doc_num = f"Doc {m_num.group(1)}" if m_num else (f"Doc {data.get('id')}" if data.get("id") else "Upload")

        sc = float(data.get("confidence_score") or data.get("confidenceScore") or 100.0)
        qualite = "EXCELLENT" if sc >= 98.0 else ("BON" if sc >= 85.0 else "ATTENTION")

        titre = data.get("docTitle") or data.get("doc_title") or fname
        cas_teste = data.get("caseTested") or data.get("case_tested") or ""
        res_attendu = data.get("expectedResult") or data.get("expected_result") or ""
        obj_email = data.get("emailSubject") or data.get("email_obj") or ""

        # Contrat
        c = data.get("contract") or {}
        ref_contrat = c.get("referenceContrat") or c.get("Référence contrat") or c.get("Reference contrat") or f"ASV-2026-0015{data.get('id', '01')}"
        ref_dossier = c.get("referenceDossier") or c.get("Référence dossier") or c.get("Reference dossier") or ""
        partenaire = c.get("partenaire") or c.get("Partenaire") or "ASSUREVER"
        date_sous = c.get("dateSouscription") or c.get("Date de souscription") or c.get("Date d'émission") or c.get("Date d’émission") or ""
        produit = c.get("produitAssurance") or c.get("Produit d'assurance") or c.get("Produit d’assurance") or "Assurance Voyage Multirisque"
        statut = c.get("statutContrat") or c.get("Statut du contrat") or "Actif"
        formule = c.get("formule") or c.get("Formule") or "Standard"
        debut_couv = c.get("debutCouverture") or c.get("Début de couverture") or c.get("Debut de couverture") or ""
        fin_couv = c.get("finCouverture") or c.get("Fin de couverture") or ""
        anc_dates = c.get("anciennesDatesCouverture") or c.get("Anciennes dates de couverture") or ""
        nouv_dates = c.get("nouvellesDatesCouverture") or c.get("Nouvelles dates de couverture") or ""
        date_mod = c.get("dateModification") or c.get("Date de la modification") or ""
        date_ann = c.get("dateAnnulation") or c.get("Date d'annulation") or c.get("Date d’annulation") or ""
        motif_ann = c.get("motifAnnulation") or c.get("Motif d'annulation") or c.get("Motif d’annulation") or ""
        date_ret = c.get("dateRetractation") or c.get("Date de rétractation") or c.get("Date de retractation") or ""
        code_act = c.get("codeActivationConcerne") or c.get("Code d'activation concerné") or c.get("Code d’activation concerné") or ""
        date_code = c.get("dateEnvoiCode") or c.get("Date d'envoi du code") or c.get("Date d’envoi du code") or ""
        exp_code = c.get("expirationCode") or c.get("Expiration du code") or ""
        type_dem = c.get("typeDemande") or c.get("Type de demande") or ""
        duree_max = c.get("dureeMaximaleParVoyage") or c.get("Durée maximale par voyage") or c.get("Duree maximale par voyage") or ""
        notif_id = c.get("identifiantNotification") or c.get("Identifiant de notification") or ""
        num_envoi = c.get("numeroEnvoi") or c.get("Numéro d'envoi") or c.get("Numero d'envoi") or ""

        # Voyageurs
        t_list = data.get("travelers") or []
        nb_benef_raw = str(c.get("nombreBeneficiaires") or c.get("Nombre de bénéficiaires") or len(t_list) or 1)
        m_nb = re.search(r"\d+", nb_benef_raw)
        nb_benef = int(m_nb.group()) if m_nb else (len(t_list) or 1)

        # Verification si le document existe deja
        cursor.execute("SELECT id_document FROM dbo.Documents_Fichiers WHERE nom_fichier = ?", (fname,))
        existing = cursor.fetchone()

        if existing:
            id_doc = existing[0]
            print(f"[SQL] Document #{id_doc} ({fname}) deja present -> Mise a jour des 5 tables...")
            cursor.execute("""
                UPDATE dbo.Documents_Fichiers 
                SET score_confiance=?, qualite_ocr=?, titre_document=?, cas_teste=?, 
                    resultat_attendu=?, objet_email=?, date_import=GETDATE()
                WHERE id_document=?
            """, (sc, qualite, titre, cas_teste, res_attendu, obj_email, id_doc))

            # Supprimer les anciens enregistrements enfants pour reinserer proprement
            cursor.execute("SELECT id_contrat FROM dbo.Contrats_Assurance WHERE id_document=?", (id_doc,))
            for cr in cursor.fetchall():
                cid = cr[0]
                cursor.execute("DELETE FROM dbo.Services_MyBakup WHERE id_contrat=?", (cid,))
                cursor.execute("DELETE FROM dbo.Voyages WHERE id_contrat=?", (cid,))
                cursor.execute("DELETE FROM dbo.Voyageurs_Beneficiaires WHERE id_contrat=?", (cid,))
                cursor.execute("DELETE FROM dbo.Contrats_Assurance WHERE id_contrat=?", (cid,))
            cursor.execute("DELETE FROM dbo.Voyageurs_Beneficiaires WHERE id_document=?", (id_doc,))
        else:
            cursor.execute("""
                INSERT INTO dbo.Documents_Fichiers
                (nom_fichier, numero_doc, type_fichier, score_confiance, qualite_ocr,
                 titre_document, cas_teste, resultat_attendu, objet_email,
                 taille_fichier_octets, fichier_binaire)
                OUTPUT INSERTED.id_document
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                fname, doc_num, ext.replace(".", "").upper(), sc, qualite,
                titre, cas_teste, res_attendu, obj_email,
                file_size, pyodbc.Binary(bin_data)
            ))
            id_doc = cursor.fetchone()[0]
            print(f"[SQL] Nouveau document cree : id_document={id_doc} | {fname}")

        # Insertion Contrats_Assurance
        cursor.execute("""
            INSERT INTO dbo.Contrats_Assurance
            (id_document, reference_contrat, reference_dossier, partenaire,
             date_souscription, produit_assurance, statut_contrat, formule,
             debut_couverture, fin_couverture, anciennes_dates_couverture,
             nouvelles_dates_couverture, date_modification, date_annulation,
             motif_annulation, date_retractation, code_activation_concerne,
             date_envoi_code, expiration_code, type_demande,
             duree_maximale_par_voyage, identifiant_notification,
             numero_envoi, nombre_beneficiaires)
            OUTPUT INSERTED.id_contrat
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            id_doc, ref_contrat, ref_dossier, partenaire, date_sous, produit, statut,
            formule, debut_couv, fin_couv, anc_dates, nouv_dates, date_mod, date_ann,
            motif_ann, date_ret, code_act, date_code, exp_code, type_dem, duree_max,
            notif_id, num_envoi, nb_benef
        ))
        id_contrat = cursor.fetchone()[0]

        # Insertion Voyageurs_Beneficiaires
        ref_c = ref_contrat or "REF"
        for t_idx, t in enumerate(t_list):
            civilite = t.get("civilite") or t.get("Civilité") or t.get("Civilite") or "Madame"
            nom = t.get("nom") or t.get("Nom") or ""
            prenom = t.get("prenom") or t.get("Prénom") or t.get("Prenom") or ""
            date_naiss = t.get("dateNaissance") or t.get("Date de naissance") or ""
            email = t.get("email") or t.get("E-mail") or t.get("Email") or ""
            telephone = t.get("telephone") or t.get("Téléphone") or t.get("Telephone") or ""
            pays = t.get("paysResidence") or t.get("Pays de résidence") or t.get("Pays de residence") or "France"
            langue = t.get("languePreferee") or t.get("Langue préférée") or t.get("Langue preferee") or "Français"

            stat_email = "Valide"
            if not email or "[non" in email.lower():
                stat_email = "Manquant"
            elif "@@" in email or " " in email:
                stat_email = "Format errone"
            elif "+" in email:
                stat_email = "Alias avec +"

            role = t.get("role") or t.get("Rôle") or t.get("Role") or ("Souscripteur principal" if t_idx == 0 else f"Bénéficiaire {t_idx+1}")
            suffix = ref_c[-6:] if len(ref_c) >= 6 else ref_c
            benef_id = t.get("identifiantBeneficiaire") or t.get("Identifiant bénéficiaire") or t.get("Identifiant beneficiaire") or f"BEN-{suffix}-{t_idx+1}"
            nom_c = f"{civilite} {prenom} {nom}".strip()

            cursor.execute("""
                INSERT INTO dbo.Voyageurs_Beneficiaires
                (id_contrat, id_document, identifiant_beneficiaire, role_voyageur,
                 civilite, nom, prenom, nom_complet, date_naissance,
                 email, statut_email, telephone, pays_residence, langue_preferee)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                id_contrat, id_doc, benef_id, role,
                civilite, nom, prenom, nom_c, date_naiss,
                email, stat_email, telephone, pays, langue
            ))

        # Insertion Voyages
        trip = data.get("trip") or {}
        dest = trip.get("destination") or trip.get("Destination") or ""
        ville_arr = trip.get("villeArrivee") or trip.get("Ville d'arrivée") or trip.get("Ville d’arrivée") or ""
        date_dep = trip.get("dateDepart") or trip.get("Date de départ") or trip.get("Date de depart") or ""
        date_ret_tr = trip.get("dateRetour") or trip.get("Date de retour") or ""
        agence = trip.get("agenceDistributrice") or trip.get("Agence distributrice") or ""
        ref_resa = trip.get("referenceReservation") or trip.get("Référence réservation") or trip.get("Reference reservation") or ""

        nb_voy_raw = str(trip.get("nombreVoyageurs") or trip.get("Nombre de voyageurs assurés") or len(t_list) or 1)
        m_voy = re.search(r"\d+", nb_voy_raw)
        nb_voy = int(m_voy.group()) if m_voy else (len(t_list) or 1)

        cursor.execute("""
            INSERT INTO dbo.Voyages
            (id_contrat, destination, ville_arrivee, date_depart, date_retour,
             nombre_voyageurs, agence_distributrice, reference_reservation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            id_contrat, dest, ville_arr, date_dep, date_ret_tr, nb_voy, agence, ref_resa
        ))

        # Insertion Services_MyBakup
        sb = data.get("mybakup") or {}
        acces = sb.get("accesInclus") or sb.get("Accès MyBakup inclus") or sb.get("Acces MyBakup inclus") or "Oui"
        frais = sb.get("fraisAcces") or sb.get("Frais d'accès MyBakup pour le voyageur") or sb.get("Frais d’accès MyBakup pour le voyageur") or "0 €"
        paiement = sb.get("paiementConsultations") or sb.get("Paiement des consultations") or "Selon les conditions contractuelles"
        activation = sb.get("activationAutomatique") or sb.get("Activation automatique autorisée") or sb.get("Activation automatique autorisee") or "Oui"
        invitation = sb.get("invitationVoyageur") or sb.get("Invitation au voyageur") or "Oui"

        cursor.execute("""
            INSERT INTO dbo.Services_MyBakup
            (id_contrat, acces_inclus, frais_acces, paiement_consultations,
             activation_automatique, invitation_voyageur)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            id_contrat, acces, frais, paiement, activation, invitation
        ))

        conn.commit()
        print(f"[SQL SUCCES] Enregistrement termine pour '{fname}' (id_doc={id_doc}, id_contrat={id_contrat})")
        return id_doc

    except Exception as e:
        print(f"[SQL ERREUR] Insertion/Mise a jour echouee pour {data.get('filename', '?')} : {e}")
        try:
            conn.rollback()
        except Exception:
            pass
        return None
    finally:
        try:
            conn.close()
        except Exception:
            pass


# =============================================================================
# SUPPRESSION D'UN DOCUMENT (BASE SQL SERVER + DISQUE)
# =============================================================================
def delete_document(filename=None, doc_id=None, ref_contrat=None):
    """
    Supprime un contrat et ses donnees associees :
    1. Dans toutes les tables de SQL Server (Assurever_OCR_DB).
    2. Sur le disque (deplace dans .trash/ pour ne plus le scanner).
    """
    db_deleted = False
    file_deleted = False
    details = []

    # 1. Suppression dans SQL Server
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            target_doc_id = None
            target_contrat_ids = []

            # Recherche par filename
            if filename:
                cursor.execute("SELECT id_document FROM dbo.Documents_Fichiers WHERE nom_fichier = ?", (filename,))
                rows = cursor.fetchall()
                if rows:
                    target_doc_id = rows[0][0]

            # Recherche par reference_contrat
            if not target_doc_id and ref_contrat:
                cursor.execute("SELECT id_document, id_contrat FROM dbo.Contrats_Assurance WHERE reference_contrat = ?", (ref_contrat,))
                rows = cursor.fetchall()
                if rows:
                    target_doc_id = rows[0][0]
                    target_contrat_ids.append(rows[0][1])

            # Recherche par doc_id (ex: '01', '14')
            if not target_doc_id and doc_id:
                cursor.execute("""
                    SELECT id_document FROM dbo.Documents_Fichiers 
                    WHERE id_document = ? OR numero_doc = ? OR numero_doc = ?
                """, (int(doc_id) if str(doc_id).isdigit() else -1, str(doc_id), f"Doc {doc_id}"))
                rows = cursor.fetchall()
                if rows:
                    target_doc_id = rows[0][0]

            # Si le nom de fichier n'a pas ete passe, le retrouver depuis la base
            if target_doc_id and not filename:
                cursor.execute("SELECT nom_fichier FROM dbo.Documents_Fichiers WHERE id_document = ?", (target_doc_id,))
                fn_row = cursor.fetchone()
                if fn_row and fn_row[0]:
                    filename = fn_row[0]

            if target_doc_id:
                # Recuperer tous les id_contrat relies a ce document
                cursor.execute("SELECT id_contrat FROM dbo.Contrats_Assurance WHERE id_document = ?", (target_doc_id,))
                for r in cursor.fetchall():
                    if r[0] not in target_contrat_ids:
                        target_contrat_ids.append(r[0])

                # Suppression propre dans l'ordre pour respecter toutes les contraintes FK
                for cid in target_contrat_ids:
                    cursor.execute("DELETE FROM dbo.Services_MyBakup WHERE id_contrat = ?", (cid,))
                    cursor.execute("DELETE FROM dbo.Voyages WHERE id_contrat = ?", (cid,))
                    cursor.execute("DELETE FROM dbo.Voyageurs_Beneficiaires WHERE id_contrat = ?", (cid,))
                    cursor.execute("DELETE FROM dbo.Contrats_Assurance WHERE id_contrat = ?", (cid,))

                cursor.execute("DELETE FROM dbo.Voyageurs_Beneficiaires WHERE id_document = ?", (target_doc_id,))
                cursor.execute("DELETE FROM dbo.Documents_Fichiers WHERE id_document = ?", (target_doc_id,))

                conn.commit()
                db_deleted = True
                details.append(f"SQL Server : document #{target_doc_id} supprimé.")
                print(f"[SQL DELETE] Document id={target_doc_id} supprimé avec succès de la base.")
            else:
                details.append("SQL Server : document introuvable dans la base.")
        except Exception as e:
            try:
                conn.rollback()
            except Exception:
                pass
            print(f"[SQL DELETE ERREUR] {e}")
            details.append(f"Erreur SQL : {e}")
        finally:
            try:
                conn.close()
            except Exception:
                pass
    else:
        details.append("SQL Server : serveur non connecté.")

    # 2. Suppression ou archivage du fichier sur disque
    if filename or doc_id:
        trash_dir = os.path.join(WORKSPACE_DIR, ".trash")
        os.makedirs(trash_dir, exist_ok=True)

        for root, dirs, files in os.walk(WORKSPACE_DIR):
            if "node_modules" in root or ".git" in root or "dist" in root or "assurance-ocr-web" in root or ".trash" in root:
                continue
            for f in files:
                if f.lower() == filename.lower() or (doc_id and (f"Doc_{doc_id}" in f or f"Doc_{str(doc_id).zfill(2)}" in f)):
                    src_file = os.path.join(root, f)
                    try:
                        dest_file = os.path.join(trash_dir, f)
                        if os.path.exists(dest_file):
                            os.remove(dest_file)
                        shutil.move(src_file, dest_file)
                        file_deleted = True
                        details.append(f"Fichier déplacé vers .trash : {f}")
                        print(f"[FILE DELETE] Déplacé vers corbeille : {src_file} -> {dest_file}")
                    except Exception as fe:
                        print(f"[FILE DELETE ERREUR] {fe}")
                        try:
                            os.remove(src_file)
                            file_deleted = True
                            details.append(f"Fichier supprimé : {f}")
                        except Exception as fe2:
                            details.append(f"Erreur fichier : {fe2}")

    # Invalidation du cache memoire
    for p in list(_DOCUMENT_CACHE.keys()):
        if (filename and os.path.basename(p).lower() == filename.lower()) or (doc_id and (f"Doc_{doc_id}" in p or f"Doc_{str(doc_id).zfill(2)}" in p)):
            _DOCUMENT_CACHE.pop(p, None)

    return {
        "success": db_deleted or file_deleted,
        "db_deleted": db_deleted,
        "file_deleted": file_deleted,
        "message": " | ".join(details)
    }


# =============================================================================
# PARSER MULTIPART (sans cgi, Python 3.14 compatible)
# =============================================================================
def parse_multipart_data(body_bytes, boundary_str):
    """Parse un corps de requete HTTP multipart/form-data."""
    boundary = boundary_str.encode("latin1")
    delimiter = b"--" + boundary
    parts = body_bytes.split(delimiter)
    uploaded_files = []

    for part in parts:
        if not part or part.strip() == b"--" or part.strip() == b"":
            continue
        if b"\r\n\r\n" in part:
            raw_headers, raw_content = part.split(b"\r\n\r\n", 1)
        elif b"\n\n" in part:
            raw_headers, raw_content = part.split(b"\n\n", 1)
        else:
            continue

        if raw_content.endswith(b"\r\n"):
            raw_content = raw_content[:-2]
        elif raw_content.endswith(b"\n"):
            raw_content = raw_content[:-1]

        header_text = raw_headers.decode("latin1", errors="replace")
        m_fn = re.search(r'filename=["\'"]?([^"\';\r\n]+)["\'"]?', header_text)
        if m_fn:
            filename = os.path.basename(m_fn.group(1).strip())
            m_field = re.search(r'name=["\'"]?([^"\';\r\n]+)["\'"]?', header_text)
            field_name = m_field.group(1).strip() if m_field else "file"
            uploaded_files.append({
                "field": field_name,
                "filename": filename,
                "content": raw_content
            })
    return uploaded_files


# =============================================================================
# CACHE & SCAN DES DOCUMENTS POUR L'API
# =============================================================================
_DOCUMENT_CACHE = {}

def scan_all_documents():
    """Scanne tous les documents du workspace avec mise en cache mtime/taille ultra-rapide."""
    if not extractor:
        return []

    supported_exts = [".docx", ".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"]
    all_files = []
    for root, dirs, files in os.walk(WORKSPACE_DIR):
        if "node_modules" in root or ".git" in root or "dist" in root or "assurance-ocr-web" in root or ".trash" in root or ".deleted" in root:
            continue
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in supported_exts and not f.startswith("~$") and not f.startswith("."):
                all_files.append(os.path.join(root, f))

    all_files = sorted(all_files, key=lambda x: os.path.basename(x))
    results = []

    # Nettoyage du cache pour les fichiers disparus
    current_paths = set(all_files)
    for p in list(_DOCUMENT_CACHE.keys()):
        if p not in current_paths:
            del _DOCUMENT_CACHE[p]

    for idx, fpath in enumerate(all_files, start=1):
        ext = os.path.splitext(fpath)[1].lower()
        fname = os.path.basename(fpath)
        try:
            mtime = os.path.getmtime(fpath)
            fsize = os.path.getsize(fpath)
            cached = _DOCUMENT_CACHE.get(fpath)

            if cached and cached.get("mtime") == mtime and cached.get("size") == fsize:
                d = dict(cached["data"])
            else:
                if ext == ".docx":
                    d = extractor.extract_from_docx(fpath)
                elif ext == ".pdf":
                    d = extractor.extract_from_pdf(fpath)
                else:
                    raw_text, ocr_conf = extractor.extract_text_from_image_with_conf(fpath)
                    d = extractor.extract_from_raw_ocr_text(raw_text, filename=fname, raw_conf=ocr_conf)

                m = re.search(r'Doc_?(\d+)', fname, re.I)
                d["id"] = m.group(1) if m else str(idx).zfill(2)
                _DOCUMENT_CACHE[fpath] = {
                    "mtime": mtime,
                    "size": fsize,
                    "data": d
                }

            results.append(d)
        except Exception as e:
            print(f"[Erreur scan sur {fname}] : {e}")

    return results


# =============================================================================
# HANDLER HTTP
# =============================================================================
class UnifiedAppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIST_DIR, **kwargs)

    def send_json(self, data, status=200):
        """Envoie une reponse JSON compacte et rapide avec Content-Length et gestion des deconnexions client."""
        try:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def finish(self):
        """Ignore silencieusement les deconnexions brutales du navigateur."""
        try:
            super().finish()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/documents":
            docs = scan_all_documents()
            self.send_json(docs)
            return

        elif parsed.path == "/api/scores":
            docs = scan_all_documents()
            summary = [
                {
                    "id": d["id"],
                    "filename": d["filename"],
                    "contrat": d["contract"].get("Référence contrat", "N/A"),
                    "assure": f"{d['travelers'][0].get('Prénom', '')} {d['travelers'][0].get('Nom', '')}".strip() if d.get("travelers") else "N/A",
                    "score": d.get("confidence_score", 100.0),
                    "anomalies": d.get("anomalies", [])
                }
                for d in docs
            ]
            self.send_json(summary)
            return

        # Fallback SPA Angular
        path_on_disk = os.path.join(DIST_DIR, parsed.path.lstrip("/"))
        if not os.path.exists(path_on_disk) and not parsed.path.startswith("/api/"):
            index_path = os.path.join(DIST_DIR, "index.html")
            if os.path.exists(index_path):
                try:
                    with open(index_path, "rb") as f:
                        body = f.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                    pass
                return

        try:
            return super().do_GET()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)

        # 1. Endpoint Upload
        if parsed.path == "/api/upload":
            content_type = self.headers.get("Content-Type", "")
            content_len = int(self.headers.get("Content-Length", 0))

            if "multipart/form-data" in content_type and content_len > 0:
                boundary = ""
                for part in content_type.split(";"):
                    part = part.strip()
                    if part.startswith("boundary="):
                        boundary = part.split("=", 1)[1].strip('"').strip("'")
                        break

                if boundary:
                    body_bytes = self.rfile.read(content_len)
                    uploaded_files = parse_multipart_data(body_bytes, boundary)

                    if uploaded_files:
                        processed_docs = []
                        dest_dir = os.path.join(WORKSPACE_DIR, "document")
                        os.makedirs(dest_dir, exist_ok=True)

                        for file_info in uploaded_files:
                            filename = file_info.get("filename")
                            if not filename:
                                continue
                            save_path = os.path.join(dest_dir, filename)

                            with open(save_path, "wb") as f_out:
                                f_out.write(file_info["content"])

                            print(f"\n{'='*60}")
                            print(f"[UPLOAD] Nouveau document : {filename} ({len(file_info['content'])} octets)")
                            print(f"{'='*60}")

                            ext = os.path.splitext(filename)[1].lower()
                            try:
                                if ext == ".docx":
                                    doc_data = extractor.extract_from_docx(save_path)
                                elif ext == ".pdf":
                                    doc_data = extractor.extract_from_pdf(save_path)
                                else:
                                    raw_text, ocr_conf = extractor.extract_text_from_image_with_conf(save_path)
                                    doc_data = extractor.extract_from_raw_ocr_text(raw_text, filename=filename, raw_conf=ocr_conf)

                                m = re.search(r'Doc_?(\d+)', filename, re.I)
                                doc_data["id"] = m.group(1) if m else str(len(scan_all_documents()) + len(processed_docs) + 1).zfill(2)

                                sc = doc_data.get("confidence_score", 100.0)
                                anomalies = doc_data.get("anomalies", [])
                                print(f"[OCR] Score de confiance : {sc}%")
                                if anomalies:
                                    print(f"[OCR] Anomalies detectees :")
                                    for a in anomalies:
                                        print(f"       * {a}")
                                else:
                                    print(f"[OCR] Integrite : 100% conforme")

                            except Exception as ocr_err:
                                print(f"[OCR ERREUR] {ocr_err}")
                                doc_data = {
                                    "filename": filename,
                                    "error": str(ocr_err),
                                    "id": str(len(scan_all_documents()) + len(processed_docs) + 1).zfill(2)
                                }

                            db_id = insert_document_to_db(doc_data, save_path)
                            if db_id:
                                doc_data["db_id"] = db_id
                                print(f"[DB] Document enregistre en base : id_document={db_id}")
                            else:
                                print(f"[DB] Insertion SQL ignoree ou non applicable")

                            processed_docs.append(doc_data)

                        if processed_docs:
                            # Renvoi direct si un seul fichier, ou liste si plusieurs
                            res_payload = processed_docs[0] if len(processed_docs) == 1 else processed_docs
                            self.send_json(res_payload)
                            print(f"[UPLOAD] Traitement termine pour {len(processed_docs)} document(s)\n")
                            return

            self.send_json({"error": "Televersement invalide ou fichier manquant"}, 400)
            return

        # 2. Endpoint Suppression (POST /api/documents/delete)
        if parsed.path == "/api/documents/delete":
            content_len = int(self.headers.get("Content-Length", 0))
            body_bytes = self.rfile.read(content_len) if content_len > 0 else b"{}"
            try:
                body_json = json.loads(body_bytes.decode("utf-8"))
            except Exception:
                body_json = {}

            doc_id = body_json.get("id")
            filename = body_json.get("filename")
            ref = body_json.get("ref") or body_json.get("referenceContrat")

            res = delete_document(filename=filename, doc_id=doc_id, ref_contrat=ref)
            self.send_json(res)
            return

        # 3. Endpoint Enregistrement d'un document modifie (POST /api/documents/save)
        if parsed.path == "/api/documents/save":
            content_len = int(self.headers.get("Content-Length", 0))
            body_bytes = self.rfile.read(content_len) if content_len > 0 else b"{}"
            try:
                doc_json = json.loads(body_bytes.decode("utf-8"))
            except Exception:
                doc_json = {}

            db_id = insert_document_to_db(doc_json)
            if db_id:
                fname = doc_json.get("filename")
                for p in _DOCUMENT_CACHE:
                    if fname and os.path.basename(p).lower() == fname.lower():
                        _DOCUMENT_CACHE[p]["data"] = doc_json
                        break

                self.send_json({
                    "success": True,
                    "id_document": db_id,
                    "message": f"Contrat enregistré avec succès dans SQL Server (id={db_id})."
                })
            else:
                self.send_json({
                    "success": False,
                    "message": "Impossible d'enregistrer dans SQL Server. Vérifiez la connexion à MOH\\MSSQLSERVER01."
                }, 500)
            return

        # 4. Endpoint Synchronisation de tous les documents (POST /api/documents/sync-all)
        if parsed.path == "/api/documents/sync-all":
            docs = scan_all_documents()
            synced_count = 0
            for d in docs:
                db_id = insert_document_to_db(d)
                if db_id:
                    synced_count += 1

            self.send_json({
                "success": True,
                "count": synced_count,
                "total": len(docs),
                "message": f"{synced_count}/{len(docs)} documents synchronisés dans SQL Server."
            })
            return

        self.send_response(404)
        self.end_headers()

    def do_DELETE(self):
        parsed = urlparse(self.path)

        # Endpoint API : DELETE /api/documents?id=...&filename=...&ref=...
        if parsed.path == "/api/documents":
            params = parse_qs(parsed.query)
            doc_id = params.get("id", [None])[0]
            filename = params.get("filename", [None])[0]
            ref = params.get("ref", [None])[0]

            res = delete_document(filename=filename, doc_id=doc_id, ref_contrat=ref)
            self.send_json(res)
            return

        self.send_response(404)
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, fmt, *args):
        if any(api in args[0] for api in ["/api/", "POST", "DELETE"]) if args else False:
            print(f"[HTTP] {self.address_string()} - {fmt % args}")


# =============================================================================
# SERVEUR THREADE AVEC GESTION DES COUPURES DE CONNEXION NAVIGATEUR
# =============================================================================
class RobustThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        # Ignore silencieusement les deconnexions normales du navigateur (F5, fermeture d'onglet)
        exc_type, exc_val, _ = sys.exc_info()
        if exc_type in (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            return
        super().handle_error(request, client_address)


# =============================================================================
# LANCEMENT DU SERVEUR
# =============================================================================
def run_server(port=4200):
    server_address = ("", port)
    ensure_db_and_tables_exist()
    httpd = RobustThreadingHTTPServer(server_address, UnifiedAppHandler)
    sql_status = "ACTIVE" if SQL_AVAILABLE else "INACTIVE (pyodbc manquant)"
    print("=" * 70)
    print(f"  SERVEUR WEB & API OCR : http://localhost:{port}/ (http://127.0.0.1:{port}/)")
    print(f"  Gestion SQL Server    : {sql_status}")
    print(f"  Base de donnees       : {SERVER_NAME} > {DB_NAME}")
    print(f"  Endpoints disponibles :")
    print(f"    GET    /api/documents        -> Liste tous les documents (OCR live)")
    print(f"    GET    /api/scores           -> Tableau des scores de confiance")
    print(f"    POST   /api/upload           -> Upload + OCR + insertion SQL Server")
    print(f"    DELETE /api/documents        -> Suppression contrat (SQL + disque)")
    print(f"    POST   /api/documents/delete -> Suppression contrat (SQL + disque)")
    print("=" * 70)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nArret du serveur.")
        httpd.server_close()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4200
    run_server(port)
