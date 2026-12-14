-- =============================================================================
-- ASSUREVER DATA WAREHOUSE — COUCHE GOLD : DIMENSIONS EN ÉTOILE
-- Base cible : ASSUREVER_DWH
-- =============================================================================

-- 1. Dimension Temps (clé -1 réservée aux dates inconnues / manquantes)
IF OBJECT_ID('gold.Dim_Temps', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Dim_Temps (
        sk_temps       INT           PRIMARY KEY, -- YYYYMMDD ou -1
        date_complete  DATE          NULL,
        annee          SMALLINT      NULL,
        trimestre      TINYINT       NULL,
        mois           TINYINT       NULL,
        nom_mois       NVARCHAR(20)  NOT NULL,
        jour           TINYINT       NULL,
        jour_semaine   TINYINT       NULL,
        nom_jour       NVARCHAR(20)  NOT NULL,
        est_weekend    BIT           NOT NULL DEFAULT 0,
        annee_mois     CHAR(7)       NOT NULL
    );
END;
GO

-- 2. Dimension Document
IF OBJECT_ID('gold.Dim_Document', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Dim_Document (
        sk_document                     INT IDENTITY(1,1) PRIMARY KEY,
        id_document_source              INT            NOT NULL,
        nom_fichier                     NVARCHAR(255)  NOT NULL,
        numero_doc                      NVARCHAR(50)   NOT NULL,
        type_fichier                    NVARCHAR(20)   NOT NULL,
        qualite_ocr                     NVARCHAR(50)   NOT NULL,
        est_hors_perimetre_assurance    BIT            NOT NULL DEFAULT 0,
        necessite_verification_manuelle BIT            NOT NULL DEFAULT 0,
        statut_qualite                  NVARCHAR(30)   NOT NULL,
        est_courant                     BIT            NOT NULL DEFAULT 1,
        date_debut_validite             DATETIME2      NOT NULL DEFAULT SYSDATETIME(),
        date_fin_validite               DATETIME2      NULL,
        CONSTRAINT UQ_Dim_Document_Src UNIQUE (id_document_source, est_courant)
    );
END;
GO

-- 3. Dimension Contrat
IF OBJECT_ID('gold.Dim_Contrat', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Dim_Contrat (
        sk_contrat                 INT IDENTITY(1,1) PRIMARY KEY,
        id_contrat_source          INT            NOT NULL,
        reference_contrat          NVARCHAR(100)  NOT NULL,
        reference_dossier          NVARCHAR(100)  NOT NULL,
        partenaire                 NVARCHAR(100)  NOT NULL,
        produit_assurance          NVARCHAR(200)  NOT NULL,
        statut_contrat             NVARCHAR(100)  NOT NULL,
        formule                    NVARCHAR(100)  NOT NULL,
        type_demande               NVARCHAR(200)  NOT NULL,
        duree_maximale_par_voyage  NVARCHAR(100)  NOT NULL,
        est_doublon_contrat        BIT            NOT NULL DEFAULT 0,
        id_contrat_maitre          INT            NULL,
        statut_qualite             NVARCHAR(30)   NOT NULL,
        est_courant                BIT            NOT NULL DEFAULT 1,
        date_debut_validite        DATETIME2      NOT NULL DEFAULT SYSDATETIME(),
        date_fin_validite          DATETIME2      NULL,
        CONSTRAINT UQ_Dim_Contrat_Src UNIQUE (id_contrat_source, est_courant)
    );
END;
GO

-- 4. Dimension Voyageur (pseudonymisée en couche analytique Gold)
IF OBJECT_ID('gold.Dim_Voyageur', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Dim_Voyageur (
        sk_voyageur               INT IDENTITY(1,1) PRIMARY KEY,
        id_voyageur_source        INT            NOT NULL,
        identifiant_beneficiaire  NVARCHAR(100)  NOT NULL,
        voyageur_hash_id          NVARCHAR(64)   NOT NULL, -- SHA-256 pseudonymisé
        role_voyageur             NVARCHAR(100)  NOT NULL,
        civilite                  NVARCHAR(20)   NOT NULL,
        tranche_age               NVARCHAR(30)   NOT NULL,
        est_mineur                BIT            NOT NULL DEFAULT 0,
        statut_email              NVARCHAR(50)   NOT NULL,
        email_valide              BIT            NOT NULL DEFAULT 0,
        pays_residence            NVARCHAR(100)  NOT NULL,
        langue_preferee           NVARCHAR(50)   NOT NULL,
        est_doublon_voyageur      BIT            NOT NULL DEFAULT 0,
        statut_qualite            NVARCHAR(30)   NOT NULL,
        est_courant               BIT            NOT NULL DEFAULT 1,
        date_debut_validite       DATETIME2      NOT NULL DEFAULT SYSDATETIME(),
        date_fin_validite         DATETIME2      NULL,
        CONSTRAINT UQ_Dim_Voyageur_Src UNIQUE (id_voyageur_source, est_courant)
    );
END;
GO

-- 5. Dimension Voyage
IF OBJECT_ID('gold.Dim_Voyage', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Dim_Voyage (
        sk_voyage              INT IDENTITY(1,1) PRIMARY KEY,
        id_voyage_source       INT            NOT NULL,
        destination            NVARCHAR(255)  NOT NULL,
        ville_arrivee          NVARCHAR(100)  NOT NULL,
        agence_distributrice   NVARCHAR(255)  NOT NULL,
        reference_reservation  NVARCHAR(100)  NOT NULL,
        est_voyage_annuel      BIT            NOT NULL DEFAULT 0,
        est_doublon_voyage     BIT            NOT NULL DEFAULT 0,
        statut_qualite         NVARCHAR(30)   NOT NULL,
        est_courant            BIT            NOT NULL DEFAULT 1,
        date_debut_validite    DATETIME2      NOT NULL DEFAULT SYSDATETIME(),
        date_fin_validite      DATETIME2      NULL,
        CONSTRAINT UQ_Dim_Voyage_Src UNIQUE (id_voyage_source, est_courant)
    );
END;
GO

-- 6. Dimension Service MyBakup
IF OBJECT_ID('gold.Dim_Service', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Dim_Service (
        sk_service                      INT IDENTITY(1,1) PRIMARY KEY,
        id_service_source               INT            NOT NULL,
        acces_inclus                    NVARCHAR(100)  NOT NULL,
        frais_acces_devise              NVARCHAR(20)   NOT NULL,
        paiement_consultations          NVARCHAR(255)  NOT NULL,
        activation_automatique          NVARCHAR(100)  NOT NULL,
        invitation_voyageur_configuree  NVARCHAR(100)  NOT NULL,
        statut_qualite                  NVARCHAR(30)   NOT NULL,
        est_courant                     BIT            NOT NULL DEFAULT 1,
        date_debut_validite             DATETIME2      NOT NULL DEFAULT SYSDATETIME(),
        date_fin_validite               DATETIME2      NULL,
        CONSTRAINT UQ_Dim_Service_Src UNIQUE (id_service_source, est_courant)
    );
END;
GO
