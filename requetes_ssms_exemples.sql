-- ============================================================================
-- REQUÊTES UTILES DANS SSMS (SQL Server Management Studio)
-- Serveur : MOH\MSSQLSERVER01
-- Base de données : Assurever_OCR_DB
-- ============================================================================

USE [Assurever_OCR_DB];
GO

-- 1. VUE COMPLÈTE DE TOUTES LES EXTRACTIONS OCR
SELECT 
    numero_doc,
    nom_fichier,
    reference_contrat,
    reference_dossier,
    statut_contrat,
    produit_assurance,
    formule,
    debut_couverture,
    fin_couverture,
    role_voyageur,
    nom_assure,
    email,
    statut_email,
    telephone,
    destination,
    ville_arrivee,
    acces_mybakup,
    cas_teste
FROM dbo.vw_Extraction_Complete
ORDER BY id_document, id_voyageur;
GO


-- 2. DÉTAILS DU CONTRAT FAMILIAL (Doc 05 - Multi-bénéficiaires)
SELECT 
    c.reference_contrat,
    c.produit_assurance,
    c.statut_contrat,
    v.identifiant_beneficiaire,
    v.role_voyageur,
    v.civilite,
    v.nom,
    v.prenom,
    v.date_naissance,
    v.email,
    v.statut_email
FROM dbo.Contrats_Assurance c
JOIN dbo.Voyageurs_Beneficiaires v ON c.id_contrat = v.id_contrat
WHERE c.reference_contrat = 'ASV-2026-00150005';
GO


-- 3. DÉTECTION DES ALERTES QUALITÉ SUR LES E-MAILS (Doc 06 & Doc 07)
SELECT 
    d.numero_doc,
    c.reference_contrat,
    v.nom_complet,
    v.email,
    v.statut_email,
    d.cas_teste,
    d.resultat_attendu
FROM dbo.Voyageurs_Beneficiaires v
JOIN dbo.Contrats_Assurance c ON v.id_contrat = c.id_contrat
JOIN dbo.Documents_Fichiers d ON c.id_document = d.id_document
WHERE v.statut_email IN ('Manquant', 'Format erroné');
GO


-- 4. RÉPARTITION DES CONTRATS PAR STATUT
SELECT 
    statut_contrat,
    COUNT(*) AS nombre_contrats
FROM dbo.Contrats_Assurance
GROUP BY statut_contrat;
GO


-- 5. VÉRIFICATION DES FICHIERS BINAIRES DOCX STOCKÉS DANS SQL SERVER
SELECT 
    id_document,
    numero_doc,
    nom_fichier,
    taille_fichier_octets,
    DATALENGTH(fichier_binaire) AS taille_stockee_blob,
    date_import
FROM dbo.Documents_Fichiers;
GO

