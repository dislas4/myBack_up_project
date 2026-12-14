-- =============================================================================
-- ASSUREVER DATA WAREHOUSE — PHASE 7 : DATASETS MACHINE LEARNING (`ml.*`)
-- Base cible : ASSUREVER_DWH
-- Règles strictes : zéro data leakage, séparation features / cibles.
-- =============================================================================

-- 1. Features prédiction d'annulation / rétractation
-- Exclut strictement : date_annulation, motif_annulation, date_retractation,
-- date_modification et statut_contrat final des variables explicatives.
CREATE OR ALTER VIEW ml.Features_Annulation AS
WITH Principal_Traveler AS (
    SELECT
        id_contrat,
        MAX(pays_residence) AS pays_residence_principal,
        COUNT(*) AS nb_voyageurs_nominatifs,
        SUM(CAST(email_valide AS INT)) AS nb_emails_valides,
        SUM(CAST(est_mineur AS INT)) AS nb_mineurs
    FROM silver.Voyageurs_Nettoyes
    GROUP BY id_contrat
)
SELECT
    -- Identifiant technique (clé de jointure uniquement, non feature)
    c.id_contrat,
    -- Variables explicatives disponibles à la souscription (aucun leakage)
    c.partenaire,
    c.formule,
    DATEDIFF(DAY, c.debut_couverture, c.fin_couverture) + 1                AS duree_couverture_jours,
    DATEDIFF(DAY, c.date_souscription, c.debut_couverture)                 AS delai_souscription_couverture_jours,
    MONTH(c.date_souscription)                                             AS mois_souscription,
    DATEPART(QUARTER, c.date_souscription)                                 AS trimestre_souscription,
    c.nombre_beneficiaires,
    t.destination,
    t.est_voyage_annuel,
    t.duree_sejour_jours,
    t.nombre_voyageurs,
    t.agence_distributrice,
    COALESCE(pt.pays_residence_principal, 'Inconnu')                       AS pays_residence_principal,
    COALESCE(pt.nb_voyageurs_nominatifs, 0)                                AS nb_voyageurs_nominatifs,
    COALESCE(pt.nb_emails_valides, 0)                                      AS nb_emails_valides,
    COALESCE(pt.nb_mineurs, 0)                                             AS nb_mineurs,
    d.score_confiance                                                      AS score_confiance_ocr,
    -- Variable cible séparée (1 = Annulé ou Résilié par rétractation, 0 = Non annulé)
    CASE
        WHEN c.statut_contrat IN ('Annulé', 'Résilié (rétractation)') THEN 1
        ELSE 0
    END                                                                    AS target_annule_ou_retracte
FROM silver.Contrats_Nettoyes c
INNER JOIN silver.Documents_Nettoyes d ON c.id_document = d.id_document
LEFT JOIN silver.Voyages_Nettoyes t    ON c.id_contrat = t.id_contrat
LEFT JOIN Principal_Traveler pt        ON c.id_contrat = pt.id_contrat
WHERE d.est_hors_perimetre_assurance = 0
  AND c.est_doublon_contrat = 0;
GO

-- 2. Features Qualité Documentaire & OCR
CREATE OR ALTER VIEW ml.Features_Documents AS
SELECT
    d.id_document,
    -- Variables explicatives disponibles à l'ingestion du fichier
    d.type_fichier,
    d.taille_fichier_octets,
    d.taille_binaire_detectee,
    LEN(COALESCE(d.nom_fichier, ''))                                       AS longueur_nom_fichier,
    LEN(COALESCE(d.objet_email, ''))                                       AS longueur_objet_email,
    DATEPART(HOUR, d.date_import)                                          AS heure_import,
    DATEPART(WEEKDAY, d.date_import)                                       AS jour_semaine_import,
    -- Variables cibles séparées
    d.score_confiance                                                      AS target_score_confiance,
    CAST(d.necessite_verification_manuelle AS INT)                         AS target_verification_manuelle,
    CAST(d.est_hors_perimetre_assurance AS INT)                            AS target_hors_perimetre
FROM silver.Documents_Nettoyes d;
GO

-- 3. Features Qualité & Joignabilité Voyageurs (pseudonymisées)
CREATE OR ALTER VIEW ml.Features_Voyageurs AS
SELECT
    v.id_voyageur,
    v.id_contrat,
    -- Features
    v.role_voyageur,
    v.civilite,
    CAST(v.est_mineur AS INT)                                              AS est_mineur,
    v.pays_residence,
    v.langue_preferee,
    c.formule                                                              AS formule_contrat,
    t.destination                                                          AS destination_voyage,
    t.nombre_voyageurs                                                     AS nombre_voyageurs_sejour,
    -- Cibles séparées
    CAST(v.email_valide AS INT)                                            AS target_email_valide,
    v.statut_email                                                         AS target_statut_email
FROM silver.Voyageurs_Nettoyes v
INNER JOIN silver.Contrats_Nettoyes c ON v.id_contrat = c.id_contrat
LEFT JOIN silver.Voyages_Nettoyes t   ON c.id_contrat = t.id_contrat
WHERE c.est_doublon_contrat = 0;
GO

-- 4. Features Éligibilité & Configuration MyBakup
-- Note : En l'absence d'historique d'envoi/activation réelle dans les sources,
-- la cible représente l'éligibilité technique à l'invitation (et non l'activation réelle).
CREATE OR ALTER VIEW ml.Features_MyBakup AS
WITH Email_Agg AS (
    SELECT
        id_contrat,
        COUNT(*) AS nb_voyageurs_rattaches,
        SUM(CAST(email_valide AS INT)) AS nb_emails_valides
    FROM silver.Voyageurs_Nettoyes
    GROUP BY id_contrat
)
SELECT
    s.id_service,
    s.id_contrat,
    -- Features
    c.formule,
    s.frais_acces_montant,
    s.activation_automatique,
    s.invitation_voyageur_configuree,
    COALESCE(t.est_voyage_annuel, 0)                                       AS est_voyage_annuel,
    t.duree_sejour_jours,
    COALESCE(ea.nb_voyageurs_rattaches, 0)                                 AS nb_voyageurs_rattaches,
    COALESCE(ea.nb_emails_valides, 0)                                      AS nb_emails_valides,
    -- Cible d'éligibilité technique (sans prétendre prédire l'activation réelle)
    CASE
        WHEN s.acces_inclus = 'Oui' AND COALESCE(ea.nb_emails_valides, 0) > 0 THEN 1
        ELSE 0
    END                                                                    AS target_eligible_invitation_mybakup
FROM silver.Services_Nettoyes s
INNER JOIN silver.Contrats_Nettoyes c ON s.id_contrat = c.id_contrat
INNER JOIN silver.Documents_Nettoyes d ON c.id_document = d.id_document
LEFT JOIN silver.Voyages_Nettoyes t    ON c.id_contrat = t.id_contrat
LEFT JOIN Email_Agg ea                 ON c.id_contrat = ea.id_contrat
WHERE d.est_hors_perimetre_assurance = 0
  AND c.est_doublon_contrat = 0;
GO
