-- SCD Type 2 history of NPPES provider records (PostgreSQL).
CREATE TABLE IF NOT EXISTS dim_provider_history (
    provider_sk      BIGSERIAL PRIMARY KEY,
    npi              CHAR(10)    NOT NULL,
    entity_type      SMALLINT,
    name             TEXT,
    taxonomy_code    VARCHAR(10),
    address_line     TEXT,
    city             TEXT,
    state            CHAR(2),
    zip5             CHAR(5),
    deactivation_date DATE,
    row_hash         CHAR(64)    NOT NULL,   -- sha256 of tracked columns
    valid_from       DATE        NOT NULL,   -- NPPES file date that introduced this version
    valid_to         DATE        NOT NULL DEFAULT '9999-12-31',
    is_current       BOOLEAN     NOT NULL DEFAULT TRUE,
    source_file      TEXT        NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_provider_current ON dim_provider_history (npi) WHERE is_current;
CREATE INDEX IF NOT EXISTS ix_provider_npi_valid ON dim_provider_history (npi, valid_from, valid_to);

CREATE TABLE IF NOT EXISTS directory_listing (
    listing_id     TEXT PRIMARY KEY,
    plan           TEXT NOT NULL,
    npi            CHAR(10),
    npi_valid      BOOLEAN,
    name           TEXT,
    specialty_text TEXT,
    address_line   TEXT,
    city           TEXT,
    state          CHAR(2),
    zip5           CHAR(5),
    crawled_at     TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS steward_labels (
    listing_id     TEXT PRIMARY KEY REFERENCES directory_listing(listing_id),
    decision       TEXT NOT NULL CHECK (decision IN ('accept', 'reject')),
    note           TEXT,
    risk_at_review REAL,
    decided_at     TIMESTAMPTZ NOT NULL
);
