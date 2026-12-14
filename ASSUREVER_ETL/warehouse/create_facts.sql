-- =============================================================================
-- ASSUREVER DATA WAREHOUSE — COUCHE GOLD : TABLES DE FAITS & BRIDGE
-- Base cible : ASSUREVER_DWH
-- =============================================================================

-- 1. Fait Document (granularité : 1 ligne par document)
IF OBJECT_ID('gold.Fact_Document', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Fact_Document (
        sk_fact_document             BIGINT IDENTITY(1,1) PRIMARY KEY,
        sk_document                  INT            NOT NULL FOREIGN KEY REFERENCES gold.Dim_Document(sk_document),
        sk_temps_import              INT            NOT NULL FOREIGN KEY REFERENCES gold.Dim_Temps(sk_temps),
        score_confiance              DECIMAL(5,2)   NULL,
        taille_fichier_octets        BIGINT         NULL,
        taille_binaire_detectee      BIGINT         NULL,
        nb_documents                 INT            NOT NULL DEFAULT 1,
        flag_verification_manuelle   BIT            NOT NULL DEFAULT 0,
        flag_hors_perimetre          BIT            NOT NULL DEFAULT 0,
        batch_id                     NVARCHAR(64)   NOT NULL
    );
END;
GO

-- 2. Fait Contrat (granularité : 1 ligne par contrat)
IF OBJECT_ID('gold.Fact_Contrat', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Fact_Contrat (
        sk_fact_contrat                 BIGINT IDENTITY(1,1) PRIMARY KEY,
        sk_contrat                      INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Contrat(sk_contrat),
        sk_document                     INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Document(sk_document),
        sk_temps_souscription           INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Temps(sk_temps),
        sk_temps_debut_couverture       INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Temps(sk_temps),
        sk_temps_fin_couverture         INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Temps(sk_temps),
        sk_temps_annulation             INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Temps(sk_temps),
        sk_temps_retractation           INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Temps(sk_temps),
        duree_couverture_jours          INT          NULL,
        nombre_beneficiaires_contrat    INT          NULL,
        nb_voyageurs_rattaches          INT          NOT NULL DEFAULT 0,
        nb_contrats                     INT          NOT NULL DEFAULT 1,
        flag_annule                     BIT          NOT NULL DEFAULT 0,
        flag_modifie                    BIT          NOT NULL DEFAULT 0,
        flag_retracte                   BIT          NOT NULL DEFAULT 0,
        flag_doublon                    BIT          NOT NULL DEFAULT 0,
        batch_id                        NVARCHAR(64) NOT NULL
    );
END;
GO

-- 3. Fait Voyage (granularité : 1 ligne par voyage)
IF OBJECT_ID('gold.Fact_Voyage', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Fact_Voyage (
        sk_fact_voyage       BIGINT IDENTITY(1,1) PRIMARY KEY,
        sk_voyage            INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Voyage(sk_voyage),
        sk_contrat           INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Contrat(sk_contrat),
        sk_temps_depart      INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Temps(sk_temps),
        sk_temps_retour      INT          NOT NULL FOREIGN KEY REFERENCES gold.Dim_Temps(sk_temps),
        duree_sejour_jours   INT          NULL,
        nombre_voyageurs     INT          NULL,
        nb_voyages           INT          NOT NULL DEFAULT 1,
        flag_voyage_annuel   BIT          NOT NULL DEFAULT 0,
        batch_id             NVARCHAR(64) NOT NULL
    );
END;
GO

-- 4. Fait Service MyBakup (granularité : 1 ligne par service associé à un contrat)
IF OBJECT_ID('gold.Fact_Service_MyBakup', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Fact_Service_MyBakup (
        sk_fact_service             BIGINT IDENTITY(1,1) PRIMARY KEY,
        sk_service                  INT            NOT NULL FOREIGN KEY REFERENCES gold.Dim_Service(sk_service),
        sk_contrat                  INT            NOT NULL FOREIGN KEY REFERENCES gold.Dim_Contrat(sk_contrat),
        frais_acces_montant         DECIMAL(10,2)  NULL,
        nb_services                 INT            NOT NULL DEFAULT 1,
        flag_acces_inclus           BIT            NOT NULL DEFAULT 0,
        flag_acces_a_revoquer       BIT            NOT NULL DEFAULT 0,
        flag_invitation_configuree  BIT            NOT NULL DEFAULT 0,
        batch_id                    NVARCHAR(64)   NOT NULL
    );
END;
GO

-- 5. Table Pont Contrat <-> Voyageur (évite la duplication des mesures de Fact_Contrat)
IF OBJECT_ID('gold.Bridge_Contrat_Voyageur', 'U') IS NULL
BEGIN
    CREATE TABLE gold.Bridge_Contrat_Voyageur (
        sk_bridge        BIGINT IDENTITY(1,1) PRIMARY KEY,
        sk_contrat       INT            NOT NULL FOREIGN KEY REFERENCES gold.Dim_Contrat(sk_contrat),
        sk_voyageur      INT            NOT NULL FOREIGN KEY REFERENCES gold.Dim_Voyageur(sk_voyageur),
        role_voyageur    NVARCHAR(100)  NOT NULL,
        poids_allocation DECIMAL(10,4)  NOT NULL DEFAULT 1.0000,
        CONSTRAINT UQ_Bridge_Ctr_Voy UNIQUE (sk_contrat, sk_voyageur)
    );
END;
GO
