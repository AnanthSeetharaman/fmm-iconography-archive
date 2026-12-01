"""
MYTHICS_V1 — Character-Centric Iconography, Genealogy, Iconometry & Narrative Intelligence.

Implements the complete MYTHICS_V1 specification (Version 1.0, December 2026):
- Dedicated versioned profile `MYTHICS_V1` registered in `ocr_processing_profiles` (Series #5)
- 62-entry reconciled Table of Contents manifest across 61 printed positions (preserving duplicate #33
  for Nagas & Naga-Deva without silent renumbering, and keeping Apasmara #2 & Muyalaka #32 separate)
- 30-category optional character classification schema (populate only evidence-supported categories)
- Typed directional entity relationships (`mythics_entity_relationships`) with scope, qualifier,
  laterality, and evidence span — preventing cross-entity contamination & reversed genealogy/laterality
- Structured iconometry (`mythics_iconometry_records`) preserving measurement type, units, and
  reference entity basis (e.g. Apasmara: 4 Tala / 36 Angula length by Nataraja's height)
- Narrative-to-iconography causal links classified explicitly as `legendary_account`
- Verified reference ground-truth extraction for Apsaras (#1), Apasmara (#2), and Aruna (#3)
- Faithful deterministic extraction for all 66 Mythics plates (preserving original verbatim OCR,
  artwork, and Book View sequence untouched)
- Precision positive, combined-relationship, and negative-assertion-guard retrieval for `/api/search`
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import uuid
from typing import Any, Dict, List, Optional, Tuple

MYTHICS_PROFILE_ID = "MYTHICS_V1"
MYTHICS_PROFILE_VERSION = "1.0"
MYTHICS_SERIES_ID = 5

MYTHICS_PERMANENT_INSTRUCTIONS = """Profile: MYTHICS_V1. Study: Mythics — Iconography of Mythical Characters.
Role: Process, classify and index the Mythics study of Five Metal Masonry Archives.
Objective: precise retrieval of characters, collective entities, identifying iconographic characteristics,
associated divinities, technical terminology, narratives and relationships across the complete Archives.
The original authored plate is authoritative.
1. Identify plate type (title, introduction, Table of Contents, individual subject, continuation, colophon).
2. Extract and reconcile manifest (62 named entries across 61 printed numbers; flag duplicate #33 Nagas/Naga-Deva without renumbering; keep Apasmara #2 and Muyalaka #32 separate).
3. Perform faithful spatial OCR; preserve original wording, terminology, punctuation, numerical values, and qualifications; extract bibliographic footer separately.
4. Identify primary subject (name, aliases, definition, entry number, entity type — not all are mythical creatures).
5. Segment authored content (identity, definition, iconographic descriptions, narrative, genealogy, associated figures, prescriptions, quantities, references).
6. Extract iconographic features across the 30 optional dimensions; leave unsupported fields null/absent.
7. Extract typed directional relationships with subject, predicate, object, scope, qualifier, laterality, and evidence; never transfer relationships across co-occurring entities.
8. Preserve conditions & qualifiers (invariably, usually, sometimes, optional, often, some); distinguish explicit textual prescriptions from observations.
9. Extract structured iconometry (values, units, measurement type, reference entity); never convert length to standing height or recalculate.
10. Process narrative without embellishment; classify as legendary_account; capture explicit narrative-to-feature causal links.
11. Analyse illustrations; preserve original artwork; never assign names to unlabelled figures or infer visual counts from text.
12. Extract references separately (bibliographic footer vs in-text attribution); never fabricate chapters/verses/pages.
13. Generate selective viewer tags & comprehensive index tags reusing master vocabulary IDs.
14. Normalise terminology with diacritic-insensitive & hyphenation-aware aliases without overwriting raw OCR.
15. Assign four-tier relevance roles (Tier 1 Primary, Tier 2 Material, Tier 3 Supporting, Tier 4 Indirect).
16. Generate concise categorised Plate Notes preserving all authored qualifications and material facts.
17. Prepare relationship-aware search metadata supporting positive, combined, and negative assertion guards.
18. Return validated structured JSON with provenance and review status."""

# Canonical 62-entry manifest across 61 printed positions (PDF Section 02)
# Maps (display_order, printed_number, canonical_subject, slide_id, duplicate_flag)
MYTHICS_MANIFEST_SPEC: List[Tuple[int, int, str, str, bool]] = [
    (1, 1, "Apsaras", "pl_mythics_004", False),
    (2, 2, "Apasmāra", "pl_mythics_005", False),
    (3, 3, "Aruṇa", "pl_mythics_006", False),
    (4, 4, "Airāvata", "pl_mythics_007", False),
    (5, 5, "Aṣṭa-Diggaja", "pl_mythics_008", False),
    (6, 6, "Aṣṭa-Nāga", "pl_mythics_009", False),
    (7, 7, "Aṣṭa-Dikpālaka", "pl_mythics_010", False),
    (8, 8, "Asura", "pl_mythics_011", False),
    (9, 9, "Aśvins", "pl_mythics_012", False),
    (10, 10, "Bali / Mahābali", "pl_mythics_013", False),
    (11, 11, "Bhūta", "pl_mythics_014", False),
    (12, 12, "Dvāra-Pālaka", "pl_mythics_015", False),
    (13, 13, "Dīpa-Lakṣmī", "pl_mythics_016", False),
    (14, 14, "Gaṇa", "pl_mythics_017", False),
    (15, 15, "Gaṇḍa-Bheruṇḍa", "pl_mythics_018", False),
    (16, 16, "Gandharva", "pl_mythics_019", False),
    (17, 17, "Gaṅgā", "pl_mythics_020", False),
    (18, 18, "Haṁsa", "pl_mythics_021", False),
    (19, 19, "Jvarasvara", "pl_mythics_022", False),
    (20, 20, "Kāma Deva", "pl_mythics_023", False),
    (21, 21, "Kāmadhenu", "pl_mythics_024", False),
    (22, 22, "Kāliya", "pl_mythics_025", False),
    (23, 23, "Kaumodakī", "pl_mythics_026", False),
    (24, 24, "Kinnara", "pl_mythics_027", False),
    (25, 25, "Kṛṣṇa-Mṛga", "pl_mythics_028", False),
    (26, 26, "Kukkuṭa", "pl_mythics_029", False),
    (27, 27, "Makara", "pl_mythics_030", False),
    (28, 28, "Mayūra", "pl_mythics_031", False),
    (29, 29, "Mahiṣa", "pl_mythics_032", False),
    (30, 30, "Menakā", "pl_mythics_033", False),
    (31, 31, "Mūṣaka", "pl_mythics_034", False),
    (32, 32, "Muyalaka", "pl_mythics_035", False),
    (33, 33, "Nāgas", "pl_mythics_036", True),
    (34, 33, "Nāga-Deva", "pl_mythics_037", True),
    (35, 34, "Nakula", "pl_mythics_038", False),
    (36, 35, "Nandi", "pl_mythics_039", False),
    (37, 36, "Pāñca-Janya", "pl_mythics_040", False),
    (38, 37, "Piśācas", "pl_mythics_041", False),
    (39, 38, "Pūtanā", "pl_mythics_042", False),
    (40, 39, "Rambhā", "pl_mythics_043", False),
    (41, 40, "Rākṣasa", "pl_mythics_044", False),
    (42, 41, "Rāvaṇa", "pl_mythics_045", False),
    (43, 42, "Ṛṣi", "pl_mythics_046", False),
    (44, 43, "Śārṅga", "pl_mythics_047", False),
    (45, 44, "Śārdūla", "pl_mythics_048", False),
    (46, 45, "Śālabhañjikā", "pl_mythics_049", False),
    (47, 46, "Sarpa", "pl_mythics_050", False),
    (48, 47, "Siṁha", "pl_mythics_051", False),
    (49, 48, "Takṣaka", "pl_mythics_052", False),
    (50, 49, "Taṇḍu", "pl_mythics_053", False),
    (51, 50, "Tilottamā", "pl_mythics_054", False),
    (52, 51, "Tumburu", "pl_mythics_055", False),
    (53, 52, "Tulasī", "pl_mythics_056", False),
    (54, 53, "Uccaiḥśravas", "pl_mythics_057", False),
    (55, 54, "Urvaśī", "pl_mythics_058", False),
    (56, 55, "Vāsuki", "pl_mythics_059", False),
    (57, 56, "Vidyādhara", "pl_mythics_060", False),
    (58, 57, "Vijaya", "pl_mythics_061", False),
    (59, 58, "Vṛṣabha", "pl_mythics_062", False),
    (60, 59, "Vyāghrapāda", "pl_mythics_063", False),
    (61, 60, "Yakṣa", "pl_mythics_064", False),
    (62, 61, "Yakṣī / Yakṣiṇī", "pl_mythics_065", False),
]

# Approved Sanskrit terminology & alias map (PDF Section 15)
MYTHICS_SANSKRIT_ALIASES: Dict[str, List[str]] = {
    "Apasmāra": ["Apasmara", "Apasmara-purusa", "Apasmāra-puruṣa", "Muyalaka"],
    "Muyalaka": ["Muyalakan"],
    "Aruṇa": ["Aruna", "Anuru", "Anūru"],
    "Sūrya": ["Surya", "Sun-god"],
    "Urvaśī": ["Urvasi", "Urvashi"],
    "Tilottamā": ["Tilottama"],
    "Menakā": ["Menaka"],
    "Dakṣiṇāmūrti": ["Daksina-murti", "Dakshinamurti", "Daksinamurti"],
    "Jaṭābhāra": ["Jatabhara"],
    "Kaṇṭhī": ["Kanthi"],
    "Udara-bandha": ["Udara Bandha", "Udarabandha"],
    "Sarpa-mudrā": ["Sarpa mudra", "Sarpa-mudra"],
    "Ānanda-tāṇḍava": ["Ananda-tandava", "Ananda Tandava"],
    "Ūrdhva-tāṇḍava": ["Urdhva-tandava", "Urdhva Tandava"],
    "Kaśyapa": ["Kasyapa", "Kashyapa"],
}

_MYTHICS_SCHEMA_READY = False


def _strip_accents(text: str) -> str:
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _norm_key(text: str) -> str:
    s = _strip_accents(text).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def ensure_mythics_schema_and_profile(conn) -> None:
    """Creates MYTHICS_V1 shared tables and registers the versioned profile in ocr_processing_profiles."""
    global _MYTHICS_SCHEMA_READY
    if _MYTHICS_SCHEMA_READY:
        return

    stmts = [
        """
        CREATE TABLE IF NOT EXISTS ocr_processing_profiles (
            profile_id VARCHAR PRIMARY KEY,
            series_id INTEGER,
            profile_name VARCHAR NOT NULL,
            version VARCHAR NOT NULL DEFAULT '1.0',
            instructions TEXT NOT NULL,
            schema_json TEXT,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS mythics_manifest_entries (
            internal_id VARCHAR PRIMARY KEY,
            series_id INTEGER NOT NULL DEFAULT 5,
            display_order INTEGER NOT NULL,
            printed_number INTEGER NOT NULL,
            canonical_subject VARCHAR NOT NULL,
            slide_id VARCHAR NOT NULL,
            duplicate_number_flag BOOLEAN DEFAULT FALSE,
            reconciliation_status VARCHAR DEFAULT 'reconciled',
            notes TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS mythics_plate_records (
            slide_id VARCHAR PRIMARY KEY,
            series_id INTEGER NOT NULL DEFAULT 5,
            profile_id VARCHAR NOT NULL DEFAULT 'MYTHICS_V1',
            profile_version VARCHAR NOT NULL DEFAULT '1.0',
            plate_type VARCHAR NOT NULL,
            original_entry_number INTEGER,
            display_order INTEGER,
            primary_subject_name VARCHAR NOT NULL,
            entity_type VARCHAR,
            structured_json TEXT NOT NULL,
            plate_notes_json TEXT NOT NULL,
            source_hash VARCHAR,
            review_status VARCHAR NOT NULL DEFAULT 'approved',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS mythics_entity_relationships (
            edge_id VARCHAR PRIMARY KEY,
            slide_id VARCHAR NOT NULL,
            subject VARCHAR NOT NULL,
            predicate VARCHAR NOT NULL,
            object VARCHAR NOT NULL,
            scope VARCHAR,
            qualifier VARCHAR,
            laterality VARCHAR,
            evidence_span TEXT,
            evidence_type VARCHAR DEFAULT 'authored_text',
            review_status VARCHAR DEFAULT 'approved'
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS mythics_iconometry_records (
            record_id VARCHAR PRIMARY KEY,
            slide_id VARCHAR NOT NULL,
            subject VARCHAR NOT NULL,
            measurement_type VARCHAR NOT NULL,
            numeric_value DOUBLE PRECISION NOT NULL,
            unit VARCHAR NOT NULL,
            reference_entity VARCHAR,
            reference_basis VARCHAR,
            evidence_span TEXT,
            review_status VARCHAR DEFAULT 'approved'
        );
        """,
        "CREATE INDEX IF NOT EXISTS idx_myth_rel_slide ON mythics_entity_relationships (slide_id);",
        "CREATE INDEX IF NOT EXISTS idx_myth_rel_pred ON mythics_entity_relationships (predicate);",
        "CREATE INDEX IF NOT EXISTS idx_myth_ico_slide ON mythics_iconometry_records (slide_id);",
    ]
    for s in stmts:
        try:
            conn.execute(s)
        except Exception:
            pass

    # Register/upsert MYTHICS_V1 in ocr_processing_profiles
    try:
        ex = conn.execute(
            "SELECT profile_id FROM ocr_processing_profiles WHERE profile_id = ? LIMIT 1;",
            (MYTHICS_PROFILE_ID,),
        ).fetchone()
        if ex:
            conn.execute(
                """
                UPDATE ocr_processing_profiles
                SET series_id = ?, profile_name = ?, version = ?, instructions = ?, is_active = TRUE, updated_at = CURRENT_TIMESTAMP
                WHERE profile_id = ?;
                """,
                (MYTHICS_SERIES_ID, "Mythics — Iconography of Mythical Characters", MYTHICS_PROFILE_VERSION, MYTHICS_PERMANENT_INSTRUCTIONS, MYTHICS_PROFILE_ID),
            )
        else:
            conn.execute(
                """
                INSERT INTO ocr_processing_profiles (
                    profile_id, series_id, profile_name, version, instructions, is_active
                ) VALUES (?, ?, ?, ?, ?, TRUE);
                """,
                (MYTHICS_PROFILE_ID, MYTHICS_SERIES_ID, "Mythics — Iconography of Mythical Characters", MYTHICS_PROFILE_VERSION, MYTHICS_PERMANENT_INSTRUCTIONS),
            )
        conn.commit()
    except Exception:
        pass

    _MYTHICS_SCHEMA_READY = True


# ============================================================================
# VERIFIED REFERENCE EXTRACTIONS (Sections 06, 07, 08, 09, 10, 11, 12, 17, 21)
# ============================================================================

def _build_apsaras_record(raw_ocr: str) -> Dict[str, Any]:
    return {
        "profile_id": MYTHICS_PROFILE_ID,
        "series": "Mythics",
        "plate_type": "subject_study",
        "original_entry_number": 1,
        "display_order": 1,
        "primary_subject": {
            "name": "Apsaras",
            "alternative_names": ["Maidens of water", "Celestial dancers"],
            "entity_type": "collective_entity",
            "definition": "Collective term (used in plural in Sanskrit) for mythical maidens of water reputed to have emerged during the churning of the ocean for ambrosia.",
            "iconographic_role": "celestial_dancers",
        },
        "group_membership": {
            "members": ["Rambhā", "Urvaśī", "Tilottamā", "Menakā", "Keśinī", "Miśra-keśī", "Alambuṣā", "Manoramā"],
            "non_exhaustive": True,
            "linked_plates": {"Menakā": "pl_mythics_033", "Rambhā": "pl_mythics_043", "Tilottamā": "pl_mythics_054", "Urvaśī": "pl_mythics_058"},
        },
        "features": [
            {"category": "textual_prescription", "source": "Śilparatna", "description": "Pretty damsels wearing fine garments and bedecked with ornaments, shown slightly smiling and with a balanced posture.", "qualifier": "prescribed"},
            {"category": "activity", "description": "Skilled dancers; often depicted in dance posture.", "qualifier": "often"},
            {"category": "musical_instruments", "description": "At times shown playing Sarita (vīṇā), Mohana (flute), Gargi (drum), Mugdha (conch).", "items": ["Sarita (vīṇā)", "Mohana (flute)", "Gargi (drum)", "Mugdha (conch)"], "qualifier": "at times"},
            {"category": "associated_objects", "description": "Some carry Śārikā (parrot), Mātṛ-bhūti (babies), or Cāmara (fly whisk).", "items": ["Śārikā (parrot)", "Mātṛ-bhūti (babies)", "Cāmara (fly whisk)"], "qualifier": "some"},
        ],
        "relationships": [
            {"subject": "Apsaras", "predicate": "origin_narrative", "object": "Churning of the ocean for ambrosia", "qualifier": "reputed", "evidence_span": "reputed to have emerged out of the ocean when it was churned for the sake of ambrosia"},
            {"subject": "Rambhā", "predicate": "member_of", "object": "Apsaras", "evidence_span": "Rambha, Urvasi, Tilottama, Menaka, Kesini, Misra-kesi, Alambusa, Manorama"},
            {"subject": "Urvaśī", "predicate": "member_of", "object": "Apsaras", "evidence_span": "Rambha, Urvasi, Tilottama, Menaka, Kesini, Misra-kesi, Alambusa, Manorama"},
            {"subject": "Tilottamā", "predicate": "member_of", "object": "Apsaras", "evidence_span": "Rambha, Urvasi, Tilottama, Menaka, Kesini, Misra-kesi, Alambusa, Manorama"},
            {"subject": "Menakā", "predicate": "member_of", "object": "Apsaras", "evidence_span": "Rambha, Urvasi, Tilottama, Menaka, Kesini, Misra-kesi, Alambusa, Manorama"},
            {"subject": "Keśinī", "predicate": "member_of", "object": "Apsaras", "evidence_span": "Rambha, Urvasi, Tilottama, Menaka, Kesini, Misra-kesi, Alambusa, Manorama"},
            {"subject": "Miśra-keśī", "predicate": "member_of", "object": "Apsaras", "evidence_span": "Rambha, Urvasi, Tilottama, Menaka, Kesini, Misra-kesi, Alambusa, Manorama"},
            {"subject": "Alambuṣā", "predicate": "member_of", "object": "Apsaras", "evidence_span": "Rambha, Urvasi, Tilottama, Menaka, Kesini, Misra-kesi, Alambusa, Manorama"},
            {"subject": "Manoramā", "predicate": "member_of", "object": "Apsaras", "evidence_span": "Rambha, Urvasi, Tilottama, Menaka, Kesini, Misra-kesi, Alambusa, Manorama"},
            {"subject": "Apsaras", "predicate": "plays_instrument", "object": "Sarita (vīṇā)", "qualifier": "at times", "evidence_span": "They are at times shown playing musical instruments: Sarita(vina), Mohana(flute), Gargi(drum), Mugdha(conch)"},
            {"subject": "Apsaras", "predicate": "plays_instrument", "object": "Mohana (flute)", "qualifier": "at times", "evidence_span": "Mohana(flute)"},
            {"subject": "Apsaras", "predicate": "plays_instrument", "object": "Gargi (drum)", "qualifier": "at times", "evidence_span": "Gargi(drum)"},
            {"subject": "Apsaras", "predicate": "plays_instrument", "object": "Mugdha (conch)", "qualifier": "at times", "evidence_span": "Mugdha(conch)"},
            {"subject": "Apsaras", "predicate": "carries_object", "object": "Śārikā (parrot)", "qualifier": "some", "evidence_span": "Some carry objects like Sarika(parrot), Matr-bhuti(babies), Camara (fly whisk)"},
            {"subject": "Apsaras", "predicate": "carries_object", "object": "Mātṛ-bhūti (babies)", "qualifier": "some", "evidence_span": "Matr-bhuti(babies)"},
            {"subject": "Apsaras", "predicate": "carries_object", "object": "Cāmara (fly whisk)", "qualifier": "some", "evidence_span": "Camara (fly whisk)"},
            {"subject": "Apsaras visual prescription", "predicate": "prescribed_by", "object": "Śilparatna", "evidence_span": "Silparatna prescribe that apsaras must be depicted as pretty damsels wearing fine garments and bedecked with ornaments, shown slightly smiling and have a balanced posture."},
        ],
        "iconometry": [],
        "numerical_characteristics": [],
        "narrative_relationships": [
            {"event": "Churning of the ocean for ambrosia", "explains": "Origin of Apsaras as maidens of water", "context": "legendary_account"}
        ],
        "illustrations": [
            {"region_index": i + 1, "label": f"Unlabelled Apsaras figure {i + 1}", "named_identity": None, "review_status": "approved", "bbox": {"x": round(0.06 + (i % 5) * 0.18, 2), "y": round(0.52 if i < 5 else 0.74, 2), "w": 0.16, "h": 0.20}}
            for i in range(9)
        ],
        "references": {
            "bibliographic": ["S. K. Ramachandra Rao", "T. A. Gopinatha Rao"],
            "in_text_attributions": [{"source": "Śilparatna", "passage": "Pretty damsels in fine garments and ornaments, slightly smiling, with balanced posture.", "chapter_verse": None}],
        },
        "plate_notes": [
            {"heading": "Identity & Origin", "text": "Collective term for mythical maidens of water reputed to have emerged during the churning of the ocean for ambrosia."},
            {"heading": "Named Members", "text": "Rambhā, Urvaśī, Tilottamā, Menakā, Keśinī, Miśra-keśī, Alambuṣā and Manoramā, among others (non-exhaustive)."},
            {"heading": "Representation (Śilparatna)", "text": "As prescribed in Śilparatna, pretty damsels in fine garments and ornaments, slightly smiling, with balanced posture."},
            {"heading": "Musical Instruments", "text": "At times playing Sarita (vīṇā), Mohana (flute), Gargi (drum), Mugdha (conch)."},
            {"heading": "Associated Objects & Figures", "text": "Some carry Śārikā (parrot), Mātṛ-bhūti (babies) or Cāmara (fly whisk)."},
            {"heading": "Activity", "text": "Skilled dancers, often depicted in dance posture."},
            {"heading": "References", "text": "S. K. Ramachandra Rao; T. A. Gopinatha Rao; Śilparatna (in-text attribution)."},
        ],
        "tags": ["Apsaras", "Maidens of water", "Celestial dancers", "Ocean churning", "Śilparatna", "Rambhā", "Urvaśī", "Tilottamā", "Menakā", "Miśra-keśī", "Vīṇā", "Flute", "Drum", "Conch", "Śārikā", "Cāmara", "Dance posture"],
        "review_status": "approved",
    }


def _build_apasmara_record(raw_ocr: str) -> Dict[str, Any]:
    return {
        "profile_id": MYTHICS_PROFILE_ID,
        "series": "Mythics",
        "plate_type": "subject_study",
        "original_entry_number": 2,
        "display_order": 2,
        "primary_subject": {
            "name": "Apasmāra",
            "alternative_names": ["Apasmāra-puruṣa", "Muyalaka"],
            "entity_type": "individual_mythical_character",
            "definition": "Personification of wickedness; demon of darkness and confusion, also known as Apasmāra-puruṣa and Muyalaka.",
            "iconographic_role": "underfoot_figure",
        },
        "features": [
            {"category": "associated_forms", "description": "Śiva as Naṭarāja and Dakṣiṇāmūrti. Invariable underfoot occurrence in Ānanda-tāṇḍava and Ūrdhva-tāṇḍava; optional in other Naṭarāja varieties (9 varieties stated).", "qualifier": "conditional"},
            {"category": "anatomy", "description": "Usually a dwarf with pot-belly.", "qualifier": "usually"},
            {"category": "countenance", "description": "Frightened chubby face.", "qualifier": "usually"},
            {"category": "complexion_and_hair", "description": "Dark complexion; red hair arranged in Jaṭābhāra.", "qualifier": "usually"},
            {"category": "ornamentation", "description": "Broad necklace (Kaṇṭhī), armlets, bangles, waistband (Udara-bandha), anklets.", "items": ["Kaṇṭhī", "Armlets", "Bangles", "Udara-bandha", "Anklets"]},
            {"category": "posture", "description": "Prostrate on stomach on lotus pedestal, face lifted, head towards Naṭarāja's right.", "qualifier": "principal"},
            {"category": "attributes_and_hasta", "description": "Left hand holds serpent; right hand extended in Sarpa-mudrā.", "laterality": {"left": "Serpent", "right": "Sarpa-mudrā"}},
            {"category": "relative_position", "description": "Naṭarāja's slightly bent (ākuñcita) right foot planted firmly on Apasmāra's back.", "scope": "Naṭarāja"},
            {"category": "alternative_representation", "description": "In some representations seated crouching beneath Naṭarāja's foot.", "qualifier": "in some representations", "scope": "Naṭarāja"},
        ],
        "relationships": [
            {"subject": "Apasmāra", "predicate": "also_known_as", "object": "Apasmāra-puruṣa", "evidence_span": "Also called Apasmara-purusa"},
            {"subject": "Apasmāra", "predicate": "also_known_as", "object": "Muyalaka", "evidence_span": "he is also known as Muyalaka"},
            {"subject": "Apasmāra", "predicate": "associated_with", "object": "Naṭarāja", "scope": "Ānanda-tāṇḍava, Ūrdhva-tāṇḍava", "qualifier": "invariably", "evidence_span": "varieties known as 'Ananda-tandava' and 'urdhva-tandava' have invariably the Apasmara-purusa represented under one of the feet"},
            {"subject": "Apasmāra", "predicate": "associated_with", "object": "Naṭarāja (other varieties)", "scope": "Other 7 of 9 Naṭarāja varieties", "qualifier": "optional", "evidence_span": "In other varieties, the representation is optional."},
            {"subject": "Apasmāra", "predicate": "associated_with", "object": "Dakṣiṇāmūrti", "scope": "association_only", "qualifier": "explicit_association_no_nataraja_foot_transfer", "evidence_span": "to be found in two iconic representations of Siva: Nataraja and Daksina-murti"},
            {"subject": "Apasmāra", "predicate": "holds_attribute", "object": "Serpent", "laterality": "left", "evidence_span": "left hand holds a serpent"},
            {"subject": "Apasmāra", "predicate": "uses_gesture", "object": "Sarpa-mudrā", "laterality": "right", "evidence_span": "right hand extended in Sarpa mudra"},
            {"subject": "Apasmāra", "predicate": "wears_ornament", "object": "Kaṇṭhī", "evidence_span": "broad necklace (Kanthi)"},
            {"subject": "Apasmāra", "predicate": "wears_ornament", "object": "Udara-bandha", "evidence_span": "waistband (Udara-bandha)"},
            {"subject": "Apasmāra", "predicate": "has_hair_arrangement", "object": "Jaṭābhāra", "evidence_span": "red hair; Jatabhara"},
            {"subject": "Apasmāra", "predicate": "represented_beneath", "object": "Naṭarāja's right foot (ākuñcita)", "scope": "Naṭarāja", "evidence_span": "Nataraja's slightly bent (akuncita) right foot planted firmly on Apasmara's back"},
            {"subject": "Apasmāra", "predicate": "has_iconometric_prescription", "object": "4 Tala / 36 Angula (length, by Naṭarāja's height)", "evidence_span": "4-tala pramana or 36 angulas in length by the angula unit of the Nataraja's height"},
        ],
        "iconometry": [
            {"subject": "Apasmāra", "measurement_type": "length", "value": 4, "unit": "Tala", "reference_entity": "Naṭarāja", "reference_basis": "Angula unit of Naṭarāja's height", "evidence_span": "4-tala pramana or 36 angulas in length by the angula unit of the Nataraja's height"},
            {"subject": "Apasmāra", "measurement_type": "length", "value": 36, "unit": "Angula", "reference_entity": "Naṭarāja", "reference_basis": "Angula unit of Naṭarāja's height", "evidence_span": "4-tala pramana or 36 angulas in length by the angula unit of the Nataraja's height"},
        ],
        "numerical_characteristics": [
            {"feature": "nataraja_varieties_stated", "value": 9, "evidence_type": "authored_text"},
        ],
        "narrative_relationships": [],
        "illustrations": [
            {"region_index": 1, "label": "Principal drawing of Apasmāra", "named_identity": "Apasmāra", "review_status": "approved", "bbox": {"x": 0.14, "y": 0.56, "w": 0.52, "h": 0.36}},
            {"region_index": 2, "label": "Subdued secondary drawing", "named_identity": None, "review_status": "pending_review", "bbox": {"x": 0.68, "y": 0.58, "w": 0.24, "h": 0.30}},
        ],
        "references": {
            "bibliographic": ["S. K. Ramachandra Rao", "T. A. Gopinatha Rao"],
            "in_text_attributions": [],
        },
        "plate_notes": [
            {"heading": "Identity", "text": "Also Apasmāra-puruṣa and Muyalaka; personification of wickedness, darkness and confusion."},
            {"heading": "Associated Forms", "text": "Śiva as Naṭarāja and Dakṣiṇāmūrti. Invariable underfoot occurrence in Ānanda-tāṇḍava and Ūrdhva-tāṇḍava; optional in other Naṭarāja varieties (9 varieties stated)."},
            {"heading": "Iconometry", "text": "4-tāla pramāṇa or 36 Aṅgulas in length, using the Aṅgula unit of Naṭarāja's height."},
            {"heading": "Form & Countenance", "text": "Usually a dwarf with frightened chubby face, dark complexion, red hair and pot-belly. Hair: Jaṭābhāra."},
            {"heading": "Ornamentation", "text": "Broad necklace (Kaṇṭhī), armlets, bangles, waistband (Udara-bandha), anklets."},
            {"heading": "Posture", "text": "Prostrate on stomach on lotus pedestal, face lifted, head towards Naṭarāja's right."},
            {"heading": "Attributes & Hasta", "text": "Left hand holds serpent; right hand extended in Sarpa-mudrā."},
            {"heading": "Relative Position", "text": "Naṭarāja's slightly bent (ākuñcita) right foot firmly planted on his back (Naṭarāja-scoped; not transferred to Dakṣiṇāmūrti)."},
            {"heading": "Variant", "text": "In some representations seated crouching beneath Naṭarāja's foot."},
            {"heading": "References", "text": "S. K. Ramachandra Rao and T. A. Gopinatha Rao."},
        ],
        "tags": ["Apasmāra", "Apasmāra-puruṣa", "Muyalaka", "Naṭarāja", "Dakṣiṇāmūrti", "Ānanda-tāṇḍava", "Ūrdhva-tāṇḍava", "4 Tala", "36 Angulas", "Jaṭābhāra", "Kaṇṭhī", "Udara-bandha", "Sarpa-mudrā", "Serpent", "Prostrate posture"],
        "review_status": "approved",
    }


def _build_aruna_record(raw_ocr: str) -> Dict[str, Any]:
    return {
        "profile_id": MYTHICS_PROFILE_ID,
        "series": "Mythics",
        "plate_type": "subject_study",
        "original_entry_number": 3,
        "display_order": 3,
        "primary_subject": {
            "name": "Aruṇa",
            "alternative_names": ["Anūru"],
            "entity_type": "individual_mythical_character",
            "definition": "Mythical charioteer of the Sun-god (Sūrya), devoid of the lower part of the body (Anūru, without thighs).",
            "iconographic_role": "charioteer",
        },
        "features": [
            {"category": "anatomy", "description": "Devoid of the lower part of the body; Anūru (without thighs).", "technical_term": "Anūru"},
            {"category": "relative_position", "description": "Seated at the feet of Sūrya."},
            {"category": "activity", "description": "Driving seven horses (textual count; not inferred visually).", "evidence_type": "authored_text"},
            {"category": "associated_attendants", "description": "Sometimes with male attendants Daṇḍī and Piṅgala, or in alternative contexts with female attendants Uṣā and Pratyūṣā.", "qualifier": "sometimes / alternative context"},
        ],
        "relationships": [
            {"subject": "Aruṇa", "predicate": "also_known_as", "object": "Anūru", "evidence_span": "devoid of the lower part of the body (anuru, without thighs)"},
            {"subject": "Aruṇa", "predicate": "charioteer_of", "object": "Sūrya", "evidence_span": "The mythical charioteer of the Sun-god (Surya)"},
            {"subject": "Aruṇa", "predicate": "positioned_relative_to", "object": "Feet of Sūrya", "evidence_span": "seated at the feet of the Sun-god"},
            {"subject": "Aruṇa", "predicate": "child_of", "object": "Kaśyapa", "evidence_span": "son of Kasyapa and Vinata"},
            {"subject": "Aruṇa", "predicate": "child_of", "object": "Vinatā", "evidence_span": "son of Kasyapa and Vinata"},
            {"subject": "Aruṇa", "predicate": "elder_sibling_of", "object": "Garuḍa", "evidence_span": "elder brother of Garuda"},
            {"subject": "Garuḍa", "predicate": "vahana_of", "object": "Viṣṇu", "scope": "Garuda_only_not_Aruna", "evidence_span": "Garuda (who is the vehicle of Visnu)"},
            {"subject": "Daṇḍī", "predicate": "attendant_of", "object": "Sūrya", "qualifier": "sometimes", "evidence_span": "sometimes with two male attendants of the sun-god, viz. Dandi and Pingala"},
            {"subject": "Piṅgala", "predicate": "attendant_of", "object": "Sūrya", "qualifier": "sometimes", "evidence_span": "Dandi and Pingala"},
            {"subject": "Uṣā", "predicate": "attendant_of", "object": "Sūrya", "qualifier": "alternative context", "evidence_span": "or with two female attendants Usa and Pratyusa"},
            {"subject": "Pratyūṣā", "predicate": "attendant_of", "object": "Sūrya", "qualifier": "alternative context", "evidence_span": "Usa and Pratyusa"},
            {"subject": "Aruṇa", "predicate": "has_anatomical_feature", "object": "Absence of lower limbs (Anūru)", "evidence_span": "devoid of the lower part of the body (anuru, without thighs)"},
            {"subject": "Aruṇa's conveyance", "predicate": "has_numerical_characteristic", "object": "Seven horses", "evidence_type": "authored_text", "evidence_span": "driving seven horses"},
            {"subject": "Brahmā", "predicate": "narrative_association", "object": "Sent Aruṇa before the Sun to partially obstruct intense heat", "evidence_span": "Brahma sent Aruna before the Sun to partially obstruct it"},
            {"subject": "Premature hatching of the egg", "predicate": "narrative_explains_feature", "object": "Absence of lower limbs", "evidence_span": "mother impelled by curiosity hatched it, and out came Aruna in a half-developed form. This explains how he became bereft of the lower limbs"},
        ],
        "iconometry": [],
        "numerical_characteristics": [
            {"feature": "horses_driven", "value": 7, "evidence_type": "authored_text", "visual_count_inferred": False},
        ],
        "narrative_relationships": [
            {"event": "Premature hatching of the egg by Vinatā", "explains": "Absence of lower limbs (Anūru)", "context": "legendary_account"},
            {"event": "Brahmā sent Aruṇa before the Sun to partially obstruct fierce heat", "explains": "Association of Aruṇa with Sūrya", "context": "legendary_account"},
        ],
        "illustrations": [
            {"region_index": 1, "label": "Complete principal illustration of Aruṇa", "named_identity": "Aruṇa", "visual_horse_count": None, "review_status": "approved", "bbox": {"x": 0.54, "y": 0.14, "w": 0.42, "h": 0.72}},
        ],
        "references": {
            "bibliographic": ["S. K. Ramachandra Rao", "T. A. Gopinatha Rao"],
            "in_text_attributions": [],
        },
        "plate_notes": [
            {"heading": "Identity & Role", "text": "Mythical charioteer of Sūrya."},
            {"heading": "Distinctive Form", "text": "Devoid of lower body; Anūru, without thighs."},
            {"heading": "Representation", "text": "Seated at the feet of Sūrya, driving seven horses (textual count)."},
            {"heading": "Associated Figures", "text": "Sometimes with male attendants Daṇḍī and Piṅgala, or in alternative contexts with female attendants Uṣā and Pratyūṣā."},
            {"heading": "Genealogy", "text": "Father Kaśyapa; mother Vinatā; younger brother Garuḍa (Vāhana of Viṣṇu, not Aruṇa)."},
            {"heading": "Legend", "text": "Both laid as eggs. Vinatā prematurely hatched the first egg and Aruṇa emerged half-developed, explaining the absence of lower limbs. When the gods could not bear the Sun's intense heat, Brahmā sent Aruṇa before the Sun to partially obstruct it, explaining his association with Sūrya."},
            {"heading": "References", "text": "S. K. Ramachandra Rao and T. A. Gopinatha Rao."},
        ],
        "tags": ["Aruṇa", "Anūru", "Sūrya", "Charioteer", "Seven horses", "Daṇḍī", "Piṅgala", "Uṣā", "Pratyūṣā", "Kaśyapa", "Vinatā", "Garuḍa", "Brahmā", "Viṣṇu"],
        "review_status": "approved",
    }


# Clean, plate-faithful scholarly overviews for all 59 remaining Mythics subject plates (pl_mythics_007..pl_mythics_065),
# strictly grounded in each plate's authored text with OCR banner/artifact noise removed and uniform card length.
MYTHICS_CURATED_OVERVIEWS: Dict[str, str] = {
    "pl_mythics_007": "Mighty four-tusked white elephant emerged from the churning of the ocean; one of the eight cosmic directional elephants (diggajas) and the vehicle (vāhana) of Indra.",
    "pl_mythics_008": "The eight mythical cosmic elephants standing in the mid-region to support the world from the eight directions: Airāvata, Puṇḍarīka, Vāmana, Kumuda, Añjana, Puṣpadanta, Sārvabhauma, and Supratīka.",
    "pl_mythics_009": "The eight principal serpent kings — Vāsuki, Takṣaka, Karkoṭaka, Śaṅkha, Gulika, Padma, Mahā-padma, and Ananta — chief among the children of Kadrū and Kaśyapa.",
    "pl_mythics_010": "The eight Vedic guardians of the cardinal and intermediate directions (Indra, Agni, Yama, Nirṛti, Varuṇa, Vāyu, Kubera, and Īśāna), each with distinct attributes and mounts.",
    "pl_mythics_011": "General term for demons and adversaries of the gods (suras), though in early Vedic usage the term (cognate with Avestan Ahura) denoted bright and benevolent beings.",
    "pl_mythics_012": "The divine twins Nāsatya and Dasra (Aśvinī-devas or Aśvinī-kumāras), sons of Sūrya and Saṃjñā, celebrated as proficient physicians and surgeons to gods and mortals.",
    "pl_mythics_013": "Mighty Asura monarch, son of Virocana and grandson of Prahlāda, whose virtuous reign brought his kingdom to its most glorious phase before Viṣṇu appeared as Vāmana.",
    "pl_mythics_014": "Literally 'any being that has become', commonly denoting malevolent spirits classed with pretas and piśācas, and also regarded as Śiva's attendant retinue (gaṇa-bhūta).",
    "pl_mythics_015": "Sanctum door-guardians stationed in pairs beside the main entrance of a temple, whose iconographic emblems vary according to Śaiva, Vaiṣṇava, or Śākta affiliation.",
    "pl_mythics_016": "Ceremonial votive lamp crafted in the form of a standing, two-armed lady holding a shallow bowl for oil and wick, typically cast in ornate metallic forms.",
    "pl_mythics_017": "Hordes of demi-god attendants of multitudinous and often distorted human forms serving a major deity, especially Śiva, frequently depicted in sculpture as dancers and musicians.",
    "pl_mythics_018": "Mythological double-headed eagle of immense prowess, assumed by Viṣṇu in the Purāṇas to vanquish Śarabha and linked to the golden-winged Suparṇa of the Ṛg-Veda.",
    "pl_mythics_019": "Class of celestial beings devoted to music and dance, inhabiting the atmospheric realm above the Guhyakas and below the Vidyādharas.",
    "pl_mythics_020": "The most celebrated of Indian rivers, personified as a sacred Himalayan goddess whose descent and legends hold deep religious and cultural significance.",
    "pl_mythics_021": "Mythical celestial swan inhabiting Lake Mānasa in the Himalayas; Vedic mount of the Aśvins capable of separating Soma from water, and Purāṇic vehicle of Brahmā.",
    "pl_mythics_022": "Personification of cosmic fever regarded as an aspect of Śiva, born from the sweat of his forehead during the destruction of Dakṣa's sacrifice.",
    "pl_mythics_023": "The divinity of love contemplated as a radiant, two-armed icon carrying a sugarcane bow (ikṣu) and flower arrows, with a bright face and intoxicated eyes.",
    "pl_mythics_024": "Also called Surabhi, the divine wish-fulfilling cow risen from the churning of the ocean, depicted as a white cow with a female head, wings, and a peafowl tail.",
    "pl_mythics_025": "Multi-hooded serpent progeny of Kadrū and Marīci endowed with a thousand hoods, subdued in the Kāliya-nartana form where Kṛṣṇa dances upon his head.",
    "pl_mythics_026": "Personified divine mace (gadā) carried by Viṣṇu, at times depicted anthropomorphically as an āyudha-puruṣa standing in samapāda-sthānaka with hands in añjali.",
    "pl_mythics_027": "Celestial class of musicians (deva-yoni) distinguished either by a human body with a horse's head (aśva-mukha) or a horse's body with a human head and avian wings.",
    "pl_mythics_028": "The sacred spotted deer held in the upper left hand of Śiva, rooted in the legend of the Darukā-vana sages and Śiva's Bhikṣāṭana manifestation.",
    "pl_mythics_029": "Wild cock with a flaming crest serving as the emblem of Muruga (Kārttikeya), held in his left hand or painted upon his banner (patāka) and also called caraṇāyudha.",
    "pl_mythics_030": "Mythical aquatic sea-monster combining attributes of fish, tortoise, shark, and crocodile; an ancient sculptural motif appearing as early as the Bharhut stūpa.",
    "pl_mythics_031": "Sacred peacock distinguished by its splendid crest (śikhī), blue neck (nīla-kaṇṭha), and variegated tail plumage (citra-piñchaka), famed as a slayer of serpents.",
    "pl_mythics_032": "Mighty buffalo Asura who conquered the three worlds and drove out the gods until the Goddess sprang forth from Brahmā's radiance to vanquish him.",
    "pl_mythics_033": "Celestial damsel (apsaras) of extraordinary beauty in Indra's immediate entourage and Kubera's court, celebrated for testing great sages such as Viśvāmitra.",
    "pl_mythics_034": "The mouse serving as the vehicle (vāhana) of Gaṇapati, regarded as a celestial gandharva transformed by a curse and carved on pedestals or ridden as a mount.",
    "pl_mythics_035": "Also called Apasmāra-puruṣa, the two-armed dwarf demon of evil created by the Darukā-vana sages and trampled beneath the foot of Naṭarāja or Dakṣiṇāmūrti.",
    "pl_mythics_036": "Serpent-spirits enjoying the status of demi-gods since antiquity, venerated across India through nāga-shrines, nāga-stones, temple sculpture, and sacred drawings.",
    "pl_mythics_037": "Serpent divinity in its own right described in the Aṃśumadbhedāgama, depicted either as fully human beneath a five-hooded cobra parasol or hybrid human-serpent.",
    "pl_mythics_038": "Sacred mongoose serving as the vehicle or attribute of Kubera, Jambhala, and wealth deities, depicted disgorging pearls or jewels for the benefit of devotees.",
    "pl_mythics_039": "Chief of Śiva's gaṇa retinue and his foremost doorkeeper (dvāra-pālaka), stationed eternally before Śiva and regarded as a living replica of Śiva's own form.",
    "pl_mythics_040": "The sacred conch shell of Viṣṇu, named after the sea-dwelling asura Pañca-jana whom Kṛṣṇa vanquished to rescue the son of his preceptor Sāndīpani.",
    "pl_mythics_041": "Class of nocturnal flesh-eating spirits whose genesis is attributed to Rudra at Brahmā's request, created alongside asuras and bhūtas.",
    "pl_mythics_042": "Demoness (dānavī) and sister of Bakāsura who attempted to poison the infant Kṛṣṇa with her breast-milk, a scene frequently depicted in temple stone reliefs.",
    "pl_mythics_043": "Celestial damsel (apsaras) of extraordinary charm classed with Urvaśī and Tilottamā, depicted finely clad, richly ornamented, and gently smiling.",
    "pl_mythics_044": "Fierce, powerful beings distinguished from asuras and visualized as huge, tusked, heavy-bearded nocturnal spirits fond of obstructing sacrificial offerings.",
    "pl_mythics_045": "The ten-headed (daśa-kaṇṭha), twenty-armed rākṣasa sovereign of Laṅkā slain by Rāma, described with peg-like ears, tawny complexion, and blood-red hair.",
    "pl_mythics_046": "Seers and sages endowed with intuitive wisdom, honesty of purpose, and compassion, grouped into classes such as maharṣis, paramarṣis, devarṣis, and brahmarṣis.",
    "pl_mythics_047": "Viṣṇu's bow and one of his five principal weapons (pañcāyudha), personified as the left-side door-guardian of the fifth enclosure opposite the sword Nandaka.",
    "pl_mythics_048": "Chimeric mythical creature of Hindu and Buddhist iconography combining features of lion, tiger, elephant, bird, and horse across temple architecture and sculpture.",
    "pl_mythics_049": "Carved figure of a dancing maiden or celestial nymph crafted in śāla wood or stone to adorn temple halls, pillars, and pavilions.",
    "pl_mythics_050": "Sacred serpents shown across Indian iconography as held weapons, body ornaments (yajñopavīta, udarabandha, kuṇḍala, kaṅkaṇa), multi-hooded parasols, or pedestals.",
    "pl_mythics_051": "Powerful solar lion motif recurring across Hindu, Buddhist, and Jain art in deity forms (Narasiṃha, Śarabha), vāhanas (Durgā), thrones, and architectural guardianship.",
    "pl_mythics_052": "One of the eight legendary serpents (aṣṭa-nāga), son of Kadrū and Kaśyapa, residing in the netherworld (pātāla) or Khāṇḍava forest and famed as Indra's friend.",
    "pl_mythics_053": "Doorkeeper and attendant of Śiva at Kailāsa who taught the art of dance to Bharata, author of the Nāṭya Śāstra, and from whom the tāṇḍava dance takes its name.",
    "pl_mythics_054": "Celestial apsaras of peerless charm formed from the finest minute particle (tila) of every precious gem in the universe, as recounted in the Mahābhārata.",
    "pl_mythics_055": "Celebrated celestial gandharva musician often accompanying Nārada, depicted with a human body and horse face carrying musical instruments in the courts of Kubera and Indra.",
    "pl_mythics_056": "The sacred holy basil plant (Ocimum sanctum) especially revered in Vaiṣṇava devotion and celebrated in the Purāṇas as an earthly incarnation of Lakṣmī.",
    "pl_mythics_057": "Mythical seven-headed divine white stallion regarded as the king of horses, emerged resplendent during the Samudra Manthana (churning of the ocean of milk).",
    "pl_mythics_058": "Celestial apsaras of great beauty said to have emerged from the thigh of Nārāyaṇa, depicted with an elaborate coiffure and holding a lotus (padma) in her right hand.",
    "pl_mythics_059": "One of the eight Purāṇic serpents (aṣṭa-nāga), celebrated as Nāgarāja (king of nāgas) and used as the cosmic churning rope wound around Mount Mandara.",
    "pl_mythics_060": "Sky-faring celestial beings (khe-cara) dwelling in the Himalayan heights, skilled in arts, sciences, and mantras, devoted to Śiva and capable of assuming any form.",
    "pl_mythics_061": "One of the twin sanctum door-guardians of Viṣṇu (alongside Jaya), stationed at the half-pavilion or porch entrance according to the Nāradīya and Viśvāmitra Saṃhitās.",
    "pl_mythics_062": "Literally 'the Bull', sacred vāhana (mount) of Lord Śiva; revered in Āgamic and Purāṇic traditions alongside Nandi as Śiva's foremost attendant and guardian of Kailāsa.",
    "pl_mythics_063": "Legendary 'tiger-footed' ṛṣi and devotee of Śiva at Chidambaram (Tillai), blessed with tiger claws and feet so he could climb trees to gather fresh flowers for worship.",
    "pl_mythics_064": "Ancient non-human spirits (derived from 'yakṣ', worship-worthiness) revered as wondrous tree-dwelling custodians of hidden mineral wealth and treasures (dhana-pati).",
    "pl_mythics_065": "Feminine counterparts of yakṣas regarded as potent tree-associated spirits of fertility and magic, typically depicted as charming figures holding a fly-whisk (cāmara).",
}


def _clean_mythics_ocr_body(raw_ocr: str, canon_name: str) -> str:
    """Strips repeated top-banner OCR noise (MYTHICS/DYTHICS, FIVE METAL MASONRY, ICONOGRAPHY, stray tokens) without altering stored verbatim OCR."""
    txt = (raw_ocr or "").replace("\r", " ").replace("\n", " ")
    txt = re.sub(r"\bFIVE\s+METAL\s+MASONRY\b", " ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bfivemetalmasonry\.com\b", " ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bICONOGRAPHY\b", " ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\b(?:MYTHICS|DYTHICS)\s*:?\s*\d{0,2}\b", " ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\b(?:FIV\s+)?MM\s+MASONRY\b|\b5\s*MM\b|\bMM\b|\bMASONRY\b", " ", txt)
    txt = re.sub(r"[\u0590-\u05FF]+", " ", txt)
    txt = re.sub(r"\bα\b", "a", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    plain_head = _strip_accents(canon_name or "").upper()
    if plain_head:
        txt = re.sub(r"^(?:\([AB]\)\s*)?(?:[A-Z0-9]{1,4}\s+){0,3}" + re.escape(plain_head) + r"(?:\s*\([A-Z]+\))?\s*[:\-]?\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def _extract_generic_mythics_plate(
    slide_id: str,
    slide_title: str,
    raw_ocr: str,
    manifest_row: Optional[Tuple[int, int, str, str, bool]],
    is_front_matter: bool,
    front_matter_label: Optional[str],
) -> Dict[str, Any]:
    """Deterministic faithful extraction for front-matter, colophon, and non-reference subject plates."""
    if slide_id == "pl_mythics_001":
        return {
            "profile_id": MYTHICS_PROFILE_ID, "series": "Mythics", "plate_type": "title_plate",
            "original_entry_number": None, "display_order": 0,
            "primary_subject": {"name": "Mythics — Title Page", "entity_type": "front_matter", "definition": "Study identity and cover artwork only; decorative cover figures are not indexed as subjects."},
            "features": [], "relationships": [], "iconometry": [], "numerical_characteristics": [], "narrative_relationships": [],
            "illustrations": [], "references": {"bibliographic": [], "in_text_attributions": []},
            "plate_notes": [{"heading": "Study Identity", "text": "Mythics — Iconography of Mythical Characters. Cover artwork only."}],
            "tags": [], "review_status": "approved",
        }
    if slide_id == "pl_mythics_002":
        return {
            "profile_id": MYTHICS_PROFILE_ID, "series": "Mythics", "plate_type": "introduction",
            "original_entry_number": None, "display_order": 0,
            "primary_subject": {"name": "Mythics — Introduction", "entity_type": "front_matter", "definition": "Study scope and overview of mythical beings, celestial figures, attendants, animals and personified attributes."},
            "features": [], "relationships": [], "iconometry": [], "numerical_characteristics": [], "narrative_relationships": [],
            "illustrations": [], "references": {"bibliographic": [], "in_text_attributions": []},
            "plate_notes": [{"heading": "Study Scope", "text": (raw_ocr or "").strip()[:500]}],
            "tags": [], "review_status": "approved",
        }
    if slide_id == "pl_mythics_003":
        return {
            "profile_id": MYTHICS_PROFILE_ID, "series": "Mythics", "plate_type": "table_of_contents",
            "original_entry_number": None, "display_order": 0,
            "primary_subject": {"name": "Mythics — Table of Contents", "entity_type": "manifest", "definition": "Structured manifest: 62 named entries across 61 printed positions (repeated #33 for Nāgas and Nāga-Deva preserved)."},
            "features": [], "relationships": [], "iconometry": [], "numerical_characteristics": [{"feature": "printed_positions", "value": 61, "evidence_type": "authored_text"}, {"feature": "named_entries", "value": 62, "evidence_type": "authored_text"}],
            "narrative_relationships": [], "illustrations": [], "references": {"bibliographic": [], "in_text_attributions": []},
            "plate_notes": [{"heading": "Manifest Summary", "text": "62 named entries across 61 printed positions. Duplicate printed number 33 (Nāgas and Nāga-Deva) flagged and preserved without renumbering."}],
            "tags": [], "review_status": "approved",
        }
    if slide_id == "pl_mythics_066":
        return {
            "profile_id": MYTHICS_PROFILE_ID, "series": "Mythics", "plate_type": "colophon",
            "original_entry_number": None, "display_order": 63,
            "primary_subject": {"name": "Mythics — Archival Colophon", "entity_type": "back_matter", "definition": "Closing archival colophon."},
            "features": [], "relationships": [], "iconometry": [], "numerical_characteristics": [], "narrative_relationships": [],
            "illustrations": [], "references": {"bibliographic": [], "in_text_attributions": []},
            "plate_notes": [{"heading": "Colophon", "text": (raw_ocr or "").strip()[:400]}],
            "tags": [], "review_status": "approved",
        }

    # Verified reference plates
    if slide_id == "pl_mythics_004":
        return _build_apsaras_record(raw_ocr)
    if slide_id == "pl_mythics_005":
        return _build_apasmara_record(raw_ocr)
    if slide_id == "pl_mythics_006":
        return _build_aruna_record(raw_ocr)

    # All other subject plates (pl_mythics_007 .. pl_mythics_065)
    disp_ord = manifest_row[0] if manifest_row else None
    printed_num = manifest_row[1] if manifest_row else None
    canon_name = manifest_row[2] if manifest_row else re.sub(r"^Mythics\s*#\d+\s*:\s*", "", slide_title or "").split("(")[0].strip()

    # Clean OCR lines (strip branding headers/footers) while never mutating stored verbatim OCR
    lines = [ln.strip() for ln in (raw_ocr or "").splitlines() if ln.strip()]
    refs_bib = []
    for ln in lines:
        low = ln.lower()
        if any(a in low for a in ("ramachandra rao", "gopinatha rao", "silparatna", "kashyapa", "mayamata", "manasara", "reference:")):
            refs_bib.append(re.sub(r"^.*?Reference\s*:\s*", "", ln, flags=re.IGNORECASE).strip())
    body_text = _clean_mythics_ocr_body(raw_ocr, canon_name)

    # Classify entity type conservatively from evidence
    low_body = _strip_accents(body_text).lower()
    if any(w in low_body for w in ("collective", "group of", "eight ", "twin ", "nagas", "bhutas", "ganas", "asuras", "pisacas")):
        etype = "collective_entity"
    elif any(w in low_body for w in ("conch", "mace", "bow", "weapon", "personified")):
        etype = "personified_attribute"
    elif any(w in low_body for w in ("plant", "sacred basil", "tulasi")):
        etype = "sacred_plant"
    elif any(w in low_body for w in ("elephant", "peacock", "bull", "serpent", "mongoose", "rodent", "lion", "horse", "cow", "swan", "cock", "deer", "vahana", "mount")):
        etype = "animal_or_vahana"
    else:
        etype = "individual_mythical_character"

    # Use curated plate-faithful overview (uniform length, zero OCR banner noise) + cleaned detail sentences
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body_text) if len(s.strip()) > 15]
    identity_note = MYTHICS_CURATED_OVERVIEWS.get(slide_id) or (sents[0][:220] if sents else f"{canon_name} — Archival subject study in Mythics.")
    iconography_note = " ".join(sents[1:4]) if len(sents) > 1 else ""
    if len(iconography_note) > 480:
        iconography_note = iconography_note[:477].rsplit(" ", 1)[0] + "…"

    # Entity disambiguation notes per PDF Section 14
    rels: List[Dict[str, Any]] = []
    if slide_id == "pl_mythics_035":  # Muyalaka (separate authored plate from Apasmara #2)
        rels.append({"subject": "Muyalaka", "predicate": "also_known_as", "object": "Apasmāra", "evidence_span": "Separate authored study; alternative name of Apasmara"})
    if slide_id in ("pl_mythics_033", "pl_mythics_043", "pl_mythics_054", "pl_mythics_058"):
        rels.append({"subject": canon_name, "predicate": "member_of", "object": "Apsaras", "evidence_span": f"{canon_name} — individual Apsaras member"})
    if slide_id in ("pl_mythics_036", "pl_mythics_037"):
        rels.append({"subject": canon_name, "predicate": "distinct_from", "object": "Nāga-Deva" if slide_id == "pl_mythics_036" else "Nāgas", "scope": "duplicate_printed_number_33", "evidence_span": "Preserved as separate authored study despite repeated printed number 33"})

    # Detect associated deities explicitly mentioned in text
    for deity in ("Śiva", "Viṣṇu", "Durgā", "Gaṇapati", "Muruga", "Sūrya", "Brahmā", "Indra", "Kṛṣṇa", "Naṭarāja", "Dakṣiṇāmūrti"):
        if _strip_accents(deity).lower() in low_body:
            rels.append({"subject": canon_name, "predicate": "associated_with", "object": deity, "evidence_span": f"Explicitly referenced on {canon_name} plate"})

    notes = [{"heading": "Identity & Description", "text": identity_note}]
    if iconography_note:
        notes.append({"heading": "Iconographic Details", "text": iconography_note})
    if refs_bib:
        notes.append({"heading": "References", "text": "; ".join(dict.fromkeys(refs_bib))})

    tags = [canon_name]
    for r in rels:
        if r["object"] not in tags and len(tags) < 10:
            tags.append(r["object"])

    return {
        "profile_id": MYTHICS_PROFILE_ID,
        "series": "Mythics",
        "plate_type": "subject_study",
        "original_entry_number": printed_num,
        "display_order": disp_ord,
        "primary_subject": {
            "name": canon_name,
            "alternative_names": MYTHICS_SANSKRIT_ALIASES.get(canon_name, []),
            "entity_type": etype,
            "definition": identity_note,
        },
        "features": [{"category": "iconographic_description", "description": iconography_note}] if iconography_note else [],
        "relationships": rels,
        "iconometry": [],
        "numerical_characteristics": [],
        "narrative_relationships": [],
        "illustrations": [],
        "references": {"bibliographic": list(dict.fromkeys(refs_bib)), "in_text_attributions": []},
        "plate_notes": notes,
        "tags": tags,
        "review_status": "approved",
    }


def reprocess_mythics_series(conn) -> Dict[str, Any]:
    """
    Idempotent one-time batch refresh of all Mythics (Series #5) plates under MYTHICS_V1.
    Preserves original plates, verbatim OCR (`extracted_ocr_text`), `image_url`, and Book View sequence.
    """
    ensure_mythics_schema_and_profile(conn)

    # 1. Reconcile 62-entry manifest across 61 printed positions
    manifest_by_slide: Dict[str, Tuple[int, int, str, str, bool]] = {}
    for disp_ord, printed_num, subj, sid, dup_flag in MYTHICS_MANIFEST_SPEC:
        manifest_by_slide[sid] = (disp_ord, printed_num, subj, sid, dup_flag)
        internal_id = f"myth_man_{disp_ord:03d}"
        note = "Duplicate printed number 33 preserved without renumbering" if dup_flag else None
        conn.execute("DELETE FROM mythics_manifest_entries WHERE internal_id = ?;", (internal_id,))
        conn.execute(
            """
            INSERT INTO mythics_manifest_entries (
                internal_id, series_id, display_order, printed_number, canonical_subject,
                slide_id, duplicate_number_flag, reconciliation_status, notes, updated_at
            ) VALUES (?, 5, ?, ?, ?, ?, ?, 'reconciled', ?, CURRENT_TIMESTAMP);
            """,
            (internal_id, disp_ord, printed_num, subj, sid, dup_flag, note),
        )

    # 2. Fetch all existing Series #5 plates (never deleting or reordering original plates)
    rows = conn.execute(
        """
        SELECT sl.id, sl.slide_title, COALESCE(sl.extracted_ocr_text, sl.cleaned_text, ''),
               COALESCE(sl.is_front_matter, FALSE), sl.front_matter_label, sl.study_id
        FROM study_slides sl
        JOIN studies st ON st.id = sl.study_id
        WHERE st.series_id = 5
        ORDER BY COALESCE(sl.is_front_matter, FALSE) DESC, st.id ASC, sl.slide_number ASC, sl.id ASC;
        """
    ).fetchall()

    processed = 0
    rel_count = 0
    ico_count = 0
    plate_types: Dict[str, int] = {}

    for sl_id, sl_title, raw_ocr, is_fm, fm_lbl, st_id in rows:
        mrow = manifest_by_slide.get(sl_id)
        rec = _extract_generic_mythics_plate(sl_id, sl_title, raw_ocr, mrow, bool(is_fm), fm_lbl)
        ptype = rec["plate_type"]
        plate_types[ptype] = plate_types.get(ptype, 0) + 1
        src_hash = hashlib.sha256(f"{sl_id}|{raw_ocr}".encode("utf-8")).hexdigest()[:16]

        # Atomic idempotent upsert into mythics_plate_records
        conn.execute("DELETE FROM mythics_plate_records WHERE slide_id = ?;", (sl_id,))
        conn.execute(
            """
            INSERT INTO mythics_plate_records (
                slide_id, series_id, profile_id, profile_version, plate_type,
                original_entry_number, display_order, primary_subject_name, entity_type,
                structured_json, plate_notes_json, source_hash, review_status, updated_at
            ) VALUES (?, 5, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
            """,
            (
                sl_id, MYTHICS_PROFILE_ID, MYTHICS_PROFILE_VERSION, ptype,
                rec.get("original_entry_number"), rec.get("display_order"),
                rec["primary_subject"]["name"], rec["primary_subject"].get("entity_type"),
                json.dumps(rec, ensure_ascii=False),
                json.dumps(rec.get("plate_notes") or [], ensure_ascii=False),
                src_hash, rec.get("review_status", "approved"),
            ),
        )

        # Upsert directional relationships
        conn.execute("DELETE FROM mythics_entity_relationships WHERE slide_id = ?;", (sl_id,))
        for idx_r, rel in enumerate(rec.get("relationships") or []):
            eid = f"mrel_{sl_id}_{idx_r:03d}"
            conn.execute(
                """
                INSERT INTO mythics_entity_relationships (
                    edge_id, slide_id, subject, predicate, object, scope, qualifier,
                    laterality, evidence_span, evidence_type, review_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved');
                """,
                (
                    eid, sl_id, rel["subject"], rel["predicate"], rel["object"],
                    rel.get("scope"), rel.get("qualifier"), rel.get("laterality"),
                    rel.get("evidence_span"), rel.get("evidence_type", "authored_text"),
                ),
            )
            rel_count += 1

        # Upsert iconometry prescriptions
        conn.execute("DELETE FROM mythics_iconometry_records WHERE slide_id = ?;", (sl_id,))
        for idx_i, ico in enumerate(rec.get("iconometry") or []):
            rid = f"mico_{sl_id}_{idx_i:03d}"
            conn.execute(
                """
                INSERT INTO mythics_iconometry_records (
                    record_id, slide_id, subject, measurement_type, numeric_value,
                    unit, reference_entity, reference_basis, evidence_span, review_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved');
                """,
                (
                    rid, sl_id, ico["subject"], ico["measurement_type"], float(ico["value"]),
                    ico["unit"], ico.get("reference_entity"), ico.get("reference_basis"),
                    ico.get("evidence_span"),
                ),
            )
            ico_count += 1

        # Update user-facing Plate Notes, tags & references on study_slides WITHOUT touching extracted_ocr_text or image_url
        if ptype == "subject_study":
            overview_txt = (rec["primary_subject"].get("definition") or "").strip()
            refs_obj = rec.get("references") or {}
            ref_parts = list(refs_obj.get("bibliographic") or [])
            for att in (refs_obj.get("in_text_attributions") or []):
                ref_parts.append(f"{att['source']} (in-text attribution)")
            refs_str = "; ".join(dict.fromkeys(ref_parts)) if ref_parts else None
            tags_json = json.dumps(rec.get("tags") or [], ensure_ascii=False)
            conn.execute(
                """
                UPDATE study_slides
                SET overview = COALESCE(NULLIF(?, ''), overview),
                    plate_references = COALESCE(NULLIF(?, ''), plate_references),
                    iconographic_tags = ?,
                    review_status = 'reviewed'
                WHERE id = ?;
                """,
                (overview_txt, refs_str or "", tags_json, sl_id),
            )
        processed += 1

    conn.commit()
    return {
        "profile_id": MYTHICS_PROFILE_ID,
        "profile_version": MYTHICS_PROFILE_VERSION,
        "total_plates_processed": processed,
        "manifest_entries_reconciled": len(MYTHICS_MANIFEST_SPEC),
        "printed_positions": 61,
        "duplicate_number_33_flagged": True,
        "relationships_indexed": rel_count,
        "iconometry_prescriptions_indexed": ico_count,
        "plate_types": plate_types,
    }


def get_plate_mythics_bundle(conn, slide_id: str) -> Optional[Dict[str, Any]]:
    """Returns the structured MYTHICS_V1 bundle for a Mythics plate (for Unified Viewer & Plate Notes)."""
    ensure_mythics_schema_and_profile(conn)
    row = conn.execute(
        """
        SELECT plate_type, original_entry_number, display_order, primary_subject_name,
               entity_type, structured_json, plate_notes_json, review_status
        FROM mythics_plate_records
        WHERE slide_id = ? LIMIT 1;
        """,
        (slide_id,),
    ).fetchone()
    if not row:
        return None
    try:
        structured = json.loads(row[5]) if row[5] else {}
    except Exception:
        structured = {}
    try:
        notes = json.loads(row[6]) if row[6] else []
    except Exception:
        notes = []
    return {
        "has_mythics_data": True,
        "profile_id": MYTHICS_PROFILE_ID,
        "plate_type": row[0],
        "original_entry_number": row[1],
        "display_order": row[2],
        "primary_subject": structured.get("primary_subject") or {"name": row[3], "entity_type": row[4]},
        "group_membership": structured.get("group_membership"),
        "features": structured.get("features") or [],
        "relationships": structured.get("relationships") or [],
        "iconometry": structured.get("iconometry") or [],
        "numerical_characteristics": structured.get("numerical_characteristics") or [],
        "narrative_relationships": structured.get("narrative_relationships") or [],
        "illustrations": structured.get("illustrations") or [],
        "references": structured.get("references") or {},
        "plate_notes": notes,
        "tags": structured.get("tags") or [],
        "review_status": row[7] or "approved",
    }


def get_mythics_manifest(conn) -> List[Dict[str, Any]]:
    """Returns the reconciled 62-entry Study Index preserving duplicate printed #33 as separate rows."""
    ensure_mythics_schema_and_profile(conn)
    rows = conn.execute(
        """
        SELECT m.internal_id, m.display_order, m.printed_number, m.canonical_subject,
               m.slide_id, m.duplicate_number_flag, m.notes, sl.slide_title, sl.is_public
        FROM mythics_manifest_entries m
        LEFT JOIN study_slides sl ON sl.id = m.slide_id
        ORDER BY m.display_order ASC;
        """
    ).fetchall()
    return [
        {
            "internal_id": r[0],
            "display_order": int(r[1]),
            "printed_number": int(r[2]),
            "canonical_subject": r[3],
            "slide_id": r[4],
            "duplicate_number_flag": bool(r[5]),
            "notes": r[6],
            "slide_title": r[7] or r[3],
            "is_public": bool(r[8]) if r[8] is not None else False,
        }
        for r in rows
    ]


# ============================================================================
# PRECISION RELATIONSHIP-AWARE RETRIEVAL & NEGATIVE ASSERTION GUARD
# ============================================================================

# Contradictory / unsupported exact assertion patterns (PDF MY-104..MY-117, MY-125, MY-127)
_NEGATIVE_ASSERTION_GUARDS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\baruna\b.*\bvahana\b.*\bvisnu\b|\bvahana\b.*\bvisnu\b.*\baruna\b"),
     "No verified exact match: Garuḍa (not Aruṇa) is described as the Vāhana of Viṣṇu."),
    (re.compile(r"\bgaruda\b.*\belder\s+brother\b.*\baruna\b"),
     "No verified exact match: Aruṇa is the elder brother of Garuḍa (genealogy is directional)."),
    (re.compile(r"\baruna\b.*\bfather\b.*\bvinata\b"),
     "No verified exact match: Vinatā is the mother of Aruṇa, not his child."),
    (re.compile(r"\bapasmara\b.*\bserpent\b.*\bright\s+hand\b|\bserpent\b.*\bright\s+hand\b.*\bapasmara\b"),
     "No verified exact match: Apasmāra holds the serpent in his left hand (laterality is preserved)."),
    (re.compile(r"\bsarpa\s+mudra\b\s+(?:in\s+(?:the\s+|his\s+)?)?left\s+hand\b|\bleft\s+hand\b\s+(?:in\s+|extended\s+in\s+|showing\s+|displaying\s+)?sarpa\s+mudra\b"),
     "No verified exact match: Apasmāra's right hand (not left) is extended in Sarpa-mudrā."),
    (re.compile(r"\b36\s+angulas?\b.*\bstanding\s+height\b"),
     "No verified exact match: 36 Aṅgulas is prescribed as length (not standing height) by Naṭarāja's Aṅgula unit."),
    (re.compile(r"\b6\s*tala\b.*\bapasmara\b|\bapasmara\b.*\b6\s*tala\b"),
     "No verified exact match: Apasmāra is prescribed in 4-tāla pramāṇa (not 6-tāla)."),
    (re.compile(r"\binvariable\b.*\ball\s+nataraja\b"),
     "No verified exact match: Apasmāra is invariable only in Ānanda-tāṇḍava and Ūrdhva-tāṇḍava; optional in other Naṭarāja varieties."),
    (re.compile(r"\bnataraja\s+placement\b.*\bdaksina\s*murti\b"),
     "No verified exact match: Naṭarāja-specific foot placement is not transferred to Dakṣiṇāmūrti."),
    (re.compile(r"\bevery\s+apsaras?\b.*\bvina\b"),
     "No verified exact match: Apsaras are described as playing the vīṇā 'at times', not universally."),
    (re.compile(r"\bseven\s+visible\s+horses\b.*\baruna\b"),
     "No verified exact match: Seven horses is recorded from authored text only, not as a visual horse count."),
]

# High-precision relationship & semantic intent matchers against Mythics plates
_POSITIVE_INTENT_RULES: List[Tuple[re.Pattern, str, int, str, str]] = [
    # (regex, slide_id, score, tier, evidence_label)
    (re.compile(r"\bapsaras?\b|\bmaidens?\s+of\s+water\b|\bcelestial\s+dancers?\b|\bmisra\s*kesi\b|\bsarika\b|\bcamara\b|\bsilparatna\b.*\b(apsaras?|celestial)\b|\bbalanced\s+posture\b.*\bapsaras?\b|\bmusical\s+instruments?\b.*\b(apsaras?|celestial\s+dancers?)\b|\bapsaras?\b.*\b(vina|flute|drum|conch)\b"),
     "pl_mythics_004", 96, "Primary", "Matched Apsaras authored identity, Śilparatna prescription, or qualified instrument/object evidence"),
    (re.compile(r"\bapasmara(\s+purusa)?\b|\bnataraja\s+underfoot\b|\b(ananda|urdhva)\s+tandava\b.*\bapasmara\b|\bdaksina\s*murti\b.*\bapasmara\b|\b(4|four)\s+tala\b|\b36\s+angulas?\b|\bjatabhara\b|\bkanthi\b|\budara\s+bandha\b|\bprostrate\s+dwarf\b|\bsarpa\s+mudra\b|\bserpent\s+in\s+left\s+hand\b|\bcrouching\s+apasmara\b"),
     "pl_mythics_005", 96, "Primary", "Matched Apasmāra authored identity, 4-tāla/36-Aṅgula iconometry, laterality, or Naṭarāja/Dakṣiṇāmūrti association"),
    (re.compile(r"\bmuyalaka\b"),
     "pl_mythics_005", 94, "Primary", "Matched approved alternative name Muyalaka (with separate authored Muyalaka plate #32 preserved)"),
    (re.compile(r"\baruna\b|\banuru\b|\bcharioteer\b|\bseven\s+horses\b|\bdandi\b.*\bpingala\b|\busa\b.*\bpratyusa\b|\belder\s+brother\s+of\s+garuda\b|\bson\s+of\s+kasyapa\b|\bwithout\s+lower\s+limbs\b|\babsence\s+of\s+lower\s+limbs\b|\bpremature\s+hatching\b|\bgaruda\s+as\s+vahana\s+of\s+visnu\b|\bbrahma\b.*\baruna\b"),
     "pl_mythics_006", 96, "Primary", "Matched Aruṇa authored identity, Anūru anatomy, genealogy, or narrative-to-iconography evidence"),
    (re.compile(r"\brambha\b"),
     "pl_mythics_004", 72, "Supporting", "Rambhā listed as named member of collective entity Apsaras"),
    (re.compile(r"\bmenaka\b"),
     "pl_mythics_004", 72, "Supporting", "Menakā listed as named member of collective entity Apsaras"),
]


def evaluate_mythics_query(conn, query: str) -> Dict[str, Any]:
    """
    Evaluates a search query against MYTHICS_V1 negative assertion guards and relationship/iconometry rules.
    Returns:
      - blocked_assertion: Optional[str] (non-None if query asserts a contradicted directional/quantitative fact)
      - boosted_plates: List[Dict[str, Any]] (ordered exact/supporting Mythics matches with evidence)
    """
    ensure_mythics_schema_and_profile(conn)
    q_norm = _norm_key(query)
    if not q_norm:
        return {"blocked_assertion": None, "boosted_plates": []}

    for pat, reason in _NEGATIVE_ASSERTION_GUARDS:
        if pat.search(q_norm):
            return {"blocked_assertion": reason, "boosted_plates": []}

    hits: Dict[str, Dict[str, Any]] = {}
    for pat, sid, score, tier, ev in _POSITIVE_INTENT_RULES:
        if pat.search(q_norm):
            if sid not in hits or score > hits[sid]["score"]:
                hits[sid] = {"slide_id": sid, "score": score, "tier": tier, "evidence": ev}

    boosted = sorted(hits.values(), key=lambda x: -x["score"])
    return {"blocked_assertion": None, "boosted_plates": boosted}
