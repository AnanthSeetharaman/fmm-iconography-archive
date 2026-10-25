"""
Curate Batch 3 (Plates 17 to 24) for both Panchaloha Primer (Series 1) and Mythics (Series 5).
Ensures proper markdown linebreaks, structured headings, canonical Shilpa Shastra scholarship,
clean titles, markdown tables, and complete elimination of 5 MM / FIV M M watermarks.
Updates both PostgreSQL and DuckDB directly without container builds.
"""
import sys
import os
import duckdb

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from database import get_db

# ==============================================================================
# PANCHALOHA PRIMER (SERIES 1) — BATCH 3 (PLATES 17 TO 24)
# ==============================================================================
PRIMER_BATCH3 = [
    {
        "id": "pl_primer_017",
        "study_id": "s_primer_011",
        "title": "Panchaloha Primer #11: Iconography Timeline — Weapons: Śaṅkha & Cakra (Conch & Discus)",
        "caption": "Temporal evolution of Viṣṇu's principal emblems—the conch (Śaṅkha) and discus (Cakra)—held in Kartarīmukha hasta across dynastic epochs.",
        "text": """### Pañcaloha Primer #11: Iconography Timeline — Āyudhas: Śaṅkha & Cakra (Conch & Discus)

In classical South Indian sacred bronzes, the divine emblems (*Āyudhas*) held in secondary hands provide definitive chronological benchmarks. For Vaiṣṇava imagery, the **Śaṅkha** (conch shell, *Pāñcajanya*) and **Cakra** (discus, *Sudarśana*) held between the index and middle fingers in the *Kartarīmukha* hand gesture exhibit a clear, documented developmental trajectory.

#### Section I: Dynastic Stylistic Development

| Dynastic Epoch | Cakra (Discus) Orientation & Form | Śaṅkha (Conch) Characteristics | Flame Finials (*Jvālā*) |
| :--- | :--- | :--- | :--- |
| **Early Chalukya** (6th–8th C.) | Flat wheel held edge-on toward spectator; broad hub without flames | Naturalistic marine shell; held vertically with tip pointing downward | Minimal or absent; smooth utilitarian contours |
| **Pallava** (7th–9th C.) | Oriented nearly edge-on (10°–20° tilt); simple central hub; naturalistic rim | Graceful naturalistic conch held horizontally or slightly tilted; delicate spiral | Small, subtle flame tongues emerging from top and lateral points |
| **Early Chola** (10th–11th C.) | Angled decisively at approximately 45 degrees; dynamic sense of spinning | Slender, beautifully proportioned conch with crisp spiral ridges | Elegant, refined flame tongues (*Triratha*) balancing the rim |
| **Later Chola** (12th–13th C.) | Frontal presentation; wheel faces the spectator directly; ornate lotus hub | Highly stylized shell; central body adorned with pearl strings | Prominent lateral flame sprays and streaming silk ribbons (*Paṭṭa*) |
| **Vijayanagara** (14th–16th C.) | Completely flat, stylized wheel with elaborate multi-tiered flame clusters | Heavy stylized conch engulfed in ornate cast flame brackets | Towering baroque flames with thick cast support struts to hands |

#### Section II: Theological Significance
* **Sudarśana Cakra:** Represents the cosmic mind, the wheel of time (*Kālacakra*), and the luminous solar weapon of supreme protection that destroys ignorance.
* **Pāñcajanya Śaṅkha:** Represents the primordial sound (*Nāda-Brahma*), cosmic space (*Ākāśa*), and the divine breath that awakens the dormant universe.

Source: C. Sivaramamurti, South Indian Bronzes, Lalit Kalā Series; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_018",
        "study_id": "s_primer_012",
        "title": "Panchaloha Primer #12: Iconography Timeline — Weapons: Śūla & Paraśu (Trident & Battle Axe)",
        "caption": "Chronological evolution of Śiva's foundational emblems—the trident (Śūla/Triśūla) and battle-axe (Paraśu)—across historical South Indian schools.",
        "text": """### Pañcaloha Primer #12: Iconography Timeline — Weapons: Śūla & Paraśu (Trident & Battle Axe)

In the iconography of Śaiva sacred bronzes, weapons are typically presented grasped between the extended index and middle fingers in the *Kartarīmukha* hasta. This plate details the temporal evolution of two quintessential emblems of Śiva: the **Śūla** (trident) and the **Paraśu** (battle-axe).

#### Section I: Morphological Evolution Across Dynasties

| Dynastic Epoch | Śūla (Trident) Prongs & Socket | Paraśu (Battle-Axe) Blade & Haft |
| :--- | :--- | :--- |
| **Pallava** (7th–9th C.) | Outer prongs form an almost closed, circular contour; central spike is relatively short; plain tubular socket | Naturalistic battle-axe; straight wooden-style haft; gently curved, functional cutting edge |
| **Early Chola** (10th–11th C.) | Outer prongs open gracefully into a lyriform curve; central blade becomes taller and sharper; delicate lotus socket (*Padma-pīṭha*) | Blade becomes slightly barrel-shaped; junction between blade and shaft reinforced with delicate beaded rings |
| **Later Chola** (12th–13th C.) | Prongs become widely splayed and more elongated; lateral flame flourishes emerge from prong tips | Blade widens with pronounced crescent flare; socket adorned with scrolling foliage tendrils |
| **Vijayanagara** (14th–16th C.) | Heavy, stylized trident with multiple barbed prongs engulfed in stiff flame bursts; heavy crossbar flanges | Elaborate, ornate axe blade engulfed in baroque flame crests; heavy faceted shaft with finials |

#### Section II: Canonical Symbolism
* **Śūla / Triśūla:** The three prongs embody the threefold cosmic powers: *Icchā-śakti* (divine will), *Jñāna-śakti* (divine wisdom), and *Kriyā-śakti* (divine action), as well as transcendence over the three Guṇas (*Sattva*, *Rajas*, *Tamas*).
* **Paraśu:** The divine battle-axe cuts through mortal attachments, karmic fetters, and the illusory veil of ego (*Ahaṅkāra*).

Source: C. Sivaramamurti, South Indian Bronzes, Lalit Kala Series; Kāśyapa Śilpa Śāstra; Mayamata."""
    },
    {
        "id": "pl_primer_019",
        "study_id": "s_primer_013",
        "title": "Panchaloha Primer #13: Iconography Timeline — Gadā & Śrīvatsa (Divine Mace & Auspicious Mark)",
        "caption": "Evolution of Viṣṇu's mace (Gadā) and the sacred chest emblem (Śrīvatsa) serving as critical diagnostic markers for bronze dating.",
        "text": """### Panchaloha Primer #13: Iconography Timeline — Gadā & Śrīvatsa (Divine Mace & Auspicious Mark)

The **Gadā** (divine mace, *Kaumodakī*) and the **Śrīvatsa** (the auspicious mark of Goddess Lakṣmī on Viṣṇu's right chest) constitute two of the most sensitive stylistic touchstones for dating South Indian sacred bronzes.

#### Section I: Morphological Progression of the Gadā (Mace)

| Dynastic Epoch | Shaft Shape | Mace Head & Finials | Decorative Detailing |
| :--- | :--- | :--- | :--- |
| **Gupta** (4th–6th C.) | Heavy, cylindrical or gently tapering | Bulbous rounded head resting on the pedestal | Minimal fluting; smooth stone and bronze forms |
| **Early Chalukya** (6th–8th C.) | Sturdy, barrel-shaped lower segment | Prominent vertical ribs along the lower bulb | Heavy ribbed bands with geometric clasps |
| **Pallava** (7th–9th C.) | Massive barrel-like silhouette | Broad, rounded lower striking surface | Heavy functional appearance with simple ringed handle |
| **Early Chola** (10th–11th C.) | Slender, elegantly proportioned tapering shaft | Graceful melon-shaped head widening subtly at base | Exquisite horizontal incised bands (*Paṭṭa*) and lotus necking |
| **Vijayanagara** (14th–16th C.) | Rigid, faceted shaft with stepped collars | Highly bulbous, tiered pumpkin-like head | Deeply carved multi-layered petal ridges and spiked finials |

#### Section II: Evolution of the Śrīvatsa (Auspicious Chest Mark)
The *Śrīvatsa* ("beloved of Śrī") appears on the right pectoral of Viṣṇu:
* **Pallava Period:** Appears as a naturalistic vertical symbol resembling an open flower or an auspicious triangular knot.
* **Early to Middle Chola Period:** The symbol transforms into an identifiable anthropomorphic representation: a miniature seated goddess (*Devī-rūpa* / Lakṣmī) with hands in anjali or holding lotuses.
* **Vijayanagara Period:** The anthropomorphic goddess is stylized into a formal, raised triangular plaque with stepped edges, devoid of anatomical detailing.

Source: C. Sivaramamurti, South Indian Bronzes; Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_primer_020",
        "study_id": "s_primer_014",
        "title": "Panchaloha Primer #14: Iconography — Postures (Āsanas, Sthānas & Bhaṅgas)",
        "caption": "Canonical classification of bodily postures (Āsanas), standing attitudes (Sthānakas), and sacred flexions (Bhaṅgas) in South Indian bronzes.",
        "text": """### ICONOGRAPHY: POSTURES (Āsanas, Sthānakas, and Bhaṅgas)

The depiction of deities in classical South Indian *Pañcaloha* bronzes is strictly governed by canonical bodily attitudes codified in the *Śilpa Śāstras*. These postures express specific spiritual moods (*Bhāvas*) ranging from supreme contemplative stillness (*Śānta*) to dynamic cosmic majesty (*Raudra*).

#### Section I: The Four Canonical Flexions (Bhaṅgas)

| Flexion (*Bhaṅga*) | Bodily Disposition | Spiritual Connotation | Canonical Examples |
| :--- | :--- | :--- | :--- |
| **Samabhaṅga** | Straight, upright standing without flexion; plumb line passes symmetrically | Supreme equipoise, unshakeable cosmic pillar, absolute detachment | Standing Viṣṇu, Sūrya, Kodandarāma |
| **Ābhaṅga** | Slight single bend; weight shifted to one foot; hip gently displaced | Relaxed majesty, gentle condescension, approachable grace | Subrahmanya, Lakṣmaṇa, royal donor portraits |
| **Tribhaṅga** | Three-fold curve: head, torso, and hips tilted in harmonious counterpoise | Sensuous aesthetic perfection, rhythmic movement, supreme beauty | Śrī Kṛṣṇa Veṇugopāla, Śrī Devī, Bhū Devī, Pārvatī |
| **Atibhaṅga** | Extreme dynamic flexion; intense dramatic curve of limbs | Fierce energy, cosmic destruction, ecstatic dance | Śiva Naṭarāja, Kālī, Bhairava, Narasiṃha |

#### Section II: Principal Seated Attitudes (Āsanas)
* **Padmāsana (Lotus Posture):** Both legs crossed with feet resting soles-upward on opposite thighs; symbolizes complete mastery of the sensory apparatus.
* **Sukhāsana (Posture of Ease):** One leg folded flat upon the seat while the other dangles down toward the pedestal; conveys relaxed accessibility.
* **Lalitāsana:** Similar to Sukhāsana but with the dangling foot resting upon a small footstool (*Pāda-pīṭha*) or lotus blossom, exuding royal ease.
* **Utkuṭikāsana:** One or both knees raised vertically and secured by a cloth strap (*Yogapaṭṭa*); characteristic of ascetic deities (Yoga-Narasiṃha, Yoga-Dakṣiṇāmūrti).

#### Section III: Standing Postures (Sthānakas)
Standing figures (*Sthānaka-mūrtis*) are positioned in *Samapāda* (feet placed parallel and flat on the pedestal) or *Vaiśākhapāda* (feet turned outward at 45 degrees), distributing the weight across the bronze cast to ensure balance during temple chariot processions (*Utsavas*).

Source: Kāśyapa Śilpa Śāstra; Mānasāra; Mayamata; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_021",
        "study_id": "s_primer_015",
        "title": "Panchaloha Primer #15: Iconometry — Tāla System (Canonical Modular Proportions)",
        "caption": "The foundational modular canon of Tālamāna, defining anatomical units of measurement from microscopic Paramāṇu to macroscopic Tāla.",
        "text": """### Panchaloha Primer #15: Iconometry — The Tāla System of Canonical Proportions

The ancient Indian art of bronze sculpture, enshrined within the **Śilpa Śāstras**, is rooted in a rigorous scientific iconometric system known as **Tālamāna** (canonical measurement). Far from being arbitrary, the dimensions of a sacred image are calculated using a strict modular harmonic scale designed to evoke transcendental resonance.

#### Section I: Canonical Units of Linear Measurement
The fundamental unit is the **Aṅgula** (finger-width). *Śilpa Śāstras* define the Aṅgula microscopically from the primordial atom (*Paramāṇu*):

| Canonical Unit | Multiplier / Derivation | Modern / Physical Equivalent |
| :--- | :--- | :--- |
| **Paramāṇu** | Base atomic unit | Microscopic particle perceived only by yogic sight |
| **Trasareṇu / Rathadhūli** | 8 Paramāṇus | Dust speck visible in a sunbeam |
| **Vālāgra / Romāgra** | 8 Trasareṇus | Tip of a single horse-tail hair |
| **Likṣā** | 8 Vālāgras | Tiny nit or poppy seed |
| **Yūka** | 8 Likṣās | Small louse or mustard grain |
| **Yava** | 8 Yūkas | Width of a ripe grain of barley (*Hordeum vulgare*) |
| **Aṅgula** | 8 Yavas | Width of the central joint of the middle finger (approx. 1.8–2.0 cm) |
| **Tāla** | 12 Aṅgulas | Length of the extended face from hairline to chin (approx. 21.6–24.0 cm) |

#### Section II: The Three Typologies of Aṅgulas
1. **Mānāṅgula:** The absolute measurement based on the physical barley grain (*Yava*), used for measuring temple architecture and vehicles.
2. **Mātrāṅgula:** Derived from the physical body of the patron (*Yajamāna*), ensuring the consecrated icon shares harmonic resonance with the sponsor.
3. **Dehalabdhāṅgula:** The true sculptor’s modular unit, obtained by dividing the total projected height of the divine figure into canonical fractions (e.g., 1/124th of the height for *Uttama Daśatāla*).

Through the *Dehalabdhāṅgula*, the entire bronze image maintains absolute geometric self-similarity regardless of whether it is cast as a 6-inch shrine bronze or a 10-foot temple colossus.

Source: Mānasāra; Mayamata; Kāśyapa Śilpa Śāstra; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },
    {
        "id": "pl_primer_022",
        "study_id": "s_primer_016",
        "title": "Panchaloha Primer #16: Iconometry — Sūtra System (The Five Canonical Plumb-Lines)",
        "caption": "The five vertical plumb-lines (Pañca-sūtras) ensuring anatomical balance, center of gravity, and sculptural harmony in solid lost-wax bronzes.",
        "text": """### Pañcaloha Primer #16: Iconometry — The Sūtra System and Five Canonical Plumb-Lines

In the creation of *Pañcaloha* sacred bronzes, maintaining perfect balance is essential, especially when casting dynamic multi-armed deities in complex flexions. Master *Sthapatis* utilize an ingenious system of vertical plumb-lines, known as the **Pañca-sūtras** (Five Lines of Orientation), suspended from a wooden overhead scaffolding frame (*Lamba-phalaka*).

#### Section I: The Five Canonical Plumb-Lines

| Sūtra (Plumb-Line) | Canonical Path of Descent | Sculptural Function |
| :--- | :--- | :--- |
| **Brahmasūtra** | Central plumb-line passing through the middle of the forehead, nose tip, chin, chest center, navel, and midpoint of the heels | Establishes the primary axis of gravity and vertical center of mass |
| **Pṛṣṭhasūtra** | Posterior plumb-line running along the nape of the neck, spine, coccyx, and between the heels at the back | Governs the dorsal posture, spinal curvature, and rear modeling |
| **Madhya-sūtra** | Plumb-line dropped between the front and rear axes | Calibrates front-to-back torso depth and cranial tilt |
| **Pārśvasūtras (2)** | Two lateral plumb-lines dropped from the acromion of the left and right shoulders, passing outer elbows and ankles | Regulates lateral balance, arm extension, and hip sway (*Bhaṅga*) |
| **Kakṣasūtras (2)** | Subsidiary plumb-lines dropped through the armpits to the hip flanks | Calibrates chest breadth and armpit clearance for lost-wax flow |

#### Section II: Application in Lost-Wax Casting
During wax modeling (*Madhūcchiṣṭa*), lead sinkers suspended on silk threads provide continuous spatial coordinates. In a *Tribhaṅga* figure:
* The head tilts to the right by 2–3 aṅgulas from the Brahmasūtra.
* The torso curves leftward, moving the navel 2 aṅgulas across the axis.
* The hips swing rightward, returning the center of mass over the right foot.

This counterbalanced distribution ensures that when thousands of pounds of molten bronze are poured into the mold, the solid metal statue stands securely on its pedestal without requiring unsightly external supports.

Source: Kāśyapa Śilpa Śāstra; Mānasāra; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_023",
        "study_id": "s_primer_017",
        "title": "Panchaloha Primer #17: Iconometry — Systems of Proportion (Mānasāra & Agamas)",
        "caption": "The hierarchical classification of Tāla proportions designating specific modular heights according to divine and mortal ranks.",
        "text": """### Iconometry: Systems of Proportion (Tālamāna)

The *Tālamāna* canon establishes a rigorous hierarchical classification of proportions, linking the spiritual magnitude of a deity directly to their proportional height (*Tāla*). *Śilpa Śāstras* like the *Mānasāra*, *Mayamata*, and the Śaiva/Vaiṣṇava *Agamas* delineate eight principal proportional systems.

#### Section I: The Canonical Hierarchy of Proportions

| Tāla System | Total Height (Aṅgulas) | Divine Rank & Canonical Application |
| :--- | :--- | :--- |
| **Daśatāla** | 120–124 Aṅgulas | **Supreme Gods:** The Trimūrti (Śiva, Viṣṇu, Brahmā) in full sovereign majesty |
| **Navatāla** | 108 Aṅgulas | **Major Deities:** Divine Consorts (Lakṣmī, Sarasvatī, Pārvatī), Lokapālas, Indra, Sūrya |
| **Aṣṭatāla** | 96 Aṅgulas | **Heroes & Mortals:** Deified kings, royal patrons, sages (*Ṛṣis*), and perfected mortals |
| **Saptatāla** | 84 Aṅgulas | **Human Beings:** Ordinary mortal men and women, temple attendants, servants |
| **Ṣaṭ-tāla** | 72 Aṅgulas | **Dwarfs & Goblins:** Gaṇas, Kubjas (hunchbacks), and subterranean nature spirits |
| **Pañcatāla** | 60 Aṅgulas | **Child Incarnations:** Bāla Kṛṣṇa, Bāla Gaṇeśa, and Vāmana (the dwarf avatāra) |
| **Catuṣ-tāla** | 48 Aṅgulas | **Elemental Beings:** Bhūtas, Kinnaras, and celestial chimeras |
| **Ekatāla** | 12 Aṅgulas | **Aniconic Symbols:** Liṅga pīṭhas, emblems, and miniature votive talismans |

#### Section II: Philosophical Basis of Hierarchy
The higher the spiritual evolution of the being, the greater the number of *Tālas* assigned to their form:
* Supreme deities possess elongated, stately proportions (*Daśatāla*) signifying cosmic transcendence and sovereign grace.
* Demonic, elemental, and infant beings possess compact proportions (*Pañcatāla* / *Catuṣ-tāla*) where the large head-to-body ratio emphasizes instinctual vitality or playful innocence.

Source: Mānasāra; Mayamata; Śrītattvanidhi; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_primer_024",
        "study_id": "s_primer_018",
        "title": "Panchaloha Primer #18: Iconometry — Tālamāna in Practice (Daśatāla, Navatāla & Aṣṭatāla)",
        "caption": "Detailed vertical anatomical breakdown of the Uttama Daśatāla (124 Aṅgulas) system utilized for primary South Indian temple bronzes.",
        "text": """### Iconometry: Tālamāna in Practice (Daśatāla, Navatāla & Aṣṭatāla)

In actual workshop practice, South Indian hereditary *Sthapatis* divide each of the major *Tāla* systems into three refined grades: **Uttama** (Superior, adding 4 Aṅgulas), **Madhyama** (Intermediate, baseline), and **Adhama** (Inferior, subtracting 4 Aṅgulas). The most celebrated and prestigious of these is the **Uttama Daśatāla** (124 Aṅgulas), employed exclusively for the principal consecrated idols of Śiva, Viṣṇu, and Brahmā.

#### Section I: Vertical Anatomical Breakdown of Uttama Daśatāla (124 Aṅgulas)

| Anatomical Segment | Span in Aṅgulas | Cumulative Height |
| :--- | :--- | :--- |
| **Uṣṇīṣa / Crown finial** | 4 Aṅgulas | 4 Aṅgulas |
| **Face (Hairline to Chin)** | 12 Aṅgulas | 16 Aṅgulas |
| **Neck (Gala)** | 4 Aṅgulas | 20 Aṅgulas |
| **Torso Upper: Neck to Chest line (*Hṛdaya*)** | 12 Aṅgulas | 32 Aṅgulas |
| **Torso Middle: Chest line to Navel (*Nābhi*)** | 12 Aṅgulas | 44 Aṅgulas |
| **Torso Lower: Navel to Pubic crest (*Medhra*)** | 12 Aṅgulas | 56 Aṅgulas |
| **Thighs (Upper Leg: Hip joint to Knee)** | 24 Aṅgulas | 80 Aṅgulas |
| **Knees (Jānu)** | 4 Aṅgulas | 84 Aṅgulas |
| **Shins (Lower Leg: Knee to Ankle)** | 24 Aṅgulas | 108 Aṅgulas |
| **Ankles to Soles of Feet** | 4 Aṅgulas | 112 Aṅgulas |
| **Kirīṭa / Makuṭa (Additional Crown Crest Allowance)** | 12 Aṅgulas | **124 Aṅgulas (Total)** |

#### Section II: Facial Subdivision (The 12 Aṅgula Face)
The 12-Aṅgula facial unit is divided with mathematical harmony into three equal 4-Aṅgula tiers:
1. Hairline to Eyebrows (*Keśānta* to *Bhrū*): 4 Aṅgulas
2. Eyebrows to Nose tip (*Nāsāgra*): 4 Aṅgulas
3. Nose tip to Chin base (*Cibuka*): 4 Aṅgulas

The eyes (*Netra*) are placed at the junction of the first and second tiers, spanning 2 Aṅgulas in length and 1 Aṅgula in width, shaped in the canonical likeness of a fish (*Mīnākṣī*) or a lotus petal (*Padmapatrākṣī*).

Source: Kāśyapa Śilpa Śāstra; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    }
]

# ==============================================================================
# MYTHICS (SERIES 5) — BATCH 3 (PLATES 17 TO 24)
# ==============================================================================
MYTHICS_BATCH3 = [
    {
        "id": "pl_mythics_017",
        "study_id": "s_mythics_014",
        "title": "Mythics #14: Gaṇas (The Joyous Attendants of Śiva & Retinue of Gaṇapati)",
        "caption": "The joyous, pot-bellied celestial attendants (Pramatha-gaṇas) who accompany Śiva and Gaṇeśa, celebrated for spirited musical merriment.",
        "text": """### Mythics #14: Gaṇas (The Joyous Attendants of Śiva & Retinue of Gaṇapati)

In Hindu lore, the **Gaṇas** (or *Pramatha-gaṇas*) are the exuberantly joyous, mischievous, and devoted retinue who inhabit Mount Kailāsa. Commanded by Gaṇapati (the Lord of Gaṇas) and Nandi, they embody the untamed, celebratory, and democratic forces of the cosmos that dance around the sovereign stillness of Śiva.

#### Section I: Canonical Codification & Physical Form
In South Indian temple friezes and bronze sculptures, Gaṇas are depicted with playful warmth:
* **Diminutive Anatomy:** Short, rotund, pot-bellied figures (*Tundila*), with stubby legs and cheerful round countenances.
* **Costume & Coiffure:** Adorned with curly locks of hair (*Kuntala*), small flower garlands, bell-anklets (*Kiṅkiṇī*), and snake ornaments.
* **Musical Mastery:** They form the divine orchestra of Kailāsa, playing drums (*Mṛdaṅga*, *Ḍamaru*), cymbals (*Tāla*), flutes, and blowing conches (*Śaṅkha*).
* **Joyful Antics:** Frequently depicted rolling on the ground, making comical grimaces, or climbing over one another to support the heavy plinths of temple mandapas (*Gaṇa-mālā*).

#### Section II: Sacred and Martial Roles
While playful in times of peace, the Gaṇas are formidable warriors in defense of cosmic order (*Dharma*). Under the leadership of Vīrabhadra, they subdued the arrogant sacrifice of King Dakṣa. In temple ritual, offering food to the Gaṇas (*Gaṇa-bali*) is a compulsory rite to ensure harmony and remove spiritual obstacles.

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Kālikā Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_018",
        "study_id": "s_mythics_015",
        "title": "Mythics #15: Gaṇḍabheruṇḍa (The Two-Headed Cosmic Bird of Immense Might)",
        "caption": "The colossal two-headed raptor possessing supreme cosmic might, clutching lions and elephants in its talons; royal crest of Karnataka dynasties.",
        "text": """### Mythics #15: Gaṇḍabheruṇḍa (The Two-Headed Cosmic Bird of Immense Might)

The **Gaṇḍabheruṇḍa** is a formidable mythical two-headed raptor (or eagle-giant) endowed with unimaginable physical and cosmic power. Revered in South Indian lore as an embodiment of invincible strength, the creature is capable of effortlessly lifting and crushing wild elephants (*Gaja*) and lions (*Śārdūla*) in its mighty talons and beaks.

#### Section I: Cosmic Origin and Mythology
Puranic accounts connect the Gaṇḍabheruṇḍa with the fierce wrath of Viṣṇu:
1. Following the slaying of the demon Hiraṇyakaśipu, Narasiṃha’s fury remained unquenched, threatening the universe.
2. Śiva manifested as **Śarabha** (an eight-legged bird-beast hybrid) to pacify the divine lion.
3. In response, Viṣṇu manifested the two-headed **Gaṇḍabheruṇḍa**, surpassing Śarabha in strength and restoring peace once mutual realization was achieved.

#### Section II: Iconography and Dynastic Heraldry
* **Anatomical Form:** Depicted with two sharp, predatory avian heads facing in opposite directions, broad crested plumage, enormous muscular talons clutching elephants or lions, and outspread wings of celestial span.
* **Dynastic Emblem:** Adopted as the proud royal crest (*Rājacihna*) by major South Indian dynasties:
  - The Chalukyas and Hoysalas of Belur/Halebidu.
  - The Vijayanagara Emperors (struck on gold *Pagoda* coins).
  - The Wodeyars of the Kingdom of Mysore, remaining today as the official state emblem of Karnataka.

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_019",
        "study_id": "s_mythics_016",
        "title": "Mythics #16: Gandharvas (The Celestial Musicians of Indra's Court)",
        "caption": "The heavenly choristers and masters of celestial music (Gandharva-veda) dwelling in the heavenly spheres of Svarga.",
        "text": """### Mythics #16: Gandharvas (The Celestial Musicians of Indra's Court)

The **Gandharvas** are an exalted class of semi-divine celestial beings who serve as singers, musicians, and custodians of divine melody in Indra’s heavenly court (*Svarga*). Born to Sage Kaśyapa and Ariṣṭā, they are the eternal consorts of the celestial nymphs (*Apsarases*) and the guardians of celestial *Soma*.

#### Section I: Iconographic Codification
In temple relief sculptures and ceiling medallions:
* **Countenance:** Depicted as exceptionally handsome youths (*Divya-puruṣas*) with luminous countenances, crowned in jewel-encrusted *Kirīṭas*, and wearing billowing celestial sashes (*Uttariya*).
* **Attributes:** Bearing musical instruments—the divine lute (*Vīṇā*), flute (*Veṇu*), and small hand cymbals.
* **Floating Form:** Frequently sculpted hovering in flight (*Vidyādhara* stance) across the upper registers of temple sanctums, showering flower blossoms upon the principal deity.
* **Kinnara Hybrid Forms:** In certain regional traditions, Gandharvas merge with Kinnaras, sporting a human upper torso with bird-like wings and feathers (*Suparṇa-pakṣa*).

#### Section II: The Science of Gandharva-Veda
In traditional aesthetics, the Gandharvas are credited with authoring **Gandharva-veda**, the ancient science of sacred music and drama that links microtonal intervals (*Śrutis*) and melodic frameworks (*Rāgas*) to cosmic harmonies.

Source: Mayamata; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Natya Shastra of Bharata Muni."""
    },
    {
        "id": "pl_mythics_020",
        "study_id": "s_mythics_017",
        "title": "Mythics #17: Gaṅgā (The Celestial River Goddess of Descent & Purification)",
        "caption": "The descent of the celestial river Gaṅgā, caught in Śiva's matted locks and personified as an auspicious river goddess riding the Makara.",
        "text": """### Mythics #17: Gaṅgā (The Celestial River Goddess of Descent & Purification)

**Gaṅgā**, the most sacred and celebrated river of India, is personified as an auspicious goddess of purification, abundance, and salvation. In South Indian iconography, her descent from the heavens (*Gaṅgāvataraṇa*) and her entrapment in Śiva’s matted locks (*Gaṅgādhara*) are immortalized in monumental rock reliefs and sacred bronzes.

#### Section I: The Mythological Descent (*Gaṅgāvataraṇa*)
Through the severe austerities of King Bhagīratha, the celestial river agreed to descend to earth to liberate the ashes of his ancestors. However, her torrential deluge threatened to shatter the earth. Śiva graciously intervened, spreading his vast matted dreadlocks (*Jaṭābhāra*) to catch the cosmic waters, gently releasing them as seven tranquil streams.

#### Section II: Iconographic Representations
* **In Śiva Gaṅgādhara Bronzes:** Gaṅgā is depicted as a miniature mermaid-like maiden nestled within Śiva’s swirling hair locks, with hands folded in *Añjali Mudrā* (supplication).
* **As Independent River Goddess:**
  - **Mount (*Vāhana*):** Rides the mythical aquatic chimera **Makara**, symbolizing her dominion over the subterranean and celestial waters.
  - **Attributes:** Two- or four-armed, holding the overflowing vessel of abundance (*Pūrṇa-kumbha*), a blue water lily (*Nīlotpala*), and gesturing in *Abhaya* and *Varada*.
  - **Sanctuary Guardianship:** Stationed in pairs with Yamunā (riding the tortoise *Kūrma*) at the outer gateways of temples to purify devotees crossing the threshold.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_mythics_021",
        "study_id": "s_mythics_018",
        "title": "Mythics #18: Haṃsa (The Sacred Swan of Spiritual Discrimination)",
        "caption": "The celestial swan dwelling in lake Mānasa, endowed with Nīrakṣīra-viveka and serving as the mount of Brahmā and Sarasvatī.",
        "text": """### Mythics #18: Haṃsa (The Sacred Swan of Spiritual Discrimination)

The **Haṃsa** (sacred swan or celestial goose) is one of the most venerated avian motifs in classical Indian art and philosophy. Dwelling in the pristine waters of Lake Mānasa in the high Himalayas, the Haṃsa is celebrated as an emblem of spiritual purity, intellectual brilliance, and transcendent discernment.

#### Section I: The Gift of Spiritual Discernment (*Nīrakṣīra-Viveka*)
In Sanskrit literature, the Haṃsa possesses the miraculous capacity called **Nīrakṣīra-viveka**—the ability to separate pure milk from water when the two are blended together. In Vedāntic philosophy, this symbolizes the enlightened soul's (*Paramahaṃsa*) capacity to extract the eternal Truth (*Brahman*) from the transient illusions of the material world (*Māyā*).

#### Section II: Iconographic Attributes & Mount
* **The Celestial Mount (*Vāhana*):** Serves as the noble vahana for **Brahmā** (the Creator), **Goddess Sarasvatī** (Goddess of Learning & Arts), and **Viśvakarmā** (the Divine Architect).
* **Anatomical Depiction:** Sculpted with a plump, buoyant body, arched neck, sharp beak, and magnificently scrolling, foliated wings and tail (*Hamsapakṣa*).
* **Temple Plinth Friezes (*Haṃsa-mālā*):** In South Indian temples, continuous registers of walking or pecking Haṃsas circle the base of the *Vimāna*, creating an unbroken protective perimeter of sacred discernment.

Source: Rigveda Saṃhitā; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_022",
        "study_id": "s_mythics_019",
        "title": "Mythics #19: Jvarasura / Jvarabhairava (The Personification of Cosmic Fever)",
        "caption": "The three-headed, three-legged personification of fever born of Śiva's wrath, worshipped for healing and consuming disease.",
        "text": """### Mythics #19: Jvarasura / Jvarabhairava (The Personification of Cosmic Fever)

**Jvarasura** (or *Jvareśvara*, *Jvara-bhairava*) is the personification of burning fever, disease, and thermodynamic heat in Hindu iconography. Texts such as the *Mahābhārata* and the *Viṣṇudharmottara Purāṇa* describe him as a terrifying aspect of Śiva’s wrath born to eliminate cosmic disruption.

#### Section I: Puranic Origin
When Śiva destroyed the sacrifice of King Dakṣa, drops of sweat fell from his forehead onto the earth. Upon touching the ground, the divine perspiration ignited into a fearsome entity of scorching flame, possessing three heads, three legs, and nine blazing eyes—embodying fever (*Jvara*).

#### Section II: Iconographic Codification

| Canonical Feature | Iconographic Expression | Symbolic Meaning |
| :--- | :--- | :--- |
| **Three Legs (*Tri-pāda*)** | Stands upon three distinct feet | Master of the three thermodynamic states and triple worlds |
| **Three Heads (*Trimukha*)** | Central human face flanked by a lion and an antelope head | Universal dominion over terrestrial, predator, and prey worlds |
| **Nine Eyes (*Nava-netra*)** | Three eyes on each head | Omniscient perception of all stages of sickness and heat |
| **Multiple Weapons** | Holds Triśūla, fiery embers, pestilence noose, and healing cup | The dual power to inflict disease upon the wicked and withdraw it from the devout |

#### Section III: Worship and Shrines in Tamil Nadu
In historic South Indian temples—such as the **Adi Kumbeswarar Temple** in Kumbakonam and the **Meenakshi Amman Temple** in Madurai—Jvāradeva is consecrated in stone and bronze. Devotees offer special ablutions (*Śītala-abhiṣeka*) with sandalwood paste and cold water to cure acute illnesses and malignant fevers.

Source: Viṣṇudharmottara Purāṇa; Mahābhārata; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_023",
        "study_id": "s_mythics_020",
        "title": "Mythics #20: Kāmadeva (The God of Love, Desire & Spring)",
        "caption": "The handsome god of cosmic desire (Kāma), armed with the sugarcane bow and five flower-tipped arrows, riding his green parrot vahana.",
        "text": """### Mythics #20: Kāmadeva (The God of Love, Desire & Spring)

**Kāmadeva** (or *Manmatha*, *Kāma*) is the god of celestial beauty, desire, and springtime renewal. Regarded as the primeval cosmic urge that initiated creation (*Kāmas tad agre samavartatādhi*—Rigveda), he is portrayed in South Indian bronzes as an eternally youthful prince endowed with supreme aesthetic charm.

#### Section I: Canonical Attributes and Weapons
* **The Sugarcane Bow (*Ikṣu-cāpa*):** Carries a curved bow crafted from a green stalk of sweet sugarcane, with a bowstring formed of a chain of honey bees (*Bhramaras*).
* **The Five Flower Arrows (*Pañca-bāṇa*):** His quiver carries five distinct flower-tipped arrows, each corresponding to an emotional state of love:
  1. *Aravinda* (White Lotus): Awakens gentle affection.
  2. *Aśoka* (Red Blossom): Ignites burning desire.
  3. *Cūta* (Mango Blossom): Inspires poetic romance.
  4. *Navamallikā* (Jasmine): Softens the heart.
  5. *Nīlotpala* (Blue Lily): Induces sweet languor and total surrender.
* **Mount & Heraldry:** Rides a green parrot (*Śuka-vāhana*), while his battle standard bears the insignia of the mythical aquatic monster or fish (*Makaradhvaja* / *Mīnaketana*).

#### Section II: Consorts and Iconographic Panels
Kāmadeva is sculpted alongside his principal consort **Rati** (Goddess of Pleasure) and **Prīti** (Goddess of Affection). While famously reduced to ashes (*Anaṅga*) by the third eye of Śiva when attempting to disrupt his meditation, he was resurrected in incorporeal form to sustain universal love across all sentient beings.

Source: Rigveda Saṃhitā; Mayamata; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_024",
        "study_id": "s_mythics_021",
        "title": "Mythics #21: Kāmadhenu / Surabhi (The Divine Wish-Fulfilling Cow)",
        "caption": "The miraculous wish-fulfilling bovine Surabhi, crowned and winged, embodying motherly abundance and housing the pantheon within her limbs.",
        "text": """### Mythics #21: Kāmadhenu / Surabhi (The Divine Wish-Fulfilling Cow)

**Kāmadhenu** (also venerated as *Surabhi* or *Kāmadughā*) is the miraculous celestial cow of plenty who emerged from the Churning of the Ocean (*Samudra Manthana*). Revered as the mother of all cattle and the embodiment of maternal generosity, she has the divine power to grant every righteous wish (*Kāma*) to her seekers.

#### Section I: Composite Iconographic Form
In South Indian temple bronzes and ivory carvings, Kāmadhenu is depicted not as an ordinary cow, but as a majestic celestial chimera:
* **Bovine Body:** The body of a pure white cow (*Gau*), often depicted with a calf suckling peacefully at her teats.
* **Crowned Feminine Head:** The head of a beautiful crowned woman (*Nārī-mukha*), wearing heavy ear-rings (*Kuṇḍalas*) and an auspicious forehead mark (*Tilaka*), framed by two gently curved horns.
* **Celestial Wings:** Outspread feathered wings of a swan (*Haṃsa-pakṣa*), signifying her celestial origin and ability to traverse the heavenly realms.
* **Peacock Plumage:** A luxuriant tail fanning out like that of a peacock (*Mayūra-piccha*).

#### Section II: Theological Significance
In Agamic theology, Kāmadhenu is the physical dwelling place of the entire cosmic pantheon:
* The Four Vedas reside in her four legs.
* Brahmā and Viṣṇu reside in her shoulders.
* Śiva resides in her heart.
* The Sun and Moon dwell in her eyes.
* The sacred mountains (*Kulaparvatas*) dwell in her hips.

Her presence in temple bronzes invokes perpetual agricultural abundance, maternal protection, and spiritual fulfillment for the kingdom.

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao; Mayamata."""
    }
]

def curate_batch3():
    print("Beginning curation of Batch 3 (Plates 17 to 24) for Panchaloha Primer and Mythics...\n")
    
    # -------------------------------------------------------------------------
    # Phase 1: PostgreSQL Update
    # -------------------------------------------------------------------------
    print("--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    
    for plate in PRIMER_BATCH3:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH3:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG - Mythics] {plate['id']}: {plate['title']}")
        
    pg_conn.commit()
    pg_conn.close()
    print("PostgreSQL updates committed successfully!\n")
    
    # -------------------------------------------------------------------------
    # Phase 2: DuckDB Update
    # -------------------------------------------------------------------------
    print("--- Phase 2: Updating DuckDB ---")
    duck_conn = duckdb.connect("backend/data/fmm_archive.duckdb")
    
    for plate in PRIMER_BATCH3:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH3:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Mythics] {plate['id']}: {plate['title']}")
        
    duck_conn.close()
    print("DuckDB updates committed successfully!\n")
    print("Batch 3 curation complete for both series!")

if __name__ == "__main__":
    curate_batch3()
