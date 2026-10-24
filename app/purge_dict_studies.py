import psycopg2
import duckdb

DATABASE_URL = "postgresql://postgres.igilbusvqtjrbujrrogb:FmmSecureDb2026%21Pass%2399@aws-0-ap-south-1.pooler.supabase.com:6543/postgres"
DUCKDB_PATH = "backend/data/fmm_archive.duckdb"

print("=" * 60)
print("Purging Dictionary of Iconography from studies & study_slides")
print("=" * 60)

# 1. Supabase PostgreSQL
pg_conn = psycopg2.connect(DATABASE_URL)
pg_cur = pg_conn.cursor()

pg_cur.execute("SELECT id FROM studies WHERE series_id = 2;")
dict_study_ids = [r[0] for r in pg_cur.fetchall()]

if dict_study_ids:
    pg_cur.execute("DELETE FROM study_slides WHERE study_id = ANY(%s);", (dict_study_ids,))
    pg_cur.execute("DELETE FROM studies WHERE id = ANY(%s);", (dict_study_ids,))
    pg_conn.commit()
    print(f"[Supabase] Removed {len(dict_study_ids)} Dictionary entries from studies & study_slides.")

pg_cur.execute("SELECT COUNT(*) FROM studies;")
print(f"[Supabase] Total true research studies remaining: {pg_cur.fetchone()[0]}")
pg_cur.execute("SELECT COUNT(*) FROM study_slides;")
print(f"[Supabase] Total study slides remaining: {pg_cur.fetchone()[0]}")

pg_cur.close()
pg_conn.close()

# 2. Local DuckDB
try:
    duck_conn = duckdb.connect(DUCKDB_PATH)
    duck_ids = [r[0] for r in duck_conn.execute("SELECT id FROM studies WHERE series_id = 2;").fetchall()]
    if duck_ids:
        for did in duck_ids:
            duck_conn.execute("DELETE FROM study_slides WHERE study_id = ?;", (did,))
            duck_conn.execute("DELETE FROM studies WHERE id = ?;", (did,))
        print(f"[DuckDB] Removed {len(duck_ids)} Dictionary entries from studies.")
    print(f"[DuckDB] Total true studies remaining: {duck_conn.execute('SELECT COUNT(*) FROM studies;').fetchone()[0]}")
    duck_conn.close()
except Exception as e:
    print(f"[DuckDB Notice]: {e}")

print("Done! Studies table is now clean and dedicated purely to actual research studies.")
