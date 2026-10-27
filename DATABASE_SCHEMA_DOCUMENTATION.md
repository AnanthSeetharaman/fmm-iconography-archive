# Five Metal Masonry (FMM) — Authoritative Database Schema Documentation
**Engines:** Supabase (PostgreSQL 15) & Embedded DuckDB (OLAP Mirror)  
**Total Tables:** 19  
**Audit Date:** October 2026

---
## 1. Executive Summary & Table Inventory

| # | Table Name | Category / Medallion Tier | Row Count | Column Count | Operational Status |
|---|:-----------|:--------------------------|:----------|:-------------|:-------------------|
| 1 | `ai_metadata_proposals` | Staging queue for autonomous Gemini Vision AI metadata proposals pending human curator review | 0 | 11 | Operational Staging (0 rows currently pending) |
| 2 | `audit_logs` | Curatorial audit trail capturing before/after JSON states of administrative mutations | 2 | 10 | Active Security Audit |
| 3 | `dictionary_entries` | Comprehensive Sanskrit iconographical glossary definitions | 6 | 8 | Active Supporting (6 rows) |
| 4 | `doc_ref_catalog` | Catalog of authoritative textual treatises (Kasyapa Shilpa Sastra, Mayamata, Manasara) | 5 | 11 | Active Knowledge Base (5 rows) |
| 5 | `param_config` | Dynamic application settings, pricing, free-trial limits, OAuth, and GCP Vision configs | 47 | 11 | Active System Config (47 rows) |
| 6 | `periods_dynasties` | Historical chronologies and dynasties (Early Chola, Vijayanagara, Pallava, Nayaka) | 0 | 6 | Operational (0 rows - dynastic eras currently tagged in slide metadata) |
| 7 | `places` | Sacred temple sites, historic sculpture centers, and museum archival locations | 3 | 12 | Active Supporting (3 rows) |
| 8 | `premium_download_requests` | Manual offline UPI/GPay monograph license unlock requests (pre-automated billing) | 0 | 8 | Operational Fallback (0 rows) |
| 9 | `series` | Core Archival Monograph Series / Volumes (e | 19 | 10 | Active Core |
| 10 | `studies` | Individual Curated Research Studies / Chapters within a series (160 monographs) | 160 | 21 | Active Core |
| 11 | `study_slides` | Archival Photographic Plates, Slide Metadata, Verified OCR, Epigraphy, and Canonical Texts (234 plates) | 234 | 22 | Active Core |
| 12 | `study_taxonomy_mappings` | Relational many-to-many mapping between studies and canonical taxonomy terms | 0 | 8 | Operational (0 rows - tags currently stored in study_slides.tags JSON) |
| 13 | `taxonomy_terms` | Standardized Sanskrit Shilpa Shastra vocabulary terms with IAST diacritics | 30 | 13 | Active Taxonomy |
| 14 | `taxonomy_types` | High-level canonical classification tiers (Divinity, Murti Bheda, Hasta, Asana, Vahana, Ayudha) | 6 | 4 | Active Taxonomy |
| 15 | `term_aliases` | Phonetic, regional, and multilingual variant spellings to power fuzzy search | 36 | 5 | Active Taxonomy |
| 16 | `user_behavior_logs` | Real-time search telemetry, study view tracking, and trial limits telemetry | 205 | 9 | Active Telemetry (205 rows) |
| 17 | `user_downloads` | Immutable ledger of licensed 300 DPI plate and study PDF downloads and quota tracking | 1 | 8 | Active Licensing & Quota |
| 18 | `user_subscriptions` | Membership tiers (trial_member, student, scholar_pro) and billing state | 1 | 22 | Active Billing |
| 19 | `users` | IAM identities, scholar profiles, and Google SSO authentication accounts | 2 | 8 | Active Auth & IAM |

---

## 2. Table Utilization & 'Unused Tables' Analysis

Of the **19 tables** in the database, **15 are actively populated and in continuous production use**.
There are **4 tables currently holding 0 rows**, which exist for specific architectural workflows:

1. **`study_taxonomy_mappings` (0 rows):** Designed for normalized many-to-many indexing between studies and controlled vocabulary (`taxonomy_terms`). Currently, the system uses self-contained JSON tags on `study_slides.tags`. The table, API endpoints, and search integration are retained so that full relational semantic linking can be enabled at any time without schema migration.
2. **`ai_metadata_proposals` (0 rows):** A staging buffer for AI-generated metadata. When the autonomous batch OCR pipeline runs, proposals sit here until a curator clicks *Approve*. Once approved, proposals commit to `study_slides` and the queue clears.
3. **`periods_dynasties` (0 rows):** Built to store canonical dynastic timelines (Early Chola, Middle Chola, Pallava, Vijayanagara). Dynastic tags are currently stored inline within study captions and slide tags.
4. **`premium_download_requests` (0 rows):** The original manual offline UPI payment request queue. Now that the app features automated Google SSO, Razorpay/GPay web checkout, and automated 30-Day Free Trial quotas, manual offline requests are rarely submitted.

> [!TIP]
> **Recommendation:** Keep all 19 tables intact. They require negligible storage (~zero bytes for empty tables) and are formally registered in the Admin Table Studio (`/#admin_studio`) and cascading deletion tree (`crud_service.py`). Dropping any of them would cause syntax errors in the Admin Studio.

---

## 3. Comprehensive Column Data Dictionary

### 3.1 `ai_metadata_proposals`
**Description:** Staging queue for autonomous Gemini Vision AI metadata proposals pending human curator review.  
**Status:** Operational Staging (0 rows currently pending) · **Rows:** 0 · **Columns:** 11

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `study_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `studys` |
| 3 | `slide_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `slides` |
| 4 | `slide_number` | `integer` | NULL | `-` | System field |
| 5 | `suggested_taxonomy_type` | `character varying` | NOT NULL | `-` | System field |
| 6 | `raw_suggested_term` | `character varying` | NOT NULL | `-` | System field |
| 7 | `mapped_term_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `mapped_terms` |
| 8 | `confidence_score` | `double precision` | NULL | `0.85` | System field |
| 9 | `evidence_snippet` | `text` | NULL | `-` | System field |
| 10 | `review_status` | `character varying` | NULL | `'pending'::character varying` | Audit timestamp |
| 11 | `curator_notes` | `text` | NULL | `-` | Audit timestamp |


### 3.2 `audit_logs`
**Description:** Curatorial audit trail capturing before/after JSON states of administrative mutations.  
**Status:** Active Security Audit · **Rows:** 2 · **Columns:** 10

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `table_name` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 3 | `record_id` | `character varying` | NOT NULL | `-` | Foreign Key (FK) -> `records` |
| 4 | `action` | `character varying` | NOT NULL | `-` | System field |
| 5 | `user_email` | `character varying` | NOT NULL | `-` | System field |
| 6 | `user_role` | `character varying` | NOT NULL | `-` | State / access classification |
| 7 | `changed_fields_json` | `text` | NULL | `-` | System field |
| 8 | `previous_state_json` | `text` | NULL | `-` | Audit timestamp |
| 9 | `new_state_json` | `text` | NULL | `-` | Audit timestamp |
| 10 | `timestamp` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | System field |


### 3.3 `dictionary_entries`
**Description:** Comprehensive Sanskrit iconographical glossary definitions.  
**Status:** Active Supporting (6 rows) · **Rows:** 6 · **Columns:** 8

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `slug` | `character varying` | NOT NULL | `-` | System field |
| 3 | `headword` | `character varying` | NOT NULL | `-` | System field |
| 4 | `iast_headword` | `character varying` | NULL | `-` | System field |
| 5 | `part_of_speech` | `character varying` | NULL | `-` | System field |
| 6 | `etymology` | `character varying` | NULL | `-` | System field |
| 7 | `definition` | `text` | NOT NULL | `-` | System field |
| 8 | `extended_notes` | `text` | NULL | `-` | System field |


### 3.4 `doc_ref_catalog`
**Description:** Catalog of authoritative textual treatises (Kasyapa Shilpa Sastra, Mayamata, Manasara).  
**Status:** Active Knowledge Base (5 rows) · **Rows:** 5 · **Columns:** 11

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `doc_ref` | `character varying` | NOT NULL | `-` | System field |
| 2 | `doc_name` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 3 | `corpus` | `character varying` | NULL | `-` | System field |
| 4 | `section` | `character varying` | NULL | `-` | System field |
| 5 | `author_or_tradition` | `character varying` | NULL | `-` | System field |
| 6 | `language` | `character varying` | NULL | `-` | System field |
| 7 | `applicability_to_iconography` | `text` | NULL | `-` | System field |
| 8 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |
| 9 | `updated_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |
| 10 | `created_by` | `character varying` | NULL | `'curator'::character varying` | Audit timestamp |
| 11 | `updated_by` | `character varying` | NULL | `'curator'::character varying` | Audit timestamp |


### 3.5 `param_config`
**Description:** Dynamic application settings, pricing, free-trial limits, OAuth, and GCP Vision configs.  
**Status:** Active System Config (47 rows) · **Rows:** 47 · **Columns:** 11

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `param_group` | `character varying` | NOT NULL | `-` | System field |
| 3 | `param_key` | `character varying` | NOT NULL | `-` | System field |
| 4 | `param_value` | `text` | NOT NULL | `-` | System field |
| 5 | `value_type` | `character varying` | NULL | `'string'::character varying` | System field |
| 6 | `description` | `text` | NULL | `-` | System field |
| 7 | `is_sensitive` | `boolean` | NULL | `false` | System field |
| 8 | `created_by` | `character varying` | NULL | `'system'::character varying` | Audit timestamp |
| 9 | `updated_by` | `character varying` | NULL | `'system'::character varying` | Audit timestamp |
| 10 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |
| 11 | `updated_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |


### 3.6 `periods_dynasties`
**Description:** Historical chronologies and dynasties (Early Chola, Vijayanagara, Pallava, Nayaka).  
**Status:** Operational (0 rows - dynastic eras currently tagged in slide metadata) · **Rows:** 0 · **Columns:** 6

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `integer` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `slug` | `character varying` | NOT NULL | `-` | System field |
| 3 | `name` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 4 | `time_span` | `character varying` | NULL | `-` | System field |
| 5 | `region` | `character varying` | NULL | `-` | System field |
| 6 | `description` | `text` | NULL | `-` | System field |


### 3.7 `places`
**Description:** Sacred temple sites, historic sculpture centers, and museum archival locations.  
**Status:** Active Supporting (3 rows) · **Rows:** 3 · **Columns:** 12

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `slug` | `character varying` | NOT NULL | `-` | System field |
| 3 | `name` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 4 | `native_name` | `character varying` | NULL | `-` | Display name / canonical title |
| 5 | `temple_name` | `character varying` | NULL | `-` | Display name / canonical title |
| 6 | `deity_enshrined` | `character varying` | NULL | `-` | System field |
| 7 | `tradition` | `character varying` | NULL | `-` | System field |
| 8 | `town_city` | `character varying` | NOT NULL | `-` | System field |
| 9 | `district` | `character varying` | NULL | `-` | System field |
| 10 | `state` | `character varying` | NOT NULL | `-` | Audit timestamp |
| 11 | `country` | `character varying` | NULL | `'India'::character varying` | System field |
| 12 | `notes` | `text` | NULL | `-` | System field |


### 3.8 `premium_download_requests`
**Description:** Manual offline UPI/GPay monograph license unlock requests (pre-automated billing).  
**Status:** Operational Fallback (0 rows) · **Rows:** 0 · **Columns:** 8

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `study_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `studys` |
| 3 | `user_email` | `character varying` | NOT NULL | `-` | System field |
| 4 | `payment_method` | `character varying` | NULL | `'gpay'::character varying` | System field |
| 5 | `transaction_ref` | `character varying` | NULL | `-` | System field |
| 6 | `amount_inr` | `double precision` | NULL | `499.0` | System field |
| 7 | `status` | `character varying` | NULL | `'completed'::character varying` | Audit timestamp |
| 8 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |


### 3.9 `series`
**Description:** Core Archival Monograph Series / Volumes (e.g. Panchaloha Primer, Dictionary of Iconography, Tala, Mythics).  
**Status:** Active Core · **Rows:** 19 · **Columns:** 10

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `integer` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `slug` | `character varying` | NULL | `-` | System field |
| 3 | `name` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 4 | `scope` | `character varying` | NOT NULL | `-` | System field |
| 5 | `status` | `character varying` | NOT NULL | `-` | Audit timestamp |
| 6 | `cover_image_url` | `character varying` | NULL | `-` | Asset URI (GCS or Local CDN) |
| 7 | `sort_order` | `integer` | NULL | `0` | System field |
| 8 | `embedding` | `USER-DEFINED` | NULL | `-` | Dense vector embedding for semantic search |
| 9 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |
| 10 | `updated_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |


### 3.10 `studies`
**Description:** Individual Curated Research Studies / Chapters within a series (160 monographs).  
**Status:** Active Core · **Rows:** 160 · **Columns:** 21

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `slug` | `character varying` | NOT NULL | `-` | System field |
| 3 | `title` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 4 | `subtitle` | `character varying` | NULL | `-` | Display name / canonical title |
| 5 | `study_number` | `character varying` | NULL | `-` | System field |
| 6 | `series_id` | `integer` | NULL | `-` | Foreign Key (FK) -> `seriess` |
| 7 | `content_type` | `character varying` | NULL | `'study'::character varying` | System field |
| 8 | `access_level` | `character varying` | NULL | `'public'::character varying` | System field |
| 9 | `status` | `character varying` | NULL | `'published'::character varying` | Audit timestamp |
| 10 | `summary_markdown` | `text` | NULL | `-` | System field |
| 11 | `original_publication_date` | `date` | NULL | `-` | Audit timestamp |
| 12 | `cover_image_url` | `character varying` | NULL | `-` | Asset URI (GCS or Local CDN) |
| 13 | `total_slides` | `integer` | NULL | `0` | System field |
| 14 | `search_keywords` | `text` | NULL | `-` | System field |
| 15 | `curator_notes` | `text` | NULL | `-` | Audit timestamp |
| 16 | `embedding` | `USER-DEFINED` | NULL | `-` | Dense vector embedding for semantic search |
| 17 | `required_tier` | `character varying` | NULL | `'free'::character varying` | State / access classification |
| 18 | `is_blocked` | `boolean` | NULL | `false` | System field |
| 19 | `block_reason` | `character varying` | NULL | `-` | System field |
| 20 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |
| 21 | `updated_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |


### 3.11 `study_slides`
**Description:** Archival Photographic Plates, Slide Metadata, Verified OCR, Epigraphy, and Canonical Texts (234 plates).  
**Status:** Active Core · **Rows:** 234 · **Columns:** 22

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `study_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `studys` |
| 3 | `slide_number` | `integer` | NOT NULL | `-` | System field |
| 4 | `slide_title` | `character varying` | NULL | `-` | Display name / canonical title |
| 5 | `image_url` | `character varying` | NOT NULL | `-` | Asset URI (GCS or Local CDN) |
| 6 | `thumbnail_url` | `character varying` | NULL | `-` | Asset URI (GCS or Local CDN) |
| 7 | `caption` | `text` | NULL | `-` | System field |
| 8 | `extracted_ocr_text` | `text` | NULL | `-` | Epigraphical / textual payload |
| 9 | `cleaned_text` | `text` | NULL | `-` | Epigraphical / textual payload |
| 10 | `visual_elements_summary` | `text` | NULL | `-` | System field |
| 11 | `sort_order` | `integer` | NULL | `0` | System field |
| 12 | `embedding` | `USER-DEFINED` | NULL | `-` | Dense vector embedding for semantic search |
| 13 | `is_public` | `boolean` | NULL | `false` | System field |
| 14 | `tags` | `ARRAY` | NULL | `-` | System field |
| 15 | `tags_embedding` | `USER-DEFINED` | NULL | `-` | Dense vector embedding for semantic search |
| 16 | `ocr_engine` | `character varying` | NULL | `-` | Epigraphical / textual payload |
| 17 | `language_tag` | `character varying` | NULL | `'en-US'::character varying` | System field |
| 18 | `word_count` | `integer` | NULL | `0` | System field |
| 19 | `confidence_avg` | `double precision` | NULL | `0.95` | System field |
| 20 | `tokens_json` | `text` | NULL | `-` | System field |
| 21 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |
| 22 | `updated_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |


### 3.12 `study_taxonomy_mappings`
**Description:** Relational many-to-many mapping between studies and canonical taxonomy terms.  
**Status:** Operational (0 rows - tags currently stored in study_slides.tags JSON) · **Rows:** 0 · **Columns:** 8

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `study_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `studys` |
| 3 | `term_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `terms` |
| 4 | `relevance_level` | `character varying` | NULL | `'materially_discussed'::cha...` | System field |
| 5 | `confidence_score` | `double precision` | NULL | `1.0` | System field |
| 6 | `slide_numbers` | `character varying` | NULL | `-` | System field |
| 7 | `curator_verified` | `boolean` | NULL | `true` | Audit timestamp |
| 8 | `curator_notes` | `text` | NULL | `-` | Audit timestamp |


### 3.13 `taxonomy_terms`
**Description:** Standardized Sanskrit Shilpa Shastra vocabulary terms with IAST diacritics.  
**Status:** Active Taxonomy · **Rows:** 30 · **Columns:** 13

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `taxonomy_type_id` | `integer` | NULL | `-` | Foreign Key (FK) -> `taxonomy_types` |
| 3 | `parent_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `parents` |
| 4 | `canonical_name` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 5 | `iast_name` | `character varying` | NULL | `-` | Display name / canonical title |
| 6 | `slug` | `character varying` | NOT NULL | `-` | System field |
| 7 | `description` | `text` | NULL | `-` | System field |
| 8 | `dictionary_entry_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `dictionary_entrys` |
| 9 | `place_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `places` |
| 10 | `period_id` | `integer` | NULL | `-` | Foreign Key (FK) -> `periods` |
| 11 | `is_active` | `boolean` | NULL | `true` | System field |
| 12 | `display_order` | `integer` | NULL | `0` | System field |
| 13 | `embedding` | `USER-DEFINED` | NULL | `-` | Dense vector embedding for semantic search |


### 3.14 `taxonomy_types`
**Description:** High-level canonical classification tiers (Divinity, Murti Bheda, Hasta, Asana, Vahana, Ayudha).  
**Status:** Active Taxonomy · **Rows:** 6 · **Columns:** 4

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `integer` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `code` | `character varying` | NOT NULL | `-` | System field |
| 3 | `name` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 4 | `description` | `text` | NULL | `-` | System field |


### 3.15 `term_aliases`
**Description:** Phonetic, regional, and multilingual variant spellings to power fuzzy search.  
**Status:** Active Taxonomy · **Rows:** 36 · **Columns:** 5

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `term_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `terms` |
| 3 | `alias` | `character varying` | NOT NULL | `-` | System field |
| 4 | `alias_type` | `character varying` | NULL | `'spelling_variant'::charact...` | System field |
| 5 | `is_searchable` | `boolean` | NULL | `true` | System field |


### 3.16 `user_behavior_logs`
**Description:** Real-time search telemetry, study view tracking, and trial limits telemetry.  
**Status:** Active Telemetry (205 rows) · **Rows:** 205 · **Columns:** 9

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `user_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `users` |
| 3 | `session_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `sessions` |
| 4 | `event_type` | `character varying` | NOT NULL | `-` | System field |
| 5 | `resource_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `resources` |
| 6 | `event_payload_json` | `text` | NULL | `-` | System field |
| 7 | `ip_address` | `character varying` | NULL | `-` | System field |
| 8 | `user_agent` | `character varying` | NULL | `-` | System field |
| 9 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |


### 3.17 `user_downloads`
**Description:** Immutable ledger of licensed 300 DPI plate and study PDF downloads and quota tracking.  
**Status:** Active Licensing & Quota · **Rows:** 1 · **Columns:** 8

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `user_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `users` |
| 3 | `study_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `studys` |
| 4 | `slide_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `slides` |
| 5 | `license_ref` | `character varying` | NULL | `-` | System field |
| 6 | `resolution` | `character varying` | NULL | `'300dpi_master'::character ...` | System field |
| 7 | `ip_address` | `character varying` | NULL | `-` | System field |
| 8 | `downloaded_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |


### 3.18 `user_subscriptions`
**Description:** Membership tiers (trial_member, student, scholar_pro) and billing state.  
**Status:** Active Billing · **Rows:** 1 · **Columns:** 22

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `user_id` | `character varying` | NULL | `-` | Foreign Key (FK) -> `users` |
| 3 | `tier` | `character varying` | NULL | `'free'::character varying` | State / access classification |
| 4 | `status` | `character varying` | NULL | `'active'::character varying` | Audit timestamp |
| 5 | `billing_cycle` | `character varying` | NULL | `'monthly'::character varying` | System field |
| 6 | `amount_inr` | `double precision` | NULL | `0.0` | System field |
| 7 | `payment_due_amount` | `double precision` | NULL | `0.0` | System field |
| 8 | `id_proof_url` | `character varying` | NULL | `-` | Asset URI (GCS or Local CDN) |
| 9 | `verification_status` | `character varying` | NULL | `'approved'::character varying` | Audit timestamp |
| 10 | `institution_name` | `character varying` | NULL | `-` | Display name / canonical title |
| 11 | `verified_by` | `character varying` | NULL | `-` | System field |
| 12 | `verified_at` | `timestamp with time zone` | NULL | `-` | Audit timestamp |
| 13 | `last_payment_date` | `timestamp with time zone` | NULL | `-` | Audit timestamp |
| 14 | `next_billing_date` | `timestamp with time zone` | NULL | `-` | Audit timestamp |
| 15 | `payment_method` | `character varying` | NULL | `'gpay'::character varying` | System field |
| 16 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |
| 17 | `id_card_hash` | `character varying` | NULL | `-` | System field |
| 18 | `llm_extracted_name` | `character varying` | NULL | `-` | Display name / canonical title |
| 19 | `llm_extracted_institution` | `character varying` | NULL | `-` | System field |
| 20 | `llm_extracted_id_number` | `character varying` | NULL | `-` | System field |
| 21 | `llm_verification_status` | `character varying` | NULL | `'pending'::character varying` | Audit timestamp |
| 22 | `llm_verification_notes` | `text` | NULL | `-` | Audit timestamp |


### 3.19 `users`
**Description:** IAM identities, scholar profiles, and Google SSO authentication accounts.  
**Status:** Active Auth & IAM · **Rows:** 2 · **Columns:** 8

| # | Column Name | Data Type | Nullable | Default | Description & Role |
|---|:------------|:----------|:---------|:--------|:-------------------|
| 1 | `id` | `character varying` | NOT NULL | `-` | **Primary Key (PK)** |
| 2 | `email` | `character varying` | NOT NULL | `-` | System field |
| 3 | `full_name` | `character varying` | NOT NULL | `-` | Display name / canonical title |
| 4 | `avatar_url` | `character varying` | NULL | `-` | Asset URI (GCS or Local CDN) |
| 5 | `role` | `character varying` | NULL | `'scholar'::character varying` | State / access classification |
| 6 | `google_sub` | `character varying` | NULL | `-` | System field |
| 7 | `created_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |
| 8 | `last_login_at` | `timestamp with time zone` | NULL | `CURRENT_TIMESTAMP` | Audit timestamp |

