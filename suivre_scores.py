"""
=============================================================================
OUTIL TERMINAL DE SUIVI DES SCORES DE CONFIANCE OCR EN TEMPS RÉEL
Assurever × MyBakup
=============================================================================
Commandes d'utilisation :
  python suivre_scores.py          -> Affiche le tableau des scores de tous les documents
  python suivre_scores.py --watch  -> Mode surveillance continue (détecte tout nouveau fichier)
  python suivre_scores.py --file X -> Affiche le détail et score d'un fichier spécifique
"""

import os
import sys
import time
import argparse
import re

# Forcer l'encodage UTF-8 sous Windows
if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        if hasattr(sys.stderr, 'reconfigure'):
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, WORKSPACE_DIR)

from ocr_extractor_model import DocumentOCRExtractor


def format_progress_bar(score, width=16):
    filled = int(round(score / 100.0 * width))
    return "#" * filled + "-" * (width - filled)


def get_all_documents(extractor):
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
    data_list = []

    for idx, fpath in enumerate(all_files, start=1):
        ext = os.path.splitext(fpath)[1].lower()
        fname = os.path.basename(fpath)
        try:
            if ext == ".docx":
                d = extractor.extract_from_docx(fpath)
            elif ext == ".pdf":
                d = extractor.extract_from_pdf(fpath)
            else:
                raw_text, ocr_conf = extractor.extract_text_from_image_with_conf(fpath)
                d = extractor.extract_from_raw_ocr_text(raw_text, filename=fname, raw_conf=ocr_conf)

            m = re.search(r'Doc_?(\d+)', fname, re.I)
            d["id"] = m.group(1) if m else str(idx).zfill(2)
            data_list.append(d)
        except Exception as e:
            print(f"[Erreur sur {fname}] : {e}")

    return data_list


def display_scores_table(data_list):
    total = len(data_list)
    if total == 0:
        print("Aucun document trouve dans le dossier.")
        return

    line = "+" + "-" * 6 + "+" + "-" * 36 + "+" + "-" * 18 + "+" + "-" * 20 + "+" + "-" * 22 + "+" + "-" * 26 + "+"
    print("\n" + "=" * 114)
    print("             TABLEAU DE BORD DES SCORES DE CONFIANCE OCR (ASSUREVER x MYBAKUP)")
    print("=" * 114)
    print(line)
    print(f"| {'N°':<4} | {'Nom du Fichier Source':<34} | {'Ref. Contrat':<16} | {'Assure Principal':<18} | {'Score de Confiance':<20} | {'Diagnostic Integrite':<24} |")
    print(line)

    scores = []
    for d in data_list:
        sc = d.get("confidence_score", 100.0)
        scores.append(sc)
        bar = format_progress_bar(sc, width=10)

        main_t = d["travelers"][0] if d["travelers"] else {}
        nom = f"{main_t.get('Prenom', '')} {main_t.get('Nom', '')}".strip() or "N/A"
        ref_c = d["contract"].get("Référence contrat", "N/A")

        if sc >= 98.0:
            status_text = "EXCELLENT (100%)"
        elif sc >= 85.0:
            status_text = "BON"
        else:
            status_text = "ALERTE REQUISE"

        anom_preview = d["anomalies"][0] if d.get("anomalies") else "Conforme sans reserve"

        print(f"| {d['id']:<4} | {d['filename'][:34]:<34} | {ref_c[:16]:<16} | {nom[:18]:<18} | [{bar}] {sc:>5.1f}% | {anom_preview[:24]:<24} |")

    print(line)

    avg_score = sum(scores) / len(scores) if scores else 0.0
    high_count = sum(1 for s in scores if s >= 98.0)
    alert_count = sum(1 for s in scores if s < 95.0)
    avg_bar = format_progress_bar(avg_score, width=15)

    print(f"  Total Documents : {total:<4} | Score Moyen : [{avg_bar}] {avg_score:.1f}% | 100% Conformes : {high_count} | Alertes : {alert_count}")
    print("=" * 114 + "\n")


def watch_mode(extractor, interval=3):
    print("\n" + "=" * 80)
    print("  MODE SURVEILLANCE ACTIVE DU SCORE OCR (Temps Réel)")
    print("  Déposez un nouveau fichier PDF ou Word dans le dossier pour voir son score !")
    print("  Pour quitter, appuyez sur Ctrl + C.")
    print("=" * 80 + "\n")

    seen_files = {}

    while True:
        try:
            supported_exts = [".docx", ".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"]
            current_files = {}

            for root, dirs, files in os.walk(WORKSPACE_DIR):
                if "node_modules" in root or ".git" in root or "dist" in root or "assurance-ocr-web" in root:
                    continue
                for f in files:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in supported_exts and not f.startswith("~$"):
                        full_p = os.path.join(root, f)
                        current_files[full_p] = os.path.getmtime(full_p)

            # Detect new or modified files
            for fpath, mtime in current_files.items():
                if fpath not in seen_files or seen_files[fpath] != mtime:
                    fname = os.path.basename(fpath)
                    ext = os.path.splitext(fname)[1].lower()
                    print(f"\n>>> [NOUVEAU FICHIER DETECTE] : {fname}")
                    print("    Analyse OCR et evaluation de la confiance en cours...")

                    try:
                        if ext == ".docx":
                            d = extractor.extract_from_docx(fpath)
                        elif ext == ".pdf":
                            d = extractor.extract_from_pdf(fpath)
                        else:
                            raw_text, ocr_conf = extractor.extract_text_from_image_with_conf(fpath)
                            d = extractor.extract_from_raw_ocr_text(raw_text, filename=fname, raw_conf=ocr_conf)

                        extractor.print_terminal_card(d, 1, 1)
                    except Exception as e:
                        print(f"    [Erreur d'analyse] : {e}")

                    seen_files[fpath] = mtime

            # Handle deleted files
            for old_p in list(seen_files.keys()):
                if old_p not in current_files:
                    del seen_files[old_p]

            time.sleep(interval)
        except KeyboardInterrupt:
            print("\nFin de la surveillance.")
            break


def main():
    parser = argparse.ArgumentParser(description="Suivi du score de confiance OCR des documents.")
    parser.add_argument("--watch", "-w", action="store_true", help="Surveille le dossier en continu.")
    parser.add_argument("--file", "-f", default=None, help="Affiche le score d'un fichier spécifique.")
    args = parser.parse_args()

    extractor = DocumentOCRExtractor()

    if args.file:
        fpath = args.file
        if not os.path.isabs(fpath):
            fpath = os.path.join(WORKSPACE_DIR, fpath)
        ext = os.path.splitext(fpath)[1].lower()
        if ext == ".docx":
            d = extractor.extract_from_docx(fpath)
        elif ext == ".pdf":
            d = extractor.extract_from_pdf(fpath)
        else:
            raw_text, ocr_conf = extractor.extract_text_from_image_with_conf(fpath)
            d = extractor.extract_from_raw_ocr_text(raw_text, filename=os.path.basename(fpath), raw_conf=ocr_conf)
        extractor.print_terminal_card(d, 1, 1)

    elif args.watch:
        watch_mode(extractor)
    else:
        docs = get_all_documents(extractor)
        display_scores_table(docs)


if __name__ == "__main__":
    main()

