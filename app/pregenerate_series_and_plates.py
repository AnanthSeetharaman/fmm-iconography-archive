import sys
import os
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from database import get_db
from pdf_service import get_or_create_series_pdf, SERIES_PDF_CACHE_DIR

def build_all_series_pdfs():
    conn = get_db()
    series_list = conn.execute("""
        SELECT s.id, s.name, s.slug, count(ss.id) 
        FROM series s
        JOIN studies st ON st.series_id = s.id
        JOIN study_slides ss ON ss.study_id = st.id
        GROUP BY s.id, s.name, s.slug
        HAVING count(ss.id) > 0
        ORDER BY s.id
    """).fetchall()

    print(f"Found {len(series_list)} series with plates:")
    for s in series_list:
        print(f"  - Series {s[0]}: '{s[1]}' (slug: '{s[2]}', {s[3]} plates)")

    for ser_id, ser_name, ser_slug, plate_count in series_list:
        print(f"\n=======================================================")
        print(f"Processing Series {ser_id}: {ser_name} ({plate_count} plates)")
        print(f"=======================================================")

        rows = conn.execute("""
            SELECT ss.image_url
            FROM studies s
            JOIN study_slides ss ON ss.study_id = s.id
            WHERE s.series_id = ?
            ORDER BY s.study_number ASC, s.id ASC, ss.slide_number ASC
        """, (ser_id,)).fetchall()

        image_urls = [r[0] for r in rows if r[0]]
        print(f"  Retrieved {len(image_urls)} image URLs from database.")

        pdf_path, canonical_filename = get_or_create_series_pdf(
            series_slug=ser_slug or ser_name,
            image_urls=image_urls,
            force_rebuild=False
        )

        size_mb = pdf_path.stat().st_size / (1024 * 1024)
        print(f"  [SUCCESS] Cached PDF: {pdf_path}")
        print(f"  Filename: {canonical_filename} | Size: {size_mb:.2f} MB")

    conn.close()
    print("\nAll series PDFs successfully compiled and cached!")

if __name__ == "__main__":
    build_all_series_pdfs()
