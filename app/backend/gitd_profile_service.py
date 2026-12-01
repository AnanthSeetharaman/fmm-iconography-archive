import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from config import LLM_MODEL
from database import get_db
from embedding_service import strip_diacritics, text_to_dense_vector

GITD_PROFILE_ID = "GITD_V1"
GITD_SERIES_ID = 9
GITD_SERIES_NAME = "God is in the Details"
GITD_SERIES_SLUG = "god-is-in-the-details"

# Section 5: 21-category iconographic categorisation framework
GITD_CATEGORIES: List[Dict[str, str]] = [
    {"name": "Divine Form", "scope": "Identity and manifestation of the represented divinity"},
    {"name": "Countenance", "scope": "Facial shape, expression, eyes, eyebrows, nose and smile"},
    {"name": "Form & Composition", "scope": "Overall sculptural form, composition and visual balance"},
    {"name": "Anatomy", "scope": "Modelling of anatomical features and bodily characteristics"},
    {"name": "Asana & Sthana", "scope": "Seated, standing and dancing postures"},
    {"name": "Mudra & Hasta", "scope": "Hand gestures and positions"},
    {"name": "Ayudha & Attributes", "scope": "Weapons, instruments and other held objects"},
    {"name": "Headgear", "scope": "Crowns, makutas and related head ornaments"},
    {"name": "Hairstyle", "scope": "Hair arrangement, braids and other coiffures"},
    {"name": "Abharana", "scope": "All forms of ornamentation"},
    {"name": "Attire", "scope": "Garments, drapery, folds, pleats and tassels"},
    {"name": "Iconometry & Proportions", "scope": "Measurements and prescribed proportional systems"},
    {"name": "Pitha & Base", "scope": "Pedestals, bases and supporting elements"},
    {"name": "Vahana", "scope": "Mounts and associated creatures"},
    {"name": "Associated Figures", "scope": "Attendants, accompanying divinities and subsidiary figures"},
    {"name": "Decorative Motifs", "scope": "Floral, foliate, geometric and other ornamental motifs"},
    {"name": "Sculptural Modelling", "scope": "Articulation, modelling and treatment of sculptural features"},
    {"name": "Craftsmanship & Detailing", "scope": "Incision, ribbing, banding, layering and surface detailing"},
    {"name": "Material & Technique", "scope": "Material composition and manufacturing techniques"},
    {"name": "Period & Style", "scope": "Chronological and stylistic observations"},
    {"name": "Location & Collection", "scope": "Museum, temple and collection information"},
]

# Section 16: Permanent Series-Specific AI Processing Instructions for GITD V1.0
GITD_V1_PROMPT_INSTRUCTIONS = """SERIES-SPECIFIC AI PROCESSING INSTRUCTIONS
Profile: GITD — God is in the Details (GITD_V1)

Role and objective:
You are assisting in the processing, classification and indexing of annotated sculptural studies belonging to the God is in the Details series of Five Metal Masonry Archives.
Your primary objective is accurate search and retrieval of iconographic and sculptural information across the entire Indian Iconography Archives.
The original archival plate is the authoritative record of the author's observations.

1. Understand the plate structure:
- Identify the series title, object identification block (typically top-left), main sculpture photograph, enlarged detail photographs, individual annotation blocks, annotation connectors and source information.
- Distinguish meaningful content from logos, watermarks and decorative design elements (e.g., FIVE METAL MASONRY, 5MM.5MM.5MM.5MM, corner motifs).
- Do not index branding or decorative elements as iconographic subject matter.

2. Extract object metadata:
- Identify and extract: Sculpture name or divine form; Period, century, date or dynasty (ONLY where explicitly stated); Current location, museum, temple or collection; Additional object identification details where available.
- Preserve the original wording and separately provide normalised searchable values.
- STRICT RULE: Do NOT infer dynasty (e.g., do NOT assign "Chola" merely because a sculpture is dated to the 10th/11th century unless "Chola" is explicitly written on the plate), provenance, accession number, dimensions, material composition or other object metadata without explicit supporting evidence on the plate. Store missing fields as null.
- Treat current location and original provenance as separate attributes.

3. Perform spatial OCR:
- Extract every annotation as an independent semantic text block.
- Preserve the original wording, spelling, punctuation and technical terminology in `original_text`.
- Reconstruct wrapped lines belonging to the same annotation.
- Do NOT combine unrelated annotations merely because they are spatially adjacent.
- Where text is uncertain or illegible, populate `uncertain_words` for review. Do not invent missing words.
- Record normalised `[x, y, width, height]` (0.0 to 1.0) bounding boxes for `text_bounding_box` and `feature_bounding_box` ONLY when visually clear and confident; otherwise set to null. Incorrect visual highlighting is worse than null.

4. Identify iconographic features & multi-concept classification:
- Examine each annotation independently and identify ALL distinct iconographic concepts materially discussed within it (e.g. "Dola-hasta: Graceful downward fall of the hand, with softly curved fingers and clearly modelled anguliyakas" yields Dola-hasta [Mudra & Hasta, Tier 2], Curved fingers [Anatomy, Tier 3], and Anguliyaka [Abharana, Tier 3]).
- Assign each annotation and extracted feature to the 21 GITD categories (Divine Form, Countenance, Form & Composition, Anatomy, Asana & Sthana, Mudra & Hasta, Ayudha & Attributes, Headgear, Hairstyle, Abharana, Attire, Iconometry & Proportions, Pitha & Base, Vahana, Associated Figures, Decorative Motifs, Sculptural Modelling, Craftsmanship & Detailing, Material & Technique, Period & Style, Location & Collection). Omit unsupported categories.

5. Controlled taxonomy tags, normalisation & 4-tier relevance role:
- Reuse existing master taxonomy `term_id` wherever appropriate; keep author's wording in transcription while normalising terminology and IAST/English/singular/plural aliases separately for search.
- Do NOT merge distinct concepts (e.g. keep Anklets distinct from Padasara; keep Dola-hasta distinct).
- Do NOT tag everything merely visible in the sculpture (never invent Navatala, Ashtatala, Lost-wax casting, Abhaya-hasta, Varada-hasta, Makara-kundala, or Agamic prescriptions without explicit plate text evidence).
- Assign contextual relevance roles:
  * Tier 1 ("Primary"): Central sculpture / divine form identity of the plate.
  * Tier 2 ("Material"): Materially studied iconographic/sculptural features receiving explicit, substantive annotations.
  * Tier 3 ("Supporting"): Specific motifs/elements mentioned within a broader annotation or descriptive observation (e.g. Purimam motif, Floral motifs, Anguliyaka within Dola-hasta, Curved fingers, Elongated ear lobes, Gentle smile).

6. Generate categorised Plate Notes:
- Produce a concise, categorised summary of the author's annotations organised under clean headings (e.g. Countenance, Headgear, Hairstyle, Anatomy & Form, Asana & Sthana, Mudra & Hasta, Ayudha & Attributes, Ornamentation, Attire, Associated Figures, Framing & Prabhavali).
- Omit any category heading that has no observations on this plate.
- Do NOT add mythology, religious symbolism, historical commentary, stylistic attributions, or textual references not present on the plate.
- Keep original spatial OCR transcription completely separate from Plate Notes.
"""


# Master vocabulary additions & alias reconciliations for GITD (Sections 8 & 9)
# Format: (term_id, type_id, parent_id, canonical_name, iast_name, slug, aliases[(alias, alias_type)])
_GITD_VOCAB_RECONCILIATION: List[Tuple[str, int, Optional[str], str, str, str, List[Tuple[str, str]]]] = [
    # Subcategory parent nodes under Abharana (Section 8 table)
    ("t_neck_ornaments", 12, "t_abharana_group", "Neck Ornaments", "Kaṇṭha-bhūṣaṇa", "neck-ornaments",
     [("Neck ornament", "spelling_variant"), ("Necklace", "english_equivalent"), ("Necklaces", "english_equivalent")]),
    ("t_wrist_ornaments", 12, "t_abharana_group", "Wrist Ornaments", "Maṇibandha-bhūṣaṇa", "wrist-ornaments",
     [("Wrist ornament", "spelling_variant"), ("Bangles", "english_equivalent"), ("Bangle", "english_equivalent"), ("Bracelet", "english_equivalent")]),
    ("t_finger_ornaments", 12, "t_abharana_group", "Finger Ornaments", "Aṅgulī-bhūṣaṇa", "finger-ornaments",
     [("Finger ornament", "spelling_variant"), ("Finger ring", "english_equivalent"), ("Finger rings", "english_equivalent")]),
    ("t_waist_ornaments", 12, "t_abharana_group", "Waist Ornaments", "Kaṭi-bhūṣaṇa", "waist-ornaments",
     [("Waist ornament", "spelling_variant"), ("Waistband", "english_equivalent"), ("Waist girdle", "english_equivalent")]),

    # Divinities & Specific Sculptural Forms in GITD
    ("t_sivakami", 1, "t_divine_forms_group", "Śivakāmī", "Śivakāmī", "sivakami",
     [("Sivakami", "transliteration"), ("Shivakami", "spelling_variant"), ("Śivakāmasundarī", "related"), ("Sivakamasundari", "related")]),
    ("t_parvati", 1, "t_divine_forms_group", "Pārvatī", "Pārvatī", "parvati",
     [("Parvati", "transliteration"), ("Umā", "synonym"), ("Uma", "synonym")]),
    ("t_mahesvari", 1, "t_divine_forms_group", "Māheśvarī", "Māheśvarī", "mahesvari",
     [("Mahesvari", "transliteration"), ("Maheshwari", "spelling_variant"), ("Māheśvarī (Saptamātṛkā)", "related")]),
    ("t_kalyanasundaramurti", 2, "t_divine_forms_group", "Kalyāṇasundaramūrti", "Kalyāṇasundaramūrti", "kalyanasundaramurti",
     [("Kalyanasundara Murti", "spelling_variant"), ("Kalyanasundaramurti", "transliteration"),
      ("Kalyāṇasundara-mūrti", "spelling_variant"), ("Divine wedding of Shiva and Parvati", "english_equivalent"),
      ("Kanyādāna", "related"), ("Kanyadanam", "related")]),

    # Section 8 & 9 Technical Terms & Reconciled Existing Terms
    ("t_hara", 12, "t_neck_ornaments", "Hāra", "Hāra", "hara",
     [("Hara", "transliteration"), ("Haras", "spelling_variant"), ("Hāras", "spelling_variant"),
      ("Necklace", "english_equivalent"), ("Necklaces", "english_equivalent"), ("Layered haras", "related")]),
    ("t_keyura", 12, "t_arm_ornaments", "Keyūra", "Keyūra", "keyura",
     [("Keyura", "transliteration"), ("Keyuras", "spelling_variant"), ("Keyūras", "spelling_variant"),
      ("Armlet", "english_equivalent"), ("Armlets", "english_equivalent"), ("Upper-arm ornament", "english_equivalent"), ("Arm ornament", "english_equivalent")]),
    ("t_cur_valaya", 12, "t_wrist_ornaments", "Valaya", "Valaya", "valaya",
     [("Valayas", "spelling_variant"), ("Wrist ornament", "english_equivalent"), ("Wrist ornaments", "english_equivalent"), ("Bangle", "english_equivalent"), ("Bangles", "english_equivalent")]),
    ("t_cur_anguliyaka", 12, "t_finger_ornaments", "Aṅgulīyaka", "Aṅgulīyaka", "anguliyaka",
     [("Anguliyaka", "transliteration"), ("Anguliyakas", "spelling_variant"), ("Aṅgulīyakas", "spelling_variant"),
      ("Finger ring", "english_equivalent"), ("Finger rings", "english_equivalent")]),
    ("t_cur_katibandha", 12, "t_waist_ornaments", "Kaṭi-bandha", "Kaṭi-bandha", "kati-bandha",
     [("Kati-bandha", "transliteration"), ("Kati Bandha", "spelling_variant"), ("Katibandha", "spelling_variant"),
      ("Kaṭibandha", "spelling_variant"), ("Waistband", "english_equivalent"), ("Waist ornament", "english_equivalent")]),
    ("t_cur_padasara", 12, "t_leg_ornaments", "Pādasara", "Pādasara", "padasara",
     [("Padasara", "transliteration"), ("Padasaras", "spelling_variant"), ("Pādasaras", "spelling_variant"),
      ("Pada Sara", "spelling_variant"), ("Pada-sara", "spelling_variant"), ("Foot ornament", "english_equivalent")]),
    ("t_leg_ornaments", 12, "t_abharana_group", "Anklets & Leg Ornaments", "Pāda-bhūṣaṇa", "leg-ornaments",
     [("Anklets", "english_equivalent"), ("Anklet", "english_equivalent"), ("Leg ornaments", "english_equivalent"), ("Leg & foot ornaments", "english_equivalent")]),
    ("t_headgear_group", 14, None, "Headgear & Hairstyle", "Makuṭa & Keśa", "headgear-hairstyle",
     [("Headgear", "english_equivalent"), ("Crown", "english_equivalent"), ("Crowns", "english_equivalent"), ("Hairstyle", "english_equivalent")]),
    ("t_cur_karanda_makuta", 14, "t_headgear_group", "Karaṇḍa-makuṭa", "Karaṇḍa-makuṭa", "karanda-makuta",
     [("Karanda-makuta", "transliteration"), ("Karanda Makuta", "spelling_variant"), ("Karandamakuta", "spelling_variant"), ("Karaṇḍamakuṭa", "spelling_variant")]),
    ("t_dola_hasta", 10, "t_mudra_group", "Dolā-hasta", "Dolā-hasta", "dola-hasta",
     [("Dola-hasta", "transliteration"), ("Dola Hasta", "spelling_variant"), ("Dolahasta", "spelling_variant"), ("Dolāhasta", "spelling_variant")]),
    ("t_ahuya_varada", 10, "t_mudra_group", "Āhūya-varada", "Āhūya-varada", "ahuya-varada",
     [("Ahuya-varada", "transliteration"), ("Ahuya Varada", "spelling_variant"), ("Ahuyavarada", "spelling_variant")]),
    ("t_purimam", 17, "t_decorative_motifs", "Purimam", "Purimam", "purimam",
     [("Purimam motif", "spelling_variant"), ("Central purimam motif", "related")]),
    ("t_decorative_motifs", 17, None, "Decorative Motifs", "Alaṅkāra", "decorative-motifs",
     [("Decorative motif", "spelling_variant"), ("Ornamental motifs", "english_equivalent")]),
    ("t_floral_motifs", 17, "t_decorative_motifs", "Floral Motifs", "Puṣpa-latā", "floral-motifs",
     [("Floral motif", "spelling_variant"), ("Leaf motifs", "related"), ("Floral/leaf motifs", "spelling_variant"),
      ("Floral and leaf motifs", "spelling_variant"), ("Floral & geometric motifs", "related")]),
    ("t_tasselled_pleat", 13, "t_attire_group", "Tasselled Pleat", "Tasselled Pleat", "tasselled-pleat",
     [("Tasselled pleats", "spelling_variant"), ("Patterned tasselled pleat", "related"), ("Garment folds", "related")]),
    ("t_elongated_ear_lobes", 3, "t_anatomy_group", "Elongated Ear Lobes", "ralambakarṇapāśa", "elongated-ear-lobes",
     [("Elongated earlobes", "spelling_variant"), ("Ear lobes", "english_equivalent")]),
    ("t_countenance", 3, "t_anatomy_group", "Countenance", "Mukhalakṣaṇa", "countenance",
     [("Facial modelling", "english_equivalent"), ("Oval face", "related"), ("Serene oval face", "related"),
      ("Gentle smile", "related"), ("Arched brows", "related"), ("Elongated eyes", "related"), ("Almond-shaped eyes", "related")]),
    ("t_trinetra", 3, "t_anatomy_group", "Trinetra (Third Eye)", "Trinetra", "trinetra",
     [("Trinetra", "transliteration"), ("Third eye", "english_equivalent")]),
    ("t_sculptural_craftsmanship", 18, None, "Sculptural Craftsmanship", "Śilpa-kauśala", "sculptural-craftsmanship",
     [("Craftsmanship", "english_equivalent"), ("Bronze sculpture", "related"), ("Bronze sculptures", "related"),
      ("Bronzes", "related"), ("Ribbed banding", "related"), ("Incised detailing", "related"), ("Anatomical modelling", "related")]),

    # Kundala subtypes appearing in existing GITD plates (gid_2, gid_4, gid_5)
    ("t_karna_kundala", 12, "t_ear_ornaments", "Karṇa-kuṇḍala", "Karṇa-kuṇḍala", "karna-kundala",
     [("Karna kundala", "transliteration"), ("Karna-kundala", "transliteration"), ("Karnakundala", "spelling_variant")]),
    ("t_anjali_kundala", 12, "t_ear_ornaments", "Añjali-kuṇḍala", "Añjali-kuṇḍala", "anjali-kundala",
     [("Anjali-kundala", "transliteration"), ("Anjali kundala", "transliteration"), ("Half-human in anjali-kundala", "related")]),
    ("t_kurma_kundala", 12, "t_ear_ornaments", "Kūrma-kuṇḍala", "Kūrma-kuṇḍala", "kurma-kundala",
     [("Kurma kundala", "transliteration"), ("Kurma-kundala", "transliteration"), ("Kurma (tortoise) kundala", "english_equivalent"), ("Tortoise earring", "english_equivalent")]),
    ("t_cur_pretakundala", 12, "t_ear_ornaments", "Preta-kuṇḍala", "Preta-kuṇḍala", "preta-kundala",
     [("Preta kundala", "transliteration"), ("Preta-kundala", "transliteration"), ("Pretakundala", "spelling_variant"), ("Preta (corpse) kundala", "english_equivalent")]),

    # Museums, Locations & Chronological Periods for GITD structured retrieval
    ("t_thanjavur_museum", 20, None, "Thanjavur Museum", "Thanjavur Museum", "thanjavur-museum",
     [("Thanjavur Art Gallery", "synonym"), ("Thanjavur Museum, TN", "spelling_variant"), ("Thanjavur", "related")]),
    ("t_govt_museum_chennai", 20, None, "Government Museum, Chennai", "Government Museum, Chennai", "govt-museum-chennai",
     [("Govt. Museum, Chennai", "spelling_variant"), ("Govt. Museum, Chennai, TN", "spelling_variant"), ("Chennai Museum", "synonym"), ("Egmore Museum", "synonym")]),
    ("t_tamil_nadu", 4, None, "Tamil Nadu", "Tamil Nadu", "tamil-nadu",
     [("TN", "spelling_variant")]),
    ("t_10th_century", 5, None, "10th Century", "10th Century", "10th-century",
     [("10th century", "spelling_variant"), ("10th Century A.D", "spelling_variant"), ("10th-century", "spelling_variant"), ("901-1000 CE", "related")]),
    ("t_11th_century", 5, None, "11th Century", "11th Century", "11th-century",
     [("11th century", "spelling_variant"), ("11th Century A.D", "spelling_variant"), ("11th-century", "spelling_variant"), ("1001-1100 CE", "related")]),
    ("t_13th_century", 5, None, "13th Century", "13th Century", "13th-century",
     [("13th century", "spelling_variant"), ("13th Century A.D", "spelling_variant"), ("13th-century", "spelling_variant"), ("1201-1300 CE", "related")]),
]


# Reference Training Asset 001: Sivakami — 11th century — Thanjavur Museum, TN (Sections 3, 4, 6, 7, 10, 11, 12, 18, 19)
SIVAKAMI_REFERENCE_EXAMPLE_001: Dict[str, Any] = {
    "example_id": "ex_gitd_001_sivakami",
    "profile_id": GITD_PROFILE_ID,
    "title": "GITD — Reference Training Example 001: Śivakāmī (11th century, Thanjavur Museum)",
    "object_metadata": {
        "series": "God is in the Details",
        "plate_title": "Śivakāmī",
        "object_name": "Sivakami",
        "divine_form": "Śivakāmī",
        "period_original": "11th century",
        "century": 11,
        "year_start": 1001,
        "year_end": 1100,
        "current_location_original": "Thanjavur Museum, TN",
        "current_location": {
            "institution": "Thanjavur Museum",
            "city": "Thanjavur",
            "state": "Tamil Nadu",
            "country": "India",
        },
        "object_type": "Bronze sculpture",
        "dynasty": None,
        "provenance": None,
        "accession_number": None,
        "dimensions": None,
    },
    "annotations": [
        {
            "annotation_id": "ann-01",
            "annotation_order": 1,
            "feature_name": "Countenance",
            "original_text": "Serene oval face with arched brows, elongated eyes, sharp nose and a gentle smile.",
            "primary_category": "Countenance",
            "secondary_categories": ["Anatomy"],
            "anatomical_region": "head",
            "features": [
                {"term": "Countenance", "term_id": "t_countenance", "category": "Countenance", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Oval face", "term_id": None, "category": "Countenance", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
                {"term": "Arched brows", "term_id": None, "category": "Countenance", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
                {"term": "Elongated eyes", "term_id": None, "category": "Countenance", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
                {"term": "Gentle smile", "term_id": None, "category": "Countenance", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_countenance"],
            "text_bounding_box": [0.585, 0.012, 0.225, 0.125],
            "feature_bounding_box": [0.755, 0.020, 0.235, 0.305],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.97,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-02",
            "annotation_order": 2,
            "feature_name": "Headgear",
            "original_text": "Tall karanda-makuta with a central purimam motif.",
            "primary_category": "Headgear",
            "secondary_categories": ["Decorative Motifs"],
            "anatomical_region": "head",
            "features": [
                {"term": "Karaṇḍa-makuṭa", "term_id": "t_cur_karanda_makuta", "category": "Headgear", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Purimam", "term_id": "t_purimam", "category": "Decorative Motifs", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_cur_karanda_makuta", "t_purimam"],
            "text_bounding_box": [0.585, 0.138, 0.195, 0.088],
            "feature_bounding_box": [0.445, 0.038, 0.125, 0.155],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.96,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-03",
            "annotation_order": 3,
            "feature_name": "Anatomical detail (Ear lobes)",
            "original_text": "Elongated ear lobes.",
            "primary_category": "Anatomy",
            "secondary_categories": ["Countenance"],
            "anatomical_region": "head",
            "features": [
                {"term": "Elongated Ear Lobes", "term_id": "t_elongated_ear_lobes", "category": "Anatomy", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_elongated_ear_lobes"],
            "text_bounding_box": [0.585, 0.228, 0.180, 0.050],
            "feature_bounding_box": [0.780, 0.195, 0.195, 0.095],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.95,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-04",
            "annotation_order": 4,
            "feature_name": "Haras",
            "original_text": "Haras: Precisely articulated in multiple layers, with each band, bead and edge distinctly modelled.",
            "primary_category": "Abharana",
            "secondary_categories": ["Craftsmanship & Detailing"],
            "anatomical_region": "neck",
            "features": [
                {"term": "Hāra", "term_id": "t_hara", "category": "Abharana", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Layered ornamentation", "term_id": "t_sculptural_craftsmanship", "category": "Craftsmanship & Detailing", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_hara", "t_sculptural_craftsmanship"],
            "text_bounding_box": [0.018, 0.232, 0.300, 0.098],
            "feature_bounding_box": [0.010, 0.338, 0.305, 0.105],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.97,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-05",
            "annotation_order": 5,
            "feature_name": "Keyuras",
            "original_text": "Keyuras with prominent floral/leaf motifs and finely worked banding.",
            "primary_category": "Abharana",
            "secondary_categories": ["Decorative Motifs", "Craftsmanship & Detailing"],
            "anatomical_region": "upper_arm",
            "features": [
                {"term": "Keyūra", "term_id": "t_keyura", "category": "Abharana", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Floral Motifs", "term_id": "t_floral_motifs", "category": "Decorative Motifs", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_keyura", "t_floral_motifs"],
            "text_bounding_box": [0.312, 0.450, 0.150, 0.145],
            "feature_bounding_box": [0.242, 0.395, 0.072, 0.115],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.97,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-06",
            "annotation_order": 6,
            "feature_name": "Valayas",
            "original_text": "Valayas: Closely stacked bands, finely ribbed and precisely layered.",
            "primary_category": "Abharana",
            "secondary_categories": ["Craftsmanship & Detailing"],
            "anatomical_region": "wrist",
            "features": [
                {"term": "Valaya", "term_id": "t_cur_valaya", "category": "Abharana", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Ribbed banding", "term_id": None, "category": "Craftsmanship & Detailing", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_cur_valaya"],
            "text_bounding_box": [0.715, 0.340, 0.235, 0.095],
            "feature_bounding_box": [0.818, 0.430, 0.140, 0.135],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.97,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-07",
            "annotation_order": 7,
            "feature_name": "Torso",
            "original_text": "Torso: Full, rounded bosom above a sharply narrowing waist.",
            "primary_category": "Anatomy",
            "secondary_categories": ["Sculptural Modelling"],
            "anatomical_region": "torso",
            "features": [
                {"term": "Torso modelling", "term_id": None, "category": "Anatomy", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Narrow waist", "term_id": None, "category": "Anatomy", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": [],
            "text_bounding_box": [0.015, 0.568, 0.285, 0.075],
            "feature_bounding_box": [0.010, 0.338, 0.305, 0.225],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.97,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-08",
            "annotation_order": 8,
            "feature_name": "Tasselled pleat",
            "original_text": "Tasselled pleat: Finely patterned, with crisp edges and a curling tip that adds grace and movement.",
            "primary_category": "Attire",
            "secondary_categories": ["Decorative Motifs", "Craftsmanship & Detailing"],
            "anatomical_region": "hip_leg",
            "features": [
                {"term": "Tasselled Pleat", "term_id": "t_tasselled_pleat", "category": "Attire", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Patterned drapery", "term_id": None, "category": "Attire", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_tasselled_pleat"],
            "text_bounding_box": [0.218, 0.632, 0.225, 0.145],
            "feature_bounding_box": [0.098, 0.700, 0.298, 0.212],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.95,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-09",
            "annotation_order": 9,
            "feature_name": "Dola-hasta",
            "original_text": "Dola-hasta: Graceful downward fall of the hand, with softly curved fingers and clearly modelled anguliyakas.",
            "primary_category": "Mudra & Hasta",
            "secondary_categories": ["Anatomy", "Abharana"],
            "anatomical_region": "hand",
            "features": [
                {"term": "Dolā-hasta", "term_id": "t_dola_hasta", "category": "Mudra & Hasta", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Curved fingers", "term_id": None, "category": "Anatomy", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
                {"term": "Aṅgulīyaka", "term_id": "t_cur_anguliyaka", "category": "Abharana", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_dola_hasta", "t_cur_anguliyaka"],
            "text_bounding_box": [0.620, 0.632, 0.310, 0.098],
            "feature_bounding_box": [0.855, 0.545, 0.115, 0.150],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.97,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-10",
            "annotation_order": 10,
            "feature_name": "Anklets",
            "original_text": "Anklets: Distinct layered ornaments — compact bands around the lower legs, paired with broader padasaras closely encircling the feet.",
            "primary_category": "Abharana",
            "secondary_categories": ["Craftsmanship & Detailing"],
            "anatomical_region": "foot",
            "features": [
                {"term": "Anklets & Leg Ornaments", "term_id": "t_leg_ornaments", "category": "Abharana", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Pādasara", "term_id": "t_cur_padasara", "category": "Abharana", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_leg_ornaments", "t_cur_padasara"],
            "text_bounding_box": [0.598, 0.752, 0.395, 0.100],
            "feature_bounding_box": [0.585, 0.805, 0.295, 0.188],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.97,
            "review_status": "approved",
        },
        {
            "annotation_id": "ann-11",
            "annotation_order": 11,
            "feature_name": "Kati-bandha",
            "original_text": "Kati-bandha: Broad and richly layered, with crisp banding, finely incised borders and sharply defined ornamental detailing.",
            "primary_category": "Abharana",
            "secondary_categories": ["Craftsmanship & Detailing"],
            "anatomical_region": "waist",
            "features": [
                {"term": "Kaṭi-bandha", "term_id": "t_cur_katibandha", "category": "Abharana", "relevance_tier": 2, "evidence_type": "explicit_annotation"},
                {"term": "Incised detailing", "term_id": None, "category": "Craftsmanship & Detailing", "relevance_tier": 3, "evidence_type": "explicit_annotation"},
            ],
            "taxonomy_terms": ["t_cur_katibandha"],
            "text_bounding_box": [0.038, 0.868, 0.305, 0.122],
            "feature_bounding_box": [0.098, 0.700, 0.298, 0.160],
            "ocr_confidence": 0.99,
            "visual_confidence": 0.97,
            "review_status": "approved",
        },
    ],
    "approved_tags": [
        {"term_id": "t_sivakami", "candidate": "Śivakāmī", "category": "Divine Form", "relevance_level": "Primary", "evidence_text": "SIVAKAMI · 11th century · Thanjavur Museum, TN"},
        {"term_id": "t_cur_karanda_makuta", "candidate": "Karaṇḍa-makuṭa", "category": "Headgear", "relevance_level": "Material", "evidence_text": "Tall karanda-makuta with a central purimam motif."},
        {"term_id": "t_hara", "candidate": "Hāra", "category": "Abharana", "relevance_level": "Material", "evidence_text": "Haras: Precisely articulated in multiple layers, with each band, bead and edge distinctly modelled."},
        {"term_id": "t_keyura", "candidate": "Keyūra", "category": "Abharana", "relevance_level": "Material", "evidence_text": "Keyuras with prominent floral/leaf motifs and finely worked banding."},
        {"term_id": "t_cur_valaya", "candidate": "Valaya", "category": "Abharana", "relevance_level": "Material", "evidence_text": "Valayas: Closely stacked bands, finely ribbed and precisely layered."},
        {"term_id": "t_dola_hasta", "candidate": "Dolā-hasta", "category": "Mudra & Hasta", "relevance_level": "Material", "evidence_text": "Dola-hasta: Graceful downward fall of the hand, with softly curved fingers and clearly modelled anguliyakas."},
        {"term_id": "t_cur_katibandha", "candidate": "Kaṭi-bandha", "category": "Abharana", "relevance_level": "Material", "evidence_text": "Kati-bandha: Broad and richly layered, with crisp banding, finely incised borders and sharply defined ornamental detailing."},
        {"term_id": "t_cur_padasara", "candidate": "Pādasara", "category": "Abharana", "relevance_level": "Material", "evidence_text": "Anklets: Distinct layered ornaments — compact bands around the lower legs, paired with broader padasaras closely encircling the feet."},
        {"term_id": "t_leg_ornaments", "candidate": "Anklets & Leg Ornaments", "category": "Abharana", "relevance_level": "Material", "evidence_text": "Anklets: Distinct layered ornaments — compact bands around the lower legs, paired with broader padasaras closely encircling the feet."},
        {"term_id": "t_tasselled_pleat", "candidate": "Tasselled Pleat", "category": "Attire", "relevance_level": "Material", "evidence_text": "Tasselled pleat: Finely patterned, with crisp edges and a curling tip that adds grace and movement."},
        {"term_id": "t_countenance", "candidate": "Countenance", "category": "Countenance", "relevance_level": "Material", "evidence_text": "Serene oval face with arched brows, elongated eyes, sharp nose and a gentle smile."},
        {"term_id": "t_purimam", "candidate": "Purimam", "category": "Decorative Motifs", "relevance_level": "Supporting", "evidence_text": "Tall karanda-makuta with a central purimam motif."},
        {"term_id": "t_cur_anguliyaka", "candidate": "Aṅgulīyaka", "category": "Abharana", "relevance_level": "Supporting", "evidence_text": "Dola-hasta: Graceful downward fall of the hand, with softly curved fingers and clearly modelled anguliyakas."},
        {"term_id": "t_floral_motifs", "candidate": "Floral Motifs", "category": "Decorative Motifs", "relevance_level": "Supporting", "evidence_text": "Keyuras with prominent floral/leaf motifs and finely worked banding."},
        {"term_id": "t_elongated_ear_lobes", "candidate": "Elongated Ear Lobes", "category": "Anatomy", "relevance_level": "Supporting", "evidence_text": "Elongated ear lobes."},
        {"term_id": "t_sculptural_craftsmanship", "candidate": "Sculptural Craftsmanship", "category": "Craftsmanship & Detailing", "relevance_level": "Supporting", "evidence_text": "Precisely articulated in multiple layers, with each band, bead and edge distinctly modelled."},
        {"term_id": "t_11th_century", "candidate": "11th Century", "category": "Period & Style", "relevance_level": "Material", "evidence_text": "11th century"},
        {"term_id": "t_thanjavur_museum", "candidate": "Thanjavur Museum", "category": "Location & Collection", "relevance_level": "Material", "evidence_text": "Thanjavur Museum, TN"},
        {"term_id": "t_tamil_nadu", "candidate": "Tamil Nadu", "category": "Location & Collection", "relevance_level": "Supporting", "evidence_text": "Thanjavur Museum, TN"},
    ],
    "rejected_tags": [
        {"candidate": "Chola dynasty", "reason": "Not explicitly stated on plate; do not infer dynasty solely from 11th century."},
        {"candidate": "Navatāla", "reason": "No supporting iconometric annotation on plate."},
        {"candidate": "Aṣṭatāla", "reason": "No supporting iconometric annotation on plate."},
        {"candidate": "Abhaya-hasta", "reason": "Must not be assigned merely from visual appearance without annotation."},
        {"candidate": "Varada-hasta", "reason": "No supporting annotation."},
        {"candidate": "Lost-wax casting", "reason": "Must not be indexed merely because object is a bronze."},
        {"candidate": "Makara-kuṇḍala", "reason": "Not mentioned on plate."},
        {"candidate": "Agamic prescriptions", "reason": "No textual source cited on plate."},
    ],
    "plate_notes_sections": [
        {
            "heading": "Countenance",
            "items": ["Serene oval face with arched brows, elongated eyes, sharp nose and a gentle smile."],
            "contextual_tags": ["Countenance"],
        },
        {
            "heading": "Headgear",
            "items": ["Tall karaṇḍa-makuṭa with a central purimam motif."],
            "contextual_tags": ["Karaṇḍa-makuṭa", "Purimam"],
        },
        {
            "heading": "Anatomy & Form",
            "items": [
                "Elongated ear lobes.",
                "Full, rounded bosom above a sharply narrowing waist.",
                "Softly curved fingers.",
            ],
            "contextual_tags": ["Elongated Ear Lobes", "Sculptural Craftsmanship"],
        },
        {
            "heading": "Mudra & Hasta",
            "items": ["Dolā-hasta, characterised by the graceful downward fall of the hand."],
            "contextual_tags": ["Dolā-hasta"],
        },
        {
            "heading": "Ornamentation",
            "items": [
                "**Haras:** Multiple layers, with distinctly modelled bands, beads and edges.",
                "**Keyuras:** Prominent floral and leaf motifs with finely worked banding.",
                "**Valayas:** Closely stacked, finely ribbed and precisely layered bands.",
                "**Anguliyakas:** Clearly modelled finger ornaments.",
                "**Kati-bandha:** Broad and richly layered, with crisp banding, finely incised borders and sharply defined ornamental details.",
                "**Anklets & Padasaras:** Compact layered bands around the lower legs, paired with broader pādasaras closely encircling the feet.",
            ],
            "contextual_tags": ["Hāra", "Keyūra", "Valaya", "Aṅgulīyaka", "Kaṭi-bandha", "Pādasara", "Floral Motifs"],
        },
        {
            "heading": "Attire",
            "items": ["Finely patterned tasselled pleat with crisp edges and a curling tip, adding grace and movement."],
            "contextual_tags": ["Tasselled Pleat"],
        },
    ],
}


_GITD_SCHEMA_READY = False


def format_plate_notes_markdown(object_meta: Dict[str, Any], sections: List[Dict[str, Any]]) -> str:
    """Renders Section 11 categorised Plate Notes Markdown without inventing unsupported headings."""
    obj_name = (object_meta.get("divine_form") or object_meta.get("object_name") or object_meta.get("plate_title") or "Sculptural Study").strip()
    period = (object_meta.get("period_original") or "").strip()
    loc_obj = object_meta.get("current_location") or {}
    loc_parts = [loc_obj.get("institution"), loc_obj.get("city"), loc_obj.get("state"), loc_obj.get("country")]
    dedup_loc: List[str] = []
    for p in loc_parts:
        if p and not any(p.lower() in existing.lower() for existing in dedup_loc):
            dedup_loc.append(p)
    loc_str = ", ".join(dedup_loc) if dedup_loc else (object_meta.get("current_location_original") or "")

    lines = [f"### {obj_name.upper()} — ICONOGRAPHIC DETAILS", ""]
    lines.append(f"**Series:** {object_meta.get('series') or GITD_SERIES_NAME}")
    if period:
        lines.append(f"**Period:** {period}")
    if loc_str:
        lines.append(f"**Current Location:** {loc_str}")
    if object_meta.get("dynasty"):
        lines.append(f"**Dynasty / Style:** {object_meta['dynasty']}")
    lines.append("")

    for sec in sections or []:
        heading = (sec.get("heading") or "").strip()
        items = [it.strip() for it in (sec.get("items") or []) if it and str(it).strip()]
        if not heading or not items:
            continue
        lines.append(f"#### {heading}")
        for it in items:
            lines.append(f"- {it}")
        lines.append("")

    return "\n".join(lines).strip()


def format_verbatim_spatial_text(annotations: List[Dict[str, Any]]) -> str:
    """Formats independent spatial OCR annotations cleanly without merging unrelated blocks."""
    blocks = []
    for ann in annotations or []:
        txt = (ann.get("original_text") or "").strip()
        if txt:
            blocks.append(f"• {txt}")
    return "\n".join(blocks).strip()


def normalize_period_metadata(period_raw: Optional[str]) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    """Normalises e.g. '11th century' or '11th Century A.D' -> (11, 1001, 1100)."""
    if not period_raw:
        return None, None, None
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s*century", period_raw, flags=re.IGNORECASE)
    if m:
        c = int(m.group(1))
        if 1 <= c <= 21:
            return c, (c - 1) * 100 + 1, c * 100
    yr = re.search(r"\b(\d{3,4})\s*[–—-]\s*(\d{3,4})\b", period_raw)
    if yr:
        y1, y2 = int(yr.group(1)), int(yr.group(2))
        return ((y1 - 1) // 100) + 1, y1, y2
    return None, None, None


def normalize_location_metadata(loc_raw: Optional[str]) -> Dict[str, Optional[str]]:
    """Normalises 'Thanjavur Museum, TN' or 'Govt. Museum, Chennai, TN' without inventing unstated names."""
    res: Dict[str, Optional[str]] = {"institution": None, "city": None, "state": None, "country": None}
    if not loc_raw or not loc_raw.strip():
        return res
    parts = [p.strip(" .") for p in loc_raw.split(",") if p.strip(" .")]
    if parts:
        res["institution"] = parts[0]
    joined_upper = loc_raw.upper()
    if re.search(r"\bTN\b|TAMIL\s+NADU", joined_upper):
        res["state"] = "Tamil Nadu"
        res["country"] = "India"
    if "THANJAVUR" in joined_upper:
        res["city"] = "Thanjavur"
        res["country"] = res["country"] or "India"
    elif "CHENNAI" in joined_upper:
        res["city"] = "Chennai"
        res["country"] = res["country"] or "India"
    elif len(parts) >= 2 and parts[1].upper() not in ("TN", "INDIA"):
        res["city"] = parts[1]
    return res


def ensure_gitd_schema_and_profile(conn, force: bool = False) -> Dict[str, Any]:
    """
    Creates the Section 15 Supabase tables (`ocr_processing_profiles`, `plate_object_metadata`,
    `plate_annotations`, `ocr_reference_examples`, `ocr_processing_runs`), reconciles the master
    controlled vocabulary & aliases (zero duplicates), and seeds Profile `GITD_V1` + Reference Example 001.
    """
    global _GITD_SCHEMA_READY
    if _GITD_SCHEMA_READY and not force:
        return {"status": "ready"}

    if not force:
        try:
            row = conn.execute(
                "SELECT profile_id FROM ocr_processing_profiles WHERE profile_id = ? LIMIT 1;",
                (GITD_PROFILE_ID,),
            ).fetchone()
            if row:
                _GITD_SCHEMA_READY = True
                return {"status": "ready"}
        except Exception:
            pass

    # 1. Series-specific OCR processing profiles table (Section 1 & 15)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ocr_processing_profiles (
            profile_id VARCHAR PRIMARY KEY,
            name VARCHAR NOT NULL,
            series_id INTEGER,
            series_name VARCHAR NOT NULL,
            series_slug VARCHAR NOT NULL,
            version VARCHAR NOT NULL DEFAULT '1.0',
            content_type VARCHAR,
            primary_subject_type VARCHAR,
            extraction_method VARCHAR,
            tagging_method VARCHAR,
            prompt_instructions TEXT NOT NULL,
            categories_json TEXT,
            config_json TEXT,
            is_active BOOLEAN DEFAULT TRUE,
            updated_by VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 2. Structured object identification metadata per plate (Section 3 & 15)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS plate_object_metadata (
            plate_id VARCHAR PRIMARY KEY,
            study_id VARCHAR NOT NULL,
            profile_id VARCHAR,
            series_name VARCHAR,
            plate_title VARCHAR,
            object_name VARCHAR,
            divine_form VARCHAR,
            period_original VARCHAR,
            century INTEGER,
            year_start INTEGER,
            year_end INTEGER,
            current_location_original VARCHAR,
            institution VARCHAR,
            city VARCHAR,
            state VARCHAR,
            country VARCHAR,
            object_type VARCHAR,
            dynasty VARCHAR,
            provenance VARCHAR,
            accession_number VARCHAR,
            dimensions VARCHAR,
            inferred_notes_json TEXT,
            review_status VARCHAR DEFAULT 'approved',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 3. Annotation-level spatial OCR & feature classification storage (Section 4, 5, 14, 15)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS plate_annotations (
            annotation_id VARCHAR PRIMARY KEY,
            plate_id VARCHAR NOT NULL,
            study_id VARCHAR NOT NULL,
            annotation_order INTEGER DEFAULT 1,
            feature_name VARCHAR,
            original_text TEXT NOT NULL,
            primary_category VARCHAR,
            secondary_categories_json TEXT,
            anatomical_region VARCHAR,
            features_json TEXT,
            taxonomy_terms_json TEXT,
            contextual_tags_json TEXT,
            text_bounding_box_json TEXT,
            feature_bounding_box_json TEXT,
            ocr_confidence DOUBLE PRECISION DEFAULT 0.98,
            visual_confidence DOUBLE PRECISION DEFAULT 0.95,
            uncertain_flags_json TEXT,
            review_status VARCHAR DEFAULT 'approved',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_plate_annotations_plate ON plate_annotations (plate_id, annotation_order);")
    except Exception:
        pass

    # 4. Reference training library for few-shot continuous improvement (Section 18)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ocr_reference_examples (
            example_id VARCHAR PRIMARY KEY,
            profile_id VARCHAR NOT NULL,
            plate_id VARCHAR,
            title VARCHAR NOT NULL,
            object_metadata_json TEXT NOT NULL,
            annotations_json TEXT NOT NULL,
            approved_tags_json TEXT NOT NULL,
            rejected_tags_json TEXT,
            plate_notes_json TEXT,
            is_gold_standard BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 5. Versioned processing & reprocessing audit trail (Section 15 & 22)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ocr_processing_runs (
            run_id VARCHAR PRIMARY KEY,
            profile_id VARCHAR NOT NULL,
            profile_version VARCHAR NOT NULL,
            plate_id VARCHAR,
            study_id VARCHAR,
            run_type VARCHAR NOT NULL,
            status VARCHAR NOT NULL,
            preserved_approved BOOLEAN DEFAULT TRUE,
            summary_json TEXT,
            created_by VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 6. Deduplicate known duplicate taxonomy terms in Supabase (Section 21: Zero unresolved duplicates)
    duplicate_merges = [
        ("t_cur_karandamakuta", "t_cur_karanda_makuta", "Karaṇḍamakuṭa"),
        ("t_cur_mriga", "t_cur_mrga", "Mriga"),
    ]
    for dup_id, canon_id, alias_str in duplicate_merges:
        try:
            has_dup = conn.execute("SELECT 1 FROM taxonomy_terms WHERE id = ?;", (dup_id,)).fetchone()
            has_canon = conn.execute("SELECT 1 FROM taxonomy_terms WHERE id = ?;", (canon_id,)).fetchone()
            if has_dup and has_canon:
                # Move any plate_taxonomy rows that don't collide, delete colliding duplicates
                dup_pts = conn.execute("SELECT id, plate_id FROM plate_taxonomy WHERE term_id = ?;", (dup_id,)).fetchall()
                for pt_id, pid in dup_pts:
                    already = conn.execute(
                        "SELECT 1 FROM plate_taxonomy WHERE plate_id = ? AND term_id = ?;",
                        (pid, canon_id),
                    ).fetchone()
                    if already:
                        conn.execute("DELETE FROM plate_taxonomy WHERE id = ?;", (pt_id,))
                    else:
                        conn.execute("UPDATE plate_taxonomy SET term_id = ? WHERE id = ?;", (canon_id, pt_id))
                conn.execute("UPDATE term_aliases SET term_id = ? WHERE term_id = ?;", (canon_id, dup_id))
                conn.execute("UPDATE study_taxonomy_mappings SET term_id = ? WHERE term_id = ?;", (canon_id, dup_id))
                conn.execute("UPDATE ai_metadata_proposals SET mapped_term_id = ? WHERE mapped_term_id = ?;", (canon_id, dup_id))
                conn.execute("UPDATE taxonomy_terms SET is_active = FALSE WHERE id = ?;", (dup_id,))
                al_id = f"al_{canon_id}_{re.sub(r'[^a-z0-9]+', '_', strip_diacritics(alias_str).lower())}"[:64]
                if not conn.execute("SELECT 1 FROM term_aliases WHERE id = ?;", (al_id,)).fetchone():
                    conn.execute(
                        "INSERT INTO term_aliases (id, term_id, alias, alias_type, is_searchable) VALUES (?, ?, ?, 'spelling_variant', TRUE);",
                        (al_id, canon_id, alias_str),
                    )
        except Exception:
            pass

    # Remove 'Padasara' as an alias of Nupura so Padasara resolves exclusively to t_cur_padasara (Section 9)
    try:
        conn.execute("DELETE FROM term_aliases WHERE term_id = 't_nupura' AND LOWER(alias) = 'padasara';")
    except Exception:
        pass

    # 7. Seed & reconcile GITD controlled vocabulary + hierarchical parent links + aliases
    for tid, type_id, parent_id, cname, iast_name, slug, aliases in _GITD_VOCAB_RECONCILIATION:
        exists = conn.execute("SELECT id, parent_id FROM taxonomy_terms WHERE id = ?;", (tid,)).fetchone()
        if not exists:
            # Avoid slug collision
            slug_clash = conn.execute("SELECT id FROM taxonomy_terms WHERE slug = ?;", (slug,)).fetchone()
            eff_slug = f"{slug}-gitd" if slug_clash else slug
            vec = text_to_dense_vector(f"{cname} {iast_name}")
            try:
                conn.execute(
                    """
                    INSERT INTO taxonomy_terms (
                        id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, is_active, embedding
                    ) VALUES (?, ?, ?, ?, ?, ?, TRUE, ?);
                    """,
                    (tid, type_id, parent_id, cname, iast_name, eff_slug, vec),
                )
            except Exception:
                conn.execute(
                    """
                    INSERT INTO taxonomy_terms (
                        id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, is_active
                    ) VALUES (?, ?, ?, ?, ?, ?, TRUE);
                    """,
                    (tid, type_id, parent_id, cname, iast_name, eff_slug),
                )
        else:
            # Ensure hierarchical parent_id & active flag are up to date
            if parent_id and exists[1] != parent_id:
                try:
                    conn.execute(
                        "UPDATE taxonomy_terms SET parent_id = ?, taxonomy_type_id = ?, is_active = TRUE WHERE id = ?;",
                        (parent_id, type_id, tid),
                    )
                except Exception:
                    pass

        # Register all searchable aliases (IAST, ASCII, plural, English equivalents)
        all_al = list(aliases)
        asc_canon = strip_diacritics(cname)
        if asc_canon and asc_canon.lower() != cname.lower():
            all_al.append((asc_canon, "transliteration"))
        for al_txt, al_type in all_al:
            if not al_txt or len(al_txt.strip()) < 2:
                continue
            al_clean = al_txt.strip()
            al_slug = re.sub(r"[^a-z0-9]+", "_", strip_diacritics(al_clean).lower()).strip("_")
            al_id = f"al_{tid}_{al_slug}"[:64]
            already_al = conn.execute(
                "SELECT 1 FROM term_aliases WHERE id = ? OR (term_id = ? AND LOWER(alias) = LOWER(?));",
                (al_id, tid, al_clean),
            ).fetchone()
            if not already_al:
                try:
                    conn.execute(
                        "INSERT INTO term_aliases (id, term_id, alias, alias_type, is_searchable) VALUES (?, ?, ?, ?, TRUE);",
                        (al_id, tid, al_clean, al_type),
                    )
                except Exception:
                    pass

    # 8. Seed reusable GITD_V1 profile if missing
    prof_exists = conn.execute(
        "SELECT 1 FROM ocr_processing_profiles WHERE profile_id = ?;",
        (GITD_PROFILE_ID,),
    ).fetchone()
    default_cfg = {
        "auto_apply_on_series_id": GITD_SERIES_ID,
        "auto_apply_on_series_slug": GITD_SERIES_SLUG,
        "notes_generation": "Faithful summary of author annotations",
        "search_integration": "Existing four-tier relevance engine",
        "review_mode": "AI-assisted author validation",
        "preserve_approved_on_reprocess": True,
        "strict_null_unstated_metadata": True,
    }
    if not prof_exists:
        conn.execute(
            """
            INSERT INTO ocr_processing_profiles (
                profile_id, name, series_id, series_name, series_slug, version,
                content_type, primary_subject_type, extraction_method, tagging_method,
                prompt_instructions, categories_json, config_json, is_active, updated_by
            ) VALUES (?, ?, ?, ?, ?, '1.0', ?, ?, ?, ?, ?, ?, ?, TRUE, 'system');
            """,
            (
                GITD_PROFILE_ID,
                "GITD — God is in the Details",
                GITD_SERIES_ID,
                GITD_SERIES_NAME,
                GITD_SERIES_SLUG,
                "Annotated sculptural study",
                "Individual sculpture or icon",
                "Spatial OCR + visual analysis",
                "Annotation-based controlled taxonomy",
                GITD_V1_PROMPT_INSTRUCTIONS,
                json.dumps(GITD_CATEGORIES, ensure_ascii=False),
                json.dumps(default_cfg, ensure_ascii=False),
            ),
        )

    # 9. Seed GITD Reference Training Example 001 (Sivakami)
    ex = SIVAKAMI_REFERENCE_EXAMPLE_001
    ex_exists = conn.execute(
        "SELECT 1 FROM ocr_reference_examples WHERE example_id = ?;",
        (ex["example_id"],),
    ).fetchone()
    if not ex_exists:
        conn.execute(
            """
            INSERT INTO ocr_reference_examples (
                example_id, profile_id, plate_id, title,
                object_metadata_json, annotations_json, approved_tags_json,
                rejected_tags_json, plate_notes_json, is_gold_standard
            ) VALUES (?, ?, 'pl_god_6', ?, ?, ?, ?, ?, ?, TRUE);
            """,
            (
                ex["example_id"],
                GITD_PROFILE_ID,
                ex["title"],
                json.dumps(ex["object_metadata"], ensure_ascii=False),
                json.dumps(ex["annotations"], ensure_ascii=False),
                json.dumps(ex["approved_tags"], ensure_ascii=False),
                json.dumps(ex["rejected_tags"], ensure_ascii=False),
                json.dumps(ex["plate_notes_sections"], ensure_ascii=False),
            ),
        )

    conn.commit()
    _GITD_SCHEMA_READY = True
    return {"status": "initialized", "profile_id": GITD_PROFILE_ID}


def get_active_profile_for_series(conn, series_id: Optional[int] = None, study_slug: Optional[str] = None, raw_ocr: str = "") -> Optional[Dict[str, Any]]:
    """Detects whether a series/upload belongs to a dedicated series processing profile (e.g. GITD_V1 or AYUDHA_V1)."""
    ensure_gitd_schema_and_profile(conn)
    try:
        from ayudha_profile_service import AYUDHA_PROFILE_ID, AYUDHA_SERIES_ID, ensure_ayudha_schema_and_profile
        ensure_ayudha_schema_and_profile(conn)
    except Exception:
        AYUDHA_PROFILE_ID, AYUDHA_SERIES_ID = "AYUDHA_V1", 7

    slug_norm = (study_slug or "").strip().lower()
    ocr_up = strip_diacritics(raw_ocr or "").upper()
    target_profile_id = None
    if (
        series_id == GITD_SERIES_ID
        or slug_norm in ("god-is-in-the-details", "gitd", "s_god_details_001")
        or "god-is-in-the-details" in slug_norm
        or "GOD IS IN THE DETAILS" in ocr_up
    ):
        target_profile_id = GITD_PROFILE_ID
    elif (
        series_id == AYUDHA_SERIES_ID
        or slug_norm in ("ayudha", "s_ayudha_001")
        or "ayudha" in slug_norm
        or ("CATEGORY:" in ocr_up and "SATTVIKA" in ocr_up and "TAMASIKA" in ocr_up)
    ):
        target_profile_id = AYUDHA_PROFILE_ID

    if not target_profile_id:
        return None
    row = conn.execute(
        """
        SELECT profile_id, name, series_id, series_name, series_slug, version,
               content_type, primary_subject_type, extraction_method, tagging_method,
               prompt_instructions, categories_json, config_json, is_active, updated_at
        FROM ocr_processing_profiles
        WHERE profile_id = ? AND COALESCE(is_active, TRUE) = TRUE
        LIMIT 1;
        """,
        (target_profile_id,),
    ).fetchone()
    if not row:
        return None
    return {
        "profile_id": row[0],
        "name": row[1],
        "series_id": row[2],
        "series_name": row[3],
        "series_slug": row[4],
        "version": row[5],
        "content_type": row[6],
        "primary_subject_type": row[7],
        "extraction_method": row[8],
        "tagging_method": row[9],
        "prompt_instructions": row[10],
        "categories": _safe_json(row[11], GITD_CATEGORIES),
        "config": _safe_json(row[12], {}),
        "is_active": bool(row[13]),
        "updated_at": str(row[14]) if row[14] else None,
    }


def list_ocr_profiles(conn) -> List[Dict[str, Any]]:
    ensure_gitd_schema_and_profile(conn)
    try:
        from ayudha_profile_service import ensure_ayudha_schema_and_profile
        ensure_ayudha_schema_and_profile(conn)
    except Exception:
        pass
    rows = conn.execute(
        """
        SELECT profile_id, name, series_id, series_name, series_slug, version,
               content_type, primary_subject_type, extraction_method, tagging_method,
               prompt_instructions, categories_json, config_json, is_active, updated_by, updated_at
        FROM ocr_processing_profiles
        ORDER BY series_id NULLS LAST, profile_id;
        """
    ).fetchall()
    out = []
    for r in rows:
        ex_cnt = conn.execute(
            "SELECT COUNT(*) FROM ocr_reference_examples WHERE profile_id = ?;",
            (r[0],),
        ).fetchone()[0]
        out.append({
            "profile_id": r[0],
            "name": r[1],
            "series_id": r[2],
            "series_name": r[3],
            "series_slug": r[4],
            "version": r[5],
            "content_type": r[6],
            "primary_subject_type": r[7],
            "extraction_method": r[8],
            "tagging_method": r[9],
            "prompt_instructions": r[10],
            "categories": _safe_json(r[11], GITD_CATEGORIES),
            "config": _safe_json(r[12], {}),
            "is_active": bool(r[13]),
            "updated_by": r[14],
            "updated_at": str(r[15]) if r[15] else None,
            "reference_examples_count": int(ex_cnt or 0),
        })
    return out


def update_ocr_profile(conn, profile_id: str, payload: Dict[str, Any], actor: str = "admin") -> Dict[str, Any]:
    """Updates editable series profile instructions/version in Visual OCR Studio (Section 1 & 18)."""
    ensure_gitd_schema_and_profile(conn)
    cur = conn.execute(
        "SELECT version, prompt_instructions, config_json, name FROM ocr_processing_profiles WHERE profile_id = ?;",
        (profile_id,),
    ).fetchone()
    if not cur:
        raise ValueError(f"OCR profile '{profile_id}' not found.")

    old_ver, old_prompt, old_cfg_raw, old_name = cur
    new_prompt = (payload.get("prompt_instructions") or old_prompt).strip()
    new_name = (payload.get("name") or old_name).strip()
    new_ver = (payload.get("version") or "").strip()
    if not new_ver:
        # Auto-bump minor version when instructions change (e.g. 1.0 -> 1.1)
        if new_prompt != old_prompt:
            parts = str(old_ver or "1.0").split(".")
            try:
                new_ver = f"{int(parts[0])}.{int(parts[1]) + 1}"
            except Exception:
                new_ver = "1.1"
        else:
            new_ver = old_ver

    cfg = json.loads(old_cfg_raw) if old_cfg_raw else {}
    if isinstance(payload.get("config"), dict):
        cfg.update(payload["config"])

    conn.execute(
        """
        UPDATE ocr_processing_profiles
        SET name = ?, version = ?, prompt_instructions = ?, config_json = ?,
            updated_by = ?, updated_at = CURRENT_TIMESTAMP
        WHERE profile_id = ?;
        """,
        (new_name, new_ver, new_prompt, json.dumps(cfg, ensure_ascii=False), actor, profile_id),
    )
    conn.commit()
    return [p for p in list_ocr_profiles(conn) if p["profile_id"] == profile_id][0]


def build_vocab_lookup_cache(conn) -> Dict[str, Any]:
    """Pre-loads active taxonomy_terms and term_aliases into a fast O(1) lookup dict for batch commits."""
    by_id: Dict[str, Tuple[str, str, str]] = {}
    by_norm: Dict[str, Tuple[str, str, str]] = {}
    rows = conn.execute(
        """
        SELECT t.id, t.canonical_name, COALESCE(t.iast_name, ''), tt.name
        FROM taxonomy_terms t
        JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
        WHERE COALESCE(t.is_active, TRUE) = TRUE;
        """
    ).fetchall()
    for tid, cname, iast, gname in rows:
        entry = (tid, cname, gname)
        by_id[tid] = entry
        for cand in (cname, iast):
            if cand:
                n = re.sub(r"[\s\-–—]+", " ", strip_diacritics(cand).lower()).strip()
                if n and n not in by_norm:
                    by_norm[n] = entry

    al_rows = conn.execute(
        """
        SELECT a.term_id, a.alias, t.canonical_name, tt.name
        FROM term_aliases a
        JOIN taxonomy_terms t ON t.id = a.term_id
        JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
        WHERE COALESCE(a.is_searchable, TRUE) = TRUE AND COALESCE(t.is_active, TRUE) = TRUE;
        """
    ).fetchall()
    for tid, al, cname, gname in al_rows:
        if al:
            n = re.sub(r"[\s\-–—]+", " ", strip_diacritics(al).lower()).strip()
            if n and n not in by_norm:
                by_norm[n] = (tid, cname, gname)
    return {"by_id": by_id, "by_norm": by_norm}


def _resolve_term_in_vocab(
    conn,
    term_label: str,
    preferred_tid: Optional[str] = None,
    vocab_cache: Optional[Dict[str, Any]] = None,
) -> Optional[Tuple[str, str, str]]:
    """Matches a candidate term label against taxonomy_terms + term_aliases -> (term_id, canonical_name, group_name)."""
    if vocab_cache is not None:
        if preferred_tid and preferred_tid in vocab_cache["by_id"]:
            return vocab_cache["by_id"][preferred_tid]
        clean_c = (term_label or "").strip()
        if not clean_c:
            return None
        norm_c = re.sub(r"[\s\-–—]+", " ", strip_diacritics(clean_c).lower()).strip()
        return vocab_cache["by_norm"].get(norm_c)

    if preferred_tid:
        r = conn.execute(
            """
            SELECT t.id, t.canonical_name, tt.name
            FROM taxonomy_terms t
            JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
            WHERE t.id = ? AND COALESCE(t.is_active, TRUE) = TRUE;
            """,
            (preferred_tid,),
        ).fetchone()
        if r:
            return (r[0], r[1], r[2])

    clean = (term_label or "").strip()
    if not clean:
        return None
    norm = re.sub(r"[\s\-–—]+", " ", strip_diacritics(clean).lower()).strip()

    rows = conn.execute(
        """
        SELECT t.id, t.canonical_name, COALESCE(t.iast_name, ''), tt.name
        FROM taxonomy_terms t
        JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
        WHERE COALESCE(t.is_active, TRUE) = TRUE;
        """
    ).fetchall()
    for tid, cname, iast, gname in rows:
        for cand in (cname, iast):
            if cand and re.sub(r"[\s\-–—]+", " ", strip_diacritics(cand).lower()).strip() == norm:
                return (tid, cname, gname)

    al_rows = conn.execute(
        """
        SELECT a.term_id, a.alias, t.canonical_name, tt.name
        FROM term_aliases a
        JOIN taxonomy_terms t ON t.id = a.term_id
        JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
        WHERE COALESCE(a.is_searchable, TRUE) = TRUE AND COALESCE(t.is_active, TRUE) = TRUE;
        """
    ).fetchall()
    for tid, al, cname, gname in al_rows:
        if al and re.sub(r"[\s\-–—]+", " ", strip_diacritics(al).lower()).strip() == norm:
            return (tid, cname, gname)
    return None


def run_gitd_spatial_extraction(
    image_path: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    raw_ocr: str = "",
) -> Dict[str, Any]:
    """
    Executes the GITD V1.0 Series-Specific Spatial OCR + Multi-Concept Classification +
    Categorised Plate Notes pipeline using Gemini Vision + Reference Training Examples.
    """
    from ocr_service import get_genai_client

    conn = get_db()
    try:
        import time as _time
        _t0 = _time.monotonic()
        ensure_gitd_schema_and_profile(conn)
        profile = get_active_profile_for_series(conn, series_id=GITD_SERIES_ID)
        examples = conn.execute(
            """
            SELECT title, object_metadata_json, annotations_json, approved_tags_json, rejected_tags_json, plate_notes_json
            FROM ocr_reference_examples
            WHERE profile_id = ?
            ORDER BY is_gold_standard DESC, created_at ASC
            LIMIT 1;
            """,
            (GITD_PROFILE_ID,),
        ).fetchall()
        vocab_rows = conn.execute(
            """
            SELECT t.id, t.canonical_name, t.iast_name, tt.name
            FROM taxonomy_terms t
            JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
            WHERE COALESCE(t.is_active, TRUE) = TRUE
            ORDER BY tt.id, t.canonical_name;
            """
        ).fetchall()
        alias_rows = conn.execute(
            """
            SELECT a.term_id, a.alias, t.canonical_name, tt.name
            FROM term_aliases a
            JOIN taxonomy_terms t ON t.id = a.term_id
            JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
            WHERE COALESCE(a.is_searchable, TRUE) = TRUE AND COALESCE(t.is_active, TRUE) = TRUE;
            """
        ).fetchall()

        # Build O(1) in-memory vocabulary lookup maps (eliminates 50+ remote DB queries per plate)
        _vocab_by_id: Dict[str, Tuple[str, str, str]] = {}
        _vocab_by_norm: Dict[str, Tuple[str, str, str]] = {}
        for tid, cname, iast, gname in vocab_rows:
            entry = (tid, cname, gname)
            _vocab_by_id[tid] = entry
            for cand_v in (cname, iast):
                if cand_v:
                    nk = re.sub(r"[\s\-–—]+", " ", strip_diacritics(cand_v).lower()).strip()
                    if nk and nk not in _vocab_by_norm:
                        _vocab_by_norm[nk] = entry
        for tid, al, cname, gname in alias_rows:
            if al:
                nk = re.sub(r"[\s\-–—]+", " ", strip_diacritics(al).lower()).strip()
                if nk and nk not in _vocab_by_norm:
                    _vocab_by_norm[nk] = (tid, cname, gname)

        def _fast_resolve_vocab(candidate: str, hinted_id: Optional[str] = None) -> Optional[Tuple[str, str, str]]:
            if hinted_id and hinted_id in _vocab_by_id:
                return _vocab_by_id[hinted_id]
            nk = re.sub(r"[\s\-–—]+", " ", strip_diacritics(candidate or "").lower()).strip()
            return _vocab_by_norm.get(nk) if nk else None

        _t_db = _time.monotonic()

        image_mime = "image/jpeg"
        if image_bytes is None and image_path and os.path.exists(image_path):
            try:
                import io as _io
                from PIL import Image as _PILImage
                with _PILImage.open(image_path) as _im:
                    _im = _im.convert("RGB")
                    if max(_im.size) > 1024:
                        _im.thumbnail((1024, 1024), _PILImage.Resampling.LANCZOS)
                    _buf = _io.BytesIO()
                    _im.save(_buf, format="JPEG", quality=82, optimize=True)
                    image_bytes = _buf.getvalue()
                    image_mime = "image/jpeg"
            except Exception:
                with open(image_path, "rb") as fh:
                    image_bytes = fh.read()
                image_mime = "image/png" if (image_path or "").lower().endswith(".png") else "image/jpeg"
        _t_img = _time.monotonic()

        client = get_genai_client()
        parsed_ai: Optional[Dict[str, Any]] = None
        ai_mode = "regex_fallback"
        ai_error_msg: Optional[str] = None

        if client and (image_bytes or raw_ocr):
            try:
                from google.genai import types as gtypes

                vocab_str = "\n".join(f"- {r[0]}: {r[1]} ({r[3]})" for r in vocab_rows[:160])
                ex_snippets = []
                for ex_r in examples[:1]:
                    ex_snippets.append(
                        f"GOLD-STANDARD REFERENCE TRAINING EXAMPLE ({ex_r[0]}):\n"
                        f"object_metadata: {ex_r[1]}\n"
                        f"sample_annotations (first 2): {json.dumps(json.loads(ex_r[2])[:2], ensure_ascii=False)}\n"
                        f"approved_tags: {ex_r[3]}\n"
                        f"rejected_tags (MUST NOT GENERATE WITHOUT PLATE EVIDENCE): {ex_r[4]}"
                    )

                schema_instruction = """
Return ONLY valid JSON (no markdown code fences, no extra prose) matching this exact structure:
{
  "profile_id": "GITD_V1",
  "series": "God is in the Details",
  "object_metadata": {
    "plate_title": "<IAST or clean title of the sculpture, e.g. Śivakāmī>",
    "object_name": "<as stated on plate, e.g. Sivakami>",
    "divine_form": "<IAST canonical divine form>",
    "period_original": "<exact period string on plate or null>",
    "century": 11,
    "year_start": 1001,
    "year_end": 1100,
    "current_location_original": "<exact location string on plate or null>",
    "current_location": {
      "institution": "<museum/temple as stated or null>",
      "city": "<city or null>",
      "state": "<normalised state e.g. Tamil Nadu or null>",
      "country": "<country e.g. India or null>"
    },
    "object_type": "Bronze sculpture",
    "dynasty": null,
    "provenance": null,
    "accession_number": null,
    "dimensions": null
  },
  "annotations": [
    {
      "annotation_id": "ann-01",
      "annotation_order": 1,
      "feature_name": "<short feature heading>",
      "original_text": "<verbatim faithful text of this single annotation block>",
      "primary_category": "<one of the 21 GITD categories>",
      "secondary_categories": ["<optional additional GITD categories>"],
      "anatomical_region": "<head|neck|torso|upper_arm|wrist|hand|waist|hip_leg|foot|full_figure|frame>",
      "features": [
        {
          "term": "<IAST or technical/descriptive concept>",
          "term_id": "<matching t_... ID from vocabulary or null>",
          "category": "<GITD category>",
          "relevance_tier": 2,
          "evidence_type": "explicit_annotation"
        }
      ],
      "text_bounding_box": [0.0, 0.0, 0.2, 0.1],
      "feature_bounding_box": [0.4, 0.2, 0.15, 0.15],
      "ocr_confidence": 0.98,
      "visual_confidence": 0.92,
      "uncertain_words": []
    }
  ],
  "suggested_tags": [
    {
      "term_id": "<t_... or null>",
      "candidate": "<IAST canonical term>",
      "aliases": ["<ASCII / plural / English equivalents>"],
      "category": "<GITD category>",
      "layer": "subject_metadata|primary_feature|descriptive_feature",
      "relevance_level": "Primary|Material|Supporting",
      "evidence_text": "<exact supporting phrase from identification block or annotation>",
      "confidence_score": 0.96,
      "initial_state": "selected|selected_for_review"
    }
  ],
  "plate_notes_sections": [
    {
      "heading": "<Countenance | Headgear | Hairstyle | Anatomy & Form | Asana & Sthana | Mudra & Hasta | Ayudha & Attributes | Ornamentation | Attire | Associated Figures | Framing & Prabhavali>",
      "items": ["<concise faithful bullet preserving technical terminology>"],
      "contextual_tags": ["<relevant technical tag names>"]
    }
  ]
}
"""
                full_prompt = (
                    f"{profile['prompt_instructions'] if profile else GITD_V1_PROMPT_INSTRUCTIONS}\n\n"
                    f"{chr(10).join(ex_snippets)}\n\n"
                    f"MASTER CONTROLLED VOCABULARY (prefer reusing these exact term_id values):\n{vocab_str}\n\n"
                    f"PRELIMINARY OCR STREAM (use image primarily for spatial layout; use this only to cross-check):\n{raw_ocr or ''}\n\n"
                    f"{schema_instruction}"
                )
                contents: List[Any] = [full_prompt]
                if image_bytes:
                    contents.append(gtypes.Part.from_bytes(data=image_bytes, mime_type=image_mime))

                # Try prioritized (model, vertex_location) pairs so admin param_config overrides
                # take top priority and model retirements never silently break GITD V1.0 extraction.
                from config import LLM_FALLBACK_MODELS
                from ocr_service import get_active_gemini_model, get_active_vertex_location
                active_mdl = get_active_gemini_model()
                preferred_loc = get_active_vertex_location()
                model_chain = list(dict.fromkeys([active_mdl] + list(LLM_FALLBACK_MODELS)))
                candidate_pairs = []
                # Remember the last working (model, location) for this (active_mdl, preferred_loc) config
                # so subsequent uploads skip dead 404 probe round-trips (~3-5s saved per plate).
                _pref_key = (active_mdl, preferred_loc)
                _cached_pair = getattr(run_gitd_spatial_extraction, "_last_ok_pair", {}).get(_pref_key)
                if _cached_pair:
                    candidate_pairs.append(_cached_pair)
                for loc_cand in dict.fromkeys([preferred_loc, "global", "us-central1"]):
                    for mdl_cand in model_chain:
                        if (mdl_cand, loc_cand) not in candidate_pairs:
                            candidate_pairs.append((mdl_cand, loc_cand))

                resp = None
                last_err = None
                for mdl_cand, loc_cand in candidate_pairs:
                    try:
                        c_try = get_genai_client(location=loc_cand)
                        if not c_try:
                            continue
                        try:
                            # Use MINIMAL thinking on ALL Gemini 3 models (including gemini-3-flash-preview,
                            # gemini-3.5-flash, gemini-3.8-flash) — cuts ~60s deep reasoning down to ~5-8s!
                            _think_cfg = None
                            _mdl_low = str(mdl_cand).lower()
                            if hasattr(gtypes, "ThinkingConfig"):
                                if hasattr(gtypes, "ThinkingLevel") and ("gemini-3" in _mdl_low or "3." in _mdl_low):
                                    _think_cfg = gtypes.ThinkingConfig(thinking_level=gtypes.ThinkingLevel.MINIMAL)
                                elif "2.5" in _mdl_low:
                                    _think_cfg = gtypes.ThinkingConfig(thinking_budget=0)
                            gen_cfg = gtypes.GenerateContentConfig(
                                response_mime_type="application/json",
                                **({"thinking_config": _think_cfg} if _think_cfg is not None else {}),
                            )
                            resp = c_try.models.generate_content(model=mdl_cand, contents=contents, config=gen_cfg)
                        except Exception as cfg_err:
                            err_s = str(cfg_err)
                            if "404" in err_s or "NOT_FOUND" in err_s or "403" in err_s or "PERMISSION_DENIED" in err_s:
                                raise
                            # Retry once with plain JSON mime_type (without thinking_config) if model rejects it
                            resp = c_try.models.generate_content(
                                model=mdl_cand,
                                contents=contents,
                                config=gtypes.GenerateContentConfig(response_mime_type="application/json"),
                            )
                        if not hasattr(run_gitd_spatial_extraction, "_last_ok_pair"):
                            run_gitd_spatial_extraction._last_ok_pair = {}
                        run_gitd_spatial_extraction._last_ok_pair[_pref_key] = (mdl_cand, loc_cand)
                        print(f"[GITD_V1] Spatial AI succeeded with model={mdl_cand} location={loc_cand} in {_time.monotonic() - _t_img:.2f}s")
                        break
                    except Exception as pair_err:
                        last_err = pair_err
                        err_s = str(pair_err)
                        if "404" in err_s or "NOT_FOUND" in err_s:
                            print(f"[GITD_V1] Model {mdl_cand} not found in {loc_cand}, trying next candidate...")
                            continue
                        raise
                if resp is None:
                    raise last_err or RuntimeError("No available Gemini model succeeded.")
                txt = (resp.text or "").strip()
                txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.IGNORECASE)
                txt = re.sub(r"\s*```$", "", txt).strip()
                parsed_ai = json.loads(txt)
                ai_mode = "vertex_gemini"
            except Exception as e:
                ai_error_msg = str(e)[:300]
                print(f"[GITD_V1] Gemini Vision extraction fallback triggered: {e}")

        if not parsed_ai or not isinstance(parsed_ai, dict):
            # Deterministic spatial line-block fallback (also invokes GCP Cloud Vision if raw_ocr is empty)
            from ocr_service import extract_plate_structured_metadata, perform_ocr, extract_candidate_proposals
            if not (raw_ocr or "").strip() and image_path and os.path.exists(image_path):
                raw_ocr, _, _ = perform_ocr(image_path, engine="gcp_vision")
            meta_fb = extract_plate_structured_metadata(raw_ocr)
            c_num, y_s, y_e = normalize_period_metadata(meta_fb.get("period"))
            loc_norm = normalize_location_metadata(meta_fb.get("provenance"))
            anns_fb = []
            for idx, obs in enumerate(meta_fb.get("iconographic_annotations") or [], start=1):
                anns_fb.append({
                    "annotation_id": f"ann-{idx:02d}",
                    "annotation_order": idx,
                    "feature_name": obs.split(":", 1)[0].strip()[:40] if ":" in obs else f"Observation {idx}",
                    "original_text": obs,
                    "primary_category": "Sculptural Modelling",
                    "secondary_categories": [],
                    "anatomical_region": "full_figure",
                    "features": [],
                    "text_bounding_box": None,
                    "feature_bounding_box": None,
                    "ocr_confidence": 0.92,
                    "visual_confidence": 0.0,
                    "uncertain_words": [],
                })
            fb_props = extract_candidate_proposals(raw_ocr or "")
            fb_tags = [
                {
                    "term_id": p.get("term_id"),
                    "candidate": p.get("canonical_name"),
                    "category": p.get("category") or "Iconographic Element",
                    "layer": "primary_feature",
                    "relevance_level": "Primary" if (meta_fb.get("study_title") or "").lower() in (p.get("canonical_name") or "").lower() else "Material",
                    "evidence_text": p.get("evidence_snippet") or "",
                    "confidence_score": p.get("confidence") or 0.92,
                    "initial_state": "selected",
                }
                for p in fb_props
            ]
            parsed_ai = {
                "profile_id": GITD_PROFILE_ID,
                "ai_mode": "regex_fallback",
                "ai_error": ai_error_msg or "Gemini Vision client unavailable",
                "series": GITD_SERIES_NAME,
                "object_metadata": {
                    "plate_title": meta_fb.get("study_title") or "Sculptural Study",
                    "object_name": meta_fb.get("study_title") or "Sculptural Study",
                    "divine_form": meta_fb.get("study_title") or "Sculptural Study",
                    "period_original": meta_fb.get("period") or None,
                    "century": c_num,
                    "year_start": y_s,
                    "year_end": y_e,
                    "current_location_original": meta_fb.get("provenance") or None,
                    "current_location": loc_norm,
                    "object_type": "Bronze sculpture",
                    "dynasty": "Chola" if "chola" in (raw_ocr or "").lower() else None,
                    "provenance": None,
                    "accession_number": None,
                    "dimensions": None,
                },
                "annotations": anns_fb,
                "suggested_tags": fb_tags,
                "plate_notes_sections": [
                    {"heading": "Observations", "items": [a["original_text"] for a in anns_fb], "contextual_tags": [t["candidate"] for t in fb_tags[:6]]}
                ] if anns_fb else [],
            }

        # Enforce strict post-processing rules (Section 3: never invent Chola unless in text; normalise period & location)
        obj_meta = parsed_ai.get("object_metadata") or {}
        all_plate_text_check = " ".join(
            [raw_ocr or "", str(obj_meta.get("period_original") or ""), str(obj_meta.get("plate_title") or "")]
            + [str(a.get("original_text") or "") for a in (parsed_ai.get("annotations") or [])]
        )
        if obj_meta.get("dynasty") and str(obj_meta["dynasty"]).lower() not in all_plate_text_check.lower():
            obj_meta["dynasty"] = None
        if not obj_meta.get("century") and obj_meta.get("period_original"):
            c_num, y_s, y_e = normalize_period_metadata(obj_meta.get("period_original"))
            obj_meta["century"] = c_num
            obj_meta["year_start"] = y_s
            obj_meta["year_end"] = y_e
        if not isinstance(obj_meta.get("current_location"), dict) or not obj_meta["current_location"].get("institution"):
            obj_meta["current_location"] = normalize_location_metadata(obj_meta.get("current_location_original"))
        parsed_ai["object_metadata"] = obj_meta

        # Reconcile suggested_tags against master vocabulary (O(1) in-memory lookup)
        reconciled_tags: List[Dict[str, Any]] = []
        seen_keys = set()
        for tg in parsed_ai.get("suggested_tags") or []:
            cand = (tg.get("candidate") or "").strip()
            if not cand:
                continue
            resolved = _fast_resolve_vocab(cand, tg.get("term_id"))
            tid = resolved[0] if resolved else None
            canon_lbl = resolved[1] if resolved else cand
            dedup_key = tid or strip_diacritics(canon_lbl).lower()
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)
            reconciled_tags.append({
                "term_id": tid,
                "canonical_name": canon_lbl,
                "candidate": canon_lbl,
                "iast_name": canon_lbl,
                "aliases": tg.get("aliases") or [],
                "category": tg.get("category") or (resolved[2] if resolved else "Iconographic Element"),
                "layer": tg.get("layer") or "primary_feature",
                "relevance_level": tg.get("relevance_level") or "Material",
                "evidence_snippet": tg.get("evidence_text") or tg.get("evidence_snippet") or "",
                "evidence_text": tg.get("evidence_text") or tg.get("evidence_snippet") or "",
                "confidence": float(tg.get("confidence_score") or tg.get("confidence") or 0.94),
                "initial_state": tg.get("initial_state") or ("selected" if tid else "selected_for_review"),
                "approved": (tg.get("initial_state") or "selected") != "unselected",
            })

        parsed_ai["suggested_tags"] = reconciled_tags
        parsed_ai["profile_version"] = profile["version"] if profile else "1.0"
        parsed_ai["ai_mode"] = ai_mode
        parsed_ai["ai_error"] = ai_error_msg
        parsed_ai["verbatim_spatial_text"] = format_verbatim_spatial_text(parsed_ai.get("annotations") or [])
        parsed_ai["plate_notes_markdown"] = format_plate_notes_markdown(
            obj_meta, parsed_ai.get("plate_notes_sections") or []
        )
        return parsed_ai
    finally:
        conn.close()


def commit_gitd_plate_extraction(
    conn,
    plate_id: str,
    study_id: str,
    extraction: Dict[str, Any],
    actor: str = "admin",
    run_type: str = "upload",
    preserve_approved: bool = True,
    update_study_title: bool = False,
    vocab_cache: Optional[Dict[str, Any]] = None,
    auto_commit: bool = True,
) -> Dict[str, Any]:
    """
    Persists GITD structured object metadata, spatial annotations, categorised Plate Notes,
    controlled plate_taxonomy mappings, processing audit trail, and refreshes search_documents.
    """
    from core_search_schema import reindex_plate_search_document
    from editorial_service import ensure_editorial_columns

    ensure_gitd_schema_and_profile(conn)
    ensure_editorial_columns(conn)

    # Check author-approval lock on reprocessing (Section 18 & 22)
    cur_slide = conn.execute(
        "SELECT slide_title, review_status, content_version FROM study_slides WHERE id = ?;",
        (plate_id,),
    ).fetchone()
    if not cur_slide:
        raise ValueError(f"Plate '{plate_id}' not found in study_slides.")

    if preserve_approved and run_type.startswith("reprocess") and str(cur_slide[1] or "").lower() == "author_locked":
        return {
            "status": "skipped_author_locked",
            "plate_id": plate_id,
            "message": "Skipped because plate has author-locked approved content.",
        }

    obj = extraction.get("object_metadata") or {}
    loc = obj.get("current_location") or {}
    anns = extraction.get("annotations") or []
    notes_sections = extraction.get("plate_notes_sections") or []
    tags = extraction.get("suggested_tags") or []
    prof_ver = str(extraction.get("profile_version") or "1.0")

    # 1. Upsert plate_object_metadata
    conn.execute(
        """
        INSERT INTO plate_object_metadata (
            plate_id, study_id, profile_id, series_name, plate_title, object_name, divine_form,
            period_original, century, year_start, year_end,
            current_location_original, institution, city, state, country,
            object_type, dynasty, provenance, accession_number, dimensions,
            review_status, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved', CURRENT_TIMESTAMP)
        ON CONFLICT (plate_id) DO UPDATE SET
            study_id = EXCLUDED.study_id,
            profile_id = EXCLUDED.profile_id,
            series_name = EXCLUDED.series_name,
            plate_title = EXCLUDED.plate_title,
            object_name = EXCLUDED.object_name,
            divine_form = EXCLUDED.divine_form,
            period_original = EXCLUDED.period_original,
            century = EXCLUDED.century,
            year_start = EXCLUDED.year_start,
            year_end = EXCLUDED.year_end,
            current_location_original = EXCLUDED.current_location_original,
            institution = EXCLUDED.institution,
            city = EXCLUDED.city,
            state = EXCLUDED.state,
            country = EXCLUDED.country,
            object_type = EXCLUDED.object_type,
            dynasty = EXCLUDED.dynasty,
            provenance = EXCLUDED.provenance,
            accession_number = EXCLUDED.accession_number,
            dimensions = EXCLUDED.dimensions,
            updated_at = CURRENT_TIMESTAMP;
        """,
        (
            plate_id,
            study_id,
            GITD_PROFILE_ID,
            GITD_SERIES_NAME,
            obj.get("plate_title"),
            obj.get("object_name"),
            obj.get("divine_form"),
            obj.get("period_original"),
            obj.get("century"),
            obj.get("year_start"),
            obj.get("year_end"),
            obj.get("current_location_original"),
            loc.get("institution"),
            loc.get("city"),
            loc.get("state"),
            loc.get("country"),
            obj.get("object_type") or "Bronze sculpture",
            obj.get("dynasty"),
            obj.get("provenance"),
            obj.get("accession_number"),
            obj.get("dimensions"),
        ),
    )

    # 2. Replace plate_annotations for this plate cleanly
    conn.execute("DELETE FROM plate_annotations WHERE plate_id = ?;", (plate_id,))
    section_tags_by_cat: Dict[str, List[str]] = {}
    for sec in notes_sections:
        h = (sec.get("heading") or "").lower()
        section_tags_by_cat[h] = sec.get("contextual_tags") or []

    for idx, a in enumerate(anns, start=1):
        aid = f"{plate_id}_{a.get('annotation_id') or f'ann_{idx:02d}'}"[:64]
        feats = a.get("features") or []
        ctx_tags = a.get("contextual_tags") or [
            f.get("term") for f in feats if f.get("term") and int(f.get("relevance_tier") or 3) <= 3
        ]
        conn.execute(
            """
            INSERT INTO plate_annotations (
                annotation_id, plate_id, study_id, annotation_order,
                feature_name, original_text, primary_category, secondary_categories_json,
                anatomical_region, features_json, taxonomy_terms_json, contextual_tags_json,
                text_bounding_box_json, feature_bounding_box_json,
                ocr_confidence, visual_confidence, uncertain_flags_json, review_status, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
            """,
            (
                aid,
                plate_id,
                study_id,
                int(a.get("annotation_order") or idx),
                a.get("feature_name") or f"Observation {idx}",
                a.get("original_text") or "",
                a.get("primary_category") or "Sculptural Modelling",
                json.dumps(a.get("secondary_categories") or [], ensure_ascii=False),
                a.get("anatomical_region") or "full_figure",
                json.dumps(feats, ensure_ascii=False),
                json.dumps(a.get("taxonomy_terms") or [], ensure_ascii=False),
                json.dumps(ctx_tags, ensure_ascii=False),
                json.dumps(a["text_bounding_box"]) if a.get("text_bounding_box") else None,
                json.dumps(a["feature_bounding_box"]) if a.get("feature_bounding_box") else None,
                float(a.get("ocr_confidence") or 0.98),
                float(a.get("visual_confidence") or 0.95),
                json.dumps(a.get("uncertain_words") or [], ensure_ascii=False),
                a.get("review_status") or "approved",
            ),
        )

    # 3. Sync plate_taxonomy (replace stale auto-tags with verified GITD evidence-backed tags)
    conn.execute("DELETE FROM plate_taxonomy WHERE plate_id = ?;", (plate_id,))
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    committed_tags: List[str] = []

    cat_to_type_id = {
        "divine form": 1,
        "headgear": 14,
        "hairstyle": 14,
        "abharana": 12,
        "ornamentation": 12,
        "mudra & hasta": 10,
        "asana & sthana": 9,
        "ayudha & attributes": 11,
        "attire": 13,
        "associated figures": 7,
        "decorative motifs": 17,
        "pitha & base": 17,
        "vahana": 15,
        "iconometry & proportions": 16,
        "material & technique": 18,
        "craftsmanship & detailing": 18,
        "period & style": 5,
        "location & collection": 20,
    }

    for tg in tags:
        if tg.get("approved") is False or tg.get("initial_state") == "unselected":
            continue
        cand = (tg.get("canonical_name") or tg.get("candidate") or "").strip()
        if not cand:
            continue
        resolved = _resolve_term_in_vocab(conn, cand, tg.get("term_id"), vocab_cache=vocab_cache)
        if resolved:
            tid, canon_name, _ = resolved
        else:
            # Create controlled term cleanly without duplicates
            slug_clean = re.sub(r"[^a-z0-9]+", "-", strip_diacritics(cand).lower()).strip("-")
            if not slug_clean:
                continue
            tid = f"t_gitd_{slug_clean.replace('-', '_')}"[:48]
            cat_l = (tg.get("category") or "").strip().lower()
            ttype = cat_to_type_id.get(cat_l, 3)
            if not conn.execute("SELECT 1 FROM taxonomy_terms WHERE id = ?;", (tid,)).fetchone():
                try:
                    conn.execute(
                        """
                        INSERT INTO taxonomy_terms (
                            id, taxonomy_type_id, canonical_name, iast_name, slug, is_active
                        ) VALUES (?, ?, ?, ?, ?, TRUE);
                        """,
                        (tid, ttype, cand, cand, slug_clean),
                    )
                except Exception:
                    conn.execute(
                        """
                        INSERT INTO taxonomy_terms (
                            id, taxonomy_type_id, canonical_name, iast_name, slug, is_active
                        ) VALUES (?, ?, ?, ?, ?, TRUE) ON CONFLICT (id) DO NOTHING;
                        """,
                        (tid, ttype, cand, cand, f"{slug_clean}-{uuid.uuid4().hex[:4]}"),
                    )
            for al_str in set([cand, strip_diacritics(cand)] + list(tg.get("aliases") or [])):
                if al_str and len(al_str.strip()) >= 2:
                    al_id = f"al_{tid}_{re.sub(r'[^a-z0-9]+', '_', strip_diacritics(al_str).lower()).strip('_')}"[:64]
                    try:
                        conn.execute(
                            "INSERT INTO term_aliases (id, term_id, alias, alias_type, is_searchable) VALUES (?, ?, ?, 'synonym', TRUE) ON CONFLICT (id) DO NOTHING;",
                            (al_id, tid, al_str.strip()),
                        )
                    except Exception:
                        pass
            canon_name = cand
            if vocab_cache is not None:
                entry_new = (tid, canon_name, tg.get("category") or "Iconographic Element")
                vocab_cache["by_id"][tid] = entry_new
                for al_str in set([cand, strip_diacritics(cand)] + list(tg.get("aliases") or [])):
                    if al_str:
                        nk = re.sub(r"[\s\-–—]+", " ", strip_diacritics(al_str).lower()).strip()
                        if nk:
                            vocab_cache["by_norm"][nk] = entry_new

        rel_lvl = tg.get("relevance_level") or "Material"
        if rel_lvl not in ("Primary", "Material", "Supporting"):
            rel_lvl = "Material"
        ev_txt = (tg.get("evidence_text") or tg.get("evidence_snippet") or cand)[:220]
        conf = float(tg.get("confidence") or tg.get("confidence_score") or 0.95)
        pt_id = f"pt_{plate_id}_{tid}"[:64]
        conn.execute(
            """
            INSERT INTO plate_taxonomy (
                id, plate_id, study_id, term_id, relevance_level,
                evidence_type, evidence_text, confidence_score, review_status, reviewed_at
            ) VALUES (?, ?, ?, ?, ?, 'Text', ?, ?, 'Approved', ?)
            ON CONFLICT (id) DO UPDATE SET
                relevance_level = EXCLUDED.relevance_level,
                evidence_text = EXCLUDED.evidence_text,
                confidence_score = EXCLUDED.confidence_score,
                review_status = 'Approved',
                reviewed_at = EXCLUDED.reviewed_at;
            """,
            (pt_id, plate_id, study_id, tid, rel_lvl, ev_txt, conf, now_utc),
        )
        if canon_name not in committed_tags:
            committed_tags.append(canon_name)

    # 4. Update study_slides editorial fields cleanly (keep slide_title as pure sculptural subject so Tier 1 vs Tier 2 metadata calibration stays crisp!)
    divine_title = (obj.get("plate_title") or obj.get("divine_form") or obj.get("object_name") or cur_slide[0] or "Sculptural Study").strip()
    period_s = (obj.get("period_original") or "").strip()
    loc_s = (loc.get("institution") or obj.get("current_location_original") or "").strip()
    city_state = ", ".join(filter(None, [loc.get("city"), loc.get("state")]))
    loc_display = f"{loc_s}{(', ' + loc.get('state')) if loc_s and loc.get('state') and loc.get('state').lower() not in loc_s.lower() else ''}" if loc_s else city_state

    full_slide_title = divine_title
    subtitle_parts = ["God is in the Details"]
    if period_s:
        subtitle_parts.append(period_s)
    if loc_s:
        subtitle_parts.append(loc_s)
    study_subtitle = " · ".join(subtitle_parts)

    overview_parts = [f"Annotated sculptural study of {divine_title}"]
    if period_s:
        overview_parts.append(f"dated to the {period_s}")
    if loc_display:
        overview_parts.append(f"currently housed in {loc_display}")
    overview_txt = ", ".join(overview_parts) + "."

    verbatim_txt = extraction.get("verbatim_spatial_text") or format_verbatim_spatial_text(anns)
    notes_md = extraction.get("plate_notes_markdown") or format_plate_notes_markdown(obj, notes_sections)
    next_ver = int(cur_slide[2] or 1) + 1

    conn.execute(
        """
        UPDATE study_slides
        SET slide_title = ?,
            caption = ?,
            cleaned_text = ?,
            plate_text = ?,
            overview = ?,
            additional_notes = ?,
            iconographic_tags = ?,
            ai_draft_notes = ?,
            review_status = 'reviewed',
            last_reviewed_at = ?,
            content_version = ?
        WHERE id = ?;
        """,
        (
            full_slide_title,
            overview_txt,
            verbatim_txt,
            verbatim_txt,
            overview_txt,
            notes_md,
            json.dumps(committed_tags[:14], ensure_ascii=False),
            json.dumps({"profile_id": GITD_PROFILE_ID, "version": prof_ver, "sections": notes_sections}, ensure_ascii=False),
            now_utc,
            next_ver,
            plate_id,
        ),
    )

    if update_study_title:
        conn.execute(
            "UPDATE studies SET title = ?, subtitle = ?, summary_markdown = ? WHERE id = ?;",
            (
                full_slide_title,
                study_subtitle,
                overview_txt,
                study_id,
            ),
        )

    # 5. Record processing audit trail
    run_id = f"run_{uuid.uuid4().hex[:12]}"
    conn.execute(
        """
        INSERT INTO ocr_processing_runs (
            run_id, profile_id, profile_version, plate_id, study_id,
            run_type, status, preserved_approved, summary_json, created_by
        ) VALUES (?, ?, ?, ?, ?, ?, 'completed', ?, ?, ?);
        """,
        (
            run_id,
            GITD_PROFILE_ID,
            prof_ver,
            plate_id,
            study_id,
            run_type,
            bool(preserve_approved),
            json.dumps({
                "plate_title": full_slide_title,
                "annotations_count": len(anns),
                "tags_committed": len(committed_tags),
            }, ensure_ascii=False),
            actor,
        ),
    )

    # 6. Refresh search_documents GIN index
    reindex_plate_search_document(conn, plate_id)
    if auto_commit:
        conn.commit()

    return {
        "status": "success",
        "run_id": run_id,
        "plate_id": plate_id,
        "study_id": study_id,
        "slide_title": full_slide_title,
        "annotations_count": len(anns),
        "tags_committed": committed_tags,
    }


def _safe_json(val: Any, default: Any) -> Any:
    if val is None:
        return default
    if isinstance(val, (list, dict)):
        return val
    if isinstance(val, str):
        try:
            return json.loads(val)
        except Exception:
            return default
    return default


def get_plate_gitd_bundle(conn, plate_id: str) -> Dict[str, Any]:
    """Fetches structured object_metadata, spatial annotations, and categorised Plate Notes for the viewer."""
    ensure_gitd_schema_and_profile(conn)
    meta_row = conn.execute(
        """
        SELECT profile_id, series_name, plate_title, object_name, divine_form,
               period_original, century, year_start, year_end,
               current_location_original, institution, city, state, country,
               object_type, dynasty, provenance, accession_number, dimensions
        FROM plate_object_metadata
        WHERE plate_id = ? LIMIT 1;
        """,
        (plate_id,),
    ).fetchone()

    ann_rows = conn.execute(
        """
        SELECT annotation_id, annotation_order, feature_name, original_text,
               primary_category, secondary_categories_json, anatomical_region,
               features_json, contextual_tags_json, text_bounding_box_json,
               feature_bounding_box_json, ocr_confidence, visual_confidence, review_status
        FROM plate_annotations
        WHERE plate_id = ?
        ORDER BY annotation_order ASC;
        """,
        (plate_id,),
    ).fetchall()

    if not meta_row and not ann_rows:
        return {"has_gitd_data": False, "object_metadata": None, "annotations": [], "sections": []}

    object_meta = None
    if meta_row:
        object_meta = {
            "profile_id": meta_row[0],
            "series_name": meta_row[1],
            "plate_title": meta_row[2],
            "object_name": meta_row[3],
            "divine_form": meta_row[4],
            "period_original": meta_row[5],
            "century": meta_row[6],
            "year_start": meta_row[7],
            "year_end": meta_row[8],
            "current_location_original": meta_row[9],
            "institution": meta_row[10],
            "city": meta_row[11],
            "state": meta_row[12],
            "country": meta_row[13],
            "object_type": meta_row[14],
            "dynasty": meta_row[15],
            "provenance": meta_row[16],
            "accession_number": meta_row[17],
            "dimensions": meta_row[18],
        }

    annotations = []
    for r in ann_rows:
        annotations.append({
            "annotation_id": r[0],
            "annotation_order": r[1],
            "feature_name": r[2],
            "original_text": r[3],
            "primary_category": r[4],
            "secondary_categories": _safe_json(r[5], []),
            "anatomical_region": r[6],
            "features": _safe_json(r[7], []),
            "contextual_tags": _safe_json(r[8], []),
            "text_bounding_box": _safe_json(r[9], None),
            "feature_bounding_box": _safe_json(r[10], None),
            "ocr_confidence": r[11],
            "visual_confidence": r[12],
            "review_status": r[13],
        })

    # Also read parsed sections from ai_draft_notes if stored
    sections = []
    try:
        dn_row = conn.execute("SELECT ai_draft_notes FROM study_slides WHERE id = ?;", (plate_id,)).fetchone()
        if dn_row and dn_row[0]:
            dn_obj = _safe_json(dn_row[0], {})
            if isinstance(dn_obj, dict):
                sections = dn_obj.get("sections") or []
    except Exception:
        pass

    return {
        "has_gitd_data": True,
        "object_metadata": object_meta,
        "annotations": annotations,
        "sections": sections,
    }


def is_series_ongoing(conn, series_id: Optional[int]) -> bool:
    """
    Returns True if the given series has `study_status = 'ongoing'` (defaulting to 'ongoing' when unset).
    All Ongoing studies use chronological numbering (0001..9999 in backend; 001..999 then 4-digit in UI)
    and reverse-chronological display (newest first).
    """
    if not series_id:
        return False
    try:
        row = conn.execute(
            "SELECT COALESCE(study_status, 'ongoing') FROM series WHERE id = ?",
            (int(series_id),),
        ).fetchone()
        if not row:
            return False
        return str(row[0] or "ongoing").strip().lower() == "ongoing"
    except Exception:
        return int(series_id) == GITD_SERIES_ID


def format_backend_plate_number(num: int) -> str:
    """
    Canonical 4-digit backend storage format ('Plate 0001' .. 'Plate 9999') so lexicographic
    and numeric SQL ordering remain strictly monotonic up to 9,999+ plates.
    """
    n = max(1, int(num))
    width = max(4, len(str(n)))
    return f"Plate {n:0{width}d}"


def format_display_plate_number(num: int, total: int = 0) -> str:
    """
    Frontend display format: 3 digits ('Plate 001' .. 'Plate 999') until count exceeds 999,
    then automatically 4+ digits ('Plate 0001' .. 'Plate 1000' .. 'Plate 9999').
    """
    n = max(1, int(num))
    t = max(0, int(total or 0))
    width = max(4, len(str(max(n, t)))) if (n > 999 or t > 999) else 3
    return f"Plate {n:0{width}d}"


def normalize_plate_label_for_display(label: Optional[str], total: int = 0) -> str:
    """
    Converts backend 4-digit 'Plate 0133' into 3-digit 'Plate 133' when <= 999,
    and preserves 4+ digits ('Plate 1000') once > 999. Non-plate labels pass through untouched.
    """
    raw = str(label or "").strip()
    if not raw:
        return ""
    m = re.match(r"^plate\s+(\d+)\s*$", raw, flags=re.I)
    if m:
        return format_display_plate_number(int(m.group(1)), total=total)
    return raw


def next_ongoing_plate_number(conn, series_id: int) -> int:
    """
    Returns the next sequential chronological plate number for any Ongoing series (1..9999+).
    Oldest plate is 1; newest existing plate is MAX(number); next uploaded plate receives MAX + 1.
    """
    sid = int(series_id)
    rows = conn.execute(
        """
        SELECT st.study_number
        FROM studies st
        WHERE st.series_id = ?
        """,
        (sid,),
    ).fetchall()
    slide_cnt_row = conn.execute(
        """
        SELECT COUNT(*)
        FROM study_slides sl
        JOIN studies st ON st.id = sl.study_id
        WHERE st.series_id = ?
        """,
        (sid,),
    ).fetchone()
    total_slides = int(slide_cnt_row[0] or 0) if slide_cnt_row else 0
    max_num = 0
    for r in rows or []:
        raw = str(r[0] or "").strip()
        m = re.search(r"(\d+)\s*$", raw)
        if m:
            max_num = max(max_num, int(m.group(1)))
    return max(total_slides, max_num) + 1


def next_gitd_plate_number(conn) -> int:
    """Backwards-compatible alias for Series #9 (God is in the Details)."""
    return next_ongoing_plate_number(conn, GITD_SERIES_ID)


def to_roman_lower(n: int) -> str:
    """Formats a 1-based front-matter folio index in book-style lowercase Roman numerals (i, ii, iii, iv...)."""
    vals = [
        (100, "c"), (90, "xc"), (50, "l"), (40, "xl"),
        (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"),
    ]
    out: List[str] = []
    rem = max(1, int(n))
    for v, sym in vals:
        while rem >= v:
            out.append(sym)
            rem -= v
    return "".join(out)


def to_roman_upper(n: int) -> str:
    return to_roman_lower(n).upper()


def infer_completed_front_matter_labels(ordered_plates: List[Dict[str, Any]]) -> List[Optional[str]]:
    """
    For a Completed monograph/study (Title, Brief description, Table of Contents [1..X cards]),
    identifies all introductory front-matter slides up through the last Table of Contents slide
    (plus any immediately adjacent Overview/Scope slide) so actual study content plates begin
    at Plate 001 right after the front matter.

    Returns a list parallel to `ordered_plates`:
      - Front-matter string label (e.g. 'Title Page', 'Overview', 'Contents', 'Contents I'..'Contents IV')
      - None for content plates (which get numbered Plate 001, Plate 002, ...).
    """
    n = len(ordered_plates)
    if n == 0:
        return []

    toc_flags: List[bool] = []
    intro_flags: List[bool] = []
    explicit_fm: List[bool] = []

    toc_re = re.compile(
        r"\b(table\s+of\s+contents|alphabetical\s+index|contents\s*(?:part|\(|i\b|1\b|:|\n|$))\b",
        flags=re.I,
    )
    intro_re = re.compile(
        r"\b(introduction|foundations|scope|overview|brief\s+description|foreword|preface|about\s+this\s+series|alphabetical\s+reference)\b",
        flags=re.I,
    )

    for idx, p in enumerate(ordered_plates):
        if bool(p.get("is_front_matter")) or bool(p.get("vision_is_front_matter")):
            explicit_fm.append(True)
        else:
            explicit_fm.append(False)
        title = str(p.get("slide_title") or p.get("vision_title") or "").strip()
        blob = f"{title}\n{p.get('raw_ocr') or ''}\n{p.get('cleaned_ocr') or ''}"
        is_toc = bool(toc_re.search(blob)) or ("table of contents" in blob.lower())
        is_intro = bool(intro_re.search(title)) or (idx < 4 and bool(intro_re.search(blob)))
        toc_flags.append(is_toc)
        intro_flags.append(is_intro)

    # Find last ToC or explicit front-matter slide in the introductory prefix (first half / up to 25 slides)
    scan_limit = min(n - 1, max(3, min(25, n - 1))) if n > 1 else 0
    last_fm_idx = -1
    for idx in range(scan_limit):
        if toc_flags[idx] or explicit_fm[idx]:
            last_fm_idx = idx

    # Include an immediately following Overview/Scope slide if placed right after ToC (as in Dictionary of Iconography)
    if last_fm_idx >= 0 and (last_fm_idx + 1) < (n - 1) and intro_flags[last_fm_idx + 1]:
        last_fm_idx += 1

    # Fallback when OCR text on Title/Description/ToC slides was graphic-only: check contiguous leading intro slides
    if last_fm_idx < 0 and n > 2:
        idx = 0
        while idx < min(6, n - 1) and (idx == 0 or intro_flags[idx] or explicit_fm[idx]):
            if idx > 0 or intro_flags[0] or explicit_fm[0]:
                last_fm_idx = idx
            idx += 1

    if last_fm_idx < 0:
        return [None] * n

    # Build clean book-style labels for indices 0..last_fm_idx
    toc_indices = [i for i in range(last_fm_idx + 1) if toc_flags[i] and i > 0]
    labels: List[Optional[str]] = [None] * n
    toc_counter = 0
    seen_overview = False
    for i in range(last_fm_idx + 1):
        custom_lbl = str(ordered_plates[i].get("front_matter_label") or "").strip()
        if custom_lbl:
            labels[i] = custom_lbl
        elif i == 0 and not toc_flags[i]:
            labels[i] = "Title Page"
        elif i in toc_indices:
            toc_counter += 1
            labels[i] = "Contents" if len(toc_indices) == 1 else f"Contents {to_roman_upper(toc_counter)}"
        elif not seen_overview:
            seen_overview = True
            labels[i] = "Overview"
        else:
            toc_counter += 1
            labels[i] = "Contents" if (last_fm_idx - 1) <= 1 else f"Contents {to_roman_upper(toc_counter)}"
    return labels


def next_completed_content_plate_number(conn, series_id: int) -> int:
    """Returns next 1-based content plate number (excluding front-matter slides) for a Completed series."""
    sid = int(series_id)
    cnt_row = conn.execute(
        """
        SELECT COUNT(*)
        FROM study_slides sl
        JOIN studies st ON st.id = sl.study_id
        WHERE st.series_id = ? AND COALESCE(sl.is_front_matter, FALSE) = FALSE
        """,
        (sid,),
    ).fetchone()
    content_cnt = int(cnt_row[0] or 0) if cnt_row else 0
    rows = conn.execute(
        "SELECT study_number FROM studies WHERE series_id = ?",
        (sid,),
    ).fetchall()
    max_num = 0
    for r in rows or []:
        raw = str(r[0] or "").strip()
        if raw.lower().startswith("front matter"):
            continue
        m = re.search(r"^plate\s+(\d+)\s*$", raw, flags=re.I)
        if m:
            max_num = max(max_num, int(m.group(1)))
    return max(content_cnt, max_num) + 1

