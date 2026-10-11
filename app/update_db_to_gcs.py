import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def update_to_gcs():
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cur = conn.cursor()

    # 1. Update param_config storage values
    cur.execute("""
        UPDATE param_config SET param_value = 'gcs' WHERE param_key = 'storage_provider';
        UPDATE param_config SET param_value = 'fmm-iconography-media' WHERE param_key = 'gcs_bucket_name';
        UPDATE param_config SET param_value = 'fmm-iconography-archive' WHERE param_key = 'gcs_project_id';
        UPDATE param_config SET param_value = 'https://storage.googleapis.com' WHERE param_key = 'gcs_public_base_url';
    """)

    # 2. Update study_slides image_url and thumbnail_url
    cur.execute("""
        UPDATE study_slides
        SET image_url = REPLACE(image_url, '/storage/images/', 'https://storage.googleapis.com/fmm-iconography-media/images/')
        WHERE image_url LIKE '/storage/images/%';
    """)

    # 3. Update studies cover_image_url
    cur.execute("""
        UPDATE studies
        SET cover_image_url = REPLACE(cover_image_url, '/storage/images/', 'https://storage.googleapis.com/fmm-iconography-media/images/')
        WHERE cover_image_url LIKE '/storage/images/%';
    """)

    # 4. Update series cover_image_url
    cur.execute("""
        UPDATE series
        SET cover_image_url = REPLACE(cover_image_url, '/storage/images/', 'https://storage.googleapis.com/fmm-iconography-media/images/')
        WHERE cover_image_url LIKE '/storage/images/%';
    """)

    conn.commit()

    cur.execute("SELECT id, image_url FROM study_slides LIMIT 2;")
    print("Updated study_slides in Supabase:")
    for row in cur.fetchall():
        print(" ", row[0], "->", row[1])

    cur.execute("SELECT param_key, param_value FROM param_config WHERE param_group = 'storage';")
    print("\nUpdated storage configuration in Supabase:")
    for row in cur.fetchall():
        print(f"  {row[0]}: {row[1]}")

    cur.close()
    conn.close()

if __name__ == "__main__":
    update_to_gcs()
