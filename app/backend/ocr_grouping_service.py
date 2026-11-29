"""
FMM Study-Grouping Inference Service.

Given a bulk batch of OCR'd plates, infer which STUDY each plate belongs to so a
single upload can be split into multiple studies (series -> studies -> plates).

Design (confirmed with product owner):
  - HEADER-PRIMARY: every plate's header carries the study name; that is the
    primary grouping signal and is always present.
  - TOC-OPTIONAL: a Table-of-Contents plate, when present and complete, is used
    only to canonicalize study titles / numbers / order. Never required
    (ongoing series may have a partial or absent TOC).
  - EXISTING-STUDY ATTACH: a plate header matching a study already in the series
    attaches to that study instead of creating a duplicate (incremental loads).
  - ENGINE: Gemini performs the grouping when a key is reachable; otherwise a
    deterministic text/regex heuristic runs over the already-OCR'd text (incl.
    Windows-OCR text). OCR image->text is a separate, unchanged pipeline.
"""
import re
import json
from typing import List, Dict, Any, Optional

from database import get_db, get_param
from embedding_service import normalize_indic_phonetics, trigram_similarity

try:
    from ocr_service import get_gemini_api_key
except Exception:  # pragma: no cover - defensive
    def get_gemini_api_key() -> str:
        return ""

try:
    from config import LLM_MODEL, IMAGES_STORAGE_DIR
except Exception:  # pragma: no cover
    LLM_MODEL = "gemini-2.5-flash"
    IMAGES_STORAGE_DIR = None

# Minimum confidence before we trust a vision-derived study title over the
# first-OCR-line heuristic. Tunable; non-book-page photos often land ~0.5-0.8.
_VISION_TITLE_MIN_CONFIDENCE = 0.4
# Safety cap: skip per-plate vision calls for very large batches to bound cost/latency.
_VISION_MAX_PLATES = 60

# Image-aware study-title inference prompt. Unlike the OCR prompt (which only
# transcribes), this asks the model to REASON about the plate layout and return
# the study/section heading — robust to museum photos where the heading is NOT
# the first text line (e.g. WhatsApp bronzes with only a caption/accession no.).
PROMPT_STUDY_TITLE_VISION = (
    "You are a Shilpa Shastra archivist cataloguing a scanned iconography plate. "
    "Look at the IMAGE and determine the STUDY / SECTION HEADING this plate belongs to "
    "(the scholarly subject title, e.g. 'Nataraja: Ananda Tandava', '32 Forms of Ganesha', "
    "'Facial Modelling in Chola Bronzes'). The heading may appear anywhere, or may be absent "
    "when the plate is just a museum/field photo bearing only a caption or accession number.\n"
    "Rules:\n"
    "- Preserve Sanskrit IAST diacritics exactly.\n"
    "- study_title = the overarching study/section name, NOT a per-figure caption or page number.\n"
    "- If no clear study heading is visible, set study_title to null and give low confidence.\n"
    "- is_front_matter = true for title pages, tables of contents, prefaces, indexes.\n"
    "Respond ONLY with JSON in this exact shape:\n"
    "{\n"
    '  "study_title": "..." or null,\n'
    '  "plate_caption": "..." or null,\n'
    '  "is_front_matter": false,\n'
    '  "confidence": 0.0\n'
    "}"
)


def _resolve_image_fs_path(image_url: Optional[str]):
    """
    Map a plate's image_url (e.g. '/storage/images/<slug>/<file>') to a filesystem
    path under IMAGES_STORAGE_DIR. Returns a path string if the file exists, else None.
    """
    if not image_url:
        return None
    try:
        from pathlib import Path
        # Already a real local path?
        p = Path(image_url)
        if p.is_file():
            return str(p)
        if IMAGES_STORAGE_DIR is None:
            return None
        rel = image_url.replace("\\", "/").lstrip("/")
        for prefix in ("storage/images/", "images/"):
            if rel.startswith(prefix):
                rel = rel[len(prefix):]
                break
        candidate = Path(IMAGES_STORAGE_DIR) / rel
        return str(candidate) if candidate.is_file() else None
    except Exception:
        return None


def infer_plate_study_title_from_image(image_url: Optional[str]) -> Optional[Dict[str, Any]]:
    """
    Image-aware study-title inference for a single plate. Opens the image and asks
    the vision model for a structured heading. Returns a dict
    {study_title, plate_caption, is_front_matter, confidence} or None on any failure
    (no key / no image / parse error) so callers fall back to the OCR-line heuristic.
    """
    api_key = get_gemini_api_key()
    if not api_key:
        return None
    fs_path = _resolve_image_fs_path(image_url)
    if not fs_path:
        return None
    try:
        from google import genai
        from PIL import Image

        client = genai.Client(api_key=api_key)
        img = Image.open(fs_path)
        resp = client.models.generate_content(
            model=LLM_MODEL,
            contents=[img, PROMPT_STUDY_TITLE_VISION],
        )
        txt = (resp.text or "").strip()
        if not txt:
            return None
        txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.I)
        txt = re.sub(r"\s*```$", "", txt).strip()
        data = json.loads(txt)
        title = data.get("study_title")
        title = title.strip() if isinstance(title, str) else None
        try:
            conf = float(data.get("confidence", 0.0))
        except Exception:
            conf = 0.0
        return {
            "study_title": title or None,
            "plate_caption": (data.get("plate_caption") or None),
            "is_front_matter": bool(data.get("is_front_matter")),
            "confidence": conf,
        }
    except Exception as e:
        print(f"Vision study-title inference failed for {image_url}: {e}")
        return None


def _effective_header(p: Dict[str, Any]) -> str:
    """
    Study header for grouping. Prefers a confident vision-derived title (set on the
    plate as 'vision_title'); otherwise falls back to the first-OCR-line heuristic.
    """
    vt = p.get("vision_title")
    if vt and float(p.get("vision_confidence", 0.0) or 0.0) >= _VISION_TITLE_MIN_CONFIDENCE:
        return str(vt).strip()
    return extract_study_header(p.get("raw_ocr"), p.get("cleaned_ocr"))


def _effective_front_matter(p: Dict[str, Any]) -> bool:
    """Front-matter detection combining the text heuristic with the vision flag."""
    if p.get("vision_is_front_matter"):
        return True
    return _is_front_matter(p.get("raw_ocr", ""), p.get("cleaned_ocr", ""))

_FRONT_MATTER_HINTS = (
    "table of contents", "contents", "introduction", "preface",
    "foreword", "acknowledg", "copyright", "title page", "index",
)
_TOC_HINTS = ("table of contents", "contents")


def extract_study_header(raw_text: Optional[str], cleaned_text: Optional[str]) -> str:
    candidate = ""
    BANNER_SKIP = (
        "five metal masonry",
        "fivemetalmasonry.com",
        "iconography",
        "shilpa shastra",
        "god is in the details",
        "panchaloha primer",
    )

    if raw_text:
        raw_lines = [ln.strip() for ln in re.split(r"[\r\n]+", raw_text) if ln.strip()]
        for idx, ln in enumerate(raw_lines):
            clean_l = ln.lower().strip()
            clean_l = re.sub(r"^[.\-•–—\s]+", "", clean_l)
            if any(clean_l == b or clean_l.startswith(b) for b in BANNER_SKIP):
                continue
            if "century" in clean_l or "museum" in clean_l:
                continue
            if len(re.sub(r"[^A-Za-z]", "", ln)) >= 3:
                candidate = re.sub(r"^[.\-•–—\s]+", "", ln)
                if idx + 1 < len(raw_lines):
                    next_l = raw_lines[idx + 1].strip()
                    next_clean = next_l.lower()
                    if (
                        next_clean.startswith("and ")
                        or next_clean == "attendant"
                        or (len(next_l) < 20 and not any(w in next_clean for w in ("century", "museum", "five", "smm", "govt")))
                    ):
                        candidate += " " + next_l
                break
    if not candidate and cleaned_text:
        words = [w for w in cleaned_text.split() if w.lower() not in ("five", "metal", "masonry", "fivemetalmasonry.com", "god", "details")]
        candidate = " ".join(words[:8])

    candidate = re.sub(r"^(plate|pl\.?|page|p\.?|fig\.?|figure|no\.?)\s*\d+[:.\-)]?\s*", "", candidate, flags=re.I)
    candidate = re.sub(r"\s*\b\d{1,5}\b\s*$", "", candidate)
    candidate = " ".join(candidate.split()[:9])
    return candidate.strip(" .:-\u2013\u2014\u2022\t")


def _norm_key(text: str) -> str:
    """Normalized comparison key for header/title matching."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", normalize_indic_phonetics(text)).strip()


def _is_front_matter(raw_text: str, cleaned_text: str) -> bool:
    blob = f"{raw_text or ''} {cleaned_text or ''}".lower()
    return any(h in blob for h in _FRONT_MATTER_HINTS)


def _parse_toc(plate_text: str) -> List[Dict[str, Any]]:
    """
    Heuristic TOC parse: lines of the form '<Study Title> .... <page>'.
    Returns [{title, start_page}] in document order. Empty when not parseable.
    """
    entries: List[Dict[str, Any]] = []
    if not plate_text:
        return entries
    for ln in re.split(r"[\r\n]+", plate_text):
        ln = ln.strip()
        if not ln:
            continue
        m = re.match(r"^(.*?)[\.\s]{2,}(\d{1,5})\s*$", ln)
        if not m:
            m = re.match(r"^(.+?)\s+(\d{1,5})\s*$", ln)
        if m:
            title = m.group(1).strip(" .:-\u2013\u2014\t")
            if len(re.sub(r"[^A-Za-z]", "", title)) >= 3:
                entries.append({"title": title, "start_page": int(m.group(2))})
    return entries


def _load_existing_studies(conn, series_id: Optional[int]) -> List[Dict[str, Any]]:
    try:
        if series_id is not None:
            rows = conn.execute(
                "SELECT id, title, study_number FROM studies WHERE series_id = ? ORDER BY study_number ASC",
                (series_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, title, study_number FROM studies ORDER BY study_number ASC"
            ).fetchall()
    except Exception:
        rows = []
    return [{"id": r[0], "title": r[1] or "", "study_number": r[2] or "", "key": _norm_key(r[1] or "")} for r in rows]


def _match_existing(header_key: str, existing: List[Dict[str, Any]], threshold: float = 0.62):
    """Return the best existing study matching this header key, or None."""
    if not header_key:
        return None
    best, best_score = None, 0.0
    for st in existing:
        if not st["key"]:
            continue
        if header_key == st["key"] or header_key in st["key"] or st["key"] in header_key:
            return st
        score = trigram_similarity(header_key, st["key"])
        if score > best_score:
            best, best_score = st, score
    return best if best_score >= threshold else None


def _heuristic_grouping(plates: List[Dict[str, Any]], existing: List[Dict[str, Any]], toc: List[Dict[str, Any]]):
    """
    Header-primary deterministic grouping. Returns (groups, engine_used).
    Each group: {study_id?, study_title, study_number, is_front_matter, plate_indices[]}.
    """
    toc_keys = [{"title": t["title"], "key": _norm_key(t["title"])} for t in toc]
    groups: List[Dict[str, Any]] = []
    key_to_group: Dict[str, Dict[str, Any]] = {}
    new_study_seq = 0

    for p in plates:
        header = _effective_header(p)
        hkey = _norm_key(header)
        front = _effective_front_matter(p)

        # 1. Attach to an existing study in the series
        match = _match_existing(hkey, existing) if hkey else None
        if match:
            gid = f"existing::{match['id']}"
            grp = key_to_group.get(gid)
            if not grp:
                grp = {
                    "study_id": match["id"],
                    "study_title": match["title"],
                    "study_number": match["study_number"],
                    "is_front_matter": False,
                    "plate_indices": [],
                }
                key_to_group[gid] = grp
                groups.append(grp)
            grp["plate_indices"].append(p["index"])
            continue

        # 2. Group with other batch plates sharing the header
        gid = hkey or (f"frontmatter" if front else f"ungrouped::{p['index']}")
        grp = key_to_group.get(gid)
        if not grp:
            # Canonicalize title via TOC when a close match exists
            title = header or ("Front Matter" if front else "Untitled Study")
            if toc_keys and hkey:
                best_t, best_s = None, 0.0
                for t in toc_keys:
                    s = trigram_similarity(hkey, t["key"]) if t["key"] else 0.0
                    if s > best_s:
                        best_t, best_s = t, s
                if best_t and best_s >= 0.6:
                    title = best_t["title"]
            new_study_seq += 1
            grp = {
                "study_id": None,
                "study_title": title,
                "study_number": f"Study {new_study_seq:03d}",
                "is_front_matter": front,
                "plate_indices": [],
            }
            key_to_group[gid] = grp
            groups.append(grp)
        grp["plate_indices"].append(p["index"])

    return groups, "heuristic (fallback)"


def _gemini_grouping(plates, existing, toc):
    """
    Gemini-powered grouping. Returns (groups, 'gemini') or raises/falls through to None.
    """
    api_key = get_gemini_api_key()
    if not api_key:
        return None
    try:
        from google import genai
        client = genai.Client(api_key=api_key)

        headers = [
            {
                "index": p["index"],
                "header": _effective_header(p),
                "text_preview": (p.get("cleaned_ocr") or "")[:200],
            }
            for p in plates
        ]
        prompt = (
            "You are grouping scanned plates of a scholarly iconography series into STUDIES.\n"
            "Each plate's header carries its study name. Group plates that belong to the same study.\n"
            "Prefer attaching to an EXISTING study title when a plate clearly belongs to it.\n\n"
            f"EXISTING studies in this series: {json.dumps([e['title'] for e in existing])}\n"
            f"Optional table-of-contents titles (may be incomplete): {json.dumps([t['title'] for t in toc])}\n\n"
            f"PLATES: {json.dumps(headers)}\n\n"
            "Return ONLY JSON: {\"groups\":[{\"study_title\":str,\"existing\":bool,"
            "\"is_front_matter\":bool,\"plate_indices\":[int,...]}]}. "
            "Order groups by first appearance; keep every plate index exactly once."
        )
        resp = client.models.generate_content(model=LLM_MODEL, contents=[prompt])
        txt = (resp.text or "").strip()
        txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.I)
        txt = re.sub(r"\s*```$", "", txt).strip()
        data = json.loads(txt)

        existing_by_key = {e["key"]: e for e in existing}
        groups = []
        seen = set()
        seq = 0
        for g in data.get("groups", []):
            title = (g.get("study_title") or "Untitled Study").strip()
            idxs = [int(i) for i in g.get("plate_indices", []) if isinstance(i, (int, float, str)) and str(i).isdigit()]
            idxs = [i for i in idxs if i not in seen]
            if not idxs:
                continue
            seen.update(idxs)
            match = existing_by_key.get(_norm_key(title)) or _match_existing(_norm_key(title), existing)
            if match:
                groups.append({
                    "study_id": match["id"], "study_title": match["title"],
                    "study_number": match["study_number"], "is_front_matter": False,
                    "plate_indices": idxs,
                })
            else:
                seq += 1
                groups.append({
                    "study_id": None, "study_title": title,
                    "study_number": f"Study {seq:03d}",
                    "is_front_matter": bool(g.get("is_front_matter")),
                    "plate_indices": idxs,
                })
        # Any plate the model dropped -> append as its own group so nothing is lost
        leftover = [p["index"] for p in plates if p["index"] not in seen]
        if leftover:
            seq += 1
            groups.append({
                "study_id": None, "study_title": "Unassigned Plates",
                "study_number": f"Study {seq:03d}", "is_front_matter": False,
                "plate_indices": leftover,
            })
        if not groups:
            return None
        return groups, "gemini"
    except Exception as e:
        print(f"Gemini grouping failed, falling back to heuristic: {e}")
        return None


def infer_study_groupings(series_id: Optional[int], plates: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Main entry point. `plates` is a list of dicts with at least:
      index (int), slide_number (int, optional), raw_ocr (str), cleaned_ocr (str).
    Returns {engine_used, front_matter_count, groups:[...]} with suggested_public per plate index.
    """
    conn = get_db()
    ongoing_start_num = 1
    completed_start_num = 1
    existing_pub_count = 0
    existing_total_slides = 0
    is_ongoing_series = False
    is_completed_series = False
    try:
        try:
            front_n = int(float(get_param(conn, "public_front_matter_count", "3") or 3))
        except Exception:
            front_n = 3
        existing = _load_existing_studies(conn, series_id)
        if series_id:
            from gitd_profile_service import (
                format_display_plate_number,
                infer_completed_front_matter_labels,
                is_series_ongoing,
                next_completed_content_plate_number,
                next_ongoing_plate_number,
                normalize_plate_label_for_display,
            )
            st_row = conn.execute(
                "SELECT COALESCE(study_status, 'ongoing') FROM series WHERE id = ?",
                (int(series_id),),
            ).fetchone()
            ser_status = str(st_row[0] if st_row else "ongoing").strip().lower()
            is_ongoing_series = ser_status == "ongoing"
            is_completed_series = ser_status == "completed"
            tot_row = conn.execute(
                """
                SELECT COUNT(*), COALESCE(SUM(CASE WHEN sl.is_public = TRUE THEN 1 ELSE 0 END), 0)
                FROM study_slides sl
                JOIN studies st ON st.id = sl.study_id
                WHERE st.series_id = ?
                """,
                (int(series_id),),
            ).fetchone()
            existing_total_slides = int(tot_row[0] or 0) if tot_row else 0
            existing_pub_count = int(tot_row[1] or 0) if tot_row else 0
            if is_ongoing_series:
                ongoing_start_num = next_ongoing_plate_number(conn, int(series_id))
            elif is_completed_series:
                completed_start_num = next_completed_content_plate_number(conn, int(series_id))
    finally:
        conn.close()

    # Order plates by slide_number when present so "first N" is series order
    ordered = sorted(plates, key=lambda p: (p.get("slide_number") if p.get("slide_number") is not None else p.get("index", 0)))
    for i, p in enumerate(ordered):
        p.setdefault("index", i)

    # Completed monograph series (study_status == 'completed', e.g. Panchaloha Primer, Tala, Mythics, BronzeCast):
    # Leading Title, Brief description, and Table of Contents (1..X cards) are unnumbered Front Matter;
    # actual study content plates begin at Plate 001 immediately after the last ToC / introductory plate.
    if is_completed_series:
        from gitd_profile_service import (
            format_display_plate_number,
            infer_completed_front_matter_labels,
            normalize_plate_label_for_display,
        )
        fm_labels = (
            infer_completed_front_matter_labels(ordered)
            if existing_total_slides == 0
            else [(p.get("front_matter_label") or ("Front Matter" if p.get("is_front_matter") else None)) for p in ordered]
        )
        fm_count = sum(1 for lbl in fm_labels if lbl)
        content_in_batch = len(ordered) - fm_count
        projected_max = (completed_start_num - 1) + max(0, content_in_batch)
        completed_groups: List[Dict[str, Any]] = []
        content_seq = completed_start_num - 1

        for offset, p in enumerate(ordered):
            p_idx = p["index"]
            fm_lbl = fm_labels[offset]
            raw_title = (p.get("slide_title") or "").strip()
            if not raw_title or raw_title.lower().startswith("curated plate"):
                raw_title = _effective_header(p)

            if fm_lbl:
                clean_title = raw_title or fm_lbl
                sug_pub = [p_idx] if existing_total_slides == 0 else []
                completed_groups.append({
                    "study_id": None,
                    "study_title": clean_title,
                    "study_number": fm_lbl,
                    "is_front_matter": True,
                    "front_matter_label": fm_lbl,
                    "plate_indices": [p_idx],
                    "suggested_public": sug_pub,
                })
            else:
                content_seq += 1
                disp_badge = format_display_plate_number(content_seq, total=projected_max)
                clean_title = raw_title or f"Study Plate ({disp_badge})"
                # Suggest Plate 001 (or up to front_n if no front matter) as open-access preview on fresh tome
                is_open_sample = existing_total_slides == 0 and (
                    (fm_count > 0 and content_seq == 1) or (fm_count == 0 and content_seq <= front_n)
                )
                completed_groups.append({
                    "study_id": None,
                    "study_title": clean_title,
                    "study_number": disp_badge,
                    "is_front_matter": False,
                    "front_matter_label": None,
                    "plate_indices": [p_idx],
                    "suggested_public": [p_idx] if is_open_sample else [],
                })

        return {
            "engine_used": "completed_book_pagination",
            "front_matter_count": fm_count if fm_count > 0 else front_n,
            "toc_detected": any("contents" in (lbl or "").lower() for lbl in fm_labels),
            "existing_studies": [
                {
                    "id": e["id"],
                    "title": e["title"],
                    "study_number": normalize_plate_label_for_display(e["study_number"], total=projected_max),
                }
                for e in existing
            ],
            "groups": completed_groups,
        }

    # Ongoing series (study_status == 'ongoing', e.g. God is in the Details, Roopam, Mudra, etc.):
    # each plate is an independent study numbered chronologically (001..999, then 4-digit at 1000+),
    # displayed reverse-chronologically (newest first), and stored with 4-digit backend padding.
    if is_ongoing_series:
        from gitd_profile_service import format_display_plate_number, normalize_plate_label_for_display
        remaining_pub = max(0, front_n - existing_pub_count)
        pub_indices = {p["index"] for p in ordered[:remaining_pub]}
        projected_max = ongoing_start_num + max(0, len(ordered) - 1)
        ongoing_groups: List[Dict[str, Any]] = []
        for offset, p in enumerate(ordered):
            plate_num = ongoing_start_num + offset
            raw_title = (p.get("slide_title") or "").strip()
            if not raw_title or raw_title.lower().startswith("curated plate"):
                raw_title = _effective_header(p)
            disp_badge = format_display_plate_number(plate_num, total=projected_max)
            clean_title = raw_title or f"Archival Study ({disp_badge})"
            p_idx = p["index"]
            ongoing_groups.append({
                "study_id": None,
                "study_title": clean_title,
                "study_number": disp_badge,
                "is_front_matter": False,
                "plate_indices": [p_idx],
                "suggested_public": [p_idx] if p_idx in pub_indices else [],
            })
        return {
            "engine_used": "ongoing_chronological",
            "front_matter_count": front_n,
            "toc_detected": False,
            "existing_studies": [
                {
                    "id": e["id"],
                    "title": e["title"],
                    "study_number": normalize_plate_label_for_display(e["study_number"], total=projected_max),
                }
                for e in existing
            ],
            "groups": ongoing_groups,
        }

    # Image-aware study-title inference: look at each plate's picture to derive the
    # study heading, robust to museum/WhatsApp photos where the heading is not the
    # first OCR line. Confident results override the first-line heuristic downstream.
    # Gated on an API key and bounded for cost/latency; any failure falls back cleanly.
    if get_gemini_api_key() and len(ordered) <= _VISION_MAX_PLATES:
        _vision_cache: Dict[str, Dict[str, Any]] = {}
        for p in ordered:
            img = p.get("image_url")
            if not img:
                continue
            info = _vision_cache.get(img)
            if info is None:
                info = infer_plate_study_title_from_image(img)
                if info is not None:
                    _vision_cache[img] = info
            if info:
                if info.get("study_title"):
                    p["vision_title"] = info["study_title"]
                    p["vision_confidence"] = info.get("confidence", 0.0)
                if info.get("is_front_matter"):
                    p["vision_is_front_matter"] = True

    # Detect + parse an optional TOC plate (first plate whose text looks like a TOC)
    toc: List[Dict[str, Any]] = []
    for p in ordered:
        blob = f"{p.get('raw_ocr','')} {p.get('cleaned_ocr','')}".lower()
        if any(h in blob for h in _TOC_HINTS):
            toc = _parse_toc(p.get("raw_ocr") or p.get("cleaned_ocr") or "")
            if toc:
                break

    result = _gemini_grouping(ordered, existing, toc)
    if result is None:
        groups, engine_used = _heuristic_grouping(ordered, existing, toc)
    else:
        groups, engine_used = result

    # Suggested public: first N plate indices in series order
    first_n_indices = {p["index"] for p in ordered[:max(0, front_n)]}
    for g in groups:
        g["suggested_public"] = sorted(i for i in g["plate_indices"] if i in first_n_indices)

    return {
        "engine_used": engine_used,
        "front_matter_count": front_n,
        "toc_detected": bool(toc),
        "existing_studies": [{"id": e["id"], "title": e["title"], "study_number": e["study_number"]} for e in existing],
        "groups": groups,
    }
