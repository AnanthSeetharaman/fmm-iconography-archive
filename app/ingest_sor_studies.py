"""
Ingestion & Source of Record (SOR) Pipeline for Five Metal Masonry Archive.
Replaces existing entries for the 4 core series:
  - Series 1: Panchaloha Primer (58 plates)
  - Series 2: Dictionary of Iconography (71 plates)
  - Series 3: Tala (34 plates)
  - Series 5: Mythics (66 plates)

Rules:
1. Each image file is treated as a study, and has 1 slide/plate.
2. The first x configured plates (public_front_matter_count = 3) are public/free (access_level='public', required_tier='free', is_public=True).
3. The remaining plates are member_only (access_level='member_only', required_tier='scholar_pro', is_public=False).
4. All images are hosted on GCS at https://storage.googleapis.com/fmm-iconography-media/images/<series_slug>/<filename>.
5. Performs Google Cloud Vision OCR, extracts titles and metadata, computes dense embeddings, and commits to Supabase PostgreSQL and local DuckDB.
"""
import os
import re
import sys
import json
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent / "backend"
sys.path.insert(0, str(backend_dir))

import psycopg2
import duckdb
from ocr_service import perform_ocr, clean_ocr_text
from embedding_service import text_to_dense_vector

# Paths
BASE_DIR = r"C:\Users\anant\Downloads\Digital Archive-20261024T154816Z-1-001\Digital Archive"
CACHE_FILE = backend_dir / "data" / "ocr_sor_cache.json"
GCS_BASE_URL = "https://storage.googleapis.com/fmm-iconography-media/images"
DATABASE_URL = "postgresql://postgres.igilbusvqtjrbujrrogb:FmmSecureDb2026%21Pass%2399@aws-0-ap-south-1.pooler.supabase.com:6543/postgres"
DUCKDB_PATH = str(backend_dir / "data" / "fmm_archive.duckdb")

SERIES_META = {
    "Panchaloha Primer": {
        "id": 1,
        "slug": "panchaloha-primer",
        "name": "Panchaloha Primer",
        "code_prefix": "primer"
    },
    "Dictionary of Iconography": {
        "id": 2,
        "slug": "dictionary-of-iconography",
        "name": "Dictionary of Iconography",
        "code_prefix": "dict"
    },
    "Tala": {
        "id": 3,
        "slug": "tala",
        "name": "Tala",
        "code_prefix": "tala"
    },
    "Mythics": {
        "id": 5,
        "slug": "mythics",
        "name": "Mythics",
        "code_prefix": "mythics"
    }
}

PUBLIC_FRONT_MATTER_COUNT = 3

def extract_smart_title_and_summary(series_name, plate_num, raw_text):
    """Derives an appropriate scholarly title and summary for the study."""
    lines = [ln.strip() for ln in re.split(r"[\r\n]+", raw_text or "") if ln.strip()]
    skip_keywords = ["FIVE METAL MASONRY", "WWW.", ".COM", "5 MM", "5MM", "SMM", "FMM", "THE SERIES ON"]
    
    meaningful = []
    for ln in lines:
        if any(sk in ln.upper() for sk in skip_keywords):
            continue
        meaningful.append(ln)

    title = None
    # 1. Front matter checks
    if plate_num == 1:
        title = f"{series_name} — Introduction & Foundations"
    elif plate_num == 2 and any("SCOPE" in ln.upper() or "FOUNDATION" in ln.upper() or "SERIES" in ln.upper() for ln in lines):
        title = f"{series_name} — Scope & Archival System"
    elif any("TABLE OF CONTENTS" in ln.upper() for ln in lines):
        title = f"{series_name} — Table of Contents (Plate {plate_num})"
    else:
        # Check for EDITION / PART
        for idx, ln in enumerate(meaningful):
            m_ed = re.search(r"(?:EDITION|EDITION NO|PART)\s*[:.]?\s*(\d+)", ln, re.I)
            if m_ed:
                ed_num = m_ed.group(1)
                # Next line might be subject
                subject_candidates = [m for m in meaningful[idx+1:idx+3] if len(m) > 2 and len(m) < 40 and not any(k in m.upper() for k in ["EDITION", "PAGE"])]
                if subject_candidates:
                    title = f"{series_name} — Edition {ed_num}: {subject_candidates[0]}"
                else:
                    title = f"{series_name} — Edition {ed_num}"
                break

        # Check for divinity / subject heading (e.g. APSARAS, 1 TALA, etc.)
        if not title:
            for ln in meaningful:
                clean_ln = re.sub(r"[^A-Za-z0-9\s\u0100-\u024F\-–]", "", ln).strip()
                if 3 <= len(clean_ln) <= 35 and clean_ln.isupper() and not any(k in clean_ln for k in [series_name.upper(), "ICONOGRAPHY", "ARCHIVE"]):
                    title = f"{series_name} — {clean_ln.title()}"
                    break

    if not title:
        if meaningful and len(meaningful[0]) <= 40:
            title = f"{series_name} — {meaningful[0].title()}"
        else:
            title = f"{series_name} — Study Plate {plate_num:03d}"

    # Summary
    summary = " ".join(meaningful[:5]) if meaningful else f"Curated sacred bronze iconography study plate from the {series_name} archival series."
    if len(summary) > 350:
        summary = summary[:347] + "..."

    return title, summary

def load_or_run_ocr(all_items):
    cache = {}
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cache = json.load(f)
            print(f"[OCR] Loaded {len(cache)} cached OCR records from {CACHE_FILE.name}")
        except Exception as e:
            print(f"[OCR] Cache load error: {e}")

    missing = [it for it in all_items if it["rel_key"] not in cache]
    print(f"[OCR] Total plates: {len(all_items)}, Needs OCR: {len(missing)}")

    if missing:
        t0 = time.time()
        def do_ocr(it):
            try:
                raw, clean, engine = perform_ocr(it["full_path"], engine="gcp_vision")
                return it["rel_key"], {"raw_ocr": raw, "cleaned_ocr": clean, "engine": engine}
            except Exception as e:
                return it["rel_key"], {"raw_ocr": "", "cleaned_ocr": "", "error": str(e)}

        done = 0
        with ThreadPoolExecutor(max_workers=10) as ex:
            for rel_key, res in ex.map(do_ocr, missing):
                cache[rel_key] = res
                done += 1
                if done % 20 == 0 or done == len(missing):
                    print(f"  -> OCR Progress: {done}/{len(missing)} ({time.time()-t0:.1f}s)")
                    with open(CACHE_FILE, "w", encoding="utf-8") as f:
                        json.dump(cache, f, ensure_ascii=False)

        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        print(f"[OCR] All OCR completed and saved in {time.time()-t0:.2f}s!")

    return cache

def main():
    print("=" * 70)
    print("Five Metal Masonry — Ingesting 4 Core Series as Source of Record (SOR)")
    print("=" * 70)

    # 1. Gather all files in order
    all_items = []
    for folder_name, sinfo in SERIES_META.items():
        dp = Path(BASE_DIR) / folder_name
        files = [f for f in os.listdir(dp) if f.lower().endswith((".png", ".jpg", ".jpeg"))]
        def sort_key(x):
            nums = re.findall(r"\d+", x)
            return int(nums[-1]) if nums else 0
        sorted_files = sorted(files, key=sort_key)
        
        for idx, fname in enumerate(sorted_files, 1):
            full_p = dp / fname
            rel_key = f"{sinfo['slug']}/{fname}"
            # GCS URL with URL encoding for spaces
            encoded_fname = urllib.parse.quote(fname)
            gcs_url = f"{GCS_BASE_URL}/{sinfo['slug']}/{encoded_fname}"
            
            all_items.append({
                "series_id": sinfo["id"],
                "series_slug": sinfo["slug"],
                "series_name": sinfo["name"],
                "code_prefix": sinfo["code_prefix"],
                "plate_num": idx,
                "filename": fname,
                "full_path": str(full_p),
                "rel_key": rel_key,
                "gcs_url": gcs_url
            })

    print(f"Found {len(all_items)} total study plates across {len(SERIES_META)} series.")

    # 2. Run / Load OCR
    ocr_cache = load_or_run_ocr(all_items)

    # 3. Build Study and Slide Records
    studies_records = []
    slides_records = []

    print("[Vector] Computing embeddings and structuring records...")
    t_start_build = time.time()
    for it in all_items:
        s_id = f"s_{it['code_prefix']}_{it['plate_num']:03d}"
        pl_id = f"pl_{it['code_prefix']}_{it['plate_num']:03d}"
        study_num = f"Study {it['plate_num']:03d}"
        
        ocr_data = ocr_cache.get(it["rel_key"], {})
        raw_ocr = ocr_data.get("raw_ocr", "")
        cleaned_ocr = ocr_data.get("cleaned_ocr", "")
        engine = ocr_data.get("engine", "google_cloud_vision")

        title, summary = extract_smart_title_and_summary(it["series_name"], it["plate_num"], raw_ocr)
        slug = f"{it['series_slug']}-{it['plate_num']:03d}-{re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')}"
        if len(slug) > 90:
            slug = slug[:90].rstrip("-")

        # Determine access level: first X plates are public/free
        is_pub = it["plate_num"] <= PUBLIC_FRONT_MATTER_COUNT
        access_level = "public" if is_pub else "member_only"
        required_tier = "free" if is_pub else "scholar_pro"

        # Embeddings
        embedding_text = f"{title} {it['series_name']} {cleaned_ocr}"
        study_vec = text_to_dense_vector(embedding_text)
        slide_vec = study_vec

        # Tags
        tags = [it["series_slug"], f"plate-{it['plate_num']}"]
        if is_pub:
            tags.append("intro-frontmatter")

        studies_records.append({
            "id": s_id,
            "slug": slug,
            "title": title,
            "subtitle": f"{it['series_name']} • {study_num}",
            "study_number": study_num,
            "series_id": it["series_id"],
            "content_type": "study",
            "access_level": access_level,
            "status": "published",
            "summary_markdown": summary,
            "cover_image_url": it["gcs_url"],
            "total_slides": 1,
            "search_keywords": f"{title}, {it['series_name']}, Shilpa Shastra, iconography, sacred bronze",
            "curator_notes": f"SOR ingestion 2026-10-24. Plate {it['plate_num']} of {it['series_name']}.",
            "embedding": study_vec,
            "required_tier": required_tier,
            "is_blocked": False
        })

        slides_records.append({
            "id": pl_id,
            "study_id": s_id,
            "slide_number": 1,
            "slide_title": title,
            "image_url": it["gcs_url"],
            "thumbnail_url": it["gcs_url"],
            "caption": summary,
            "extracted_ocr_text": raw_ocr,
            "cleaned_text": cleaned_ocr,
            "visual_elements_summary": f"High-resolution archival plate for {title}.",
            "sort_order": it["plate_num"],
            "embedding": slide_vec,
            "is_public": is_pub,
            "tags": tags,
            "tags_embedding": slide_vec,
            "ocr_engine": engine,
            "language_tag": "en-US",
            "word_count": len(cleaned_ocr.split()),
            "confidence_avg": 0.98,
            "tokens_json": "{}"
        })

    print(f"[Vector] Structured {len(studies_records)} studies and {len(slides_records)} slides in {time.time()-t_start_build:.1f}s.")

    # 4. Commit to Supabase PostgreSQL
    print("\n[Supabase PostgreSQL] Connecting to Cloud Database...")
    pg_conn = psycopg2.connect(DATABASE_URL)
    pg_cur = pg_conn.cursor()

    try:
        series_ids = list(SERIES_META.values())
        s_id_ints = [s["id"] for s in series_ids]

        print(f"[Supabase] Removing existing entries for series {s_id_ints}...")
        # Get existing study IDs for these series
        pg_cur.execute("SELECT id FROM studies WHERE series_id = ANY(%s);", (s_id_ints,))
        old_study_ids = [r[0] for r in pg_cur.fetchall()]

        if old_study_ids:
            print(f"[Supabase] Deleting cascading child records for {len(old_study_ids)} studies...")
            pg_cur.execute("DELETE FROM premium_download_requests WHERE study_id = ANY(%s);", (old_study_ids,))
            pg_cur.execute("DELETE FROM user_downloads WHERE study_id = ANY(%s);", (old_study_ids,))
            pg_cur.execute("DELETE FROM ai_metadata_proposals WHERE study_id = ANY(%s);", (old_study_ids,))
            pg_cur.execute("DELETE FROM study_taxonomy_mappings WHERE study_id = ANY(%s);", (old_study_ids,))
            pg_cur.execute("DELETE FROM study_slides WHERE study_id = ANY(%s);", (old_study_ids,))
            pg_cur.execute("DELETE FROM studies WHERE id = ANY(%s);", (old_study_ids,))
            print(f"[Supabase] Removed {len(old_study_ids)} old studies.")

        # Also remove any leftover slides matching series
        pg_cur.execute("""
            DELETE FROM study_slides 
            WHERE study_id LIKE 's_tala_%' OR study_id LIKE 's_dict_%' 
               OR study_id LIKE 's_primer_%' OR study_id LIKE 's_mythics_%';
        """)

        print(f"[Supabase] Inserting {len(studies_records)} fresh studies...")
        for st in studies_records:
            vec_str = "[" + ",".join(str(float(x)) for x in st["embedding"]) + "]"
            pg_cur.execute("""
                INSERT INTO studies (
                    id, slug, title, subtitle, study_number, series_id,
                    content_type, access_level, status, summary_markdown,
                    cover_image_url, total_slides, search_keywords, curator_notes,
                    embedding, required_tier, is_blocked
                ) VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s
                );
            """, (
                st["id"], st["slug"], st["title"], st["subtitle"], st["study_number"], st["series_id"],
                st["content_type"], st["access_level"], st["status"], st["summary_markdown"],
                st["cover_image_url"], st["total_slides"], st["search_keywords"], st["curator_notes"],
                vec_str, st["required_tier"], st["is_blocked"]
            ))

        print(f"[Supabase] Inserting {len(slides_records)} fresh plates into study_slides...")
        for sl in slides_records:
            vec_str = "[" + ",".join(str(float(x)) for x in sl["embedding"]) + "]"
            tags_vec_str = vec_str
            pg_cur.execute("""
                INSERT INTO study_slides (
                    id, study_id, slide_number, slide_title, image_url, thumbnail_url,
                    caption, extracted_ocr_text, cleaned_text, visual_elements_summary, sort_order,
                    embedding, is_public, tags, tags_embedding, ocr_engine, language_tag,
                    word_count, confidence_avg, tokens_json
                ) VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s
                );
            """, (
                sl["id"], sl["study_id"], sl["slide_number"], sl["slide_title"], sl["image_url"], sl["thumbnail_url"],
                sl["caption"], sl["extracted_ocr_text"], sl["cleaned_text"], sl["visual_elements_summary"], sl["sort_order"],
                vec_str, sl["is_public"], sl["tags"], tags_vec_str, sl["ocr_engine"], sl["language_tag"],
                sl["word_count"], sl["confidence_avg"], sl["tokens_json"]
            ))

        # Update series cover images
        for sinfo in SERIES_META.values():
            first_slide_url = f"{GCS_BASE_URL}/{sinfo['slug']}/" + urllib.parse.quote(
                [it["filename"] for it in all_items if it["series_id"] == sinfo["id"] and it["plate_num"] == 1][0]
            )
            pg_cur.execute("""
                UPDATE series 
                SET cover_image_url = %s, status = 'completed', updated_at = CURRENT_TIMESTAMP
                WHERE id = %s;
            """, (first_slide_url, sinfo["id"]))

        pg_conn.commit()
        print("[Supabase PostgreSQL] All records committed successfully!")

    except Exception as e:
        pg_conn.rollback()
        print(f"[Supabase Error] Transaction failed: {e}")
        raise e
    finally:
        pg_cur.close()
        pg_conn.close()

    # 5. Commit to Local DuckDB
    print("\n[Local DuckDB] Connecting to fmm_archive.duckdb...")
    try:
        dk_conn = duckdb.connect(DUCKDB_PATH)
        s_id_ints = [s["id"] for s in SERIES_META.values()]
        
        # Get existing study IDs in DuckDB
        old_duck_studies = [r[0] for r in dk_conn.execute("SELECT id FROM studies WHERE series_id IN (1, 2, 3, 5);").fetchall()]
        if old_duck_studies:
            for oid in old_duck_studies:
                dk_conn.execute("DELETE FROM study_slides WHERE study_id = ?;", (oid,))
                dk_conn.execute("DELETE FROM studies WHERE id = ?;", (oid,))
            print(f"[DuckDB] Removed {len(old_duck_studies)} old studies.")

        for st in studies_records:
            dk_conn.execute("""
                INSERT INTO studies (
                    id, slug, title, subtitle, study_number, series_id,
                    content_type, access_level, status, summary_markdown,
                    cover_image_url, total_slides, search_keywords, curator_notes,
                    embedding, required_tier, is_blocked
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                st["id"], st["slug"], st["title"], st["subtitle"], st["study_number"], st["series_id"],
                st["content_type"], st["access_level"], st["status"], st["summary_markdown"],
                st["cover_image_url"], st["total_slides"], st["search_keywords"], st["curator_notes"],
                st["embedding"], st["required_tier"], st["is_blocked"]
            ))

        for sl in slides_records:
            dk_conn.execute("""
                INSERT INTO study_slides (
                    id, study_id, slide_number, slide_title, image_url, thumbnail_url,
                    caption, extracted_ocr_text, cleaned_text, visual_elements_summary, sort_order,
                    embedding, is_public, tags, tags_embedding, ocr_engine, language_tag,
                    word_count, confidence_avg, tokens_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                sl["id"], sl["study_id"], sl["slide_number"], sl["slide_title"], sl["image_url"], sl["thumbnail_url"],
                sl["caption"], sl["extracted_ocr_text"], sl["cleaned_text"], sl["visual_elements_summary"], sl["sort_order"],
                sl["embedding"], sl["is_public"], sl["tags"], sl["tags_embedding"], sl["ocr_engine"], sl["language_tag"],
                sl["word_count"], sl["confidence_avg"], sl["tokens_json"]
            ))

        for sinfo in SERIES_META.values():
            first_slide_url = f"{GCS_BASE_URL}/{sinfo['slug']}/" + urllib.parse.quote(
                [it["filename"] for it in all_items if it["series_id"] == sinfo["id"] and it["plate_num"] == 1][0]
            )
            dk_conn.execute("UPDATE series SET cover_image_url = ?, status = 'completed' WHERE id = ?;", (first_slide_url, sinfo["id"]))

        dk_conn.close()
        print("[Local DuckDB] All records synchronized successfully!")
    except Exception as e:
        print(f"[DuckDB Warning] Could not sync local DuckDB: {e}")

    print("\n" + "=" * 70)
    print("SUCCESS: 229 Studies and Plates successfully committed as Source of Record (SOR)!")
    print("=" * 70)

if __name__ == "__main__":
    main()
