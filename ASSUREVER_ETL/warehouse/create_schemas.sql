-- =============================================================================
-- ASSUREVER DATA WAREHOUSE — INITIALISATION DES SCHÉMAS & TABLES D'AUDIT
-- Base cible : ASSUREVER_DWH
-- Exécution idempotente (réexécutable sans erreur)
-- =============================================================================

-- 1. Création des 6 schémas du Data Warehouse
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'bronze')
    EXEC('CREATE SCHEMA bronze');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'silver')
    EXEC('CREATE SCHEMA silver');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'gold')
    EXEC('CREATE SCHEMA gold');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'mart')
    EXEC('CREATE SCHEMA mart');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'ml')
    EXEC('CREATE SCHEMA ml');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'audit')
    EXEC('CREATE SCHEMA audit');
GO

-- 2. Table de suivi des exécutions ETL
IF OBJECT_ID('audit.ETL_Execution', 'U') IS NULL
BEGIN
    CREATE TABLE audit.ETL_Execution (
        id_execution      INT IDENTITY(1,1) PRIMARY KEY,
        batch_id          NVARCHAR(64)   NOT NULL,
        nom_pipeline      NVARCHAR(150)  NOT NULL,
        date_debut        DATETIME2      NOT NULL DEFAULT SYSDATETIME(),
        date_fin          DATETIME2      NULL,
        duree_secondes    DECIMAL(10,3)  NULL,
        statut            NVARCHAR(30)   NOT NULL, -- RUNNING, SUCCESS, PARTIAL, FAILED
        lignes_lues       INT            NOT NULL DEFAULT 0,
        lignes_inserees   INT            NOT NULL DEFAULT 0,
        lignes_rejetees   INT            NOT NULL DEFAULT 0,
        message_erreur    NVARCHAR(MAX)  NULL
    );
    CREATE INDEX IX_ETL_Execution_Batch ON audit.ETL_Execution(batch_id);
END
GO

-- 3. Table de journalisation des erreurs techniques
IF OBJECT_ID('audit.ETL_Error_Log', 'U') IS NULL
BEGIN
    CREATE TABLE audit.ETL_Error_Log (
        id_erreur         INT IDENTITY(1,1) PRIMARY KEY,
        batch_id          NVARCHAR(64)   NOT NULL,
        etape             NVARCHAR(100)  NOT NULL,
        type_erreur       NVARCHAR(100)  NOT NULL, -- CONNECTION, SQL, CONVERSION, LOAD, EXECUTION
        table_cible       NVARCHAR(150)  NULL,
        message_erreur    NVARCHAR(MAX)  NOT NULL,
        details_technique NVARCHAR(MAX)  NULL,
        date_erreur       DATETIME2      NOT NULL DEFAULT SYSDATETIME()
    );
    CREATE INDEX IX_ETL_Error_Batch ON audit.ETL_Error_Log(batch_id);
END
GO

-- 4. Table de suivi des anomalies de qualité des données (Data Quality)
IF OBJECT_ID('audit.Data_Quality_Errors', 'U') IS NULL
BEGIN
    CREATE TABLE audit.Data_Quality_Errors (
        id_dq_error          INT IDENTITY(1,1) PRIMARY KEY,
        batch_id             NVARCHAR(64)   NOT NULL,
        table_source         NVARCHAR(150)  NOT NULL,
        id_source            NVARCHAR(100)  NULL,
        colonne_concernee    NVARCHAR(150)  NOT NULL,
        severite             NVARCHAR(20)   NOT NULL, -- CRITICAL, WARNING, INFO
        code_regle           NVARCHAR(80)   NOT NULL,
        regle_validation     NVARCHAR(500)  NOT NULL,
        valeur_originale     NVARCHAR(MAX)  NULL,
        valeur_transformee   NVARCHAR(MAX)  NULL,
        decision_ligne       NVARCHAR(30)   NOT NULL, -- ACCEPTED, QUARANTINE, REJECTED
        date_detection       DATETIME2      NOT NULL DEFAULT SYSDATETIME()
    );
    CREATE INDEX IX_DQ_Errors_Batch ON audit.Data_Quality_Errors(batch_id);
    CREATE INDEX IX_DQ_Errors_Table ON audit.Data_Quality_Errors(table_source, severite);
END
GO
