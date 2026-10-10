from __future__ import annotations
from datetime import date
from typing import Literal, Optional, Union
from uuid import UUID, uuid4
from pydantic import BaseModel, Field

Statut = Literal['extrait', 'ambigu', 'absent', 'a_valider']


class FieldValue(BaseModel):
    valeur: Optional[Union[str, float, int, bool]] = None
    unite: Optional[str] = None
    devise: Optional[str] = None
    page: Optional[int] = None
    section: Optional[str] = None
    confiance: float = Field(ge=0.0, le=1.0, default=0.0)
    statut: Statut = 'absent'


class Assure(BaseModel):
    nom: FieldValue = Field(default_factory=FieldValue)
    prenom: FieldValue = Field(default_factory=FieldValue)
    numero_assure: FieldValue = Field(default_factory=FieldValue)
    date_naissance: FieldValue = Field(default_factory=FieldValue)
    email: FieldValue = Field(default_factory=FieldValue)
    telephone: FieldValue = Field(default_factory=FieldValue)
    adresse: FieldValue = Field(default_factory=FieldValue)


class Garantie(BaseModel):
    nom: str
    plafond: Optional[FieldValue] = None
    franchise: Optional[FieldValue] = None
    exclusions: list[str] = []
    statut: Statut = 'extrait'


class Procedures(BaseModel):
    autorisation_prealable: Optional[bool] = None
    reseau_soins: Optional[str] = None
    tiers_payant: Optional[bool] = None


class AssuranceContract(BaseModel):
    document_id: UUID = Field(default_factory=uuid4)

    # Assure
    assure: Assure = Field(default_factory=Assure)

    # Contrat
    assureur: FieldValue = Field(default_factory=FieldValue)
    type_contrat: FieldValue = Field(default_factory=FieldValue)
    numero_contrat: FieldValue = Field(default_factory=FieldValue)
    date_debut: FieldValue = Field(default_factory=FieldValue)
    date_fin: FieldValue = Field(default_factory=FieldValue)
    zone: FieldValue = Field(default_factory=FieldValue)

    # Garanties
    garanties: list[Garantie] = []
    procedures: Procedures = Procedures()

    statut_global: Statut = 'a_valider'
    source_fichier: Optional[str] = None