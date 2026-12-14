"""
Extracteur Bronze pour la table `dbo.Contrats_Assurance`.
Conserve les données brutes sans aucune transformation métier.
"""

from __future__ import annotations

from typing import Iterator, Optional

import pandas as pd

from config.settings import BATCH_SIZE
from extraction.base_extractor import extract_table_in_chunks

CONTRACTS_COLUMNS = [
    "[id_contrat]",
    "[id_document]",
    "[reference_contrat]",
    "[reference_dossier]",
    "[partenaire]",
    "[date_souscription]",
    "[produit_assurance]",
    "[statut_contrat]",
    "[formule]",
    "[debut_couverture]",
    "[fin_couverture]",
    "[anciennes_dates_couverture]",
    "[nouvelles_dates_couverture]",
    "[date_modification]",
    "[date_annulation]",
    "[motif_annulation]",
    "[date_retractation]",
    "[code_activation_concerne]",
    "[date_envoi_code]",
    "[expiration_code]",
    "[type_demande]",
    "[duree_maximale_par_voyage]",
    "[identifiant_notification]",
    "[numero_envoi]",
    "[nombre_beneficiaires]",
]


def extract_contracts(
    batch_id: str,
    last_id: Optional[int] = None,
    chunk_size: int = BATCH_SIZE,
) -> Iterator[pd.DataFrame]:
    """Extrait `dbo.Contrats_Assurance` par lots."""
    return extract_table_in_chunks(
        table_name="Contrats_Assurance",
        columns=CONTRACTS_COLUMNS,
        pk_column="id_contrat",
        batch_id=batch_id,
        last_pk_value=last_id,
        chunk_size=chunk_size,
    )
