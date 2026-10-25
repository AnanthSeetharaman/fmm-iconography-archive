"""
Curate Batch 1 (Plates 1 to 8) for both Panchaloha Primer (Series 1) and Mythics (Series 5).
Ensures proper markdown linebreaks, structured headings, rich Shilpa Shastra scholarship,
clean titles, and complete elimination of 5 MM watermarks.
Updates both PostgreSQL and DuckDB.
"""
import sys
import os
import duckdb

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from database import get_db
from config import DB_FILE

# ==============================================================================
# PANCHALOHA PRIMER (SERIES 1) — BATCH 1 (PLATES 1 TO 8)
# ==============================================================================
PRIMER_BATCH1 = [
    {
        "id": "pl_primer_001",
        "study_id": "s_primer_001",
        "title": "Panchaloha Primer — Introduction & Foundations",
        "caption": "Foundational introduction to South Indian Panchaloha sacred metallurgy, spiritual geometry, and lost-wax bronze casting.",
        "text": """### Panchaloha Primer: Introduction & Foundations

The **Panchaloha Primer** is an authoritative visual and canonical guide dedicated to the timeless sacred bronze casting tradition of South India. Rooted in classical *Śilpa Śāstra* texts—most notably the *Kāśyapa Śilpa Śāstra*, *Mayamata*, and *Mānasāra*—the monograph systematically deconstructs the aesthetic, metallurgical, and iconometric principles that govern divine imagery (*Vigrahas*).

#### Section I: Core Canonical Foundations
* **Sacred Metallurgy:** The profound science of *Pañcaloha* (the five-metal alloy), synthesizing cosmic elements into consecrated ritual bronze.
* **The Living Lineage:** The unbroken hereditary tradition of the *Sthapatis* of Swamimalai, Thanjavur, and the Kaveri delta, preserving Chola-era metallurgy across a millennium.
* **Spiritual Geometry:** Moving beyond mortal anatomy to manifest transcendental archetypes through *Tālamāna* (canonical rhythm) and *Upamāna* (organic poetic similes).

#### Section II: Archival Purpose
This primer serves scholars, connoisseurs, and practitioners as a definitive reference for deciphering postures (*Āsanas*), hand gestures (*Mudrās*), sacred attire (*Vastra*), and iconographic chronologies across the Pallava, Chola, Pandya, and Vijayanagara epochs.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_primer_002",
        "study_id": "s_primer_002",
        "title": "Panchaloha Primer — Scope & Archival System",
        "caption": "Archival scope and systematic framework across the four thematic quadrants of the Panchaloha Primer monograph.",
        "text": """### Panchaloha Primer: Scope & Archival System

The **Panchaloha Primer** encompasses fifty-eight curated plates organized into four thematic quadrants, guiding the reader from basic metallurgical principles to advanced iconographic exegesis.

#### Section I: The Four Archival Quadrants
* **Quadrant I: Metallurgy & Foundations (Plates 01–13):** The composition of *Pañcaloha*, lost-wax casting (*Madhūcchiṣṭa-vidhāna*), and the evolutionary timeline of anatomical contours.
* **Quadrant II: Posture & Iconometry (Plates 14–22):** The grammar of bodily flexions (*Bhaṅgas*), vertical plumb axes (*Sūtras*), and proportional scales (*Tālamāna*).
* **Quadrant III: Ornamentation, Attire & Anatomy (Plates 23–35):** Canonical crown styles (*Makuṭas*), jewelry (*Ābharaṇas*), sacred cords (*Yajñopavīta*), and bodily expressions (*Aṅga-bhāva*).
* **Quadrant IV: Structure, Aureoles & Motifs (Plates 36–58):** Temple aureoles (*Prabhāvalī*), pedestal architecture (*Pīṭha*), animal mounts (*Vāhanas*), and sacred weaponry (*Āyudhas*).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mayamata."""
    },
    {
        "id": "pl_primer_003",
        "study_id": "s_primer_003",
        "title": "Panchaloha Primer — Table of Contents (Part 1: Foundations & Timeline)",
        "caption": "Table of contents for Part I: Metallurgy, Gestural Language, Crowns, and Chronological Dating.",
        "text": """### Table of Contents: Foundations & Iconographic Timeline

This archival plate sets forth the canonical syllabus for the opening divisions of the **Panchaloha Primer**:

#### Section I: Metallurgical & Canon Foundations
* **Plate 01:** Pañcaloha: The Basics (Part 1) — Five Metals & Lost-Wax Casting
* **Plate 02:** Pañcaloha: The Basics (Part 2) — Alloy Composition: Brass vs. Bronze

#### Section II: Gestural Language & Chronological Dating
* **Plate 03:** Common Mudrās & Hastas — Sacred Hand Gestures
* **Plate 04:** Iconography Timeline: Torso Contours & Chronological Evolution

#### Section III: Canonical Crowns, Jewels & Sacred Attire
* **Plate 05:** Makuṭa — Canonical Crowns & Headgear
* **Plate 06:** Śiraścakra & Kuṇḍala — Halo Disk & Ear Ornaments
* **Plate 07:** Yajñopavīta & Skandamālā — Sacred Thread & Shoulder Garlands
* **Plate 08:** Armlets & Bracelets (*Keyūra* & *Kaṅkaṇa*)
* **Plate 09:** Kaṭisūtra & Mekhalā — Waistbands & Hip Girdles
* **Plate 10:** Aṅkuśa & Pāśa — Elephant Goad & Cosmic Noose
* **Plate 11:** Śaṅkha & Cakra — Divine Conch & Discus
* **Plate 12:** Śūla & Paraśu — Trident & Battleaxe
* **Plate 13:** Gadā & Śrīvatsa — Mace & Auspicious Chest Mark

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_primer_004",
        "study_id": "s_primer_004",
        "title": "Panchaloha Primer — Table of Contents (Part 2: Posture, Iconometry & Classification)",
        "caption": "Table of contents for Part II: Bodily Postures, Iconometric Grid, and Classification of Sacred Images.",
        "text": """### Table of Contents: Posture, Iconometry & Classification

This archival plate details the syllabus for bodily postures, plumb lines, and deity classifications:

#### Section V: Canonical Postures & Bodily Stances (*Āsanas* & *Bhaṅgas*)
* **Plate 14:** Postures — *Samapāda*, *Abhaṅga*, *Tribhaṅga*, and *Atibhaṅga*

#### Section VI: Iconometry & Spatial Grid (*Tālamāna* & *Sūtras*)
* **Plate 15:** Iconometry: The Modular *Tāla* System
* **Plate 16:** Iconometry: Plumb Lines & Coordinate Grid (*Sūtras*)
* **Plate 17:** Iconometry: Types of Systems (*Mānāṅgula* vs. *Mātrāṅgula*)
* **Plate 18:** Iconometry: *Tālamāna* Proportions across Deities

#### Section VII: Canonical Classification of Images
* **Plate 19:** Classification of Images (Part 1) — *Cala*, *Acala*, and *Calācala*
* **Plate 20:** Classification of Images (Part 2) — *Śānta*, *Ugra*, and *Bhogamūrtis*
* **Plate 21:** Weapons & Attributes: Āyudha Grammar
* **Plate 22:** Mounts & Emblems: Vāhana Taxonomies

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Mayamata; Mānasāra."""
    },
    {
        "id": "pl_primer_005",
        "study_id": "s_primer_005",
        "title": "Panchaloha Primer — Table of Contents (Part 3: Ornamentation, Attire & Anatomy)",
        "caption": "Table of contents for Part III: Jewelry, Crowns, Sacred Attire, and Expressive Bodily Modulations.",
        "text": """### Table of Contents: Ornamentation, Attire & Sacred Anatomy

This archival plate outlines the detailed anatomical and decorative divisions of the monograph:

#### Section VIII: Canonical Ornamentation & Hairdo (*Ābharaṇa* & *Keśālaṅkāra*)
* **Plate 23:** Kuṇḍala — Ear Ornaments (*Makara*, *Patra*, and *Śaṅkhakuṇḍala*)
* **Plate 24:** Hāra & Mālā — Necklaces and Pectoral Garlands
* **Plate 25:** Yajñopavīta — The Sacred Cord and Ribbon Folds
* **Plate 26A:** Hairdo: *Jaṭāmukuṭa* & Its Canonical Forms
* **Plate 26B:** Hairdo: *Keśabandha* & Feminine Coiffures
* **Plate 27:** Makuṭa — High Conical Crowns (*Kirīṭamukuṭa*, *Kāraṇḍamukuṭa*)
* **Plate 28:** Ābharaṇa — Body Jewelry and Limb Enclosures
* **Plate 29:** Vastra — Sacred Drapery and Silk Sashes
* **Plate 30:** Ābharaṇa & Vastra Harmony

#### Section IX: Sacred Anatomy & Bodily Expression (*Aṅga-bhāva*)
* **Plate 31:** Aṅga-bhāva — Expressive Modulations of the Sacred Torso
* **Plate 32:** Aṅga-pramāṇa — Canonical Facial and Limb Proportions

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_primer_006",
        "study_id": "s_primer_006",
        "title": "Panchaloha Primer — Table of Contents (Part 4: Structure, Aureoles & Motifs)",
        "caption": "Table of contents for Part IV: Aureoles, Kīrtimukha, Pedestals, Mounts, and Symbolic Mudras.",
        "text": """### Table of Contents: Structure, Language of the Icon & Decorative Motifs

This archival plate details the architectural enclosures, aureoles, and decorative embellishments:

#### Section X: Architectural Enclosure & Pedestals
* **Plate 36:** Prabhāvalī / Prabhamandala / Tiruvācci — The Archival Aureole of Flame
* **Plate 37:** Kīrtimukha — The Apotropaic Face of Glory in the Aureole
* **Plate 38:** Pīṭha — Pedestal Typologies (*Bhadrapīṭha*, *Padmapīṭha*, *Kūrmapīṭha*)
* **Plate 39:** Vāhana — Sacred Mounts of South Indian Bronzes

#### Section XI: The Silent Language of the Icon
* **Plate 40:** Language of Gestures — Invocatory and Protective Mudrās
* **Plate 41:** Language of Postures — Seated, Standing, and Dancing Alignments
* **Plate 42:** Number of Arms — Two-armed, Four-armed, and Multi-armed Significance
* **Plate 43:** Āyudha Classification & Iconographic Syntax

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },
    {
        "id": "pl_primer_007",
        "study_id": "s_primer_007",
        "title": "Edition 01: Panchaloha — The Basics (Part 1: Five Metals & Lost-Wax Casting)",
        "caption": "The sacred metallurgy of Panchaloha, its elemental alloy composition, and the cire perdue lost-wax casting process.",
        "text": """### Pañcaloha: The Basics (Part 1) — Sacred Metallurgy & Cire Perdue

Traditional South Indian bronzes are cast in **Pañcaloha** (literally "Five Metals"), a consecrated sacred alloy formulated according to strict Āgamic canons.

#### Section I: What is Panchaloha?
*Pañcaloha* is a sacred metallurgical alloy synthesized from five primary metals:
* **Copper (*Tāmra*):** The primary base metal (typically 80% to 85%), symbolizing cosmic vital breath (*Prāṇa*), solar radiance, and warmth.
* **Tin (*Trapu*) & Zinc (*Yaśada* / *Pittalā*):** Imparting structural strength, fluid castability during melting, and sonorous acoustic resonance.
* **Gold (*Svarṇa*) & Silver (*Rajata*):** Consecrated in ritual proportions to represent solar and lunar auspiciousness.
* **Iron / Lead (*Ayas* / *Sīsa*):** Micro-quantities ensuring density and metal cohesion during pouring.

#### Section II: How are the Icons Cast? (*Madhūcchiṣṭa-vidhāna*)
The classical lost-wax technique is codified in the *Śilpa Śāstras* as **Madhūcchiṣṭa-vidhāna**:
1. **Wax Modeling (*Ālekha*):** The image is sculpted in a compound of pure beeswax, dammar resin (*kungilium*), and sesame oil.
2. **Clay Investment (*Karu*):** Three layers of fine alluvial clay from the Kaveri riverbed are applied, reinforced with rice husk and wire binding.
3. **De-waxing (*Dravīkaraṇa*):** The mold is baked in an open kiln; the wax melts and drains away, leaving an exact negative cavity.
4. **Alloy Pouring (*Ghaṭanā*):** Molten bronze heated to 1100°C is poured into the pre-heated mold in a single continuous stream.
5. **Chiseling & Consecration (*Ciseleur* & *Nayanonmīlana*):** The clay is broken away, and the cold metal is chased with hand chisels before the sacred "Eye-Opening" ritual.

#### Section III: Why are Panchaloha Icons Sacred & Timeless?
Panchaloha bronzes are cast solid (*Ghana*), making them virtually indestructible. Unlike iron, they do not rust, but develop a rich antique olive-brown patina over centuries.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_primer_008",
        "study_id": "s_primer_008",
        "title": "Edition 02: Panchaloha — The Basics (Part 2: Brass vs. Bronze Alloys)",
        "caption": "Comparative metallurgical and ritual distinctions between brass (pittalā) and authentic Panchaloha bronze (kāṃsya).",
        "text": """### Pañcaloha: The Basics (Part 2) — Brass vs. Bronze Sacred Metallurgy

In traditional temple connoisseurship, distinguishing between commercial **Brass** and sacred **Panchaloha Bronze** is vital for understanding archival value and ritual sanctity.

#### Section I: Comparative Metallurgy

| Characteristic | Brass (*Pittalā*) | Panchaloha Bronze (*Kāṃsya*) |
| :--- | :--- | :--- |
| **Primary Alloy** | Copper ($60\\%$) + Zinc ($40\\%$) | Copper ($80\\%$) + Tin ($15\\%$) + Zinc, Silver, Gold |
| **Color & Sheen** | Bright golden-yellow | Warm reddish-gold aging to deep antique olive-brown |
| **Acoustic Quality** | Dull metallic thud | High, bell-like sustained musical ring (*Kāṃsyadhvani*) |
| **Weight & Density** | Lighter ($8.4\\text{ g/cm}^3$) | Significantly heavier ($8.8\\text{ to }8.9\\text{ g/cm}^3$) |
| **Traditional Usage** | Temple lamps (*Dīpas*), vessels, trays | Consecrated processional deities (*Utsava Mūrtis*) |

#### Section II: Āgamic Injunctions
* **Consecration Mandate:** According to both Śaiva and Vaiṣṇava Āgamas, only solid-cast Panchaloha bronze possesses the molecular density capable of sustaining divine consecration (*Prāṇa-Pratiṣṭhā*).
* **Processional Role:** While the permanent sanctum idol (*Mūlavar*) is carved of granite stone, the moveable deity taken into temple streets during festivals (*Utsavar*) must strictly be cast in Panchaloha bronze.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mānasāra."""
    }
]

# ==============================================================================
# MYTHICS (SERIES 5) — BATCH 1 (PLATES 1 TO 8)
# ==============================================================================
MYTHICS_BATCH1 = [
    {
        "id": "pl_mythics_001",
        "study_id": "s_mythics_001",
        "title": "Mythics — Introduction & Foundations",
        "caption": "Canonical introduction to the Mythics series, analyzing mythical beings, hybrid creatures, and celestial attendants in South Indian temple art.",
        "text": """### Mythics: Introduction & Foundations

The **Mythics** monograph presents a specialized iconographic study of the vast pantheon of mythical beings, hybrid creatures, celestial attendants, cosmic mounts, and chthonic entities that populate the sacred architecture of South Indian temples.

#### Section I: The Role of Mythical Beings in Sacred Art
In classical Indian cosmology codified in the *Purāṇas* and *Śilpa Śāstras*, the cosmic order (*Ṛta*) encompasses not only supreme divinities, but an elaborate hierarchy of semi-divine and supernatural agents:
* **Celestial Dwellers:** *Apsarases* (water maidens), *Gandharvas* (musicians), and *Kinnaras* (avian-human minstrels) inhabiting the celestial spheres (*Svar-loka*).
* **Cosmic Support & Mounts:** Mythical beasts like *Airāvata*, the *Aṣṭa-Diggajas* (directional elephants), and *Makaras* (sea monsters) who channel cosmic waters and support the earth.
* **Guardians & Allegories:** Beings like *Apasmāra-puruṣa*, embodying spiritual ignorance trampled by Lord Śiva, and *Aruṇa*, the radiant charioteer of the Sun.

#### Section II: Architectural & Sculptural Function
On bronze pedestals (*Pīṭhas*), aureoles (*Prabhāvalīs*), and temple gopuram friezes, these mythical characters delineate sacred boundaries, avert evil influences (*Dṛṣṭi-doṣa*), and celebrate cosmic vitality.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra; Mayamata."""
    },
    {
        "id": "pl_mythics_002",
        "study_id": "s_mythics_002",
        "title": "Mythics — Scope & Classification of Mythical Beings",
        "caption": "Systematic scope, taxonomic classification, and iconographic methodology of the Mythics series.",
        "text": """### Mythics: Scope & Classification of Mythical Beings

This archival plate defines the systematic methodology used throughout the sixty-six studies of the **Mythics** series, establishing diagnostic criteria for every mythical entity.

#### Section I: Taxonomic Categories
* **I. Terrestrial & Aquatic Hybrids:** The crocodile-dragon *Makara*, the mythical feline-elephant *Yāḷi* / *Vyāla*, and the wish-granting cow *Kāmadhenu*.
* **II. Subterranean & Serpent Kings:** The great cosmic serpents (*Aṣṭa-Nāgas*), *Kāliya*, and *Śeṣa-Ananta*.
* **III. Elemental Dwarfs & Demonic Personifications:** *Apasmāra-puruṣa* (*Muyalakan*), *Bhūtas*, and *Kabandha*.
* **IV. Avian & Solar Companions:** *Aruṇa*, *Garuḍa*, and celestial swans (*Haṃsas*).
* **V. Cosmic Directional Mastodons:** The eight directional elephants (*Aṣṭa-Diggajas*).

#### Section II: Analytical Criteria
Each study rigorously investigates:
1. **Morphological Anatomy:** Hybrid animal combinations, tusk counts, wing structures, and limb configurations.
2. **Canonical Attributes (*Āyudhas*):** Weapons, floral sprays, or reins held by the entity.
3. **Doctrinal Association:** Specific alignment with Śaiva, Vaiṣṇava, or Śākta ritual traditions.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Mayamata; Mānasāra."""
    },
    {
        "id": "pl_mythics_003",
        "study_id": "s_mythics_003",
        "title": "Mythics — Table of Contents (Part 1: Celestial & Mythical Entities)",
        "caption": "Table of contents for Part 1 of the Mythics series: Apsaras, Apasmāra, Aruṇa, Airāvata, and the Aṣṭa-Diggajas.",
        "text": """### Table of Contents: Celestial & Mythical Entities

This archival plate sets forth the canonical syllabus for the initial division of the **Mythics** series:

#### Section I: Celestial Attendants & Elemental Entities
* **Plate 01:** Apsaras — Celestial Nymphs & Ocean-Born Maidens
* **Plate 02:** Apasmāra — The Dwarf of Spiritual Ignorance (*Muyalakan*)
* **Plate 03:** Aruṇa — The Thighless Charioteer of the Sun-God Sūrya
* **Plate 04:** Airāvata — The Four-Tusked Royal Mount of Indra
* **Plate 05:** Aṣṭa-Diggaja — The Eight Cosmic Elephants of Direction
* **Plate 06:** Aṣṭa-Nāga — The Eight Sovereign Cosmic Serpents
* **Plate 07:** Aṣṭa-Dikpālaka — The Guardian Regulators of the Eight Quarters

#### Section II: Zoomorphic Legends & Sacred Mounts
* **Plate 21:** Kāmadhenu — The Wish-Fulfilling Cow of Abundance
* **Plate 22:** Kāliya — The Toxic Multi-Hooded Yamuna Serpent
* **Plate 23:** Kaumodakī — The Anthropomorphic Club of Lord Viṣṇu
* **Plate 24:** Kinnara — The Avian Celestial Minstrels
* **Plate 25:** Kṛṣṇa-Mṛga — The Sacred Black Antelope of Lord Śiva
* **Plate 26:** Kukkuṭa — The Sacred Fighting Cock Emblem of Skanda
* **Plate 27:** Makara — The Primordial Aquatic Beast of Creation

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_mythics_004",
        "study_id": "s_mythics_004",
        "title": "Mythics #1: Apsaras (Celestial Nymphs & Water Maidens)",
        "caption": "Iconography and mythic origin of the ocean-born celestial nymphs (Apsarases) in classical Indian art.",
        "text": """### Mythics #1: Apsaras (Celestial Nymphs & Water Maidens)

In Hindu mythology and *Śilpa Śāstra*, **Apsarases** (from Sanskrit *ap* = "water" and *sṛ* = "to flow" / "moving in the waters") are supernatural female beings of ethereal grace, renowned as the celestial dancers of Indra's paradise (*Svarga*).

#### Section I: Mythic Origin (*Samudra Manthana*)
According to the *Mahābhārata* and *Viṣṇu Purāṇa*, the Apsarases emerged from the primordial ocean of milk when it was churned by the gods (*Devas*) and demons (*Asuras*) for the nectar of immortality (*Amṛta*). Because neither gods nor asuras took them exclusively as consorts, they became the shared celestial maidens of the cosmos.

#### Section II: The Principal Apsarases
The shastras identify several foremost Apsarases:
* **Rambhā:** The queen of Apsarases, celebrated for matchless beauty and classical dance.
* **Urvaśī:** The celestial maiden whose romance with King Purūravas forms a cornerstone of classical Sanskrit drama.
* **Tilottamā:** Created by the celestial architect Viśvakarmā from infinitesimal gems to distract the demon brothers Sunda and Upasunda.
* **Menakā:** The divine enchantress sent to test the ascetic penance of Sage Viśvāmitra.
* Others include **Keśinī**, **Miśrakeśī**, and **Alambuṣā**.

#### Section III: Iconographic Characteristics
In South Indian temple bronzes and stone friezes, Apsarases are depicted:
* Poised in fluid **Tribhaṅga** (triple flexion) stances.
* Holding lotus blossoms, cosmetic mirrors (*Darpaṇa*), or musical castanets.
* Clad in diaphanous garments with fluttering silk waistbands (*Mekhalā*), symbolizing the flowing nature of atmospheric waters.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra; Viṣṇu Purāṇa."""
    },
    {
        "id": "pl_mythics_005",
        "study_id": "s_mythics_005",
        "title": "Mythics #2: Apasmāra-Puruṣa (The Dwarf of Spiritual Ignorance)",
        "caption": "The allegorical dwarf Apasmāra (Muyalakan), crushed beneath Lord Śiva's foot as the cosmic conqueror of ignorance.",
        "text": """### Mythics #2: Apasmāra-Puruṣa (The Dwarf of Spiritual Ignorance)

**Apasmāra** (literally "loss of memory" or "delusion"), known in Tamil traditions as **Muyalakan**, is a demonic dwarf who personifies cosmic delusion, arrogance, and spiritual ignorance (*Avidyā*).

#### Section I: Iconic Role Beneath Lord Śiva
Apasmāra appears prominently in two supreme manifestations of Lord Śiva:
1. **Śiva Naṭarāja (Lord of the Cosmic Dance):** Apasmāra lies pinned beneath the planted right foot (*Sthita-pāda*) of Naṭarāja upon the lotus pedestal. Śiva does not kill Apasmāra, for to extinguish ignorance completely would end the cosmic cycle of spiritual learning; rather, he perpetually subdues and controls him.
2. **Dakṣiṇāmūrti (The Universal Teacher):** Apasmāra is depicted beneath the foot of the silent Guru seated under the banyan tree, symbolizing the vanquishing of worldly confusion before supreme wisdom (*Jñāna*).

#### Section II: Sculptural Attributes
* **Body Form:** Depicted as a stunted, fleshy dwarf with a contorted spine, bulging eyes, and a malevolent grimace.
* **Attributes:** Usually grasps a venomous serpent (*Nāga*) in his left hand, and sometimes raises a small dagger or sword in futile resistance.
* **Expression:** In refined Chola bronzes, his expression transitions from fierce defiance to subdued awe as he gazes upward toward the dancing Lord.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra; Śatarudrīya."""
    },
    {
        "id": "pl_mythics_006",
        "study_id": "s_mythics_006",
        "title": "Mythics #3: Aruṇa (The Thighless Charioteer of Sūrya)",
        "caption": "The mythic solar charioteer Aruṇa, personification of the dawn, driving the seven horses of the Sun-god Sūrya.",
        "text": """### Mythics #3: Aruṇa (The Thighless Charioteer of Sūrya)

**Aruṇa** (literally "the reddish-glow of dawn") is the personification of the morning twilight and the divine charioteer of the Sun-god **Sūrya**.

#### Section I: Mythological Genealogy
Aruṇa is the son of Sage Kaśyapa and Vinatā, and the elder brother of the divine avian king Garuḍa. According to the *Mahābhārata*, Vinatā prematurely broke the egg containing Aruṇa out of impatience, leaving him formed without lower limbs; hence, he is known by the epithet **Anūru** ("the thighless one").

#### Section II: Cosmic Function & Sculptural Depiction
* **Charioteer of the Cosmos:** Seated at the very prow of Sūrya's solar chariot (*Saptāśva Ratha*), Aruṇa holds the reins of the seven divine horses representing the seven solar rays and days of the week.
* **Shielding Mortals:** Positioned directly before Sūrya, Aruṇa's body absorbs the most blinding cosmic heat, moderating the solar brilliance so mortal eyes on earth are not consumed.
* **Attendants:** Often flanked by Sūrya's twin attendants, **Daṇḍi** (measurer of cosmic time) and **Piṅgala** (the scribe recording human deeds), accompanied by the archer-goddesses of dawn, Uṣas and Pratyuṣas.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Mayamata; Mahābhārata."""
    },
    {
        "id": "pl_mythics_007",
        "study_id": "s_mythics_007",
        "title": "Mythics #4: Airāvata (The Divine Multi-Tusked White Elephant)",
        "caption": "The sovereign white elephant Airāvata, royal mount of Indra and guardian of the eastern cosmic quarter.",
        "text": """### Mythics #4: Airāvata (The Divine Multi-Tusked White Elephant)

**Airāvata** is the king of all elephants and the supreme royal mount (*Vāhana*) of **Indra**, the ruler of the celestials and king of heaven (*Svargādhipati*).

#### Section I: Ocean Genesis
Like the Apsarases, Airāvata emerged from the churning of the cosmic ocean of milk (*Kṣīroda-manthana*). His name derives from *Irāvat*, meaning "produced from water" or "possessing divine liquid". When he arose, Indra claimed the majestic beast as his permanent sovereign vehicle.

#### Section II: Canonical Iconography
* **Complexion:** Luminous snow-white (*Śveta-gaja*), symbolizing absolute purity and rain-bearing clouds.
* **Multi-Tusked Majesty:** Classically described as possessing four gleaming white tusks (*Caturbhadra*), symbolizing the four cardinal directions and four royal virtues.
* **Cosmic Rainmaker:** Airāvata can reach down with his trunk into the subterranean waters of the netherworld (*Pātāla*) and spray them into the atmosphere, which Indra then condenses as rain clouds (*Meghas*).
* **Eastern Guardian:** He serves as the chief of the eight cosmic directional elephants (**Aṣṭa-Diggajas**), guarding the eastern quarter (*Pūrva-diśā*).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra; Rāmāyaṇa."""
    },
    {
        "id": "pl_mythics_008",
        "study_id": "s_mythics_008",
        "title": "Mythics #5: Aṣṭa-Diggaja (The Eight Cosmic Elephants of Direction)",
        "caption": "The eight mighty directional elephants who sustain the intermediate cosmos according to classical Shilpa Shastra.",
        "text": """### Mythics #5: Aṣṭa-Diggaja (The Eight Cosmic Elephants of Direction)

In classical Indian cosmology, the physical universe is sustained in equilibrium by eight colossal mythical elephants known as the **Aṣṭa-Diggajas** (literally "Elephants of the Eight Directions").

#### Section I: The Eight Directional Guardians

| Direction | Cardinal Point | Presiding Diggaja | Associated Regent (*Dikpālaka*) |
| :--- | :--- | :--- | :--- |
| **Pūrva** | East | **Airāvata** | Indra (King of Gods) |
| **Āgneya** | South-East | **Puṇḍarīka** | Agni (God of Fire) |
| **Dakṣiṇa** | South | **Vāmana** | Yama (Lord of Death / Dharma) |
| **Nairṛta** | South-West | **Kumuda** | Nirṛti (Lord of Elements) |
| **Paścima** | West | **Añjana** | Varuṇa (Lord of Waters) |
| **Vāyavya** | North-West | **Puṣpadanta** | Vāyu (Lord of Winds) |
| **Uttara** | North | **Sārvabhauma** | Kubera (Lord of Wealth) |
| **Īśāna** | North-East | **Supratīka** | Īśāna (Lord Śiva) |

#### Section II: Cosmological & Architectural Significance
The *Mānasāra* and *Kāśyapa Śilpa Śāstra* prescribe that the eight Diggajas reside in the intermediate realm (*Antarīkṣa*), supporting the spherical earth upon their brows. In temple architecture, elephant friezes (*Gajapīṭha*) lining temple basements directly embody the Aṣṭa-Diggajas, symbolically stabilizing the sacred temple foundation against seismic and spiritual upheaval.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Mānasāra; Amarakōśa."""
    }
]

def main():
    print("Beginning curation of Batch 1 (Plates 1 to 8) for Panchaloha Primer and Mythics...")

    # 1. Update PostgreSQL
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg = get_db()

    # 1A. Panchaloha Primer
    for idx, p in enumerate(PRIMER_BATCH1):
        pg.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?, updated_at = NOW()
            WHERE id = ?
        """, (p["title"], p["caption"], p["text"].strip(), p["id"]))
        pg.execute("UPDATE studies SET title = ? WHERE id = ?", (p["title"], p["study_id"]))
        print(f"  [PG - Primer] Plate {idx+1:02d} ({p['id']}): {p['title']}")

    # 1B. Mythics
    for idx, p in enumerate(MYTHICS_BATCH1):
        pg.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?, updated_at = NOW()
            WHERE id = ?
        """, (p["title"], p["caption"], p["text"].strip(), p["id"]))
        pg.execute("UPDATE studies SET title = ? WHERE id = ?", (p["title"], p["study_id"]))
        print(f"  [PG - Mythics] Plate {idx+1:02d} ({p['id']}): {p['title']}")

    pg.commit()
    print("PostgreSQL updates committed successfully!")

    # 2. Update DuckDB
    print("\n--- Phase 2: Updating DuckDB ---")
    duck = duckdb.connect(DB_FILE)

    # 2A. Panchaloha Primer
    for idx, p in enumerate(PRIMER_BATCH1):
        duck.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (p["title"], p["caption"], p["text"].strip(), p["id"]))
        duck.execute("UPDATE studies SET title = ? WHERE id = ?", (p["title"], p["study_id"]))
        print(f"  [DuckDB - Primer] Plate {idx+1:02d} ({p['id']}): {p['title']}")

    # 2B. Mythics
    for idx, p in enumerate(MYTHICS_BATCH1):
        duck.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (p["title"], p["caption"], p["text"].strip(), p["id"]))
        duck.execute("UPDATE studies SET title = ? WHERE id = ?", (p["title"], p["study_id"]))
        print(f"  [DuckDB - Mythics] Plate {idx+1:02d} ({p['id']}): {p['title']}")

    duck.close()
    print("DuckDB updates committed successfully!")
    print("\nBatch 1 curation complete for both series!")

if __name__ == "__main__":
    main()
