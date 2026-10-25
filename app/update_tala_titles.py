"""
Update Tala Plate Titles to match original archival Edition numbers.
Ensures Plate 12 is Edition 06, Plate 06 is Edition 01, etc.
"""
import sys
import os
import duckdb

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from database import get_db
from config import DB_FILE

CORRECTED_TITLES = [
    ("pl_tala_001", "s_tala_001", "Tala — Introduction & Canonical Foundations"),
    ("pl_tala_002", "s_tala_002", "Tala — Scope & Archival System"),
    ("pl_tala_003", "s_tala_003", "Tala — Table of Contents (Part 1: Foundations, Form & Proportion)"),
    ("pl_tala_004", "s_tala_004", "Tala — Table of Contents (Part 2: Tālamāna Scales & Uttama Daśatāla)"),
    ("pl_tala_005", "s_tala_005", "Tala — Table of Contents (Part 3: Iconometry of Specific Divine Forms)"),
    ("pl_tala_006", "s_tala_006", "Edition 01: Fundamentals of Tālamāna (Modular Units & Aṅgula Division)"),
    ("pl_tala_007", "s_tala_007", "Edition 02: Tālamāna Scales for Different Classes of Sacred Images"),
    ("pl_tala_008", "s_tala_008", "Edition 03 (Part 1): Sūtras — Measurement Axes and Plumb Lines"),
    ("pl_tala_009", "s_tala_009", "Edition 03 (Part 2): Pañca Sūtram, Nava Sūtram & Ekādaśa Sūtram"),
    ("pl_tala_010", "s_tala_010", "Edition 04: Proportions of the Face (Mukhapramāṇa & Morphological Types)"),
    ("pl_tala_011", "s_tala_011", "Edition 05: Proportions of the Nose, Eyebrows, Eyes & Ears (Upamāna)"),
    ("pl_tala_012", "s_tala_012", "Edition 06: Proportions of the Arms & Legs (Modular Contours)"),
    ("pl_tala_013", "s_tala_013", "Edition 07: Torso Proportions — Male & Female Contours"),
    ("pl_tala_014", "s_tala_014", "Edition 08 (Part 1): Bhaṅga — Bodily Flexions & the Madhyasūtra"),
    ("pl_tala_015", "s_tala_015", "Edition 08 (Part 2): Abhaṅga Analysis — Axis Shifts & Feminine Dancers"),
    ("pl_tala_016", "s_tala_016", "Edition 08 (Part 3): Abhaṅga Deflections — Ardhanārīśvara & Vīṇādhara"),
    ("pl_tala_017", "s_tala_017", "Edition 09: Daśatāla Scale (Uttama, Madhyama & Adhama)"),
    ("pl_tala_018", "s_tala_018", "Edition 10: Navatāla Scale (Uttama, Madhyama & Adhama)"),
    ("pl_tala_019", "s_tala_019", "Edition 11: Aṣṭatāla Scale (Human Forms, Saints & Āḻvārs)"),
    ("pl_tala_020", "s_tala_020", "Edition 12: Saptatāla Scale (Female Deities, Ṛṣis & Hanumān)"),
    ("pl_tala_021", "s_tala_021", "Edition 13: Ṣaṭ-tāla Scale (Gaṇeśa, Vāmana & Dwarfs)"),
    ("pl_tala_022", "s_tala_022", "Edition 14: Pañcatāla Scale (Vināyaka & Dwarf Ganas)"),
    ("pl_tala_023", "s_tala_023", "Edition 15: Catuṣ-tāla Scale (Bhūta Gaṇas & Elementals)"),
    ("pl_tala_024", "s_tala_024", "Edition 16: Detailed Measurements — Head & Face (Uttama Daśatāla)"),
    ("pl_tala_025", "s_tala_025", "Edition 17: Detailed Measurements — Torso & Chest (Uttama Daśatāla)"),
    ("pl_tala_026", "s_tala_026", "Edition 18: Detailed Measurements — Arm Dimensions (Uttama Daśatāla)"),
    ("pl_tala_027", "s_tala_027", "Edition 19: Detailed Measurements — Leg Dimensions (Uttama Daśatāla)"),
    ("pl_tala_028", "s_tala_028", "Edition 20: Specific Divinities — Śiva (Uttama Daśatāla)"),
    ("pl_tala_029", "s_tala_029", "Edition 21: Specific Divinities — Viṣṇu (Vaiṣṇava Āgama Uttama Daśatāla)"),
    ("pl_tala_030", "s_tala_030", "Edition 22: Specific Divinities — Skanda / Murugan (Kaumāra Samaya)"),
    ("pl_tala_031", "s_tala_031", "Edition 23: Specific Divinities — Śakti / Female Deities (Madhyama Daśatāla)"),
    ("pl_tala_032", "s_tala_032", "Edition 24: Specific Divinities — Male Deities (Adhama Daśatāla 116A)"),
    ("pl_tala_033", "s_tala_033", "Edition 25: Specific Divinities — Female Deities (Adhama Daśatāla 116A)"),
    ("pl_tala_034", "s_tala_034", "Edition 26: Specific Divinities — Navārdhatāla Scale (114 Aṅgulas)")
]

def main():
    print("Updating titles for all 34 Tala plates to match archival Edition numbers...")

    # 1. Update PostgreSQL
    pg = get_db()
    for pid, sid, title in CORRECTED_TITLES:
        pg.execute("UPDATE study_slides SET slide_title = ? WHERE id = ?", (title, pid))
        pg.execute("UPDATE studies SET title = ? WHERE id = ?", (title, sid))
    pg.commit()
    print("[PostgreSQL] All 34 titles updated successfully!")

    # 2. Update DuckDB
    duck = duckdb.connect(DB_FILE)
    for pid, sid, title in CORRECTED_TITLES:
        duck.execute("UPDATE study_slides SET slide_title = ? WHERE id = ?", (title, pid))
        duck.execute("UPDATE studies SET title = ? WHERE id = ?", (title, sid))
    duck.close()
    print("[DuckDB] All 34 titles updated successfully!")

if __name__ == "__main__":
    main()
