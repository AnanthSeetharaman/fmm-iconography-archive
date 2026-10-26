import sys
import duckdb

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append('backend')
from database import get_db

conn = get_db()

print("=== SERIES ===")
series_rows = conn.execute("SELECT id, name, slug FROM series WHERE name ILIKE '%dictionary%' OR slug ILIKE '%dict%'").fetchall()
for r in series_rows:
    print(r)

print("\n=== STUDIES ===")
study_rows = conn.execute("SELECT id, series_id, title, study_number FROM studies WHERE title ILIKE '%dictionary%' OR id ILIKE '%dict%'").fetchall()
for r in study_rows:
    print(r)

print("\n=== SLIDES ===")
slide_rows = conn.execute("SELECT id, study_id, slide_number, slide_title, extracted_ocr_text, cleaned_text FROM study_slides WHERE study_id ILIKE '%dict%' OR id ILIKE '%dict%' ORDER BY slide_number").fetchall()
print(f"Total slides found: {len(slide_rows)}")
for r in slide_rows:
    print(f"Slide: {r[0]} | Study: {r[1]} | Num: {r[2]} | Title: {r[3]}")
    print("--- RAW OCR ---")
    print(r[4][:300] if r[4] else "None")
    print("--- CLEANED TEXT ---")
    print(r[5][:300] if r[5] else "None")
    print("=" * 60)

conn.close()
