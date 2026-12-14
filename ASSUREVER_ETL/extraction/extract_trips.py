"""
Extracteur Bronze pour la table `dbo.Voyages`.
Conserve les données brutes sans aucune transformation métier.
"""

from __future__ import annotations

from typing import Iterator, Optional

import pandas as pd

from config.settings import BATCH_SIZE
from extraction.base_extractor import extract_table_in_chunks

TRIPS_COLUMNS = [
    "[id_voyage]",
    "[id_contrat]",
    "[destination]",
    "[ville_arrivee]",
    "[date_depart]",
    "[date_retour]",
    "[nombre_voyageurs]",
    "[agence_distributrice]",
    "[reference_reservation]",
]


def extract_trips(
    batch_id: str,
    last_id: Optional[int] = None,
    chunk_size: int = BATCH_SIZE,
) -> Iterator[pd.DataFrame]:
    """Extrait `dbo.Voyages` par lots."""
    return extract_table_in_chunks(
        table_name="Voyages",
        columns=TRIPS_COLUMNS,
        pk_column="id_voyage",
        batch_id=batch_id,
        last_pk_value=last_id,
        chunk_size=chunk_size,
    )
