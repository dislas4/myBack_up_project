-- =============================================================================
-- ASSUREVER DATA WAREHOUSE — PHASE 6 : DATA MARTS POUR POWER BI (`mart.*`)
-- Base cible : ASSUREVER_DWH
-- =============================================================================

-- 1. Data Mart Qualité OCR
CREATE OR ALTER VIEW mart.DM_Qualite_OCR AS
SELECT
    dt.annee_mois,
    dd.type_fichier,
    dd.qualite_ocr,
    dd.statut_qualite,
    COUNT(*)                                                               AS nb_documents,
    CAST(AVG(fd.score_confiance) AS DECIMAL(5,2))                          AS score_ocr_moyen,
    MIN(fd.score_confiance)                                                AS score_ocr_min,
    MAX(fd.score_confiance)                                                AS score_ocr_max,
    SUM(CAST(fd.flag_verification_manuelle AS INT))                        AS nb_a_verifier,
    CAST(100.0 * SUM(CAST(fd.flag_verification_manuelle AS INT)) / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS pct_verification_manuelle,
    SUM(CAST(fd.flag_hors_perimetre AS INT))                               AS nb_hors_perimetre,
    AVG(CAST(fd.taille_fichier_octets AS FLOAT))                           AS taille_moyenne_octets
FROM gold.Fact_Document fd
INNER JOIN gold.Dim_Document dd ON fd.sk_document = dd.sk_document
INNER JOIN gold.Dim_Temps dt    ON fd.sk_temps_import = dt.sk_temps
GROUP BY dt.annee_mois, dd.type_fichier, dd.qualite_ocr, dd.statut_qualite;
GO

-- 2. Data Mart Performance Contrats
CREATE OR ALTER VIEW mart.DM_Performance_Contrats AS
SELECT
    dt_sub.annee_mois                                                      AS mois_souscription,
    dc.partenaire,
    dc.formule,
    dc.statut_contrat,
    dc.est_doublon_contrat,
    dd.est_hors_perimetre_assurance,
    COUNT(*)                                                               AS nb_contrats,
    SUM(CAST(fc.flag_annule AS INT))                                       AS nb_annules,
    SUM(CAST(fc.flag_retracte AS INT))                                     AS nb_retractes,
    SUM(CAST(fc.flag_modifie AS INT))                                      AS nb_modifies,
    CAST(100.0 * SUM(CAST(fc.flag_annule AS INT)) / NULLIF(COUNT(*), 0) AS DECIMAL(5,2))   AS taux_annulation_pct,
    CAST(100.0 * SUM(CAST(fc.flag_retracte AS INT)) / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS taux_retractation_pct,
    CAST(AVG(CAST(fc.duree_couverture_jours AS FLOAT)) AS DECIMAL(10,2))   AS duree_moyenne_couverture_jours,
    SUM(COALESCE(fc.nombre_beneficiaires_contrat, 0))                      AS total_beneficiaires_declares,
    SUM(fc.nb_voyageurs_rattaches)                                         AS total_voyageurs_rattaches
FROM gold.Fact_Contrat fc
INNER JOIN gold.Dim_Contrat dc  ON fc.sk_contrat = dc.sk_contrat
INNER JOIN gold.Dim_Document dd ON fc.sk_document = dd.sk_document
INNER JOIN gold.Dim_Temps dt_sub ON fc.sk_temps_souscription = dt_sub.sk_temps
GROUP BY
    dt_sub.annee_mois,
    dc.partenaire,
    dc.formule,
    dc.statut_contrat,
    dc.est_doublon_contrat,
    dd.est_hors_perimetre_assurance;
GO

-- 3. Data Mart Analyse des Voyages
CREATE OR ALTER VIEW mart.DM_Analyse_Voyages AS
SELECT
    dt_dep.annee_mois                                                      AS mois_depart,
    dv.destination,
    dv.agence_distributrice,
    dv.est_voyage_annuel,
    dc.formule,
    dc.statut_contrat,
    COUNT(*)                                                               AS nb_voyages,
    SUM(COALESCE(fv.nombre_voyageurs, 0))                                  AS total_voyageurs,
    CAST(AVG(CAST(fv.nombre_voyageurs AS FLOAT)) AS DECIMAL(10,2))         AS moyenne_voyageurs_par_sejour,
    CAST(AVG(CAST(fv.duree_sejour_jours AS FLOAT)) AS DECIMAL(10,2))       AS duree_moyenne_sejour_jours,
    MIN(fv.duree_sejour_jours)                                             AS duree_min_jours,
    MAX(fv.duree_sejour_jours)                                             AS duree_max_jours
FROM gold.Fact_Voyage fv
INNER JOIN gold.Dim_Voyage dv   ON fv.sk_voyage = dv.sk_voyage
INNER JOIN gold.Dim_Contrat dc  ON fv.sk_contrat = dc.sk_contrat
INNER JOIN gold.Dim_Temps dt_dep ON fv.sk_temps_depart = dt_dep.sk_temps
GROUP BY
    dt_dep.annee_mois,
    dv.destination,
    dv.agence_distributrice,
    dv.est_voyage_annuel,
    dc.formule,
    dc.statut_contrat;
GO

-- 4. Data Mart Services MyBakup (sans duplication sur les voyageurs)
CREATE OR ALTER VIEW mart.DM_MyBakup AS
WITH Contrat_Email_Stats AS (
    SELECT
        b.sk_contrat,
        COUNT(*)                                    AS nb_beneficiaires_rattaches,
        SUM(CAST(dv.email_valide AS INT))           AS nb_emails_valides
    FROM gold.Bridge_Contrat_Voyageur b
    INNER JOIN gold.Dim_Voyageur dv ON b.sk_voyageur = dv.sk_voyageur
    GROUP BY b.sk_contrat
)
SELECT
    dc.formule,
    dc.statut_contrat,
    ds.acces_inclus,
    ds.activation_automatique,
    ds.invitation_voyageur_configuree,
    ds.frais_acces_devise,
    COUNT(*)                                                               AS nb_contrats_services,
    SUM(CAST(fs.flag_acces_inclus AS INT))                                 AS nb_acces_inclus,
    SUM(CAST(fs.flag_acces_a_revoquer AS INT))                             AS nb_acces_a_revoquer,
    SUM(CAST(fs.flag_invitation_configuree AS INT))                        AS nb_invitations_configurees,
    SUM(COALESCE(ces.nb_beneficiaires_rattaches, 0))                       AS total_beneficiaires,
    SUM(COALESCE(ces.nb_emails_valides, 0))                                AS total_emails_valides,
    CAST(AVG(CAST(fs.frais_acces_montant AS FLOAT)) AS DECIMAL(10,2))      AS frais_acces_moyen
FROM gold.Fact_Service_MyBakup fs
INNER JOIN gold.Dim_Service ds  ON fs.sk_service = ds.sk_service
INNER JOIN gold.Dim_Contrat dc  ON fs.sk_contrat = dc.sk_contrat
LEFT JOIN Contrat_Email_Stats ces ON fs.sk_contrat = ces.sk_contrat
GROUP BY
    dc.formule,
    dc.statut_contrat,
    ds.acces_inclus,
    ds.activation_automatique,
    ds.invitation_voyageur_configuree,
    ds.frais_acces_devise;
GO
