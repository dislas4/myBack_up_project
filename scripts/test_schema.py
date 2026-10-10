from src.schema.contract import AssuranceContract, FieldValue, Garantie
import json

c = AssuranceContract(
    assureur=FieldValue(valeur='AXA', confiance=0.94, page=1, statut='extrait'),
    type_contrat=FieldValue(valeur='Voyage international', confiance=0.88),
    dates={
        'debut': FieldValue(valeur='2026-01-01', confiance=0.92),
        'fin':   FieldValue(valeur='2026-12-31', confiance=0.92),
    },
    zone=FieldValue(valeur='Monde entier', confiance=0.80),
    garanties=[
        Garantie(
            nom='Frais medicaux',
            plafond=FieldValue(valeur=100000, devise='EUR', confiance=0.90),
            franchise=FieldValue(valeur=0, devise='EUR', confiance=0.85),
            exclusions=['Sports extremes'],
        )
    ],
)
print(c.model_dump_json(indent=2))
