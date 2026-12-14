"""
Extracteur Bronze pour la table `dbo.Documents_Fichiers`.
Exclut volontairement la colonne binaire `fichier_binaire` pour éviter
toute surcharge mémoire dans Pandas tout en conservant sa taille.
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterator, Optional

import pandas as pd

from config.settings import BATCH_SIZE
from extraction.base_extractor import extract_table_in_chunks

DOCUMENTS_COLUMNS = [
    "[id_document]",
    "[nom_fichier]",
    "[numero_doc]",
    "[type_fichier]",
    "[score_confiance]",
    "[qualite_ocr]",
    "[titre_document]",
    "[cas_teste]",
    "[resultat_attendu]",
    "[objet_email]",
    "[taille_fichier_octets]",
    "DATALENGTH([fichier_binaire]) AS [taille_binaire_detectee]",
    "[date_import]",
]


def extract_documents(
    batch_id: str,
    last_id: Optional[int] = None,
    last_date_import: Optional[datetime] = None,
    chunk_size: int = BATCH_SIZE,
) -> Iterator[pd.DataFrame]:
    """Extrait `dbo.Documents_Fichiers` par lots sans charger `fichier_binaire`."""
    return extract_table_in_chunks(
        table_name="Documents_Fichiers",
        columns=DOCUMENTS_COLUMNS,
        pk_column="id_document",
        batch_id=batch_id,
        last_pk_value=last_id,
        last_date_import=last_date_import,
        date_column="date_import",
        chunk_size=chunk_size,
    )
