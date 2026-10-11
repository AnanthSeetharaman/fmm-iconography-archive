"""
Migration script to replicate all DuckDB schemas and data into Supabase PostgreSQL.
Handles data type mapping (FLOAT[128] -> vector(128), VARCHAR[] -> text[], etc.)
"""
import os
import duckdb
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
DUCKDB_PATH = "backend/data/fmm_archive.duckdb"

SCHEMA_SQL = """
-- Extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- 1. Core Content Tables
CREATE TABLE IF NOT EXISTS series (
    id INTEGER PRIMARY KEY,
    slug VARCHAR UNIQUE,
    name VARCHAR NOT NULL,
    scope VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    cover_image_url VARCHAR,
    sort_order INTEGER DEFAULT 0,
    embedding vector(128),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS studies (
    id VARCHAR PRIMARY KEY,
    slug VARCHAR UNIQUE NOT NULL,
    title VARCHAR NOT NULL,
    subtitle VARCHAR,
    study_number VARCHAR,
    series_id INTEGER REFERENCES series(id),
    content_type VARCHAR DEFAULT 'study',
    access_level VARCHAR DEFAULT 'public',
    status VARCHAR DEFAULT 'published',
    summary_markdown TEXT,
    original_publication_date DATE,
    cover_image_url VARCHAR,
    total_slides INTEGER DEFAULT 0,
    search_keywords TEXT,
    curator_notes TEXT,
    embedding vector(128),
    required_tier VARCHAR DEFAULT 'free',
    is_blocked BOOLEAN DEFAULT FALSE,
    block_reason VARCHAR,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS study_slides (
    id VARCHAR PRIMARY KEY,
    study_id VARCHAR REFERENCES studies(id),
    slide_number INTEGER NOT NULL,
    slide_title VARCHAR,
    image_url VARCHAR NOT NULL,
    thumbnail_url VARCHAR,
    caption TEXT,
    extracted_ocr_text TEXT,
    cleaned_text TEXT,
    visual_elements_summary TEXT,
    sort_order INTEGER DEFAULT 0,
    embedding vector(128),
    is_public BOOLEAN DEFAULT FALSE,
    tags TEXT[],
    tags_embedding vector(128),
    ocr_engine VARCHAR,
    language_tag VARCHAR DEFAULT 'en-US',
    word_count INTEGER DEFAULT 0,
    confidence_avg DOUBLE PRECISION DEFAULT 0.95,
    tokens_json TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Taxonomy & Dictionary Tables
CREATE TABLE IF NOT EXISTS taxonomy_types (
    id INTEGER PRIMARY KEY,
    code VARCHAR UNIQUE NOT NULL,
    name VARCHAR NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS taxonomy_terms (
    id VARCHAR PRIMARY KEY,
    taxonomy_type_id INTEGER REFERENCES taxonomy_types(id),
    parent_id VARCHAR,
    canonical_name VARCHAR NOT NULL,
    iast_name VARCHAR,
    slug VARCHAR NOT NULL,
    description TEXT,
    dictionary_entry_id VARCHAR,
    place_id VARCHAR,
    period_id INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    display_order INTEGER DEFAULT 0,
    embedding vector(128)
);

CREATE TABLE IF NOT EXISTS term_aliases (
    id VARCHAR PRIMARY KEY,
    term_id VARCHAR REFERENCES taxonomy_terms(id),
    alias VARCHAR NOT NULL,
    alias_type VARCHAR DEFAULT 'spelling_variant',
    is_searchable BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS study_taxonomy_mappings (
    id VARCHAR PRIMARY KEY,
    study_id VARCHAR REFERENCES studies(id),
    term_id VARCHAR REFERENCES taxonomy_terms(id),
    relevance_level VARCHAR DEFAULT 'materially_discussed',
    confidence_score DOUBLE PRECISION DEFAULT 1.0,
    slide_numbers VARCHAR,
    curator_verified BOOLEAN DEFAULT TRUE,
    curator_notes TEXT
);

CREATE TABLE IF NOT EXISTS ai_metadata_proposals (
    id VARCHAR PRIMARY KEY,
    study_id VARCHAR REFERENCES studies(id),
    slide_id VARCHAR REFERENCES study_slides(id),
    slide_number INTEGER,
    suggested_taxonomy_type VARCHAR NOT NULL,
    raw_suggested_term VARCHAR NOT NULL,
    mapped_term_id VARCHAR REFERENCES taxonomy_terms(id),
    confidence_score DOUBLE PRECISION DEFAULT 0.85,
    evidence_snippet TEXT,
    review_status VARCHAR DEFAULT 'pending',
    curator_notes TEXT
);

CREATE TABLE IF NOT EXISTS places (
    id VARCHAR PRIMARY KEY,
    slug VARCHAR UNIQUE NOT NULL,
    name VARCHAR NOT NULL,
    native_name VARCHAR,
    temple_name VARCHAR,
    deity_enshrined VARCHAR,
    tradition VARCHAR,
    town_city VARCHAR NOT NULL,
    district VARCHAR,
    state VARCHAR NOT NULL,
    country VARCHAR DEFAULT 'India',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS periods_dynasties (
    id INTEGER PRIMARY KEY,
    slug VARCHAR UNIQUE NOT NULL,
    name VARCHAR NOT NULL,
    time_span VARCHAR,
    region VARCHAR,
    description TEXT
);

CREATE TABLE IF NOT EXISTS dictionary_entries (
    id VARCHAR PRIMARY KEY,
    slug VARCHAR UNIQUE NOT NULL,
    headword VARCHAR NOT NULL,
    iast_headword VARCHAR,
    part_of_speech VARCHAR,
    etymology VARCHAR,
    definition TEXT NOT NULL,
    extended_notes TEXT
);

CREATE TABLE IF NOT EXISTS premium_download_requests (
    id VARCHAR PRIMARY KEY,
    study_id VARCHAR REFERENCES studies(id),
    user_email VARCHAR NOT NULL,
    payment_method VARCHAR DEFAULT 'gpay',
    transaction_ref VARCHAR,
    amount_inr DOUBLE PRECISION DEFAULT 499.0,
    status VARCHAR DEFAULT 'completed',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    full_name VARCHAR NOT NULL,
    avatar_url VARCHAR,
    role VARCHAR DEFAULT 'scholar',
    google_sub VARCHAR,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_subscriptions (
    id VARCHAR PRIMARY KEY,
    user_id VARCHAR REFERENCES users(id),
    tier VARCHAR DEFAULT 'free',
    status VARCHAR DEFAULT 'active',
    billing_cycle VARCHAR DEFAULT 'monthly',
    amount_inr DOUBLE PRECISION DEFAULT 0.0,
    payment_due_amount DOUBLE PRECISION DEFAULT 0.0,
    id_proof_url VARCHAR,
    verification_status VARCHAR DEFAULT 'approved',
    institution_name VARCHAR,
    verified_by VARCHAR,
    verified_at TIMESTAMP WITH TIME ZONE,
    last_payment_date TIMESTAMP WITH TIME ZONE,
    next_billing_date TIMESTAMP WITH TIME ZONE,
    payment_method VARCHAR DEFAULT 'gpay',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_downloads (
    id VARCHAR PRIMARY KEY,
    user_id VARCHAR REFERENCES users(id),
    study_id VARCHAR REFERENCES studies(id),
    slide_id VARCHAR,
    license_ref VARCHAR,
    resolution VARCHAR DEFAULT '300dpi_master',
    ip_address VARCHAR,
    downloaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_behavior_logs (
    id VARCHAR PRIMARY KEY,
    user_id VARCHAR,
    session_id VARCHAR,
    event_type VARCHAR NOT NULL,
    resource_id VARCHAR,
    event_payload_json TEXT,
    ip_address VARCHAR,
    user_agent VARCHAR,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS param_config (
    id VARCHAR PRIMARY KEY,
    param_group VARCHAR NOT NULL,
    param_key VARCHAR NOT NULL,
    param_value TEXT NOT NULL,
    value_type VARCHAR DEFAULT 'string',
    description TEXT,
    is_sensitive BOOLEAN DEFAULT FALSE,
    created_by VARCHAR DEFAULT 'system',
    updated_by VARCHAR DEFAULT 'system',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(param_group, param_key)
);

CREATE TABLE IF NOT EXISTS doc_ref_catalog (
    doc_ref VARCHAR PRIMARY KEY,
    doc_name VARCHAR NOT NULL,
    corpus VARCHAR,
    section VARCHAR,
    author_or_tradition VARCHAR,
    language VARCHAR,
    applicability_to_iconography TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR DEFAULT 'curator',
    updated_by VARCHAR DEFAULT 'curator'
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id VARCHAR PRIMARY KEY,
    table_name VARCHAR NOT NULL,
    record_id VARCHAR NOT NULL,
    action VARCHAR NOT NULL,
    user_email VARCHAR NOT NULL,
    user_role VARCHAR NOT NULL,
    changed_fields_json TEXT,
    previous_state_json TEXT,
    new_state_json TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
"""

# Ordered list of tables to migrate according to foreign key constraints
TABLE_ORDER = [
    "taxonomy_types",
    "series",
    "places",
    "periods_dynasties",
    "dictionary_entries",
    "taxonomy_terms",
    "term_aliases",
    "studies",
    "study_slides",
    "study_taxonomy_mappings",
    "ai_metadata_proposals",
    "users",
    "user_subscriptions",
    "user_downloads",
    "premium_download_requests",
    "user_behavior_logs",
    "param_config",
    "doc_ref_catalog",
    "audit_logs"
]

def migrate():
    print(f"Connecting to DuckDB: {DUCKDB_PATH} ...")
    duck_conn = duckdb.connect(DUCKDB_PATH)

    print(f"Connecting to Supabase PostgreSQL ...")
    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_conn.autocommit = False
    cur = pg_conn.cursor()

    try:
        print("Creating Supabase Schema...")
        cur.execute(SCHEMA_SQL)
        pg_conn.commit()
        print("Schema successfully verified/created!")

        for table in TABLE_ORDER:
            # Check row count in DuckDB
            try:
                duck_res = duck_conn.execute(f"SELECT * FROM {table}").fetchall()
            except Exception as e:
                print(f"Skipping {table} (not found in DuckDB): {e}")
                continue

            if not duck_res:
                print(f"[-] {table}: 0 rows to migrate.")
                continue

            col_names = [desc[0] for desc in duck_conn.execute(f"DESCRIBE {table}").fetchall()]
            
            # Format rows for PostgreSQL (convert vector lists to string '[...]' if needed)
            formatted_rows = []
            for row in duck_res:
                f_row = []
                for idx, val in enumerate(row):
                    col = col_names[idx]
                    if val is not None and "embedding" in col:
                        # Convert float list to vector string format '[0.1, 0.2, ...]'
                        if isinstance(val, (list, tuple)):
                            f_row.append("[" + ",".join(str(float(x)) for x in val) + "]")
                        else:
                            f_row.append(str(val))
                    elif isinstance(val, list):
                        # text[] array
                        f_row.append(val)
                    else:
                        f_row.append(val)
                formatted_rows.append(tuple(f_row))

            cols_str = ", ".join([f'"{c}"' for c in col_names])
            placeholders = ", ".join(["%s"] * len(col_names))

            insert_query = f"""
                INSERT INTO "{table}" ({cols_str})
                VALUES ({placeholders})
                ON CONFLICT DO NOTHING;
            """

            cur.executemany(insert_query, formatted_rows)
            pg_conn.commit()
            print(f"[OK] {table}: Migrated {len(formatted_rows)} rows successfully.")

        print("\nAll tables and seed records successfully replicated to Supabase!")

    except Exception as e:
        pg_conn.rollback()
        print(f"Migration error: {e}")
        raise e
    finally:
        cur.close()
        pg_conn.close()
        duck_conn.close()

if __name__ == "__main__":
    migrate()
