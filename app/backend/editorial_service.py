import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


# Background border / logo / watermark tokens from parchment template margins
_NOISE_EXACT = {
    "BADBO",
    "604666",
    "2080",
    "00",
    "13356",
    "8 BE JOKE J",
    "Ž J 4 3 3 E A B",
    "№5 M²",
    "ФЮ 0",
    "(ՄԱՀ",
    "ཞྲི།",
    "குவுக்கு!",
    "ஆல்",
    "ஒக்கும்",
    "அவசகுதி",
    "())) 1 2 4",
    "-IIH",
    "INS WWS.",
    "FIVE",
    "FIVE METAL M",
    "FIVE METAL MA",
    "FIVE METAL MAS",
    "FIVE METAL MASONRY",
    "FIVEMETALMASONRY",
    "FIVE AL MASONRY",
    "FIVE TAL MAS",
    "FIVE METAL SONRY",
    "FI METAL MÁSNRY",
    "FI METAL MASNRY",
    "LIMETAL MASO",
    "VERETAL ALO",
    "AL MARY",
    "JVE ME ALAMARRY",
    "EL MASONRY",
    "3 SONR",
    "AL MASONRY",
    "METAL MASONRY",
    "FIVE EL MONEY",
    "FIVE METAMASRY",
    "2004 TAL MASONRY",
    "ETAL MONRY",
    "ETAL MASONRY",
    "IASONRY",
    "ONRY",
    "NRY",
    "RY",
    "METAL TORSO I",
    "WWW.FIVEMETALMASONRY.COM",
    "FIVEMETALMASONRY.COM",
    "ICONOGRAPHY",
    "DICTIONARY",
    "MICONOGRAPHY",
    "5 MM",
    "5MM",
    "M.M",
    "MM",
    "MAULI",
    "USH",
    "KE",
    "KES",
    "BHI",
    "AK",
    "JA",
    "RA",
    "SA",
    "MET",
    "O",
    "ДО",
    "ICR",
    "GULPL",
    "GULPH",
    "ВНОМ",
    "BHUM",
    "BHUМ",
    "TRA",
    "ICC",
    "KAPHY",
    "PHYT",
    ".HY TIME!",
    "PUTASUTRA",
    "AHYA SUTRA",
    "TRASUTRA",
    "TASUTRA",
    "SUTRA",
    "MADHYA",
    "MADHYAS",
}

_NOISE_PREFIXES = (
    "MADHYASUTRA",
    "MADRVASUTRA",
    "MADHVASUTRA",
    "WWW.",
    "HTTP://",
    "HTTPS://",
    "ALOHA PRIME",
    "ASAGRASUTRA",
    "MENTS OF IC",
    "ATION OF IMA",
    "ON OF IMA",
    "ELEMENTS OF ICC",
    "ELEMENTS OF IONARY",
    "HORNY CLASSIFICA",
    "NOGRAPHY TIMELINE",
    "GRAPHY TI",
    "GRAPHY: CLASSIF",
    "IMELINE",
    "***GADA",
    "\"TRA & MENHA",
)

_NOISE_PATTERNS = [
    # 5MM / M M / S M M logo mark OCR permutations
    re.compile(r"^[5S]?\s*\.?\s*M(?:[\s.%²A]*M)?\.?$", re.IGNORECASE),
    # Decorative scroll/creeper border OCR made exclusively of W / S / punctuation
    re.compile(r"^[WS][WS\s.:-]{0,14}$", re.IGNORECASE),
    # Decorative divider glyphs (e.g. "• << @ • .", "•<<©*", "@ • >> •", ">>)).", "****")
    re.compile(r"^[@•<>©*»«.\s()-]+$"),
]

# Controlled vocabulary: (Canonical Tag Label, list of case-insensitive regex patterns)
_CONTROLLED_VOCAB: List[Tuple[str, List[str]]] = [
    ("Apsaras", [r"\bapsaras?\b", r"\bapsarases\b"]),
    ("Celestial Beings", [r"\bcelestial\b", r"\bmaidens of water\b", r"\bnymphs?\b", r"\bgandharvas?\b", r"\byaksas?\b", r"\byakshas?\b", r"\bkinnaras?\b", r"\bvidyadharas?\b"]),
    ("Samudra Manthana", [r"\bchurned\b.*\bocean\b", r"\bsamudra\s*manthana\b", r"\bambrosia\b", r"\bamrita\b"]),
    ("Dance Postures", [r"\bdance posture\b", r"\bskilled dancers?\b", r"\bnritta\b", r"\btandava\b", r"\bkarana\b"]),
    ("Musical Instruments", [r"\bmusical instruments?\b", r"\bvina\b", r"\bflute\b", r"\bdrum\b", r"\bmridanga\b", r"\bveena\b"]),
    ("Vina", [r"\bvina\b", r"\bveena\b"]),
    ("Camara", [r"\bcamara\b", r"\bchamara\b", r"\bfly[\s-]*whisk\b"]),
    ("Sarika", [r"\bsarika\b", r"\bparrot\b"]),
    ("Silparatna", [r"\bsilparatna\b", r"\bśilparatna\b"]),
    ("Panchaloha", [r"\bpanchaloha\b", r"\bpañcaloha\b", r"\bfive metals\b"]),
    ("Lost-Wax Casting", [r"\bmadhuchistavidhana\b", r"\bmadhuchehishtavidhana\b", r"\blost[\s-]*wax\b", r"\bcire\s*perdue\b"]),
    ("Bronze & Brass Metallurgy", [r"\bbrass\b", r"\balloys?\b", r"\bmetallurg"]),
    ("Iconometry", [r"\biconometr", r"\btalamana\b", r"\btālamāna\b"]),
    ("Tala System", [r"\btala\b", r"\btāla\b", r"\bnavatala\b", r"\bdasatala\b", r"\bastatala\b"]),
    ("Navatala Proportion", [r"\bnavatala\b", r"\bnava[\s-]*tala\b"]),
    ("Dasatala Proportion", [r"\bdasatala\b", r"\bdasa[\s-]*tala\b"]),
    ("Sutra Plumb-Lines", [r"\bplumb[\s-]*lines?\b", r"\bbrahmasutra\b", r"\bmadhyasutra\b", r"\bsutra\b.*iconometr"]),
    ("Classification of Images", [r"\bclassification of images\b", r"\bcala\b.*\bacala\b", r"\bchala\b"]),
    ("Mudras & Hastas", [r"\bmudras?\b", r"\bhastas?\b", r"\bgestures?\b"]),
    ("Abhaya Mudra", [r"\babhaya\b"]),
    ("Varada Mudra", [r"\bvarada\b"]),
    ("Kataka Mudra", [r"\bkataka\b", r"\bsimhakarna\b"]),
    ("Kartarimukha", [r"\bkartarimukha\b", r"\bkartarīmukha\b"]),
    ("Anjali Mudra", [r"\banjali\b", r"\bañjali\b"]),
    ("Postures & Bhangas", [r"\bpostures?\b", r"\basanas?\b", r"\bāsanas?\b", r"\bsthanas?\b", r"\bbhangas?\b"]),
    ("Tribhanga", [r"\btribhanga\b", r"\btribhaṅga\b"]),
    ("Samabhanga", [r"\bsamabhanga\b", r"\bsamabhaṅga\b"]),
    ("Lalitasana", [r"\blalitasana\b", r"\blalitāsana\b"]),
    ("Padmasana", [r"\bpadmasana\b", r"\bpadmāsana\b"]),
    ("Crowns & Makuta", [r"\bmakuta\b", r"\bmakuṭa\b", r"\bcrowns?\b", r"\bkirita\b", r"\bkaranda\b", r"\bjatamakuta\b"]),
    ("Hairstyles & Jata", [r"\bjata\b", r"\bjaṭā\b", r"\bkesabandha\b", r"\bhairdo\b"]),
    ("Kundala (Ear Ornaments)", [r"\bkundala\b", r"\bkuṇḍala\b", r"\bear[\s-]*ornaments?\b", r"\bmazhukundala\b", r"\bmakarakundala\b"]),
    ("Siraschakra", [r"\bsiraschakra\b", r"\bśiraścakra\b"]),
    ("Yajnopavita", [r"\byajnopavita\b", r"\byajñopavīta\b", r"\bsacred thread\b"]),
    ("Hara (Necklaces)", [r"\bhara\b", r"\bhāra\b", r"\bnecklaces?\b", r"\bskandamala\b"]),
    ("Abharana (Ornaments)", [r"\babharana\b", r"\bābharaṇa\b", r"\bornamentation\b", r"\bornaments\b", r"\barmlets\b", r"\bbracelets\b", r"\bkatisutra\b", r"\bmekhala\b"]),
    ("Vastra (Sacred Attire)", [r"\bvastra\b", r"\battire\b", r"\bgarments\b"]),
    ("Anga & Upanga", [r"\banga[\s-]*bhava\b", r"\bupanga\b", r"\banga\b"]),
    ("Ayudhas (Sacred Weapons)", [r"\bayudhas?\b", r"\bāyudhas?\b", r"\bweapons?\b", r"\bemblems?\b"]),
    ("Sankha & Chakra", [r"\bsankha\b", r"\bśaṅkha\b", r"\bchakra\b", r"\bcakra\b", r"\bconch\b", r"\bdiscus\b"]),
    ("Trisula & Parasu", [r"\bsula\b", r"\btrisula\b", r"\btriśūla\b", r"\bparasu\b", r"\bparaśu\b"]),
    ("Pasa & Ankusa", [r"\bpasa\b", r"\bpāśa\b", r"\bankusa\b", r"\baṅkuśa\b", r"\bnoose\b", r"\bgoad\b"]),
    ("Gada & Srivatsa", [r"\bgada\b", r"\bgadā\b", r"\bsrivatsa\b", r"\bśrīvatsa\b"]),
    ("Prabhavali (Aureole)", [r"\bprabhavali\b", r"\bprabhāvalī\b", r"\bprabhamandala\b", r"\bthiruvachi\b", r"\baureoles?\b"]),
    ("Kirtimukha", [r"\bkirtimukha\b", r"\bkīrtimukha\b", r"\bkirti\s*mukha\b"]),
    ("Pitha (Pedestal)", [r"\bpitha\b", r"\bpīṭha\b", r"\bpedestals?\b", r"\bpadmapitha\b", r"\bbhadrapitha\b"]),
    ("Vahana (Sacred Mounts)", [r"\bvahanas?\b", r"\bvāhanas?\b", r"\bmounts?\b", r"\bnandi\b", r"\bgaruda\b", r"\bmayura\b", r"\bmusika\b"]),
    ("Floral & Decorative Motifs", [r"\bfloral motifs?\b", r"\bdecorative motifs?\b", r"\blotus\b", r"\bpadma\b", r"\bcreeper\b"]),
    ("Ganesha", [r"\bganesha\b", r"\bgaṇeśa\b", r"\bganapati\b", r"\bvinayaka\b", r"\bvināyaka\b"]),
    ("Shiva", [r"\bshiva\b", r"\bśiva\b", r"\bnataraja\b", r"\bnaṭarāja\b", r"\bdakshinamurti\b"]),
    ("Vishnu", [r"\bvishnu\b", r"\bviṣṇu\b", r"\bnarayana\b", r"\bkrishna\b", r"\brama\b"]),
    ("Devi & Shakti", [r"\bdevi\b", r"\bdevī\b", r"\bparvati\b", r"\blakshmi\b", r"\bsaraswati\b", r"\bdurga\b", r"\bkali\b"]),
    ("Iconographic Timeline", [r"\biconography timeline\b", r"\bchronological\b", r"\bchola\b", r"\bpallava\b", r"\bvijayanagara\b"]),
]

_CANONICAL_TEXT_SOURCES: List[Tuple[str, str]] = [
    (r"\bsilparatna\b|\bśilparatna\b", "Śilparatna"),
    (r"\bkashyapa\b|\bkāśyapa\b", "Kāśyapa Śilpa Śāstra"),
    (r"\bmanasara\b|\bmānasāra\b", "Mānasāra"),
    (r"\bmayamata\b", "Mayamata"),
    (r"\bsakaladhikara\b|\bsakalādhikāra\b", "Sakalādhikāra"),
    (r"\bsritattvanidhi\b|\bśrītattvanidhi\b", "Śrītattvanidhi"),
    (r"\bvishnudharmottara\b|\bviṣṇudharmottara\b", "Viṣṇudharmottara Purāṇa"),
    (r"\bsuprabhedagama\b|\bsuprabhedāgama\b", "Suprabhedāgama"),
    (r"\bkamikagama\b|\bkāmikāgama\b", "Kāmikāgama"),
    (r"\bkaranagama\b|\bkāraṇāgama\b", "Kāraṇāgama"),
]


_EDITORIAL_COLS_ENSURED = False


def ensure_editorial_columns(conn) -> None:
    """Adds structured editorial, front-matter, and review workflow columns to study_slides safely."""
    global _EDITORIAL_COLS_ENSURED
    if _EDITORIAL_COLS_ENSURED:
        return
    alter_stmts = [
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS plate_text TEXT;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS overview TEXT;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS additional_notes TEXT;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS plate_references TEXT;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS iconographic_tags TEXT;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS ai_draft_notes TEXT;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS review_status VARCHAR DEFAULT 'reviewed';",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS last_reviewed_at TIMESTAMP;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS content_version INTEGER DEFAULT 1;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS is_front_matter BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS front_matter_label VARCHAR;",
        "ALTER TABLE study_slides ADD COLUMN IF NOT EXISTS published_at TIMESTAMP;",
    ]
    for stmt in alter_stmts:
        try:
            conn.execute(stmt)
        except Exception:
            pass
    _EDITORIAL_COLS_ENSURED = True


def get_new_plate_badge_days(conn) -> int:
    """Returns configurable NEW plate badge window in days (default 14; 0 disables)."""
    try:
        row = conn.execute(
            "SELECT param_value FROM param_config WHERE param_key = 'new_plate_badge_days' LIMIT 1;"
        ).fetchone()
        if row and row[0] is not None and str(row[0]).strip() != "":
            return max(0, int(str(row[0]).strip()))
        import uuid as _uuid
        conn.execute(
            """
            INSERT INTO param_config (
                id, param_group, param_key, param_value, value_type, description,
                is_sensitive, created_by, updated_by
            ) VALUES (?, 'archive', 'new_plate_badge_days', '14', 'integer',
                'Days a newly published live plate displays the NEW badge (0 disables)', FALSE, 'system', 'system');
            """,
            (_uuid.uuid4().hex[:8],),
        )
        conn.commit()
    except Exception:
        pass
    return 14


def is_plate_new(published_at, window_days: int) -> bool:
    """Returns True iff window_days > 0 and published_at is within the last window_days."""
    if not published_at or window_days <= 0:
        return False
    try:
        from datetime import datetime, timezone
        if isinstance(published_at, str):
            s = published_at.strip().replace("Z", "+00:00")
            dt = datetime.fromisoformat(s)
        elif hasattr(published_at, "year"):
            dt = published_at
        else:
            return False
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        delta_sec = (now - dt).total_seconds()
        return -300 <= delta_sec <= (window_days * 86400)
    except Exception:
        return False


def _is_border_noise_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    up = s.upper()
    if up in _NOISE_EXACT or s in _NOISE_EXACT:
        return True
    for pref in _NOISE_PREFIXES:
        if up.startswith(pref):
            return True
    for pat in _NOISE_PATTERNS:
        if pat.match(s):
            return True
    # Stray 1-2 non-alphanumeric / OCR margin artifacts
    if len(s) <= 2 and not s.isdigit() and s.upper() == s:
        return True
    return False


def _clean_inline_watermarks(line: str) -> str:
    """Strips inline brand URLs / footer stamps glued onto text lines without altering plate wording."""
    s = line
    s = re.sub(r"\b(?:www\.)?fivemetalmasonry\.com\b", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\bFIVE\s+METAL\s+MASONRY\b", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+Panchaloha\s+Primer\s*#\s*\d+\s*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^2080\s+(?=It is the arch of effulgence)", "", s)
    return re.sub(r"\s{2,}", " ", s).strip()


def extract_faithful_plate_text_and_refs(raw_ocr: str, slide_title: str = "") -> Tuple[str, str]:
    """
    Produces a faithful, non-rewritten Plate Text transcription and separated References
    from raw_ocr, removing only decorative parchment border/logo noise.
    """
    if not raw_ocr or not raw_ocr.strip():
        return "", ""

    text = raw_ocr.replace("\r\n", "\n").replace("\r", "\n")
    # Fix known header OCR glitch on Mythics plates without touching body wording
    text = re.sub(r"\bDYTHICS\s*:\s*(\d+)", r"MYTHICS : \1", text, flags=re.IGNORECASE)

    raw_lines = [ln.strip() for ln in text.split("\n") if ln.strip()]

    # On Dictionary of Iconography plates, the top banner above "Dictionary / of / Iconography"
    # is a decorative cropped background collage of earlier Primer pages — strip that collage cleanly
    # while preserving any leading Title-Case lexicon headword (e.g. "Cinmudra") or Alphabetical Index letters.
    if "dictionary of iconography" in (slide_title or "").lower() and "alphabetic taxonomy" not in (slide_title or "").lower():
        idx_dict = next((i for i, l in enumerate(raw_lines[:24]) if l.lower() == "dictionary"), None)
        idx_ico = next((i for i, l in enumerate(raw_lines[:26]) if l.lower() in {"iconography", "miconography"}), None)
        if idx_dict is not None and idx_ico is not None and idx_ico > idx_dict:
            preserved_head: List[str] = []
            if raw_lines and re.match(r"^-?[A-Z][a-z]{2,20}$", raw_lines[0]) and raw_lines[0].lower() != "dictionary":
                preserved_head.append(raw_lines[0].lstrip("-"))
            raw_lines = preserved_head + raw_lines[idx_ico + 1 :]

    kept_lines: List[str] = []
    ref_parts: List[str] = []

    for raw_ln in raw_lines:
        ln = _clean_inline_watermarks(raw_ln.strip())
        if _is_border_noise_line(ln):
            continue

        # Detect explicit Reference / Source lines at bottom of plate
        ref_match = re.match(r"^(?:References?|Sources?)\s*[-:–—]\s*(.+)$", ln, flags=re.IGNORECASE)
        if ref_match:
            ref_val = ref_match.group(1).strip()
            ref_val = re.sub(r"\bEncylopedia\b", "Encyclopedia", ref_val, flags=re.IGNORECASE)
            if ref_val:
                ref_parts.append(ref_val)
            continue

        kept_lines.append(ln)

    # Reconstruct paragraphs & preserve list/heading lines faithfully
    output_blocks: List[str] = []
    current_para: List[str] = []

    def _flush_para():
        if not current_para:
            return
        joined = ""
        for piece in current_para:
            if not joined:
                joined = piece
            elif joined.endswith("-") and piece and piece[0].islower():
                # Rejoin hyphenated line-wrap (e.g. "Matr-\nbhuti" -> "Matr-bhuti")
                joined = joined + piece
            else:
                joined = joined + " " + piece
        output_blocks.append(re.sub(r"\s{2,}", " ", joined).strip())
        current_para.clear()

    list_or_heading_re = re.compile(
        r"^(?:\d{1,2}[A-Z]?\s*[-–—.]\s*|\d{1,2}[A-Z]?\s+[A-Z]|[•·▪]\s*|PART\s+\d+|EDITION\s+\d+|TABLE OF CONTENTS|What\?|How\?|Why\?)",
        re.IGNORECASE,
    )

    for ln in kept_lines:
        # Standalone short ALL-CAPS title banner at top of plate
        is_all_caps_heading = (
            len(ln) <= 52
            and ln == ln.upper()
            and any(c.isalpha() for c in ln)
            and not ln.endswith(".")
        )
        if is_all_caps_heading or list_or_heading_re.match(ln):
            _flush_para()
            # Clean stray standalone dash lines
            if ln in {"-", "–", "—"}:
                continue
            output_blocks.append(ln)
        else:
            if ln in {"-", "–", "—"}:
                continue
            current_para.append(ln)

    _flush_para()

    # Remove redundant top banner headings that merely repeat series/title in ALL CAPS if body follows,
    # as well as stray ornament digits (e.g. "20", "6", "4 5 1") sitting above an ALL-CAPS plate heading
    changed_head = True
    while changed_head and len(output_blocks) > 1:
        changed_head = False
        if (
            re.match(r"^[\d\s]{1,6}$", output_blocks[0])
            and output_blocks[1] == output_blocks[1].upper()
            and any(c.isalpha() for c in output_blocks[1])
        ):
            output_blocks.pop(0)
            changed_head = True
            continue
        if output_blocks[0] == output_blocks[0].upper() and len(output_blocks[0]) <= 48:
            first_up = output_blocks[0]
            if any(k in first_up for k in ("PANCHALOHA PRIMER", "MYTHICS", "TALA", "ICONOGRAPHY")):
                output_blocks.pop(0)
                changed_head = True

    plate_text = "\n\n".join(b for b in output_blocks if b).strip()

    # Also surface canonical shastra texts explicitly cited inside the plate text
    combined_for_sources = f"{plate_text} {' '.join(ref_parts)}"
    cited_canons: List[str] = []
    for pat, canon_label in _CANONICAL_TEXT_SOURCES:
        if re.search(pat, combined_for_sources, flags=re.IGNORECASE):
            # Add if not already substring of ref_parts
            if not any(canon_label.lower() in r.lower() or pat.strip(r"\b").split("|")[0] in r.lower() for r in ref_parts):
                cited_canons.append(canon_label)

    all_refs = []
    if cited_canons:
        all_refs.extend(cited_canons)
    if ref_parts:
        all_refs.extend(ref_parts)
    references_str = "; ".join(all_refs).strip()

    return plate_text, references_str


def derive_material_iconographic_tags(
    slide_title: str,
    overview: str,
    plate_text: str,
    series_name: str = "",
    max_tags: int = 8,
) -> List[str]:
    """
    Maps only concepts materially present in this specific plate's title, overview, or plate_text
    to controlled vocabulary terms — never generic fallback tags.
    """
    haystack = f"{slide_title or ''}\n{overview or ''}\n{plate_text or ''}"
    matched: List[str] = []
    for label, patterns in _CONTROLLED_VOCAB:
        for pat in patterns:
            if re.search(pat, haystack, flags=re.IGNORECASE):
                matched.append(label)
                break
        if len(matched) >= max_tags:
            break

    if not matched and series_name:
        clean_ser = series_name.strip()
        if clean_ser:
            matched.append(clean_ser)
    return matched


def parse_tags_json(raw_val: Any) -> List[str]:
    if not raw_val:
        return []
    if isinstance(raw_val, list):
        return [str(x).strip() for x in raw_val if str(x).strip()]
    if isinstance(raw_val, str):
        s = raw_val.strip()
        if s.startswith("["):
            try:
                arr = json.loads(s)
                if isinstance(arr, list):
                    return [str(x).strip() for x in arr if str(x).strip()]
            except Exception:
                pass
        return [p.strip() for p in s.split(",") if p.strip()]
    return []


def backfill_editorial_fields(conn) -> Dict[str, int]:
    """
    One-time idempotent migration:
    - Populates overview, faithful plate_text, plate_references, iconographic_tags, and ai_draft_notes
      for slides where plate_text IS NULL.
    - Never overwrites slides where review_status = 'reviewed' and plate_text is already populated.
    - Fixes truncated ~160-character studies.summary_markdown using the lead slide's complete overview.
    """
    ensure_editorial_columns(conn)
    rows = conn.execute("""
        SELECT sl.id, sl.study_id, sl.slide_title, sl.caption, sl.extracted_ocr_text,
               sl.cleaned_text, sl.plate_text, sl.overview, ser.name AS series_name
        FROM study_slides sl
        JOIN studies st ON st.id = sl.study_id
        LEFT JOIN series ser ON ser.id = st.series_id
        WHERE sl.plate_text IS NULL OR TRIM(sl.plate_text) = '';
    """).fetchall()

    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    updated_slides = 0

    for r in rows:
        sl_id, st_id, sl_title, caption, raw_ocr, legacy_cleaned, cur_pt, cur_ov, ser_name = r
        plate_text, refs = extract_faithful_plate_text_and_refs(raw_ocr or "", slide_title=sl_title or "")
        overview = (caption or "").strip()
        if not overview:
            # Take first complete sentence of plate_text if caption was empty
            first_sent = re.split(r"(?<=[.!?])\s+", plate_text or "")[0].strip()
            overview = first_sent[:280] if first_sent else (sl_title or "Archival iconographic study.")

        tags = derive_material_iconographic_tags(
            slide_title=sl_title or "",
            overview=overview,
            plate_text=plate_text,
            series_name=ser_name or "",
        )
        # Preserve legacy AI-expanded Markdown internally in ai_draft_notes; do NOT publish in additional_notes
        ai_draft = (legacy_cleaned or "").strip() or None

        conn.execute(
            """
            UPDATE study_slides
            SET plate_text = ?,
                overview = ?,
                plate_references = ?,
                iconographic_tags = ?,
                ai_draft_notes = COALESCE(ai_draft_notes, ?),
                review_status = COALESCE(review_status, 'reviewed'),
                last_reviewed_at = COALESCE(last_reviewed_at, ?),
                content_version = COALESCE(content_version, 1)
            WHERE id = ?;
            """,
            (
                plate_text,
                overview,
                refs or None,
                json.dumps(tags, ensure_ascii=False),
                ai_draft,
                now_utc,
                sl_id,
            ),
        )
        updated_slides += 1

    # Fix mid-word truncated studies.summary_markdown (~160 chars of raw OCR) using lead slide's complete overview
    trunc_rows = conn.execute("""
        SELECT st.id, st.summary_markdown,
               (SELECT sl.overview FROM study_slides sl WHERE sl.study_id = st.id ORDER BY sl.slide_number ASC LIMIT 1) AS lead_overview
        FROM studies st;
    """).fetchall()

    fixed_studies = 0
    for st_id, sum_md, lead_ov in trunc_rows:
        cur = (sum_md or "").strip()
        if lead_ov and (not cur or (145 <= len(cur) <= 170 and not cur.endswith((".", "!", "?", "”", '"')))):
            conn.execute("UPDATE studies SET summary_markdown = ? WHERE id = ?;", (lead_ov.strip(), st_id))
            fixed_studies += 1

    conn.commit()
    return {"updated_slides": updated_slides, "fixed_studies": fixed_studies}
