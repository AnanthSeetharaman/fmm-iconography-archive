"""
Curate Tala Iconographic Plates (Series 3)
Applies world-class Shilpa Shastra scholarship, pristine IAST transliteration,
exact mathematical breakdowns, and eliminates all OCR noise (MM, 5 MM, MASONRY, coordinates)
for all 34 plates of Series 3 (Tala).
Updates both Supabase PostgreSQL and local DuckDB.
"""
import sys
import os
import duckdb

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from database import get_db
from config import DB_FILE

TALA_PLATES = [
    # Plate 1
    {
        "id": "pl_tala_001",
        "study_id": "s_tala_001",
        "title": "Tala — Introduction & Canonical Foundations",
        "caption": "Canonical introduction to Tālamāna, the sacred science of Indian iconometry and rhythmic proportion in Shilpa Shastra.",
        "text": """### Tala — Introduction & Canonical Foundations

The sacred sculptural tradition of South India, codified within the classical *Śilpa Śāstras* (*Kāśyapa Śilpa Śāstra*, *Mayamata*, *Mānasāra*, and *Śilparatna*), developed an exacting canon of sculptural proportions and rhythmic spatial measurement known as **Tālamāna** (*tāla* = rhythm/modular cycle, *māna* = measure).

Unlike Hellenistic or Western classical figurative arts which rely on optical realism and live anatomical models, the traditional Sthapati (*śilpi*) constructs sacred divinities based upon an ideal spiritual geometry:

* **Modular Rhythmic System:** The entire bronze or stone image is conceptualized as a harmonic series of rhythmic cycles (*tāla*), where the fundamental modular unit corresponds to the facial length or open palm span.
* **The Aṅgula and Yava Sub-divisions:** Each *tāla* is divided into 12 *aṅgulas* (finger-breadths), and each *aṅgula* is further partitioned into 8 *yavas* (barley-corn widths), providing an exact mathematical fraction for every anatomical plane.
* **Visual Rhythm & Spiritual Proportion:** The iconometric system ensures that whether an image is cast as a 6-inch shrine bronze or carved as a 12-foot monolithic temple relief, its divine poise, aesthetic equilibrium (*pramāṇa*), and rhythmic resonance remain identical.

This monograph, **TALA: The Archival Series on Iconometry**, provides a systematic, plate-by-plate exploration of South Indian sculptural canons, plumb lines (*sūtras*), postural flexions (*bhaṅgas*), modular scales (from *Catuṣ-tāla* to *Uttama Daśatāla*), and deity-specific Āgamic prescriptions.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 2
    {
        "id": "pl_tala_002",
        "study_id": "s_tala_002",
        "title": "Tala — Scope & Archival System",
        "caption": "Systematic archival scope of the Tālamāna iconometric canon, outlining measurement axes, organic analogies, and deity classifications.",
        "text": """### Tala — Scope & Archival System

The **Tālamāna Archival Series** systematically unifies the theoretical treatises of classical *Śilpa Śāstra* with the living studio practices of traditional South Indian bronze casters. The canonical scope encompasses five primary analytical domains:

* **I. Modular Iconometric Scales:** The proportional classification of all divine, semi-divine, celestial, and terrestrial entities across modular gradations, ranging from 4 Tālas (*Catuṣ-tāla*, 48 Aṅgulas) up to 10 Tālas (*Uttama Daśatāla*, 124 Aṅgulas).
* **II. Orthogonal Plumb-Line Grids (*Sūtra-Jāla*):** The 3-dimensional Cartesian plumb-line system (*Pralamba Sūtras* and *Matta Sūtras*) that governs frontality, depth, lateral balance, and the central axial plumb-line (*Kāya Madhyasūtra*).
* **III. Organic Nature Analogies (*Upamāna*):** The codified aesthetic similes of Indian poetry and sculpture, where sacred anatomy is modeled on organic natural forms (lotus petals, sesame blossoms, elephant trunks, and bamboo culms) rather than mundane anatomical flaws.
* **IV. Postural Flexions (*Bhaṅgas*):** The dynamic equilibrium of bodily tilts (*Samabhaṅga*, *Abhaṅga*, *Tribhaṅga*, *Atibhaṅga*), calculating the precise angular deflection of anatomical nodes from the central gravity line.
* **V. Deity-Specific Āgamic Directives:** Exact linear dimensions and widths for the supreme cosmic divinities (*Śiva*, *Viṣṇu*, *Skanda*, *Śakti*, *Brahmā*) according to Śaiva and Vaiṣṇava Āgamic traditions.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mayamata."""
    },

    # Plate 3
    {
        "id": "pl_tala_003",
        "study_id": "s_tala_003",
        "title": "Tala — Table of Contents (Part 1: Foundations, Form & Proportion)",
        "caption": "Table of contents for Parts I & II: Foundations of Iconometry, Measurement Axes, Facial Proportions, and Upamāna Analogies.",
        "text": """### Tala — Table of Contents (Part 1: Foundations, Form & Proportion)

This archival plate sets forth the canonical syllabus for the initial divisions of the **TALA** Monograph:

#### Part I: Foundations of Iconometry
* **Edition 01: Fundamentals of Tālamāna:** Modular divisions, the *Aṅgula* and *Yava* standard, and vertical distribution across the standing form.
* **Edition 02: Tālamāna Scales for Different Images:** Hierarchy of sacred iconography from divine trinities (*Uttama Daśatāla*) to dwarf ganas and zoomorphic deities.
* **Edition 03: Sūtras — Measurement Axes & Plumb Lines:** The vertical plumb lines (*Mana Sūtras*) and horizontal alignment tiers (*Matta Sūtras*).

#### Part II: Form & Proportion
* **Edition 04: Proportions of the Face (*Mukhapramāṇa*):** Tripartite vertical facial divisions (forehead, nose, chin) and facial contours (oval, mango, egg, sesame seed).
* **Edition 05: Nose, Eyebrows, Eyes & Ears:** Classical poetic analogies (*Upamāna*) and precise linear widths for sensory organs.
* **Edition 06: Arms & Legs:** Modular length and thickness of upper arms, elbows, forearms, hands, thighs, shins, and feet.
* **Edition 07: Male & Female Torso:** Contours of the masculine chest (*Vṛṣabhavakṣas*) versus the feminine waist (*Vajramadhya* / *Siṃhakaṭi*).
* **Edition 08: Bhaṅga — Bodily Flexions & the Madhyasūtra:** Triaxial deflection principles governing *Samabhaṅga*, *Abhaṅga*, *Tribhaṅga*, and *Atibhaṅga*.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },

    # Plate 4
    {
        "id": "pl_tala_004",
        "study_id": "s_tala_004",
        "title": "Tala — Table of Contents (Part 2: Tālamāna Scales & Uttama Daśatāla)",
        "caption": "Table of contents for Parts III & IV: The Seven Canonical Tālamāna Scales and Uttama Daśatāla Linear Anatomy.",
        "text": """### Tala — Table of Contents (Part 2: Tālamāna Scales & Uttama Daśatāla)

This archival plate sets forth the canonical syllabus for the middle divisions of the **TALA** Monograph:

#### Part III: The Canonical Tālamāna Scales
* **Edition 09: Daśatāla (Ten Modular Units):** *Uttama* (124 Aṅgulas), *Madhyama* (120 Aṅgulas), and *Adhama* (116 Aṅgulas).
* **Edition 10: Navatāla (Nine Modular Units):** *Uttama* (112 Aṅgulas), *Madhyama* (108 Aṅgulas), and *Adhama* (104 Aṅgulas).
* **Edition 11: Aṣṭatāla (Eight Modular Units):** Proportions for humans, sages, saints, and Āḻvārs (100, 96, and 92 Aṅgulas).
* **Edition 12: Saptatāla (Seven Modular Units):** Proportions for feminine deities, Ṛṣis, Agastya, and Hanumān (88, 84, and 80 Aṅgulas).
* **Edition 13: Ṣaṭ-tāla (Six Modular Units):** Proportions for Gaṇeśa, Vāmana, Kumāra, pretas, and dwarf attendants (76, 72, and 68 Aṅgulas).
* **Edition 14: Pañcatāla (Five Modular Units):** Specialized proportions for Vināyaka, dwarfs, and mythological zoomorphic forms (64, 60, and 56 Aṅgulas).
* **Edition 15: Catuṣ-tāla (Four Modular Units):** Proportions for demonic spirits, pygmies, and *Bhūta Gaṇas* (52, 48, and 44 Aṅgulas).

#### Part IV: Detailed Linear Anatomy — Uttama Daśatāla (124 Aṅgulas)
* **Edition 16: Head & Face Dimensions:** *Uṣṇīṣa*, hairline, forehead, nose, chin, and neck heights.
* **Edition 17: Torso Dimensions:** Neck depression (*Hikkā*) to heart (*Hṛdaya*), navel (*Nābhi*), and genital base (*Medhrāgra*).
* **Edition 18: Arm Dimensions:** Upper arm, elbow, forearm, wrist, and hand spans.
* **Edition 19: Leg Dimensions:** Thigh (*Ūru*), knee (*Jānu*), shin (*Jaṅghā*), and foot (*Pāda*).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },

    # Plate 5
    {
        "id": "pl_tala_005",
        "study_id": "s_tala_005",
        "title": "Tala — Table of Contents (Part 3: Iconometry of Specific Divine Forms)",
        "caption": "Table of contents for Part V: Deity-specific iconometric canons for Śiva, Viṣṇu, Skanda, Śakti, and Navārdhatāla.",
        "text": """### Tala — Table of Contents (Part 3: Iconometry of Specific Divine Forms)

This archival plate outlines the concluding division of the **TALA** Monograph, covering individual deity measurements:

#### Part V: Iconometry of Specific Divine Forms
* **Edition 20: Śiva (Uttama Daśatāla — 124 Aṅgulas):** Classical *Samapāda Sthānaka* iconometry, frontal and profile axes, and Śaiva Āgamic measurements.
* **Edition 21: Viṣṇu (Uttama Daśatāla — 124 Aṅgulas):** Measurements according to Vaiṣṇava Āgama canons (*Vaikhānasa* and *Pāñcarātra* traditions).
* **Edition 22: Skanda / Murugan (Uttama Daśatāla — 124 Aṅgulas):** Specific proportions under the *Kaumāra Samaya Śāstra* as supreme presiding deity versus parivāra-deva (adhama scale).
* **Edition 23: Śakti & Female Divinities (Madhyama Daśatāla — 120 Aṅgulas):** Devi proportions, bosom curvature, hip breadth (*Śroṇī*), and one-tier scale reduction rule.
* **Edition 24: Male Divinities (Adhama Daśatāla — 116 Aṅgulas):** Proportions for Indra, Dikpālas, Lokapālas, Sūrya, Candra, and subsidiary male deities.
* **Edition 25: Female Divinities (Adhama Daśatāla — 116 Aṅgulas):** Proportions for attendant feminine devas, Śakti consorts, and divine companions.
* **Edition 26: Navārdhatāla Scale (114 Aṅgulas):** The specialized nine-and-a-half Tāla system for planetary deities (*Navagrahas*), Vasus, and Yakṣas.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mānasāra."""
    },

    # Plate 6
    {
        "id": "pl_tala_006",
        "study_id": "s_tala_006",
        "title": "Tala #1: Fundamentals of Tālamāna (Modular Units & Aṅgula Division)",
        "caption": "Fundamental modular units of the Tālamāna system, defining the Tāla, Aṅgula, Yava, and the standard vertical distribution of a standing image.",
        "text": """### Tala #1: Fundamentals of Tālamāna (Modular Units & Aṅgula Division)

The foundation of Indian iconometry is the **Tālamāna** system, wherein the entire height of an icon is structured into harmonic proportions based on a modular span called the **Tāla**.

#### Section I: Canonical Units of Measure
* **1 Tāla = 12 Aṅgulas:** Traditionally equivalent to the vertical length of the face (from hairline to chin) or the span of the outstretched palm.
* **1 Aṅgula = 8 Yavas:** The standard finger-breadth, subdivided into 8 grains of barley (*yava*) placed side by side.
* **Mānāṅgula vs. Mātrāṅgula:** Classical shastras distinguish between *Mānāṅgula* (an absolute unit, ~3/4 inch) and *Mātrāṅgula* (the proportional unit derived from the patron's or master's physical dimensions).

#### Section II: Vertical Distribution in Standard Navatāla (108 Aṅgulas / 9 Tālas)
A standard standing sacred image (*Samapāda*) in the 9-Tāla scale divides vertically into exact anatomical tiers:
* **Uṣṇīṣa / Crown of Head:** $1/4\text{ Tāla} = 3\text{ Aṅgulas}$
* **Face (Hairline to Chin):** $1\text{ Tāla} = 12\text{ Aṅgulas}$
* **Neck (*Gala*):** $1/4\text{ Tāla} = 3\text{ Aṅgulas}$
* **Torso Upper (Neck to Chest):** $1\text{ Tāla} = 12\text{ Aṅgulas}$
* **Torso Mid (Chest to Navel):** $1\text{ Tāla} = 12\text{ Aṅgulas}$
* **Torso Lower (Navel to Groin):** $1\text{ Tāla} = 12\text{ Aṅgulas}$
* **Thighs (*Ūru*):** $2\text{ Tālas} = 24\text{ Aṅgulas}$
* **Knees (*Jānu*):** $1/4\text{ Tāla} = 3\text{ Aṅgulas}$
* **Shins / Lower Legs (*Jaṅghā*):** $2\text{ Tālas} = 24\text{ Aṅgulas}$
* **Feet (*Pāda*):** $1/4\text{ Tāla} = 3\text{ Aṅgulas}$
* **Total Height:** $9\text{ Tālas} = 108\text{ Aṅgulas}$

#### Section III: The Three Canonical Grades (Uttama, Madhyama, Adhama)
Every Tāla scale is subdivided into three grades by adding or subtracting 4 Aṅgulas from the median:
* **Navatāla:** *Adhama* (104 Aṅgulas), *Madhyama* (108 Aṅgulas), *Uttama* (112 Aṅgulas).
* **Daśatāla:** *Adhama* (116 Aṅgulas), *Madhyama* (120 Aṅgulas), *Uttama* (124 Aṅgulas).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 7
    {
        "id": "pl_tala_007",
        "study_id": "s_tala_007",
        "title": "Tala #2: Tālamāna Scales for Different Classes of Sacred Images",
        "caption": "Canonical assignment of specific Tālamāna proportional scales to divinities, celestials, sages, humans, and zoomorphic entities.",
        "text": """### Tala #2: Tālamāna Scales for Different Classes of Sacred Images

The *Śilpa Śāstras* prescribe strict hierarchical scales (*Tālamānas*) tailored to the spiritual status and cosmic nature of each subject:

#### Section I: Daśatāla (Ten Modular Units)
* **Uttama Daśatāla (124 Aṅgulas):** The supreme cosmic manifestations — *Śiva*, *Viṣṇu*, *Brahmā*, *Ardhanārīśvara*, *Dattātreya*, *Buddha*, *Jina Mahāvīra*, and *Vāsudeva*.
* **Madhyama Daśatāla (120 Aṅgulas):** Principal goddesses and supreme feminine manifestations — *Umā*, *Lakṣmī*, *Sarasvatī*, *Durgā*, *Bhūdevī*, *Śrīdevī*, *Saptamātṛkās*, and *Śrī Rāma*.
* **Adhama Daśatāla (116 Aṅgulas):** Guardian regents and auxiliary divinities — *Indra*, *Aṣṭa-dikpālas*, *Aśvins*, *Skanda*, *Vīrabhadra*, *Kṣetrapālas*, *Sūrya*, *Candra*, *Caṇḍikeśvara*, and *Lakṣmaṇa*.

#### Section II: Navatāla to Tritāla Hierarchy
* **Uttama Navatāla (112 Aṅgulas):** Celestial devas, *Navagrahas*, *Garuḍa*, and *Manmatha*.
* **Madhyama Navatāla (108 Aṅgulas):** *Apsarases*, *Yakṣas*, and the *Aṣṭa-mūrtis*.
* **Adhama Navatāla (104 Aṅgulas):** *Asuras*, *Siddhas*, *Gandharvas*, and *Pitṛs*.
* **Aṣṭatāla (96 Aṅgulas):** Ideal mortals, holy saints, *Āḻvārs*, and *Nāyanmārs*.
* **Saptatāla (84 Aṅgulas):** Venerable sages (*Ṛṣis*), *Agastya*, and *Hanumān*.
* **Ṣaṭ-tāla (72 Aṅgulas):** *Gaṇapati*, *Vāmana*, *Kumāra*, and dwarf attendant spirits.
* **Pañcatāla (60 Aṅgulas):** Children, dwarf ganas, zoomorphic deities (*Kurmāvatāra*, *Kinnaras*).
* **Catuṣ-tāla (48 Aṅgulas):** *Bhūta Gaṇas*, nature goblins, and aquatic/zoomorphic forms (*Matsyāvatāra*).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mānasāra."""
    },

    # Plate 8
    {
        "id": "pl_tala_008",
        "study_id": "s_tala_008",
        "title": "Tala #3: Sūtras — Measurement Axes and Plumb Lines",
        "caption": "The orthogonal plumb-line grid (Mana Sūtras and Matta Sūtras) used by the master Sthapati to anchor bronze figures in 3-dimensional space.",
        "text": """### Tala #3: Sūtras — Measurement Axes and Plumb Lines

To execute a bronze figure with absolute balance, the sculptor constructs an imaginary three-dimensional Cartesian coordinate grid composed of vertical plumb lines (**Pralamba / Māna Sūtras**) and horizontal reference planes (**Matta Sūtras**).

#### Section I: Vertical Plumb Lines (*Pralamba Sūtras*)
For an image standing in erect equilibrium (*Samapāda Sthānaka*), seven primary vertical plumb lines are dropped:
1. **Brahma Sūtra / Pūrva Sūtra:** The frontal midline passing through the top of the crown (*Uṣṇīṣa*), forehead center, nose bridge, chin cleft, chest center, navel, genitals, and equidistant between the two ankles.
2. **Pārśva Sūtras (2 Lines):** The lateral vertical axes falling from the temples, through the outer cheeks, arms, thighs, knee centers, and ankle joints.
3. **Mukhabāhya Sūtras (2 Lines):** Outer facial plumb lines dropped tangent to the widest lateral lobes of the ears.
4. **Kakṣa Sūtras (2 Lines):** Lateral plumb lines dropped vertically through the hollow of both armpits.
5. **Bāhu Sūtras (2 Lines):** Outer extremity lines falling along the outermost curve of the deltoid shoulders.
6. **Kāya Madhya Sūtra:** The deep interior gravitational axis passing straight through the anatomical core of the body from crown to ground.
7. **Apara Sūtra:** The rear vertical plumb line traversing the back of the skull, cervical nape, vertebral spine, buttock cleft, and posterior heel space.

#### Section II: Horizontal Reference Planes (*Matta Sūtras*)
Transverse lines verify horizontal symmetry across critical anatomical landmarks: crown level, eye level, chin, collarbones, nipples, lower ribcage, navel, pubic crest, knees, and ankles.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 9
    {
        "id": "pl_tala_009",
        "study_id": "s_tala_009",
        "title": "Tala #4: Pañca Sūtram, Nava Sūtram & Ekādaśa Sūtram (Equilibrium Axes)",
        "caption": "The 5-line, 9-line, and 11-line plumb axis systems governing spatial balance in standing, seated, and relaxed iconic postures.",
        "text": """### Tala #4: Pañca Sūtram, Nava Sūtram & Ekādaśa Sūtram (Equilibrium Axes)

Traditional Shilpa Shastra develops the plumb-line grid into systematic clusters depending on the complexity of the sculptured posture:

#### Section I: Pañca Sūtram (The Five Primary Axes)
The core foundation of iconic balance consists of five essential axes:
* **Kāya Madhya Sūtra:** The central internal gravity line.
* **Pūrva Sūtra:** The frontal midline.
* **Apara Sūtra:** The dorsal midline.
* **Pārśva Sūtras (2 lines):** The right and left lateral axes.
* **Function:** In front or rear view, *Pūrva*, *Kāya Madhya*, and *Apara Sūtras* coalesce into a single vertical plane. In profile view, the *Pārśva Sūtras* align with *Kāya Madhya*. These five axes are mandatory to establish static equilibrium in any consecrated murti.

#### Section II: Nava Sūtram (The Nine Axes)
For detailed facial and torso articulation in standing (*Sthānaka*) and seated (*Āsana*) images, four secondary lines are added to the *Pañca Sūtram*:
* **Kakṣa Sūtras (2 lines):** Vertical lines passing through the centers of both armpits.
* **Mukhabāhya Sūtras (2 lines):** Outer plumb lines grazing the sides of the face and outer ear margins.
* **Function:** Gives lateral stability to broader thoracic forms and defines the outward spread of shoulders and elbows.

#### Section III: Ekādaśa Sūtram / Rudra Sūtram (The Eleven Axes)
When fashioning complex postures such as *Sukhāsana*, *Lalitāsana*, or expansive multi-armed manifestations:
* **Bāhu Sūtras (2 lines):** Outer lines dropped tangent to the deltoid shoulders.
* **Function:** Brings the total plumb lines to eleven (*Ekādaśa* or *Rudra Sūtram*), providing complete containment for outer weapon-bearing arms and fluttering sash terminals.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 10
    {
        "id": "pl_tala_010",
        "study_id": "s_tala_010",
        "title": "Tala #5: Proportions of the Face (Mukhapramāṇa & Morphological Types)",
        "caption": "Canonical tripartite division of the divine face and the four classical morphological shapes for male and female images.",
        "text": """### Tala #5: Proportions of the Face (Mukhapramāṇa & Morphological Types)

In the Shilpa Shastra tradition, the divine face is never a portrait of an earthly individual. It represents a purified archetype of divine consciousness (*Divya Rūpa*), governed by the tripartite rule of **Mukhapramāṇa**.

#### Section I: The Tripartite Vertical Facial Division
The face from hairline to chin measures exactly **1 Tāla (12 Aṅgulas)**, divided into three equal horizontal zones:
* **Keśānta to Netrānta (Forehead):** $4\text{ Aṅgulas}$
* **Netrānta to Nāsānta (Nose):** $4\text{ Aṅgulas}$
* **Nāsānta to Cibukānta (Chin):** $4\text{ Aṅgulas}$
* **Total Facial Height:** $12\text{ Aṅgulas}$ ($1\text{ Tāla}$)

#### Section II: Morphological Face Shapes (*Mukha Ākāra*)
The width of the face varies according to gender and divine temperament:
* **Male Face — Oval Contour (*Aṇḍākāra*):** Width is $1.6\text{ Aṅgulas}$ less than height, yielding a breadth of **$10.4\text{ Aṅgulas}$**. Conveys stately masculine dignity.
* **Male Face — Mango Contour (*Māṅgā-vaḍivu*):** Width is $2\text{ Aṅgulas}$ less than height, yielding a breadth of **$10\text{ Aṅgulas}$**. Tapering chin suitable for youthful divinities like Skanda.
* **Female Face — Egg Contour (*Kukkuṭāṇḍākāra*):** Width is $2.4\text{ Aṅgulas}$ less than height, yielding a breadth of **$9.4\text{ Aṅgulas}$**. Delicate, graceful oval suited for Śrīdevī and Pārvatī.
* **Female Face — Sesame Seed Contour (*Tilākāra*):** Width is $3\text{ Aṅgulas}$ less than height, yielding a breadth of **$9\text{ Aṅgulas}$**. Slender, gentle taper suited for maiden attendants and youthful goddesses.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mayamata."""
    },

    # Plate 11
    {
        "id": "pl_tala_011",
        "study_id": "s_tala_011",
        "title": "Tala #6: Proportions of the Nose, Eyebrows, Eyes & Ears (Upamāna)",
        "caption": "Classical poetic analogies (Upamāna) and exacting canonical dimensions for sculpting divine sensory organs.",
        "text": """### Tala #6: Proportions of the Nose, Eyebrows, Eyes & Ears (Upamāna)

Classical Indian aesthetics incorporates the doctrine of **Upamāna** (organic poetic metaphor), modeling facial features on pristine forms from nature rather than mortal anatomy.

#### Section I: The Nose (*Nāsikā*)
* **Canonical Dimensions:** Length = $4\text{ Aṅgulas}$; width at base = $2\text{ Aṅgulas}$; width of nasal bridge = $1\text{ Aṅgula}$; forward projection = $2\text{ Aṅgulas}$.
* **Upamāna Metaphor:** The tip of the nose is fashioned like a blossoming sesame flower (*Tilapuṣpa*), and the nostrils are shaped like symmetrical beans (*Niṣpāva*).

#### Section II: The Eyebrows (*Bhrū*) & Eyes (*Netra*)
* **Eyebrows:** Length = $4\text{ Aṅgulas}$; thickness = $1/8\text{ Aṅgula}$ ($1\text{ Yava}$); space between eyebrows = $1\text{ Aṅgula}$. Modeled on the double curve of an archer’s bow (*Cāpa* / *Dhanus*).
* **Eyes:** Length = $2\text{ Aṅgulas}$; vertical width = $1\text{ Aṅgula}$. The iris occupies $1/3$ the eye’s length; the pupil occupies $1/3$ the iris.
* **Eye Morphology:** Shaped like a fish belly (*Matsyodara*) for serene deities, a lotus petal (*Padmapatra*) for contemplative meditation, or a blue water lily (*Utpala*) for feminine grace.

#### Section III: The Ears (*Karṇa*)
* **Canonical Dimensions:** Total length = $4\text{ Aṅgulas}$; outer ear-shell width = $1\text{ Aṅgula}$.
* **Upamāna Metaphor:** The upper concha resembles a sacred spiral conch (*Śaṅkha*), while the elongated, perforated earlobe (*Kuṇḍalakarṇa*) hangs down like the graceful curved handle of scissors.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 12
    {
        "id": "pl_tala_012",
        "study_id": "s_tala_012",
        "title": "Tala #7: Proportions of the Arms & Legs (Modular Contours)",
        "caption": "Modular dimensions and organic Upamāna metaphors for fashioning the arms, hands, thighs, shins, and feet.",
        "text": """### Tala #7: Proportions of the Arms & Legs (Modular Contours)

The limbs of sacred bronzes are sculpted with continuous fluid curves, eliminating visible bony joints, veins, and muscle tension to evoke transcendental youthfulness (*Nitya Yauvana*).

#### Section I: The Arms (*Bāhu*)
* **Upper Arm (*Bāhu*):** Length = $24\text{ Aṅgulas}$ ($2\text{ Tālas}$). Modeled on the tapering trunk of an elephant (*Karikara*) in male divinities, or a golden bamboo shoot (*Veṇudaṇḍa*) in female forms.
* **Elbow Joint (*Kūrpara*):** Length = $2\text{ Aṅgulas}$.
* **Forearm (*Prakoṣṭha*):** Length = $18\text{ Aṅgulas}$ ($1.5\text{ Tālas}$).
* **Hand (*Kara*):** Length = $12\text{ Aṅgulas}$ ($1\text{ Tāla}$); Palm = $6\text{ Aṅgulas}$; Middle finger = $6\text{ Aṅgulas}$; Palm breadth = $6\text{ Aṅgulas}$; Thumb width = $1.4\text{ Aṅgulas}$.

#### Section II: The Legs (*Ūru & Jaṅghā*)
* **Thigh (*Ūru*):** Length = $24\text{ Aṅgulas}$ ($2\text{ Tālas}$). Male thigh resembles an inverted pestle (*Musala*); female thigh resembles the tapering spathe of a plantain trunk (*Rambhā-stambha*) or coconut blossom sheath.
* **Knee Joint (*Jānu*):** Length = $3\text{ Aṅgulas}$ ($1/4\text{ Tāla}$).
* **Lower Leg (*Jaṅghā*):** Length = $24\text{ Aṅgulas}$ ($2\text{ Tālas}$). Modeled on the tail of a cow (*Gopuccha*).
* **Foot (*Pāda*):** Length = $3\text{ Aṅgulas}$ (vertical) / $12\text{ Aṅgulas}$ (heel to toe).
* **Foot Analogies:** The heel is shaped like a smooth tortoise shell (*Kūrmapṛṣṭha*); the great toe resembles a tender green mango (*Māvadu*); the four minor toes resemble fresh leeches (*Jalaukā*); and the nails shine like lustrous conch flakes.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 13
    {
        "id": "pl_tala_013",
        "study_id": "s_tala_013",
        "title": "Tala #8: Torso Proportions — Male & Female Contours",
        "caption": "Comparative iconometric widths and Shastric metaphors for the masculine broad chest versus the feminine slender waist.",
        "text": """### Tala #8: Torso Proportions — Male & Female Contours

The torso embodies the vital breath (*Prāṇa*) that fills sacred images from within, creating taut, smooth surfaces that contrast masculine majesty with feminine grace.

#### Section I: The Male Torso (*Purusa-Kāya*)
* **Upamāna Metaphor:** The masculine chest expands with yogic prana, broad and commanding like the frontal head of a royal bull (*Vṛṣabhavakṣas*) or the chest of a lion (*Siṃhोरas*).
* **Shoulder Breadth:** $40\text{ Aṅgulas}$ across the acromion processes.
* **Chest at Armpits:** $20\text{ Aṅgulas}$ width.
* **Nipple Separation:** $12\text{ Aṅgulas}$ center-to-center.
* **Abdomen (*Udara*):** Tapers down to $14\text{ Aṅgulas}$ at the midriff.

#### Section II: The Female Torso (*Strī-Kāya*)
* **Upamāna Metaphor:** The feminine waist constricts sharply like the narrow waist of a lion (*Siṃhakaṭi*), an hourglass drum (*Ḍamaru* / *Uḍukkai*), or a thunderbolt (*Vajramadhya*), expanding downward into broad hips (*Pṛthu-śroṇī*).
* **Breasts (*Stana*):** Spherical and closely set like twin golden water-pots (*Kumbhākāra*). Width across each breast = $8.4\text{ Aṅgulas}$; space between breasts = $1\text{ Aṅgula}$.
* **Abdominal Folds (*Trivali*):** Three gentle, horizontal skin folds across the abdomen below the breasts symbolize youth and refined beauty.
* **Waist Breadth (*Madhyama*):** $10\text{ Aṅgulas}$.
* **Hip Breadth (*Śroṇī*):** $22\text{ Aṅgulas}$, providing visual counterweight and maternal grace.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mānasāra."""
    },

    # Plate 14
    {
        "id": "pl_tala_014",
        "study_id": "s_tala_014",
        "title": "Tala #9: Bhaṅga — Bodily Flexions & the Madhyasūtra",
        "caption": "The four classical bodily flexions (Samabhaṅga, Abhaṅga, Tribhaṅga, Atibhaṅga) and the deflection of the central Madhyasūtra.",
        "text": """### Tala #9: Bhaṅga — Bodily Flexions & the Madhyasūtra

In Indian sculpture, physical movement is categorized through **Bhaṅga** (flexion or bend from the vertical axis). Every flexion is calculated as an angular deflection from the central plumb line (**Madhyasūtra**).

#### Section I: The Four Canonical Flexions
* **1. Samabhaṅga (Equipose / Zero Flexion):** The body stands perfectly erect with weight distributed equally on both feet (*Samapāda*). The *Madhyasūtra* bisects forehead, nose, chin, chest, navel, and ankles without deviation. Reserved for supreme cosmic rulers like *Sūryadeva*, *Viṣṇu*, and *Brahma*.
* **2. Abhaṅga (Slight Flexion):** A gentle, graceful tilt where the weight rests primarily on one leg, causing the hip to shift slightly outward. Seen in contemplative deities (*Tripurāntaka*, *Kṛṣṇa*).
* **3. Tribhaṅga (Triple Flexion):** The body bends three times in opposite directions — the head tilts one way, the torso swerves the other, and the hips swing outward. The canonical posture for *Devī*, *Śiva Naṭarāja*, and dancing apsarases.
* **4. Atibhaṅga (Extreme Flexion):** A sweeping, dramatic bend expressing fierce cosmic dynamism or destruction (*Rudra Tāṇḍava*, *Durgā Mahiṣāsuramardinī*).

#### Section II: Plumb-Line Deflection in Abhaṅga (Figure Analysis)
* **Tripurāntaka Abhaṅga:** Plumb line drops through left crown, base of left eye, left nostril, right chin, right chest, right navel, inner left thigh, and left calf.
* **Feminine Standing Pose:** Plumb line drops through head center and nose, shifts slightly off-center at the clavicle, passes slightly left of the navel, and grazes the outer ankle.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 15
    {
        "id": "pl_tala_015",
        "study_id": "s_tala_015",
        "title": "Tala #10: Abhaṅga Analysis — Axis Shifts & Feminine Dancers",
        "caption": "Detailed spatial analysis of plumb line trajectories through facial nodes, breasts, hips, and ankles in dancing female forms.",
        "text": """### Tala #10: Abhaṅga Analysis — Axis Shifts & Feminine Dancers

This plate examines how the central plumb line (*Madhyasūtra*) guides the sculptor when fashioning the delicate flexions of female divinities and temple dancers (*Nartakīs*).

#### Section I: Trajectory 1 — The Supporting Weight-Bearing Axis
* **Head & Facial Shift:** The plumb line bisects the eyeball of the left eye, grazes the base of the left nostril, and passes through the left corner of the chin.
* **Thoracic Shift:** The line crosses over to the right side of the chest, establishing dynamic counter-balance against the tilted neck.
* **Pelvic & Foot Placement:** The line sweeps along the flank of the left thigh and terminates at the ankle of the supporting right foot.
* **Application:** Ideal for standing *Devī* consorts holding a lotus flower (*Padma-hasta*).

#### Section II: Trajectory 2 — The Sinuous Dancing Axis
* **Axial Alignment:** Passes through the crown apex, forehead center, and nose tip, then deflects outward across the hip before aligning vertically with the heel of the left leg.
* **Aesthetic Rationale:** Creates a rhythmic S-curve that conveys living motion while anchoring the center of mass securely over the planted foot.

#### Section III: Trajectory 3 — Subtle Swaying Posture
* **Axial Path:** Passes through the white sclera of the left eye, left nostril, right chest, right thigh, and grazes the left ankle.
* **Application:** Suitable for attendant chauri-bearers (*Cāmaradhāriṇīs*) and youthful goddesses.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mayamata."""
    },

    # Plate 16
    {
        "id": "pl_tala_016",
        "study_id": "s_tala_016",
        "title": "Tala #11: Abhaṅga Deflections — Ardhanārīśvara & Vīṇādhara",
        "caption": "Complex plumb line deflections for Ardhanārīśvara, Vīṇādhara Dakṣiṇāmūrti, and Kaṅkālamūrti in South Indian bronzes.",
        "text": """### Tala #11: Abhaṅga Deflections — Ardhanārīśvara & Vīṇādhara

When divinities assume complex composite or musical roles, the *Madhyasūtra* orchestrates subtle asymmetric shifts that harmonize multiple rhythmic centers.

#### Section I: Ardhanārīśvara (The Androgynous Composite Form)
* **The Dual Balance Challenge:** The right half is male (*Śiva*, erect *Samapāda*), while the left half is female (*Pārvatī*, curved *Tribhaṅga*).
* **Plumb Line Course:** Passes through the right crown, right pupil, right nostril, right chin margin, right chest, and right navel, terminating at the left side of the right heel.
* **Aesthetic Harmony:** The plumb line keeps the masculine half structurally plumb while allowing the feminine hip (*Śroṇī*) to flare outward in graceful asymmetry.

#### Section II: Vīṇādhara Dakṣiṇāmūrti (The Lord of Music)
* **Axial Shift:** Passes through the white of the left eye, left nostril, left chin, across the right breast, through the left thigh, and balances at the left heel.
* **Dynamic Action:** Accommodates the inward angle of both arms as they hold the neck and sounding gourd of the sacred lute (*Vīṇā*).

#### Section III: Kaṅkālamūrti (The Wandering Mendicant)
* **Axial Course:** The line enters left forehead, left lip, throat hollow, mid-chest, swerves left of the navel, and drops directly between the two ankles.
* **Expressive Energy:** Captures the rhythmic walking stride of Śiva wandering with the skull staff (*Kaṅkāladaṇḍa*).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 17
    {
        "id": "pl_tala_017",
        "study_id": "s_tala_017",
        "title": "Tala #12: Daśatāla Scale (Uttama, Madhyama & Adhama)",
        "caption": "The supreme Ten-Tāla iconometric scale: complete mathematical breakdown of Uttama (124A), Madhyama (120A), and Adhama (116A).",
        "text": """### Tala #12: Daśatāla Scale (Uttama, Madhyama & Adhama)

The **Daśatāla** (Ten Modular Units) scale is the paramount iconometric standard in South Indian bronze casting, reserved exclusively for major cosmic deities and their principal manifestations.

#### Section I: Mathematical Division (*Aṅgula & Yava*)
Measurements are expressed in **Aṅgula . Yava** (where $8\text{ Yavas} = 1\text{ Aṅgula}$, and $12\text{ Aṅgulas} = 1\text{ Tāla}$):

| Anatomical Tier | Uttama (124A) | Madhyama (120A) | Adhama (116A) |
| :--- | :--- | :--- | :--- |
| **Uṣṇīṣa (Crown to Hairline)** | $4.3\text{ (4A 3Y)}$ | $4.0\text{ (4A 0Y)}$ | $4.0\text{ (4A 0Y)}$ |
| **Face (Hairline to Chin)** | $13.1\text{ (13A 1Y)}$ | $13.0\text{ (13A 0Y)}$ | $12.4\text{ (12A 4Y)}$ |
| **Neck (*Gala*)** | $4.7\text{ (4A 7Y)}$ | $4.0\text{ (4A 0Y)}$ | $4.0\text{ (4A 0Y)}$ |
| **Neck to Heart (*Hṛdaya*)** | $13.3\text{ (13A 3Y)}$ | $13.0\text{ (13A 0Y)}$ | $12.4\text{ (12A 4Y)}$ |
| **Heart to Navel (*Nābhi*)** | $13.3\text{ (13A 3Y)}$ | $13.0\text{ (13A 0Y)}$ | $12.4\text{ (12A 4Y)}$ |
| **Navel to Genitals (*Medhra*)** | $13.3\text{ (13A 3Y)}$ | $13.0\text{ (13A 0Y)}$ | $12.4\text{ (12A 4Y)}$ |
| **Thigh (*Ūru*)** | $27.0\text{ (27A 0Y)}$ | $26.0\text{ (26A 0Y)}$ | $25.0\text{ (25A 0Y)}$ |
| **Knee Joint (*Jānu*)** | $4.0\text{ (4A 0Y)}$ | $4.0\text{ (4A 0Y)}$ | $4.0\text{ (4A 0Y)}$ |
| **Lower Leg (*Jaṅghā*)** | $27.0\text{ (27A 0Y)}$ | $26.0\text{ (26A 0Y)}$ | $25.0\text{ (25A 0Y)}$ |
| **Foot Height (*Pāda*)** | $4.0\text{ (4A 0Y)}$ | $4.0\text{ (4A 0Y)}$ | $4.0\text{ (4A 0Y)}$ |
| **TOTAL CANONICAL HEIGHT** | **124 Aṅgulas** | **120 Aṅgulas** | **116 Aṅgulas** |

#### Section II: Canonical Prescriptions
* **Uttama (124 Aṅgulas):** *Śiva*, *Viṣṇu*, *Brahmā*, *Ardhanārīśvara*, *Dattātreya*, *Buddha*, *Jina Mahāvīra*.
* **Madhyama (120 Aṅgulas):** *Umā*, *Lakṣmī*, *Sarasvatī*, *Durgā*, *Bhūdevī*, *Śrīdevī*, *Saptamātṛkās*, *Rāma*.
* **Adhama (116 Aṅgulas):** *Indra*, *Aṣṭa-dikpālas*, *Skanda*, *Vīrabhadra*, *Sūrya*, *Candra*, *Lakṣmaṇa*.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 18
    {
        "id": "pl_tala_018",
        "study_id": "s_tala_018",
        "title": "Tala #13: Navatāla Scale (Uttama, Madhyama & Adhama)",
        "caption": "The Nine-Tāla iconometric scale: complete mathematical breakdown of Uttama (112A), Madhyama (108A), and Adhama (104A).",
        "text": """### Tala #13: Navatāla Scale (Uttama, Madhyama & Adhama)

The **Navatāla** (Nine Modular Units) scale is the canonical baseline for celestial beings, planetary deities, and semi-divine companions.

#### Section I: Mathematical Division (*Aṅgula & Yava*)
Measurements are structured across the three grades ($8\text{ Yavas} = 1\text{ Aṅgula}$):

| Anatomical Tier | Uttama (112A) | Madhyama (108A) | Adhama (104A) |
| :--- | :--- | :--- | :--- |
| **Uṣṇīṣa (Crown to Hairline)** | $4.0\text{ (4A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ |
| **Face (Hairline to Chin)** | $12.0\text{ (12A 0Y)}$ | $12.0\text{ (12A 0Y)}$ | $12.0\text{ (12A 0Y)}$ |
| **Neck (*Gala*)** | $4.0\text{ (4A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $4.0\text{ (4A 0Y)}$ |
| **Neck to Heart (*Hṛdaya*)** | $12.0\text{ (12A 0Y)}$ | $12.0\text{ (12A 0Y)}$ | $11.0\text{ (11A 0Y)}$ |
| **Heart to Navel (*Nābhi*)** | $12.0\text{ (12A 0Y)}$ | $12.0\text{ (12A 0Y)}$ | $11.0\text{ (11A 0Y)}$ |
| **Navel to Genitals (*Medhra*)** | $12.0\text{ (12A 0Y)}$ | $12.0\text{ (12A 0Y)}$ | $11.0\text{ (11A 0Y)}$ |
| **Thigh (*Ūru*)** | $24.0\text{ (24A 0Y)}$ | $24.0\text{ (24A 0Y)}$ | $22.0\text{ (22A 0Y)}$ |
| **Knee Joint (*Jānu*)** | $4.0\text{ (4A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $4.0\text{ (4A 0Y)}$ |
| **Lower Leg (*Jaṅghā*)** | $24.0\text{ (24A 0Y)}$ | $24.0\text{ (24A 0Y)}$ | $22.0\text{ (22A 0Y)}$ |
| **Foot Height (*Pāda*)** | $4.0\text{ (4A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $4.0\text{ (4A 0Y)}$ |
| **TOTAL CANONICAL HEIGHT** | **112 Aṅgulas** | **108 Aṅgulas** | **104 Aṅgulas** |

#### Section II: Canonical Prescriptions
* **Uttama Navatāla (112 Aṅgulas):** Lesser celestial devas, *Navagrahas*, *Garuḍa*, *Manmatha*.
* **Madhyama Navatāla (108 Aṅgulas):** *Apsarases*, celestial nymphs, *Yakṣas*, *Aṣṭa-mūrtis*.
* **Adhama Navatāla (104 Aṅgulas):** *Asuras*, *Siddhas*, *Gandharvas*, and ancestral spirits (*Pitṛs*).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 19
    {
        "id": "pl_tala_019",
        "study_id": "s_tala_019",
        "title": "Tala #14: Aṣṭatāla Scale (Human Forms, Saints & Āḻvārs)",
        "caption": "The Eight-Tāla iconometric scale: complete mathematical breakdown of Uttama (100A), Madhyama (96A), and Adhama (92A) for realized saints.",
        "text": """### Tala #14: Aṣṭatāla Scale (Human Forms, Saints & Āḻvārs)

The **Aṣṭatāla** (Eight Modular Units) scale is codified specifically for realized human beings, spiritual masters, royal donors, and enlightened mystics.

#### Section I: Mathematical Division (*Aṅgula & Yava*)
Linear measurements across the three canonical grades ($8\text{ Yavas} = 1\text{ Aṅgula}$):

| Anatomical Tier | Uttama (100A) | Madhyama (96A) | Adhama (92A) |
| :--- | :--- | :--- | :--- |
| **Uṣṇīṣa (Crown to Hairline)** | $2.4\text{ (2A 4Y)}$ | $2.0\text{ (2A 0Y)}$ | $2.0\text{ (2A 0Y)}$ |
| **Face (Hairline to Chin)** | $11.0\text{ (11A 0Y)}$ | $11.0\text{ (11A 0Y)}$ | $11.0\text{ (11A 0Y)}$ |
| **Neck (*Gala*)** | $3.4\text{ (3A 4Y)}$ | $3.4\text{ (3A 4Y)}$ | $3.0\text{ (3A 0Y)}$ |
| **Neck to Heart (*Hṛdaya*)** | $11.0\text{ (11A 0Y)}$ | $10.4\text{ (10A 4Y)}$ | $10.0\text{ (10A 0Y)}$ |
| **Heart to Navel (*Nābhi*)** | $11.0\text{ (11A 0Y)}$ | $10.4\text{ (10A 4Y)}$ | $10.0\text{ (10A 0Y)}$ |
| **Navel to Genitals (*Medhra*)** | $11.0\text{ (11A 0Y)}$ | $10.4\text{ (10A 4Y)}$ | $10.0\text{ (10A 0Y)}$ |
| **Thigh (*Ūru*)** | $22.0\text{ (22A 0Y)}$ | $21.0\text{ (21A 0Y)}$ | $20.0\text{ (20A 0Y)}$ |
| **Knee Joint (*Jānu*)** | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ |
| **Lower Leg (*Jaṅghā*)** | $22.0\text{ (22A 0Y)}$ | $21.0\text{ (21A 0Y)}$ | $20.0\text{ (20A 0Y)}$ |
| **Foot Height (*Pāda*)** | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ |
| **TOTAL CANONICAL HEIGHT** | **100 Aṅgulas** | **96 Aṅgulas** | **92 Aṅgulas** |

#### Section II: Canonical Prescriptions
* **Application:** Holy saints, the twelve Tamil Vaiṣṇava **Āḻvārs**, the sixty-three Śaiva **Nāyanmārs**, royal donors (such as Chola kings and queens), and temple benefactors.
* **Philosophical Basis:** By retaining 8 Tālas (96 Aṅgulas), the saintly icon reflects mortal biology while possessing the elevated symmetry and serene countenance of liberated beings.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mānasāra."""
    },

    # Plate 20
    {
        "id": "pl_tala_020",
        "study_id": "s_tala_020",
        "title": "Tala #15: Saptatāla Scale (Female Deities, Ṛṣis & Hanumān)",
        "caption": "The Seven-Tāla iconometric scale: complete mathematical breakdown of Uttama (88A), Madhyama (84A), and Adhama (80A).",
        "text": """### Tala #15: Saptatāla Scale (Female Deities, Ṛṣis & Hanumān)

The **Saptatāla** (Seven Modular Units) scale is utilized for venerable ascetics, forest hermits, specialized zoomorphic heroes, and auxiliary female deities.

#### Section I: Mathematical Division (*Aṅgula & Yava*)
Measurements across the three canonical grades ($8\text{ Yavas} = 1\text{ Aṅgula}$):

| Anatomical Tier | Uttama (88A) | Madhyama (84A) | Adhama (80A) |
| :--- | :--- | :--- | :--- |
| **Uṣṇīṣa (Crown to Hairline)** | $1.0\text{ (1A 0Y)}$ | $1.0\text{ (1A 0Y)}$ | $1.0\text{ (1A 0Y)}$ |
| **Face (Hairline to Chin)** | $11.0\text{ (11A 0Y)}$ | $11.0\text{ (11A 0Y)}$ | $11.0\text{ (11A 0Y)}$ |
| **Neck (*Gala*)** | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $2.4\text{ (2A 4Y)}$ |
| **Neck to Heart (*Hṛdaya*)** | $9.0\text{ (9A 0Y)}$ | $9.0\text{ (9A 0Y)}$ | $8.4\text{ (8A 4Y)}$ |
| **Heart to Navel (*Nābhi*)** | $9.0\text{ (9A 0Y)}$ | $9.0\text{ (9A 0Y)}$ | $8.4\text{ (8A 4Y)}$ |
| **Navel to Genitals (*Medhra*)** | $9.0\text{ (9A 0Y)}$ | $9.0\text{ (9A 0Y)}$ | $8.4\text{ (8A 4Y)}$ |
| **Thigh (*Ūru*)** | $20.0\text{ (20A 0Y)}$ | $18.0\text{ (18A 0Y)}$ | $17.0\text{ (17A 0Y)}$ |
| **Knee Joint (*Jānu*)** | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ |
| **Lower Leg (*Jaṅghā*)** | $20.0\text{ (20A 0Y)}$ | $18.0\text{ (18A 0Y)}$ | $17.0\text{ (17A 0Y)}$ |
| **Foot Height (*Pāda*)** | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ | $3.0\text{ (3A 0Y)}$ |
| **TOTAL CANONICAL HEIGHT** | **88 Aṅgulas** | **84 Aṅgulas** | **80 Aṅgulas** |

#### Section II: Canonical Prescriptions
* **Venerable Sages (*Ṛṣis*):** Ascetic masters like *Agastya* Muni, depicted with compact, stocky physiques, pot bellies, and matted hair crowns (*Jaṭā-bhāra*).
* **Hanumān & Vānara Heroes:** The devoted monkey warrior is composed in Saptatāla to balance powerful zoomorphic muscularity with divine humility.
* **Secondary Female Deities:** Certain village and regional goddesses (*Grāmadevatās*).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 21
    {
        "id": "pl_tala_021",
        "study_id": "s_tala_021",
        "title": "Tala #16: Ṣaṭ-tāla Scale (Gaṇeśa, Vāmana & Dwarfs)",
        "caption": "The Six-Tāla iconometric scale: complete mathematical breakdown of Uttama (76A), Madhyama (72A), and Adhama (68A).",
        "text": """### Tala #16: Ṣaṭ-tāla Scale (Gaṇeśa, Vāmana & Dwarfs)

The **Ṣaṭ-tāla** (Six Modular Units) scale governs divine forms characterized by dwarfish stature, broad torsos, and pot bellies (*Tundila*).

#### Section I: Mathematical Division (*Aṅgula & Yava*)
Measurements across the three canonical grades ($8\text{ Yavas} = 1\text{ Aṅgula}$):

| Anatomical Tier | Uttama (76A) | Madhyama (72A) | Adhama (68A) |
| :--- | :--- | :--- | :--- |
| **Uṣṇīṣa (Crown to Hairline)** | $0.4\text{ (0A 4Y)}$ | $0.4\text{ (0A 4Y)}$ | $0.4\text{ (0A 4Y)}$ |
| **Face (Hairline to Chin)** | $9.4\text{ (9A 4Y)}$ | $9.4\text{ (9A 4Y)}$ | $8.4\text{ (8A 4Y)}$ |
| **Neck (*Gala*)** | $3.4\text{ (3A 4Y)}$ | $3.0\text{ (3A 0Y)}$ | $2.4\text{ (2A 4Y)}$ |
| **Neck to Heart (*Hṛdaya*)** | $8.4\text{ (8A 4Y)}$ | $8.0\text{ (8A 0Y)}$ | $7.4\text{ (7A 4Y)}$ |
| **Heart to Navel (*Nābhi*)** | $8.4\text{ (8A 4Y)}$ | $8.0\text{ (8A 0Y)}$ | $7.4\text{ (7A 4Y)}$ |
| **Navel to Genitals (*Medhra*)** | $8.4\text{ (8A 4Y)}$ | $8.0\text{ (8A 0Y)}$ | $7.4\text{ (7A 4Y)}$ |
| **Thigh (*Ūru*)** | $17.0\text{ (17A 0Y)}$ | $16.4\text{ (16A 4Y)}$ | $16.0\text{ (16A 0Y)}$ |
| **Knee Joint (*Jānu*)** | $1.4\text{ (1A 4Y)}$ | $1.0\text{ (1A 0Y)}$ | $1.0\text{ (1A 0Y)}$ |
| **Lower Leg (*Jaṅghā*)** | $17.0\text{ (17A 0Y)}$ | $16.4\text{ (16A 4Y)}$ | $16.0\text{ (16A 0Y)}$ |
| **Foot Height (*Pāda*)** | $1.4\text{ (1A 4Y)}$ | $1.0\text{ (1A 0Y)}$ | $1.0\text{ (1A 0Y)}$ |
| **TOTAL CANONICAL HEIGHT** | **76 Aṅgulas** | **72 Aṅgulas** | **68 Aṅgulas** |

#### Section II: Canonical Prescriptions
* **Images Governed:** *Gaṇeśa* (standing *Nṛtta Gaṇapati* variants), the dwarf avatar *Vāmana*, child forms of *Kumāra*, *Pretas*, and divine dwarfs.
* **Proportional Aesthetic:** The head and trunk dominate the vertical proportion, while limbs are deliberately shortened and robust.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 22
    {
        "id": "pl_tala_022",
        "study_id": "s_tala_022",
        "title": "Tala #17: Pañcatāla Scale (Vināyaka & Dwarf Ganas)",
        "caption": "The Five-Tāla iconometric scale: complete mathematical breakdown of Uttama (64A), Madhyama (60A), and Adhama (56A) for Ganesha images.",
        "text": """### Tala #17: Pañcatāla Scale (Vināyaka & Dwarf Ganas)

The **Pañcatāla** (Five Modular Units) scale holds supreme importance in temple iconography because the beloved elephant-headed deity, **Gaṇeśa (Vināyaka)**, is cast almost universally according to this system.

#### Section I: Mathematical Breakdown — Uttama Pañcatāla (64 Aṅgulas)
The *Uttama* variety is standard across South Indian bronze ateliers ($8\text{ Yavas} = 1\text{ Aṅgula}$):
* **Mastakam (Skull apex to hairline):** $2.0\text{ Aṅgulas}$
* **Face (Hairline to chin):** $12.0\text{ Aṅgulas}$ (provides ample vertical span for the elephant temples and trunk base)
* **Neck (*Gala*):** $4.0\text{ Aṅgulas}$
* **Neck to Heart (*Hṛdaya*):** $9.0\text{ Aṅgulas}$
* **Heart to Navel (*Nābhi*):** $9.0\text{ Aṅgulas}$ (expansive pot-belly curvature)
* **Navel to Genitals (*Medhra*):** $9.0\text{ Aṅgulas}$
* **Thigh (*Ūru*):** $6.4\text{ Aṅgulas}$
* **Knee Joint (*Jānu*):** $3.0\text{ Aṅgulas}$
* **Lower Leg (*Jaṅghā*):** $6.4\text{ Aṅgulas}$
* **Foot Height (*Pāda*):** $3.0\text{ Aṅgulas}$
* **TOTAL UTTAMA HEIGHT:** **64 Aṅgulas**

#### Section II: Canonical Grades & Applications
* **Canonical Totals:** *Uttama* = 64 Aṅgulas; *Madhyama* = 60 Aṅgulas; *Adhama* = 56 Aṅgulas.
* **Deities Prescribed:** *Gaṇeśa* (seated *Āsīna* and standing *Sthānaka*), youthful boys (*Bālas*), hunchbacks (*Kubjas*), divine dwarf attendants (*Pramatha Gaṇas*), and the sacred bull (*Nandi* in anthropomorphic form).

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mānasāra."""
    },

    # Plate 23
    {
        "id": "pl_tala_023",
        "study_id": "s_tala_023",
        "title": "Tala #18: Catuṣ-tāla Scale (Bhūta Gaṇas & Elementals)",
        "caption": "The Four-Tāla iconometric scale: complete mathematical breakdown of Uttama (52A), Madhyama (48A), and Adhama (44A) for Bhūta Gaṇas.",
        "text": """### Tala #18: Catuṣ-tāla Scale (Bhūta Gaṇas & Elementals)

The **Catuṣ-tāla** (Four Modular Units) scale is designed for grotesque, comical, and elemental spirits who accompany Lord Śiva as his divine entourage (**Bhūta Gaṇas**).

#### Section I: Mathematical Breakdown — Uttama Catuṣ-tāla (52 Aṅgulas)
The *Uttama* scale is the standard working model in traditional treatises ($8\text{ Yavas} = 1\text{ Aṅgula}$):
* **Mastakam (Skull apex to hairline):** $1.0\text{ Aṅgula}$
* **Face (Hairline to chin):** $12.0\text{ Aṅgulas}$ (dominant, expressive mask with bulging eyes and fangs)
* **Neck (*Gala*):** $3.0\text{ Aṅgulas}$
* **Neck to Heart (*Hṛdaya*):** $6.0\text{ Aṅgulas}$
* **Heart to Navel (*Nābhi*):** $5.0\text{ Aṅgulas}$
* **Navel to Genitals (*Medhra*):** $8.0\text{ Aṅgulas}$
* **Thigh (*Ūru*):** $5.4\text{ Aṅgulas}$
* **Knee Joint (*Jānu*):** $3.0\text{ Aṅgulas}$
* **Lower Leg (*Jaṅghā*):** $5.4\text{ Aṅgulas}$
* **Foot Height (*Pāda*):** $3.0\text{ Aṅgulas}$
* **TOTAL UTTAMA HEIGHT:** **52 Aṅgulas**

#### Section II: Canonical Grades & Iconographic Meaning
* **Canonical Totals:** *Uttama* = 52 Aṅgulas; *Madhyama* = 48 Aṅgulas; *Adhama* = 44 Aṅgulas.
* **Sculptural Purpose:** The miniature torso and squat limbs produce an intensely caricatured, goblin-like anatomy, emphasizing grotesque buoyancy (*Hāsya Rasa*) as they dance, play drums, and support the pedestals of supreme deities.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 24
    {
        "id": "pl_tala_024",
        "study_id": "s_tala_024",
        "title": "Tala #19: Detailed Measurements — Head & Face (Uttama Daśatāla)",
        "caption": "Exacting linear vertical and horizontal dimensions of the head, face, hairline, and neck in the Uttama Daśatāla (124A) canon.",
        "text": """### Tala #19: Detailed Measurements — Head & Face (Uttama Daśatāla)

In the supreme **Uttama Daśatāla** scale (total height $124\text{ Aṅgulas}$ excluding pedestal), the head and neck constitute exactly **$21.7\text{ Aṅgulas}$**, subdivided with geometric precision.

#### Section I: Vertical Linear Heights (*Mānotpatti*)
* **1a. Uṣṇīṣa to Mūrdhnānta:** $1.3\text{ Aṅgulas}$ (apex of crown to top of cranial dome).
* **1b. Mūrdhnānta to Keśānta:** $3.0\text{ Aṅgulas}$ (cranial dome to forehead hairline).
  * *Combined Cranial Height:* $4.3\text{ Aṅgulas}$.
* **II. Keśānta to Netrānta:** $4.3\text{ Aṅgulas}$ (hairline to outer corner of eyes).
* **III. Netrānta to Nāsānta:** $4.3\text{ Aṅgulas}$ (eye level to base/tip of nose).
* **IV. Nāsānta to Cibukānta:** $4.3\text{ Aṅgulas}$ (base of nose to tip of chin).
  * *Total Face Length (Hairline to Chin):* $13.1\text{ Aṅgulas}$.
* **V. Gala (Neck):** $4.3\text{ Aṅgulas}$ (chin to *hikkā-sūtra*, the suprasternal notch).

#### Section II: Horizontal Breadths
* **Width of Face:** $12.0\text{ Aṅgulas}$ ($1\text{ Tāla}$).
* **Width of Neck (Top/Middle):** $9.0\text{ Aṅgulas}$.
* **Width of Neck (Base at Clavicle):** $9.4\text{ Aṅgulas}$.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 25
    {
        "id": "pl_tala_025",
        "study_id": "s_tala_025",
        "title": "Tala #20: Detailed Measurements — Torso & Chest (Uttama Daśatāla)",
        "caption": "Linear heights and horizontal widths of the chest, nipples, upper abdomen, waist, and pelvic girdle in Uttama Daśatāla.",
        "text": """### Tala #20: Detailed Measurements — Torso & Chest (Uttama Daśatāla)

The torso in the **Uttama Daśatāla** scale ($124\text{ Aṅgulas}$) divides vertically into three equal tiers of **$13.3\text{ Aṅgulas}$** ($13\text{ Aṅgulas } 3\text{ Yavas}$), totaling **$40.1\text{ Aṅgulas}$**.

#### Section I: Vertical Linear Measurements
* **I. Gala / Hikkā to Hṛdaya:** $13.3\text{ Aṅgulas}$ (suprasternal notch to heart/nipple line).
* **II. Hṛdaya to Nābhi:** $13.3\text{ Aṅgulas}$ (nipple line to center of navel).
* **III. Nābhi to Medhrāgra:** $13.3\text{ Aṅgulas}$ (navel to pubic crest / base of genitals).

#### Section II: Horizontal Widths
* **I. Shoulder Span (Across Deltoids):** $40.4\text{ Aṅgulas}$.
* **II. Chest Width at Armpits (*Kakṣa*):** $22.0\text{ Aṅgulas}$.
* **III. Chest Width at Nipples (*Stana-sūtra*):** $20.4\text{ Aṅgulas}$.
* **IV. Width at Lower Heart / Ribcage:** $18.4\text{ Aṅgulas}$.
* **V. Width at Upper Abdomen:** $18.4\text{ Aṅgulas}$.
* **VI. Width at Narrowest Waist (*Madhyama*):** $16.0\text{ Aṅgulas}$.
* **VII. Width across Pelvic Girdle (*Kaṭi*):** $18.4\text{ Aṅgulas}$.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mayamata."""
    },

    # Plate 26
    {
        "id": "pl_tala_026",
        "study_id": "s_tala_026",
        "title": "Tala #21: Detailed Measurements — Arm Dimensions (Uttama Daśatāla)",
        "caption": "Vertical lengths and horizontal breadths of the upper arm, elbow, forearm, wrist, and hand in Uttama Daśatāla.",
        "text": """### Tala #21: Detailed Measurements — Arm Dimensions (Uttama Daśatāla)

The arm in the **Uttama Daśatāla** scale ($124\text{ Aṅgulas}$) is proportioned to reach gracefully down to the upper thigh (*Ājānubāhu*), expressing sovereign divine authority.

#### Section I: Vertical Linear Lengths
* **I. Shoulder / Hikkā level to Elbow (*Kūrpara*):** $27.0\text{ Aṅgulas}$.
* **II. Elbow Joint Span (*Kūrpara-deśa*):** $4.0\text{ Aṅgulas}$.
* **III. Forearm (*Prakoṣṭha*):** $21.0\text{ Aṅgulas}$.
* **IV. Hand (*Kara* — Wrist to tip of middle finger):** $13.4\text{ Aṅgulas}$.

#### Section II: Horizontal Breadths
* **I. Upper Arm Width at Shoulder:** $9.0\text{ Aṅgulas}$.
* **II. Elbow Width:** $2.0\text{ Aṅgulas}$.
* **III. Forearm Width:** $5.4\text{ Aṅgulas}$.
* **IV. Wrist Width (*Maṇibandha*):** $3.4\text{ Aṅgulas}$.
* **V. Palm Breadth at Knuckles:** $5.4\text{ Aṅgulas}$.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 27
    {
        "id": "pl_tala_027",
        "study_id": "s_tala_027",
        "title": "Tala #22: Detailed Measurements — Leg Dimensions (Uttama Daśatāla)",
        "caption": "Vertical lengths and horizontal thicknesses of the thighs, knees, shins, ankles, and feet in Uttama Daśatāla.",
        "text": """### Tala #22: Detailed Measurements — Leg Dimensions (Uttama Daśatāla)

The lower limbs in the **Uttama Daśatāla** canon ($124\text{ Aṅgulas}$) provide the majestic architectural base of the bronze image, totaling exactly **$62\text{ Aṅgulas}$** from the pubic crest to the ground.

#### Section I: Vertical Linear Lengths
* **I. Thigh (*Ūru* — Groin to upper knee):** $27.0\text{ Aṅgulas}$.
* **II. Knee Joint Height (*Jānu*):** $4.0\text{ Aṅgulas}$.
* **III. Lower Leg / Shin (*Jaṅghā* — Knee to ankle):** $27.0\text{ Aṅgulas}$.
* **IV. Foot Height (*Pāda* — Ankle to sole):** $4.0\text{ Aṅgulas}$.
* *Total Leg Height:* $27 + 4 + 27 + 4 = 62\text{ Aṅgulas}$ (exactly half the total $124\text{ Aṅgula}$ height).

#### Section II: Horizontal Widths
* **I. Upper Thigh Width:** $13.4\text{ Aṅgulas}$.
* **II. Mid-Thigh Width:** $12.0\text{ Aṅgulas}$.
* **III. Width at Knee (*Jānumaṇḍala*):** $8.0\text{ Aṅgulas}$.
* **IV. Width at Maximum Calf Muscle:** $9.0\text{ Aṅgulas}$.
* **V. Width at Ankle (*Gulpha*):** $4.4\text{ Aṅgulas}$.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 28
    {
        "id": "pl_tala_028",
        "study_id": "s_tala_028",
        "title": "Tala #23: Specific Divinities — Śiva (Uttama Daśatāla)",
        "caption": "Canonical iconometric profile of Lord Śiva in Samapāda Sthānaka under the Uttama Daśatāla (124A) canon according to Śaiva Āgamas.",
        "text": """### Tala #23: Specific Divinities — Śiva (Uttama Daśatāla)

The iconometric representation of **Lord Śiva** in the South Indian bronze tradition represents the ultimate realization of cosmic sovereignty, sculpted in the **Uttama Daśatāla** scale ($124\text{ Aṅgulas}$).

#### Section I: Samapāda Sthānaka (The Sovereign Erect Posture)
* **Postural Equilibrium:** The physical body is held strictly vertical without lateral deflection. Weight is distributed with absolute mathematical symmetry across both feet (*Samapāda*).
* **The Madhyasūtra Plumb Line:** Drops cleanly through the center of the crescent moon (*Candrakalā*), matted hair crown (*Jaṭāmukuṭa*), third eye (*Trinetra*), nose bridge, chin cleft, chest center, navel, genitals, and lands midway between the two heels.

#### Section II: Key Iconometric Dimensions (*Aṅgula . Yava*)
* **Jaṭāmukuṭa (Crown Height):** $14.0\text{ Aṅgulas}$.
* **Cranial Dome & Hairline:** $4.3\text{ Aṅgulas}$.
* **Face Length:** $13.1\text{ Aṅgulas}$ (forehead $4.3$, nose $4.3$, chin $4.3$).
* **Torso Vertical Tiers:** Neck to heart = $13.3$; heart to navel = $13.3$; navel to groin = $13.3$.
* **Shoulder Breadth:** $44.0\text{ Aṅgulas}$ across primary upper shoulders.
* **Lower Limbs:** Thigh = $27.0\text{ Aṅgulas}$; knee = $4.0\text{ Aṅgulas}$; shin = $27.0\text{ Aṅgulas}$; foot height = $4.0\text{ Aṅgulas}$.
* **Total Canonical Height:** **124 Aṅgulas**.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 29
    {
        "id": "pl_tala_029",
        "study_id": "s_tala_029",
        "title": "Tala #24: Specific Divinities — Viṣṇu (Vaiṣṇava Āgama Uttama Daśatāla)",
        "caption": "Canonical iconometric profile of Lord Viṣṇu in Uttama Daśatāla (124A) according to Vaikhānasa and Pāñcarātra Āgamic texts.",
        "text": """### Tala #24: Specific Divinities — Viṣṇu (Vaiṣṇava Āgama Uttama Daśatāla)

The iconometry of **Lord Viṣṇu** is codified in the **Uttama Daśatāla** scale ($124\text{ Aṅgulas}$) according to the orthodox injunctions of the *Vaikhānasa* and *Pāñcarātra Āgamas*.

#### Section I: Philosophical & Sculptural Nuances
While Śiva and Viṣṇu share the fundamental $124\text{ Aṅgula}$ vertical canon, Vaiṣṇava texts introduce distinct iconographic modifications:
* **Kirīṭamukuṭa (Cylindrical Crown):** High conical or cylindrical crown measuring $14\text{ to }16\text{ Aṅgulas}$, richly ornamented with jewel bands (*Ratnapaṭṭa*).
* **Śrīvatsa Mark:** Positioned on the right breast, exactly $1.5\text{ Aṅgulas}$ from the nipple line.
* **Fourfold Arm Layout (*Caturbhuja*):** The upper rear arms (*Para-hasta*) holding the discus (*Cakra*) and conch (*Śaṅkha*) arise from the shoulder level with an outward clearance of $4\text{ to }6\text{ Aṅgulas}$ from the *Bāhusūtra*.

#### Section II: Standard Linear Breakdown
* **Head & Crown:** Crown = $14.0\text{ Aṅgulas}$; cranial dome = $4.3\text{ Aṅgulas}$; face = $13.1\text{ Aṅgulas}$; neck = $4.3\text{ Aṅgulas}$.
* **Torso:** Clavicle to heart = $13.3\text{ Aṅgulas}$; heart to navel = $13.3\text{ Aṅgulas}$; navel to groin = $13.3\text{ Aṅgulas}$.
* **Limbs:** Thighs = $27.0\text{ Aṅgulas}$; knees = $4.0\text{ Aṅgulas}$; shins = $27.0\text{ Aṅgulas}$; feet = $4.0\text{ Aṅgulas}$.
* **Total Height:** **124 Aṅgulas**.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Vaikhānasa Āgama."""
    },

    # Plate 30
    {
        "id": "pl_tala_030",
        "study_id": "s_tala_030",
        "title": "Tala #25: Specific Divinities — Skanda / Murugan (Kaumāra Samaya)",
        "caption": "Canonical status of Skanda / Murugan: Uttama Daśatāla (124A) as supreme presiding deity versus Adhama Daśatāla (116A) as Parivāra Deva.",
        "text": """### Tala #25: Specific Divinities — Skanda / Murugan (Kaumāra Samaya)

The iconometry of **Skanda / Murugan** presents a profound theological distinction in South Indian temple architecture depending on temple hierarchy.

#### Section I: Parivāra Deva vs. Pradhāna Mūrti
* **In Śaiva Temples (Parivāra Deva):** When Skanda is installed as an attendant or subsidiary divinity surrounding the central Śiva shrine, he is sculpted in **Adhama Daśatāla (116 Aṅgulas)** to preserve the cosmic hierarchy of the presiding Lord.
* **In Kaumāra Temples (Pradhāna Mūrti):** In temples dedicated exclusively to Murugan (such as the sacred *Āṟupadaivīḍu* in Tamil Nadu), he is the supreme sovereign divinity. Under the authority of the **Kaumāra Samaya Śāstra**, his image must be fashioned in the full **Uttama Daśatāla (124 Aṅgulas)**, identical to Śiva, Viṣṇu, and Brahmā.

#### Section II: Key Iconometric Dimensions in Uttama Daśatāla
* **Kiraṇamukuṭa / Coronet:** Height = $21.0\text{ to }24.0\text{ Aṅgulas}$.
* **Face & Neck:** Youthful oval countenance = $13.0\text{ Aṅgulas}$; neck = $4.0\text{ Aṅgulas}$.
* **Torso:** Chest breadth = $40.4\text{ Aṅgulas}$; waist breadth = $16.0\text{ Aṅgulas}$.
* **Limbs:** Thigh = $27.0\text{ Aṅgulas}$; shin = $27.0\text{ Aṅgulas}$; knee and foot = $4.0\text{ Aṅgulas}$ each.
* **Total Height:** **124 Aṅgulas**.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kaumāra Samaya Śāstra."""
    },

    # Plate 31
    {
        "id": "pl_tala_031",
        "study_id": "s_tala_031",
        "title": "Tala #26: Specific Divinities — Śakti / Female Deities (Madhyama Daśatāla)",
        "caption": "Feminine iconometry in Madhyama Daśatāla (120A): bosom curvature, pelvic breadth, and the canonical rule of one-tier reduction.",
        "text": """### Tala #26: Specific Divinities — Śakti / Female Deities (Madhyama Daśatāla)

Female divinities (**Śakti**) in classical South Indian art are governed by specialized iconometric canons that harmonize divine majesty with feminine grace.

#### Section I: The Rule of One-Tier Reduction
* **The Canonical Principle:** In Hindu temple iconography, female consorts and goddesses are sculpted in a scale that is exactly **one tier lower** than their male counterparts.
* **Application:** While male trinity divinities (*Śiva*, *Viṣṇu*) are sculpted in *Uttama Daśatāla* ($124\text{ Aṅgulas}$), their supreme consorts (*Pārvatī*, *Lakṣmī*, *Sarasvatī*) are sculpted in **Madhyama Daśatāla (120 Aṅgulas)**.
* **Incarnational Alignment:** Royal human avatars of Viṣṇu (such as *Śrī Rāma*) are likewise composed in *Madhyama Daśatāla (120 Aṅgulas)*.

#### Section II: Linear Proportions of the Devi (120 Aṅgulas)
* **Kāraṇḍamukuṭa (Basket Crown):** $17.0\text{ to }31.0\text{ Aṅgulas}$.
* **Face Length:** $13.0\text{ Aṅgulas}$.
* **Neck Height:** $4.0\text{ Aṅgulas}$.
* **Torso Vertical Tiers:**
  * Neck to nipple line = $13.0\text{ Aṅgulas}$.
  * Nipple to navel = $13.0\text{ Aṅgulas}$.
  * Navel to genital base = $13.0\text{ Aṅgulas}$.
* **Lower Limbs:**
  * Thigh (*Ūru*) = $26.0\text{ Aṅgulas}$.
  * Knee (*Jānu*) = $4.0\text{ Aṅgulas}$.
  * Shin (*Jaṅghā*) = $26.0\text{ Aṅgulas}$.
  * Foot (*Pāda*) = $4.0\text{ Aṅgulas}$.
* **Total Canonical Height:** **120 Aṅgulas**.

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 32
    {
        "id": "pl_tala_032",
        "study_id": "s_tala_032",
        "title": "Tala #27: Specific Divinities — Male Deities (Adhama Daśatāla 116A)",
        "caption": "Complete linear measurement table for Indra, Dikpālas, Sūrya, Candra, and subsidiary male deities in Adhama Daśatāla (116A).",
        "text": """### Tala #27: Specific Divinities — Male Deities (Adhama Daśatāla 116A)

The **Adhama Daśatāla** (116 Aṅgulas) scale is the canonical system for guardian divinities, direction regents, planetary luminaries, and heroic companions.

#### Section I: Divinities Prescribed
* **Guardian Regents & Gods:** *Indra*, *Agni*, *Yama*, *Nirṛti*, *Varuṇa*, *Vāyu*, *Kubera*, *Īśāna* (*Aṣṭa-dikpālas*).
* **Luminaries & Warriors:** *Sūrya*, *Candra*, *Aśvins*, *Caṇḍikeśvara*, *Vīrabhadra*, *Kṣetrapālas*, *Dvādaśa Ādityas*, *Ekādaśa Rudras*.
* **Heroic Companions:** *Lakṣmaṇa*, *Bhrgu*, and *Mārkaṇḍeya*.

#### Section II: Exact Linear Measurement Table (Total = 116 Aṅgulas)
Measurements expressed in **Aṅgula - Yava** ($8\text{ Yavas} = 1\text{ Aṅgula}$):
* **Top of head to hairline (*Uṣṇīṣa*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Hairline to eye level:** $4\text{ Aṅgulas } 4\text{ Yavas}$ ($4.4$)
* **Eye level to base of nostril:** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Nostril to chin edge:** $3\text{ Aṅgulas } 4\text{ Yavas}$ ($3.4$)
* **Fleshy underpart of chin:** $0\text{ Aṅgulas } 4\text{ Yavas}$ ($0.4$)
  * *Total Face Length:* $12\text{ Aṅgulas } 4\text{ Yavas}$ ($12.4$)
* **Neck Height (*Gala*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Base of neck to heart (*Hṛdaya*):** $12\text{ Aṅgulas } 4\text{ Yavas}$ ($12.4$)
* **Heart to navel (*Nābhi*):** $12\text{ Aṅgulas } 4\text{ Yavas}$ ($12.4$)
* **Navel to genital zone (*Medhra*):** $12\text{ Aṅgulas } 4\text{ Yavas}$ ($12.4$)
* **Length of thigh (*Ūru*):** $25\text{ Aṅgulas } 0\text{ Yavas}$ ($25.0$)
* **Knee Joint (*Jānu*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Lower leg / shin (*Jaṅghā*):** $25\text{ Aṅgulas } 0\text{ Yavas}$ ($25.0$)
* **Foot height (*Pāda*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **TOTAL CANONICAL HEIGHT:** **116 Aṅgulas** ($116.0$)

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Mayamata."""
    },

    # Plate 33
    {
        "id": "pl_tala_033",
        "study_id": "s_tala_033",
        "title": "Tala #28: Specific Divinities — Female Deities (Adhama Daśatāla 116A)",
        "caption": "Complete linear measurement table for female consorts of Madhyama Daśatāla deities in Adhama Daśatāla (116A).",
        "text": """### Tala #28: Specific Divinities — Female Deities (Adhama Daśatāla 116A)

In adherence to the rule of proportional scale reduction, female divinities who serve as consorts or attendants to male deities cast in *Madhyama Daśatāla* ($120\text{ Aṅgulas}$) are sculpted in **Adhama Daśatāla (116 Aṅgulas)**.

#### Section I: Canonical Applications
* **Deities Cast:** Consorts of *Śrī Rāma* (*Sītādevī*), consorts of *Indra* (*Śacīdevī*), companions of *Sūrya* (*Saṃjñā* and *Chāyā*), and attendant Śaktis.
* **Aesthetic Quality:** Provides slender, graceful facial features and refined neck contours while maintaining anatomical harmony with the accompanying male icon.

#### Section II: Exact Linear Measurement Table (Total = 116 Aṅgulas)
Measurements expressed in **Aṅgula - Yava** ($8\text{ Yavas} = 1\text{ Aṅgula}$):
* **Top of head to hairline (*Uṣṇīṣa*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Hairline to eye level:** $4\text{ Aṅgulas } 2\text{ Yavas}$ ($4.2$)
* **Eye level to base of nostril:** $4\text{ Aṅgulas } 2\text{ Yavas}$ ($4.2$)
* **Nostril to bottom edge of chin:** $4\text{ Aṅgulas } 2\text{ Yavas}$ ($4.2$)
  * *Total Face Length:* $12\text{ Aṅgulas } 6\text{ Yavas}$ ($12.6$)
* **Height of neck (*Gala*):** $3\text{ Aṅgulas } 6\text{ Yavas}$ ($3.6$)
* **Base of neck to chest (*Hṛdaya*):** $12\text{ Aṅgulas } 4\text{ Yavas}$ ($12.4$)
* **Chest to navel (*Nābhi*):** $12\text{ Aṅgulas } 4\text{ Yavas}$ ($12.4$)
* **Navel to genital zone (*Medhra*):** $12\text{ Aṅgulas } 4\text{ Yavas}$ ($12.4$)
* **Length of thigh (*Ūru*):** $25\text{ Aṅgulas } 0\text{ Yavas}$ ($25.0$)
* **Knee Joint (*Jānu*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Length of leg / shin (*Jaṅghā*):** $25\text{ Aṅgulas } 0\text{ Yavas}$ ($25.0$)
* **Foot height (*Pāda*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **TOTAL CANONICAL HEIGHT:** **116 Aṅgulas** ($116.0$)

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },

    # Plate 34
    {
        "id": "pl_tala_034",
        "study_id": "s_tala_034",
        "title": "Tala #29: Specific Divinities — Navārdhatāla Scale (114 Aṅgulas)",
        "caption": "The Nine-and-a-Half Tāla scale (114A): complete linear measurement table for planetary gods (Navagrahas), Yakṣas, and Garuḍa.",
        "text": """### Tala #29: Specific Divinities — Navārdhatāla Scale (114 Aṅgulas)

In the Vaiṣṇava and Śaiva Āgamas, an intermediate nine-and-a-half Tāla scale designated as **Navārdhatāla** ($9\frac{1}{2}\text{ Tāla} = 114\text{ Aṅgulas}$) precedes the standard Navatāla canon.

#### Section I: Canonical Applications
According to *Vaikhānasa Āgama* and *Kāśyapa Śilpa Śāstra*, the following divine forms are prescribed in **Navārdhatāla**:
* **Planetary Deities (*Navagrahas*):** *Budha*, *Guru* (Bṛhaspati), *Śukra*, *Ketu*, *Sūrya*, and *Candra*.
* **Vedic & Celestial Beings:** *Nirṛti*, the *Aṣṭa Vasus*, divine *Yakṣas*, and the avian mount *Garuḍa*.

#### Section II: Exact Linear Measurement Table (Total = 114 Aṅgulas)
Measurements expressed in **Aṅgula - Yava** ($8\text{ Yavas} = 1\text{ Aṅgula}$):
* **Head / Cranial Crown (*Uṣṇīṣa*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Face Length (Hairline to Chin):** $12\text{ Aṅgulas } 2\text{ Yavas}$ ($12.2$)
* **Neck Height (*Gala*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Neck to Heart level (*Hṛdaya*):** $12\text{ Aṅgulas } 2\text{ Yavas}$ ($12.2$)
* **Heart to Navel level (*Nābhi*):** $12\text{ Aṅgulas } 2\text{ Yavas}$ ($12.2$)
* **Navel to Genital level (*Medhra*):** $12\text{ Aṅgulas } 2\text{ Yavas}$ ($12.2$)
* **Length of Thigh (*Ūru*):** $24\text{ Aṅgulas } 4\text{ Yavas}$ ($24.4$)
* **Knee Joint (*Jānu*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **Length of Leg / Shin (*Jaṅghā*):** $24\text{ Aṅgulas } 4\text{ Yavas}$ ($24.4$)
* **Height of Foot (*Pāda*):** $4\text{ Aṅgulas } 0\text{ Yavas}$ ($4.0$)
* **TOTAL CANONICAL HEIGHT:** **114 Aṅgulas** ($114.0$)

Source: Indian Iconography, Prof. S.K. Ramachandra Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Vaikhānasa Āgama."""
    }
]

def main():
    print(f"Beginning curation of all {len(TALA_PLATES)} Tala plates (Series 3)...")

    # 1. Update PostgreSQL (Supabase) via get_db()
    print("\n--- Phase 1: Updating PostgreSQL Database ---")
    pg_conn = get_db()
    for idx, p in enumerate(TALA_PLATES):
        plate_id = p["id"]
        study_id = p["study_id"]
        title = p["title"]
        caption = p["caption"]
        cleaned_text = p["text"].strip()

        # Update slide
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?, updated_at = NOW()
            WHERE id = ?
        """, (title, caption, cleaned_text, plate_id))

        # Update parent study title
        pg_conn.execute("""
            UPDATE studies
            SET title = ?
            WHERE id = ?
        """, (title, study_id))
        print(f"  [PG] Plate {idx+1:02d} ({plate_id}): {title} updated.")
    pg_conn.commit()
    print("PostgreSQL update successfully committed!")

    # 2. Update DuckDB
    print("\n--- Phase 2: Updating DuckDB Database ---")
    duck_conn = duckdb.connect(DB_FILE)
    for idx, p in enumerate(TALA_PLATES):
        plate_id = p["id"]
        study_id = p["study_id"]
        title = p["title"]
        caption = p["caption"]
        cleaned_text = p["text"].strip()

        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (title, caption, cleaned_text, plate_id))

        duck_conn.execute("""
            UPDATE studies
            SET title = ?
            WHERE id = ?
        """, (title, study_id))
        print(f"  [DuckDB] Plate {idx+1:02d} ({plate_id}): {title} updated.")
    duck_conn.close()
    print("DuckDB update successfully committed!")

    print("\nAll 34 Tala plates successfully curated, cleansed, enriched, and synchronized across PG and DuckDB!")

if __name__ == "__main__":
    main()
