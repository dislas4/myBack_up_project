"""
=============================================================================
EXPORT DES DONNÉES OCR VERS MICROSOFT SQL SERVER / SSMS
Support complet : Word (.docx), PDF (.pdf) et Images
Serveur : MOH\\MSSQLSERVER01 | Base : Assurever_OCR_DB
=============================================================================
Ce script crée ou met à jour la base de données, les tables relationnelles,
la vue de synthèse et insère toutes les métadonnées, contenus extraits,
scores de confiance et fichiers originaux (.docx et .pdf) sous forme de BLOB.
"""

import os
import re
import sys
import pyodbc

# Import du modèle d'extraction unifié
from ocr_extractor_model import DocumentOCRExtractor

SERVER_NAME = r"MOH\MSSQLSERVER01"
SQL_USER = "sa"
SQL_PWD = "123456"
DB_NAME = "Assurever_OCR_DB"
WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_connection(database=None):
    """Tente de se connecter avec sa:123456 ou Windows Auth."""
    db_part = f";DATABASE={database}" if database else ""
    
    # 1. Essai avec mot de passe configuré
    try:
        conn_str = f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER_NAME}{db_part};UID={SQL_USER};PWD={SQL_PWD};TrustServerCertificate=yes;"
        return pyodbc.connect(conn_str, timeout=5)
    except Exception:
        pass

    # 2. Essai avec Windows Authentication
    try:
        conn_str = f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER_NAME}{db_part};Trusted_Connection=yes;TrustServerCertificate=yes;"
        return pyodbc.connect(conn_str, timeout=5)
    except Exception as e:
        raise ConnectionError(f"Impossible de se connecter à {SERVER_NAME}: {e}")


def init_database():
    """Crée la base de données si elle n'existe pas."""
    print(f"Connexion au serveur SQL : {SERVER_NAME}...")
    conn = get_connection("master")
    conn.autocommit = True
    cursor = conn.cursor()
    cursor.execute(f"IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = '{DB_NAME}') CREATE DATABASE [{DB_NAME}];")
    print(f"[OK] Base de données [{DB_NAME}] initialisée.")
    conn.close()


def create_schema(cursor):
    """Crée les tables et les clés étrangères."""
    print("Mise à jour du schéma relationnel...")
    cursor.execute("""
    IF OBJECT_ID('dbo.Services_MyBakup', 'U') IS NOT NULL DROP TABLE dbo.Services_MyBakup;
    IF OBJECT_ID('dbo.Voyages', 'U') IS NOT NULL DROP TABLE dbo.Voyages;
    IF OBJECT_ID('dbo.Voyageurs_Beneficiaires', 'U') IS NOT NULL DROP TABLE dbo.Voyageurs_Beneficiaires;
    IF OBJECT_ID('dbo.Contrats_Assurance', 'U') IS NOT NULL DROP TABLE dbo.Contrats_Assurance;
    IF OBJECT_ID('dbo.Documents_Fichiers', 'U') IS NOT NULL DROP TABLE dbo.Documents_Fichiers;

    -- Table 1 : Fichiers sources (.docx, .pdf, images), scores de confiance et métadonnées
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

    -- Table 2 : Informations contractuelles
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

    -- Table 3 : Voyageurs & Bénéficiaires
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

    -- Table 4 : Détails du séjour / voyage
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

    -- Table 5 : Services MyBakup & Droits
    CREATE TABLE dbo.Services_MyBakup (
        id_service INT IDENTITY(1,1) PRIMARY KEY,
        id_contrat INT NOT NULL FOREIGN KEY REFERENCES dbo.Contrats_Assurance(id_contrat) ON DELETE CASCADE,
        acces_inclus NVARCHAR(100),
        frais_acces NVARCHAR(50),
        paiement_consultations NVARCHAR(255),
        activation_automatique NVARCHAR(100),
        invitation_voyageur NVARCHAR(100)
    );
    """)
    print("[OK] Tables relationnelles créées avec succès.")


def create_views(cursor):
    """Crée une vue synthétique facilitant les requêtes sous SSMS."""
    cursor.execute("""
    IF OBJECT_ID('dbo.vw_Extraction_Complete', 'V') IS NOT NULL DROP VIEW dbo.vw_Extraction_Complete;
    """)
    cursor.execute("""
    CREATE VIEW dbo.vw_Extraction_Complete AS
    SELECT 
        d.id_document,
        d.nom_fichier,
        d.type_fichier,
        d.numero_doc,
        d.score_confiance,
        d.qualite_ocr,
        c.id_contrat,
        c.reference_contrat,
        c.reference_dossier,
        c.statut_contrat,
        c.produit_assurance,
        c.formule,
        c.debut_couverture,
        c.fin_couverture,
        v.id_voyageur,
        v.role_voyageur,
        v.nom_complet AS nom_assure,
        v.email,
        v.statut_email,
        v.telephone,
        t.destination,
        t.ville_arrivee,
        s.acces_inclus AS acces_mybakup,
        d.cas_teste
    FROM dbo.Documents_Fichiers d
    JOIN dbo.Contrats_Assurance c ON d.id_document = c.id_document
    LEFT JOIN dbo.Voyageurs_Beneficiaires v ON c.id_contrat = v.id_contrat
    LEFT JOIN dbo.Voyages t ON c.id_contrat = t.id_contrat
    LEFT JOIN dbo.Services_MyBakup s ON c.id_contrat = s.id_contrat;
    """)
    print("[OK] Vue dbo.vw_Extraction_Complete créée.")


def main():
    print("=" * 80)
    print("  IMPORT DES EXTRACTIONS OCR VERS SQL SERVER (MOH\\MSSQLSERVER01)")
    print("  Enregistrement des données, métadonnées, scores et BLOBs binaires")
    print("=" * 80)

    # 1. Initialiser la base de données
    init_database()

    # 2. Se connecter à Assurever_OCR_DB
    conn = get_connection(DB_NAME)
    cursor = conn.cursor()

    # 3. Créer le schéma
    create_schema(cursor)

    # 4. Initialiser l'extracteur
    extractor = DocumentOCRExtractor()

    # 5. Parcourir tous les fichiers récursivement
    supported_exts = [".docx", ".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"]
    all_files = []
    for root, dirs, files in os.walk(WORKSPACE_DIR):
        if "node_modules" in root or ".git" in root or "dist" in root or "assurance-ocr-web" in root:
            continue
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in supported_exts and not f.startswith("~$"):
                all_files.append(os.path.join(root, f))

    all_files = sorted(all_files, key=lambda x: os.path.basename(x))
    total_files = len(all_files)
    print(f"\nTraitement et synchronisation de {total_files} document(s)...\n")

    for idx, fpath in enumerate(all_files, start=1):
        doc_file = os.path.basename(fpath)
        ext = os.path.splitext(doc_file)[1].lower()
        
        with open(fpath, "rb") as bf:
            bin_data = bf.read()
        file_size = len(bin_data)
        
        try:
            if ext == ".docx":
                data = extractor.extract_from_docx(fpath)
            elif ext == ".pdf":
                data = extractor.extract_from_pdf(fpath)
            else:
                raw_text, ocr_conf = extractor.extract_text_from_image_with_conf(fpath)
                data = extractor.extract_from_raw_ocr_text(raw_text, filename=doc_file, raw_conf=ocr_conf)
        except Exception as e:
            print(f"[ERREUR d'extraction sur {doc_file}] : {e}")
            continue

        sc = data.get("confidence_score", 100.0)
        qualite = "EXCELLENT" if sc >= 98.0 else ("BON" if sc >= 85.0 else "ATTENTION")

        m_num = re.search(r'Doc_?(\d+)', doc_file, re.I)
        doc_num = f"Doc {m_num.group(1)}" if m_num else "Doc"

        # Inserer dans Documents_Fichiers
        cursor.execute("""
            INSERT INTO dbo.Documents_Fichiers 
            (nom_fichier, numero_doc, type_fichier, score_confiance, qualite_ocr, titre_document, cas_teste, resultat_attendu, objet_email, taille_fichier_octets, fichier_binaire)
            OUTPUT INSERTED.id_document
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data['filename'], doc_num, ext.replace(".", "").upper(), sc, qualite, data['doc_title'], data['case_tested'],
            data['expected_result'], data['email_obj'], file_size, pyodbc.Binary(bin_data)
        ))
        id_doc = cursor.fetchone()[0]

        # Inserer dans Contrats_Assurance
        c = data['contract']
        nb_benef_raw = str(c.get('Nombre de bénéficiaires', len(data['travelers']) or 1))
        m_nb = re.search(r'\d+', nb_benef_raw)
        nb_benef = int(m_nb.group()) if m_nb else len(data['travelers']) or 1

        cursor.execute("""
            INSERT INTO dbo.Contrats_Assurance
            (id_document, reference_contrat, reference_dossier, partenaire, date_souscription, produit_assurance,
             statut_contrat, formule, debut_couverture, fin_couverture, anciennes_dates_couverture,
             nouvelles_dates_couverture, date_modification, date_annulation, motif_annulation,
             date_retractation, code_activation_concerne, date_envoi_code, expiration_code,
             type_demande, duree_maximale_par_voyage, identifiant_notification, numero_envoi, nombre_beneficiaires)
            OUTPUT INSERTED.id_contrat
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            id_doc, c.get('Référence contrat'), c.get('Référence dossier'), c.get('Partenaire', 'ASSUREVER'),
            c.get('Date de souscription'), c.get('Produit d’assurance'), c.get('Statut du contrat', 'Actif'),
            c.get('Formule', 'Standard'), c.get('Début de couverture'), c.get('Fin de couverture'),
            c.get('Anciennes dates de couverture'), c.get('Nouvelles dates de couverture'),
            c.get('Date de la modification'), c.get('Date d’annulation'), c.get('Motif d’annulation'),
            c.get('Date de rétractation'), c.get('Code d’activation concerné'), c.get('Date d’envoi du code'),
            c.get('Expiration du code'), c.get('Type de demande'), c.get('Durée maximale par voyage'),
            c.get('Identifiant de notification'), c.get('Numéro d’envoi'), nb_benef
        ))
        id_contrat = cursor.fetchone()[0]

        # Inserer Voyageurs
        for t_idx, t in enumerate(data['travelers']):
            email = t.get('E-mail', '')
            stat_email = "Valide"
            if not email or email == "[non renseigné]":
                stat_email = "Manquant"
            elif "@@" in email or " " in email:
                stat_email = "Format erroné"
            elif "+" in email:
                stat_email = "Alias avec +"

            role = t.get('Rôle', 'Souscripteur principal' if t_idx == 0 else f'Bénéficiaire {t_idx+1}')
            benef_id = t.get('Identifiant bénéficiaire', f"BEN-{c.get('Référence contrat', '0')[-6:]}-{t_idx+1}")
            nom_c = f"{t.get('Civilité', '')} {t.get('Prénom', '')} {t.get('Nom', '')}".strip()

            cursor.execute("""
                INSERT INTO dbo.Voyageurs_Beneficiaires
                (id_contrat, id_document, identifiant_beneficiaire, role_voyageur, civilite, nom, prenom,
                 nom_complet, date_naissance, email, statut_email, telephone, pays_residence, langue_preferee)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                id_contrat, id_doc, benef_id, role, t.get('Civilité'), t.get('Nom'), t.get('Prénom'),
                nom_c, t.get('Date de naissance'), email, stat_email, t.get('Téléphone'),
                t.get('Pays de résidence', 'France'), t.get('Langue préférée', 'Français')
            ))

        # Inserer Voyages
        tr = data['trip']
        nb_voy_raw = str(tr.get('Nombre de voyageurs assurés', 1))
        m_voy = re.search(r'\d+', nb_voy_raw)
        nb_voy = int(m_voy.group()) if m_voy else 1

        cursor.execute("""
            INSERT INTO dbo.Voyages
            (id_contrat, destination, ville_arrivee, date_depart, date_retour, nombre_voyageurs,
             agence_distributrice, reference_reservation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            id_contrat, tr.get('Destination'), tr.get('Ville d’arrivée'), tr.get('Date de départ'),
            tr.get('Date de retour'), nb_voy, tr.get('Agence distributrice'), tr.get('Référence réservation')
        ))

        # Inserer Services MyBakup
        sb = data['mybakup']
        cursor.execute("""
            INSERT INTO dbo.Services_MyBakup
            (id_contrat, acces_inclus, frais_acces, paiement_consultations, activation_automatique, invitation_voyageur)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            id_contrat, sb.get('Accès MyBakup inclus'), sb.get('Frais d’accès MyBakup pour le voyageur', '0 €'),
            sb.get('Paiement des consultations'), sb.get('Activation automatique autorisée'), sb.get('Invitation au voyageur')
        ))

        print(f"[{idx:02d}/{total_files:02d}] [OK] Insere [{ext.upper()}] : {doc_file:<48} | Confiance : {sc:>5.1f}% [{qualite}]")

    conn.commit()

    # 6. Créer la vue
    create_views(cursor)
    conn.commit()

    # 7. Synthèse des tables
    print("\n" + "=" * 80)
    print("  RÉSUMÉ DES DONNÉES ENREGISTRÉES DANS SQL SERVER")
    print("=" * 80)
    tables = ['Documents_Fichiers', 'Contrats_Assurance', 'Voyageurs_Beneficiaires', 'Voyages', 'Services_MyBakup']
    for tbl in tables:
        cursor.execute(f"SELECT COUNT(*) FROM dbo.{tbl}")
        count = cursor.fetchone()[0]
        print(f"  • Table [dbo].[{tbl}] : {count} lignes insérées")

    cursor.execute("SELECT COUNT(*) FROM dbo.vw_Extraction_Complete")
    print(f"  • Vue [dbo].[vw_Extraction_Complete] : {cursor.fetchone()[0]} lignes")

    conn.close()
    print("\n[SUCCÈS TOTAL] Synchronisation SQL Server terminée avec succès !")


if __name__ == "__main__":
    main()
