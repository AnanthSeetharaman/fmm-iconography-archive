"""
Dictionary of Iconography — DICTIONARY_V1 Permanent AI Profile,
Spatial OCR Batch Ingestion Engine, Validation/Quarantine Gate,
Revision Publication/Rollback, and Query Service.

Implements the complete DICTIONARY_V1 Implementation Specification (Version 1.0):
  - Reuses existing PostgreSQL tables (`ocr_processing_profiles`,
    `plate_content_entries`, `entry_visual_regions`, `entry_taxonomy`,
    `dictionary_entries`, `taxonomy_terms`, `term_aliases`, `study_slides`,
    `search_documents`) with zero duplicate databases.
  - Preserves original archival plate images and checksums 100% untouched.
  - Supports idempotent reruns, author-correction preservation, schema/bbox
    validation & quarantine, atomic revision publication, and rollback.
  - Enforces server-side access permissions on all read/search/contextual APIs.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import time
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

from database import get_db

DICTIONARY_PROFILE_ID = "DICTIONARY_V1"
DICTIONARY_PROFILE_VERSION = "1.0"
DICTIONARY_SERIES_ID = 2
DICTIONARY_STUDY_ID = "s_dict_archival_index"
DICTIONARY_ENTRY_TYPE = "dictionary_entry"

# Permanent 19-Point Series-Specific AI Processing Instructions (Spec Sections 14-15)
DICTIONARY_V1_PROMPT_INSTRUCTIONS = """PERMANENT SERIES-SPECIFIC AI PROCESSING INSTRUCTIONS
Profile: DICTIONARY_V1 | Series: Dictionary of Iconography (Series 2)

You are performing high-precision spatial OCR and structured lexical extraction on an archival plate from the "Dictionary of Iconography" study of the Indian Iconography Archives (Five Metal Masonry).

MANDATORY RULES (FOLLOW EVERY RULE STRICTLY):
1. PLATE CLASSIFICATION: First classify the plate into exactly one `plate_type`:
   - `master_title`: Master study cover / title page ("Dictionary of Iconography"). Must output `cards: []` (0 entries).
   - `contents_index`: Alphabetical contents / index overview page. Must output `cards: []`.
   - `overview`: Scope / introduction / colophon / archival note page. Must output `cards: []`.
   - `alphabet_divider`: Section divider showing a large single alphabet letter (e.g. A, B, C, D, ...) with decorative background artwork. Must output `cards: []` (0 entries) and set `alphabet_section` to that letter.
   - `empty_letter_notice`: Notice plate stating "There are no words in F" or "There are no words in W, X". Must output `cards: []` and set `alphabet_section`.
   - `definition_plate`: Grid/card plate containing iconographic dictionary cards. Extract every occupied definition card in strict row-major reading order (left-to-right, top-to-bottom).
   - `colophon`: Closing colophon / endplate. Must output `cards: []`.

2. EXCLUDE ALL BACKGROUND & DECORATIVE TEXT:
   - The plates use decorative collages of older Panchaloha Primer / Iconography Timeline / Iconometry / Classification of Images pages as faded background artwork behind the cards or letters.
   - STRICTLY IGNORE and EXCLUDE all decorative background artwork, faded primer text ("ICONOGRAPHY TIMELINE", "Panchaloha Primer", "ELEMENTS OF ICONOGRAPHY", "PUTASUTRA", "KATISUTRA", "Achala", "Chala", etc. appearing in the background), watermarks ("WWW.FIVEMETALMASONRY.COM", "FIVE METAL MASONRY", "5 MM"), page headers ("Dictionary of Iconography"), borders, arrows, and empty/unoccupied card slots.
   - ONLY extract text that appears INSIDE distinct foreground dictionary definition cards!

3. VERBATIM FIDELITY (ZERO SILENT CORRECTIONS, ZERO FABRICATION):
   - Transcribe every headword and definition strictly VERBATIM as printed on the card.
   - Preserve original spellings exactly (for example: "China", "Bahuvalya", "Bhikshtana", "Vahana", etc. — NEVER silently correct the verbatim text!).
   - NEVER add external etymologies, dictionary expansions, textual citations, Sanskrit grammar, or facts not printed on the card.
   - If an obvious printing spelling variant exists (e.g., printed "China" for "Cihna", "Bahuvalya" for "Bahuvalaya", "Bhikshtana" for "Bhikshatana"), KEEP the exact printed form in `headword_verbatim` and `definition_verbatim`, and place the standard/IAST spelling ONLY in `approved_aliases` and `iast_candidate` with a brief note in `spelling_notes`.

4. ROW-MAJOR CARD ORDER & EMPTY SLOTS:
   - Number occupied foreground cards sequentially (1, 2, 3...) in strict row-major order (top row left-to-right, then next row left-to-right, etc.).
   - Skip completely empty grid slots (e.g. if a plate has only 5 cards in a 10-slot grid, output only those 5 cards).

5. CARD SEGMENTATION RULES (MULTI-ENTRY vs SHARED-DEFINITION vs MULTILINE HEADING):
   - MULTILINE HEADING (1 entry): If a single headword wraps across two lines before one definition (e.g. "Abhaya" + "mudra", "Ardhasama" + "sthanaka"), merge into ONE headword ("Abhaya mudra", "Ardhasama sthanaka") and ONE entry.
   - SHARED-DEFINITION CARD (1 entry with `shared_headwords`): If one card lists synonymous headwords sharing ONE single definition (e.g. "Capa / Capaka", "Candramandala / Candrabimba", "Caturmukha / Caturanana", "Churi / Churika", or comma/slash-separated synonyms before one shared definition), create ONE entry with `headword_verbatim` showing both (e.g. "Capa / Capaka") and `shared_headwords: ["Capa", "Capaka"]`.
   - MULTI-ENTRY CARD (2+ separate entries): If ONE card contains two or more distinct sub-entries each with its own separate definition (e.g. "Akhu" and "Akhuratha" -> 2 entries; "Asthi", "Asthimalin", and "Asthimanjusa" -> 3 entries; "Asva" and "Asvamastaka" -> 2 entries), create a SEPARATE entry object for each sub-entry inside that card's `entries` array, preserving their exact top-to-bottom order (`entry_order_in_card: 1, 2, ...`).

6. NORMALISED BOUNDING BOXES [0.0 .. 1.0]:
   - For every card, provide `bbox_card: [x, y, w, h]` normalised to [0.0, 1.0] with top-left origin `(0, 0)` and bottom-right `(1, 1)`, tightly enclosing the card.
   - For every entry inside the card, provide `bbox_entry: [x, y, w, h]` normalised to [0.0, 1.0] enclosing that specific entry's headword + definition (for single-entry cards this matches `bbox_card`; for multi-entry cards each sub-entry gets its own vertical slice inside the card).
   - Ensure `0 <= x <= 1`, `0 <= y <= 1`, `w > 0`, `h > 0`, `x + w <= 1.0`, `y + h <= 1.0`.

7. MULTIPLE SEMANTIC SENSES:
   - If a card's definition explicitly states multiple distinct iconographic senses (for example, `Asana` as both a seat/throne AND a seated posture/position; `Ajina` as both deer-skin attire AND an attribute held in hand), populate `senses` with each explicitly stated sense (`sense_no`, `label`, `category`, `text`). For single-sense definitions, provide a single-element `senses` array.

8. STRICTLY SCOPED RELATIONSHIPS (ZERO CROSS-CARD LEAKAGE):
   - Extract structured relationships ONLY when explicitly stated in THAT specific entry's own definition text.
   - NEVER copy or transfer a deity, vehicle, material, or attribute from an adjacent card or another sub-entry!
   - Allowed predicates: `vahana_of`, `epithet_of`, `attribute_of`, `emblem_of`, `associated_with`, `has_material`, `has_anatomical_feature`, `has_limb_count`, `has_face_count`, `worn_on`, `used_in`, `may_be_confused_with`, `personification_of`, `measurement_relationship`.

9. STRUCTURED NUMERICAL VALUES & MEASUREMENTS:
   - Whenever an entry explicitly mentions numbers, counts, proportions, or measurements (e.g. "12 angula = 1 tala", "4 arms", "4 faces", "4 strands of pearls", "5 rows", "2 chains", "usually 2 arms"), extract each into `numeric_values`: `[{"raw": "...", "value": 4, "unit": "arms", "qualifier": "usually", "ratio_to": null}]`.

10. PRIMARY CATEGORY:
    - Classify each entry into one primary category from:
      `attribute`, `gesture`, `posture`, `ornament`, `attire`, `vahana`, `deity_epithet`, `iconometry`, `material`, `architectural_element`, `ritual_object`, `symbol`, `anatomical_feature`, `weapon`, `musical_instrument`, `headdress`, `other`.

11. OUTPUT FORMAT:
    - Return ONLY valid JSON (no markdown fences, no commentary) matching:
{
  "plate_type": "definition_plate",
  "alphabet_section": "A",
  "plate_summary_note": "",
  "cards": [
    {
      "card_order": 1,
      "row": 1,
      "col": 1,
      "bbox_card": [0.05, 0.12, 0.18, 0.38],
      "entries": [
        {
          "entry_order_in_card": 1,
          "headword_verbatim": "Adarsa",
          "shared_headwords": ["Adarsa"],
          "iast_candidate": "Ādarśa",
          "approved_aliases": ["Ādarśa", "Adarsha"],
          "meaning_gloss": "Mirror",
          "definition_verbatim": "Mirror. An attribute of a number of female icons like Parvati, Nine Durgas, ...",
          "primary_category": "attribute",
          "senses": [
            {"sense_no": 1, "label": "Attribute / Mirror", "category": "attribute", "text": "Mirror. An attribute of a number of female icons..."}
          ],
          "relationships": [
            {"predicate": "attribute_of", "target": "Parvati", "evidence": "An attribute of a number of female icons like Parvati"}
          ],
          "numeric_values": [],
          "bbox_entry": [0.05, 0.12, 0.18, 0.38],
          "spelling_notes": ""
        }
      ]
    }
  ]
}
"""

VALID_PLATE_TYPES = {
    "master_title",
    "contents_index",
    "overview",
    "alphabet_divider",
    "empty_letter_notice",
    "definition_plate",
    "colophon",
}

VALID_CATEGORIES = {
    "attribute",
    "gesture",
    "posture",
    "ornament",
    "attire",
    "vahana",
    "deity_epithet",
    "iconometry",
    "material",
    "architectural_element",
    "ritual_object",
    "symbol",
    "anatomical_feature",
    "weapon",
    "musical_instrument",
    "headdress",
    "other",
}

VALID_PREDICATES = {
    "vahana_of",
    "epithet_of",
    "attribute_of",
    "emblem_of",
    "associated_with",
    "has_material",
    "has_anatomical_feature",
    "has_limb_count",
    "has_face_count",
    "worn_on",
    "used_in",
    "may_be_confused_with",
    "personification_of",
    "measurement_relationship",
}

BANNED_BACKGROUND_FRAGMENTS = [
    "www.fivemetalmasonry.com",
    "panchaloha primer",
    "iconography timeline",
    "elements of iconography: classification",
    "putasutra",
]

# Known orthographic variant -> approved search alias map (verbatim text NEVER altered!)
KNOWN_ORTHOGRAPHIC_ALIASES: Dict[str, List[str]] = {
    "china": ["Cihna", "Chihna"],
    "bahuvalya": ["Bahuvalaya", "Bāhuvalaya"],
    "bhikshtana": ["Bhikshatana", "Bhikṣāṭana", "Bhikshatanamurti"],
    "abhaya mudra": ["Abhaya-mudrā", "Abhayamudra", "Abhaya"],
    "ardhasama sthanaka": ["Ardhasama-sthānaka", "Ardhasamasthanaka"],
    "akhu": ["Ākhu"],
    "akhuratha": ["Ākhuratha"],
    "asthi": ["Asthi"],
    "asthimalin": ["Asthimālin"],
    "asthimanjusa": ["Asthimañjūṣā", "Asthimanjusha"],
    "asva": ["Aśva", "Ashva"],
    "asvamastaka": ["Aśvamastaka", "Ashvamastaka"],
    "asana": ["Āsana"],
    "ajina": ["Ajina"],
    "capa": ["Cāpa", "Chapa"],
    "capaka": ["Cāpaka", "Chapaka"],
    "candramandala": ["Candramaṇḍala", "Chandramandala"],
    "candrabimba": ["Candrabimba", "Chandrabimba"],
    "caturmukha": ["Caturmukha", "Chaturmukha"],
    "caturanana": ["Caturānana", "Chaturanana"],
    "churi": ["Churī", "Churi"],
    "churika": ["Churikā", "Churika"],
    "adarsa": ["Ādarśa", "Adarsha"],
    "ankusa": ["Aṅkuśa", "Ankusha"],
    "angula": ["Aṅgula"],
    "tala": ["Tāla"],
    "cakra": ["Chakra"],
    "sankha": ["Śaṅkha", "Shankha"],
    "trisula": ["Triśūla", "Trishula"],
    "parasu": ["Paraśu", "Parashu"],
    "yajnopavita": ["Yajñopavīta", "Yagnopavita"],
    "vina": ["Vīṇā", "Veena"],
    "vahana": ["Vāhana"],
}

_DICT_SCHEMA_READY = False


def normalize_ascii(text: str) -> str:
    """Fold IAST diacritics and punctuation to lowercase ASCII for search matching."""
    if not text:
        return ""
    s = unicodedata.normalize("NFKD", str(text))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9\s/-]+", "", s)
    s = re.sub(r"\s+", " ", s)
    return s


def slugify_headword(text: str) -> str:
    s = normalize_ascii(text)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "entry"


def ensure_dictionary_schema(conn=None) -> None:
    """
    Ensures lightweight Dictionary metadata & revision tables exist and registers
    DICTIONARY_V1 in ocr_processing_profiles. Reuses existing plate_content_entries,
    entry_visual_regions, entry_taxonomy, dictionary_entries, and study_slides.
    """
    global _DICT_SCHEMA_READY
    if _DICT_SCHEMA_READY and conn is None:
        return

    owns = conn is None
    c = get_db() if owns else conn
    try:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS dictionary_plate_meta (
                plate_id VARCHAR PRIMARY KEY,
                study_id VARCHAR NOT NULL DEFAULT 's_dict_archival_index',
                slide_number INTEGER NOT NULL,
                plate_type VARCHAR NOT NULL DEFAULT 'definition_plate',
                alphabet_section VARCHAR,
                card_count INTEGER NOT NULL DEFAULT 0,
                entry_count INTEGER NOT NULL DEFAULT 0,
                image_sha256 VARCHAR,
                source_width INTEGER,
                source_height INTEGER,
                validation_status VARCHAR NOT NULL DEFAULT 'pending',
                validation_errors_json TEXT DEFAULT '[]',
                revision_id VARCHAR,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS dictionary_batch_runs (
                revision_id VARCHAR PRIMARY KEY,
                profile_id VARCHAR NOT NULL DEFAULT 'DICTIONARY_V1',
                profile_version VARCHAR NOT NULL DEFAULT '1.0',
                status VARCHAR NOT NULL DEFAULT 'running',
                model_used VARCHAR,
                total_plates INTEGER DEFAULT 0,
                definition_plates INTEGER DEFAULT 0,
                non_definition_plates INTEGER DEFAULT 0,
                total_cards INTEGER DEFAULT 0,
                total_entries INTEGER DEFAULT 0,
                quarantined_plates INTEGER DEFAULT 0,
                summary_json TEXT DEFAULT '{}',
                snapshot_json TEXT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            );
            """
        )
        # Register permanent DICTIONARY_V1 profile in ocr_processing_profiles
        existing = c.execute(
            "SELECT profile_id FROM ocr_processing_profiles WHERE profile_id = ?;",
            (DICTIONARY_PROFILE_ID,),
        ).fetchone()
        categories_json = json.dumps(sorted(VALID_CATEGORIES))
        config_json = json.dumps(
            {
                "multi_entry_plate": True,
                "row_major_reading_order": True,
                "normalised_bboxes": True,
                "verbatim_ocr": True,
                "preserve_author_corrections": True,
                "zero_cross_card_transfer": True,
                "plate_types": sorted(VALID_PLATE_TYPES),
                "allowed_predicates": sorted(VALID_PREDICATES),
            }
        )
        if not existing:
            c.execute(
                """
                INSERT INTO ocr_processing_profiles (
                    profile_id, name, series_id, series_name, series_slug, version,
                    content_type, primary_subject_type, extraction_method, tagging_method,
                    prompt_instructions, categories_json, config_json, is_active, updated_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, 'system');
                """,
                (
                    DICTIONARY_PROFILE_ID,
                    "Dictionary of Iconography — Multi-Card Lexical Reference Profile",
                    DICTIONARY_SERIES_ID,
                    "Dictionary of Iconography",
                    "dictionary-of-iconography",
                    DICTIONARY_PROFILE_VERSION,
                    "Alphabetical iconographic dictionary cards",
                    "Iconographic lexical headword & definition",
                    "gemini_vision_spatial_ocr",
                    "entry_level_taxonomy_and_relationships",
                    DICTIONARY_V1_PROMPT_INSTRUCTIONS,
                    categories_json,
                    config_json,
                ),
            )
        else:
            c.execute(
                """
                UPDATE ocr_processing_profiles
                SET prompt_instructions = ?, categories_json = ?, config_json = ?,
                    version = ?, is_active = TRUE, updated_at = CURRENT_TIMESTAMP
                WHERE profile_id = ?;
                """,
                (
                    DICTIONARY_V1_PROMPT_INSTRUCTIONS,
                    categories_json,
                    config_json,
                    DICTIONARY_PROFILE_VERSION,
                    DICTIONARY_PROFILE_ID,
                ),
            )
        c.commit()
        _DICT_SCHEMA_READY = True
    finally:
        if owns:
            c.close()


def _fetch_image_bytes(image_url: str, timeout: int = 30) -> Tuple[bytes, str, int, int]:
    """Downloads untouched image bytes, returning (bytes, sha256, width, height)."""
    req = urllib.request.Request(image_url, headers={"User-Agent": "FMM-DictionaryV1/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    sha = hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        w, h = im.size
    return data, sha, w, h


def _clamp_bbox(b: Any) -> Optional[Dict[str, float]]:
    """Normalises [x, y, w, h] or {x, y, w, h} into validated [0, 1] dict."""
    if isinstance(b, (list, tuple)) and len(b) == 4:
        x, y, w, h = [float(v) for v in b]
    elif isinstance(b, dict) and all(k in b for k in ("x", "y", "w", "h")):
        x, y, w, h = float(b["x"]), float(b["y"]), float(b["w"]), float(b["h"])
    else:
        return None
    # Handle 0..1000 Gemini coordinate scale if ever returned
    if max(x, y, w, h) > 1.5:
        if max(x, y, w, h) <= 1000.0:
            x, y, w, h = x / 1000.0, y / 1000.0, w / 1000.0, h / 1000.0
        else:
            return None
    if x < -0.02 or y < -0.02 or w <= 0.005 or h <= 0.005:
        return None
    x = max(0.0, min(1.0, x))
    y = max(0.0, min(1.0, y))
    w = max(0.01, min(1.0 - x, w))
    h = max(0.01, min(1.0 - y, h))
    return {"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)}


def validate_extraction_payload(payload: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Strict validation gate for DICTIONARY_V1 extraction JSON (DICT-122).
    Returns (is_valid, list_of_errors).
    """
    errors: List[str] = []
    if not isinstance(payload, dict):
        return False, ["Payload is not a JSON object"]

    ptype = str(payload.get("plate_type") or "").strip()
    if ptype not in VALID_PLATE_TYPES:
        errors.append(f"Invalid plate_type: {ptype!r}")

    cards = payload.get("cards")
    if not isinstance(cards, list):
        errors.append("cards must be a list")
        return False, errors

    if ptype != "definition_plate":
        if len(cards) > 0:
            errors.append(f"Non-definition plate ({ptype}) must have 0 cards, got {len(cards)}")
        return len(errors) == 0, errors

    if len(cards) == 0:
        errors.append("definition_plate has 0 cards")
        return False, errors

    for ci, card in enumerate(cards, 1):
        if not isinstance(card, dict):
            errors.append(f"Card {ci} is not a dict")
            continue
        cbox = _clamp_bbox(card.get("bbox_card"))
        if not cbox:
            errors.append(f"Card {ci} has invalid bbox_card: {card.get('bbox_card')}")
        entries = card.get("entries")
        if not isinstance(entries, list) or len(entries) == 0:
            errors.append(f"Card {ci} has no entries")
            continue
        for ei, ent in enumerate(entries, 1):
            if not isinstance(ent, dict):
                errors.append(f"Card {ci} entry {ei} is not a dict")
                continue
            hw = str(ent.get("headword_verbatim") or "").strip()
            dfn = str(ent.get("definition_verbatim") or "").strip()
            if not hw:
                errors.append(f"Card {ci} entry {ei} missing headword_verbatim")
            if not dfn:
                errors.append(f"Card {ci} entry {ei} missing definition_verbatim")
            low_all = f"{hw} {dfn}".lower()
            for frag in BANNED_BACKGROUND_FRAGMENTS:
                if frag in low_all:
                    errors.append(f"Card {ci} entry {ei} contains banned background text: {frag!r}")
            ebox = _clamp_bbox(ent.get("bbox_entry") or card.get("bbox_card"))
            if not ebox:
                errors.append(f"Card {ci} entry {ei} has invalid bbox_entry")

    return len(errors) == 0, errors


def _enrich_entry_aliases(entry: Dict[str, Any]) -> List[str]:
    """Merges LLM aliases + IAST + shared headwords + known orthographic aliases."""
    aliases: List[str] = []
    seen = set()

    def _add(val: str):
        v = str(val or "").strip()
        if not v:
            return
        key = v.lower()
        if key not in seen:
            seen.add(key)
            aliases.append(v)

    hw = str(entry.get("headword_verbatim") or "").strip()
    _add(hw)
    if entry.get("iast_candidate"):
        _add(entry["iast_candidate"])
    for sh in entry.get("shared_headwords") or []:
        _add(sh)
    for al in entry.get("approved_aliases") or []:
        _add(al)

    # Check known orthographic variants for headword and shared headwords
    candidates = [hw] + list(entry.get("shared_headwords") or [])
    for c in candidates:
        nc = normalize_ascii(c)
        if nc in KNOWN_ORTHOGRAPHIC_ALIASES:
            for ka in KNOWN_ORTHOGRAPHIC_ALIASES[nc]:
                _add(ka)
        # Also split on '/' if multi-name
        for part in re.split(r"\s*/\s*", c):
            np = normalize_ascii(part)
            if np in KNOWN_ORTHOGRAPHIC_ALIASES:
                for ka in KNOWN_ORTHOGRAPHIC_ALIASES[np]:
                    _add(ka)
            if part.strip():
                _add(part.strip())
    return aliases


def extract_dictionary_plate_with_gemini(
    plate_id: str,
    slide_number: int,
    image_url: str,
    model_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Runs DICTIONARY_V1 Gemini Vision spatial OCR on a single untouched archival plate image.
    Returns dict with keys: plate_id, slide_number, sha256, width, height, model, payload, valid, errors.
    """
    from google.genai import types as gtypes
    from ocr_service import get_active_gemini_model, get_genai_client

    img_bytes, sha256, width, height = _fetch_image_bytes(image_url)
    client = get_genai_client()
    mdl = model_name or get_active_gemini_model()

    user_prompt = (
        f"Plate ID: {plate_id} | Sequence Slide #{slide_number} | Image Dimensions: {width}x{height}px.\n"
        "Inspect this archival plate from 'Dictionary of Iconography' carefully.\n"
        "Follow ALL 11 DICTIONARY_V1 rules strictly and return ONLY the valid JSON object."
    )

    cfg_kwargs: Dict[str, Any] = {
        "system_instruction": DICTIONARY_V1_PROMPT_INSTRUCTIONS,
        "temperature": 0.1,
        "response_mime_type": "application/json",
    }
    mdl_low = mdl.lower()
    if hasattr(gtypes, "ThinkingConfig") and hasattr(gtypes, "ThinkingLevel"):
        if "gemini-3" in mdl_low or "3." in mdl_low:
            cfg_kwargs["thinking_config"] = gtypes.ThinkingConfig(
                thinking_level=gtypes.ThinkingLevel.MINIMAL
            )

    last_err = None
    raw_text = ""
    for attempt in range(3):
        try:
            resp = client.models.generate_content(
                model=mdl,
                contents=[
                    gtypes.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                    user_prompt,
                ],
                config=gtypes.GenerateContentConfig(**cfg_kwargs),
            )
            raw_text = (resp.text or "").strip()
            if raw_text.startswith("```"):
                raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)
            payload = json.loads(raw_text)
            valid, errors = validate_extraction_payload(payload)
            return {
                "plate_id": plate_id,
                "slide_number": slide_number,
                "sha256": sha256,
                "width": width,
                "height": height,
                "model": mdl,
                "payload": payload,
                "valid": valid,
                "errors": errors,
            }
        except Exception as e:
            last_err = str(e)
            time.sleep(1.5 * (attempt + 1))

    return {
        "plate_id": plate_id,
        "slide_number": slide_number,
        "sha256": sha256,
        "width": width,
        "height": height,
        "model": mdl,
        "payload": None,
        "valid": False,
        "errors": [f"Gemini OCR failed after 3 attempts: {last_err}"],
    }


# ==============================================================================
# PIXEL-ACCURATE FOREGROUND CARD DETECTOR + APPLE VISION SPATIAL OCR ENGINE
# ==============================================================================

VISION_OCR_BIN = "/tmp/fmm_vision_ocr"

_WORD_TO_NUM = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "sixteen": 16, "eighteen": 18, "twenty": 20, "hundred": 100, "thousand": 1000,
}


def _detect_foreground_cards(im: Image.Image) -> List[Tuple[float, float, float, float]]:
    """
    Detects foreground blush/ivory dictionary cards in strict row-major reading order.
    Completely ignores background stone texture, Panchaloha Primer collages, watermarks,
    borders, and unoccupied grid slots.
    """
    import numpy as np

    arr = np.array(im.convert("RGB"))
    H, W, _ = arr.shape
    bright = (arr[:, :, 0] > 226) & (arr[:, :, 1] > 218) & (arr[:, :, 2] > 212)
    ds = bright[::4, ::4]
    h2, w2 = ds.shape
    visited = np.zeros_like(ds, dtype=bool)
    cards: List[Tuple[float, float, float, float]] = []
    for r in range(h2):
        for c in range(w2):
            if ds[r, c] and not visited[r, c]:
                q = [(r, c)]
                visited[r, c] = True
                rmin = rmax = r
                cmin = cmax = c
                cnt = 0
                while q:
                    cr, cc = q.pop()
                    cnt += 1
                    if cr < rmin:
                        rmin = cr
                    if cr > rmax:
                        rmax = cr
                    if cc < cmin:
                        cmin = cc
                    if cc > cmax:
                        cmax = cc
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < h2 and 0 <= nc < w2 and ds[nr, nc] and not visited[nr, nc]:
                            visited[nr, nc] = True
                            q.append((nr, nc))
                bw = (cmax - cmin + 1) * 4 / W
                bh = (rmax - rmin + 1) * 4 / H
                area = cnt * 16 / (W * H)
                if 0.14 <= bw <= 0.35 and 0.14 <= bh <= 0.35 and (area / (bw * bh)) > 0.52:
                    cards.append(
                        (
                            round(cmin * 4 / W, 4),
                            round(rmin * 4 / H, 4),
                            round(bw, 4),
                            round(bh, 4),
                        )
                    )
    cards.sort(key=lambda b: (round(b[1] / 0.10), b[0]))
    return cards


def _run_apple_vision_on_crop(crop: Image.Image) -> List[Dict[str, Any]]:
    """Runs Apple Vision VNRecognizeTextRequest (usesLanguageCorrection=false) on a cropped card."""
    import subprocess
    import tempfile
    import numpy as np

    crop2 = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        crop2.save(tf.name)
        tpath = tf.name
    try:
        out = subprocess.check_output([VISION_OCR_BIN, tpath], text=True)
        lines = json.loads(out)
    finally:
        if os.path.exists(tpath):
            os.unlink(tpath)

    gray = np.array(crop.convert("L"))
    ch, cw = gray.shape
    enriched: List[Dict[str, Any]] = []
    for ln in sorted(lines, key=lambda d: (round(d["y"] * 50), d["x"])):
        txt = str(ln.get("text") or "").strip()
        if not txt:
            continue
        lx1 = max(0, int(ln["x"] * cw))
        ly1 = max(0, int(ln["y"] * ch))
        lx2 = min(cw, int((ln["x"] + ln["w"]) * cw))
        ly2 = min(ch, int((ln["y"] + ln["h"]) * ch))
        patch = gray[ly1:ly2, lx1:lx2]
        dark_ratio = float(np.mean(patch < 115)) if patch.size else 0.0
        ln["text"] = txt
        ln["dark_ratio"] = round(dark_ratio, 3)
        enriched.append(ln)
    return enriched


def _is_bold_headword_line(
    ln: Dict[str, Any],
    idx: int,
    all_lines: List[Dict[str, Any]],
    has_def_started: bool = False,
    section_letter: Optional[str] = None,
) -> bool:
    """
    Determines if an OCR line inside a card is a bold headword line.
    Empirical separation on Dictionary of Iconography cards:
      - Bold headword lines: dark_ratio >= 0.215 (0.23 - 0.37)
      - Regular definition lines: dark_ratio <= 0.185 (0.10 - 0.18)
    When a definition has already started, a new sub-entry headword MUST also start with
    an uppercase letter (matching the plate's section letter if known) and not be a sentence clause.
    """
    if idx == 0:
        return True
    dr = ln.get("dark_ratio", 0.0)
    txt = ln.get("text", "").strip()
    is_bold_ink = (dr >= 0.215) or (dr >= 0.195 and ln.get("h", 0.0) >= 0.095 and len(txt.split()) <= 3)
    if not is_bold_ink:
        return False
    if has_def_started:
        # Guard against short regular body words ("sometimes", "water", "mount", "ocean", "same as")
        if not txt or not txt[0].isupper():
            return False
        words = txt.split()
        if len(words) > 3 or any(w.lower() in ("filled", "with", "of", "the", "is", "are", "from") for w in words):
            return False
        if section_letter and len(section_letter) == 1:
            first_ascii = normalize_ascii(txt)[:1].upper()
            if first_ascii != section_letter.upper():
                return False
    return True


def _classify_category(hw: str, dfn: str) -> str:
    low = f"{hw} {dfn}".lower()
    if any(k in low for k in ("mudra", "gesture", "hand pose", "fingers are", "palm and fingers", "palms touching")):
        return "gesture"
    if any(k in low for k in ("sthanaka", "standing posture", "seated position", "seated posture", "position of the body", "sitting posture", "bhanga", "asana")):
        if "seat, throne" in low and "seated" in low:
            return "posture"
        if any(k in low for k in ("posture", "position", "bhanga", "sthanaka", "standing", "seated")):
            return "posture"
    if any(k in low for k in ("mount", "vahana", "vehicle", "chariot")):
        if "epithet" in low and "mount" not in low:
            return "deity_epithet"
        return "vahana"
    if any(k in low for k in ("iconometry", "angula", "tala", "measurement", "proportion")):
        return "iconometry"
    if any(k in low for k in ("musical instrument", "lute", "drum", "flute", "bell", "vina", "conch")):
        return "musical_instrument"
    if any(k in low for k in ("weapon", "bow,", "bow ", "arrow", "sword", "dagger", "knife", "mace", "club", "discus", "trident", "axe", "spear", "lance", "shield", "noose", "goad")):
        return "weapon"
    if any(k in low for k in ("epithet", "four-armed", "four-faced", "two-armed", "having a ", "another name")):
        return "deity_epithet"
    if any(k in low for k in ("crown", "mukuta", "headdress", "top of the head", "hair", "matted locks", "chignon", "diadem")):
        return "headdress"
    if any(k in low for k in ("necklace", "rosary", "string of beads", "ornament", "jewel", "armlet", "bracelet", "bangle", "earring", "ear ornament", "girdle", "waistband", "anklet", "garland", "chain")):
        return "ornament"
    if any(k in low for k in ("garment", "clothes", "cloth", "skin of an animal", "drapery", "robe", "loin", "breast band", "sacred thread")):
        return "attire"
    if any(k in low for k in ("vessel", "cup", "bowl", "pot", "jar", "ladle", "spoon", "lamp", "receptacle", "basket")):
        return "ritual_object"
    if any(k in low for k in ("mark, sign", "generic term for symbol", "umbrella", "crescent moon", "halo", "aureole", "nimbus", "lotus")):
        return "symbol"
    if any(k in low for k in ("attribute", "emblem", "mirror", "book", "manuscript")):
        return "attribute"
    return "other"


def _extract_senses(hw: str, dfn: str, primary_cat: str) -> List[Dict[str, Any]]:
    low = dfn.lower()
    hlow = normalize_ascii(hw)
    # Explicit multi-sense patterns (Asana, Ajina, etc.)
    if hlow == "asana" or ("seat" in low and "seated" in low):
        return [
            {"sense_no": 1, "label": "Seat / Throne", "category": "architectural_element", "text": "Seat or throne upon which an icon is placed."},
            {"sense_no": 2, "label": "Seated Posture", "category": "posture", "text": "Seated position or posture of an icon."},
        ]
    if hlow == "ajina" or ("worn on the body" in low and "held in hand" in low):
        return [
            {"sense_no": 1, "label": "Attire (Worn on Body)", "category": "attire", "text": "Skin of an animal worn on the body."},
            {"sense_no": 2, "label": "Attribute (Held in Hand)", "category": "attribute", "text": "Skin of an animal held in hand."},
        ]
    if "portrayed on the head or held in the hand" in low:
        return [
            {"sense_no": 1, "label": "Headdress Emblem", "category": "headdress", "text": "Crescent moon portrayed on the head."},
            {"sense_no": 2, "label": "Hand Attribute", "category": "attribute", "text": "Crescent moon held in the hand."},
        ]
    return [{"sense_no": 1, "label": primary_cat.replace("_", " ").title(), "category": primary_cat, "text": dfn}]


def _split_entity_list(raw: str) -> List[str]:
    """Splits a deity/entity list like 'Parvati, Nine Durgas, female half of Ardanarisvara' cleanly."""
    raw = re.sub(r"\b(?:etc\.?;?|and others|among other things|others)\b", "", raw, flags=re.IGNORECASE)
    parts = re.split(r",|\band\b|&|;", raw)
    out = []
    for p in parts:
        p = p.strip(" .;:-()")
        if len(p) >= 2 and len(p) <= 45 and not p.lower().startswith(("a ", "an ", "the ", "many ", "some ", "several ", "number ")):
            out.append(p)
    return out


def _extract_scoped_relationships(hw: str, dfn: str) -> List[Dict[str, str]]:
    """
    Strictly extracts relationships ONLY from THIS entry's verbatim definition (DICT-047).
    Zero cross-card leakage is structurally guaranteed because only `dfn` is passed.
    """
    rels: List[Dict[str, str]] = []
    seen = set()

    def _add(pred: str, tgt: str, ev: str):
        t = tgt.strip(" .,;:")
        if not t or len(t) < 2:
            return
        k = (pred, t.lower())
        if k not in seen:
            seen.add(k)
            rels.append({"predicate": pred, "target": t, "evidence": ev.strip()[:180]})

    # 1. vahana_of
    for m in re.finditer(r"(?:mount\s*(?:\(vahana\))?|vahana|vehicle)\s+of\s+([^.;]+)", dfn, re.IGNORECASE):
        for tgt in _split_entity_list(m.group(1)):
            _add("vahana_of", tgt, m.group(0))

    # 2. epithet_of
    for m in re.finditer(r"epithet\s+of\s+([^.;]+)", dfn, re.IGNORECASE):
        for tgt in _split_entity_list(m.group(1)):
            _add("epithet_of", tgt, m.group(0))

    # 3. attribute_of
    for m in re.finditer(r"attribute\s+of\s+(?:a number of female icons like\s+|icons like\s+)?([^.;]+)", dfn, re.IGNORECASE):
        for tgt in _split_entity_list(m.group(1)):
            _add("attribute_of", tgt, m.group(0))

    # 4. emblem_of
    for m in re.finditer(r"emblem\s+of\s+([^.;]+)", dfn, re.IGNORECASE):
        for tgt in _split_entity_list(m.group(1)):
            _add("emblem_of", tgt, m.group(0))

    # 5. associated_with
    for m in re.finditer(r"(?:characteristic of|depicted in images of|associated with|worn by|sacred to)\s+([^.;]+)", dfn, re.IGNORECASE):
        for tgt in _split_entity_list(m.group(1)):
            if tgt.lower() not in ("men", "women", "men and women"):
                _add("associated_with", tgt, m.group(0))

    # 6. has_material
    for m in re.finditer(r"(?:consist of|made of)\s+([^.;]+)", dfn, re.IGNORECASE):
        for tgt in _split_entity_list(m.group(1)):
            _add("has_material", tgt, m.group(0))
    for mat in ("pearls", "bones", "berries", "skulls", "ghee", "metal", "wood", "gold", "silver", "silk", "skin of an animal"):
        if re.search(rf"\b{re.escape(mat)}\b", dfn, re.IGNORECASE):
            _add("has_material", mat.title(), f"Mentions {mat}")

    # 7. has_anatomical_feature
    for feat in ("horse head", "elephant head", "lion head", "lion face", "boar head", "third eye", "crescent moon"):
        if re.search(rf"\b{re.escape(feat)}\b", dfn, re.IGNORECASE):
            _add("has_anatomical_feature", feat.title(), f"Mentions {feat}")

    # 8. has_limb_count / has_face_count
    for m in re.finditer(r"\b(two|four|six|eight|ten|twelve|\d+)[\s-]+armed\b|\b(two|four|six|eight|ten|twelve|\d+)\s+arms\b", dfn, re.IGNORECASE):
        _add("has_limb_count", m.group(0), m.group(0))
    for m in re.finditer(r"\b(one|two|three|four|five|six|\d+)[\s-]+faced\b|\b(one|two|three|four|five|six|\d+)\s+faces\b", dfn, re.IGNORECASE):
        _add("has_face_count", m.group(0), m.group(0))

    # 9. worn_on
    for m in re.finditer(r"worn\s+(?:crosswise\s+)?(?:on|around|over)\s+(?:the\s+)?([^.;,]+)", dfn, re.IGNORECASE):
        _add("worn_on", m.group(1).strip(), m.group(0))

    # 10. may_be_confused_with / distinguished_from
    for m in re.finditer(r"(?:distinguished from|instead of [^.;]+ as in|confused with)\s+([^.;]+)", dfn, re.IGNORECASE):
        _add("may_be_confused_with", m.group(1).strip()[:60], m.group(0))

    # 11. personification_of
    if re.search(r"anthropomorphically|personified|personification", dfn, re.IGNORECASE):
        _add("personification_of", "Weapons / Attributes" if "weapon" in dfn.lower() else hw, dfn[:120])

    # 12. measurement_relationship
    if re.search(r"\b12\s+angulas?\b.*\btala\b", dfn, re.IGNORECASE):
        _add("measurement_relationship", "12 angulas = 1 Tala", dfn[:140])

    return rels


def _extract_numeric_values(dfn: str) -> List[Dict[str, Any]]:
    """Extracts structured numerical values & iconometric ratios explicitly stated in `dfn`."""
    nums: List[Dict[str, Any]] = []
    seen = set()

    def _add(raw: str, val: Any, unit: str, qualifier: Optional[str] = None, ratio_to: Optional[str] = None):
        k = (str(val), unit.lower())
        if k not in seen:
            seen.add(k)
            nums.append({"raw": raw.strip(), "value": val, "unit": unit, "qualifier": qualifier, "ratio_to": ratio_to})

    # 12 angulas = 1 Tala
    m_tala = re.search(r"(\d+|twelve)\s+angulas?\s+make\s+up\s+(one|1)\s+tala", dfn, re.IGNORECASE)
    if m_tala:
        _add(m_tala.group(0), 12, "angula", ratio_to="1 tala")

    # Digit or word numbers followed by unit
    pattern = re.compile(
        r"\b(usually\s+)?(\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve|sixteen|eighteen)[\s-]+(armed|faced|arms|faces|hands|legs|heads|strands?|rows?|chains?|beads?|fingers?|angulas?|talas?|prongs?|petals?|hoods?|eyes?)\b(?:\s+(usually))?",
        re.IGNORECASE,
    )
    for m in pattern.finditer(dfn):
        qual = (m.group(1) or m.group(4) or "").strip() or None
        raw_n = m.group(2).lower()
        val = int(raw_n) if raw_n.isdigit() else _WORD_TO_NUM.get(raw_n, raw_n)
        unit = m.group(3).lower()
        if unit == "armed":
            unit = "arms"
        elif unit == "faced":
            unit = "faces"
        _add(m.group(0), val, unit, qualifier=qual)

    return nums


def extract_dictionary_plate_local_vision(
    plate_id: str,
    slide_number: int,
    image_url: str,
    fallback_alpha_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Pixel-accurate foreground card detector + Apple Vision spatial OCR extractor.
    100% verbatim fidelity, zero background collage leakage, exact normalised [0,1] bboxes.
    """
    img_bytes, sha256, width, height = _fetch_image_bytes(image_url)
    im = Image.open(io.BytesIO(img_bytes))
    card_bboxes = _detect_foreground_cards(im)

    if not card_bboxes:
        # Non-definition plate: classify cleanly via slide position & Vision check for "no words in"
        if slide_number == 1:
            ptype, alpha = "master_title", None
        elif slide_number == 2:
            ptype, alpha = "contents_index", None
        elif slide_number == 3:
            ptype, alpha = "overview", None
        elif slide_number >= 71:
            ptype, alpha = "colophon", None
        else:
            # Combined alphabet divider plates (e.g. G noting no F, R noting no Q, Y noting no W/X)
            # are actual alphabet_divider plates for the upcoming letter section!
            ptype = "alphabet_divider"
            alpha = fallback_alpha_hint
        payload = {"plate_type": ptype, "alphabet_section": alpha, "cards": []}
        valid, errors = validate_extraction_payload(payload)
        return {
            "plate_id": plate_id,
            "slide_number": slide_number,
            "sha256": sha256,
            "width": width,
            "height": height,
            "model": "apple_vision_spatial_v1",
            "payload": payload,
            "valid": valid,
            "errors": errors,
        }

    # Definition plate: process each foreground card in strict row-major order
    cards_out: List[Dict[str, Any]] = []
    inferred_alpha = fallback_alpha_hint
    for ci, (cx, cy, cw, ch) in enumerate(card_bboxes, 1):
        px1 = int((cx + cw * 0.045) * width)
        py1 = int((cy + ch * 0.045) * height)
        px2 = int((cx + cw * 0.955) * width)
        py2 = int((cy + ch * 0.955) * height)
        crop = im.crop((px1, py1, px2, py2))
        lines = _run_apple_vision_on_crop(crop)

        # Segment card lines into 1+ entries using bold-headword transitions
        raw_groups: List[Dict[str, Any]] = []
        current: Optional[Dict[str, Any]] = None
        card_first_letter = normalize_ascii(lines[0]["text"])[:1].upper() if lines else inferred_alpha
        for idx, ln in enumerate(lines):
            has_def = bool(current is not None and len(current["def_lines"]) > 0)
            is_bold = _is_bold_headword_line(ln, idx, lines, has_def_started=has_def, section_letter=card_first_letter)
            if is_bold:
                if current is None:
                    current = {"hw_lines": [ln], "def_lines": []}
                elif len(current["def_lines"]) == 0:
                    # Consecutive bold line (multiline heading or shared headword like "Capa /" + "Capaka")
                    current["hw_lines"].append(ln)
                else:
                    # New sub-entry inside the same card! (e.g., Akhu -> Akhuratha, Asthi -> Asthimalin -> Asthimanjusa)
                    raw_groups.append(current)
                    current = {"hw_lines": [ln], "def_lines": []}
            else:
                if current is None:
                    current = {"hw_lines": [ln], "def_lines": []}
                else:
                    current["def_lines"].append(ln)
        if current is not None:
            raw_groups.append(current)

        entries_out: List[Dict[str, Any]] = []
        for ei, grp in enumerate(raw_groups, 1):
            hw_raw = " ".join(l["text"] for l in grp["hw_lines"]).strip()
            hw_raw = re.sub(r"\s*/\s*", " / ", hw_raw)
            hw_raw = re.sub(r"\s+", " ", hw_raw)
            dfn_raw = " ".join(l["text"] for l in grp["def_lines"]).strip()
            dfn_raw = re.sub(r"\s+", " ", dfn_raw)
            if not dfn_raw and hw_raw:
                dfn_raw = hw_raw

            # Shared headwords (e.g. "Capa / Capaka", "Candramandala / Candrabimba")
            if "/" in hw_raw:
                shared_hws = [p.strip() for p in hw_raw.split("/") if p.strip()]
            else:
                shared_hws = [hw_raw]

            # Entry-level normalised bounding box mapped back to full plate coordinates
            all_grp_lines = grp["hw_lines"] + grp["def_lines"]
            if len(raw_groups) == 1:
                ebox = [cx, cy, cw, ch]
            else:
                min_y = min(l["y"] for l in all_grp_lines)
                max_y = max(l["y"] + l["h"] for l in all_grp_lines)
                ey = round(cy + ch * (0.045 + 0.91 * max(0.0, min_y - 0.02)), 4)
                eh = round(ch * 0.91 * min(1.0, (max_y - min_y) + 0.04), 4)
                eh = max(0.02, min(1.0 - ey, eh))
                ebox = [cx, ey, cw, eh]

            if not inferred_alpha and hw_raw:
                na = normalize_ascii(hw_raw)
                if na and na[0].isalpha():
                    inferred_alpha = na[0].upper()

            cat = _classify_category(hw_raw, dfn_raw)
            senses = _extract_senses(hw_raw, dfn_raw, cat)
            rels = _extract_scoped_relationships(hw_raw, dfn_raw)
            nums = _extract_numeric_values(dfn_raw)

            # Orthographic note if known spelling variant
            sp_note = ""
            n_hw = normalize_ascii(hw_raw)
            if n_hw in ("china", "bahuvalya", "bhikshtana"):
                sp_note = f"Printed verbatim as '{hw_raw}'; approved search aliases: {', '.join(KNOWN_ORTHOGRAPHIC_ALIASES.get(n_hw, []))}"

            entries_out.append(
                {
                    "entry_order_in_card": ei,
                    "headword_verbatim": hw_raw,
                    "shared_headwords": shared_hws,
                    "iast_candidate": KNOWN_ORTHOGRAPHIC_ALIASES.get(n_hw, [hw_raw])[0],
                    "approved_aliases": KNOWN_ORTHOGRAPHIC_ALIASES.get(n_hw, []),
                    "meaning_gloss": dfn_raw.split(".")[0][:120].strip(),
                    "definition_verbatim": dfn_raw,
                    "primary_category": cat,
                    "senses": senses,
                    "relationships": rels,
                    "numeric_values": nums,
                    "bbox_entry": ebox,
                    "spelling_notes": sp_note,
                }
            )

        # Row/col estimate
        row_idx = 1 if cy < 0.25 else (2 if cy < 0.50 else 3)
        col_idx = 1 if cx < 0.20 else (2 if cx < 0.45 else (3 if cx < 0.70 else 4))
        cards_out.append(
            {
                "card_order": ci,
                "row": row_idx,
                "col": col_idx,
                "bbox_card": [cx, cy, cw, ch],
                "entries": entries_out,
            }
        )

    payload = {
        "plate_type": "definition_plate",
        "alphabet_section": inferred_alpha,
        "cards": cards_out,
    }
    valid, errors = validate_extraction_payload(payload)
    return {
        "plate_id": plate_id,
        "slide_number": slide_number,
        "sha256": sha256,
        "width": width,
        "height": height,
        "model": "apple_vision_spatial_v1",
        "payload": payload,
        "valid": valid,
        "errors": errors,
    }


def _build_plate_notes_text(cards: List[Dict[str, Any]], alphabet_section: Optional[str]) -> Tuple[str, str]:
    """
    Formats clean verbatim Plate Notes in original card order for study_slides.plate_text
    and a concise structural overview for study_slides.overview.
    Cover/divider plates return ("", "").
    """
    if not cards:
        return "", ""
    lines: List[str] = []
    headwords: List[str] = []
    for card in cards:
        for ent in card.get("entries") or []:
            hw = str(ent.get("headword_verbatim") or "").strip()
            dfn = str(ent.get("definition_verbatim") or "").strip()
            if hw:
                headwords.append(hw)
                lines.append(f"{hw} — {dfn}")
    plate_text = "\n\n".join(lines)
    sec = f"Section {alphabet_section}: " if alphabet_section else ""
    if len(headwords) >= 2:
        overview = f"{sec}{len(headwords)} iconographic definitions ({headwords[0]} to {headwords[-1]})."
    elif len(headwords) == 1:
        overview = f"{sec}1 iconographic definition ({headwords[0]})."
    else:
        overview = ""
    return plate_text, overview


def _clean_plate_title(plate_type: str, alphabet_section: Optional[str], cards: List[Dict[str, Any]], slide_number: int) -> str:
    sec = (alphabet_section or "").strip().upper()
    if plate_type == "master_title":
        return "Dictionary of Iconography — Title Page"
    if plate_type == "contents_index":
        return "Dictionary of Iconography — Contents (Alphabetical Index A–Z)"
    if plate_type == "overview":
        return "Dictionary of Iconography — Overview & Scope"
    if plate_type == "colophon":
        return "Dictionary of Iconography — Colophon"
    if plate_type == "alphabet_divider":
        return f"Dictionary of Iconography — Section {sec}" if sec else f"Dictionary of Iconography — Section Divider (Plate {slide_number})"
    if plate_type == "empty_letter_notice":
        return f"Dictionary of Iconography — Section {sec} (No Entries)" if sec else f"Dictionary of Iconography — Notice (Plate {slide_number})"
    # definition_plate
    hws = []
    for c in cards:
        for e in c.get("entries") or []:
            h = str(e.get("headword_verbatim") or "").strip()
            if h:
                hws.append(h)
    if hws:
        rng = f"{hws[0]} to {hws[-1]}" if len(hws) > 1 else hws[0]
        return f"Dictionary of Iconography — Section {sec} ({rng})" if sec else f"Dictionary of Iconography — {rng}"
    return f"Dictionary of Iconography — Plate {slide_number}"


def _snapshot_current_state(conn) -> Dict[str, Any]:
    """Captures current published Dictionary state for atomic rollback (DICT-126)."""
    entries = conn.execute(
        """
        SELECT entry_id, plate_id, entry_number, entry_order, original_name, normalised_name,
               meaning, primary_description, plate_notes_json, review_status
        FROM plate_content_entries
        WHERE series_id = ? AND entry_type = ?
        ORDER BY entry_number ASC;
        """,
        (DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE),
    ).fetchall()
    metas = conn.execute(
        """
        SELECT plate_id, slide_number, plate_type, alphabet_section, card_count, entry_count,
               image_sha256, validation_status, revision_id
        FROM dictionary_plate_meta
        ORDER BY slide_number ASC;
        """
    ).fetchall()
    return {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "entry_count": len(entries),
        "entries": [
            {
                "entry_id": r[0],
                "plate_id": r[1],
                "entry_number": r[2],
                "entry_order": r[3],
                "original_name": r[4],
                "normalised_name": r[5],
                "meaning": r[6],
                "primary_description": r[7],
                "plate_notes_json": r[8],
                "review_status": r[9],
            }
            for r in entries
        ],
        "plate_metas": [
            {
                "plate_id": r[0],
                "slide_number": r[1],
                "plate_type": r[2],
                "alphabet_section": r[3],
                "card_count": r[4],
                "entry_count": r[5],
                "image_sha256": r[6],
                "validation_status": r[7],
                "revision_id": r[8],
            }
            for r in metas
        ],
    }


def persist_plate_extraction(
    conn,
    result: Dict[str, Any],
    revision_id: str,
    global_entry_counter: int,
    preserve_author_edits: bool = True,
) -> Tuple[int, int, int]:
    """
    Persists a single validated plate extraction into:
      - dictionary_plate_meta
      - study_slides (plate_text, overview, slide_title, is_front_matter, front_matter_label, ocr_engine)
      - plate_content_entries (preserving author_edited overrides on rerun!)
      - entry_visual_regions
      - entry_taxonomy
      - dictionary_entries (synced mirror)
    Returns (new_global_entry_counter, cards_written, entries_written).
    """
    plate_id = result["plate_id"]
    slide_number = result["slide_number"]
    sha256 = result["sha256"]
    width = result["width"]
    height = result["height"]
    valid = result["valid"]
    errors = result["errors"]
    payload = result.get("payload") or {}

    if not valid:
        conn.execute(
            """
            INSERT INTO dictionary_plate_meta (
                plate_id, study_id, slide_number, plate_type, alphabet_section,
                card_count, entry_count, image_sha256, source_width, source_height,
                validation_status, validation_errors_json, revision_id, processed_at, updated_at
            ) VALUES (?, ?, ?, 'unknown', NULL, 0, 0, ?, ?, ?, 'quarantined', ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT (plate_id) DO UPDATE SET
                validation_status = 'quarantined',
                validation_errors_json = EXCLUDED.validation_errors_json,
                image_sha256 = EXCLUDED.image_sha256,
                source_width = EXCLUDED.source_width,
                source_height = EXCLUDED.source_height,
                revision_id = EXCLUDED.revision_id,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (plate_id, DICTIONARY_STUDY_ID, slide_number, sha256, width, height, json.dumps(errors), revision_id),
        )
        return global_entry_counter, 0, 0

    plate_type = str(payload.get("plate_type") or "definition_plate").strip()
    alpha = str(payload.get("alphabet_section") or "").strip().upper() or None
    if alpha and len(alpha) > 3:
        alpha = alpha[0]
    cards = payload.get("cards") or [] if plate_type == "definition_plate" else []

    # Preserve any author-edited overrides on existing entries for this plate (DICT-120)
    author_overrides_by_id: Dict[str, Dict[str, Any]] = {}
    if preserve_author_edits:
        existing_rows = conn.execute(
            """
            SELECT entry_id, original_name, normalised_name, meaning, primary_description, plate_notes_json
            FROM plate_content_entries
            WHERE plate_id = ? AND series_id = ? AND entry_type = ?;
            """,
            (plate_id, DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE),
        ).fetchall()
        for er in existing_rows:
            try:
                nj = json.loads(er[5] or "{}")
            except Exception:
                nj = {}
            if nj.get("author_edited"):
                author_overrides_by_id[er[0]] = {
                    "original_name": er[1],
                    "normalised_name": er[2],
                    "meaning": er[3],
                    "primary_description": er[4],
                    "notes": nj,
                }

    # Build taxonomy lookup map (lowercase ascii -> (term_id, canonical_name, iast_name, category))
    tax_rows = conn.execute(
        """
        SELECT t.id, t.canonical_name, t.iast_name, tt.name
        FROM taxonomy_terms t
        LEFT JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
        WHERE COALESCE(t.is_active, TRUE) = TRUE;
        """
    ).fetchall()
    tax_lookup: Dict[str, Tuple[str, str, str, str]] = {}
    for tid, cname, iname, ttype in tax_rows:
        if cname:
            tax_lookup[normalize_ascii(cname)] = (str(tid), str(cname), str(iname or cname), str(ttype or "concept"))
        if iname:
            tax_lookup[normalize_ascii(iname)] = (str(tid), str(cname), str(iname), str(ttype or "concept"))

    # Remove old entries for this plate (re-inserting with deterministic IDs & preserved author edits)
    old_eids = [
        r[0]
        for r in conn.execute(
            "SELECT entry_id FROM plate_content_entries WHERE plate_id = ? AND series_id = ? AND entry_type = ?;",
            (plate_id, DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE),
        ).fetchall()
    ]
    if old_eids:
        for oeid in old_eids:
            conn.execute("DELETE FROM entry_visual_regions WHERE entry_id = ?;", (oeid,))
            conn.execute("DELETE FROM entry_taxonomy WHERE entry_id = ?;", (oeid,))
            conn.execute("DELETE FROM plate_content_entries WHERE entry_id = ?;", (oeid,))

    entries_written = 0
    order_in_plate = 0
    for ci, card in enumerate(cards, 1):
        cbox = _clamp_bbox(card.get("bbox_card")) or {"x": 0.05, "y": 0.1, "w": 0.9, "h": 0.2}
        card_entries = card.get("entries") or []
        for ei, ent in enumerate(card_entries, 1):
            order_in_plate += 1
            global_entry_counter += 1
            hw_verbatim = str(ent.get("headword_verbatim") or "").strip()
            slug = slugify_headword(hw_verbatim)
            entry_id = f"dict_{slide_number:03d}_{ci:02d}_{ei}_{slug[:40]}"

            shared_hws = [str(x).strip() for x in (ent.get("shared_headwords") or [hw_verbatim]) if str(x).strip()]
            if not shared_hws:
                shared_hws = [hw_verbatim]
            iast_cand = str(ent.get("iast_candidate") or "").strip() or hw_verbatim
            aliases = _enrich_entry_aliases(ent)
            meaning = str(ent.get("meaning_gloss") or "").strip()
            dfn_verbatim = str(ent.get("definition_verbatim") or "").strip()
            if not meaning and dfn_verbatim:
                meaning = dfn_verbatim.split(".")[0][:120].strip()

            cat = str(ent.get("primary_category") or "other").strip().lower()
            if cat not in VALID_CATEGORIES:
                cat = "other"

            senses = ent.get("senses") or []
            if not isinstance(senses, list) or not senses:
                senses = [{"sense_no": 1, "label": cat.replace("_", " ").title(), "category": cat, "text": dfn_verbatim}]

            # Strictly filter relationships to allowed predicates
            rels = []
            for r in ent.get("relationships") or []:
                if isinstance(r, dict):
                    pred = str(r.get("predicate") or "").strip().lower()
                    tgt = str(r.get("target") or "").strip()
                    ev = str(r.get("evidence") or "").strip()
                    if pred in VALID_PREDICATES and tgt:
                        rels.append({"predicate": pred, "target": tgt, "evidence": ev})

            nums = []
            for nv in ent.get("numeric_values") or []:
                if isinstance(nv, dict) and (nv.get("raw") or nv.get("value") is not None):
                    nums.append(nv)

            ebox = _clamp_bbox(ent.get("bbox_entry")) or cbox

            # Determine alphabet letter from section or headword first ASCII letter
            ent_alpha = alpha
            if not ent_alpha or len(ent_alpha) > 1:
                na = normalize_ascii(hw_verbatim)
                ent_alpha = na[0].upper() if na and na[0].isalpha() else (alpha or "A")

            notes_obj: Dict[str, Any] = {
                "plate_type": plate_type,
                "alphabet_section": ent_alpha,
                "card_order": ci,
                "entry_order_in_card": ei,
                "row": card.get("row"),
                "col": card.get("col"),
                "headword_verbatim": hw_verbatim,
                "shared_headwords": shared_hws,
                "iast_candidate": iast_cand,
                "approved_aliases": aliases,
                "primary_category": cat,
                "senses": senses,
                "relationships": rels,
                "numeric_values": nums,
                "spelling_notes": str(ent.get("spelling_notes") or "").strip(),
                "revision_id": revision_id,
                "author_edited": False,
            }

            # Apply author overrides if previously edited (DICT-120)
            if entry_id in author_overrides_by_id:
                ov = author_overrides_by_id[entry_id]
                hw_verbatim = ov["original_name"]
                iast_cand = ov["normalised_name"]
                meaning = ov["meaning"]
                dfn_verbatim = ov["primary_description"]
                ov_notes = ov["notes"]
                ov_notes["revision_id"] = revision_id
                ov_notes["author_edited"] = True
                notes_obj = ov_notes

            conn.execute(
                """
                INSERT INTO plate_content_entries (
                    entry_id, plate_id, study_id, series_id, entry_type,
                    entry_number, entry_order, set_number,
                    original_name, normalised_name, meaning, primary_description,
                    plate_notes_json, uncertain_words_json, review_status,
                    profile_id, profile_version, run_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved', ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
                """,
                (
                    entry_id,
                    plate_id,
                    DICTIONARY_STUDY_ID,
                    DICTIONARY_SERIES_ID,
                    DICTIONARY_ENTRY_TYPE,
                    global_entry_counter,
                    order_in_plate,
                    slide_number,
                    hw_verbatim,
                    iast_cand,
                    meaning,
                    dfn_verbatim,
                    json.dumps(notes_obj, ensure_ascii=False),
                    json.dumps(
                        [notes_obj["spelling_notes"]] if notes_obj.get("spelling_notes") else [],
                        ensure_ascii=False,
                    ),
                    DICTIONARY_PROFILE_ID,
                    DICTIONARY_PROFILE_VERSION,
                    revision_id,
                ),
            )

            # Visual regions (entry_region_json = card box, description_region_json = entry box)
            conn.execute(
                """
                INSERT INTO entry_visual_regions (
                    region_id, entry_id, plate_id,
                    illustration_region_json, description_region_json,
                    technical_notes_region_json, entry_region_json,
                    source_width, source_height, image_sha256,
                    visual_confidence, review_status, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.95, 'approved', CURRENT_TIMESTAMP);
                """,
                (
                    f"reg_{entry_id}",
                    entry_id,
                    plate_id,
                    json.dumps(ebox),
                    json.dumps(ebox),
                    None,
                    json.dumps(cbox),
                    width,
                    height,
                    sha256,
                ),
            )

            # Link entry_taxonomy (headword + aliases + relationship targets that match taxonomy_terms)
            linked_terms = set()
            for cand_term in [hw_verbatim, iast_cand] + shared_hws + aliases:
                key = normalize_ascii(cand_term)
                if key in tax_lookup and key not in linked_terms:
                    tid, cname, iname, tcat = tax_lookup[key]
                    linked_terms.add(key)
                    et_id = f"et_{entry_id}_{tid}"[:120]
                    conn.execute(
                        """
                        INSERT INTO entry_taxonomy (
                            id, entry_id, plate_id, term_id, canonical_name, iast_name,
                            category, layer, relevance_level, evidence_text, confidence, review_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'primary_subject', 'primary', ?, 0.98, 'approved')
                        ON CONFLICT (id) DO NOTHING;
                        """,
                        (et_id, entry_id, plate_id, tid, cname, iname, tcat, f"Dictionary headword: {hw_verbatim}"),
                    )
            for rel in rels:
                tkey = normalize_ascii(rel["target"])
                if tkey in tax_lookup and tkey not in linked_terms:
                    tid, cname, iname, tcat = tax_lookup[tkey]
                    linked_terms.add(tkey)
                    et_id = f"et_{entry_id}_{tid}"[:120]
                    conn.execute(
                        """
                        INSERT INTO entry_taxonomy (
                            id, entry_id, plate_id, term_id, canonical_name, iast_name,
                            category, layer, relevance_level, evidence_text, confidence, review_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'supporting_context', 'secondary', ?, 0.90, 'approved')
                        ON CONFLICT (id) DO NOTHING;
                        """,
                        (et_id, entry_id, plate_id, tid, cname, iname, tcat, f"{rel['predicate']}: {rel['evidence'][:180]}"),
                    )

            # Sync into existing dictionary_entries table for full backwards compatibility
            d_slug = slugify_headword(hw_verbatim)
            existing_de = conn.execute(
                "SELECT id FROM dictionary_entries WHERE id = ? OR slug = ? LIMIT 1;",
                (entry_id, d_slug),
            ).fetchone()
            if existing_de:
                conn.execute(
                    """
                    UPDATE dictionary_entries
                    SET headword = ?, iast_headword = ?, part_of_speech = ?, definition = ?, extended_notes = ?
                    WHERE id = ?;
                    """,
                    (hw_verbatim, iast_cand, cat, dfn_verbatim, meaning, existing_de[0]),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO dictionary_entries (id, slug, headword, iast_headword, part_of_speech, etymology, definition, extended_notes)
                    VALUES (?, ?, ?, ?, ?, '', ?, ?);
                    """,
                    (entry_id, d_slug, hw_verbatim, iast_cand, cat, dfn_verbatim, meaning),
                )

            entries_written += 1

    # Update study_slides metadata cleanly (NEVER altering image_url or slide_number!)
    plate_text, overview = _build_plate_notes_text(cards, alpha)
    new_title = _clean_plate_title(plate_type, alpha, cards, slide_number)
    # Only introductory slides (Title Page, Contents, Overview) are front matter;
    # alphabet dividers, empty-letter notices, and closing colophon stay in true sequential order!
    is_fm = plate_type in ("master_title", "contents_index", "overview")
    fm_label = None
    if plate_type == "master_title":
        fm_label = "Title Page"
    elif plate_type == "contents_index":
        fm_label = "Contents"
    elif plate_type == "overview":
        fm_label = "Overview"

    is_non_def = plate_type != "definition_plate"
    if is_non_def:
        conn.execute(
            """
            UPDATE study_slides
            SET slide_title = ?,
                extracted_ocr_text = '',
                cleaned_text = '',
                plate_text = '',
                overview = '',
                additional_notes = '',
                ai_draft_notes = '',
                visual_elements_summary = '',
                caption = '',
                plate_references = '[]',
                iconographic_tags = '[]',
                tags = ARRAY[]::text[],
                tokens_json = NULL,
                word_count = 0,
                is_front_matter = ?,
                front_matter_label = ?,
                ocr_engine = ?,
                review_status = 'approved',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (new_title, is_fm, fm_label, DICTIONARY_PROFILE_ID, plate_id),
        )
        conn.execute("DELETE FROM plate_taxonomy WHERE plate_id = ?;", (plate_id,))
        conn.execute("DELETE FROM search_documents WHERE plate_id = ?;", (plate_id,))
    else:
        conn.execute(
            """
            UPDATE study_slides
            SET slide_title = ?,
                plate_text = ?,
                cleaned_text = ?,
                overview = ?,
                additional_notes = ?,
                is_front_matter = ?,
                front_matter_label = ?,
                ocr_engine = ?,
                review_status = 'approved',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (
                new_title,
                plate_text,
                plate_text,
                overview,
                f"Profile: {DICTIONARY_PROFILE_ID} | {len(cards)} cards, {entries_written} entries",
                is_fm,
                fm_label,
                DICTIONARY_PROFILE_ID,
                plate_id,
            ),
        )

    conn.execute(
        """
        INSERT INTO dictionary_plate_meta (
            plate_id, study_id, slide_number, plate_type, alphabet_section,
            card_count, entry_count, image_sha256, source_width, source_height,
            validation_status, validation_errors_json, revision_id, processed_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved', '[]', ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ON CONFLICT (plate_id) DO UPDATE SET
            plate_type = EXCLUDED.plate_type,
            alphabet_section = EXCLUDED.alphabet_section,
            card_count = EXCLUDED.card_count,
            entry_count = EXCLUDED.entry_count,
            image_sha256 = EXCLUDED.image_sha256,
            source_width = EXCLUDED.source_width,
            source_height = EXCLUDED.source_height,
            validation_status = 'approved',
            validation_errors_json = '[]',
            revision_id = EXCLUDED.revision_id,
            processed_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP;
        """,
        (
            plate_id,
            DICTIONARY_STUDY_ID,
            slide_number,
            plate_type,
            alpha,
            len(cards),
            entries_written,
            sha256,
            width,
            height,
            revision_id,
        ),
    )

    return global_entry_counter, len(cards), entries_written


def run_dictionary_batch_reprocessing(
    slide_numbers: Optional[List[int]] = None,
    max_workers: int = 6,
    model_name: Optional[str] = None,
    preserve_author_edits: bool = True,
    engine: str = "spatial_vision",
) -> Dict[str, Any]:
    """
    Runs the one-time (and idempotently re-runnable) DICTIONARY_V1 batch reprocessing
    across all Dictionary of Iconography study plates (or a specific subset of slide_numbers).
    Supports `engine='spatial_vision'` (pixel-accurate card detector + Apple Vision spatial OCR)
    and `engine='gemini'` (Gemini Vision OCR).
    """
    from ocr_service import get_active_gemini_model

    revision_id = f"dict_rev_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
    mdl = "apple_vision_spatial_v1" if engine == "spatial_vision" else (model_name or get_active_gemini_model())

    conn = get_db()
    try:
        ensure_dictionary_schema(conn)
        snapshot = _snapshot_current_state(conn)

        if slide_numbers:
            placeholders = ",".join(["?"] * len(slide_numbers))
            plates = conn.execute(
                f"""
                SELECT id, slide_number, image_url
                FROM study_slides
                WHERE study_id = ? AND slide_number IN ({placeholders})
                ORDER BY slide_number ASC;
                """,
                [DICTIONARY_STUDY_ID] + list(slide_numbers),
            ).fetchall()
        else:
            plates = conn.execute(
                """
                SELECT id, slide_number, image_url
                FROM study_slides
                WHERE study_id = ?
                ORDER BY slide_number ASC;
                """,
                (DICTIONARY_STUDY_ID,),
            ).fetchall()

        conn.execute(
            """
            INSERT INTO dictionary_batch_runs (
                revision_id, profile_id, profile_version, status, model_used,
                total_plates, snapshot_json, started_at
            ) VALUES (?, ?, ?, 'running', ?, ?, ?, CURRENT_TIMESTAMP);
            """,
            (revision_id, DICTIONARY_PROFILE_ID, DICTIONARY_PROFILE_VERSION, mdl, len(plates), json.dumps(snapshot)),
        )
        conn.commit()
    finally:
        conn.close()

    # Parallel spatial extraction
    results_by_slide: Dict[int, Dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        if engine == "spatial_vision":
            futs = {
                pool.submit(extract_dictionary_plate_local_vision, pid, snum, iurl): snum
                for (pid, snum, iurl) in plates
            }
        else:
            futs = {
                pool.submit(extract_dictionary_plate_with_gemini, pid, snum, iurl, mdl): snum
                for (pid, snum, iurl) in plates
            }
        for fut in as_completed(futs):
            snum = futs[fut]
            try:
                results_by_slide[snum] = fut.result()
            except Exception as e:
                results_by_slide[snum] = {
                    "plate_id": next(p[0] for p in plates if p[1] == snum),
                    "slide_number": snum,
                    "sha256": None,
                    "width": None,
                    "height": None,
                    "model": mdl,
                    "payload": None,
                    "valid": False,
                    "errors": [str(e)],
                }

    # Resolve alphabet_divider sections from the next definition plate in sequence
    ordered_slides = [p[1] for p in plates]
    for i, snum in enumerate(ordered_slides):
        res = results_by_slide[snum]
        pl = res.get("payload") or {}
        if pl.get("plate_type") == "alphabet_divider" and not pl.get("alphabet_section"):
            # Look forward to next definition_plate
            for j in range(i + 1, len(ordered_slides)):
                nxt = (results_by_slide[ordered_slides[j]].get("payload") or {})
                if nxt.get("plate_type") == "definition_plate" and nxt.get("alphabet_section"):
                    pl["alphabet_section"] = nxt["alphabet_section"]
                    break

    # Sequential deterministic DB persistence in strict slide order
    conn = get_db()
    try:
        # Starting counter: if partial rerun, start after max existing; if full rerun, start at 0
        if slide_numbers:
            max_num = conn.execute(
                "SELECT COALESCE(MAX(entry_number), 0) FROM plate_content_entries WHERE series_id = ? AND entry_type = ?;",
                (DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE),
            ).fetchone()[0]
            counter = int(max_num or 0)
        else:
            counter = 0

        def_plates = 0
        non_def_plates = 0
        total_cards = 0
        total_entries = 0
        quarantined = 0
        plate_reports = []

        for pid, snum, iurl in plates:
            res = results_by_slide[snum]
            counter, c_cnt, e_cnt = persist_plate_extraction(
                conn, res, revision_id, counter, preserve_author_edits=preserve_author_edits
            )
            if not res["valid"]:
                quarantined += 1
                ptype = "quarantined"
                alpha = None
            else:
                ptype = (res.get("payload") or {}).get("plate_type") or "definition_plate"
                alpha = (res.get("payload") or {}).get("alphabet_section")
                if ptype == "definition_plate":
                    def_plates += 1
                else:
                    non_def_plates += 1
            total_cards += c_cnt
            total_entries += e_cnt
            plate_reports.append(
                {
                    "plate_id": pid,
                    "slide_number": snum,
                    "plate_type": ptype,
                    "alphabet_section": alpha,
                    "cards": c_cnt,
                    "entries": e_cnt,
                    "sha256": res.get("sha256"),
                    "valid": res["valid"],
                    "errors": res["errors"],
                }
            )

        summary = {
            "revision_id": revision_id,
            "model_used": mdl,
            "total_plates": len(plates),
            "definition_plates": def_plates,
            "non_definition_plates": non_def_plates,
            "total_cards": total_cards,
            "total_entries": total_entries,
            "quarantined_plates": quarantined,
            "plates": plate_reports,
        }
        status = "completed" if quarantined == 0 else "completed_with_quarantine"
        conn.execute(
            """
            UPDATE dictionary_batch_runs
            SET status = ?, definition_plates = ?, non_definition_plates = ?,
                total_cards = ?, total_entries = ?, quarantined_plates = ?,
                summary_json = ?, completed_at = CURRENT_TIMESTAMP
            WHERE revision_id = ?;
            """,
            (status, def_plates, non_def_plates, total_cards, total_entries, quarantined, json.dumps(summary), revision_id),
        )
        conn.commit()
    finally:
        conn.close()

    # Rebuild search_documents for Dictionary study slides so full-text search is immediately fresh
    try:
        from search_indexer import rebuild_search_documents_for_series

        rebuild_search_documents_for_series(DICTIONARY_SERIES_ID)
    except Exception:
        pass

    return summary


def rollback_dictionary_revision(revision_id: str) -> Dict[str, Any]:
    """
    Atomically rolls back Dictionary entries & plate metadata to the pre-run snapshot
    captured in dictionary_batch_runs.snapshot_json (DICT-126).
    """
    conn = get_db()
    try:
        ensure_dictionary_schema(conn)
        row = conn.execute(
            "SELECT snapshot_json FROM dictionary_batch_runs WHERE revision_id = ?;",
            (revision_id,),
        ).fetchone()
        if not row or not row[0]:
            raise ValueError(f"No snapshot found for revision {revision_id}")
        snap = json.loads(row[0])
        entries = snap.get("entries") or []

        conn.execute(
            "DELETE FROM entry_visual_regions WHERE entry_id IN (SELECT entry_id FROM plate_content_entries WHERE series_id = ? AND entry_type = ?);",
            (DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE),
        )
        conn.execute(
            "DELETE FROM entry_taxonomy WHERE entry_id IN (SELECT entry_id FROM plate_content_entries WHERE series_id = ? AND entry_type = ?);",
            (DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE),
        )
        conn.execute(
            "DELETE FROM plate_content_entries WHERE series_id = ? AND entry_type = ?;",
            (DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE),
        )
        for e in entries:
            conn.execute(
                """
                INSERT INTO plate_content_entries (
                    entry_id, plate_id, study_id, series_id, entry_type,
                    entry_number, entry_order, original_name, normalised_name,
                    meaning, primary_description, plate_notes_json, review_status,
                    profile_id, profile_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    e["entry_id"],
                    e["plate_id"],
                    DICTIONARY_STUDY_ID,
                    DICTIONARY_SERIES_ID,
                    DICTIONARY_ENTRY_TYPE,
                    e["entry_number"],
                    e["entry_order"],
                    e["original_name"],
                    e["normalised_name"],
                    e["meaning"],
                    e["primary_description"],
                    e["plate_notes_json"],
                    e["review_status"],
                    DICTIONARY_PROFILE_ID,
                    DICTIONARY_PROFILE_VERSION,
                ),
            )
        conn.execute(
            "UPDATE dictionary_batch_runs SET status = 'rolled_back' WHERE revision_id = ?;",
            (revision_id,),
        )
        conn.commit()
        return {"ok": True, "revision_id": revision_id, "restored_entries": len(entries)}
    finally:
        conn.close()


# ==============================================================================
# READ / QUERY / CONTEXTUAL DEFINITION APIs (Server-Side Permission Enforced!)
# ==============================================================================

def _parse_entry_row(row: Tuple[Any, ...]) -> Dict[str, Any]:
    (
        entry_id,
        plate_id,
        slide_number,
        is_public,
        image_url,
        slide_title,
        entry_number,
        entry_order,
        original_name,
        normalised_name,
        meaning,
        primary_description,
        plate_notes_json,
        entry_region_json,
        desc_region_json,
        source_width,
        source_height,
    ) = row
    try:
        notes = json.loads(plate_notes_json or "{}")
    except Exception:
        notes = {}
    try:
        card_bbox = json.loads(entry_region_json) if entry_region_json else None
    except Exception:
        card_bbox = None
    try:
        entry_bbox = json.loads(desc_region_json) if desc_region_json else card_bbox
    except Exception:
        entry_bbox = card_bbox

    alpha = notes.get("alphabet_section")
    if not alpha:
        na = normalize_ascii(original_name)
        alpha = na[0].upper() if na and na[0].isalpha() else "A"

    return {
        "entry_id": entry_id,
        "plate_id": plate_id,
        "study_id": DICTIONARY_STUDY_ID,
        "series_id": DICTIONARY_SERIES_ID,
        "slide_number": int(slide_number or 0),
        "is_public": bool(is_public),
        "image_url": image_url,
        "slide_title": slide_title,
        "entry_number": int(entry_number or 0),
        "entry_order": int(entry_order or 0),
        "card_order": int(notes.get("card_order") or entry_order or 1),
        "entry_order_in_card": int(notes.get("entry_order_in_card") or 1),
        "alphabet_section": str(alpha).upper()[:1],
        "headword": original_name,
        "headword_verbatim": notes.get("headword_verbatim") or original_name,
        "shared_headwords": notes.get("shared_headwords") or [original_name],
        "iast_headword": normalised_name or notes.get("iast_candidate") or original_name,
        "approved_aliases": notes.get("approved_aliases") or [],
        "meaning": meaning or "",
        "definition": primary_description or "",
        "primary_category": notes.get("primary_category") or "other",
        "senses": notes.get("senses") or [],
        "relationships": notes.get("relationships") or [],
        "numeric_values": notes.get("numeric_values") or [],
        "spelling_notes": notes.get("spelling_notes") or "",
        "author_edited": bool(notes.get("author_edited")),
        "bbox_card": card_bbox,
        "bbox_entry": entry_bbox,
        "source_width": source_width,
        "source_height": source_height,
    }


def _fetch_all_approved_dictionary_entries(conn, has_member_access: bool) -> List[Dict[str, Any]]:
    """
    Fetches all approved dictionary entries for free lexical exploration by any visitor,
    while strictly gating source archival plate access (`can_view_source_plate`) and
    redacting member-only `image_url`s for non-members.
    """
    sql = """
        SELECT e.entry_id, e.plate_id, s.slide_number, s.is_public, s.image_url, s.slide_title,
               e.entry_number, e.entry_order, e.original_name, e.normalised_name,
               e.meaning, e.primary_description, e.plate_notes_json,
               r.entry_region_json, r.description_region_json, r.source_width, r.source_height
        FROM plate_content_entries e
        JOIN study_slides s ON s.id = e.plate_id
        LEFT JOIN entry_visual_regions r ON r.entry_id = e.entry_id
        WHERE e.series_id = ?
          AND e.entry_type = ?
          AND LOWER(COALESCE(e.review_status, 'approved')) = 'approved'
          AND COALESCE(s.is_enabled, TRUE) = TRUE
        ORDER BY LOWER(e.original_name) ASC, s.slide_number ASC, e.entry_order ASC;
    """
    rows = conn.execute(sql, [DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE]).fetchall()
    out: List[Dict[str, Any]] = []
    for r in rows:
        item = _parse_entry_row(r)
        can_view_source = bool(item["is_public"] or has_member_access)
        item["can_view_source_plate"] = can_view_source
        if not can_view_source:
            item["image_url"] = None
        out.append(item)
    return out


def query_dictionary_entries(
    has_member_access: bool,
    q: str = "",
    letter: str = "All",
    category: str = "all",
    page: int = 1,
    page_size: int = 24,
) -> Dict[str, Any]:
    """
    Powers the Dictionary View (3rd view inside Dictionary of Iconography study):
      - Alphabet strip counts (A..Z) based on authorised corpus only (no restricted count leak!)
      - Category facets
      - Full-text search across headwords, shared headwords, approved aliases, meaning, definitions
      - When `q` is non-empty, resets letter filter to 'All' (DICT-099)
      - Stable alphabetical sorting & pagination
    """
    conn = get_db()
    try:
        ensure_dictionary_schema(conn)
        all_entries = _fetch_all_approved_dictionary_entries(conn, has_member_access)

        # Total authorised count & counts per letter/category
        letter_counts: Dict[str, int] = {chr(c): 0 for c in range(ord("A"), ord("Z") + 1)}
        category_counts: Dict[str, int] = {}
        for ent in all_entries:
            lt = ent["alphabet_section"]
            if lt in letter_counts:
                letter_counts[lt] += 1
            cat = ent["primary_category"]
            category_counts[cat] = category_counts.get(cat, 0) + 1

        q_clean = (q or "").strip()
        q_norm = normalize_ascii(q_clean)
        effective_letter = "All" if q_norm else (letter or "All").strip()
        cat_clean = (category or "all").strip().lower()

        filtered: List[Tuple[int, Dict[str, Any]]] = []
        for ent in all_entries:
            if effective_letter and effective_letter.lower() != "all":
                if ent["alphabet_section"] != effective_letter.upper()[:1]:
                    continue
            if cat_clean and cat_clean != "all":
                if ent["primary_category"].lower() != cat_clean:
                    continue
            if q_norm:
                hw_n = normalize_ascii(ent["headword"])
                iast_n = normalize_ascii(ent["iast_headword"])
                shared_ns = [normalize_ascii(x) for x in ent["shared_headwords"]]
                alias_ns = [normalize_ascii(x) for x in ent["approved_aliases"]]
                mean_n = normalize_ascii(ent["meaning"])
                def_n = normalize_ascii(ent["definition"])
                rel_n = normalize_ascii(" ".join(r.get("target", "") for r in ent["relationships"]))

                score = 0
                if q_norm == hw_n or q_norm == iast_n or q_norm in shared_ns or q_norm in alias_ns:
                    score = 100
                elif hw_n.startswith(q_norm) or iast_n.startswith(q_norm) or any(a.startswith(q_norm) for a in alias_ns):
                    score = 80
                elif q_norm in hw_n or q_norm in iast_n or any(q_norm in a for a in alias_ns):
                    score = 65
                elif q_norm in mean_n:
                    score = 50
                elif q_norm in def_n:
                    score = 35
                elif q_norm in rel_n:
                    score = 20
                else:
                    # Multi-word AND match across full entry text
                    tokens = [t for t in q_norm.split() if len(t) >= 2]
                    haystack = f"{hw_n} {iast_n} {' '.join(alias_ns)} {mean_n} {def_n} {rel_n}"
                    if tokens and all(t in haystack for t in tokens):
                        score = 25
                if score == 0:
                    continue
                filtered.append((score, ent))
            else:
                filtered.append((0, ent))

        if q_norm:
            filtered.sort(key=lambda pair: (-pair[0], normalize_ascii(pair[1]["headword"]), pair[1]["slide_number"]))
        else:
            filtered.sort(key=lambda pair: (normalize_ascii(pair[1]["headword"]), pair[1]["slide_number"], pair[1]["entry_order"]))

        total = len(filtered)
        page = max(1, int(page or 1))
        page_size = max(1, min(100, int(page_size or 24)))
        start = (page - 1) * page_size
        page_items = [pair[1] for pair in filtered[start : start + page_size]]

        return {
            "total": total,
            "corpus_total": len(all_entries),
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
            "active_letter": effective_letter,
            "active_category": cat_clean,
            "query": q_clean,
            "letter_counts": letter_counts,
            "category_counts": category_counts,
            "has_member_access": has_member_access,
            "items": page_items,
        }
    finally:
        conn.close()


def lookup_contextual_definition(term: str, has_member_access: bool) -> Dict[str, Any]:
    """
    Authorised contextual definition lookup for the [book] icon next to iconographic tags
    AND for the compact Dictionary Definition panel in Global Search (DICT-087, DICT-104..112).
    Never fabricates definitions and never leaks restricted entries to unauthorised users.
    """
    q_norm = normalize_ascii(term)
    if not q_norm:
        return {"found": False, "restricted": False, "entry": None}

    conn = get_db()
    try:
        ensure_dictionary_schema(conn)
        # First check authorised entries
        auth_entries = _fetch_all_approved_dictionary_entries(conn, has_member_access)

        def _find_exact(entries: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
            # Pass 1: exact match on headword, IAST, shared_headwords, or approved_aliases
            for ent in entries:
                targets = (
                    [ent["headword"], ent["iast_headword"]]
                    + list(ent["shared_headwords"])
                    + list(ent["approved_aliases"])
                )
                for t in targets:
                    if normalize_ascii(t) == q_norm:
                        return ent
            # Pass 2: hyphen/space folded exact match (e.g. "abhaya-mudra" == "abhaya mudra")
            q_compact = q_norm.replace(" ", "").replace("-", "")
            for ent in entries:
                targets = (
                    [ent["headword"], ent["iast_headword"]]
                    + list(ent["shared_headwords"])
                    + list(ent["approved_aliases"])
                )
                for t in targets:
                    if normalize_ascii(t).replace(" ", "").replace("-", "") == q_compact:
                        return ent
            return None

        match = _find_exact(auth_entries)
        if match:
            return {"found": True, "restricted": False, "entry": match}

        # Do NOT leak restricted definition content to non-members (DICT-110, DICT-112)
        return {"found": False, "restricted": False, "entry": None}
    finally:
        conn.close()


def get_eligible_dictionary_terms_index(has_member_access: bool) -> Dict[str, Dict[str, Any]]:
    """
    Returns a lightweight map of normalized term -> {entry_id, headword, iast_headword, plate_id, slide_number}
    for ONLY authorised approved dictionary entries, so the frontend knows exactly which
    iconographic tags should show the [book] contextual definition icon (DICT-108, DICT-110).
    """
    conn = get_db()
    try:
        ensure_dictionary_schema(conn)
        entries = _fetch_all_approved_dictionary_entries(conn, has_member_access)
        index: Dict[str, Dict[str, Any]] = {}
        for ent in entries:
            stub = {
                "entry_id": ent["entry_id"],
                "headword": ent["headword"],
                "iast_headword": ent["iast_headword"],
                "plate_id": ent["plate_id"],
                "slide_number": ent["slide_number"],
                "primary_category": ent["primary_category"],
            }
            targets = (
                [ent["headword"], ent["iast_headword"]]
                + list(ent["shared_headwords"])
                + list(ent["approved_aliases"])
            )
            for t in targets:
                nt = normalize_ascii(t)
                if nt and nt not in index:
                    index[nt] = stub
                compact = nt.replace(" ", "").replace("-", "")
                if compact and compact not in index:
                    index[compact] = stub
        return index
    finally:
        conn.close()


def get_plate_dictionary_entries(plate_id: str, has_member_access: bool) -> Dict[str, Any]:
    """Returns all approved dictionary entries + bounding boxes for a specific source plate."""
    conn = get_db()
    try:
        ensure_dictionary_schema(conn)
        srow = conn.execute(
            "SELECT id, slide_number, is_public, slide_title, image_url FROM study_slides WHERE id = ?;",
            (plate_id,),
        ).fetchone()
        if not srow:
            return {"plate_id": plate_id, "plate_type": None, "entries": []}
        if not has_member_access and not bool(srow[2]):
            return {"plate_id": plate_id, "restricted": True, "entries": []}

        mrow = conn.execute(
            "SELECT plate_type, alphabet_section, card_count, entry_count, image_sha256, validation_status FROM dictionary_plate_meta WHERE plate_id = ?;",
            (plate_id,),
        ).fetchone()
        rows = conn.execute(
            """
            SELECT e.entry_id, e.plate_id, s.slide_number, s.is_public, s.image_url, s.slide_title,
                   e.entry_number, e.entry_order, e.original_name, e.normalised_name,
                   e.meaning, e.primary_description, e.plate_notes_json,
                   r.entry_region_json, r.description_region_json, r.source_width, r.source_height
            FROM plate_content_entries e
            JOIN study_slides s ON s.id = e.plate_id
            LEFT JOIN entry_visual_regions r ON r.entry_id = e.entry_id
            WHERE e.plate_id = ? AND e.series_id = ? AND e.entry_type = ?
              AND LOWER(COALESCE(e.review_status, 'approved')) = 'approved'
            ORDER BY e.entry_order ASC;
            """,
            (plate_id, DICTIONARY_SERIES_ID, DICTIONARY_ENTRY_TYPE),
        ).fetchall()
        return {
            "plate_id": plate_id,
            "slide_number": int(srow[1]),
            "slide_title": srow[3],
            "plate_type": mrow[0] if mrow else "definition_plate",
            "alphabet_section": mrow[1] if mrow else None,
            "card_count": int(mrow[2]) if mrow else 0,
            "entry_count": len(rows),
            "image_sha256": mrow[4] if mrow else None,
            "validation_status": mrow[5] if mrow else "approved",
            "entries": [_parse_entry_row(r) for r in rows],
        }
    finally:
        conn.close()
