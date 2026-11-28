"""
Batch Contextual AI Tagging & Re-Indexing Script (Gemini 2.5 Flash)
------------------------------------------------------------------
Reads every published plate's faithful plate_text through the Section 14
4-Layer Structured JSON prompt (Character name, Associated with, Type,
Role, Form/Features/Countenance/Posture, Ornamentation/Attire/Attributes,
Accompanied by, Legend/Narrative), excludes incidental parenthetical mentions
(e.g. Vishnu on Aruna), registers clean canonical terms + aliases into
taxonomy_terms / term_aliases, updates plate_taxonomy, and immediately
re-indexes PostgreSQL search_documents.

Usage:
  PYTHONPATH=app/backend app/.venv/bin/python app/backend/batch_contextual_tagger.py
  PYTHONPATH=app/backend app/.venv/bin/python app/backend/batch_contextual_tagger.py --plate pl_mythics_006
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional

import config  # noqa: F401
from core_search_schema import ensure_core_search_schema, reindex_plate_search_document
from database import get_db
from embedding_service import strip_diacritics
from ocr_service import get_gemini_api_key, run_4layer_structured_ocr_analysis


_CATEGORY_TO_TYPE_ID: Dict[str, int] = {
    "character / subject": 7,
    "mythological character": 7,
    "associated divinity": 1,
    "divinity": 1,
    "type / classification": 7,
    "role": 2,
    "iconographic form": 2,
    "form / posture / countenance": 9,
    "asana & sthana": 9,
    "mudra & hasta": 10,
    "ornamentation / attire / attribute": 12,
    "abharana": 12,
    "attire": 13,
    "headgear & hairstyle": 14,
    "ayudha & attributes": 11,
    "accompanied by": 7,
    "vahana": 15,
    "legend / narrative": 8,
    "mythological narrative": 8,
    "iconometry": 16,
    "sculptural element": 17,
    "material & technique": 18,
}


def _resolve_or_create_term(conn, term_id: Optional[str], candidate: str, category: str, aliases: List[str]) -> Optional[str]:
    clean_name = re.sub(r"\s+", " ", (candidate or "").strip())
    if not clean_name or len(clean_name) < 2:
        return None

    # 1. Reuse provided valid term_id
    if term_id:
        row = conn.execute("SELECT id FROM taxonomy_terms WHERE id = ? LIMIT 1;", (term_id.strip(),)).fetchone()
        if row:
            tid = row[0]
            _upsert_aliases(conn, tid, aliases)
            return tid

    # 2. Match existing term by slug or canonical_name (diacritic-insensitive)
    ascii_name = strip_diacritics(clean_name)
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
    if not slug:
        return None
    row = conn.execute(
        "SELECT id FROM taxonomy_terms WHERE LOWER(slug) = ? OR LOWER(canonical_name) = ? LIMIT 1;",
        (slug, ascii_name.lower()),
    ).fetchone()
    if row:
        tid = row[0]
        _upsert_aliases(conn, tid, aliases)
        return tid

    # 3. Create new controlled taxonomy term cleanly
    ttype = _CATEGORY_TO_TYPE_ID.get((category or "").strip().lower(), 3)
    new_tid = f"t_ai_{slug.replace('-', '_')}"[:52]
    if not conn.execute("SELECT 1 FROM taxonomy_terms WHERE id = ?;", (new_tid,)).fetchone():
        conn.execute(
            """
            INSERT INTO taxonomy_terms (
                id, taxonomy_type_id, parent_id, canonical_name, iast_name, slug, is_active, display_order
            ) VALUES (?, ?, NULL, ?, ?, ?, TRUE, 0);
            """,
            (new_tid, ttype, ascii_name, clean_name, slug),
        )
    _upsert_aliases(conn, new_tid, aliases)
    return new_tid


def _upsert_aliases(conn, term_id: str, aliases: List[str]) -> None:
    for al in aliases or []:
        al_c = re.sub(r"\s+", " ", str(al or "").strip())
        if len(al_c) < 2:
            continue
        exists = conn.execute(
            "SELECT 1 FROM term_aliases WHERE term_id = ? AND LOWER(alias) = LOWER(?);",
            (term_id, al_c),
        ).fetchone()
        if not exists:
            al_id = f"al_{term_id}_{re.sub(r'[^a-z0-9]+', '_', strip_diacritics(al_c).lower()).strip('_')}"[:60]
            try:
                conn.execute(
                    "INSERT INTO term_aliases (id, term_id, alias, alias_type, is_searchable) VALUES (?, ?, ?, 'synonym', TRUE);",
                    (al_id, term_id, al_c),
                )
            except Exception:
                pass


def process_plates(plate_filter: Optional[str] = None, limit: Optional[int] = None) -> None:
    api_key = get_gemini_api_key()
    if not api_key:
        print("ERROR: GEMINI_API_KEY is not configured in app/.env or app_settings.")
        print("Get a key at https://aistudio.google.com/apikey and add GEMINI_API_KEY=AIza... to app/.env")
        sys.exit(1)

    conn = get_db()
    try:
        ensure_core_search_schema(conn)
        sql = """
            SELECT sl.id, sl.study_id, COALESCE(sl.slide_title, st.title, ''), COALESCE(sl.plate_text, sl.extracted_ocr_text, '')
            FROM study_slides sl
            JOIN studies st ON st.id = sl.study_id
            WHERE st.status = 'published'
        """
        params = []
        if plate_filter:
            sql += " AND sl.id = ?"
            params.append(plate_filter)
        sql += " ORDER BY sl.id ASC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        rows = conn.execute(sql, params).fetchall()
        print(f"Processing {len(rows)} plates with Gemini 4-Layer Contextual Tagger...")

        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        ok_count = 0
        for idx, (pid, st_id, title, ptext) in enumerate(rows, 1):
            if not ptext or len(ptext.strip()) < 15:
                continue
            analysis = run_4layer_structured_ocr_analysis(raw_ocr=ptext, slide_title=title)
            if analysis.get("engine") != "gemini_4layer_json":
                print(f"  [{idx}/{len(rows)}] {pid} — skipped (Gemini fallback)")
                continue

            tags = analysis.get("layer_4_suggested_tags") or []
            if not tags:
                continue

            # Replace plate_taxonomy for this plate cleanly with Gemini's contextual tags
            conn.execute("DELETE FROM plate_taxonomy WHERE plate_id = ?;", (pid,))
            kept = 0
            for t in tags:
                rel = (t.get("relevance_level") or "Material").strip().capitalize()
                status = (t.get("recommended_status") or "Approved").strip().capitalize()
                if rel == "Incidental" or status == "Rejected":
                    status = "Rejected"
                tid = _resolve_or_create_term(
                    conn,
                    t.get("term_id"),
                    t.get("candidate") or "",
                    t.get("category") or "",
                    t.get("aliases") or [],
                )
                if not tid:
                    continue
                pt_id = f"pt_{pid}_{tid}"[:64]
                if not conn.execute("SELECT 1 FROM plate_taxonomy WHERE id = ?;", (pt_id,)).fetchone():
                    conn.execute(
                        """
                        INSERT INTO plate_taxonomy (
                            id, plate_id, study_id, term_id, relevance_level,
                            evidence_type, evidence_text, confidence_score,
                            review_status, reviewed_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            pt_id, pid, st_id, tid, rel,
                            (t.get("evidence_type") or "Text").strip().capitalize(),
                            (t.get("evidence_text") or "")[:240],
                            float(t.get("confidence_score") or 0.92),
                            status,
                            now_utc if status == "Approved" else None,
                        ),
                    )
                    if status == "Approved":
                        kept += 1

            reindex_plate_search_document(conn, pid)
            conn.commit()
            ok_count += 1
            print(f"  [{idx}/{len(rows)}] {pid} ({title[:42]}) -> {kept} approved contextual tags")
            time.sleep(0.25)  # Gentle rate pacing

        print(f"Done! Contextually tagged and re-indexed {ok_count}/{len(rows)} plates.")
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--plate", type=str, default=None, help="Run on a single plate_id (e.g. pl_mythics_006)")
    parser.add_argument("--limit", type=int, default=None, help="Max plates to process")
    args = parser.parse_args()
    process_plates(plate_filter=args.plate, limit=args.limit)
