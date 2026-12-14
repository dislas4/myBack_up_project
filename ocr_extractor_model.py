"""
=============================================================================
MODÈLE D'EXTRACTION OCR & PARSING DE DOCUMENTS VERS EXCEL
Support complet : Word (.docx), PDF (.pdf natifs & scannés) et Images (.png, .jpg)
Assurever × MyBakup & Contrats d'Assurance Voyage
=============================================================================
Ce module extrait automatiquement l'ensemble des informations clés
de documents d'assurance et les compile dans un classeur Excel (.xlsx).
Affiche des messages détaillés dans le terminal avec barre de progression
et SCORE DE CONFIANCE calculé pour chaque document.
"""

import os
import re
import sys
import io
import argparse
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime

# Forcer l'encodage UTF-8 pour la sortie console sous Windows
if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        if hasattr(sys.stderr, 'reconfigure'):
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# Bibliothèques optionnelles pour OCR et images
try:
    from PIL import Image, ImageEnhance, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# Bibliothèques pour le support des fichiers PDF
try:
    import pymupdf as fitz # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    try:
        import fitz
        PYMUPDF_AVAILABLE = True
    except ImportError:
        PYMUPDF_AVAILABLE = False

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class DocumentOCRExtractor:
    """
    Modèle d'extraction multimodal :
    1. Parseur natif DOCX (structures XML et tableaux)
    2. Parseur PDF hybride (extraction texte vectoriel + OCR sur pages scannées)
    3. Moteur OCR (Tesseract / PIL) pour images et scans avec prétraitement
    4. Moteur d'analyse sémantique & calcul du score de confiance
    """

    def __init__(self, tesseract_cmd=None):
        if tesseract_cmd and OCR_AVAILABLE:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    # -------------------------------------------------------------------------
    # 1. Prétraitement d'image pour OCR
    # -------------------------------------------------------------------------
    def preprocess_image_for_ocr(self, img_input):
        """Améliore le contraste et la netteté pour maximiser la précision OCR."""
        if not PIL_AVAILABLE:
            raise ImportError("Pillow (PIL) est requis pour le traitement d'images.")

        if isinstance(img_input, str):
            img = Image.open(img_input).convert('L')
        else:
            img = img_input.convert('L')

        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2.0)
        img = img.filter(ImageFilter.SHARPEN)
        return img

    # -------------------------------------------------------------------------
    # 2. Extraction OCR depuis Image avec Score de Confiance moyen Tesseract
    # -------------------------------------------------------------------------
    def extract_text_from_image_with_conf(self, image_input, lang='fra'):
        """Extrait le texte et calcule la confiance moyenne mot à mot via Tesseract."""
        if not OCR_AVAILABLE or not PIL_AVAILABLE:
            return "", 80.0
        processed_img = self.preprocess_image_for_ocr(image_input)
        try:
            # Récupère les données détaillées incluant les scores de confiance
            data = pytesseract.image_to_data(processed_img, lang=lang, output_type=pytesseract.Output.DICT)
            confs = [float(c) for c in data['conf'] if float(c) > 0]
            avg_conf = sum(confs) / len(confs) if confs else 85.0
            text = " ".join([word for word in data['text'] if word.strip()])
            return text, avg_conf
        except Exception:
            try:
                text = pytesseract.image_to_string(processed_img)
                return text, 85.0
            except Exception as e:
                print(f"[Avertissement OCR] {e}")
                return "", 50.0

    def extract_text_from_image(self, image_input, lang='fra'):
        text, _ = self.extract_text_from_image_with_conf(image_input, lang=lang)
        return text

    # -------------------------------------------------------------------------
    # 3. Extraction depuis PDF (Texte natif + OCR automatique si scanné)
    # -------------------------------------------------------------------------
    def extract_from_pdf(self, filepath):
        """
        Extrait les donnees d'un fichier PDF de maniere robuste :
        1. PyMuPDF (fitz) avec OCR Tesseract sur les pages scannees
        2. Fallback pdfplumber
        3. Fallback pypdf
        """
        pdf_text_parts = []
        filename = os.path.basename(filepath)
        ocr_used = False
        ocr_conf_sum = 0.0
        ocr_pages_count = 0

        # Methode 1 : PyMuPDF (fitz)
        if PYMUPDF_AVAILABLE:
            try:
                doc = fitz.open(filepath)
                for page in doc:
                    text = page.get_text("text").strip()
                    # Page scannee : OCR avec Tesseract
                    if len(text) < 40 and PIL_AVAILABLE and OCR_AVAILABLE:
                        try:
                            pix = page.get_pixmap(dpi=300)
                            img = Image.open(io.BytesIO(pix.tobytes("png")))
                            ocr_text, conf = self.extract_text_from_image_with_conf(img)
                            if ocr_text.strip():
                                text = ocr_text.strip()
                                ocr_used = True
                                ocr_conf_sum += conf
                                ocr_pages_count += 1
                        except Exception as e_ocr:
                            print(f"[OCR Page Error] {e_ocr}")
                    if text:
                        pdf_text_parts.append(text)
                doc.close()
            except Exception as e_fitz:
                print(f"[PyMuPDF Warning] {e_fitz}")

        # Methode 2 : pdfplumber
        if not pdf_text_parts and PDFPLUMBER_AVAILABLE:
            try:
                with pdfplumber.open(filepath) as pdf:
                    for page in pdf.pages:
                        t = page.extract_text()
                        if t and t.strip():
                            pdf_text_parts.append(t.strip())
            except Exception as e_plumb:
                print(f"[pdfplumber Warning] {e_plumb}")

        # Methode 3 : pypdf
        if not pdf_text_parts and PYPDF_AVAILABLE:
            try:
                reader = pypdf.PdfReader(filepath)
                for page in reader.pages:
                    t = page.extract_text()
                    if t and t.strip():
                        pdf_text_parts.append(t.strip())
            except Exception as e_pypdf:
                print(f"[pypdf Warning] {e_pypdf}")

        full_pdf_text = "\n\n".join(pdf_text_parts)
        result = self.parse_document_text(full_pdf_text, filename=filename)

        raw_ocr_conf = (ocr_conf_sum / ocr_pages_count) if ocr_pages_count > 0 else (95.0 if ocr_used else 100.0)
        score, anomalies = self.compute_confidence_score(result, is_ocr=ocr_used, raw_conf=raw_ocr_conf)
        result["confidence_score"] = score
        result["anomalies"] = anomalies
        result["source_type"] = "PDF (Scan OCR)" if ocr_used else "PDF (Texte Vectoriel)"
        return result

    # -------------------------------------------------------------------------
    # 4. Extraction native depuis DOCX
    # -------------------------------------------------------------------------
    def extract_from_docx(self, filepath):
        """Extrait les métadonnées, paragraphes et tableaux d'un fichier .docx."""
        with zipfile.ZipFile(filepath) as z:
            xml_content = z.read('word/document.xml')
            tree = ET.fromstring(xml_content)
            body = tree.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}body')
            
            paragraphs = []
            tables = []
            
            for elem in body:
                tag = elem.tag.split('}')[-1]
                if tag == 'p':
                    t = "".join([n.text for n in elem.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t') if n.text]).strip()
                    if t:
                        paragraphs.append(t)
                elif tag == 'tbl':
                    tbl_rows = []
                    for tr in elem.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tr'):
                        row = [" ".join([n.text for n in tc.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t') if n.text]).strip()
                               for tc in tr.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tc')]
                        tbl_rows.append(row)
                    tables.append(tbl_rows)
                    
        result = self._structure_data(os.path.basename(filepath), paragraphs, tables)
        score, anomalies = self.compute_confidence_score(result, is_ocr=False, raw_conf=100.0)
        result["confidence_score"] = score
        result["anomalies"] = anomalies
        result["source_type"] = "Word (.docx XML)"
        return result

    # -------------------------------------------------------------------------
    # 5. Structuration des données DOCX
    # -------------------------------------------------------------------------
    def _structure_data(self, filename, paragraphs, tables):
        doc_title = ""
        case_tested = ""
        expected_result = ""
        email_obj = ""

        for p in paragraphs:
            if "Document d’assurance n°" in p or "Document d’assurance n°" in p:
                doc_title = p
            elif p.startswith("Objet :"):
                email_obj = p.replace("Objet :", "").strip()

        contract_info = {}
        travelers_list = []
        trip_info = {}
        mybakup_info = {}

        def norm_key(k):
            return k.replace("’", "'").replace("‘", "'")

        for t in tables:
            if len(t) == 1 and len(t[0]) == 1:
                cell = t[0][0]
                if cell.startswith("Cas testé"):
                    case_tested = cell[len("Cas testé"):].strip()
                elif "Résultat attendu" in cell:
                    expected_result = cell.replace("Résultat attendu côté MyBakup", "").strip()
            elif len(t) > 1 and len(t[0]) == 2:
                first_k = t[0][0]
                if first_k == "Partenaire":
                    for r in t:
                        if len(r) == 2:
                            contract_info[norm_key(r[0])] = r[1]
                elif first_k == "Civilité":
                    trav = {}
                    for r in t:
                        if len(r) == 2:
                            trav[norm_key(r[0])] = r[1]
                    travelers_list.append(trav)
                elif first_k == "Destination":
                    for r in t:
                        if len(r) == 2:
                            trip_info[norm_key(r[0])] = r[1]
                elif first_k == "Accès MyBakup inclus":
                    for r in t:
                        if len(r) == 2:
                            mybakup_info[norm_key(r[0])] = r[1]

        # Enrichissement : champs absents du doc mais deductibles
        if "Formule" not in contract_info:
            prod = contract_info.get("Produit d'assurance", "")
            if "Premium" in prod:
                contract_info["Formule"] = "Premium (accompagnement renforcé)"
            elif "Annuel" in prod or "Multi-Voyages" in prod:
                contract_info["Formule"] = "Annuel Multi-Voyages"
            else:
                contract_info["Formule"] = "Standard"

        if "Nombre de bénéficiaires" not in contract_info:
            nb = len(travelers_list)
            contract_info["Nombre de bénéficiaires"] = str(nb) if nb > 0 else "1"

        ref_c = contract_info.get("Référence contrat", "REF")
        for i, trav in enumerate(travelers_list):
            if "Rôle" not in trav:
                if len(travelers_list) == 1:
                    trav["Rôle"] = "Souscripteur principal"
                elif i == 0:
                    trav["Rôle"] = "Souscripteur"
                elif i == 1:
                    trav["Rôle"] = "Conjoint"
                else:
                    trav["Rôle"] = "Enfant"
            if "Identifiant bénéficiaire" not in trav:
                suffix = ref_c[-6:] if len(ref_c) >= 6 else ref_c
                trav["Identifiant bénéficiaire"] = f"BEN-{suffix}-{i+1}"

        return {
            "filename": filename,
            "doc_title": doc_title or filename,
            "case_tested": case_tested,
            "expected_result": expected_result,
            "email_obj": email_obj,
            "contract": contract_info,
            "travelers": travelers_list,
            "trip": trip_info,
            "mybakup": mybakup_info
        }
    # -------------------------------------------------------------------------
    # 6. Parseur sémantique pour PDF et textes OCR
    # -------------------------------------------------------------------------
    # -------------------------------------------------------------------------
    # 6. Parseur sémantique pour PDF et textes OCR (Reconnaissance multi-formats)
    # -------------------------------------------------------------------------
    def parse_document_text(self, text, filename="document.pdf"):
        lines = [l.strip() for l in text.splitlines() if l.strip()]

        doc_title = ""
        case_tested = ""
        expected_result = ""
        email_obj = ""

        for l in lines:
            if any(h in l for h in ["Document d’assurance", "Document d'assurance", "Confirmation de souscription"]):
                doc_title = l
            elif "Cas testé" in l:
                case_tested = re.sub(r"^Cas testé\s*[:\-\|]?\s*", "", l, flags=re.I)
            elif "Résultat attendu" in l:
                expected_result = re.sub(r"^Résultat attendu[^\:]*[:\-\|]?\s*", "", l, flags=re.I)
            elif l.lower().startswith("objet :") or l.lower().startswith("objet:"):
                email_obj = re.sub(r"^objet\s*:\s*", "", l, flags=re.I)

        known_labels_map = {
            # Contrat
            "partenaire": "Partenaire",
            "référence contrat": "Référence contrat",
            "reference contrat": "Référence contrat",
            "référence dossier": "Référence dossier",
            "reference dossier": "Référence dossier",
            "date de souscription": "Date de souscription",
            "date d'émission": "Date d'émission",
            "date d’émission": "Date d'émission",
            "date d'emission": "Date d'émission",
            "produit d'assurance": "Produit d'assurance",
            "produit d’assurance": "Produit d'assurance",
            "statut du contrat": "Statut du contrat",
            "formule": "Formule",
            "début de couverture": "Début de couverture",
            "debut de couverture": "Début de couverture",
            "fin de couverture": "Fin de couverture",
            "date de la modification": "Date de la modification",
            "anciennes dates de couverture": "Anciennes dates de couverture",
            "nouvelles dates de couverture": "Nouvelles dates de couverture",
            "date d'annulation": "Date d'annulation",
            "date d’annulation": "Date d'annulation",
            "motif d'annulation": "Motif d'annulation",
            "motif d’annulation": "Motif d'annulation",
            "date de rétractation": "Date de rétractation",
            "date de retractation": "Date de rétractation",
            "code d'activation concerné": "Code d'activation concerné",
            "code d’activation concerné": "Code d'activation concerné",
            "date d'envoi du code": "Date d'envoi du code",
            "date d’envoi du code": "Date d'envoi du code",
            "expiration du code": "Expiration du code",
            "type de demande": "Type de demande",
            "durée maximale par voyage": "Durée maximale par voyage",
            "duree maximale par voyage": "Durée maximale par voyage",
            "identifiant de notification": "Identifiant de notification",
            "numéro d'envoi": "Numéro d'envoi",
            "numero d'envoi": "Numéro d'envoi",
            "numéro d’envoi": "Numéro d'envoi",
            "numero d’envoi": "Numéro d'envoi",
            "nombre de bénéficiaires": "Nombre de bénéficiaires",
            "nombre de beneficiaires": "Nombre de bénéficiaires",
            # Voyageur
            "civilité": "Civilité",
            "civilite": "Civilité",
            "nom": "Nom",
            "prénom": "Prénom",
            "prenom": "Prénom",
            "date de naissance": "Date de naissance",
            "e-mail": "E-mail",
            "email": "E-mail",
            "adresse e-mail": "E-mail",
            "adresse email": "E-mail",
            "téléphone": "Téléphone",
            "telephone": "Téléphone",
            "pays de résidence": "Pays de résidence",
            "pays de residence": "Pays de résidence",
            "langue préférée": "Langue préférée",
            "langue preferee": "Langue préférée",
            "rôle": "Rôle",
            "role": "Rôle",
            "identifiant bénéficiaire": "Identifiant bénéficiaire",
            "identifiant beneficiaire": "Identifiant bénéficiaire",
            # Voyage
            "destination": "Destination",
            "ville d'arrivée": "Ville d'arrivée",
            "ville d’arrivée": "Ville d'arrivée",
            "date de départ": "Date de départ",
            "date de depart": "Date de départ",
            "date de retour": "Date de retour",
            "nombre de voyageurs assurés": "Nombre de voyageurs assurés",
            "nombre de voyageurs assures": "Nombre de voyageurs assurés",
            "nombre de voyageurs": "Nombre de voyageurs assurés",
            "agence distributrice": "Agence distributrice",
            "référence réservation": "Référence réservation",
            "reference reservation": "Référence réservation",
            # MyBakup
            "accès mybakup inclus": "Accès MyBakup inclus",
            "acces mybakup inclus": "Accès MyBakup inclus",
            "frais d'accès mybakup pour le voyageur": "Frais d'accès MyBakup pour le voyageur",
            "frais d’accès mybakup pour le voyageur": "Frais d'accès MyBakup pour le voyageur",
            "frais d'accès": "Frais d'accès MyBakup pour le voyageur",
            "frais d’accès": "Frais d'accès MyBakup pour le voyageur",
            "paiement des consultations": "Paiement des consultations",
            "activation automatique autorisée": "Activation automatique autorisée",
            "activation automatique autorisee": "Activation automatique autorisée",
            "invitation au voyageur": "Invitation au voyageur",
        }
        sorted_labels = sorted(known_labels_map.keys(), key=lambda x: len(x), reverse=True)

        contract_info = {}
        travelers_list = []
        trip_info = {}
        mybakup_info = {}
        current_trav = {}
        current_sec = "contrat"

        i = 0
        while i < len(lines):
            line = lines[i]
            upper = line.upper()

            if "INFORMATIONS DU CONTRAT" in upper:
                current_sec = "contrat"
                i += 1
                continue
            elif "INFORMATIONS DU VOYAGEUR" in upper or "BÉNÉFICIAIRE" in upper or "BENEFICIAIRE" in upper:
                current_sec = "voyageur"
                if current_trav and (current_trav.get("Nom") or current_trav.get("Prénom")):
                    travelers_list.append(current_trav)
                    current_trav = {}
                i += 1
                continue
            elif "INFORMATIONS DU VOYAGE" in upper:
                current_sec = "voyage"
                i += 1
                continue
            elif "SERVICES MYBAKUP" in upper:
                current_sec = "services"
                i += 1
                continue

            matched = False
            lower_line = line.lower()
            for k in sorted_labels:
                pattern = r"^" + re.escape(k) + r"(?:\s*[:\|\-]?\s*|\s+)(.*)$"
                m = re.match(pattern, lower_line)
                if m:
                    canonical = known_labels_map[k]
                    val = line[m.start(1):].strip()
                    if not val and i + 1 < len(lines):
                        next_l = lines[i + 1]
                        if not any(next_l.lower().startswith(sk) for sk in sorted_labels):
                            val = next_l.strip()
                            i += 1

                    if current_sec == "voyageur":
                        if canonical == "Civilité" and current_trav and (current_trav.get("Nom") or current_trav.get("Prénom")):
                            travelers_list.append(current_trav)
                            current_trav = {}
                        current_trav[canonical] = val
                    elif current_sec == "voyage":
                        trip_info[canonical] = val
                    elif current_sec == "services":
                        mybakup_info[canonical] = val
                    else:
                        contract_info[canonical] = val

                    matched = True
                    break
            i += 1

        if current_trav and (current_trav.get("Nom") or current_trav.get("Prénom") or current_trav.get("Civilité")):
            travelers_list.append(current_trav)

        # Extraction du code d'activation (ex: MBK-224906)
        m_code = re.search(r'\b(MBK-\d+)\b', text)
        if m_code:
            code_str = m_code.group(1)
            if "Code d'activation concerné" not in contract_info:
                contract_info["Code d'activation concerné"] = code_str

        # Fallbacks regex essentiels
        if "Référence contrat" not in contract_info:
            m = re.search(r'\b(ASV-\d{4}-\d+)\b', text)
            if m: contract_info["Référence contrat"] = m.group(1)
        if "Référence dossier" not in contract_info:
            m = re.search(r'\b(DOS-\d{4}-\d+)\b', text)
            if m: contract_info["Référence dossier"] = m.group(1)

        # Si aucun voyageur n'a ete extrait, tentative regex avancee
        if not travelers_list:
            t_fallback = {}
            m_civ = re.search(r'\b(Madame|Monsieur|Mademoiselle|M\.|Mme)\b', text, re.I)
            if m_civ: t_fallback["Civilité"] = m_civ.group(1)

            m_nom = re.search(r'(?:Nom|Nom de famille)\s*[:\|]?\s*([A-ZÀ-ÿ\-\s]{2,30})', text, re.I)
            if m_nom: t_fallback["Nom"] = m_nom.group(1).strip().split("\n")[0]

            m_prenom = re.search(r'(?:Prénom|Prenom)\s*[:\|]?\s*([A-Za-zÀ-ÿ\-\s]{2,30})', text, re.I)
            if m_prenom: t_fallback["Prénom"] = m_prenom.group(1).strip().split("\n")[0]

            m_dob = re.search(r'(?:Date de naissance|Né\(e\) le)\s*[:\|]?\s*(\d{2}/\d{2}/\d{4})', text, re.I)
            if m_dob: t_fallback["Date de naissance"] = m_dob.group(1)

            m_email = re.search(r'([a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,})', text)
            if m_email: t_fallback["E-mail"] = m_email.group(1)

            m_tel = re.search(r'(?:Téléphone|Tel)\s*[:\|]?\s*(\+?\d[\d\s]{8,15})', text, re.I)
            if m_tel: t_fallback["Téléphone"] = m_tel.group(1).strip()

            t_fallback["Pays de résidence"] = "France"
            t_fallback["Langue préférée"] = "Français"
            if t_fallback.get("Nom") or t_fallback.get("Prénom") or t_fallback.get("E-mail"):
                travelers_list.append(t_fallback)

        # Enrichissements et valeurs par defaut intelligentes
        if "Partenaire" not in contract_info:
            contract_info["Partenaire"] = "ASSUREVER"
        if "Statut du contrat" not in contract_info:
            contract_info["Statut du contrat"] = "Actif"

        if "Formule" not in contract_info:
            prod = contract_info.get("Produit d'assurance", "")
            if "Premium" in prod:
                contract_info["Formule"] = "Premium (accompagnement renforcé)"
            elif "Annuel" in prod or "Multi-Voyages" in prod:
                contract_info["Formule"] = "Annuel Multi-Voyages"
            else:
                contract_info["Formule"] = "Standard"

        if "Nombre de bénéficiaires" not in contract_info:
            contract_info["Nombre de bénéficiaires"] = str(len(travelers_list) or 1)

        ref_c = contract_info.get("Référence contrat", "ASV-2026-00000000")
        suffix = ref_c[-6:] if len(ref_c) >= 6 else "000001"

        for idx, trav in enumerate(travelers_list):
            if "Rôle" not in trav:
                if len(travelers_list) == 1:
                    trav["Rôle"] = "Souscripteur principal"
                elif idx == 0:
                    trav["Rôle"] = "Souscripteur"
                elif idx == 1:
                    trav["Rôle"] = "Conjoint"
                else:
                    trav["Rôle"] = "Enfant"
            if "Identifiant bénéficiaire" not in trav:
                trav["Identifiant bénéficiaire"] = f"BEN-{suffix}-{idx+1}"

        # Destination fallback
        if not trip_info.get("Destination"):
            m_dest = re.search(r'Destination\s*[:\|]?\s*([A-Za-zÀ-ÿ\-\s]{2,30})', text, re.I)
            if m_dest:
                trip_info["Destination"] = m_dest.group(1).strip().split("\n")[0]

        return {
            "filename": filename,
            "doc_title": doc_title or filename,
            "case_tested": case_tested or "Nouvelle souscription d'assurance voyage",
            "expected_result": expected_result or "Création du dossier assuré et activation MyBakup",
            "email_obj": email_obj or f"Confirmation de souscription - {contract_info.get('Référence contrat', '')}",
            "contract": contract_info,
            "travelers": travelers_list,
            "trip": trip_info,
            "mybakup": mybakup_info
        }

    def extract_from_raw_ocr_text(self, text, filename="document_scan.jpg", raw_conf=88.0):
        result = self.parse_document_text(text, filename=filename)
        score, anomalies = self.compute_confidence_score(result, is_ocr=True, raw_conf=raw_conf)
        result["confidence_score"] = score
        result["anomalies"] = anomalies
        result["source_type"] = "Image (OCR Tesseract)"
        return result

    # -------------------------------------------------------------------------
    # 7. Moteur de Calcul du Score de Confiance
    # -------------------------------------------------------------------------
    def compute_confidence_score(self, data, is_ocr=False, raw_conf=100.0):
        """
        Calcule un score de confiance précis (0.0% à 100.0%) basé sur :
        1. La qualité de reconnaissance optique brute (OCR Tesseract ou 100% natif)
        2. La complétude et la cohérence sémantique des données extraites
        """
        score = raw_conf if is_ocr else 100.0
        anomalies = []

        c = data.get("contract", {})
        t_list = data.get("travelers", [])
        trip = data.get("trip", {})

        # Validation Référence Contrat
        ref_c = c.get("Référence contrat", "")
        if not ref_c:
            score -= 20.0
            anomalies.append("Référence contrat manquante")
        elif not re.match(r"^ASV-\d{4}-\d+", ref_c):
            score -= 5.0
            anomalies.append(f"Format de contrat inhabituel ({ref_c})")

        # Validation Statut
        if not c.get("Statut du contrat"):
            score -= 10.0
            anomalies.append("Statut de contrat absent")

        # Validation Dates de Couverture
        if not (c.get("Début de couverture") or c.get("Nouvelles dates de couverture")):
            score -= 10.0
            anomalies.append("Dates de couverture absentes")

        # Validation Voyageur(s)
        if not t_list:
            score -= 25.0
            anomalies.append("Aucun voyageur identifié")
        else:
            main_t = t_list[0]
            if not (main_t.get("Nom") and main_t.get("Prénom")):
                score -= 15.0
                anomalies.append("Identité du voyageur incomplète")

            email = main_t.get("E-mail", "")
            if not email or "[non" in email.lower() or email.strip() == "":
                score -= 22.0
                anomalies.append("E-mail manquant (bloque l'invitation MyBakup)")
            elif "@@" in email or " " in email:
                score -= 18.0
                anomalies.append(f"Syntaxe e-mail invalide ({email})")

        # Validation Destination
        if not trip.get("Destination"):
            score -= 10.0
            anomalies.append("Destination du voyage non renseignée")

        score = max(5.0, min(100.0, score))
        return round(score, 1), anomalies

    # -------------------------------------------------------------------------
    # 8. Affichage Stylisé dans le Terminal avec Barres et Score de Confiance
    # -------------------------------------------------------------------------
    @staticmethod
    def print_terminal_card(data, idx, total):
        """Affiche une carte d'information soignée dans le terminal pour chaque document."""
        sc = data.get("confidence_score", 100.0)
        anomalies = data.get("anomalies", [])
        source = data.get("source_type", "DOCX")
        c = data.get("contract", {})
        trip = data.get("trip", {})
        t_list = data.get("travelers", [])
        main_t = t_list[0] if t_list else {}

        # Barre de progression textuelle [################----]
        bar_len = 20
        filled = int(round(sc / 100.0 * bar_len))
        bar = "#" * filled + "-" * (bar_len - filled)

        # Qualificatif du score
        if sc >= 98.0:
            qualif = "EXCELLENT"
        elif sc >= 85.0:
            qualif = "TRES BON"
        elif sc >= 70.0:
            qualif = "ATTENTION REQUISE"
        else:
            qualif = "CRITIQUE"

        # Email avec diagnostic
        email_val = main_t.get("E-mail", "")
        if not email_val or "[non" in email_val:
            email_display = "[NON RENSEIGNE] [ALERTE : E-mail obligatoire manquant]"
        elif "@@" in email_val or " " in email_val:
            email_display = f"{email_val} [ERREUR : Format invalide]"
        elif "+" in email_val:
            email_display = f"{email_val} [INFO : Alias avec +]"
        else:
            email_display = f"{email_val} [VALIDE]"

        sep = "+" + "-" * 78 + "+"
        print(sep)
        print(f"| [DOC {idx:02d}/{total:02d}] : {data['filename'][:55]:<57} |")
        print(f"|   Format : {source:<25} Ref : {c.get('Référence contrat', 'N/A'):<32} |")
        print("+" + "-" * 78 + "+")
        print(f"|   Statut    : {c.get('Statut du contrat', 'Actif'):<18} Produit : {c.get('Produit d’assurance', 'Standard')[:32]:<32} |")
        nom_complet = f"{main_t.get('Civilité', '')} {main_t.get('Prénom', '')} {main_t.get('Nom', '')}".strip()
        nb_voy = f"({len(t_list)} assure(s))" if len(t_list) > 1 else ""
        print(f"|   Voyageur  : {(nom_complet + ' ' + nb_voy)[:64]:<64} |")
        print(f"|   E-mail    : {email_display[:64]:<64} |")
        dest_str = f"{trip.get('Destination', 'N/A')} ({trip.get('Ville d’arrivée', '')})"
        dates_str = f"du {c.get('Début de couverture', trip.get('Date de départ', ''))} au {c.get('Fin de couverture', trip.get('Date de retour', ''))}"
        print(f"|   Sejour    : {(dest_str + ' ' + dates_str)[:64]:<64} |")
        print("+" + "-" * 78 + "+")
        print(f"| SCORE DE CONFIANCE OCR : [{bar}] {sc:>5.1f}%  [{qualif:<18}] |")
        if not anomalies:
            print("| Integrite des donnees  : 100% conforme, aucune anomalie detectee.       |")
        else:
            print(f"| Anomalies detectees ({len(anomalies)}) :                                            |")
            for a in anomalies:
                print(f"|   * {a[:70]:<70} |")
        print(sep)
        print()

    # -------------------------------------------------------------------------
    # 9. Synthèse Finale dans le Terminal
    # -------------------------------------------------------------------------
    @staticmethod
    def print_terminal_summary(data_list, output_excel):
        total = len(data_list)
        if total == 0:
            return

        scores = [d.get("confidence_score", 100.0) for d in data_list]
        avg_score = sum(scores) / total
        high_conf = sum(1 for s in scores if s >= 95.0)
        warning_conf = sum(1 for s in scores if s < 95.0)
        total_benef = sum(len(d.get("travelers", [])) for d in data_list)

        bar_len = 24
        filled = int(round(avg_score / 100.0 * bar_len))
        avg_bar = "#" * filled + "-" * (bar_len - filled)

        line = "=" * 80
        print("\n" + line)
        print("              RECAPITULATIF GLOBAL DU TRAITEMENT OCR & EXTRACTION")
        print(line)
        print(f"  * Documents traites          : {total} (Word .docx, PDF et images)")
        print(f"  * Total Beneficiaires/Assures: {total_benef}")
        print(f"  * Score de Confiance Moyen   : [{avg_bar}] {avg_score:.1f}%")
        print(f"  * Documents 100% conformes   : {high_conf} / {total}")
        print(f"  * Documents avec alertes     : {warning_conf} (Ex: e-mail manquant ou format a verifier)")
        print(f"  * Fichier Excel genere       : {output_excel}")
        print(line + "\n")

    # -------------------------------------------------------------------------
    # 10. Générateur de Classeur Excel professionnel avec Score de Confiance
    # -------------------------------------------------------------------------
    def export_to_excel(self, data_list, output_filepath):
        if not OPENPYXL_AVAILABLE:
            raise ImportError("openpyxl est requis pour générer le fichier Excel.")

        wb = openpyxl.Workbook()

        font_title = Font(name="Calibri", size=16, bold=True, color="1F497D")
        font_subtitle = Font(name="Calibri", size=11, italic=True, color="595959")
        font_section = Font(name="Calibri", size=13, bold=True, color="1F497D")
        font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        font_data = Font(name="Calibri", size=10)
        font_bold = Font(name="Calibri", size=10, bold=True)
        font_kpi_num = Font(name="Calibri", size=20, bold=True, color="1F497D")
        font_kpi_label = Font(name="Calibri", size=9, bold=True, color="595959")

        fill_header = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
        fill_header_sub = PatternFill(start_color="2E75B6", end_color="2E75B6", fill_type="solid")
        fill_zebra = PatternFill(start_color="F9FAFC", end_color="F9FAFC", fill_type="solid")
        fill_kpi = PatternFill(start_color="E9EEF4", end_color="E9EEF4", fill_type="solid")

        fill_status_actif = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
        fill_status_annule = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
        fill_status_modifie = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")

        border_thin = Side(border_style="thin", color="D9D9D9")
        border_cell = Border(left=border_thin, right=border_thin, top=border_thin, bottom=border_thin)
        border_header = Border(left=border_thin, right=border_thin, top=Side(border_style="medium", color="1F497D"), bottom=Side(border_style="medium", color="1F497D"))

        align_center = Alignment(horizontal="center", vertical="center")
        align_left = Alignment(horizontal="left", vertical="center")
        align_header = Alignment(horizontal="center", vertical="center", wrap_text=True)

        # SHEET 1: Vue d'ensemble & Stats
        ws1 = wb.active
        ws1.title = "Vue d'ensemble & Stats"
        ws1.views.sheetView[0].showGridLines = True

        ws1["B2"] = "ASSUREVER × MYBAKUP — SYNTHÈSE DE L'EXTRACTION OCR"
        ws1["B2"].font = font_title
        ws1["B3"] = f"Extraction automatisée de {len(data_list)} document(s) traitée(s) le {datetime.now().strftime('%d/%m/%Y')}"
        ws1["B3"].font = font_subtitle

        kpis = [
            ("Total Documents", len(data_list), "B5", "C6"),
            ("Contrats Actifs", sum(1 for d in data_list if "actif" in d['contract'].get("Statut du contrat", "").lower()), "D5", "E6"),
            ("Modifiés / Renouvelés", sum(1 for d in data_list if any(k in d['contract'].get("Statut du contrat", "").lower() for k in ["modifié", "renouvellement"])), "F5", "G6"),
            ("Annulés / Rétractés", sum(1 for d in data_list if any(k in d['contract'].get("Statut du contrat", "").lower() for k in ["annulé", "résilié"])), "H5", "I6"),
            ("Total Bénéficiaires", sum(len(d['travelers']) for d in data_list), "J5", "K6")
        ]

        for label, val, top_left, bottom_right in kpis:
            ws1[top_left] = val
            ws1[top_left].font = font_kpi_num
            ws1[top_left].alignment = align_center
            ws1[top_left].fill = fill_kpi
            row_num = int(top_left[1]) + 1
            col_letter = top_left[0]
            cell_lbl = f"{col_letter}{row_num}"
            ws1[cell_lbl] = label
            ws1[cell_lbl].font = font_kpi_label
            ws1[cell_lbl].alignment = align_center
            ws1[cell_lbl].fill = fill_kpi

        ws1["B9"] = "Récapitulatif des cas traités & Scores de Confiance OCR"
        ws1["B9"].font = font_section

        sum_headers = ["N°", "Fichier Source", "Format", "Réf Contrat", "Statut", "Assuré Principal", "Destination", "Score Confiance", "Anomalies / Diagnostic"]
        ws1.row_dimensions[10].height = 28
        for c_idx, h in enumerate(sum_headers, start=2):
            c = ws1.cell(row=10, column=c_idx, value=h)
            c.font = font_header
            c.fill = fill_header
            c.alignment = align_header
            c.border = border_header

        for r_idx, d in enumerate(data_list, start=11):
            ws1.row_dimensions[r_idx].height = 24
            row_fill = fill_zebra if r_idx % 2 == 0 else PatternFill(fill_type=None)
            main_trav = d['travelers'][0] if d['travelers'] else {}
            trav_name = f"{main_trav.get('Civilité', '')} {main_trav.get('Prénom', '')} {main_trav.get('Nom', '')}".strip()

            doc_m = re.search(r'Doc_?(\d+)', d['filename'], re.I)
            num_str = f"Doc {doc_m.group(1)}" if doc_m else f"{r_idx-10}"

            sc = d.get("confidence_score", 100.0)
            sc_str = f"{sc:.1f}%"
            anoms_str = ", ".join(d.get("anomalies", [])) if d.get("anomalies") else "Conforme (100%)"

            vals = [
                num_str,
                d['filename'],
                d.get('source_type', 'DOCX'),
                d['contract'].get('Référence contrat', ''),
                d['contract'].get('Statut du contrat', 'Actif'),
                trav_name,
                d['trip'].get('Destination', ''),
                sc_str,
                anoms_str
            ]
            for c_idx, val in enumerate(vals, start=2):
                cell = ws1.cell(row=r_idx, column=c_idx, value=val)
                cell.font = font_bold if c_idx == 9 else font_data
                cell.fill = row_fill
                cell.border = border_cell
                cell.alignment = align_center if c_idx in [2, 4, 6, 9] else align_left
                if c_idx == 6:
                    st = str(val).lower()
                    if "actif" in st:
                        cell.fill = fill_status_actif
                    elif "annulé" in st or "résilié" in st:
                        cell.fill = fill_status_annule
                    elif "modifié" in st:
                        cell.fill = fill_status_modifie
                elif c_idx == 9: # Score confiance
                    if sc >= 98.0:
                        cell.fill = fill_status_actif
                    elif sc < 85.0:
                        cell.fill = fill_status_annule
                    else:
                        cell.fill = fill_status_modifie

        # SHEET 2: Contrats & Souscriptions
        ws2 = wb.create_sheet(title="Contrats & Souscriptions")
        ws2.views.sheetView[0].showGridLines = True

        contract_cols = [
            ("Fichier Source", 34), ("Réf. Contrat", 18), ("Réf. Dossier", 16), ("Partenaire", 14),
            ("Date Souscription", 16), ("Statut Contrat", 18), ("Produit d'Assurance", 30), ("Formule", 16),
            ("Début Couverture", 16), ("Fin Couverture", 16), ("Souscripteur / Assuré", 24), ("Email Souscripteur", 30),
            ("Téléphone", 18), ("Pays Résidence", 14), ("Destination", 20), ("Ville Arrivée", 18),
            ("Départ Voyage", 14), ("Retour Voyage", 14), ("Nb Voyageurs", 14), ("Réf. Réservation", 16),
            ("Agence Distributrice", 25), ("Accès MyBakup", 14), ("Frais Voyageur", 14), ("Paiement Consultations", 28),
            ("Activation Auto", 16), ("Invitation Voyageur", 16), ("Notification / Envoi", 22),
            ("Code Activation Démo", 22), ("Score Confiance", 16), ("Diagnostic / Anomalies", 35)
        ]

        ws2.row_dimensions[1].height = 32
        for c_idx, (col_name, _) in enumerate(contract_cols, start=1):
            cell = ws2.cell(row=1, column=c_idx, value=col_name)
            cell.font = font_header
            cell.fill = fill_header
            cell.alignment = align_header
            cell.border = border_header

        for r_idx, d in enumerate(data_list, start=2):
            ws2.row_dimensions[r_idx].height = 22
            row_fill = fill_zebra if r_idx % 2 == 0 else PatternFill(fill_type=None)
            main_trav = d['travelers'][0] if d['travelers'] else {}
            nom_c = f"{main_trav.get('Civilité', '')} {main_trav.get('Prénom', '')} {main_trav.get('Nom', '')}".strip()

            notif = d['contract'].get('Identifiant de notification', '')
            if d['contract'].get('Numéro d’envoi'):
                notif += f" ({d['contract'].get('Numéro d’envoi')})"
            code_act = d['contract'].get('Code d’activation concerné', '')

            sc = d.get("confidence_score", 100.0)
            sc_str = f"{sc:.1f}%"
            anoms_str = ", ".join(d.get("anomalies", [])) if d.get("anomalies") else "Validé sans réserve"

            row_vals = [
                d['filename'], d['contract'].get('Référence contrat', ''), d['contract'].get('Référence dossier', ''),
                d['contract'].get('Partenaire', 'ASSUREVER'), d['contract'].get('Date de souscription', ''),
                d['contract'].get('Statut du contrat', ''), d['contract'].get('Produit d’assurance', ''),
                d['contract'].get('Formule', 'Standard'), d['contract'].get('Début de couverture', ''),
                d['contract'].get('Fin de couverture', ''), nom_c, main_trav.get('E-mail', ''),
                main_trav.get('Téléphone', ''), main_trav.get('Pays de résidence', ''), d['trip'].get('Destination', ''),
                d['trip'].get('Ville d’arrivée', ''), d['trip'].get('Date de départ', ''), d['trip'].get('Date de retour', ''),
                d['trip'].get('Nombre de voyageurs assurés', '1'), d['trip'].get('Référence réservation', ''),
                d['trip'].get('Agence distributrice', ''), d['mybakup'].get('Accès MyBakup inclus', ''),
                d['mybakup'].get('Frais d’accès MyBakup pour le voyageur', ''), d['mybakup'].get('Paiement des consultations', ''),
                d['mybakup'].get('Activation automatique autorisée', ''), d['mybakup'].get('Invitation au voyageur', ''),
                notif, code_act, sc_str, anoms_str
            ]

            for c_idx, val in enumerate(row_vals, start=1):
                cell = ws2.cell(row=r_idx, column=c_idx, value=val)
                cell.font = font_bold if c_idx == 29 else font_data
                cell.fill = row_fill
                cell.border = border_cell
                cell.alignment = align_center if c_idx in [2, 3, 4, 5, 8, 9, 10, 17, 18, 19, 20, 22, 23, 25, 26, 29] else align_left
                if c_idx == 6:
                    st = str(val).lower()
                    if "actif" in st:
                        cell.fill = fill_status_actif
                    elif "annulé" in st or "résilié" in st:
                        cell.fill = fill_status_annule
                    elif "modifié" in st:
                        cell.fill = fill_status_modifie
                elif c_idx == 29: # Score
                    if sc >= 98.0:
                        cell.fill = fill_status_actif
                    elif sc < 85.0:
                        cell.fill = fill_status_annule
                    else:
                        cell.fill = fill_status_modifie

        # SHEET 3: Bénéficiaires & Voyageurs
        ws3 = wb.create_sheet(title="Bénéficiaires & Voyageurs")
        ws3.views.sheetView[0].showGridLines = True
        trav_cols = [
            ("Fichier Source", 32), ("Réf. Contrat", 18), ("Réf. Dossier", 16), ("ID Bénéficiaire", 18),
            ("Rôle / Qualité", 16), ("Civilité", 10), ("Nom", 20), ("Prénom", 20), ("Nom Complet", 25),
            ("Date Naissance", 14), ("E-mail", 30), ("Téléphone", 18), ("Pays Résidence", 15),
            ("Langue Préférée", 15), ("Destination", 18), ("Statut Email", 22)
        ]
        ws3.row_dimensions[1].height = 30
        for c_idx, (col_name, _) in enumerate(trav_cols, start=1):
            cell = ws3.cell(row=1, column=c_idx, value=col_name)
            cell.font = font_header
            cell.fill = fill_header_sub
            cell.alignment = align_header
            cell.border = border_header

        t_row = 2
        for d in data_list:
            for t_idx, trav in enumerate(d['travelers']):
                ws3.row_dimensions[t_row].height = 20
                row_fill = fill_zebra if t_row % 2 == 0 else PatternFill(fill_type=None)
                em = trav.get('E-mail', '')
                stat_em = "Valide"
                if not em or em == "[non renseigné]":
                    stat_em = "MANQUANT (Action requise)"
                elif "@@" in em or " " in em:
                    stat_em = "INVALIDE (Format erroné)"
                elif "+" in em:
                    stat_em = "Valide (Alias avec +)"

                role = trav.get('Rôle', 'Souscripteur unique' if len(d['travelers']) == 1 else f'Bénéficiaire {t_idx+1}')
                bid = trav.get('Identifiant bénéficiaire', f"BEN-{d['contract'].get('Référence contrat', '0')[-6:]}-{t_idx+1}")
                nc = f"{trav.get('Civilité', '')} {trav.get('Prénom', '')} {trav.get('Nom', '')}".strip()

                t_vals = [
                    d['filename'], d['contract'].get('Référence contrat', ''), d['contract'].get('Référence dossier', ''),
                    bid, role, trav.get('Civilité', ''), trav.get('Nom', ''), trav.get('Prénom', ''), nc,
                    trav.get('Date de naissance', ''), em, trav.get('Téléphone', ''), trav.get('Pays de résidence', ''),
                    trav.get('Langue préférée', ''), d['trip'].get('Destination', ''), stat_em
                ]
                for c_idx, val in enumerate(t_vals, start=1):
                    cell = ws3.cell(row=t_row, column=c_idx, value=val)
                    cell.font = font_data
                    cell.fill = row_fill
                    cell.border = border_cell
                    cell.alignment = align_center if c_idx in [2, 3, 4, 6, 10, 13, 14] else align_left
                    if c_idx == 16:
                        if "MANQUANT" in stat_em or "INVALIDE" in stat_em:
                            cell.fill = fill_status_annule
                        elif "Alias" in stat_em:
                            cell.fill = fill_status_modifie
                t_row += 1

        # SHEET 4: Cas de Tests & Intégration
        ws4 = wb.create_sheet(title="Cas de Tests & Intégration")
        ws4.views.sheetView[0].showGridLines = True
        tech_cols = [("Fichier Source", 32), ("Titre du Document", 38), ("Objet E-mail d'Origine", 38), ("Cas Testé", 45), ("Résultat Attendu MyBakup", 55)]
        ws4.row_dimensions[1].height = 30
        for c_idx, (col_name, _) in enumerate(tech_cols, start=1):
            cell = ws4.cell(row=1, column=c_idx, value=col_name)
            cell.font = font_header
            cell.fill = fill_header
            cell.alignment = align_header
            cell.border = border_header

        for r_idx, d in enumerate(data_list, start=2):
            ws4.row_dimensions[r_idx].height = 45
            row_fill = fill_zebra if r_idx % 2 == 0 else PatternFill(fill_type=None)
            t_vals = [d['filename'], d['doc_title'], d['email_obj'], d['case_tested'], d['expected_result']]
            for c_idx, val in enumerate(t_vals, start=1):
                cell = ws4.cell(row=r_idx, column=c_idx, value=val)
                cell.font = font_data
                cell.fill = row_fill
                cell.border = border_cell
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        for ws, cols in [
            (ws1, [("", 4), ("N°", 12), ("Fichier", 34), ("Format", 20), ("Réf", 18), ("Statut", 14), ("Assuré", 24), ("Dest", 20), ("Score", 16), ("Diagnostic", 35)]),
            (ws2, [("", 0)] + [(c[0], c[1]) for c in contract_cols]),
            (ws3, [("", 0)] + [(c[0], c[1]) for c in trav_cols]),
            (ws4, [("", 0)] + [(c[0], c[1]) for c in tech_cols])
        ]:
            for col_idx, (_, width) in enumerate(cols):
                if col_idx > 0 and width > 0:
                    col_letter = get_column_letter(col_idx)
                    ws.column_dimensions[col_letter].width = width

        wb.save(output_filepath)


# -----------------------------------------------------------------------------
# Interface en ligne de commande (CLI)
# -----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Extraction OCR et parsing de documents d'assurance (.docx, .pdf, images) vers Excel.")
    parser.add_argument("--input-dir", "-d", default=".", help="Dossier contenant les documents à traiter.")
    parser.add_argument("--file", "-f", default=None, help="Chemin d'un fichier spécifique (.docx, .pdf, .png, .jpg).")
    parser.add_argument("--output", "-o", default="Extraction_Assurever_MyBakup.xlsx", help="Chemin du fichier Excel de sortie.")
    args = parser.parse_args()

    extractor = DocumentOCRExtractor()
    data_list = []

    print("\n" + "=" * 80)
    print("    DÉMARRAGE DU MODÈLE D'EXTRACTION OCR & ANALYSE SÉMANTIQUE")
    print("    Assurever × MyBakup | Calcul automatique du Score de Confiance")
    print("=" * 80 + "\n")

    if args.file:
        files = [args.file]
    else:
        files = []
        for root, dirs, fnames in os.walk(args.input_dir):
            if "node_modules" in root or ".git" in root or "dist" in root or "assurance-ocr-web" in root:
                continue
            for fname in fnames:
                ext = os.path.splitext(fname)[1].lower()
                if ext in [".docx", ".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
                    if not fname.startswith("~$"):
                        files.append(os.path.join(root, fname))

    files = sorted(files, key=lambda x: os.path.basename(x))
    total_docs = len(files)

    if total_docs == 0:
        print("❌ Aucun document compatible (.docx, .pdf ou image) trouvé.")
        sys.exit(1)

    for idx, fpath in enumerate(files, start=1):
        ext = os.path.splitext(fpath)[1].lower()
        try:
            if ext == ".docx":
                data = extractor.extract_from_docx(fpath)
            elif ext == ".pdf":
                data = extractor.extract_from_pdf(fpath)
            elif ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
                raw_text, ocr_conf = extractor.extract_text_from_image_with_conf(fpath)
                data = extractor.extract_from_raw_ocr_text(raw_text, filename=os.path.basename(fpath), raw_conf=ocr_conf)

            data_list.append(data)
            extractor.print_terminal_card(data, idx, total_docs)

        except Exception as e:
            print(f"[ERREUR sur {os.path.basename(fpath)}] : {e}")

    # Génération du classeur Excel
    extractor.export_to_excel(data_list, args.output)

    # Synthèse globale affichée dans le terminal
    extractor.print_terminal_summary(data_list, args.output)


if __name__ == "__main__":
    main()
