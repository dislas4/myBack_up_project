"""
Extracteur Bronze pour la table `dbo.Services_MyBakup`.
Conserve les données brutes sans aucune transformation métier.
"""

from __future__ import annotations

from typing import Iterator, Optional

import pandas as pd

from config.settings import BATCH_SIZE
from extraction.base_extractor import extract_table_in_chunks

SERVICES_COLUMNS = [
    "[id_service]",
    "[id_contrat]",
    "[acces_inclus]",
    "[frais_acces]",
    "[paiement_consultations]",
    "[activation_automatique]",
    "[invitation_voyageur]",
]


def extract_services(
    batch_id: str,
    last_id: Optional[int] = None,
    chunk_size: int = BATCH_SIZE,
) -> Iterator[pd.DataFrame]:
    """Extrait `dbo.Services_MyBakup` par lots."""
    return extract_table_in_chunks(
        table_name="Services_MyBakup",
        columns=SERVICES_COLUMNS,
        pk_column="id_service",
        batch_id=batch_id,
        last_pk_value=last_id,
        chunk_size=chunk_size,
    )
