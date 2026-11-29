import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


# Approved taxonomy parent groups and descendants for the 6 cross-series visual gateway categories.
# (id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, aliases_list, match_patterns)
_APPROVED_TAXONOMY_NODES: List[Tuple[str, int, Optional[str], str, str, str, List[str], List[str]]] = [
    # 01. DIVINE FORMS (combines Divinity & Form groups)
    ("t_divine_forms_group", 1, None, "Divine Forms", "Deva-Mūrti", "divine-forms",
     ["divinity", "divinities", "deity", "deities", "manifestations", "murti"],
     [r"\bdivinit(?:y|ies)\b", r"\bdeit(?:y|ies)\b", r"\bmurti\b", r"\bmūrti\b"]),
    ("t_siva", 1, "t_divine_forms_group", "Siva", "Śiva", "siva",
     ["shiva", "mahesvara", "mahadeva"], [r"\bshiva\b", r"\bśiva\b", r"\bsiva\b"]),
    ("t_vishnu", 1, "t_divine_forms_group", "Vishnu", "Viṣṇu", "vishnu",
     ["visnu", "narayana", "krishna", "rama"], [r"\bvishnu\b", r"\bviṣṇu\b", r"\bvisnu\b", r"\bnarayana\b"]),
    ("t_ganesha", 1, "t_divine_forms_group", "Ganesha", "Gaṇeśa", "ganesha",
     ["ganesa", "ganapati", "vinayaka"], [r"\bganesha\b", r"\bgaṇeśa\b", r"\bganesa\b", r"\bganapati\b", r"\bvinayaka\b"]),
    ("t_devi", 1, "t_divine_forms_group", "Devi & Shakti", "Devī", "devi",
     ["parvati", "lakshmi", "saraswati", "durga", "kali", "shakti", "uma"],
     [r"\bdevi\b", r"\bdevī\b", r"\bparvati\b", r"\blakshmi\b", r"\bsaraswati\b", r"\bdurga\b", r"\bshakti\b"]),
    ("t_nataraja", 2, "t_divine_forms_group", "Nataraja", "Naṭarāja", "nataraja",
     ["ananda tandava", "dancing shiva", "natya"], [r"\bnataraja\b", r"\bnaṭarāja\b", r"\btandava\b"]),
    ("t_dakshinamurti", 2, "t_divine_forms_group", "Dakshinamurti", "Dakṣiṇāmūrti", "dakshinamurti",
     ["daksinamurti", "daksina-murti", "daksina murti", "vinadhara"], [r"\bdak(?:sh|s)i[nṇ]a[\s-]*m[uū]rti\b"]),
    ("t_murugan", 1, "t_divine_forms_group", "Skanda / Murugan", "Skanda", "skanda-murugan",
     ["subrahmanya", "karttikeya", "shanmukha"], [r"\bskanda\b", r"\bmurugan?\b", r"\bsubrahmanya\b", r"\bkarttikeya\b"]),
    ("t_celestial_beings", 2, "t_divine_forms_group", "Celestial & Mythic Forms", "Deva-Gaṇa", "celestial-forms",
     ["apsaras", "gandharva", "yaksha", "kinnara", "vidyadhara", "dvarapala", "gana"],
     [r"\bapsaras?\b", r"\bgandharva\b", r"\byaksha\b", r"\byaksa\b", r"\bkinnara\b", r"\bvidyadhara\b", r"\bdvarapala\b"]),
    ("t_form_adi_vinayaka", 2, "t_divine_forms_group", "Adi Vinayaka", "Ādi Vināyaka", "adi-vinayaka",
     ["human-headed ganesha"], [r"\badi\s*vinayaka\b"]),
    ("t_form_garh_ganesh", 2, "t_divine_forms_group", "Garh Ganesh", "Garh Gaṇeśa", "garh-ganesh",
     ["trunkless ganesha"], [r"\bgarh\s*ganesh\b"]),
    ("t_form_trishund", 2, "t_divine_forms_group", "Trishund Ganapati", "Triśuṇḍa Gaṇapati", "trishund-ganapati",
     ["three-trunked ganesha"], [r"\btrishund\b", r"\btrisunda\b"]),

    # 02. ASANA & STHANA (Postures & Stances)
    ("t_asana_group", 3, None, "Asana & Sthana", "Āsana & Sthāna", "asana-sthana",
     ["posture", "postures", "stance", "stances", "bhanga", "flexion"],
     [r"\basanas?\b", r"\bāsanas?\b", r"\bsthanas?\b", r"\bpostures?\b", r"\bstances?\b", r"\bbhangas?\b"]),
    ("t_asina", 3, "t_asana_group", "Asina", "Āsīna", "asina", ["seated"], [r"\b[aā]s[iī]na\b"]),
    ("t_sthanaka", 3, "t_asana_group", "Sthanaka", "Sthānaka", "sthanaka", ["standing"], [r"\bsthanaka\b", r"\bsthānaka\b"]),
    ("t_nrtta", 3, "t_asana_group", "Nrtta", "Nṛtta", "nrtta", ["dancing", "dance posture"], [r"\bnrtta\b", r"\bnṛtta\b", r"\bdance posture\b"]),
    ("t_padmasana", 3, "t_asana_group", "Padmasana", "Padmāsana", "padmasana", ["lotus posture"], [r"\bpadmasana\b", r"\bpadmāsana\b"]),
    ("t_sukhasana", 3, "t_asana_group", "Sukhasana", "Sukhāsana", "sukhasana", ["easy posture"], [r"\bsukhasana\b", r"\bsukhāsana\b"]),
    ("t_lalitasana", 3, "t_asana_group", "Lalitasana", "Lalitāsana", "lalitasana", ["royal ease"], [r"\blalitasana\b", r"\blalitāsana\b"]),
    ("t_ardhaparyankasana", 3, "t_asana_group", "Ardhaparyankasana", "Ardhaparyaṅkāsana", "ardhaparyankasana", [], [r"\bardhaparyankasana\b"]),
    ("t_bhadrasana", 3, "t_asana_group", "Bhadrasana", "Bhadrāsana", "bhadrasana", [], [r"\bbhadrasana\b", r"\bbhadrāsana\b"]),
    ("t_tribhanga", 3, "t_asana_group", "Tribhanga", "Tribhaṅga", "tribhanga", ["three-bend", "abhanga", "samabhanga", "atibhanga"],
     [r"\btribhanga\b", r"\btribhaṅga\b", r"\babhanga\b", r"\bsamabhanga\b", r"\batibhanga\b"]),

    # 03. MUDRA & HASTA (Hand Gestures)
    ("t_mudra_group", 3, None, "Mudra & Hasta", "Mudrā & Hasta", "mudra-hasta",
     ["mudra", "mudras", "hasta", "hastas", "hand gesture", "hand gestures", "gesture", "gestures"],
     [r"\bmudras?\b", r"\bmudrās?\b", r"\bhastas?\b", r"\bhand\s+gestures?\b", r"\bgestures?\b"]),
    ("t_abhaya_mudra", 3, "t_mudra_group", "Abhaya Hasta", "Abhaya Mudrā", "abhaya-hasta",
     ["abhaya mudra", "abhaya", "fearlessness gesture"], [r"\babhaya\b"]),
    ("t_varada_mudra", 3, "t_mudra_group", "Varada Hasta", "Varada Mudrā", "varada-hasta",
     ["varada mudra", "varada", "boon-giving"], [r"\bvarada\b"]),
    ("t_kataka_mudra", 3, "t_mudra_group", "Kataka Mudra", "Kaṭaka Mudrā", "kataka-mudra",
     ["katakahasta", "simhakarna"], [r"\bkataka\b", r"\bsimhakarna\b"]),
    ("t_kartarimukha", 3, "t_mudra_group", "Kartarimukha", "Kartarīmukha", "kartarimukha",
     ["scissor gesture"], [r"\bkartarimukha\b", r"\bkartarīmukha\b"]),
    ("t_anjali_mudra", 3, "t_mudra_group", "Anjali Mudra", "Añjali Mudrā", "anjali-mudra",
     ["anjali", "namaskara"], [r"\banjali\b", r"\bañjali\b"]),
    ("t_chinmudra", 3, "t_mudra_group", "Cinmudra", "Cinmudrā", "cinmudra",
     ["chinmudra", "vyakhyana mudra", "jnana mudra"], [r"\bcinmudra\b", r"\bchinmudra\b", r"\bvyakhyana\b"]),
    ("t_dhyana_mudra", 3, "t_mudra_group", "Dhyana Mudra", "Dhyāna Mudrā", "dhyana-mudra",
     ["dhyana", "yoga mudra", "dola hasta", "gajahasta", "katyavalambita"],
     [r"\bdhyana\b", r"\bdola\s*hasta\b", r"\bgajahasta\b", r"\bkatyavalambita\b"]),

    # 04. AYUDHA & ATTRIBUTES (Weapons & Objects)
    ("t_ayudha_group", 3, None, "Ayudha & Attributes", "Āyudha", "ayudha-attributes",
     ["ayudha", "ayudhas", "weapon", "weapons", "emblem", "emblems", "attribute", "attributes"],
     [r"\bayudhas?\b", r"\bāyudhas?\b", r"\bweapons?\b", r"\bemblems?\b"]),
    ("t_chakra", 3, "t_ayudha_group", "Chakra", "Cakra", "chakra", ["cakra", "discus", "sudarsana"], [r"\bchakra\b", r"\bcakra\b", r"\bdiscus\b"]),
    ("t_sankha", 3, "t_ayudha_group", "Sankha", "Śaṅkha", "sankha", ["shankha", "conch", "pancajanya"], [r"\bsankha\b", r"\bśaṅkha\b", r"\bshankha\b", r"\bconch\b"]),
    ("t_trisula", 3, "t_ayudha_group", "Trisula & Parasu", "Triśūla & Paraśu", "trisula-parasu",
     ["trishula", "trident", "parasu", "battle axe", "khadga", "sword"],
     [r"\btrisula\b", r"\btriśūla\b", r"\btrishula\b", r"\bparasu\b", r"\bkhadga\b"]),
    ("t_pasa_ankusa", 3, "t_ayudha_group", "Pasa & Ankusa", "Pāśa & Aṅkuśa", "pasa-ankusa",
     ["pasha", "noose", "ankusha", "goad"], [r"\bpasa\b", r"\bpāśa\b", r"\bankusa\b", r"\baṅkuśa\b"]),
    ("t_gada", 3, "t_ayudha_group", "Gada & Vajra", "Gadā & Vajra", "gada-vajra",
     ["mace", "kaumodaki", "vajra", "thunderbolt", "bow", "sarnga", "arrow"],
     [r"\bgada\b", r"\bgadā\b", r"\bkaumodaki\b", r"\bvajra\b", r"\bsarnga\b"]),
    ("t_ritual_objects", 3, "t_ayudha_group", "Ritual & Musical Attributes", "Upakaraṇa", "ritual-attributes",
     ["damaru", "ghanta", "kamandalu", "aksamala", "vina", "camara", "padma", "lotus"],
     [r"\bdamaru\b", r"\bghanta\b", r"\bkamandalu\b", r"\baksamala\b", r"\bvina\b", r"\bcamara\b"]),

    # 05. ABHARANA (Ornamentation)
    ("t_abharana_group", 3, None, "Abharana", "Ābharaṇa", "abharana",
     ["abharana", "ornament", "ornaments", "ornamentation", "jewellery", "jewelry"],
     [r"\babharana\b", r"\bābharaṇa\b", r"\bornamentation\b", r"\bornaments?\b"]),
    ("t_makuta", 3, "t_abharana_group", "Makuta (Crowns)", "Makuṭa", "makuta",
     ["crown", "crowns", "kirita makuta", "karanda makuta", "jatamakuta"],
     [r"\bmakuta\b", r"\bmakuṭa\b", r"\bkirita\b", r"\bkaranda\b", r"\bjatamakuta\b"]),
    ("t_kundala", 3, "t_abharana_group", "Kundala (Ear Ornaments)", "Kuṇḍala", "kundala",
     ["makara-kundala", "makarakundala", "patrakundala", "ear ornaments"],
     [r"\bkundala\b", r"\bkuṇḍala\b", r"\bmakara[\s-]*kundala\b", r"\bpatrakundala\b"]),
    ("t_hara", 3, "t_abharana_group", "Hara (Necklaces)", "Hāra", "hara",
     ["necklace", "necklaces", "kanthi", "skandamala", "channavira"],
     [r"\bhara\b", r"\bhāra\b", r"\bnecklaces?\b", r"\bkanthi\b"]),
    ("t_yajnopavita", 3, "t_abharana_group", "Yajnopavita", "Yajñopavīta", "yajnopavita",
     ["sacred thread"], [r"\byajnopavita\b", r"\byajñopavīta\b", r"\bsacred thread\b"]),
    ("t_armlets_girdles", 3, "t_abharana_group", "Armlets, Girdles & Attire", "Keyūra & Kaṭisūtra", "armlets-girdles",
     ["angada", "keyura", "valaya", "kankana", "katisutra", "mekhala", "siraschakra", "vastra"],
     [r"\bangada\b", r"\bkeyura\b", r"\bvalaya\b", r"\bkatisutra\b", r"\bmekhala\b", r"\bsiraschakra\b", r"\bvastra\b"]),

    # 06. VAHANA (Mounts of Divinities)
    ("t_vahana_group", 3, None, "Vahana", "Vāhana", "vahana",
     ["vahana", "vahanas", "mount", "mounts", "vehicle"],
     [r"\bvahanas?\b", r"\bvāhanas?\b", r"\bmounts?\b"]),
    ("t_nandi", 3, "t_vahana_group", "Nandi / Vrsabha", "Vṛṣabha", "nandi-vrsabha",
     ["nandi", "vrsabha", "vrishabha", "bull"], [r"\bnandi\b", r"\bvrsabha\b", r"\bvṛṣabha\b", r"\bvrishabha\b"]),
    ("t_garuda", 3, "t_vahana_group", "Garuda", "Garuḍa", "garuda",
     ["eagle", "vishnu mount"], [r"\bgaruda\b", r"\bgaruḍa\b"]),
    ("t_mayura", 3, "t_vahana_group", "Mayura", "Mayūra", "mayura", ["peacock"], [r"\bmayura\b", r"\bmayūra\b", r"\bpeacock\b"]),
    ("t_musika", 3, "t_vahana_group", "Musika", "Mūṣika", "musika", ["mooshika", "mouse", "bandicoot"], [r"\bmusika\b", r"\bmūṣika\b", r"\bmusaka\b", r"\bmooshika\b"]),
    ("t_simha", 3, "t_vahana_group", "Simha", "Siṃha", "simha", ["lion", "yali", "sardula"], [r"\bsimha\b", r"\bsiṃha\b", r"\bsardula\b"]),
    ("t_hamsa", 3, "t_vahana_group", "Hamsa & Airavata", "Haṃsa", "hamsa-airavata",
     ["swan", "airavata", "elephant", "makara"], [r"\bhamsa\b", r"\bairavata\b", r"\bmakara\b"]),

    # Additional suggested-search anchor terms
    ("t_navatala", 3, "t_anatomy_group", "Navatala", "Navatāla", "navatala",
     ["nava-tala", "nine tala", "talamana"], [r"\bnavatala\b", r"\bnava[\s-]*tala\b"]),
]


_DEFAULT_GATEWAY_TILES: List[Dict[str, Any]] = [
    {
        "id": "gw_divine_forms",
        "slug": "divine-forms",
        "title": "Divine Forms",
        "subtitle": "Divinities & manifestations",
        "image_url": "assets/gateway/01_divine_forms.jpg",
        "alt_text": "Close-up of a Chola-style Panchaloha bronze Siva sculpture showing the face, third eye, ear ornaments, and jatamakuta crown",
        "credit_text": "Five Metal Masonry Studio Collection (Sirpam — Siva Urdhva-kaya)",
        "source_url": "https://fivemetalmasonry.com/products/shiva-s-bust-panchaloha-bronze-icon-8-sirpam-collection-made-to-order",
        "license_info": "© Five Metal Masonry — Owned studio photography; 4:3 crop approved",
        "taxonomy_ids": ["t_divine_forms_group"],
        "display_order": 1,
    },
    {
        "id": "gw_asana_sthana",
        "slug": "asana-sthana",
        "title": "Asana & Sthana",
        "subtitle": "Postures & stances",
        "image_url": "assets/gateway/02_asana_sthana.jpg",
        "alt_text": "Full-figure South Indian Panchaloha bronze Apsara sculpture standing in a graceful tribhanga three-bend stance",
        "credit_text": "Five Metal Masonry Studio Collection (Timeless — Apsara Bronze)",
        "source_url": "https://fivemetalmasonry.com/products/apsara-panchaloha-bronze-icon-22-timeless-collection",
        "license_info": "© Five Metal Masonry — Owned studio photography; 4:3 crop approved",
        "taxonomy_ids": ["t_asana_group"],
        "display_order": 2,
    },
    {
        "id": "gw_mudra_hasta",
        "slug": "mudra-hasta",
        "title": "Mudra & Hasta",
        "subtitle": "Hand gestures",
        "image_url": "assets/gateway/03_mudra_hasta.jpg",
        "alt_text": "Detail of a Panchaloha bronze Nataraja sculpture displaying the raised abhaya hasta palm, dola hasta, and ritual hand gestures",
        "credit_text": "Five Metal Masonry Studio Collection (Masterpieces — Nataraja Bronze)",
        "source_url": "https://fivemetalmasonry.com/products/nataraja-panchaloha-bronze-icon-18-masterpieces-collection",
        "license_info": "© Five Metal Masonry — Owned studio photography; 4:3 crop approved",
        "taxonomy_ids": ["t_mudra_group"],
        "display_order": 3,
    },
    {
        "id": "gw_ayudha_attributes",
        "slug": "ayudha-attributes",
        "title": "Ayudha & Attributes",
        "subtitle": "Weapons & objects",
        "image_url": "assets/gateway/04_ayudha_attributes.jpg",
        "alt_text": "Close-up of handcrafted Panchaloha bronze Chakra (discus) and Sankha (conch) sacred attributes",
        "credit_text": "Five Metal Masonry Studio Collection (Chakra & Sankha Bronze Set)",
        "source_url": "https://fivemetalmasonry.com/products/6-chakra-sankha-panchaloha",
        "license_info": "© Five Metal Masonry — Owned studio photography; 4:3 crop approved",
        "taxonomy_ids": ["t_ayudha_group"],
        "display_order": 4,
    },
    {
        "id": "gw_abharana",
        "slug": "abharana",
        "title": "Abharana",
        "subtitle": "Ornamentation",
        "image_url": "assets/gateway/05_abharana.jpg",
        "alt_text": "Close-up of traditional angada armlet and bahu valaya ornamentation on a handcrafted Panchaloha bronze sculpture",
        "credit_text": "Five Metal Masonry Studio Collection (Sirpam — Bahu Anga Abharana)",
        "source_url": "https://fivemetalmasonry.com/products/bahu-arm-panchaloha-bronze-icon-9-sirpam-collection",
        "license_info": "© Five Metal Masonry — Owned studio photography; 4:3 crop approved",
        "taxonomy_ids": ["t_abharana_group"],
        "display_order": 5,
    },
    {
        "id": "gw_vahana",
        "slug": "vahana",
        "title": "Vahana",
        "subtitle": "Mounts of divinities",
        "image_url": "assets/gateway/06_vahana.jpg",
        "alt_text": "Detailed studio photograph of a South Indian Panchaloha bronze Vrsabha (Nandi) bull mount sculpture",
        "credit_text": "Five Metal Masonry Studio Collection (Sirpam — Vrsabha Nandi Bronze)",
        "source_url": "https://fivemetalmasonry.com/products/vrsabha-bull-panchaloha-bronze-icon-8-sirpam-collection",
        "license_info": "© Five Metal Masonry — Owned studio photography; 4:3 crop approved",
        "taxonomy_ids": ["t_vahana_group"],
        "display_order": 6,
    },
]


import time as _time

_GATEWAY_SEEDED = False
_GATEWAY_TILES_CACHE: Dict[bool, Tuple[float, List[Dict[str, Any]]]] = {}
_GATEWAY_CACHE_TTL_SEC = 300.0


def invalidate_gateway_tiles_cache():
    _GATEWAY_TILES_CACHE.clear()


def ensure_gateway_tables_and_seed(conn, force: bool = False) -> Dict[str, int]:
    """
    Idempotently creates homepage_gateway_tiles, expands taxonomy_terms & term_aliases
    with the approved 6-category hierarchy, and backfills study_taxonomy_mappings
    across all published studies. Fast-paths after initial check so requests never stall!
    """
    global _GATEWAY_SEEDED
    if _GATEWAY_SEEDED and not force:
        return {"seeded_tiles": 0, "upserted_terms": 0, "mapped_count": 0}
    if not force:
        try:
            cnt_row = conn.execute("SELECT COUNT(*) FROM homepage_gateway_tiles;").fetchone()
            if cnt_row and int(cnt_row[0] or 0) >= 6:
                _GATEWAY_SEEDED = True
                return {"seeded_tiles": 0, "upserted_terms": 0, "mapped_count": 0}
        except Exception:
            pass
    conn.execute("""
        CREATE TABLE IF NOT EXISTS homepage_gateway_tiles (
            id VARCHAR PRIMARY KEY,
            slug VARCHAR UNIQUE NOT NULL,
            title VARCHAR NOT NULL,
            subtitle VARCHAR NOT NULL,
            image_url VARCHAR NOT NULL,
            alt_text TEXT NOT NULL,
            credit_text TEXT,
            source_url TEXT,
            license_info TEXT,
            taxonomy_ids_json TEXT NOT NULL,
            display_order INTEGER DEFAULT 1,
            is_active BOOLEAN DEFAULT TRUE,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 1. Seed default 6 gateway tiles if missing
    seeded_tiles = 0
    for tile in _DEFAULT_GATEWAY_TILES:
        exists = conn.execute("SELECT 1 FROM homepage_gateway_tiles WHERE id = ?;", (tile["id"],)).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO homepage_gateway_tiles (
                    id, slug, title, subtitle, image_url, alt_text,
                    credit_text, source_url, license_info, taxonomy_ids_json,
                    display_order, is_active, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, TRUE, CURRENT_TIMESTAMP);
                """,
                (
                    tile["id"],
                    tile["slug"],
                    tile["title"],
                    tile["subtitle"],
                    tile["image_url"],
                    tile["alt_text"],
                    tile["credit_text"],
                    tile["source_url"],
                    tile["license_info"],
                    json.dumps(tile["taxonomy_ids"]),
                    tile["display_order"],
                ),
            )
            seeded_tiles += 1

    # 2. Upsert approved taxonomy terms & parent links (parents first so FK/hierarchy is valid)
    upserted_terms = 0
    for tid, ttype, parent_id, cname, iast, slug, aliases, _ in _APPROVED_TAXONOMY_NODES:
        row = conn.execute("SELECT id, parent_id FROM taxonomy_terms WHERE id = ?;", (tid,)).fetchone()
        if not row:
            conn.execute(
                """
                INSERT INTO taxonomy_terms (
                    id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, is_active, display_order
                ) VALUES (?, ?, ?, ?, ?, ?, TRUE, 0);
                """,
                (tid, ttype, parent_id, cname, iast, slug),
            )
            upserted_terms += 1
        elif parent_id and not row[1]:
            conn.execute("UPDATE taxonomy_terms SET parent_id = ? WHERE id = ?;", (parent_id, tid))

        for al in aliases:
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
                        "INSERT INTO term_aliases (id, term_id, alias, alias_type, is_searchable) VALUES (?, ?, ?, 'synonym', TRUE);",
                        (al_id, tid, al_clean),
                    )
                except Exception:
                    pass

    # 3. Backfill study_taxonomy_mappings if empty so taxonomy-based retrieval works natively via DB mappings
    mapped_count = 0
    existing_maps = conn.execute("SELECT COUNT(*) FROM study_taxonomy_mappings;").fetchone()[0]
    if existing_maps == 0:
        studies = conn.execute("""
            SELECT st.id, st.title, st.subtitle, st.summary_markdown
            FROM studies st
            WHERE st.status = 'published';
        """).fetchall()
        slides = conn.execute("""
            SELECT study_id, slide_number, slide_title, overview, plate_text, iconographic_tags
            FROM study_slides
            ORDER BY study_id, slide_number ASC;
        """).fetchall()
        slides_by_study: Dict[str, List[Tuple]] = {}
        for sl in slides:
            slides_by_study.setdefault(sl[0], []).append(sl)

        for st_id, st_title, st_sub, st_sum in studies:
            st_slides = slides_by_study.get(st_id, [])
            for tid, _, _, _, _, _, _, patterns in _APPROVED_TAXONOMY_NODES:
                if not patterns:
                    continue
                matched_slide_nums: List[int] = []
                study_blob = f"{st_title or ''} {st_sub or ''} {st_sum or ''}"
                study_hit = any(re.search(p, study_blob, re.IGNORECASE) for p in patterns)
                for _, sl_num, sl_title, sl_ov, sl_pt, sl_tags in st_slides:
                    sl_blob = f"{sl_title or ''} {sl_ov or ''} {sl_pt or ''} {sl_tags or ''}"
                    if any(re.search(p, sl_blob, re.IGNORECASE) for p in patterns):
                        matched_slide_nums.append(int(sl_num or 1))
                if study_hit or matched_slide_nums:
                    map_id = f"stm_{st_id}_{tid}"[:64]
                    rel = "primary" if (study_hit and matched_slide_nums) else "secondary"
                    conf = 0.96 if study_hit else 0.88
                    sl_csv = ",".join(str(n) for n in sorted(set(matched_slide_nums))[:25]) or "1"
                    try:
                        conn.execute(
                            """
                            INSERT INTO study_taxonomy_mappings (
                                id, study_id, term_id, relevance_level, confidence_score, slide_numbers, curator_verified
                            ) VALUES (?, ?, ?, ?, ?, ?, TRUE);
                            """,
                            (map_id, st_id, tid, rel, conf, sl_csv),
                        )
                        mapped_count += 1
                    except Exception:
                        pass

    conn.commit()
    _GATEWAY_SEEDED = True
    return {
        "seeded_tiles": seeded_tiles,
        "upserted_terms": upserted_terms,
        "mapped_count": mapped_count,
    }


def expand_taxonomy_ids_with_descendants(conn, root_ids: List[str]) -> Dict[str, Any]:
    """
    Recursively resolves approved taxonomy_ids and all descendant term IDs from taxonomy_terms,
    returning term IDs, canonical names, and searchable aliases.
    """
    clean_roots = [str(x).strip() for x in (root_ids or []) if str(x).strip()]
    if not clean_roots:
        return {"root_ids": [], "term_ids": [], "root_labels": [], "match_terms": []}

    all_terms = conn.execute(
        "SELECT id, parent_id, canonical_name, iast_name FROM taxonomy_terms WHERE COALESCE(is_active, TRUE) = TRUE;"
    ).fetchall()
    children_map: Dict[str, List[str]] = {}
    info_map: Dict[str, Tuple[str, str]] = {}
    for tid, pid, cname, iast in all_terms:
        info_map[tid] = (cname or "", iast or "")
        if pid:
            children_map.setdefault(pid, []).append(tid)

    # BFS over parent -> child taxonomy tree
    resolved: List[str] = []
    seen = set()
    queue = list(clean_roots)
    while queue:
        cur = queue.pop(0)
        if cur in seen or cur not in info_map:
            continue
        seen.add(cur)
        resolved.append(cur)
        for ch in children_map.get(cur, []):
            if ch not in seen:
                queue.append(ch)

    if not resolved:
        return {"root_ids": clean_roots, "term_ids": [], "root_labels": [], "match_terms": []}

    root_labels = [info_map[r][0] for r in clean_roots if r in info_map]
    placeholders = ",".join(["?"] * len(resolved))
    alias_rows = conn.execute(
        f"SELECT term_id, alias FROM term_aliases WHERE term_id IN ({placeholders}) AND COALESCE(is_searchable, TRUE) = TRUE;",
        resolved,
    ).fetchall()

    match_terms = set()
    for tid in resolved:
        cname, iast = info_map[tid]
        if cname:
            match_terms.add(cname.lower())
        if iast:
            match_terms.add(iast.lower())
    for _, al in alias_rows:
        if al and len(al.strip()) >= 3:
            match_terms.add(al.strip().lower())

    return {
        "root_ids": clean_roots,
        "term_ids": resolved,
        "root_labels": root_labels,
        "match_terms": sorted(match_terms),
    }


def list_gateway_tiles(conn, include_inactive: bool = False) -> List[Dict[str, Any]]:
    now = _time.monotonic()
    cached = _GATEWAY_TILES_CACHE.get(bool(include_inactive))
    if cached and (now - cached[0]) < _GATEWAY_CACHE_TTL_SEC:
        return cached[1]
    ensure_gateway_tables_and_seed(conn)
    sql = """
        SELECT id, slug, title, subtitle, image_url, alt_text,
               credit_text, source_url, license_info, taxonomy_ids_json,
               display_order, is_active, updated_at
        FROM homepage_gateway_tiles
    """
    if not include_inactive:
        sql += " WHERE COALESCE(is_active, TRUE) = TRUE"
    sql += " ORDER BY display_order ASC, id ASC;"
    rows = conn.execute(sql).fetchall()

    tiles: List[Dict[str, Any]] = []
    for r in rows:
        tid, slug, title, subtitle, img, alt, credit, src_url, lic, tax_json, order, active, upd = r
        try:
            tax_ids = json.loads(tax_json) if tax_json else []
        except Exception:
            tax_ids = []
        tiles.append({
            "id": tid,
            "slug": slug,
            "title": title,
            "subtitle": subtitle,
            "image_url": img,
            "alt_text": alt,
            "credit_text": credit or "",
            "source_url": src_url or "",
            "license_info": lic or "",
            "taxonomy_ids": tax_ids,
            "display_order": int(order or 1),
            "is_active": bool(active),
            "updated_at": upd.isoformat() if hasattr(upd, "isoformat") else str(upd or ""),
        })
    _GATEWAY_TILES_CACHE[bool(include_inactive)] = (now, tiles)
    return tiles
