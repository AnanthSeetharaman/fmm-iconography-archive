"""
108 Tandava — 108 Dance Postures of Shiva (TANDAVA_108_V1)
Series-Specific Visual OCR, AI Processing, Reusable Multi-Entry Schema & Search Service.

Implements the complete TANDAVA_108_V1 Developer Implementation Specification:
- Preserves original authored high-resolution plates (Title, Introduction, Sets 1..18) with SHA-256 checksums.
- Does NOT physically split composite plates into 108 archival plates; creates independent child records
  in reusable `plate_content_entries` linked to their parent archival plate.
- Stores structured `karana_features`, `karana_relationships`, `entry_technical_notes`,
  `entry_visual_regions` (normalised [x, y, w, h] crops), and child-level `entry_taxonomy`.
- Supports one-time backend batch ingestion, Completeness Validation Report, dynamic Karana Index,
  and Gemini Vision spatial extraction for Sets 3..18 when supplied.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from config import LLM_MODEL
from database import get_db
from embedding_service import strip_diacritics

TANDAVA_PROFILE_ID = "TANDAVA_108_V1"
TANDAVA_SERIES_ID = 6
TANDAVA_SERIES_NAME = "108 Tandava"
TANDAVA_FULL_TITLE = "108 Dance Postures of Shiva"
TANDAVA_SERIES_SLUG = "108-tandava"
TANDAVA_STUDY_OVERVIEW = (
    "A study of the 108 karanas associated with Siva's dance tradition, examining each pose "
    "through its characteristic stance, leg position, arm and hand movements, and overall bodily "
    "disposition as represented in sculptural and textual traditions."
)

# Section 06: 22 Classification Framework Categories
TANDAVA_CATEGORIES = [
    "Karana Identity",
    "Meaning",
    "Divine Association",
    "Overall Bodily Disposition",
    "Sthana & Stance",
    "Leg Position",
    "Thigh Position",
    "Foot Position & Movement",
    "Hip Position",
    "Arm Position",
    "Hand Placement",
    "Mudra & Hasta",
    "Palm Orientation",
    "Wrist Movement",
    "Finger Configuration",
    "Neck Position",
    "Shoulder Position",
    "Direction",
    "Movement Pattern",
    "Technical Terminology",
    "Textual Sources",
    "Visual Representation",
]

# Section 18: Permanent AI Processing Instructions for TANDAVA_108_V1
TANDAVA_108_V1_PROMPT_INSTRUCTIONS = """PERMANENT SERIES-SPECIFIC AI PROCESSING INSTRUCTIONS
Profile: TANDAVA_108_V1
Study: 108 Tandava — 108 Dance Postures of Shiva

Role and objective: Process, classify and index archival plates belonging to the study. The primary
objective is accurate retrieval of individual Karanas and their associated technical terminology, bodily
positions, gestures and movements across the entire Archives. The original authored plate is the
authoritative source.

1. Identify plate type: Classify each plate as title, introduction, karana_content or other.
   Do not apply Karana extraction rules to title or introduction plates.
2. Identify plate sequence: Extract set number, total sets (18) and Karana numbers wherever present.
   Preserve original sequence. Flag missing, conflicting or duplicate numbers.
3. Segment individual Karanas: Identify each independent entry (two columns, three rows; reading
   vertically down left column, then down right column). Associate its number, name, meaning,
   illustration, description and supplementary notes. Never combine adjacent entries.
4. Perform faithful OCR: Preserve original wording, spelling, punctuation, qualifications and
   technical terminology. Distinguish primary description from italic supplementary explanation.
   Flag uncertain text; do not invent missing words.
5. Extract metadata: Capture karana_number, original_name, normalised_name (IAST), meaning,
   primary_description, supplementary technical_notes, associated illustration region, and explicit
   references. Keep original and normalised terms separate.
6. Classify iconographic information: Populate only evidence-supported categories across bodily
   disposition, stance, legs, thighs, feet, hips, arms, hands, Mudra & Hasta, palm orientation,
   wrist movement, finger configuration, neck, shoulders, direction/laterality, and movement patterns.
7. Extract contextual relationships: Associate each gesture, position and movement with the correct
   entry and body region. Preserve left-right and directional qualifiers. Distinguish described
   movement from static illustrated positions. Never transfer features between entries.
8. Analyse illustrations: Detect each independent illustration and record normalised [x, y, w, h]
   coordinates in [0, 1] origin top-left. Do not redraw or reinterpret. No unsupported Hasta,
   ornament, crown or attribute becomes an approved tag merely because visible.
9. Taxonomy & normalisation: Reuse controlled vocabulary. Karana, Hasta and foot movement are
   distinct concepts — NEVER merge Talapuspaputa (Karana) and Puspaputa (Hasta) as synonyms.
10. Contextual relevance: Tier 1 = primary Karana identity; Tier 2 = explicitly described technical
    features, gestures and movements; Tier 3 = supporting explanations and descriptive observations;
    Tier 4 = eligible indirect associations. Do not generate final percentages.
11. Generate Plate Notes: Concise categorised notes per Karana preserving all material information
    and supplementary explanations. Do not introduce unstated Natya-sastra verses or external history.
"""

# Section 09 & 10: Controlled Vocabulary Additions & Approved Aliases for TANDAVA_108_V1
# Strictly keeps Karana identities (e.g. Talapuspaputa) separate from Hasta/Mudra concepts (e.g. Puspaputa).
TANDAVA_VOCAB_ADDITIONS = [
    # Study / Series Context Concepts
    {
        "id": "t_tandava_karana_group",
        "taxonomy_type_id": 6,  # Asana / Posture & Dance
        "parent_id": None,
        "canonical_name": "Karaṇa",
        "iast_name": "Karaṇa",
        "slug": "karana-dance-posture",
        "description": "Classical dance posture unit in the 108 Tāṇḍava tradition of Śiva.",
        "aliases": ["Karana", "Karanas", "108 Karanas", "Dance Posture", "Dance Postures of Shiva"],
    },
    {
        "id": "t_tandava_dance",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Tāṇḍava",
        "iast_name": "Tāṇḍava",
        "slug": "tandava",
        "description": "Sacred dance tradition of Śiva encompassing 108 Karaṇas.",
        "aliases": ["Tandava", "108 Tandava", "108 Dance Postures of Shiva", "Dance Iconography"],
    },
    # Set 1 Karana Primary Identities (Layer A — 01..06)
    {
        "id": "t_karana_001_talapuspaputa",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Talapuṣpapuṭa",
        "iast_name": "Talapuṣpapuṭa",
        "slug": "karana-001-talapuspaputa",
        "description": "Karana 01 (Handful of flowers): Puspaputa hands to the left side, right foot in Agratalasancara, hips bent sideways to the left.",
        "aliases": ["Talapuspaputa", "Talapushpaputa", "Handful of flowers", "Karana 1", "Karana 01"],
    },
    {
        "id": "t_karana_002_vartita",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Vartita",
        "iast_name": "Vartita",
        "slug": "karana-002-vartita",
        "description": "Karana 02 (Inverted): One hand in Vyavrtta, the other in Parivartita, both bent at the wrists and placed on the thighs.",
        "aliases": ["Vartita", "Inverted", "Karana 2", "Karana 02"],
    },
    {
        "id": "t_karana_003_valitoru",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Valitoru",
        "iast_name": "Valitoru",
        "slug": "karana-003-valitoru",
        "description": "Karana 03 (Folded thigh): Sukatunda hands in Vyavrtta and Parivartita and the thighs in Valita (bent).",
        "aliases": ["Valitoru", "Folded thigh", "Karana 3", "Karana 03"],
    },
    {
        "id": "t_karana_004_apaviddha",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Apaviddha",
        "iast_name": "Apaviddha",
        "slug": "karana-004-apaviddha",
        "description": "Karana 04 (Violently shaken): Right hand in Sukatunda gesture placed on right thigh with circular movement and left on chest.",
        "aliases": ["Apaviddha", "Violently shaken", "Karana 4", "Karana 04", "Karana number 4"],
    },
    {
        "id": "t_karana_005_samanakha",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Samanakha",
        "iast_name": "Samanakha",
        "slug": "karana-005-samanakha",
        "description": "Karana 05 (Level nails): Two feet touching toe to toe (nails in a straight line), hands hanging down, body in natural straight pose.",
        "aliases": ["Samanakha", "Level nails", "Karana 5", "Karana 05"],
    },
    {
        "id": "t_karana_006_lina",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Līna",
        "iast_name": "Līna",
        "slug": "karana-006-lina",
        "description": "Karana 06 (Inserted): Two Pataka hands in an Anjali gesture placed on the chest, neck stretched and shoulders drawn in.",
        "aliases": ["Lina", "Inserted", "Karana 6", "Karana 06"],
    },
    # Set 2 Karana Primary Identities (Layer A — 07..12)
    {
        "id": "t_karana_007_swastika_recita",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Svastika (Recita)",
        "iast_name": "Svastika (Recita)",
        "slug": "karana-007-swastika-recita",
        "description": "Karana 07 (Whirling cross): The two hands in Recita and Aviddha separated and placed on the hips.",
        "aliases": ["Swastika (Recita)", "Swastika Recita", "Svastika Recita", "Whirling cross", "Karana 7", "Karana 07"],
    },
    {
        "id": "t_karana_008_mandalaswastika",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Maṇḍalasvastika",
        "iast_name": "Maṇḍalasvastika",
        "slug": "karana-008-mandalaswastika",
        "description": "Karana 08 (Crossed region): Hands in Swastika raised above, palms inwards, in the Mandala posture.",
        "aliases": ["Mandalaswastika", "Mandalasvastika", "Crossed region", "Karana 8", "Karana 08"],
    },
    {
        "id": "t_karana_009_nikuttaka",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Nikuṭṭaka",
        "iast_name": "Nikuṭṭaka",
        "slug": "karana-009-nikuttaka",
        "description": "Karana 09 (Shouldered arms): Two hands bent at the elbow moved up and down between arm and head, feet bent.",
        "aliases": ["Nikuttaka", "Shouldered arms", "Karana 9", "Karana 09"],
    },
    {
        "id": "t_karana_010_ardhanikutta",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Ardhanikuṭṭa",
        "iast_name": "Ardhanikuṭṭa",
        "slug": "karana-010-ardhanikutta",
        "description": "Karana 10 (Half Shouldered arms): Bending (hanging low) arms and head and hand with fingers facing.",
        "aliases": ["Ardhanikutta", "Ardhanikuttaka", "Half Shouldered arms", "Karana 10"],
    },
    {
        "id": "t_karana_011_katichinna",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Kaṭicchinna",
        "iast_name": "Kaṭicchinna",
        "slug": "karana-011-katichinna",
        "description": "Karana 11 (Split waist): Hips bent alternately to both sides and Pallava hands on the head.",
        "aliases": ["Katichinna", "Katicchinna", "Split waist", "Karana 11"],
    },
    {
        "id": "t_karana_012_ardharecita",
        "taxonomy_type_id": 6,
        "parent_id": "t_tandava_karana_group",
        "canonical_name": "Ardharecita",
        "iast_name": "Ardharecita",
        "slug": "karana-012-ardharecita",
        "description": "Karana 12 (Half-whirl): Hand in Apaviddha, striking the floor with Suci (needle) foot, body bent to one side.",
        "aliases": ["Ardharecita", "Half-whirl", "Half whirl", "Karana 12"],
    },
    # Layer B — Technical Concepts: Hastas, Mudras, Palm Orientations & Foot/Body Movements
    {
        "id": "t_hasta_puspaputa",
        "taxonomy_type_id": 5,  # Mudra & Hasta
        "parent_id": None,
        "canonical_name": "Puṣpapuṭa",
        "iast_name": "Puṣpapuṭa",
        "slug": "hasta-puspaputa",
        "description": "Puṣpapuṭa Mudrā / Hasta: Depicted with palms open, bringing the little fingers together; symbolizes openness and acceptance.",
        "aliases": ["Puspaputa", "Pushpaputa", "Pushpaputa Mudra", "Puspaputa Hasta", "Puspaputa hands"],
    },
    {
        "id": "t_foot_agratalasancara",
        "taxonomy_type_id": 6,
        "parent_id": None,
        "canonical_name": "Agratalasañcāra",
        "iast_name": "Agratalasañcāra",
        "slug": "foot-agratalasancara",
        "description": "Foot gesture with the heels thrown up, the big toe put forward and the other toes bent.",
        "aliases": ["Agratalasancara", "Agratalasanchara", "Agratala sancara"],
    },
    {
        "id": "t_palm_vyavrtta",
        "taxonomy_type_id": 5,
        "parent_id": None,
        "canonical_name": "Vyāvṛtta",
        "iast_name": "Vyāvṛtta",
        "slug": "palm-vyavrtta",
        "description": "Open palms orientation in classical dance hand movement.",
        "aliases": ["Vyavrtta", "Vyavrutta", "Open palms"],
    },
    {
        "id": "t_palm_parivartita",
        "taxonomy_type_id": 5,
        "parent_id": None,
        "canonical_name": "Parivartita",
        "iast_name": "Parivartita",
        "slug": "palm-parivartita",
        "description": "Coiled or inverted palms orientation in classical dance hand movement.",
        "aliases": ["Parivartita", "Coiled palms", "Inverted palms"],
    },
    {
        "id": "t_hasta_sukatunda",
        "taxonomy_type_id": 5,
        "parent_id": None,
        "canonical_name": "Śukatuṇḍa",
        "iast_name": "Śukatuṇḍa",
        "slug": "hasta-sukatunda",
        "description": "Parrot's head gesture (Suka: parrot, tunda: head), depicted with ring finger and index finger bent.",
        "aliases": ["Sukatunda", "Shukatunda", "Sukatunda Hasta", "Sukatunda gesture", "Parrot head gesture"],
    },
    {
        "id": "t_thigh_valita",
        "taxonomy_type_id": 6,
        "parent_id": None,
        "canonical_name": "Valita",
        "iast_name": "Valita",
        "slug": "thigh-valita",
        "description": "Bent / folded thigh position in classical dance posture.",
        "aliases": ["Valita", "Bent thighs"],
    },
    {
        "id": "t_hasta_pataka",
        "taxonomy_type_id": 5,
        "parent_id": None,
        "canonical_name": "Patāka",
        "iast_name": "Patāka",
        "slug": "hasta-pataka",
        "description": "Patāka Hasta (flag): Gesture where all fingers are held straight close together and thumb is slightly bent.",
        "aliases": ["Pataka", "Pataka Hasta", "Pataka hands", "Flag gesture"],
    },
    {
        "id": "t_mudra_anjali_dance",
        "taxonomy_type_id": 5,
        "parent_id": None,
        "canonical_name": "Añjali",
        "iast_name": "Añjali",
        "slug": "mudra-anjali-tandava",
        "description": "Añjali gesture with two Patāka hands joined together, placed on the chest.",
        "aliases": ["Anjali", "Anjali gesture", "Anjali Hasta", "Anjali Mudra"],
    },
    {
        "id": "t_hasta_recita",
        "taxonomy_type_id": 5,
        "parent_id": None,
        "canonical_name": "Recita",
        "iast_name": "Recita",
        "slug": "hasta-recita",
        "description": "Two Hamsapaksha (swan's wings) hands with palms facing up moved up and down alternately.",
        "aliases": ["Recita", "Rechita", "Hamsapaksha", "Haṁsapakṣa"],
    },
    {
        "id": "t_hasta_aviddha",
        "taxonomy_type_id": 5,
        "parent_id": None,
        "canonical_name": "Āviddha",
        "iast_name": "Āviddha",
        "slug": "hasta-aviddha",
        "description": "Two Pataka hasta hands touching opposite shoulders, elbows and hands before moving outwards in a graceful (kutila) fashion.",
        "aliases": ["Aviddha", "Kutila"],
    },
    {
        "id": "t_hasta_pallava",
        "taxonomy_type_id": 5,
        "parent_id": None,
        "canonical_name": "Pallava",
        "iast_name": "Pallava",
        "slug": "hasta-pallava",
        "description": "Two Pataka hands held in front of the chest and crossed at the wrist.",
        "aliases": ["Pallava", "Pallava hands", "Pallava Hasta"],
    },
    {
        "id": "t_foot_suci",
        "taxonomy_type_id": 6,
        "parent_id": None,
        "canonical_name": "Sūcī (Foot)",
        "iast_name": "Sūcī",
        "slug": "foot-suci",
        "description": "Suci (needle) foot position striking the floor.",
        "aliases": ["Suci", "Suchi", "Suci foot", "Needle foot"],
    },
    {
        "id": "t_stance_mandala",
        "taxonomy_type_id": 6,
        "parent_id": None,
        "canonical_name": "Maṇḍala (Posture)",
        "iast_name": "Maṇḍala",
        "slug": "stance-mandala",
        "description": "Mandala dance stance posture.",
        "aliases": ["Mandala", "Mandala posture", "Mandala Sthana"],
    },
]

_TANDAVA_SCHEMA_READY = False


def compute_file_sha256(file_path: Optional[str]) -> Optional[str]:
    if not file_path or not os.path.exists(file_path):
        return None
    h = hashlib.sha256()
    with open(file_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def get_image_dimensions(file_path: Optional[str]) -> Tuple[Optional[int], Optional[int]]:
    if not file_path or not os.path.exists(file_path):
        return None, None
    try:
        from PIL import Image
        with Image.open(file_path) as im:
            return int(im.size[0]), int(im.size[1])
    except Exception:
        return None, None


def ensure_tandava_schema_and_profile(conn, force: bool = False) -> Dict[str, Any]:
    """
    Creates the reusable multi-entry composite-plate schema (`plate_content_entries`,
    `karana_features`, `karana_relationships`, `entry_technical_notes`,
    `entry_visual_regions`, `entry_taxonomy`, `tandava_plate_metadata`), registers
    `TANDAVA_108_V1` in `ocr_processing_profiles`, and seeds controlled vocabulary terms.
    """
    global _TANDAVA_SCHEMA_READY
    if _TANDAVA_SCHEMA_READY and not force:
        return {"status": "ready"}

    # Ensure shared ocr_processing_profiles & ocr_processing_runs exist
    from gitd_profile_service import ensure_gitd_schema_and_profile
    ensure_gitd_schema_and_profile(conn)

    # 1. Parent plate classification & set metadata
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tandava_plate_metadata (
            plate_id VARCHAR PRIMARY KEY,
            study_id VARCHAR NOT NULL,
            series_id INTEGER NOT NULL DEFAULT 6,
            plate_type VARCHAR NOT NULL,
            set_number INTEGER,
            total_sets INTEGER DEFAULT 18,
            karana_start INTEGER,
            karana_end INTEGER,
            source_width INTEGER,
            source_height INTEGER,
            image_sha256 VARCHAR,
            profile_id VARCHAR NOT NULL DEFAULT 'TANDAVA_108_V1',
            profile_version VARCHAR NOT NULL DEFAULT '1.0',
            run_id VARCHAR,
            review_status VARCHAR DEFAULT 'approved',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 2. Reusable independent child entries table (supports 108 Tandava, 108 Divya Desams, etc.)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS plate_content_entries (
            entry_id VARCHAR PRIMARY KEY,
            plate_id VARCHAR NOT NULL,
            study_id VARCHAR NOT NULL,
            series_id INTEGER NOT NULL,
            entry_type VARCHAR NOT NULL DEFAULT 'karana',
            entry_number INTEGER NOT NULL,
            entry_order INTEGER NOT NULL,
            set_number INTEGER,
            original_name VARCHAR NOT NULL,
            normalised_name VARCHAR,
            meaning VARCHAR,
            primary_description TEXT,
            plate_notes_json TEXT,
            uncertain_words_json TEXT,
            review_status VARCHAR NOT NULL DEFAULT 'approved',
            profile_id VARCHAR NOT NULL DEFAULT 'TANDAVA_108_V1',
            profile_version VARCHAR NOT NULL DEFAULT '1.0',
            run_id VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    for idx_sql in [
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_pce_series_entry_num ON plate_content_entries (series_id, entry_type, entry_number);",
        "CREATE INDEX IF NOT EXISTS idx_pce_plate_order ON plate_content_entries (plate_id, entry_order);",
        "CREATE INDEX IF NOT EXISTS idx_pce_study ON plate_content_entries (study_id);",
    ]:
        try:
            conn.execute(idx_sql)
        except Exception:
            pass

    # 3. Structured body positions & movement features
    conn.execute("""
        CREATE TABLE IF NOT EXISTS karana_features (
            feature_id VARCHAR PRIMARY KEY,
            entry_id VARCHAR NOT NULL,
            plate_id VARCHAR NOT NULL,
            category VARCHAR NOT NULL,
            feature_key VARCHAR NOT NULL,
            feature_value TEXT NOT NULL,
            laterality VARCHAR,
            direction VARCHAR,
            is_movement BOOLEAN DEFAULT FALSE,
            evidence_text TEXT,
            review_status VARCHAR NOT NULL DEFAULT 'approved',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_kf_entry ON karana_features (entry_id);")
    except Exception:
        pass

    # 4. Context-scoped relationships (Section 08)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS karana_relationships (
            relationship_id VARCHAR PRIMARY KEY,
            entry_id VARCHAR NOT NULL,
            plate_id VARCHAR NOT NULL,
            subject VARCHAR NOT NULL,
            predicate VARCHAR NOT NULL,
            object VARCHAR NOT NULL,
            object_term_id VARCHAR,
            body_region VARCHAR,
            laterality VARCHAR,
            qualifier TEXT,
            evidence_text TEXT,
            review_status VARCHAR NOT NULL DEFAULT 'approved',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_kr_entry ON karana_relationships (entry_id);")
    except Exception:
        pass

    # 5. Separated supplementary technical notes (Section 07)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS entry_technical_notes (
            note_id VARCHAR PRIMARY KEY,
            entry_id VARCHAR NOT NULL,
            plate_id VARCHAR NOT NULL,
            term VARCHAR NOT NULL,
            term_id VARCHAR,
            description TEXT NOT NULL,
            evidence_text TEXT,
            review_status VARCHAR NOT NULL DEFAULT 'approved',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_etn_entry ON entry_technical_notes (entry_id);")
    except Exception:
        pass

    # 6. Normalised [x, y, width, height] visual regions (Section 16)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS entry_visual_regions (
            region_id VARCHAR PRIMARY KEY,
            entry_id VARCHAR NOT NULL UNIQUE,
            plate_id VARCHAR NOT NULL,
            illustration_region_json TEXT,
            description_region_json TEXT,
            technical_notes_region_json TEXT,
            entry_region_json TEXT,
            source_width INTEGER,
            source_height INTEGER,
            image_sha256 VARCHAR,
            visual_confidence DOUBLE PRECISION DEFAULT 0.98,
            review_status VARCHAR NOT NULL DEFAULT 'approved',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 7. Child-level approved taxonomy associations (Section 09)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS entry_taxonomy (
            id VARCHAR PRIMARY KEY,
            entry_id VARCHAR NOT NULL,
            plate_id VARCHAR NOT NULL,
            term_id VARCHAR,
            canonical_name VARCHAR NOT NULL,
            iast_name VARCHAR,
            category VARCHAR,
            layer VARCHAR DEFAULT 'B',
            relevance_level VARCHAR NOT NULL DEFAULT 'Material',
            evidence_text TEXT,
            confidence DOUBLE PRECISION DEFAULT 0.96,
            review_status VARCHAR NOT NULL DEFAULT 'approved',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_et_entry ON entry_taxonomy (entry_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_et_term ON entry_taxonomy (term_id);")
    except Exception:
        pass

    # Register TANDAVA_108_V1 in ocr_processing_profiles
    conn.execute(
        """
        INSERT INTO ocr_processing_profiles (
            profile_id, name, series_id, series_name, series_slug, version,
            content_type, primary_subject_type, extraction_method, tagging_method,
            prompt_instructions, categories_json, config_json, is_active, updated_by
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, 'system')
        ON CONFLICT (profile_id) DO UPDATE SET
            name = EXCLUDED.name,
            prompt_instructions = EXCLUDED.prompt_instructions,
            categories_json = EXCLUDED.categories_json,
            config_json = EXCLUDED.config_json,
            is_active = TRUE,
            updated_at = CURRENT_TIMESTAMP;
        """,
        (
            TANDAVA_PROFILE_ID,
            "108 Tandava — 108 Dance Postures of Shiva (Multi-Entry Karana Profile)",
            TANDAVA_SERIES_ID,
            TANDAVA_SERIES_NAME,
            TANDAVA_SERIES_SLUG,
            "1.0",
            "Illustrated Karana studies",
            "Individual Karana",
            "Spatial OCR and semantic segmentation",
            "Child-level 4-layer controlled taxonomy + plate-level aggregation",
            TANDAVA_108_V1_PROMPT_INSTRUCTIONS,
            json.dumps(TANDAVA_CATEGORIES, ensure_ascii=False),
            json.dumps(
                {
                    "expected_plates": 20,
                    "expected_content_sets": 18,
                    "expected_entries": 108,
                    "entries_per_set": 6,
                    "coordinate_convention": "normalised_xywh_top_left",
                },
                ensure_ascii=False,
            ),
        ),
    )

    # Seed controlled vocabulary terms & aliases (idempotent)
    _seed_tandava_vocabulary(conn)
    _TANDAVA_SCHEMA_READY = True
    return {"status": "ready", "profile_id": TANDAVA_PROFILE_ID}


def _seed_tandava_vocabulary(conn) -> None:
    """Seeds Karana primary identities and dance technical terms into taxonomy_terms & term_aliases."""
    for item in TANDAVA_VOCAB_ADDITIONS:
        tid = item["id"]
        exists = conn.execute("SELECT id FROM taxonomy_terms WHERE id = ?;", (tid,)).fetchone()
        if not exists:
            try:
                conn.execute(
                    """
                    INSERT INTO taxonomy_terms (
                        id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, description, is_active
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, TRUE)
                    ON CONFLICT (id) DO NOTHING;
                    """,
                    (
                        tid,
                        item["taxonomy_type_id"],
                        item.get("parent_id"),
                        item["canonical_name"],
                        item["iast_name"],
                        item["slug"],
                        item["description"],
                    ),
                )
            except Exception:
                pass
        for al in item.get("aliases") or []:
            al_clean = (al or "").strip()
            if not al_clean:
                continue
            al_norm = re.sub(r"[\s\-–—]+", " ", strip_diacritics(al_clean).lower()).strip()
            try:
                dup = conn.execute(
                    "SELECT id FROM term_aliases WHERE term_id = ? AND LOWER(alias) = ? LIMIT 1;",
                    (tid, al_clean.lower()),
                ).fetchone()
                if not dup:
                    conn.execute(
                        """
                        INSERT INTO term_aliases (id, term_id, alias, normalized_alias, alias_type, is_searchable)
                        VALUES (?, ?, ?, ?, 'variant', TRUE)
                        ON CONFLICT (id) DO NOTHING;
                        """,
                        (f"al_{uuid.uuid4().hex[:10]}", tid, al_clean, al_norm),
                    )
            except Exception:
                pass


# ==============================================================================
# AUTHORED REFERENCE FIXTURES: 4 SUPPLIED PLATES (Title, Intro, Set 1, Set 2)
# Faithful verbatim transcriptions from the 4 supplied plates & specification.
# ==============================================================================

def _build_reference_plates() -> List[Dict[str, Any]]:
    return [
        {
            "ref_id": "TANDAVA-REF-001",
            "plate_id": "pl_tandava_00_title",
            "study_id": "s_tandava_108",
            "slide_number": 1,
            "is_front_matter": True,
            "is_public": True,
            "slide_title": "108 Dance Postures of Shiva — Title Page",
            "plate_type": "title",
            "set_number": None,
            "total_sets": 18,
            "image_rel_path": "assets/plates/tandava/tandava_00_title.jpg",
            "raw_ocr": "ICONOGRAPHY\n108 DANCE POSTURES OF SHIVA\nFIVE METAL MASONRY",
            "overview": "Title plate for 108 Tandava — 108 Dance Postures of Shiva.",
            "entries": [],
        },
        {
            "ref_id": "TANDAVA-REF-002",
            "plate_id": "pl_tandava_00_intro",
            "study_id": "s_tandava_108",
            "slide_number": 2,
            "is_front_matter": True,
            "is_public": True,
            "slide_title": "108 Dance Postures of Shiva — Introduction",
            "plate_type": "introduction",
            "set_number": None,
            "total_sets": 18,
            "image_rel_path": "assets/plates/tandava/tandava_00_intro.jpg",
            "raw_ocr": f"ICONOGRAPHY\n108 DANCE POSTURES OF SHIVA\n{TANDAVA_STUDY_OVERVIEW}",
            "overview": TANDAVA_STUDY_OVERVIEW,
            "entries": [],
        },
        {
            "ref_id": "TANDAVA-REF-003",
            "plate_id": "pl_tandava_set_01",
            "study_id": "s_tandava_108",
            "slide_number": 3,
            "is_front_matter": False,
            "is_public": True,
            "slide_title": "Set 1 of 18 — Karanas 1–6 (Talapuṣpapuṭa to Līna)",
            "plate_type": "karana_content",
            "set_number": 1,
            "total_sets": 18,
            "karana_start": 1,
            "karana_end": 6,
            "image_rel_path": "assets/plates/tandava/tandava_set_01.jpg",
            "overview": "Composite archival plate Set 1 of 18 illustrating Karanas 01–06: Talapuṣpapuṭa, Vartita, Valitoru, Apaviddha, Samanakha, and Līna.",
            "entries": [
                {
                    "entry_id": "karana_001",
                    "karana_number": 1,
                    "entry_order": 1,
                    "original_name": "Talapuspaputa",
                    "normalised_name": "Talapuṣpapuṭa",
                    "meaning": "Handful of flowers",
                    "primary_description": "Puspaputa hands to the left side,the (right) foot in Agratalasancara and the side (hips) bend (sideways to the left).",
                    "technical_notes": [
                        {
                            "term": "Pushpaputa Mudra",
                            "term_id": "t_hasta_puspaputa",
                            "description": "Depicted with palms open, bringing the little fingers together, Pushpaputa Mudra symbolizes openness and acceptance",
                        },
                        {
                            "term": "Agratalasancara",
                            "term_id": "t_foot_agratalasancara",
                            "description": "A type of gesture made with the feet with the heels thrown up, the big toe put forward and the other toes bent & hips bent to the left",
                        },
                    ],
                    "features": [
                        {"category": "Mudra & Hasta", "key": "hasta", "value": "Puspaputa hands", "direction": "left", "evidence": "Puspaputa hands to the left side"},
                        {"category": "Foot Position & Movement", "key": "foot_movement", "value": "Agratalasancara", "laterality": "right", "evidence": "the (right) foot in Agratalasancara"},
                        {"category": "Hip Position", "key": "hip_position", "value": "Hips bent sideways to the left", "direction": "left", "evidence": "the side (hips) bend (sideways to the left)"},
                        {"category": "Palm Orientation", "key": "palm_orientation", "value": "Palms open, little fingers together", "evidence": "Depicted with palms open, bringing the little fingers together"},
                    ],
                    "relationships": [
                        {"subject": "Talapuspaputa", "predicate": "uses_hasta", "object": "Puspaputa", "object_term_id": "t_hasta_puspaputa", "body_region": "hands", "laterality": None, "qualifier": "to the left side", "evidence": "Puspaputa hands to the left side"},
                        {"subject": "Talapuspaputa", "predicate": "uses_foot_movement", "object": "Agratalasancara", "object_term_id": "t_foot_agratalasancara", "body_region": "foot", "laterality": "right", "qualifier": "right foot", "evidence": "the (right) foot in Agratalasancara"},
                        {"subject": "Talapuspaputa", "predicate": "has_hip_position", "object": "bent sideways to the left", "object_term_id": None, "body_region": "hips", "laterality": "left", "qualifier": "sideways to the left", "evidence": "the side (hips) bend (sideways to the left)"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_001_talapuspaputa", "canonical_name": "Talapuṣpapuṭa", "iast_name": "Talapuṣpapuṭa", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "1 — Talapuspaputa (Handful of flowers)"},
                        {"term_id": "t_hasta_puspaputa", "canonical_name": "Puṣpapuṭa", "iast_name": "Puṣpapuṭa", "category": "Mudra & Hasta", "layer": "B", "relevance_level": "Material", "evidence": "Puspaputa hands to the left side"},
                        {"term_id": "t_foot_agratalasancara", "canonical_name": "Agratalasañcāra", "iast_name": "Agratalasañcāra", "category": "Foot Position & Movement", "layer": "B", "relevance_level": "Material", "evidence": "the (right) foot in Agratalasancara"},
                    ],
                    "plate_notes": [
                        {"heading": "Hasta & hand placement", "text": "Puspaputa hands towards the left side."},
                        {"heading": "Foot position", "text": "Right foot in Agratalasancara."},
                        {"heading": "Bodily disposition", "text": "Hips bent sideways to the left."},
                        {"heading": "Technical notes", "text": "Puspaputa: open palms with little fingers brought together; associated on the plate with openness and acceptance. Agratalasancara: heels raised, big toe forward, other toes bent and hips bent to the left, as described."},
                    ],
                    "regions": {
                        "illustration_region": [0.032, 0.202, 0.160, 0.236],
                        "description_region": [0.195, 0.175, 0.295, 0.145],
                        "technical_notes_region": [0.195, 0.320, 0.305, 0.120],
                        "entry_region": [0.025, 0.175, 0.475, 0.268],
                    },
                },
                {
                    "entry_id": "karana_002",
                    "karana_number": 2,
                    "entry_order": 2,
                    "original_name": "Vartita",
                    "normalised_name": "Vartita",
                    "meaning": "Inverted",
                    "primary_description": "One hand in Vyavrtta, the other in Parivartita, both bent at the wrists, and then placed on the thighs.",
                    "technical_notes": [
                        {"term": "Vyavrtta", "term_id": "t_palm_vyavrtta", "description": "Open palms"},
                        {"term": "Parivartita", "term_id": "t_palm_parivartita", "description": "Coiled/Inverted palms"},
                    ],
                    "features": [
                        {"category": "Palm Orientation", "key": "palm_orientation", "value": "One hand in Vyavrtta, the other in Parivartita", "laterality": None, "evidence": "One hand in Vyavrtta, the other in Parivartita"},
                        {"category": "Wrist Movement", "key": "wrist_movement", "value": "Both wrists bent", "evidence": "both bent at the wrists"},
                        {"category": "Hand Placement", "key": "hand_placement", "value": "Placed on the thighs", "evidence": "and then placed on the thighs"},
                    ],
                    "relationships": [
                        {"subject": "Vartita", "predicate": "has_palm_orientation", "object": "Vyavrtta", "object_term_id": "t_palm_vyavrtta", "body_region": "hand", "laterality": None, "qualifier": "one hand (laterality unspecified)", "evidence": "One hand in Vyavrtta"},
                        {"subject": "Vartita", "predicate": "has_palm_orientation", "object": "Parivartita", "object_term_id": "t_palm_parivartita", "body_region": "hand", "laterality": None, "qualifier": "other hand (laterality unspecified)", "evidence": "the other in Parivartita"},
                        {"subject": "Vartita", "predicate": "has_wrist_movement", "object": "bent wrists", "object_term_id": None, "body_region": "wrists", "laterality": "both", "qualifier": "both bent at the wrists", "evidence": "both bent at the wrists"},
                        {"subject": "Vartita", "predicate": "has_hand_placement", "object": "thighs", "object_term_id": None, "body_region": "thighs", "laterality": "both", "qualifier": "placed on the thighs", "evidence": "and then placed on the thighs"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_002_vartita", "canonical_name": "Vartita", "iast_name": "Vartita", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "2 — Vartita (Inverted)"},
                        {"term_id": "t_palm_vyavrtta", "canonical_name": "Vyāvṛtta", "iast_name": "Vyāvṛtta", "category": "Palm Orientation", "layer": "B", "relevance_level": "Material", "evidence": "One hand in Vyavrtta"},
                        {"term_id": "t_palm_parivartita", "canonical_name": "Parivartita", "iast_name": "Parivartita", "category": "Palm Orientation", "layer": "B", "relevance_level": "Material", "evidence": "the other in Parivartita"},
                    ],
                    "plate_notes": [
                        {"heading": "Hand position", "text": "One hand in Vyavrtta and the other in Parivartita."},
                        {"heading": "Wrist position", "text": "Both wrists bent."},
                        {"heading": "Hand placement", "text": "Hands placed on thighs."},
                        {"heading": "Technical notes", "text": "Vyavrtta: open palms. Parivartita: coiled or inverted palms."},
                    ],
                    "regions": {
                        "illustration_region": [0.038, 0.457, 0.162, 0.236],
                        "description_region": [0.200, 0.450, 0.290, 0.120],
                        "technical_notes_region": [0.200, 0.570, 0.290, 0.050],
                        "entry_region": [0.025, 0.448, 0.475, 0.250],
                    },
                },
                {
                    "entry_id": "karana_003",
                    "karana_number": 3,
                    "entry_order": 3,
                    "original_name": "Valitoru",
                    "normalised_name": "Valitoru",
                    "meaning": "Folded thigh",
                    "primary_description": "Sukatunda hands in Vyavrtta and parivartita and the thighs in Valita (bent).",
                    "technical_notes": [
                        {
                            "term": "Sukatunda",
                            "term_id": "t_hasta_sukatunda",
                            "description": "Suka means parrot and tunda means head. So, the word sukatunda denotes the head of a parrot. Depicted with ring finger and index fingers bent.",
                        }
                    ],
                    "features": [
                        {"category": "Mudra & Hasta", "key": "hasta", "value": "Sukatunda hands", "evidence": "Sukatunda hands in Vyavrtta and parivartita"},
                        {"category": "Palm Orientation", "key": "palm_orientation", "value": "Vyavrtta and parivartita", "evidence": "in Vyavrtta and parivartita"},
                        {"category": "Thigh Position", "key": "thigh_position", "value": "Valita (bent)", "evidence": "the thighs in Valita (bent)"},
                        {"category": "Finger Configuration", "key": "finger_configuration", "value": "Ring finger and index fingers bent", "evidence": "Depicted with ring finger and index fingers bent."},
                    ],
                    "relationships": [
                        {"subject": "Valitoru", "predicate": "uses_hasta", "object": "Sukatunda", "object_term_id": "t_hasta_sukatunda", "body_region": "hands", "laterality": None, "qualifier": "Sukatunda hands", "evidence": "Sukatunda hands in Vyavrtta and parivartita"},
                        {"subject": "Valitoru", "predicate": "has_palm_orientation", "object": "Vyavrtta", "object_term_id": "t_palm_vyavrtta", "body_region": "hands", "laterality": None, "qualifier": "Vyavrtta", "evidence": "in Vyavrtta and parivartita"},
                        {"subject": "Valitoru", "predicate": "has_palm_orientation", "object": "Parivartita", "object_term_id": "t_palm_parivartita", "body_region": "hands", "laterality": None, "qualifier": "parivartita", "evidence": "in Vyavrtta and parivartita"},
                        {"subject": "Valitoru", "predicate": "has_thigh_position", "object": "Valita", "object_term_id": "t_thigh_valita", "body_region": "thighs", "laterality": "both", "qualifier": "bent", "evidence": "the thighs in Valita (bent)"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_003_valitoru", "canonical_name": "Valitoru", "iast_name": "Valitoru", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "3 — Valitoru (Folded thigh)"},
                        {"term_id": "t_hasta_sukatunda", "canonical_name": "Śukatuṇḍa", "iast_name": "Śukatuṇḍa", "category": "Mudra & Hasta", "layer": "B", "relevance_level": "Material", "evidence": "Sukatunda hands in Vyavrtta and parivartita"},
                        {"term_id": "t_palm_vyavrtta", "canonical_name": "Vyāvṛtta", "iast_name": "Vyāvṛtta", "category": "Palm Orientation", "layer": "B", "relevance_level": "Material", "evidence": "Sukatunda hands in Vyavrtta"},
                        {"term_id": "t_palm_parivartita", "canonical_name": "Parivartita", "iast_name": "Parivartita", "category": "Palm Orientation", "layer": "B", "relevance_level": "Material", "evidence": "Vyavrtta and parivartita"},
                        {"term_id": "t_thigh_valita", "canonical_name": "Valita", "iast_name": "Valita", "category": "Thigh Position", "layer": "B", "relevance_level": "Material", "evidence": "the thighs in Valita (bent)"},
                    ],
                    "plate_notes": [
                        {"heading": "Hasta", "text": "Sukatunda hands."},
                        {"heading": "Hand position", "text": "Vyavrtta and Parivartita."},
                        {"heading": "Thigh position", "text": "Valita (bent)."},
                        {"heading": "Technical notes", "text": "Suka means parrot and tunda means head. Sukatunda denotes the head of a parrot and is depicted with ring and index fingers bent."},
                    ],
                    "regions": {
                        "illustration_region": [0.044, 0.711, 0.160, 0.236],
                        "description_region": [0.212, 0.692, 0.285, 0.095],
                        "technical_notes_region": [0.212, 0.790, 0.295, 0.085],
                        "entry_region": [0.025, 0.692, 0.475, 0.262],
                    },
                },
                {
                    "entry_id": "karana_004",
                    "karana_number": 4,
                    "entry_order": 4,
                    "original_name": "Apaviddha",
                    "normalised_name": "Apaviddha",
                    "meaning": "Violently shaken",
                    "primary_description": "The right hand in the Sukatunda gesture placed on the right thigh with a circular movement and the left on chest.",
                    "technical_notes": [
                        {
                            "term": "Sukatunda",
                            "term_id": "t_hasta_sukatunda",
                            "description": "Suka means parrot and tunda means head. So, the word sukatunda denotes the head of a parrot. Depicted with ring finger and index fingers bent.",
                        }
                    ],
                    "features": [
                        {"category": "Mudra & Hasta", "key": "hasta", "value": "Right hand in Sukatunda gesture", "laterality": "right", "evidence": "The right hand in the Sukatunda gesture"},
                        {"category": "Hand Placement", "key": "right_hand_placement", "value": "Right hand placed on right thigh", "laterality": "right", "evidence": "placed on the right thigh"},
                        {"category": "Movement Pattern", "key": "movement_pattern", "value": "Circular movement", "laterality": "right", "is_movement": True, "evidence": "with a circular movement"},
                        {"category": "Hand Placement", "key": "left_hand_placement", "value": "Left hand on chest", "laterality": "left", "evidence": "and the left on chest"},
                    ],
                    "relationships": [
                        {"subject": "Apaviddha", "predicate": "uses_hasta", "object": "Sukatunda", "object_term_id": "t_hasta_sukatunda", "body_region": "hand", "laterality": "right", "qualifier": "right hand on right thigh", "evidence": "The right hand in the Sukatunda gesture placed on the right thigh"},
                        {"subject": "Apaviddha", "predicate": "has_hand_placement", "object": "right thigh", "object_term_id": None, "body_region": "thigh", "laterality": "right", "qualifier": "right hand on right thigh", "evidence": "The right hand in the Sukatunda gesture placed on the right thigh"},
                        {"subject": "Apaviddha", "predicate": "has_movement_pattern", "object": "circular movement", "object_term_id": None, "body_region": "hand", "laterality": "right", "qualifier": "right hand circular movement", "evidence": "with a circular movement"},
                        {"subject": "Apaviddha", "predicate": "has_hand_placement", "object": "chest", "object_term_id": None, "body_region": "chest", "laterality": "left", "qualifier": "left hand on chest", "evidence": "and the left on chest"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_004_apaviddha", "canonical_name": "Apaviddha", "iast_name": "Apaviddha", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "4 — Apaviddha (Violently shaken)"},
                        {"term_id": "t_hasta_sukatunda", "canonical_name": "Śukatuṇḍa", "iast_name": "Śukatuṇḍa", "category": "Mudra & Hasta", "layer": "B", "relevance_level": "Material", "evidence": "The right hand in the Sukatunda gesture"},
                    ],
                    "plate_notes": [
                        {"heading": "Right hand", "text": "Sukatunda gesture placed on right thigh with circular movement."},
                        {"heading": "Left hand", "text": "Placed on chest."},
                        {"heading": "Technical notes", "text": "Sukatunda denotes the head of a parrot (Suka: parrot; tunda: head), depicted with ring and index fingers bent."},
                    ],
                    "regions": {
                        "illustration_region": [0.528, 0.205, 0.160, 0.236],
                        "description_region": [0.692, 0.175, 0.285, 0.145],
                        "technical_notes_region": [0.692, 0.325, 0.290, 0.085],
                        "entry_region": [0.505, 0.175, 0.475, 0.268],
                    },
                },
                {
                    "entry_id": "karana_005",
                    "karana_number": 5,
                    "entry_order": 5,
                    "original_name": "Samanakha",
                    "normalised_name": "Samanakha",
                    "meaning": "Level nails",
                    "primary_description": "The two feet touching each other toe to toe (their nails in a straight line) the two hands hanging down and the body in a natural (straight) pose.",
                    "technical_notes": [],
                    "features": [
                        {"category": "Foot Position & Movement", "key": "foot_position", "value": "Two feet touching toe to toe (nails in a straight line)", "laterality": "both", "evidence": "The two feet touching each other toe to toe (their nails in a straight line)"},
                        {"category": "Arm Position", "key": "hand_position", "value": "Two hands hanging down", "laterality": "both", "evidence": "the two hands hanging down"},
                        {"category": "Overall Bodily Disposition", "key": "bodily_disposition", "value": "Natural (straight) pose", "evidence": "the body in a natural (straight) pose"},
                    ],
                    "relationships": [
                        {"subject": "Samanakha", "predicate": "has_foot_position", "object": "toe-to-toe contact", "object_term_id": None, "body_region": "feet", "laterality": "both", "qualifier": "nails in a straight line", "evidence": "The two feet touching each other toe to toe (their nails in a straight line)"},
                        {"subject": "Samanakha", "predicate": "has_hand_placement", "object": "hanging down", "object_term_id": None, "body_region": "hands", "laterality": "both", "qualifier": "both hands hanging down", "evidence": "the two hands hanging down"},
                        {"subject": "Samanakha", "predicate": "has_bodily_disposition", "object": "straight posture", "object_term_id": None, "body_region": "body", "laterality": None, "qualifier": "natural (straight) pose", "evidence": "the body in a natural (straight) pose"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_005_samanakha", "canonical_name": "Samanakha", "iast_name": "Samanakha", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "5 — Samanakha (Level nails)"},
                    ],
                    "plate_notes": [
                        {"heading": "Foot position", "text": "Both feet touching toe to toe, nails aligned in a straight line."},
                        {"heading": "Hand position", "text": "Both hands hanging down."},
                        {"heading": "Bodily disposition", "text": "Natural, straight posture."},
                    ],
                    "regions": {
                        "illustration_region": [0.533, 0.459, 0.160, 0.236],
                        "description_region": [0.700, 0.450, 0.285, 0.155],
                        "technical_notes_region": None,
                        "entry_region": [0.505, 0.448, 0.475, 0.250],
                    },
                },
                {
                    "entry_id": "karana_006",
                    "karana_number": 6,
                    "entry_order": 6,
                    "original_name": "Lina",
                    "normalised_name": "Līna",
                    "meaning": "Inserted",
                    "primary_description": "The two Pataka hands in an Anjali gesture placed on the chest, the neck stretched and the shoulders drawn in.",
                    "technical_notes": [
                        {
                            "term": "Pataka Hasta",
                            "term_id": "t_hasta_pataka",
                            "description": "Pataka Hasta(flag) is a gesture, where all fingers are held straight close together and thumb is slightly bent.",
                        }
                    ],
                    "features": [
                        {"category": "Mudra & Hasta", "key": "hasta", "value": "Two Pataka hands in an Anjali gesture", "laterality": "both", "evidence": "The two Pataka hands in an Anjali gesture"},
                        {"category": "Hand Placement", "key": "hand_placement", "value": "Placed on the chest", "evidence": "placed on the chest"},
                        {"category": "Neck Position", "key": "neck_position", "value": "Stretched", "evidence": "the neck stretched"},
                        {"category": "Shoulder Position", "key": "shoulder_position", "value": "Drawn in", "evidence": "and the shoulders drawn in"},
                        {"category": "Finger Configuration", "key": "finger_configuration", "value": "All fingers held straight close together, thumb slightly bent", "evidence": "where all fingers are held straight close together and thumb is slightly bent"},
                    ],
                    "relationships": [
                        {"subject": "Lina", "predicate": "uses_hasta", "object": "Pataka", "object_term_id": "t_hasta_pataka", "body_region": "hands", "laterality": "both", "qualifier": "two Pataka hands in Anjali on chest", "evidence": "The two Pataka hands in an Anjali gesture placed on the chest"},
                        {"subject": "Lina", "predicate": "uses_gesture", "object": "Anjali", "object_term_id": "t_mudra_anjali_dance", "body_region": "hands", "laterality": "both", "qualifier": "Pataka hands in Anjali on chest", "evidence": "The two Pataka hands in an Anjali gesture placed on the chest"},
                        {"subject": "Lina", "predicate": "has_hand_placement", "object": "chest", "object_term_id": None, "body_region": "chest", "laterality": "both", "qualifier": "placed on the chest", "evidence": "placed on the chest"},
                        {"subject": "Lina", "predicate": "has_neck_position", "object": "stretched", "object_term_id": None, "body_region": "neck", "laterality": None, "qualifier": "neck stretched", "evidence": "the neck stretched"},
                        {"subject": "Lina", "predicate": "has_shoulder_position", "object": "drawn in", "object_term_id": None, "body_region": "shoulders", "laterality": "both", "qualifier": "shoulders drawn in", "evidence": "and the shoulders drawn in"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_006_lina", "canonical_name": "Līna", "iast_name": "Līna", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "6 — Lina (Inserted)"},
                        {"term_id": "t_hasta_pataka", "canonical_name": "Patāka", "iast_name": "Patāka", "category": "Mudra & Hasta", "layer": "B", "relevance_level": "Material", "evidence": "The two Pataka hands in an Anjali gesture"},
                        {"term_id": "t_mudra_anjali_dance", "canonical_name": "Añjali", "iast_name": "Añjali", "category": "Mudra & Hasta", "layer": "B", "relevance_level": "Material", "evidence": "in an Anjali gesture placed on the chest"},
                    ],
                    "plate_notes": [
                        {"heading": "Hasta & gesture", "text": "Two Pataka hands in Anjali."},
                        {"heading": "Hand placement", "text": "On chest."},
                        {"heading": "Neck position", "text": "Stretched."},
                        {"heading": "Shoulder position", "text": "Drawn in."},
                        {"heading": "Technical notes", "text": "Pataka (flag): fingers held straight and close together, thumb slightly bent."},
                    ],
                    "regions": {
                        "illustration_region": [0.538, 0.714, 0.165, 0.236],
                        "description_region": [0.705, 0.692, 0.280, 0.120],
                        "technical_notes_region": [0.705, 0.820, 0.280, 0.065],
                        "entry_region": [0.505, 0.692, 0.475, 0.262],
                    },
                },
            ],
        },
        {
            "ref_id": "TANDAVA-REF-004",
            "plate_id": "pl_tandava_set_02",
            "study_id": "s_tandava_108",
            "slide_number": 4,
            "is_front_matter": False,
            "is_public": True,
            "slide_title": "Set 2 of 18 — Karanas 7–12 (Svastika (Recita) to Ardharecita)",
            "plate_type": "karana_content",
            "set_number": 2,
            "total_sets": 18,
            "karana_start": 7,
            "karana_end": 12,
            "image_rel_path": "assets/plates/tandava/tandava_set_02.jpg",
            "overview": "Composite archival plate Set 2 of 18 illustrating Karanas 07–12: Svastika (Recita), Maṇḍalasvastika, Nikuṭṭaka, Ardhanikuṭṭa, Kaṭicchinna, and Ardharecita.",
            "entries": [
                {
                    "entry_id": "karana_007",
                    "karana_number": 7,
                    "entry_order": 1,
                    "original_name": "Swastika (Recita)",
                    "normalised_name": "Svastika (Recita)",
                    "meaning": "Whirling cross",
                    "primary_description": "The two hands in Recita and Aviddha (held together and then) separated and placed on the hips.",
                    "technical_notes": [
                        {
                            "term": "Recita",
                            "term_id": "t_hasta_recita",
                            "description": "The two Hamsapaksha (swan's wings) hands with the palms facing up are moved up and down alternately",
                        },
                        {
                            "term": "Aviddha",
                            "term_id": "t_hasta_aviddha",
                            "description": "The two Pataka hasta (flag)hands must touch the opposite shoulders, elbows and hands before moving outwards. The hands then move in a graceful (kutila) fashion with the palms turned a little towards the back.",
                        },
                    ],
                    "features": [
                        {"category": "Mudra & Hasta", "key": "hasta", "value": "Two hands in Recita and Aviddha", "laterality": "both", "evidence": "The two hands in Recita and Aviddha"},
                        {"category": "Hand Placement", "key": "hand_placement", "value": "Separated and placed on the hips", "evidence": "separated and placed on the hips"},
                        {"category": "Movement Pattern", "key": "movement_pattern", "value": "Moved up and down alternately; graceful (kutila) outward movement", "is_movement": True, "evidence": "moved up and down alternately; move in a graceful (kutila) fashion"},
                    ],
                    "relationships": [
                        {"subject": "Swastika (Recita)", "predicate": "uses_hasta", "object": "Recita", "object_term_id": "t_hasta_recita", "body_region": "hands", "laterality": "both", "qualifier": "Hamsapaksha hands palms facing up", "evidence": "The two hands in Recita and Aviddha"},
                        {"subject": "Swastika (Recita)", "predicate": "uses_hasta", "object": "Aviddha", "object_term_id": "t_hasta_aviddha", "body_region": "hands", "laterality": "both", "qualifier": "Pataka hasta hands moving outwards", "evidence": "The two hands in Recita and Aviddha"},
                        {"subject": "Swastika (Recita)", "predicate": "has_hand_placement", "object": "hips", "object_term_id": None, "body_region": "hips", "laterality": "both", "qualifier": "separated and placed on the hips", "evidence": "separated and placed on the hips"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_007_swastika_recita", "canonical_name": "Svastika (Recita)", "iast_name": "Svastika (Recita)", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "7 — Swastika (Recita) (Whirling cross)"},
                        {"term_id": "t_hasta_recita", "canonical_name": "Recita", "iast_name": "Recita", "category": "Mudra & Hasta", "layer": "B", "relevance_level": "Material", "evidence": "The two hands in Recita"},
                        {"term_id": "t_hasta_aviddha", "canonical_name": "Āviddha", "iast_name": "Āviddha", "category": "Mudra & Hasta", "layer": "B", "relevance_level": "Material", "evidence": "and Aviddha"},
                        {"term_id": "t_hasta_pataka", "canonical_name": "Patāka", "iast_name": "Patāka", "category": "Technical Terminology", "layer": "B", "relevance_level": "Supporting", "evidence": "The two Pataka hasta (flag)hands"},
                    ],
                    "plate_notes": [
                        {"heading": "Hasta & hand placement", "text": "Two hands in Recita and Aviddha, held together then separated and placed on the hips."},
                        {"heading": "Technical notes", "text": "Recita: two Hamsapaksha (swan's wings) hands with palms facing up moved up and down alternately. Aviddha: two Pataka hasta (flag) hands touching opposite shoulders, elbows and hands before moving outwards in a graceful (kutila) fashion."},
                    ],
                    "regions": {
                        "illustration_region": [0.032, 0.202, 0.160, 0.236],
                        "description_region": [0.195, 0.175, 0.295, 0.115],
                        "technical_notes_region": [0.195, 0.295, 0.305, 0.145],
                        "entry_region": [0.025, 0.175, 0.475, 0.268],
                    },
                },
                {
                    "entry_id": "karana_008",
                    "karana_number": 8,
                    "entry_order": 2,
                    "original_name": "Mandalaswastika",
                    "normalised_name": "Maṇḍalasvastika",
                    "meaning": "Crossed region",
                    "primary_description": "The hand's in Swastika, they are raised above, palms inwards and then the Mandala posture",
                    "technical_notes": [],
                    "features": [
                        {"category": "Mudra & Hasta", "key": "hasta", "value": "Hands in Swastika raised above", "evidence": "The hand's in Swastika, they are raised above"},
                        {"category": "Palm Orientation", "key": "palm_orientation", "value": "Palms inwards", "evidence": "palms inwards"},
                        {"category": "Sthana & Stance", "key": "stance", "value": "Mandala posture", "evidence": "and then the Mandala posture"},
                    ],
                    "relationships": [
                        {"subject": "Mandalaswastika", "predicate": "has_palm_orientation", "object": "palms inwards", "object_term_id": None, "body_region": "hands", "laterality": "both", "qualifier": "raised above, palms inwards", "evidence": "they are raised above, palms inwards"},
                        {"subject": "Mandalaswastika", "predicate": "uses_stance", "object": "Mandala posture", "object_term_id": "t_stance_mandala", "body_region": "body", "laterality": None, "qualifier": "Mandala posture", "evidence": "and then the Mandala posture"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_008_mandalaswastika", "canonical_name": "Maṇḍalasvastika", "iast_name": "Maṇḍalasvastika", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "8 — Mandalaswastika (Crossed region)"},
                        {"term_id": "t_stance_mandala", "canonical_name": "Maṇḍala (Posture)", "iast_name": "Maṇḍala", "category": "Sthana & Stance", "layer": "B", "relevance_level": "Material", "evidence": "and then the Mandala posture"},
                    ],
                    "plate_notes": [
                        {"heading": "Hand position", "text": "Hands in Swastika, raised above with palms inwards."},
                        {"heading": "Stance", "text": "Mandala posture."},
                    ],
                    "regions": {
                        "illustration_region": [0.038, 0.457, 0.162, 0.236],
                        "description_region": [0.195, 0.450, 0.295, 0.145],
                        "technical_notes_region": None,
                        "entry_region": [0.025, 0.448, 0.475, 0.250],
                    },
                },
                {
                    "entry_id": "karana_009",
                    "karana_number": 9,
                    "entry_order": 3,
                    "original_name": "Nikuttaka",
                    "normalised_name": "Nikuṭṭaka",
                    "meaning": "Shouldered arms",
                    "primary_description": "The two hands (bent at the elbow) moved up and down between the (corresponding) arm and head and the feet bent.",
                    "technical_notes": [],
                    "features": [
                        {"category": "Arm Position", "key": "arm_position", "value": "Two hands bent at the elbow", "laterality": "both", "evidence": "The two hands (bent at the elbow)"},
                        {"category": "Movement Pattern", "key": "movement_pattern", "value": "Moved up and down between arm and head", "is_movement": True, "evidence": "moved up and down between the (corresponding) arm and head"},
                        {"category": "Foot Position & Movement", "key": "foot_position", "value": "Feet bent", "laterality": "both", "evidence": "and the feet bent"},
                    ],
                    "relationships": [
                        {"subject": "Nikuttaka", "predicate": "has_movement_pattern", "object": "moved up and down between arm and head", "object_term_id": None, "body_region": "arms", "laterality": "both", "qualifier": "bent at the elbow", "evidence": "The two hands (bent at the elbow) moved up and down between the (corresponding) arm and head"},
                        {"subject": "Nikuttaka", "predicate": "has_foot_position", "object": "feet bent", "object_term_id": None, "body_region": "feet", "laterality": "both", "qualifier": "feet bent", "evidence": "and the feet bent"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_009_nikuttaka", "canonical_name": "Nikuṭṭaka", "iast_name": "Nikuṭṭaka", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "9 — Nikuttaka (Shouldered arms)"},
                    ],
                    "plate_notes": [
                        {"heading": "Arm & hand movement", "text": "Two hands bent at the elbow, moved up and down between the corresponding arm and head."},
                        {"heading": "Foot position", "text": "Feet bent."},
                    ],
                    "regions": {
                        "illustration_region": [0.044, 0.711, 0.160, 0.236],
                        "description_region": [0.212, 0.692, 0.285, 0.145],
                        "technical_notes_region": None,
                        "entry_region": [0.025, 0.692, 0.475, 0.262],
                    },
                },
                {
                    "entry_id": "karana_010",
                    "karana_number": 10,
                    "entry_order": 4,
                    "original_name": "Ardhanikutta",
                    "normalised_name": "Ardhanikuṭṭa",
                    "meaning": "Half Shouldered arms",
                    "primary_description": "Bending (hanging low) arms and head and hand with fingers facing.",
                    "technical_notes": [],
                    "features": [
                        {"category": "Arm Position", "key": "arm_position", "value": "Bending (hanging low) arms", "evidence": "Bending (hanging low) arms"},
                        {"category": "Finger Configuration", "key": "finger_configuration", "value": "Hand with fingers facing", "evidence": "and hand with fingers facing"},
                    ],
                    "relationships": [
                        {"subject": "Ardhanikutta", "predicate": "has_arm_position", "object": "bending (hanging low) arms", "object_term_id": None, "body_region": "arms", "laterality": None, "qualifier": "hanging low", "evidence": "Bending (hanging low) arms"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_010_ardhanikutta", "canonical_name": "Ardhanikuṭṭa", "iast_name": "Ardhanikuṭṭa", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "10 — Ardhanikutta (Half Shouldered arms)"},
                    ],
                    "plate_notes": [
                        {"heading": "Arm & hand position", "text": "Bending (hanging low) arms and head, with hand fingers facing."},
                    ],
                    "regions": {
                        "illustration_region": [0.528, 0.205, 0.160, 0.236],
                        "description_region": [0.692, 0.175, 0.285, 0.120],
                        "technical_notes_region": None,
                        "entry_region": [0.505, 0.175, 0.475, 0.268],
                    },
                },
                {
                    "entry_id": "karana_011",
                    "karana_number": 11,
                    "entry_order": 5,
                    "original_name": "Katichinna",
                    "normalised_name": "Kaṭicchinna",
                    "meaning": "Split waist",
                    "primary_description": "The hips bent alternately to both sides and Pallava hands on the head",
                    "technical_notes": [
                        {
                            "term": "Pallava",
                            "term_id": "t_hasta_pallava",
                            "description": "The two pataka hands are held in front of the chest and crossed at the wrist.",
                        }
                    ],
                    "features": [
                        {"category": "Hip Position", "key": "hip_position", "value": "Hips bent alternately to both sides", "direction": "both sides", "is_movement": True, "evidence": "The hips bent alternately to both sides"},
                        {"category": "Mudra & Hasta", "key": "hasta", "value": "Pallava hands", "laterality": "both", "evidence": "and Pallava hands on the head"},
                        {"category": "Hand Placement", "key": "hand_placement", "value": "On the head", "evidence": "Pallava hands on the head"},
                    ],
                    "relationships": [
                        {"subject": "Katichinna", "predicate": "has_hip_position", "object": "bent alternately to both sides", "object_term_id": None, "body_region": "hips", "laterality": "both", "qualifier": "alternately to both sides", "evidence": "The hips bent alternately to both sides"},
                        {"subject": "Katichinna", "predicate": "uses_hasta", "object": "Pallava", "object_term_id": "t_hasta_pallava", "body_region": "hands", "laterality": "both", "qualifier": "Pallava hands on the head", "evidence": "Pallava hands on the head"},
                        {"subject": "Katichinna", "predicate": "has_hand_placement", "object": "head", "object_term_id": None, "body_region": "head", "laterality": "both", "qualifier": "on the head", "evidence": "Pallava hands on the head"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_011_katichinna", "canonical_name": "Kaṭicchinna", "iast_name": "Kaṭicchinna", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "11 — Katichinna (Split waist)"},
                        {"term_id": "t_hasta_pallava", "canonical_name": "Pallava", "iast_name": "Pallava", "category": "Mudra & Hasta", "layer": "B", "relevance_level": "Material", "evidence": "Pallava hands on the head"},
                        {"term_id": "t_hasta_pataka", "canonical_name": "Patāka", "iast_name": "Patāka", "category": "Technical Terminology", "layer": "B", "relevance_level": "Supporting", "evidence": "The two pataka hands are held in front of the chest and crossed at the wrist"},
                    ],
                    "plate_notes": [
                        {"heading": "Hip position", "text": "Hips bent alternately to both sides."},
                        {"heading": "Hasta & hand placement", "text": "Pallava hands on the head."},
                        {"heading": "Technical notes", "text": "Pallava: two Pataka hands held in front of the chest and crossed at the wrist."},
                    ],
                    "regions": {
                        "illustration_region": [0.514, 0.459, 0.212, 0.236],
                        "description_region": [0.730, 0.450, 0.255, 0.115],
                        "technical_notes_region": [0.730, 0.565, 0.255, 0.065],
                        "entry_region": [0.505, 0.448, 0.475, 0.250],
                    },
                },
                {
                    "entry_id": "karana_012",
                    "karana_number": 12,
                    "entry_order": 6,
                    "original_name": "Ardharecita",
                    "normalised_name": "Ardharecita",
                    "meaning": "Half-whirl",
                    "primary_description": "Hand in Apaviddha, striking (the floor with Suci (needle)foot, body bent to one side.",
                    "technical_notes": [],
                    "features": [
                        {"category": "Mudra & Hasta", "key": "hasta", "value": "Hand in Apaviddha", "evidence": "Hand in Apaviddha"},
                        {"category": "Foot Position & Movement", "key": "foot_movement", "value": "Striking the floor with Suci (needle) foot", "is_movement": True, "evidence": "striking (the floor with Suci (needle)foot"},
                        {"category": "Overall Bodily Disposition", "key": "bodily_disposition", "value": "Body bent to one side", "evidence": "body bent to one side"},
                    ],
                    "relationships": [
                        {"subject": "Ardharecita", "predicate": "uses_foot_movement", "object": "Suci (needle) foot", "object_term_id": "t_foot_suci", "body_region": "foot", "laterality": None, "qualifier": "striking the floor", "evidence": "striking (the floor with Suci (needle)foot"},
                        {"subject": "Ardharecita", "predicate": "has_bodily_disposition", "object": "bent to one side", "object_term_id": None, "body_region": "body", "laterality": None, "qualifier": "one side", "evidence": "body bent to one side"},
                    ],
                    "taxonomy": [
                        {"term_id": "t_karana_012_ardharecita", "canonical_name": "Ardharecita", "iast_name": "Ardharecita", "category": "Karana Identity", "layer": "A", "relevance_level": "Primary", "evidence": "12 — Ardharecita (Half-whirl)"},
                        {"term_id": "t_foot_suci", "canonical_name": "Sūcī (Foot)", "iast_name": "Sūcī", "category": "Foot Position & Movement", "layer": "B", "relevance_level": "Material", "evidence": "striking (the floor with Suci (needle)foot"},
                    ],
                    "plate_notes": [
                        {"heading": "Hand position", "text": "Hand in Apaviddha."},
                        {"heading": "Foot movement", "text": "Striking the floor with Suci (needle) foot."},
                        {"heading": "Bodily disposition", "text": "Body bent to one side."},
                    ],
                    "regions": {
                        "illustration_region": [0.538, 0.714, 0.165, 0.236],
                        "description_region": [0.705, 0.692, 0.280, 0.130],
                        "technical_notes_region": None,
                        "entry_region": [0.505, 0.692, 0.475, 0.262],
                    },
                },
            ],
        },
    ]


def _format_plate_ocr_from_entries(plate_spec: Dict[str, Any]) -> str:
    if plate_spec.get("raw_ocr"):
        return plate_spec["raw_ocr"]
    lines = [f"108 DANCE POSTURES OF SHIVA — SET {plate_spec.get('set_number')} OF {plate_spec.get('total_sets', 18)}"]
    for ent in plate_spec.get("entries") or []:
        lines.append(f"{ent['karana_number']:02d} — {ent['original_name']} ({ent['meaning']})")
        lines.append(ent.get("primary_description") or "")
        for tn in ent.get("technical_notes") or []:
            lines.append(f"{tn['term']}: {tn['description']}")
    return "\n".join(lines).strip()


def _format_plate_notes_markdown(plate_spec: Dict[str, Any]) -> str:
    if not plate_spec.get("entries"):
        return plate_spec.get("overview") or ""
    blocks = []
    for ent in plate_spec["entries"]:
        hdr = f"### {ent['karana_number']:02d} — {ent['original_name'].upper()} — {ent['meaning']}"
        lines = [hdr]
        for pn in ent.get("plate_notes") or []:
            lines.append(f"- **{pn['heading']}:** {pn['text']}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def ingest_tandava_reference_corpus(
    frontend_dir: Optional[str] = None,
    actor: str = "system_batch",
    run_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    One-time idempotent backend batch ingestion for the supplied 108 Tandava plates
    (Title, Introduction, Set 1 Karanas 1–6, Set 2 Karanas 7–12).
    Preserves original authored plates, creates independent child Karana entries,
    populates shared taxonomy & search_documents, and returns the Completeness Validation Report.
    """
    from core_search_schema import reindex_plate_search_document
    from editorial_service import ensure_editorial_columns

    fdir = Path(frontend_dir) if frontend_dir else (Path(__file__).resolve().parent.parent / "frontend")
    run_id = run_id or f"run_tandava_{uuid.uuid4().hex[:10]}"
    plates = _build_reference_plates()

    conn = get_db()
    try:
        ensure_tandava_schema_and_profile(conn, force=True)
        ensure_editorial_columns(conn)

        # Load Sets 3..18 from tandava_sets_3_to_18.json if present (full 20-plate / 108-Karana corpus)
        extra_path = Path(__file__).resolve().parent / "tandava_sets_3_to_18.json"
        if extra_path.exists():
            try:
                with open(extra_path, "r", encoding="utf-8") as fh:
                    extra_data = json.load(fh)
                for s_item in extra_data.get("sets") or []:
                    plates.append(s_item)
            except Exception as e:
                print(f"[TANDAVA_108_V1] Warning: could not load tandava_sets_3_to_18.json: {e}")

        # Seed any dynamic Karana & technical concept vocabulary terms present in Sets 3..18
        for pl in plates:
            for ent in pl.get("entries") or []:
                for tg in ent.get("taxonomy") or []:
                    tid = tg.get("term_id")
                    if not tid:
                        continue
                    exists = conn.execute("SELECT id FROM taxonomy_terms WHERE id = ?;", (tid,)).fetchone()
                    if not exists:
                        tt_id = 5 if "Hasta" in (tg.get("category") or "") or "Palm" in (tg.get("category") or "") else 6
                        parent_id = "t_tandava_karana_group" if tg.get("layer") == "A" else None
                        slug = re.sub(r"[^a-z0-9]+", "-", strip_diacritics(tid).lower()).strip("-")
                        try:
                            conn.execute(
                                """
                                INSERT INTO taxonomy_terms (
                                    id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, description, is_active
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, TRUE)
                                ON CONFLICT (id) DO NOTHING;
                                """,
                                (
                                    tid, tt_id, parent_id,
                                    tg["canonical_name"], tg.get("iast_name") or tg["canonical_name"],
                                    slug, tg.get("evidence") or tg["canonical_name"],
                                ),
                            )
                        except Exception:
                            pass
                    if tg.get("layer") == "A":
                        for al_cand in [ent.get("original_name"), ent.get("meaning"), f"Karana {ent['karana_number']}", f"Karana {ent['karana_number']:02d}"]:
                            al_c = (al_cand or "").strip()
                            if not al_c:
                                continue
                            al_n = re.sub(r"[\s\-–—]+", " ", strip_diacritics(al_c).lower()).strip()
                            try:
                                dup = conn.execute(
                                    "SELECT id FROM term_aliases WHERE term_id = ? AND LOWER(alias) = ? LIMIT 1;",
                                    (tid, al_c.lower()),
                                ).fetchone()
                                if not dup:
                                    conn.execute(
                                        """
                                        INSERT INTO term_aliases (id, term_id, alias, normalized_alias, alias_type, is_searchable)
                                        VALUES (?, ?, ?, ?, 'variant', TRUE)
                                        ON CONFLICT (id) DO NOTHING;
                                        """,
                                        (f"al_{uuid.uuid4().hex[:10]}", tid, al_c, al_n),
                                    )
                            except Exception:
                                pass

        # Update Series 6 overview & metadata
        try:
            conn.execute(
                """
                UPDATE series
                SET scope = ?, study_status = 'completed', is_enabled = TRUE
                WHERE id = ?;
                """,
                (TANDAVA_STUDY_OVERVIEW, TANDAVA_SERIES_ID),
            )
        except Exception:
            conn.execute(
                "UPDATE series SET study_status = 'completed', is_enabled = TRUE WHERE id = ?;",
                (TANDAVA_SERIES_ID,),
            )

        # Upsert parent study `s_tandava_108`
        study_id = "s_tandava_108"
        study_exists = conn.execute("SELECT id FROM studies WHERE id = ?;", (study_id,)).fetchone()
        if not study_exists:
            conn.execute(
                """
                INSERT INTO studies (
                    id, slug, title, subtitle, study_number, series_id,
                    access_level, status, summary_markdown, cover_image_url, total_slides, created_at
                ) VALUES (?, ?, ?, ?, '1', ?, 'member', 'published', ?, 'assets/plates/tandava/tandava_00_title.jpg', ?, CURRENT_TIMESTAMP);
                """,
                (
                    study_id, TANDAVA_SERIES_SLUG, TANDAVA_FULL_TITLE,
                    "Completed Study · 18 Content Sets · 108 Karanas",
                    TANDAVA_SERIES_ID, TANDAVA_STUDY_OVERVIEW, len(plates),
                ),
            )
        else:
            conn.execute(
                """
                UPDATE studies
                SET title = ?, subtitle = ?, summary_markdown = ?, series_id = ?,
                    cover_image_url = 'assets/plates/tandava/tandava_00_title.jpg',
                    total_slides = ?, status = 'published', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (
                    TANDAVA_FULL_TITLE, "Completed Study · 18 Content Sets · 108 Karanas",
                    TANDAVA_STUDY_OVERVIEW, TANDAVA_SERIES_ID, len(plates), study_id,
                ),
            )

        ingested_plates = 0
        ingested_entries = 0

        for pl in plates:
            plate_id = pl["plate_id"]
            rel_img = pl["image_rel_path"]
            abs_img = str(fdir / rel_img)
            sha256 = compute_file_sha256(abs_img)
            w_px, h_px = get_image_dimensions(abs_img)
            ocr_txt = _format_plate_ocr_from_entries(pl)
            notes_md = _format_plate_notes_markdown(pl)
            fm_lbl = "i" if pl["plate_type"] == "title" else ("ii" if pl["plate_type"] == "introduction" else None)

            # Upsert archival plate in study_slides (preserving original composite plate!)
            sl_exists = conn.execute("SELECT id FROM study_slides WHERE id = ?;", (plate_id,)).fetchone()
            if not sl_exists:
                conn.execute(
                    """
                    INSERT INTO study_slides (
                        id, study_id, slide_number, sort_order, slide_title, image_url, thumbnail_url,
                        is_public, is_front_matter, front_matter_label, is_enabled,
                        overview, plate_text, extracted_ocr_text, cleaned_text, additional_notes,
                        ocr_engine, review_status, content_version
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, ?, ?, ?, ?, ?, 'TANDAVA_108_V1', 'approved', 1);
                    """,
                    (
                        plate_id, study_id, pl["slide_number"], pl["slide_number"], pl["slide_title"],
                        rel_img, rel_img, bool(pl["is_public"]), bool(pl["is_front_matter"]), fm_lbl,
                        pl["overview"], ocr_txt, ocr_txt, ocr_txt, notes_md,
                    ),
                )
            else:
                conn.execute(
                    """
                    UPDATE study_slides
                    SET slide_number = ?, sort_order = ?, slide_title = ?, image_url = ?, thumbnail_url = ?,
                        is_public = ?, is_front_matter = ?, front_matter_label = ?, is_enabled = TRUE,
                        overview = ?, plate_text = ?, extracted_ocr_text = ?, cleaned_text = ?,
                        additional_notes = ?, ocr_engine = 'TANDAVA_108_V1', review_status = 'approved'
                    WHERE id = ?;
                    """,
                    (
                        pl["slide_number"], pl["slide_number"], pl["slide_title"], rel_img, rel_img,
                        bool(pl["is_public"]), bool(pl["is_front_matter"]), fm_lbl,
                        pl["overview"], ocr_txt, ocr_txt, ocr_txt, notes_md, plate_id,
                    ),
                )

            # Upsert tandava_plate_metadata
            conn.execute(
                """
                INSERT INTO tandava_plate_metadata (
                    plate_id, study_id, series_id, plate_type, set_number, total_sets,
                    karana_start, karana_end, source_width, source_height, image_sha256,
                    profile_id, profile_version, run_id, review_status, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '1.0', ?, 'approved', CURRENT_TIMESTAMP)
                ON CONFLICT (plate_id) DO UPDATE SET
                    plate_type = EXCLUDED.plate_type,
                    set_number = EXCLUDED.set_number,
                    total_sets = EXCLUDED.total_sets,
                    karana_start = EXCLUDED.karana_start,
                    karana_end = EXCLUDED.karana_end,
                    source_width = EXCLUDED.source_width,
                    source_height = EXCLUDED.source_height,
                    image_sha256 = EXCLUDED.image_sha256,
                    run_id = EXCLUDED.run_id,
                    updated_at = CURRENT_TIMESTAMP;
                """,
                (
                    plate_id, study_id, TANDAVA_SERIES_ID, pl["plate_type"],
                    pl.get("set_number"), pl.get("total_sets", 18),
                    pl.get("karana_start"), pl.get("karana_end"),
                    w_px, h_px, sha256, TANDAVA_PROFILE_ID, run_id,
                ),
            )

            # Ingest child Karana entries for content plates (idempotent, preserves stable entry_id)
            plate_agg_terms: Dict[str, Dict[str, Any]] = {}
            for ent in pl.get("entries") or []:
                eid = ent["entry_id"]
                conn.execute(
                    """
                    INSERT INTO plate_content_entries (
                        entry_id, plate_id, study_id, series_id, entry_type, entry_number, entry_order,
                        set_number, original_name, normalised_name, meaning, primary_description,
                        plate_notes_json, uncertain_words_json, review_status,
                        profile_id, profile_version, run_id, updated_at
                    ) VALUES (?, ?, ?, ?, 'karana', ?, ?, ?, ?, ?, ?, ?, ?, '[]', 'approved', ?, '1.0', ?, CURRENT_TIMESTAMP)
                    ON CONFLICT (entry_id) DO UPDATE SET
                        plate_id = EXCLUDED.plate_id,
                        entry_number = EXCLUDED.entry_number,
                        entry_order = EXCLUDED.entry_order,
                        set_number = EXCLUDED.set_number,
                        original_name = EXCLUDED.original_name,
                        normalised_name = EXCLUDED.normalised_name,
                        meaning = EXCLUDED.meaning,
                        primary_description = EXCLUDED.primary_description,
                        plate_notes_json = EXCLUDED.plate_notes_json,
                        review_status = 'approved',
                        run_id = EXCLUDED.run_id,
                        updated_at = CURRENT_TIMESTAMP;
                    """,
                    (
                        eid, plate_id, study_id, TANDAVA_SERIES_ID,
                        ent["karana_number"], ent["entry_order"], pl.get("set_number"),
                        ent["original_name"], ent["normalised_name"], ent["meaning"],
                        ent["primary_description"], json.dumps(ent.get("plate_notes") or [], ensure_ascii=False),
                        TANDAVA_PROFILE_ID, run_id,
                    ),
                )

                # Replace child features, relationships, technical notes, taxonomy, visual regions cleanly
                conn.execute("DELETE FROM karana_features WHERE entry_id = ?;", (eid,))
                for f_idx, feat in enumerate(ent.get("features") or [], start=1):
                    conn.execute(
                        """
                        INSERT INTO karana_features (
                            feature_id, entry_id, plate_id, category, feature_key, feature_value,
                            laterality, direction, is_movement, evidence_text, review_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved');
                        """,
                        (
                            f"{eid}_f{f_idx:02d}", eid, plate_id,
                            feat["category"], feat["key"], feat["value"],
                            feat.get("laterality"), feat.get("direction"),
                            bool(feat.get("is_movement", False)), feat.get("evidence"),
                        ),
                    )

                conn.execute("DELETE FROM karana_relationships WHERE entry_id = ?;", (eid,))
                for r_idx, rel in enumerate(ent.get("relationships") or [], start=1):
                    conn.execute(
                        """
                        INSERT INTO karana_relationships (
                            relationship_id, entry_id, plate_id, subject, predicate, object,
                            object_term_id, body_region, laterality, qualifier, evidence_text, review_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved');
                        """,
                        (
                            f"{eid}_r{r_idx:02d}", eid, plate_id,
                            rel["subject"], rel["predicate"], rel["object"],
                            rel.get("object_term_id"), rel.get("body_region"),
                            rel.get("laterality"), rel.get("qualifier"), rel.get("evidence"),
                        ),
                    )

                conn.execute("DELETE FROM entry_technical_notes WHERE entry_id = ?;", (eid,))
                for n_idx, tn in enumerate(ent.get("technical_notes") or [], start=1):
                    conn.execute(
                        """
                        INSERT INTO entry_technical_notes (
                            note_id, entry_id, plate_id, term, term_id, description, evidence_text, review_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'approved');
                        """,
                        (
                            f"{eid}_n{n_idx:02d}", eid, plate_id,
                            tn["term"], tn.get("term_id"), tn["description"], tn["description"],
                        ),
                    )

                regs = ent.get("regions") or {}
                conn.execute(
                    """
                    INSERT INTO entry_visual_regions (
                        region_id, entry_id, plate_id, illustration_region_json, description_region_json,
                        technical_notes_region_json, entry_region_json, source_width, source_height,
                        image_sha256, visual_confidence, review_status, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.99, 'approved', CURRENT_TIMESTAMP)
                    ON CONFLICT (entry_id) DO UPDATE SET
                        illustration_region_json = EXCLUDED.illustration_region_json,
                        description_region_json = EXCLUDED.description_region_json,
                        technical_notes_region_json = EXCLUDED.technical_notes_region_json,
                        entry_region_json = EXCLUDED.entry_region_json,
                        source_width = EXCLUDED.source_width,
                        source_height = EXCLUDED.source_height,
                        image_sha256 = EXCLUDED.image_sha256,
                        updated_at = CURRENT_TIMESTAMP;
                    """,
                    (
                        f"{eid}_reg", eid, plate_id,
                        json.dumps(regs.get("illustration_region")) if regs.get("illustration_region") else None,
                        json.dumps(regs.get("description_region")) if regs.get("description_region") else None,
                        json.dumps(regs.get("technical_notes_region")) if regs.get("technical_notes_region") else None,
                        json.dumps(regs.get("entry_region")) if regs.get("entry_region") else None,
                        w_px, h_px, sha256,
                    ),
                )

                conn.execute("DELETE FROM entry_taxonomy WHERE entry_id = ?;", (eid,))
                for t_idx, tg in enumerate(ent.get("taxonomy") or [], start=1):
                    conn.execute(
                        """
                        INSERT INTO entry_taxonomy (
                            id, entry_id, plate_id, term_id, canonical_name, iast_name,
                            category, layer, relevance_level, evidence_text, confidence, review_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.98, 'approved');
                        """,
                        (
                            f"{eid}_t{t_idx:02d}", eid, plate_id,
                            tg.get("term_id"), tg["canonical_name"], tg.get("iast_name") or tg["canonical_name"],
                            tg.get("category"), tg.get("layer", "B"), tg.get("relevance_level", "Material"),
                            tg.get("evidence"),
                        ),
                    )
                    if tg.get("term_id"):
                        plate_agg_terms.setdefault(tg["term_id"], tg)

                ingested_entries += 1

            # Aggregate approved child tags at parent plate level in plate_taxonomy (preserving child provenance!)
            for tid, tg in plate_agg_terms.items():
                try:
                    pt_ex = conn.execute(
                        "SELECT id FROM plate_taxonomy WHERE plate_id = ? AND term_id = ? LIMIT 1;",
                        (plate_id, tid),
                    ).fetchone()
                    if not pt_ex:
                        conn.execute(
                            """
                            INSERT INTO plate_taxonomy (
                                id, plate_id, term_id, relevance_level, confidence, evidence_text, review_status, created_at
                            ) VALUES (?, ?, ?, ?, 0.98, ?, 'approved', CURRENT_TIMESTAMP);
                            """,
                            (f"pt_{uuid.uuid4().hex[:10]}", plate_id, tid, tg.get("relevance_level", "Material"), tg.get("evidence")),
                        )
                except Exception:
                    pass

            # Refresh shared search_documents row for parent plate
            reindex_plate_search_document(conn, plate_id)
            ingested_plates += 1

        # Record processing run audit trail
        report = generate_tandava_completeness_report(conn, run_id=run_id)
        try:
            conn.execute(
                """
                INSERT INTO ocr_processing_runs (
                    run_id, profile_id, profile_version, plate_id, study_id,
                    run_type, status, preserved_approved, summary_json, created_by
                ) VALUES (?, ?, '1.0', NULL, ?, 'batch_reference_ingest', 'completed', TRUE, ?, ?)
                ON CONFLICT (run_id) DO UPDATE SET
                    status = 'completed',
                    summary_json = EXCLUDED.summary_json;
                """,
                (run_id, TANDAVA_PROFILE_ID, study_id, json.dumps(report, ensure_ascii=False), actor),
            )
        except Exception:
            pass

        conn.commit()
        return {
            "status": "ok",
            "run_id": run_id,
            "ingested_plates": ingested_plates,
            "ingested_entries": ingested_entries,
            "completeness_report": report,
        }
    finally:
        conn.close()


def generate_tandava_completeness_report(conn=None, run_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Section 20: Mandatory backend Completeness Validation Report.
    Checks exact set equality for Karana numbers 1..108 and content sets 1..18 (never fabricates missing entries).
    """
    own_conn = conn is None
    if own_conn:
        conn = get_db()
    try:
        plate_rows = conn.execute(
            """
            SELECT plate_id, plate_type, set_number, total_sets, image_sha256, review_status
            FROM tandava_plate_metadata
            WHERE series_id = ?
            ORDER BY COALESCE(set_number, 0), plate_id;
            """,
            (TANDAVA_SERIES_ID,),
        ).fetchall()

        entry_rows = conn.execute(
            """
            SELECT e.entry_id, e.plate_id, e.entry_number, e.set_number, e.original_name, e.review_status,
                   (SELECT COUNT(*) FROM entry_visual_regions r WHERE r.entry_id = e.entry_id AND r.illustration_region_json IS NOT NULL) AS has_ill
            FROM plate_content_entries e
            WHERE e.series_id = ? AND e.entry_type = 'karana'
            ORDER BY e.entry_number ASC;
            """,
            (TANDAVA_SERIES_ID,),
        ).fetchall()

        title_cnt = sum(1 for r in plate_rows if r[1] == "title")
        intro_cnt = sum(1 for r in plate_rows if r[1] == "introduction")
        present_sets = sorted({int(r[2]) for r in plate_rows if r[1] == "karana_content" and r[2] is not None})
        missing_sets = sorted(set(range(1, 19)) - set(present_sets))

        nums = [int(r[2]) for r in entry_rows]
        unique_nums = sorted(set(nums))
        dup_nums = sorted({n for n in nums if nums.count(n) > 1})
        missing_nums = sorted(set(range(1, 109)) - set(unique_nums))
        approved_cnt = sum(1 for r in entry_rows if str(r[5] or "").lower() == "approved")
        missing_ill = [r[0] for r in entry_rows if not r[6]]

        return {
            "profile_id": TANDAVA_PROFILE_ID,
            "profile_version": "1.0",
            "run_id": run_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "expected": {
                "title_plates": 1,
                "introduction_plates": 1,
                "content_sets": 18,
                "original_plates": 20,
                "unique_karanas": 108,
            },
            "actual": {
                "title_plates": title_cnt,
                "introduction_plates": intro_cnt,
                "content_sets": len(present_sets),
                "present_sets": present_sets,
                "original_plates": len(plate_rows),
                "unique_karanas": len(unique_nums),
                "approved_indexed_karanas": approved_cnt,
                "duplicate_karana_numbers": dup_nums,
                "missing_sets_count": len(missing_sets),
                "missing_sets": missing_sets,
                "missing_karana_numbers_count": len(missing_nums),
                "missing_karana_numbers_sample": missing_nums[:12],
                "entries_missing_illustration_region": missing_ill,
            },
            "is_full_108_complete": (
                title_cnt == 1
                and intro_cnt == 1
                and len(missing_sets) == 0
                and len(missing_nums) == 0
                and len(dup_nums) == 0
                and len(missing_ill) == 0
                and approved_cnt == 108
            ),
            "plate_checksums": [
                {"plate_id": r[0], "plate_type": r[1], "set_number": r[2], "sha256": r[4]}
                for r in plate_rows
            ],
        }
    finally:
        if own_conn:
            conn.close()


def get_plate_tandava_payload(conn, plate_id: str) -> Optional[Dict[str, Any]]:
    """
    Returns the complete TANDAVA_108_V1 payload for a plate (used by Unified Archival Viewer
    to render Karana View, entry selector, cropped illustration regions, notes, and contextual tags).
    """
    try:
        pm = conn.execute(
            """
            SELECT plate_type, set_number, total_sets, karana_start, karana_end,
                   source_width, source_height, image_sha256, profile_version
            FROM tandava_plate_metadata
            WHERE plate_id = ?;
            """,
            (plate_id,),
        ).fetchone()
    except Exception:
        return None
    if not pm:
        return None

    ent_rows = conn.execute(
        """
        SELECT entry_id, entry_number, entry_order, set_number, original_name, normalised_name,
               meaning, primary_description, plate_notes_json, review_status
        FROM plate_content_entries
        WHERE plate_id = ? AND LOWER(review_status) = 'approved'
        ORDER BY entry_order ASC, entry_number ASC;
        """,
        (plate_id,),
    ).fetchall()

    entries = []
    for er in ent_rows:
        eid = er[0]
        feats = conn.execute(
            """
            SELECT category, feature_key, feature_value, laterality, direction, is_movement, evidence_text
            FROM karana_features WHERE entry_id = ? ORDER BY feature_id ASC;
            """,
            (eid,),
        ).fetchall()
        rels = conn.execute(
            """
            SELECT subject, predicate, object, object_term_id, body_region, laterality, qualifier, evidence_text
            FROM karana_relationships WHERE entry_id = ? ORDER BY relationship_id ASC;
            """,
            (eid,),
        ).fetchall()
        tnotes = conn.execute(
            """
            SELECT term, term_id, description, evidence_text
            FROM entry_technical_notes WHERE entry_id = ? ORDER BY note_id ASC;
            """,
            (eid,),
        ).fetchall()
        vreg = conn.execute(
            """
            SELECT illustration_region_json, description_region_json, technical_notes_region_json,
                   entry_region_json, visual_confidence
            FROM entry_visual_regions WHERE entry_id = ?;
            """,
            (eid,),
        ).fetchone()
        tags = conn.execute(
            """
            SELECT term_id, canonical_name, iast_name, category, layer, relevance_level, evidence_text
            FROM entry_taxonomy
            WHERE entry_id = ? AND LOWER(review_status) = 'approved'
            ORDER BY CASE layer WHEN 'A' THEN 1 WHEN 'B' THEN 2 WHEN 'C' THEN 3 ELSE 4 END, id ASC;
            """,
            (eid,),
        ).fetchall()

        def _jl(s):
            if not s:
                return None
            try:
                return json.loads(s) if isinstance(s, str) else s
            except Exception:
                return None

        entries.append({
            "entry_id": eid,
            "karana_number": int(er[1]),
            "entry_order": int(er[2]),
            "set_number": er[3],
            "original_name": er[4],
            "normalised_name": er[5] or er[4],
            "meaning": er[6] or "",
            "primary_description": er[7] or "",
            "plate_notes": _jl(er[8]) or [],
            "review_status": er[9],
            "features": [
                {
                    "category": f[0], "key": f[1], "value": f[2],
                    "laterality": f[3], "direction": f[4],
                    "is_movement": bool(f[5]), "evidence": f[6],
                }
                for f in feats
            ],
            "relationships": [
                {
                    "subject": r[0], "predicate": r[1], "object": r[2],
                    "object_term_id": r[3], "body_region": r[4],
                    "laterality": r[5], "qualifier": r[6], "evidence": r[7],
                }
                for r in rels
            ],
            "technical_notes": [
                {"term": tn[0], "term_id": tn[1], "description": tn[2], "evidence": tn[3]}
                for tn in tnotes
            ],
            "regions": {
                "illustration_region": _jl(vreg[0]) if vreg else None,
                "description_region": _jl(vreg[1]) if vreg else None,
                "technical_notes_region": _jl(vreg[2]) if vreg else None,
                "entry_region": _jl(vreg[3]) if vreg else None,
                "visual_confidence": float(vreg[4]) if (vreg and vreg[4] is not None) else 0.98,
            },
            "tags": [
                {
                    "term_id": tg[0], "canonical_name": tg[1], "iast_name": tg[2],
                    "category": tg[3], "layer": tg[4], "relevance_level": tg[5], "evidence": tg[6],
                }
                for tg in tags
            ],
            "contextual_tags": [tg[1] for tg in tags if tg[4] in ("A", "B")],
        })

    return {
        "has_tandava_data": True,
        "profile_id": TANDAVA_PROFILE_ID,
        "profile_version": pm[8] or "1.0",
        "plate_type": pm[0],
        "set_number": pm[1],
        "total_sets": pm[2] or 18,
        "karana_start": pm[3],
        "karana_end": pm[4],
        "source_width": pm[5],
        "source_height": pm[6],
        "image_sha256": pm[7],
        "entry_count": len(entries),
        "entries": entries,
    }


def get_tandava_karana_index(
    conn,
    q: Optional[str] = None,
    set_number: Optional[int] = None,
    has_full_access: bool = True,
) -> Dict[str, Any]:
    """
    Section 15: Dynamically generated Karana Index from approved child records.
    Never hardcodes unseen sets; enforces membership access before returning restricted text/images.
    """
    sql = """
        SELECT e.entry_id, e.plate_id, e.study_id, e.entry_number, e.set_number,
               e.original_name, e.normalised_name, e.meaning, e.primary_description,
               sl.image_url, sl.is_public, sl.slide_number,
               r.illustration_region_json
        FROM plate_content_entries e
        JOIN study_slides sl ON sl.id = e.plate_id
        LEFT JOIN entry_visual_regions r ON r.entry_id = e.entry_id
        WHERE e.series_id = ?
          AND e.entry_type = 'karana'
          AND LOWER(e.review_status) = 'approved'
          AND COALESCE(sl.is_enabled, TRUE) = TRUE
    """
    params: List[Any] = [TANDAVA_SERIES_ID]
    if set_number is not None:
        sql += " AND e.set_number = ?"
        params.append(int(set_number))
    sql += " ORDER BY e.entry_number ASC;"

    rows = conn.execute(sql, params).fetchall()
    q_norm = re.sub(r"[\s\-–—]+", " ", strip_diacritics(q or "").lower()).strip()

    items = []
    sets_present = set()
    for row in rows:
        eid, pid, sid, knum, snum, orig, norm, meaning, desc, img_url, is_pub, sl_num, ill_json = row
        can_view = bool(is_pub) or bool(has_full_access)
        if q_norm:
            hay = " ".join([
                str(knum), f"{knum:02d}", f"karana {knum}", f"karana {knum:02d}",
                orig or "", norm or "", meaning or "",
                strip_diacritics(orig or ""), strip_diacritics(norm or ""),
                (desc or "") if can_view else "",
            ]).lower()
            if q_norm not in hay:
                continue
        if snum is not None:
            sets_present.add(int(snum))
        ill_box = None
        if ill_json and can_view:
            try:
                ill_box = json.loads(ill_json) if isinstance(ill_json, str) else ill_json
            except Exception:
                ill_box = None
        items.append({
            "entry_id": eid,
            "plate_id": pid,
            "study_id": sid,
            "slide_number": sl_num,
            "karana_number": int(knum),
            "set_number": snum,
            "original_name": orig,
            "normalised_name": norm or orig,
            "meaning": meaning or "",
            "primary_description": (desc or "") if can_view else None,
            "image_url": img_url if can_view else None,
            "illustration_region": ill_box,
            "is_locked": not can_view,
            "deep_link": f"/?view=collections&study={sid}&plate={pid}&karana={int(knum):02d}",
        })

    return {
        "series_id": TANDAVA_SERIES_ID,
        "study_title": TANDAVA_FULL_TITLE,
        "total_expected_karanas": 108,
        "approved_karanas_count": len(items),
        "sets_present": sorted(sets_present),
        "items": items,
    }
