"""
Extracteur Bronze pour la table `dbo.Voyageurs_Beneficiaires`.
Conserve les données brutes sans aucune transformation ni anonymisation.
"""

from __future__ import annotations

from typing import Iterator, Optional

import pandas as pd

from config.settings import BATCH_SIZE
from extraction.base_extractor import extract_table_in_chunks

TRAVELERS_COLUMNS = [
    "[id_voyageur]",
    "[id_contrat]",
    "[id_document]",
    "[identifiant_beneficiaire]",
    "[role_voyageur]",
    "[civilite]",
    "[nom]",
    "[prenom]",
    "[nom_complet]",
    "[date_naissance]",
    "[email]",
    "[statut_email]",
    "[telephone]",
    "[pays_residence]",
    "[langue_preferee]",
]


def extract_travelers(
    batch_id: str,
    last_id: Optional[int] = None,
    chunk_size: int = BATCH_SIZE,
) -> Iterator[pd.DataFrame]:
    """Extrait `dbo.Voyageurs_Beneficiaires` par lots."""
    return extract_table_in_chunks(
        table_name="Voyageurs_Beneficiaires",
        columns=TRAVELERS_COLUMNS,
        pk_column="id_voyageur",
        batch_id=batch_id,
        last_pk_value=last_id,
        chunk_size=chunk_size,
    )
