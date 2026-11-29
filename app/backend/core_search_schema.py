import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


# All 20 controlled taxonomy classification groups (Sections 5 & 6)
_TAXONOMY_GROUPS: List[Tuple[int, str, str, str]] = [
    (1, "divinity", "Divinity", "Primary and secondary divine figures"),
    (2, "form", "Iconographic Form", "Specific identifiable iconographic forms"),
    (3, "iconographic_element", "Iconographic Element", "Attributes, gestures, postures, anatomical traits"),
    (4, "place", "Place & Temple", "Geographical and temple sites"),
    (5, "period_dynasty", "Period & Dynasty", "Historical and sculptural era"),
    (6, "source_reference", "Textual Source", "Classical shastra and agamic texts"),
    (7, "mythological_character", "Mythological Character", "Celestial beings, attendants, sages, mythical figures"),
    (8, "mythological_narrative", "Mythological Narrative", "Puranic and epic iconographic narratives"),
    (9, "asana_sthana", "Asana & Sthana", "Postures, stances, and bodily flexions"),
    (10, "mudra_hasta", "Mudra & Hasta", "Hand gestures and ritual poses"),
    (11, "ayudha_attributes", "Ayudha & Attributes", "Weapons, musical instruments, and ritual emblems"),
    (12, "abharana", "Abharana", "Traditional sculptural ornamentation and jewellery"),
    (13, "attire", "Attire", "Garments and sacred drapery"),
    (14, "headgear_hairstyle", "Headgear & Hairstyle", "Crowns, makutas, and matted hair arrangements"),
    (15, "vahana", "Vahana", "Sacred mounts of divinities"),
    (16, "iconometry", "Iconometry", "Talamana, angula, and sutra proportional canons"),
    (17, "sculptural_element", "Sculptural Element", "Pedestals, aureoles, and structural components"),
    (18, "material_technique", "Material & Technique", "Panchaloha, bronze, stone, and casting methods"),
    (19, "author_scholar", "Author & Scholar", "Modern and classical iconography scholars"),
    (20, "museum_collection", "Museum & Collection", "Museums and institutional collections"),
]


# Extended controlled master vocabulary (Sections 4, 6, 7, 11)
# (id, type_id, parent_id, canonical_name, iast_name, slug, aliases[(alias, alias_type)], match_patterns, default_level)
_MASTER_VOCABULARY: List[Tuple[str, int, Optional[str], str, str, str, List[Tuple[str, str]], List[str], str]] = [
    # Mythological Characters & Narratives (Apsaras working example + Mythics)
    ("t_apsaras", 7, "t_celestial_beings", "Apsaras", "Apsaras", "apsaras",
     [("Celestial maidens", "english_equivalent"), ("Maidens of water", "english_equivalent"),
      ("Celestial nymphs", "english_equivalent"), ("Apsarases", "spelling_variant")],
     [r"\bapsaras(?:es)?\b", r"\bmaidens of water\b", r"\bcelestial\s+(?:maidens|damsels|nymphs)\b"], "Primary"),
    ("t_rambha", 7, "t_apsaras", "Rambha", "Rambhā", "rambha",
     [("Rambha", "spelling_variant")], [r"\brambha\b", r"\brambhā\b"], "Supporting"),
    ("t_menaka", 7, "t_apsaras", "Menaka", "Menakā", "menaka",
     [("Menaka", "spelling_variant")], [r"\bmenaka\b", r"\bmenakā\b"], "Supporting"),
    ("t_urvasi", 7, "t_apsaras", "Urvasi", "Urvaśī", "urvasi",
     [("Urvashi", "spelling_variant"), ("Urvasī", "transliteration")], [r"\burvasi\b", r"\burvaśī\b", r"\burvasī\b", r"\burvashi\b"], "Supporting"),
    ("t_tilottama", 7, "t_apsaras", "Tilottama", "Tilottamā", "tilottama",
     [("Tilottamā", "transliteration")], [r"\btilottama\b", r"\btilottamā\b"], "Supporting"),
    ("t_gandharva", 7, "t_celestial_beings", "Gandharva", "Gandharva", "gandharva",
     [("Gandharvas", "spelling_variant"), ("Celestial musicians", "english_equivalent")],
     [r"\bgandharvas?\b"], "Primary"),
    ("t_kinnara", 7, "t_celestial_beings", "Kinnara", "Kinnara", "kinnara",
     [("Kinnaras", "spelling_variant")], [r"\bkinnaras?\b"], "Primary"),
    ("t_yaksha", 7, "t_celestial_beings", "Yaksha", "Yakṣa", "yaksha",
     [("Yaksa", "transliteration"), ("Yakshi", "related"), ("Yaksini", "related")],
     [r"\byakshas?\b", r"\byaksas?\b", r"\byakshi(?:ni)?\b", r"\byaksi(?:ni)?\b"], "Primary"),
    ("t_samudra_manthana", 8, None, "Samudra Manthana", "Samudra Manthana", "samudra-manthana",
     [("Churning of the ocean", "english_equivalent"), ("Ocean churning", "english_equivalent")],
     [r"\bsamudra\s*manthana\b", r"\bchurned\s+for\s+the\s+sake\s+of\s+ambrosia\b", r"\bchurning\s+of\s+the\s+ocean\b"], "Material"),

    # Postures & Dance
    ("t_dance_postures", 9, "t_asana_group", "Dance Postures", "Nṛtta", "dance-postures",
     [("Dance posture", "spelling_variant"), ("Dancing posture", "english_equivalent"),
      ("Skilled dancers", "english_equivalent"), ("Karana", "related")],
     [r"\bdance\s+postures?\b", r"\bskilled\s+dancers?\b", r"\bnrtta\b", r"\bnṛtta\b"], "Material"),
    ("t_prostrate_crouching", 9, "t_asana_group", "Prostrate & Crouching Posture", "Śayana / Crouching", "prostrate-crouching",
     [("Lying prostrate", "english_equivalent"), ("Crouching", "english_equivalent"), ("Prostrate posture", "english_equivalent")],
     [r"\blying\s+prostrate\b", r"\bcrouching\b", r"\bprostrate\b"], "Material"),
    ("t_apasmara", 7, "t_celestial_beings", "Apasmara-purusa", "Apasmāra-puruṣa", "apasmara-purusa",
     [("Apasmara", "spelling_variant"), ("Muyalaka", "synonym"), ("Dwarf of Ignorance", "english_equivalent")],
     [r"\bapasm[aā]ra(?:[\s-]*puru[sṣ]a)?\b", r"\bmuyalaka\b"], "Primary"),
    ("t_demon_mythical", 7, "t_celestial_beings", "Mythical Being & Demon", "Asura / Rākṣasa", "mythical-being-demon",
     [("Demon", "english_equivalent"), ("Mythical being", "english_equivalent"), ("Mythical beings", "english_equivalent"), ("Dwarf", "english_equivalent")],
     [r"\bdemon(?:ess)?\b", r"\bmythical\s+beings?\b", r"\bdwarf\b"], "Material"),
    ("t_ananda_tandava", 2, "t_divine_forms_group", "Ananda-tandava", "Ānanda-tāṇḍava", "ananda-tandava",
     [("Urdhva-tandava", "related"), ("Cosmic Dance", "english_equivalent")],
     [r"\b[aā]nanda[\s-]*t[aā]ndava\b", r"\b[uū]rdhva[\s-]*t[aā]ndava\b"], "Supporting"),
    ("t_sarpa_mudra", 10, "t_mudra_group", "Sarpa Mudra", "Sarpa Mudrā", "sarpa-mudra",
     [("Snake gesture", "english_equivalent")],
     [r"\bsarpa[\s-]*mudr[aā]\b", r"\bgesture\s+of\s+a\s+snake\b"], "Material"),
    ("t_serpent_naga", 11, "t_ayudha_group", "Serpent (Naga)", "Sarpa / Nāga", "serpent-naga",
     [("Serpent", "english_equivalent"), ("Snake", "english_equivalent"), ("Naga", "synonym")],
     [r"\bserpents?\b", r"\bn[aā]gas?\b", r"\bsarpa\b"], "Material"),
    ("t_jatabhara", 14, "t_headgear_group", "Jatabhara", "Jaṭābhāra", "jatabhara",
     [("Jata-bhara", "spelling_variant"), ("Matted hair arrangement", "english_equivalent")],
     [r"\bjat[aā][\s-]*bh[aā]ra\b"], "Material"),
    ("t_udara_bandha", 12, "t_abharana_group", "Udara-bandha", "Udara-bandha", "udara-bandha",
     [("Udarabandha", "spelling_variant"), ("Waistband", "english_equivalent")],
     [r"\budara[\s-]*bandha\b", r"\bwaist[\s-]*band\b"], "Material"),
    ("t_kanthi", 12, "t_abharana_group", "Kanthi (Broad Necklace)", "Kaṇṭhī", "kanthi",
     [("Broad necklace", "english_equivalent"), ("Necklace", "english_equivalent")],
     [r"\bkanth[iī]\b", r"\bbroad\s+neck[\s-]*lace\b"], "Material"),
    ("t_catustala", 16, "t_talamana", "4-Tala (Catustala)", "Catuṣtāla", "catustala-4-tala",
     [("4-tala", "spelling_variant"), ("4-tala pramana", "spelling_variant"), ("Chatushtala", "spelling_variant")],
     [r"\b4[\s-]*t[aā]la\b", r"\bcatu[sṣ][\s-]*t[aā]la\b"], "Material"),
    ("t_padmapitha", 17, "t_pitha", "Padmapitha (Lotus Pedestal)", "Padmapīṭha", "padmapitha",
     [("Lotus pedestal", "english_equivalent"), ("Lotus-pedestal", "spelling_variant")],
     [r"\bpadma[\s-]*p[iī][tṭ]ha\b", r"\blotus[\s-]*pedestal\b"], "Material"),
    ("t_samapada", 9, "t_asana_group", "Samapada", "Samapāda", "samapada",
     [("Samabhanga", "synonym")], [r"\bsamapada\b", r"\bsamapāda\b", r"\bsamabhanga\b"], "Material"),

    # Ayudha & Musical / Ritual Attributes (Section 4 & 7)
    ("t_musical_instruments", 11, "t_ayudha_group", "Musical Instruments", "Vādya", "musical-instruments",
     [("Musical instrument", "spelling_variant"), ("Vadya", "transliteration")],
     [r"\bmusical\s+instruments?\b"], "Material"),
    ("t_vina", 11, "t_musical_instruments", "Vina", "Vīṇā", "vina",
     [("Veena", "spelling_variant"), ("Vīṇā", "transliteration"), ("Sarita", "synonym")],
     [r"\bvina\b", r"\bveena\b", r"\bvīṇā\b"], "Supporting"),
    ("t_camara", 11, "t_ayudha_group", "Camara", "Cāmara", "camara",
     [("Chamara", "spelling_variant"), ("Cāmara", "transliteration"), ("Fly whisk", "english_equivalent"), ("Fly-whisk", "english_equivalent")],
     [r"\bcamara\b", r"\bchamara\b", r"\bcāmara\b", r"\bfly[\s-]*whisk\b"], "Supporting"),
    ("t_sarika", 11, "t_ayudha_group", "Sarika", "Śārikā", "sarika",
     [("Parrot", "english_equivalent"), ("Suka", "synonym"), ("Kili", "synonym")],
     [r"\bsarika\b", r"\bśārikā\b", r"\bparrot\b"], "Supporting"),
    ("t_flute_drum", 11, "t_musical_instruments", "Flute & Drum", "Veṇu & Mṛdaṅga", "flute-drum",
     [("Flute", "english_equivalent"), ("Venu", "transliteration"), ("Murali", "synonym"), ("Drum", "english_equivalent"), ("Mridanga", "transliteration")],
     [r"\bflute\b", r"\bvenu\b", r"\bmurali\b", r"\bdrum\b", r"\bmridanga\b"], "Supporting"),

    # Abharana Hierarchy (Section 6 & 7)
    ("t_ear_ornaments", 12, "t_abharana_group", "Ear Ornaments", "Karṇa-bhūṣaṇa", "ear-ornaments",
     [("Ear ornament", "spelling_variant"), ("Earrings", "english_equivalent")],
     [r"\bear\s+ornaments?\b", r"\bearrings?\b"], "Material"),
    ("t_makara_kundala", 12, "t_ear_ornaments", "Makara-kundala", "Makara-kuṇḍala", "makara-kundala",
     [("Makarakundala", "spelling_variant"), ("Makara Kundala", "spelling_variant"), ("Makara-kuṇḍala", "transliteration")],
     [r"\bmakara[\s-]*kundala\b", r"\bmakara[\s-]*kuṇḍala\b"], "Material"),
    ("t_patra_kundala", 12, "t_ear_ornaments", "Patra-kundala", "Patra-kuṇḍala", "patra-kundala",
     [("Patrakundala", "spelling_variant")], [r"\bpatra[\s-]*kundala\b"], "Material"),
    ("t_arm_ornaments", 12, "t_abharana_group", "Arm Ornaments", "Bāhu-bhūṣaṇa", "arm-ornaments",
     [("Armlets", "english_equivalent"), ("Bracelets", "english_equivalent")],
     [r"\barm\s+ornaments?\b", r"\barmlets?\b", r"\bbracelets?\b"], "Material"),
    ("t_keyura", 12, "t_arm_ornaments", "Keyura", "Keyūra", "keyura",
     [("Angada", "synonym"), ("Bahu-valaya", "related")], [r"\bkeyura\b", r"\bkeyūra\b", r"\bangada\b"], "Material"),
    ("t_kankana", 12, "t_arm_ornaments", "Kankana", "Kaṅkaṇa", "kankana",
     [("Valaya", "synonym"), ("Bangle", "english_equivalent")], [r"\bkankana\b", r"\bkaṅkaṇa\b", r"\bvalaya\b"], "Material"),
    ("t_leg_ornaments", 12, "t_abharana_group", "Leg Ornaments", "Pāda-bhūṣaṇa", "leg-ornaments",
     [("Anklets", "english_equivalent"), ("Anklet", "english_equivalent")],
     [r"\bleg\s+ornaments?\b", r"\banklets?\b"], "Material"),
    ("t_nupura", 12, "t_leg_ornaments", "Nupura", "Nūpura", "nupura",
     [("Nūpura", "transliteration"), ("Anklet", "english_equivalent"), ("Padasara", "related")],
     [r"\bnupura\b", r"\bnūpura\b", r"\banklet\b", r"\bpadasara\b"], "Material"),
    ("t_bhringi_pada", 12, "t_leg_ornaments", "Bhringi-pada", "Bhṛṅgi-pāda", "bhringi-pada",
     [("Bhringipada", "spelling_variant")], [r"\bbhringi[\s-]*pada\b"], "Material"),

    # Attire & Headgear (Section 6 & 7)
    ("t_attire_group", 13, None, "Attire", "Vastra", "attire",
     [("Garments", "english_equivalent"), ("Fine garments", "english_equivalent"), ("Vastra", "transliteration"), ("Drapery", "english_equivalent")],
     [r"\battire\b", r"\bgarments?\b", r"\bvastra\b", r"\bdrapery\b", r"\bantariya\b"], "Material"),
    ("t_kaupina", 13, "t_attire_group", "Kaupina", "Kaupīna", "kaupina",
     [("Loin cloth", "english_equivalent")], [r"\bkaupina\b", r"\bkaupīna\b"], "Material"),
    ("t_ardhoruka", 13, "t_attire_group", "Ardhoruka", "Ardhoruka", "ardhoruka",
     [], [r"\bardhoruka\b"], "Material"),
    ("t_headgear_group", 14, None, "Headgear & Hairstyle", "Makuṭa & Keśa", "headgear-hairstyle",
     [("Crown", "english_equivalent"), ("Crowns", "english_equivalent"), ("Hairstyle", "english_equivalent")],
     [r"\bheadgear\b", r"\bcrowns?\b", r"\bmakuta\b", r"\bmakuṭa\b", r"\bhairstyle\b"], "Material"),
    ("t_jata_makuta", 14, "t_headgear_group", "Jata-makuta", "Jaṭā-makuṭa", "jata-makuta",
     [("Jatamakuta", "spelling_variant"), ("Jata Makuta", "spelling_variant"), ("Jaṭā-makuṭa", "transliteration")],
     [r"\bjata[\s-]*makuta\b", r"\bjaṭā[\s-]*makuṭa\b"], "Material"),
    ("t_kirita_makuta", 14, "t_headgear_group", "Kirita-makuta", "Kirīṭa-makuṭa", "kirita-makuta",
     [("Kiritamakuta", "spelling_variant"), ("Kirita Makuta", "spelling_variant")],
     [r"\bkirita[\s-]*makuta\b", r"\bkirīṭa[\s-]*makuṭa\b"], "Material"),

    # Sculptural Elements, Iconometry, Material & Technique (Strict explicit match only!)
    ("t_siraschakra", 17, None, "Siraschakra", "Śiraścakra", "siraschakra",
     [("Siras Chakra", "spelling_variant"), ("Sirascakra", "transliteration")],
     [r"\bsiras[\s-]*chakra\b", r"\bsiras[\s-]*cakra\b", r"\bśiraścakra\b"], "Material"),
    ("t_pitha", 17, None, "Pitha", "Pīṭha", "pitha",
     [("Pedestal", "english_equivalent"), ("Padmapitha", "related"), ("Bhadrapitha", "related")],
     [r"\bpitha\b", r"\bpīṭha\b", r"\bpedestals?\b"], "Material"),
    ("t_prabhavali", 17, None, "Prabhavali", "Prabhāvalī", "prabhavali",
     [("Prabhamandala", "synonym"), ("Thiruvachi", "synonym"), ("Tiruvacci", "synonym"), ("Aureole", "english_equivalent")],
     [r"\bprabhavali\b", r"\bprabhāvalī\b", r"\bprabhamandala\b", r"\bthiruvachi\b", r"\btiruvācci\b"], "Material"),
    ("t_talamana", 16, None, "Talamana", "Tālamāna", "talamana",
     [("Tala Mana", "spelling_variant"), ("Tālamāna", "transliteration"), ("Iconometry", "english_equivalent")],
     [r"\btalamana\b", r"\btālamāna\b", r"\btala\s+mana\b", r"\biconometr(?:y|ic)\b"], "Material"),
    ("t_panchaloha", 18, None, "Panchaloha", "Pañcaloha", "panchaloha",
     [("Pañcaloha", "transliteration"), ("Five metals", "english_equivalent"), ("Lost-wax casting", "related"), ("Madhuchistavidhana", "related")],
     [r"\bpanchaloha\b", r"\bpañcaloha\b", r"\bfive[\s-]*metal\s+alloy\b", r"\blost[\s-]*wax\b", r"\bmadhuchistavidhana\b"], "Material"),

    # Textual Sources & Scholars (Section 6, 7, 11)
    ("t_silpa_sastra", 6, None, "Silpa-sastra", "Śilpaśāstra", "silpa-sastra",
     [("Shilpa Shastra", "spelling_variant"), ("Silpasastra", "spelling_variant"), ("Śilpaśāstra", "transliteration")],
     [r"\bshilpa[\s-]*shastra\b", r"\bsilpa[\s-]*sastra\b", r"\bśilpa[\s-]*śāstra\b"], "Supporting"),
    ("t_silparatna", 6, "t_silpa_sastra", "Silparatna", "Śilparatna", "silparatna",
     [("Śilparatna", "transliteration")], [r"\bsilparatna\b", r"\bśilparatna\b"], "Supporting"),
    ("t_manasara", 6, "t_silpa_sastra", "Manasara", "Mānasāra", "manasara",
     [("Mānasāra", "transliteration")], [r"\bmanasara\b", r"\bmānasāra\b"], "Supporting"),
    ("t_mayamata", 6, "t_silpa_sastra", "Mayamata", "Mayamata", "mayamata",
     [], [r"\bmayamata\b"], "Supporting"),
    ("t_kashyapa_shilpa", 6, "t_silpa_sastra", "Kashyapa Shilpa Shastra", "Kāśyapa Śilpa Śāstra", "kashyapa-shilpa",
     [("Kasyapa", "spelling_variant")], [r"\bkashyapa\b", r"\bkāśyapa\b", r"\bkasyapa\b"], "Supporting"),
    ("t_sk_ramachandra_rao", 19, None, "S. K. Ramachandra Rao", "S. K. Ramachandra Rao", "sk-ramachandra-rao",
     [("Ramachandra Rao", "spelling_variant"), ("Encyclopedia of Indian Iconography", "related")],
     [r"\bramachandra\s+rao\b"], "Supporting"),
    ("t_ta_gopinatha_rao", 19, None, "T. A. Gopinatha Rao", "T. A. Gopinatha Rao", "ta-gopinatha-rao",
     [("Gopinatha Rao", "spelling_variant"), ("Gopinath Rao", "spelling_variant"), ("Elements of Hindu Iconography", "related")],
     [r"\bgopinath(?:a)?\s+rao\b"], "Supporting"),
]


def _extract_evidence_excerpt(text: str, pattern: str, max_len: int = 160) -> str:
    if not text:
        return ""
    m = re.search(pattern, text, flags=re.IGNORECASE)
    if not m:
        return ""
    start = max(0, m.start() - 45)
    end = min(len(text), m.end() + 75)
    excerpt = re.sub(r"\s+", " ", text[start:end]).strip()
    if start > 0:
        excerpt = "…" + excerpt
    if end < len(text):
        excerpt = excerpt + "…"
    return excerpt[:max_len]


_CORE_SCHEMA_READY = False


def ensure_core_search_schema(conn, force: bool = False) -> Dict[str, Any]:
    """
    Adapts and extends the existing Supabase PostgreSQL schema per Section 13:
    - Expands taxonomy_types (20 groups) and master taxonomy_terms + term_aliases
    - Creates plate_taxonomy (evidence-backed, relevance-classified, review workflow)
    - Creates content_references (bibliographic/textual citations)
    - Creates search_documents with PostgreSQL TSVECTOR + GIN & pg_trgm indexes
    - Creates search_analytics (anonymised search telemetry)
    """
    global _CORE_SCHEMA_READY
    if _CORE_SCHEMA_READY and not force:
        return {"status": "ready"}
    if not force:
        try:
            ok = conn.execute("SELECT 1 FROM search_documents LIMIT 1;").fetchone()
            if ok is not None:
                _CORE_SCHEMA_READY = True
                return {"status": "ready"}
        except Exception:
            pass
    # 1. Ensure pg_trgm extension if permitted
    try:
        conn.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    except Exception:
        pass

    # 2. Expand taxonomy_types with all 20 groups
    for gid, gcode, gname, gdesc in _TAXONOMY_GROUPS:
        exists = conn.execute("SELECT 1 FROM taxonomy_types WHERE id = ?;", (gid,)).fetchone()
        if not exists:
            try:
                conn.execute(
                    "INSERT INTO taxonomy_types (id, code, name, description) VALUES (?, ?, ?, ?);",
                    (gid, gcode, gname, gdesc),
                )
            except Exception:
                pass

    # 3. Create plate_taxonomy table (Section 13 p. 11 exact fields)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS plate_taxonomy (
            id VARCHAR PRIMARY KEY,
            plate_id VARCHAR NOT NULL,
            study_id VARCHAR NOT NULL,
            term_id VARCHAR NOT NULL,
            relevance_level VARCHAR NOT NULL DEFAULT 'Material',
            evidence_type VARCHAR NOT NULL DEFAULT 'Text',
            evidence_text TEXT,
            evidence_region TEXT,
            confidence_score DOUBLE PRECISION DEFAULT 0.90,
            review_status VARCHAR NOT NULL DEFAULT 'Approved',
            reviewed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_plate_taxonomy_plate ON plate_taxonomy (plate_id);",
        "CREATE INDEX IF NOT EXISTS idx_plate_taxonomy_study ON plate_taxonomy (study_id);",
        "CREATE INDEX IF NOT EXISTS idx_plate_taxonomy_term ON plate_taxonomy (term_id);",
        "CREATE INDEX IF NOT EXISTS idx_plate_taxonomy_status ON plate_taxonomy (review_status, relevance_level);",
    ]:
        try:
            conn.execute(idx_sql)
        except Exception:
            pass

    # 4. Create content_references table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS content_references (
            id VARCHAR PRIMARY KEY,
            plate_id VARCHAR NOT NULL,
            study_id VARCHAR NOT NULL,
            reference_type VARCHAR DEFAULT 'textual_source',
            source_name VARCHAR NOT NULL,
            author_name VARCHAR,
            citation_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_content_refs_plate ON content_references (plate_id);",
        "CREATE INDEX IF NOT EXISTS idx_content_refs_study ON content_references (study_id);",
    ]:
        try:
            conn.execute(idx_sql)
        except Exception:
            pass

    # 5. Create search_documents table with PostgreSQL TSVECTOR + GIN index
    conn.execute("""
        CREATE TABLE IF NOT EXISTS search_documents (
            plate_id VARCHAR PRIMARY KEY,
            study_id VARCHAR NOT NULL,
            series_id INTEGER,
            series_name VARCHAR,
            study_number VARCHAR,
            slide_number INTEGER DEFAULT 1,
            is_public BOOLEAN DEFAULT FALSE,
            title_text TEXT DEFAULT '',
            primary_terms_text TEXT DEFAULT '',
            material_terms_text TEXT DEFAULT '',
            supporting_terms_text TEXT DEFAULT '',
            plate_text TEXT DEFAULT '',
            reviewed_notes_text TEXT DEFAULT '',
            references_text TEXT DEFAULT '',
            aliases_text TEXT DEFAULT '',
            search_tsv TSVECTOR,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_search_docs_study ON search_documents (study_id);",
        "CREATE INDEX IF NOT EXISTS idx_search_docs_tsv_gin ON search_documents USING GIN (search_tsv);",
        "CREATE INDEX IF NOT EXISTS idx_search_docs_title_trgm ON search_documents USING GIN (title_text gin_trgm_ops);",
        "CREATE INDEX IF NOT EXISTS idx_tax_terms_name_trgm ON taxonomy_terms USING GIN (canonical_name gin_trgm_ops);",
        "CREATE INDEX IF NOT EXISTS idx_term_aliases_trgm ON term_aliases USING GIN (alias gin_trgm_ops);",
    ]:
        try:
            conn.execute(idx_sql)
        except Exception:
            pass

    # 6. Create search_analytics table (Section 15)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS search_analytics (
            id VARCHAR PRIMARY KEY,
            query_raw VARCHAR,
            query_normalized VARCHAR,
            taxonomy_filter VARCHAR,
            result_count INTEGER DEFAULT 0,
            zero_results BOOLEAN DEFAULT FALSE,
            excessive_results BOOLEAN DEFAULT FALSE,
            clicked_study_id VARCHAR,
            clicked_plate_id VARCHAR,
            latency_ms INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    for idx_sql in [
        "CREATE INDEX IF NOT EXISTS idx_search_analytics_created ON search_analytics (created_at DESC);",
        "CREATE INDEX IF NOT EXISTS idx_search_analytics_qnorm ON search_analytics (query_normalized);",
    ]:
        try:
            conn.execute(idx_sql)
        except Exception:
            pass

    # 7. Seed extended master vocabulary + aliases idempotently
    from gateway_service import ensure_gateway_tables_and_seed
    ensure_gateway_tables_and_seed(conn)

    upserted_vocab = 0
    for tid, ttype, parent_id, cname, iast, slug, aliases, _, _ in _MASTER_VOCABULARY:
        row = conn.execute("SELECT id, parent_id FROM taxonomy_terms WHERE id = ?;", (tid,)).fetchone()
        if not row:
            # Verify parent exists before linking
            valid_parent = parent_id
            if valid_parent:
                p_ok = conn.execute("SELECT 1 FROM taxonomy_terms WHERE id = ?;", (valid_parent,)).fetchone()
                if not p_ok:
                    valid_parent = None
            conn.execute(
                """
                INSERT INTO taxonomy_terms (
                    id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, is_active, display_order
                ) VALUES (?, ?, ?, ?, ?, ?, TRUE, 0);
                """,
                (tid, ttype, valid_parent, cname, iast, slug),
            )
            upserted_vocab += 1
        elif parent_id and not row[1]:
            p_ok = conn.execute("SELECT 1 FROM taxonomy_terms WHERE id = ?;", (parent_id,)).fetchone()
            if p_ok:
                conn.execute("UPDATE taxonomy_terms SET parent_id = ? WHERE id = ?;", (parent_id, tid))

        for al, al_type in aliases:
            al_clean = al.strip()
            if not al_clean:
                continue
            al_exists = conn.execute(
                "SELECT 1 FROM term_aliases WHERE term_id = ? AND LOWER(alias) = LOWER(?);",
                (tid, al_clean),
            ).fetchone()
            if not al_exists:
                al_id = f"al_{tid}_{re.sub(r'[^a-z0-9]+', '_', al_clean.lower()).strip('_')}"[:60]
                try:
                    conn.execute(
                        "INSERT INTO term_aliases (id, term_id, alias, alias_type, is_searchable) VALUES (?, ?, ?, ?, TRUE);",
                        (al_id, tid, al_clean, al_type),
                    )
                except Exception:
                    pass

    # Ensure key Section 7 aliases exist on previously seeded terms (Ganesha, Siva, etc.)
    extra_aliases = [
        ("t_abharana_group", "Ornamentation", "english_equivalent"),
        ("t_abharana_group", "Ornaments", "english_equivalent"),
        ("t_ganesha", "Gaṇeśa", "transliteration"),
        ("t_siva", "Śiva", "transliteration"),
        ("t_asana_group", "Postures", "english_equivalent"),
        ("t_mudra_group", "Hand gestures", "english_equivalent"),
    ]
    for tid, al, al_type in extra_aliases:
        t_ok = conn.execute("SELECT 1 FROM taxonomy_terms WHERE id = ?;", (tid,)).fetchone()
        if not t_ok:
            continue
        exists = conn.execute(
            "SELECT 1 FROM term_aliases WHERE term_id = ? AND LOWER(alias) = LOWER(?);", (tid, al)
        ).fetchone()
        if not exists:
            al_id = f"al_{tid}_{re.sub(r'[^a-z0-9]+', '_', al.lower()).strip('_')}"[:60]
            try:
                conn.execute(
                    "INSERT INTO term_aliases (id, term_id, alias, alias_type, is_searchable) VALUES (?, ?, ?, ?, TRUE);",
                    (al_id, tid, al, al_type),
                )
            except Exception:
                pass

    conn.commit()
    return {"upserted_vocab": upserted_vocab}


def reindex_plate_search_document(conn, plate_id: str) -> bool:
    """
    Rebuilds search_documents row + PostgreSQL weighted TSVECTOR for a single plate.
    Called immediately after any metadata correction, tag approval, or OCR commit.
    """
    row = conn.execute("""
        SELECT sl.id, sl.study_id, st.series_id, ser.name, st.study_number,
               sl.slide_number, COALESCE(sl.is_public, FALSE),
               COALESCE(sl.slide_title, st.title, ''),
               COALESCE(st.title, ''),
               COALESCE(sl.overview, sl.caption, ''),
               COALESCE(sl.plate_text, sl.extracted_ocr_text, ''),
               CASE WHEN LOWER(COALESCE(sl.review_status, 'reviewed')) = 'reviewed'
                    THEN COALESCE(sl.additional_notes, '') ELSE '' END,
               COALESCE(sl.plate_references, '')
        FROM study_slides sl
        JOIN studies st ON st.id = sl.study_id
        LEFT JOIN series ser ON ser.id = st.series_id
        WHERE sl.id = ? LIMIT 1;
    """, (plate_id,)).fetchone()
    if not row:
        return False

    (pid, st_id, ser_id, ser_name, st_num, sl_num, is_pub,
     sl_title, st_title, overview, plate_txt, rev_notes, plate_refs) = row
    try:
        from gitd_profile_service import normalize_plate_label_for_display
        st_num = normalize_plate_label_for_display(st_num)
    except Exception:
        pass

    # Collect ONLY Approved tags at Levels 1-3 (never Incidental or Rejected!)
    tag_rows = conn.execute("""
        SELECT pt.term_id, pt.relevance_level, t.canonical_name, COALESCE(t.iast_name, '')
        FROM plate_taxonomy pt
        JOIN taxonomy_terms t ON t.id = pt.term_id
        WHERE pt.plate_id = ?
          AND LOWER(pt.review_status) = 'approved'
          AND LOWER(pt.relevance_level) IN ('primary', 'material', 'supporting');
    """, (pid,)).fetchall()

    primary_terms, material_terms, supporting_terms = [], [], []
    approved_term_ids = []
    for tid, rlvl, cname, iast in tag_rows:
        approved_term_ids.append(tid)
        label = f"{cname} {iast}".strip()
        rl = (rlvl or "").lower()
        if rl == "primary":
            primary_terms.append(label)
        elif rl == "material":
            material_terms.append(label)
        elif rl == "supporting":
            supporting_terms.append(label)

    # Expand approved term aliases for full-text alias discoverability
    aliases_list: List[str] = []
    if approved_term_ids:
        ph = ",".join(["?"] * len(approved_term_ids))
        al_rows = conn.execute(
            f"SELECT DISTINCT alias FROM term_aliases WHERE term_id IN ({ph}) AND COALESCE(is_searchable, TRUE) = TRUE;",
            approved_term_ids,
        ).fetchall()
        aliases_list = [r[0] for r in al_rows if r[0]]

    # Collect normalized content_references too
    ref_rows = conn.execute(
        "SELECT source_name, COALESCE(author_name, ''), COALESCE(citation_text, '') FROM content_references WHERE plate_id = ?;",
        (pid,),
    ).fetchall()
    extra_refs = " ".join(f"{r[0]} {r[1]} {r[2]}".strip() for r in ref_rows)
    all_refs = f"{plate_refs} {extra_refs}".strip()

    # Include structured plate_object_metadata (GITD & series profiles — strictly omitting null fields!)
    meta_tokens: List[str] = []
    try:
        om = conn.execute(
            """
            SELECT object_name, divine_form, period_original, century, year_start, year_end,
                   current_location_original, institution, city, state, country, object_type, dynasty, provenance
            FROM plate_object_metadata WHERE plate_id = ? LIMIT 1;
            """,
            (pid,),
        ).fetchone()
        if om:
            (o_name, d_form, p_orig, cent, y_s, y_e, loc_orig, inst, city, state, country, o_type, dyn, prov) = om
            for v in (o_name, d_form):
                if v and v not in primary_terms:
                    primary_terms.append(v)
            for v in (p_orig, inst, city, state, country, loc_orig, o_type, dyn, prov):
                if v:
                    meta_tokens.append(str(v))
            if o_type and "bronze" in str(o_type).lower():
                meta_tokens.append("bronzes bronze sculpture")
            if cent:
                meta_tokens.append(f"{cent}th century")
            if y_s and y_e:
                meta_tokens.append(f"{y_s}-{y_e} CE")
    except Exception:
        pass

    # Include structured plate_annotations & multi-concept descriptive features
    ann_texts: List[str] = []
    ann_feature_terms: List[str] = []
    try:
        a_rows = conn.execute(
            """
            SELECT feature_name, original_text, primary_category, secondary_categories_json, features_json
            FROM plate_annotations WHERE plate_id = ? ORDER BY annotation_order ASC;
            """,
            (pid,),
        ).fetchall()
        for f_name, orig_txt, prim_cat, sec_cats_raw, feats_raw in a_rows:
            if orig_txt:
                ann_texts.append(orig_txt)
            if f_name:
                ann_feature_terms.append(f_name)
            if prim_cat:
                ann_feature_terms.append(prim_cat)
            if sec_cats_raw:
                try:
                    ann_feature_terms.extend([str(c) for c in json.loads(sec_cats_raw) if c])
                except Exception:
                    pass
            if feats_raw:
                try:
                    for ft in json.loads(feats_raw):
                        if ft.get("term"):
                            ann_feature_terms.append(str(ft["term"]))
                except Exception:
                    pass
    except Exception:
        pass

    if meta_tokens:
        material_terms.extend(meta_tokens)
    if ann_feature_terms:
        supporting_terms.extend(ann_feature_terms)

    # Section 04 & 08 (AYUDHA_V1): Enforce Index Isolation & enrich structured relationship tokens
    try:
        am = conn.execute(
            """
            SELECT title_original, title_normalised, title_iast, english_equivalent,
                   object_classification, form_summary, constituents_examples,
                   numerical_characteristics_json, selected_categories_json, searchable_prose_sanitised
            FROM plate_attribute_metadata WHERE plate_id = ? LIMIT 1;
            """,
            (pid,),
        ).fetchone()
        if am:
            (t_orig, t_norm, t_iast, eng_eq, obj_cls, form_sum, const_ex, num_json, sel_cats_json, san_prose) = am
            # Strict Index Isolation: replace verbatim plate_text with sanitised prose (excludes printed checkbox template!)
            if san_prose:
                plate_txt = san_prose
            for v in (t_orig, t_norm, t_iast, eng_eq):
                if v and v not in primary_terms:
                    primary_terms.append(str(v))
            for v in (obj_cls, form_sum, const_ex):
                if v:
                    supporting_terms.append(str(v))
            if num_json:
                try:
                    nobj = json.loads(num_json) if isinstance(num_json, str) else num_json
                    unit = (nobj.get("unit") or "").strip()
                    orient = (nobj.get("orientation") or "").strip()
                    for nv in (nobj.get("values") or []):
                        supporting_terms.append(f"{nv} {unit}".strip())
                    if orient:
                        supporting_terms.append(f"{orient} {unit}".strip())
                except Exception:
                    pass
            # Enrich supporting_terms from approved attribute_assertions (placement, representation, context)
            asrt_rows = conn.execute(
                """
                SELECT predicate, object_key, COALESCE(object_label, ''), COALESCE(scope_key, ''), COALESCE(qualifier, '')
                FROM attribute_assertions WHERE plate_id = ? AND review_status = 'approved';
                """,
                (pid,),
            ).fetchall()
            for pred, okey, olbl, skey, qual in asrt_rows:
                if pred == "classified_as":
                    continue  # Handled strictly via selected_categories_json & plate_taxonomy
                phrase = " ".join(filter(None, [okey.replace("_", " "), olbl.replace("_", " ") if olbl != okey else "", skey.replace("_", " ") if skey and "unspecified" not in skey else ""])).strip()
                if phrase:
                    supporting_terms.append(phrase)

            # Strip any unselected Guna words from overview/notes as an ironclad defence-in-depth guard
            sel_set = set(json.loads(sel_cats_json) if isinstance(sel_cats_json, str) else (sel_cats_json or []))
            unselected_patterns = []
            if "sattvika" not in sel_set:
                unselected_patterns.append(r"\bs[aā]ttvik[aā]?\b(?:\s*\(creation\))?")
            if "rajasika" not in sel_set:
                unselected_patterns.append(r"\br[aā]jasik[aā]?\b(?:\s*\(activity\))?")
            if "tamasika" not in sel_set:
                unselected_patterns.append(r"\bt[aā]masik[aā]?\b(?:\s*\(destruction\))?")
            for pat in unselected_patterns:
                plate_txt = re.sub(pat, "", plate_txt or "", flags=re.IGNORECASE)
                rev_notes = re.sub(pat, "", rev_notes or "", flags=re.IGNORECASE)
                overview = re.sub(pat, "", overview or "", flags=re.IGNORECASE)
    except Exception:
        pass

    title_combined = f"{sl_title} {st_title}".strip() if sl_title != st_title else sl_title
    prim_str = " | ".join(primary_terms)
    mat_str = " | ".join(material_terms)
    sup_str = " | ".join(supporting_terms)
    al_str = " | ".join(aliases_list)
    ann_joined = "\n".join(ann_texts)
    body_str = "\n".join(filter(None, [overview, plate_txt, ann_joined if ann_joined not in (plate_txt or "") else ""])).strip()

    from embedding_service import strip_diacritics as _strip_d
    def _dual(txt: str) -> str:
        t = (txt or "").strip()
        if not t:
            return ""
        asc = _strip_d(t)
        return f"{t} {asc}" if asc.lower() != t.lower() else t

    # Upsert search_documents and compute weighted PostgreSQL TSVECTOR (indexing BOTH IAST and ASCII forms!)
    conn.execute(
        """
        INSERT INTO search_documents (
            plate_id, study_id, series_id, series_name, study_number, slide_number,
            is_public, title_text, primary_terms_text, material_terms_text,
            supporting_terms_text, plate_text, reviewed_notes_text, references_text,
            aliases_text, search_tsv, updated_at
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            setweight(to_tsvector('simple', ?), 'A') ||
            setweight(to_tsvector('simple', ?), 'A') ||
            setweight(to_tsvector('simple', ?), 'B') ||
            setweight(to_tsvector('simple', ?), 'B') ||
            setweight(to_tsvector('simple', ?), 'C') ||
            setweight(to_tsvector('simple', ?), 'C') ||
            setweight(to_tsvector('simple', ?), 'D'),
            CURRENT_TIMESTAMP
        )
        ON CONFLICT (plate_id) DO UPDATE SET
            study_id = EXCLUDED.study_id,
            series_id = EXCLUDED.series_id,
            series_name = EXCLUDED.series_name,
            study_number = EXCLUDED.study_number,
            slide_number = EXCLUDED.slide_number,
            is_public = EXCLUDED.is_public,
            title_text = EXCLUDED.title_text,
            primary_terms_text = EXCLUDED.primary_terms_text,
            material_terms_text = EXCLUDED.material_terms_text,
            supporting_terms_text = EXCLUDED.supporting_terms_text,
            plate_text = EXCLUDED.plate_text,
            reviewed_notes_text = EXCLUDED.reviewed_notes_text,
            references_text = EXCLUDED.references_text,
            aliases_text = EXCLUDED.aliases_text,
            search_tsv = EXCLUDED.search_tsv,
            updated_at = CURRENT_TIMESTAMP;
        """,
        (
            pid, st_id, ser_id, ser_name or "", st_num or "", int(sl_num or 1),
            bool(is_pub), title_combined, prim_str, mat_str,
            sup_str, body_str, rev_notes, all_refs, al_str,
            # Weighted TSV inputs (dual IAST + ASCII so both IAST & plain English/ASCII queries hit GIN!):
            _dual(title_combined), _dual(prim_str), _dual(mat_str), _dual(al_str),
            _dual(f"{sup_str} {body_str}"), _dual(rev_notes), _dual(all_refs),
        ),
    )

    # Also keep study_slides.iconographic_tags JSON in sync with Approved Level 1-3 iconographic tags
    # (excluding bibliographic authors & textual sources which belong in REFERENCES, and suppressing
    # redundant abstract parent groups when specific child terms are present!)
    if tag_rows:
        display_rows = conn.execute("""
            SELECT pt.term_id, pt.relevance_level, t.canonical_name, t.taxonomy_type_id, t.parent_id
            FROM plate_taxonomy pt
            JOIN taxonomy_terms t ON t.id = pt.term_id
            WHERE pt.plate_id = ?
              AND LOWER(pt.review_status) = 'approved'
              AND LOWER(pt.relevance_level) IN ('primary', 'material', 'supporting')
              AND t.taxonomy_type_id NOT IN (6, 19);
        """, (pid,)).fetchall()
        matched_parents = {r[4] for r in display_rows if r[4]}
        abstract_roots = {
            "t_divine_forms_group", "t_mudra_group", "t_asana_group",
            "t_ayudha_group", "t_vahana_group", "t_anatomy_group",
            "t_abharana_group", "t_neck_ornaments", "t_arm_ornaments",
            "t_wrist_ornaments", "t_finger_ornaments", "t_waist_ornaments",
            "t_ear_ornaments", "t_decorative_motifs",
        }
        ordered_labels = []
        for lvl in ("primary", "material", "supporting"):
            for tid, rlvl, cname, ttype, parent_id in display_rows:
                if (rlvl or "").lower() != lvl:
                    continue
                if tid in abstract_roots and (tid in matched_parents or len(display_rows) > 1):
                    continue
                if cname not in ordered_labels:
                    ordered_labels.append(cname)
        conn.execute(
            "UPDATE study_slides SET iconographic_tags = ? WHERE id = ?;",
            (json.dumps(ordered_labels[:12], ensure_ascii=False), pid),
        )
    return True


def backfill_plate_taxonomy_and_search_index(conn, force: bool = False) -> Dict[str, int]:
    """
    Populates evidence-backed plate_taxonomy (Levels 1-3 only — no unsupported generic tags!),
    content_references, and search_documents across all published plates.
    """
    ensure_core_search_schema(conn)

    existing_pt = conn.execute("SELECT COUNT(*) FROM plate_taxonomy;").fetchone()[0]
    if existing_pt > 0 and not force:
        # Ensure search_documents is also populated
        sd_cnt = conn.execute("SELECT COUNT(*) FROM search_documents;").fetchone()[0]
        if sd_cnt > 0:
            return {"plate_tags_inserted": 0, "refs_inserted": 0, "docs_indexed": 0}

    # Clear stale auto-generated plate_taxonomy rows on force rebuild so noisy tags are removed cleanly
    if force:
        conn.execute("DELETE FROM plate_taxonomy;")

    # Auto-register dedicated Mythics plate primary subjects into taxonomy_terms if missing
    mythics_slides = conn.execute("""
        SELECT sl.id, sl.study_id, COALESCE(sl.slide_title, '')
        FROM study_slides sl
        JOIN studies st ON st.id = sl.study_id
        WHERE st.status = 'published' AND sl.slide_title LIKE 'Mythics #%';
    """).fetchall()
    from embedding_service import strip_diacritics
    existing_slugs = {
        (r[0] or "").lower(): r[1]
        for r in conn.execute("SELECT slug, id FROM taxonomy_terms;").fetchall()
    }
    auto_subject_by_plate: Dict[str, str] = {}
    for m_pid, m_stid, m_title in mythics_slides:
        m = re.match(r"^Mythics\s*#\d+:\s*([^(—–-]+)", m_title)
        if not m:
            continue
        subj_raw = m.group(1).strip().split("/")[0].strip()
        if len(subj_raw) < 3 or any(w in subj_raw.lower() for w in ("colophon", "table of contents", "scope")):
            continue
        slug_clean = re.sub(r"[^a-z0-9]+", "-", strip_diacritics(subj_raw).lower()).strip("-")
        if not slug_clean:
            continue
        tid = existing_slugs.get(slug_clean)
        if not tid:
            tid = f"t_subj_{slug_clean.replace('-', '_')}"[:48]
            t_exists = conn.execute("SELECT 1 FROM taxonomy_terms WHERE id = ?;", (tid,)).fetchone()
            if not t_exists:
                conn.execute(
                    """
                    INSERT INTO taxonomy_terms (
                        id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, is_active, display_order
                    ) VALUES (?, 7, 't_celestial_beings', ?, ?, ?, TRUE, 0);
                    """,
                    (tid, strip_diacritics(subj_raw), subj_raw, slug_clean),
                )
            existing_slugs[slug_clean] = tid
        auto_subject_by_plate[m_pid] = tid

    # Combine gateway taxonomy patterns + master vocabulary patterns (excluding abstract root buckets)
    from gateway_service import _APPROVED_TAXONOMY_NODES
    skip_direct_root_match = {"t_divine_forms_group", "t_mudra_group", "t_asana_group", "t_ayudha_group"}
    all_matchers: Dict[str, Tuple[List[str], str]] = {}
    for tid, _, _, _, _, _, _, pats in _APPROVED_TAXONOMY_NODES:
        if pats and tid not in skip_direct_root_match:
            all_matchers[tid] = (pats, "Material")
    for tid, _, _, _, _, _, _, pats, def_lvl in _MASTER_VOCABULARY:
        if pats and tid not in skip_direct_root_match:
            all_matchers[tid] = (pats, def_lvl)

    # Terms that must ONLY be tagged when explicitly present in the plate's own title or plate_text
    # (never inferred from series name or broad corpus context — Section 4 & 11!)
    strict_explicit_terms = {"t_panchaloha", "t_navatala", "t_talamana", "t_asina"}

    slides = conn.execute("""
        SELECT sl.id, sl.study_id, COALESCE(sl.slide_title, ''), COALESCE(st.title, ''),
               COALESCE(sl.overview, ''), COALESCE(sl.plate_text, sl.extracted_ocr_text, ''),
               COALESCE(sl.plate_references, '')
        FROM study_slides sl
        JOIN studies st ON st.id = sl.study_id
        WHERE st.status = 'published'
        ORDER BY sl.id;
    """).fetchall()

    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    tags_inserted = 0
    refs_inserted = 0

    for pid, st_id, sl_title, st_title, overview, ptext, prefs in slides:
        title_blob = f"{sl_title} {st_title}"
        body_blob = f"{ptext}"
        ref_blob = f"{prefs}"

        # 1. Populate content_references from plate_references
        if prefs and prefs.strip():
            for part in re.split(r"[;]+", prefs):
                p_clean = part.strip()
                if len(p_clean) < 3:
                    continue
                ref_id = f"cref_{pid}_{re.sub(r'[^a-z0-9]+', '_', p_clean.lower())[:28]}"[:64]
                exists_ref = conn.execute("SELECT 1 FROM content_references WHERE id = ?;", (ref_id,)).fetchone()
                if not exists_ref:
                    author = None
                    if "ramachandra rao" in p_clean.lower():
                        author = "S. K. Ramachandra Rao"
                    elif "gopinath" in p_clean.lower():
                        author = "T. A. Gopinatha Rao"
                    conn.execute(
                        """
                        INSERT INTO content_references (id, plate_id, study_id, reference_type, source_name, author_name, citation_text)
                        VALUES (?, ?, ?, 'textual_source', ?, ?, ?);
                        """,
                        (ref_id, pid, st_id, p_clean[:180], author, p_clean),
                    )
                    refs_inserted += 1

        # 2a. Always tag the plate's own registered Primary Subject first
        if pid in auto_subject_by_plate:
            subj_tid = auto_subject_by_plate[pid]
            pt_id = f"pt_{pid}_{subj_tid}"[:64]
            if not conn.execute("SELECT 1 FROM plate_taxonomy WHERE id = ?;", (pt_id,)).fetchone():
                conn.execute(
                    """
                    INSERT INTO plate_taxonomy (
                        id, plate_id, study_id, term_id, relevance_level,
                        evidence_type, evidence_text, confidence_score,
                        review_status, reviewed_at
                    ) VALUES (?, ?, ?, ?, 'Primary', 'Text', ?, 0.99, 'Approved', ?);
                    """,
                    (pt_id, pid, st_id, subj_tid, sl_title[:160], now_utc),
                )
                tags_inserted += 1

        # 2b. Evidence-based plate_taxonomy classification (Levels 1-3)
        for tid, (patterns, default_lvl) in all_matchers.items():
            title_hit_pat = next((p for p in patterns if re.search(p, title_blob, re.IGNORECASE)), None)
            body_hit_pat = next((p for p in patterns if re.search(p, body_blob, re.IGNORECASE)), None)
            ref_hit_pat = next((p for p in patterns if re.search(p, ref_blob, re.IGNORECASE)), None)

            if tid in strict_explicit_terms:
                # Require explicit mention in plate_text or non-series-prefix slide title
                clean_title_no_series = re.sub(r"^panchaloha\s+primer\b[:\s#-]*", "", title_blob, flags=re.IGNORECASE)
                title_hit_pat = next((p for p in patterns if re.search(p, clean_title_no_series, re.IGNORECASE)), None)
                if not title_hit_pat and not body_hit_pat:
                    continue

            if not (title_hit_pat or body_hit_pat or ref_hit_pat):
                continue

            if title_hit_pat:
                rel_level = "Primary"
                ev_text = _extract_evidence_excerpt(title_blob, title_hit_pat)
                conf = 0.98
            elif body_hit_pat:
                rel_level = "Supporting" if default_lvl == "Supporting" else "Material"
                ev_text = _extract_evidence_excerpt(body_blob, body_hit_pat)
                conf = 0.92
            else:
                rel_level = "Supporting"
                ev_text = _extract_evidence_excerpt(ref_blob, ref_hit_pat)
                conf = 0.88

            pt_id = f"pt_{pid}_{tid}"[:64]
            exists_pt = conn.execute("SELECT 1 FROM plate_taxonomy WHERE id = ?;", (pt_id,)).fetchone()
            if not exists_pt:
                conn.execute(
                    """
                    INSERT INTO plate_taxonomy (
                        id, plate_id, study_id, term_id, relevance_level,
                        evidence_type, evidence_text, confidence_score,
                        review_status, reviewed_at
                    ) VALUES (?, ?, ?, ?, ?, 'Text', ?, ?, 'Approved', ?);
                    """,
                    (pt_id, pid, st_id, tid, rel_level, ev_text, conf, now_utc),
                )
                tags_inserted += 1

    # 3. Build search_documents + PostgreSQL GIN TSVECTOR for every slide
    docs_indexed = 0
    for pid, *_ in slides:
        if reindex_plate_search_document(conn, pid):
            docs_indexed += 1

    conn.commit()
    return {
        "plate_tags_inserted": tags_inserted,
        "refs_inserted": refs_inserted,
        "docs_indexed": docs_indexed,
    }
