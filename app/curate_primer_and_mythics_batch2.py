"""
Curate Batch 2 (Plates 9 to 16) for both Panchaloha Primer (Series 1) and Mythics (Series 5).
Ensures proper markdown linebreaks, structured headings, canonical Shilpa Shastra scholarship,
clean titles, markdown tables, and complete elimination of 5 MM watermarks.
Updates both PostgreSQL and DuckDB.
"""
import sys
import os
import duckdb

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from database import get_db

# ==============================================================================
# PANCHALOHA PRIMER (SERIES 1) — BATCH 2 (PLATES 9 TO 16)
# ==============================================================================
PRIMER_BATCH2 = [
    {
        "id": "pl_primer_009",
        "study_id": "s_primer_003",
        "title": "Panchaloha Primer #3: Common Mudrās & Hastas — Sacred Hand Gestures",
        "caption": "The codified language of sacred hand postures (Mudrās) and gestures (Hastas) governing South Indian Panchaloha temple iconography.",
        "text": """### Pañcaloha Iconography: Essential Mudrās and Hastas

The intricate language of gestures, known as *Mudrās* (symbolic hand postures) and *Hastas* (specific hand formations), forms a fundamental aspect of classical South Indian sacred bronzes (*Pañcaloha*) and temple iconography. Codified in canonical *Śilpa Śāstras* and *Agamas*—notably the *Kāśyapa Śilpa Śāstra*, *Mānasāra*, *Mayamata*, and *Śrītattvanidhi*—these expressions transcend mere aesthetics to communicate profound theological truths and cosmic actions.

#### Section I: Canonical Classification of Gestures

| Sanskrit Term | Translation | Physical Formation | Theological Significance |
| :--- | :--- | :--- | :--- |
| **Abhaya Mudrā** | Gesture of Fearlessness | Right hand raised, palm facing outward, fingers vertical | Universal protection, dispelling cosmic dread and existential anxiety |
| **Varada Mudrā** | Gesture of Boon-Bestowing | Hand held low, palm open facing outward, fingers downward | Infinite divine charity, bestowing boons and liberation (*Mokṣa*) |
| **Kaṭyavilambita** | Resting on Hip | Arm extended downward, wrist resting firmly on the hip | Sovereign repose, effortless authority, and readiness for grace |
| **Lola Hasta** | Pendant Arm | Arm hanging freely and languidly along the flank | Ease, poetic relaxation, or rhythm preceding dance (*Karaṇa*) |
| **Kaṭakamukha** | Ring / Pincer Fist | Thumb and index fingertip joined in a ring, other fingers curled | Holding attributes, sacred blossoms, or ritual implements |
| **Sūcīmukha** | Needle-Face Gesture | Forefinger extended upright, thumb folded, fingers closed | Direct spiritual pointer, cosmic instruction, or singular focus |
| **Kartarīmukha** | Scissor-Face Gesture | Forefinger and middle finger extended as scissors | Grasping attributes like deer (*Mṛga*), axe (*Paraśu*), or weapons |
| **Vismaya Mudrā** | Gesture of Wonder | Hand raised toward shoulder, palm tilted inward with fingers spread | Transcendent awe, divine astonishment, and adoration |
| **Dhyāna Mudrā** | Gesture of Meditation | Hands resting in lap, right palm over left, fingers extended | Supreme contemplative absorption (*Samādhi*) and unshakeable calm |

#### Section II: Sculptural Application in Sacred Bronzes
In *Pañcaloha* lost-wax casting, the articulation of *Hastas* requires extraordinary metallurgical finesse. The delicate spacing between fingers (*Aṅgulī-bheda*) must accommodate ritual washing (*Abhiṣeka*) while retaining structural integrity through dense solid-bronze cores.

* **Primary Hands:** Direct the spiritual transaction with the devotee (Abhaya offering protection, Varada dispensing grace).
* **Secondary Hands:** Hold the divine emblems (*Āyudhas*) supported by Kartarīmukha or Kaṭakamukha formations, positioned precisely along canonical balance axes (*Sūtras*).

Source: Kāśyapa Śilpa Śāstra, Mānasāra, Mayamata, Śrītattvanidhi, Agamas; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_010",
        "study_id": "s_primer_004",
        "title": "Panchaloha Primer #4: Iconography Timeline — Torso Contours Across Dynasties",
        "caption": "Comparative analysis of male and female torso contours across Pallava, Chola, and Vijayanagara epochs, serving as diagnostic chronological markers.",
        "text": """### Pañcaloha Primer #4: Iconographic Chronology — Torso Contours Across Dynasties

The chronological attribution of South Indian sacred bronzes is achieved primarily through rigorous morphological analysis of the divine physique. While facial expressions and ornamentation evolve, the contours of the torso—governed by the fundamental plumb lines (*Brahmasūtra*) and lateral axes—furnish unequivocal evidence of stylistic chronology and dynastic provenance.

#### Section I: Dynastic Evolution of the Divine Physique

| Dynastic Epoch | Century | Male Torso Characteristics | Female Torso Attributes |
| :--- | :--- | :--- | :--- |
| **Pallava** | 7th–9th C. CE | Naturalistic softness; broad chest with gentle muscular transition; minimal waist constriction | Slender, elongated torso; subtle breast volume; dignified naturalism and organic grace |
| **Early Chola** | 10th–11th C. CE | Powerful athletic torso (*Damaru*-like taper); high broad chest; firm abdominal plateau | Voluptuous, perfectly rounded breasts; narrow supple waist; pronounced *Tribhaṅga* curve |
| **Later Chola** | 12th–13th C. CE | Stately proportions; pronounced chest ridge; tighter stylization of abdominal folds (*Vali*) | Stylized sensuous curves; deeper waist pinch; ornamental emphasis across hip lines |
| **Vijayanagara** | 14th–16th C. CE | Rigid, angular geometry; flatter chest contours; sharply defined, stylized waist demarcation | Stiffer posture; geometric breast separation; ornate hip bands dominating natural anatomy |

#### Section II: Diagnostic Criteria for Connoisseurs
* **Abdominal Creases (*Trivali*):** In Pallava bronzes, flesh folds are hinted with soft organic subtlety. Under the Cholas, they form three taut, harmoniously curved linear indentations. By the Vijayanagara epoch, they become sharply incised mechanical grooves.
* **The Pectoral Span:** The early Chola torso embodies divine energy (*Tejas*) through outward swell, while later periods display a flatter, more schematic pectoral shelf.

Source: C. Sivaramamurti, South Indian Bronzes, Lalit Kala Series; Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_primer_011",
        "study_id": "s_primer_005",
        "title": "Panchaloha Primer #5: Iconography Timeline — Makuṭa (Canonical Crowns)",
        "caption": "Morphological progression of sacred headgear (Kirīṭa, Jaṭā, and Karaṇḍa Makuṭas) serving as premier chronological dating benchmarks.",
        "text": """### Iconographic Timeline: Evolution of the Makuṭa (Canonical Crown)

In South Indian sacred metallurgy, the *Makuṭa* (consecrated headgear) is the supreme indicator of divine hierarchy and dynastic chronology. *Śilpa Śāstras* prescribe distinct crown forms for the major deities, reflecting their cosmic essence and regal status.

#### Section I: Principal Canonical Crown Typologies

| Crown Form | Canonical Association | Structural Shape | Symbolic Connotation |
| :--- | :--- | :--- | :--- |
| **Kirīṭamakuṭa** | Mahāviṣṇu and Sovereign Deities | Tall, cylindrical or conical crown ending in a jeweled finial (*Kūṭa*) | Cosmic sovereignty, solar majesty, and supreme imperial authority |
| **Jaṭāmakuṭa** | Śiva, Brahmā, and Divine Ascetics | Crown sculpted from braided, matted locks piled high | Yogic renunciation, ascetic power, and celestial transcendence |
| **Karaṇḍamakuṭa** | Devīs, Subordinate Deities, Royal Consorts | Tiered, inverted bowl or basket-shaped crown resembling stacked pots | Auspicious fertility, divine maternal grace, and subordinate royalty |
| **Keśabandha** | Durgā, Sarasvatī, and Regal Nayikās | Elaborately bound and dressed natural coiffure | Feminine elegance, youthful vitality, and artistic beauty |

#### Section II: Dynastic Stylistic Chronology
* **Pallava Era (7th–9th C.):** *Kirīṭas* are relatively short, gently tapering cylinders with simple decorative bands. *Jaṭāmakuṭas* showcase loose, organic hair loops with crescent moon (*Candra*) and skull (*Kapāla*) woven naturally.
* **Early Chola Era (10th–11th C.):** Crowns gain height, perfect cylindrical balance, and exquisite jeweled filigree (*Ratna-paṭṭa*). The tiers are crisp, harmonizing with the noble facial features.
* **Vijayanagara Era (14th–16th C.):** The crowns become sharply conical, elongated, and densely encrusted with incised pearls and floral arabesques, terminating in stepped cone finials.

Source: Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },
    {
        "id": "pl_primer_012",
        "study_id": "s_primer_006",
        "title": "Panchaloha Primer #6: Iconography Timeline — Śiraścakra & Kuṇḍala (Halos & Ear Ornaments)",
        "caption": "Evolution of rear celestial nimbuses (Śiraścakra) and sacred earrings (Kuṇḍalas) indicating dynastic provenance and gender symbolism.",
        "text": """### Panchaloha Iconography Timeline: Śiraścakra and Kuṇḍala Evolution

The ornamentation of the divine head in South Indian bronzes is crowned at the rear by the *Śiraścakra* (celestial halo wheel) and framed by the *Kuṇḍalas* (ear ornaments). These elements provide connoisseurs with definitive chronometric indicators.

#### Section I: The Śiraścakra (Rear Celestial Wheel)
The *Śiraścakra* represents the luminous aura (*Prabhā*) radiating from the crown of the deity. Attached to the rear of the headpiece, it evolved steadily:
* **Pallava Period:** Simple circular disc resembling an eight- or sixteen-petaled open lotus (*Aṣṭadala-padma*), with minimal rim ornamentation and subtle central hub.
* **Chola Period:** Attains supreme sculptural perfection. A multi-tiered lotus core is encircled by a beaded ring (*Muktā-valaya*) from which graceful flame prongs (*Jvālā*) and hanging ribbon tassels (*Patta*) radiate symmetrically.
* **Vijayanagara Period:** The halo expands into an elaborate, flatter disc with stiff, mechanical flame tips, ornate scrollwork, and prominent dangling pendants.

#### Section II: Ear Ornaments (Kuṇḍala Typology)

| Kuṇḍala Type | Morphological Form | Deities & Gender Association | Symbolic Meaning |
| :--- | :--- | :--- | :--- |
| **Makara-kuṇḍala** | Mythical aquatic chimera (*Makara*) discharging pearl festoons | Predominantly male deities (Viṣṇu, Śiva right ear) | Mastery over the primordial waters and celestial protection |
| **Patra-kuṇḍala** | Rolled palm leaf or circular disc-shaped earring | Female deities, Devīs; also Śiva’s left ear (*Ardhanārīśvara*) | Sacred feminine beauty, auspicious vegetation, and receptivity |
| **Nakra-kuṇḍala** | Stylized crocodile form | Ancient Pallava and early Chola divinities | Primal generative power and dynastic antiquity |
| **Śaṅkhapatra** | Spiral conch-shell ear ornament | Ascetic deities and youthful forms (Skanda, Gaṇeśa) | Primordial cosmic vibration (*Nāda-Brahma*) |

#### Section III: The Iconic Asymmetric Ear Ornaments of Śiva
A profound hallmark of South Indian Śaiva bronzes is the asymmetric ear adornment: Śiva wears the masculine *Makara-kuṇḍala* in his right ear and the feminine *Patra-kuṇḍala* in his left ear. This subtle detail visually embodies the non-dual union of Puruṣa (Consciousness) and Prakṛti (Creation)—the very core of the *Ardhanārīśvara* theology.

Source: C. Sivaramamurti, South Indian Bronzes; Kāśyapa Śilpa Śāstra; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_primer_013",
        "study_id": "s_primer_007",
        "title": "Panchaloha Primer #7: Iconography Timeline — Yajñopavīta & Skandamālā (Sacred Cord & Garlands)",
        "caption": "Stylistic progression of the sacred thread (Yajñopavīta) and shoulder ribbon (Skandamālā) through historical South Indian dynasties.",
        "text": """### Pañcaloha Primer #7: Iconography Timeline — Yajñopavīta & Skandamālā

Among the most sensitive stylistic criteria for dating South Indian bronzes is the treatment of the *Yajñopavīta* (the sacred sacerdotal thread) and the *Skandamālā* (shoulder festoon or floral ribbon). These textiles are cast in solid metal with extraordinary descriptive realism.

#### Section I: Stylistic Progression of the Yajñopavīta

| Dynastic Epoch | Ribbon Width & Form | Course Across the Torso | Fastener / Knot Details |
| :--- | :--- | :--- | :--- |
| **Pallava** (7th–9th C.) | Wide, flat ribbon-like band (*Vastra-yajñopavīta*) | Traverses diagonally across chest and cascades directly over the right forearm | Simple folded cloth knot with minimal clasp ornamentation |
| **Early Chola** (10th–11th C.) | Narrower, composed of three twisted threads (*Muppuri-nūl*) | Flows smoothly across the left shoulder, dividing gracefully below the chest | Elegant double-clasp (*Brahmagranthi*) with delicate downward ribbon tongue |
| **Later Chola** (12th–13th C.) | Ribbon bifurcates into distinct parallel strands | High-waist trajectory with secondary strand looping down toward the belt | Stylized clasp with flanking beaded flourishes and longer pendants |
| **Vijayanagara** (14th–16th C.) | Multi-stranded, heavily segmented beaded rope | Rigid, angular path across torso with multiple subsidiary decorative cords | Highly ornate jewel clasp with rigid vertical and lateral extensions |

#### Section II: Skandamālā (Shoulder Festoons)
The *Skandamālā* represents the fragrant garland or jeweled strand draped over the shoulders. In Pallava sculptures, it is virtually absent or represented by a soft natural fold. In Chola bronzes, it emerges as a crisp, circular floral rosette resting on the acromion with leafy pendants cascading down the upper arm. In Vijayanagara bronzes, it transforms into a thick, heavily stylized epaulet-like relief.

Source: South Indian Bronzes, C. Sivaramamurti; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_014",
        "study_id": "s_primer_008",
        "title": "Panchaloha Primer #8: Iconography Timeline — Armlets & Bracelets (Keyūra & Kaṅkaṇa)",
        "caption": "Evolution of arm ornaments (Keyūra, Aṅgada) and wristlets (Kaṅkaṇa, Valaya) reflecting dynastic metallurgical sophistication.",
        "text": """### Pañcaloha Primer #8: Iconography Timeline — Armlets (Keyūra) & Bracelets (Kaṅkaṇa)

The ornamentation of divine limbs in *Pañcaloha* bronzes is strictly governed by the canonical balance between metal adornment and anatomy. The *Keyūra* (upper armlet) and *Kaṅkaṇa* (wristlet or bracelet) serve as exquisite benchmarks of dynastic aesthetic ideals.

#### Section I: Anatomical Placement & Typology
* **Keyūra (Upper Armlet):** Secured tightly above the bicep, typically featuring a central ornamental crest (*Tulā-bandha*) pointing upward toward the shoulder.
* **Aṅgada:** An alternative spiral armlet, coiling gracefully around the upper arm like a sacred serpent.
* **Kaṅkaṇa / Valaya (Wristlets):** Worn at the wrist in singular or multiple bands, serving both as jewelry and as structural reinforcing rings for the casting.

#### Section II: Dynastic Stylistic Development

| Era | Keyūra Form | Crest Motif (*Tulā-bandha*) | Kaṅkaṇa Style |
| :--- | :--- | :--- | :--- |
| **Pallava** | Plain flat metal band or simple beaded circlet | Modest triangular projection or simple floral knot | Single, smooth ring or simple rounded torque |
| **Early Chola** | Triple-banded armlet with exquisite beaded rims | Glorious *Makara* or scrolling foliage (*Patra-latā*) crest | Two or three distinct rings: beaded central band flanked by smooth borders |
| **Later Chola** | Wider armlet with deeply chased filigree and pearl festoons | Tall, elaborate palmette crest with scrolling tendrils | Multiple grouped bangles with pronounced central cabochon gems |
| **Vijayanagara** | Broad, cuff-like ornament encrusted with dense patterns | Rigid, towering triangular crest with stepped finials | Heavy stacked rows of bracelets forming an elaborate articulated sleeve |

#### Section III: Curatorial Significance
In authentic South Indian lost-wax casting, the undercutting beneath the *Keyūra* reveals the master sculptor's skill. Chola sthapatis meticulously chiseled away wax behind the crest to create floating openwork relief, whereas later mass castings display solid cast webs between the ornament and arm.

Source: Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; South Indian Bronzes, C. Sivaramamurti; Mayamata."""
    },
    {
        "id": "pl_primer_015",
        "study_id": "s_primer_009",
        "title": "Panchaloha Primer #9: Iconography Timeline — Kaṭisūtra & Mekhalā (Waistbands & Girdles)",
        "caption": "Chronological evolution of sacred girdles (Kaṭisūtra, Mekhalā) and the iconic Simhamukha lion-clasp in South Indian bronzes.",
        "text": """### Panchaloha Primer #9: Iconography Timeline — Kaṭisūtra & Mekhalā (Waistbands & Girdles)

The *Kaṭisūtra* (sacred waist cord) and *Mekhalā* (jeweled hip girdle) form the structural and visual nexus of South Indian bronze iconography. Securing the divine lower garment (*Antarīya* or *Vastra*), the waistband evolved into a masterwork of decorative bronze smithing.

#### Section I: Structural Elements of the Sacred Girdle
* **Simhamukha (Lion-Face Clasp):** The central front buckle depicting the fierce, protective face of a lion (*Kīrtimukha* / *Simhamukha*), from whose jaws issue pearl garlands and scrolling ribbons.
* **Uru-dāma (Thigh Loops):** Broad, looping garlands that sweep downward from the clasp across the outer thighs, forming graceful festoons.
* **Pralamba-hāra:** Vertical pendant strands that hang along the center of the groin and outer thighs, terminating in floral buds or bells.

#### Section II: Dynastic Stylistic Chronology

| Dynastic Epoch | Simhamukha Clasp | Thigh Loops (*Uru-dāma*) | Drapery Folds & Sashes |
| :--- | :--- | :--- | :--- |
| **Pallava** (7th–9th C.) | Broad cloth sash tied in a simple loop; Simhamukha absent or primitive | Subtle, gentle single loop hanging naturally over thighs | Free-flowing, natural cloth sashes cascading softly along outer flanks |
| **Early Chola** (10th–11th C.) | Majestic Simhamukha clasp of exquisite proportions with lively facial modeling | Crisp double loops curving symmetrically with perfect rhythmic tension | Symmetrical side ribbons tied in crisp bows with curling swallow-tail ends |
| **Later Chola** (12th–13th C.) | Clasp becomes broader and more decorative with open jaws emitting floral sprays | Triple loops adorned with pearl strings (*Muktā-jāla*) and hanging bell-pendants | Denser, stiffer sashes with pronounced horizontal pleats |
| **Vijayanagara** (14th–16th C.) | Formalized, geometric lion mask with stylized bulging eyes and formal scrollwork | Dense, rigid cascade of multiple looping chains covering much of the thighs | Stiff, fan-shaped pleated side drapery standing out perpendicularly |

Source: Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao; South Indian Bronzes, C. Sivaramamurti."""
    },
    {
        "id": "pl_primer_016",
        "study_id": "s_primer_010",
        "title": "Panchaloha Primer #10: Iconography Timeline — Weapons: Aṅkuśa & Pāśa (Elephant Goad & Noose)",
        "caption": "Temporal evolution of the elephant goad (Aṅkuśa) and cosmic noose (Pāśa) held in divine secondary hands across South Indian epochs.",
        "text": """### Pañcaloha Primer #10: Iconography Timeline — Āyudhas: Aṅkuśa & Pāśa (Elephant Goad & Noose)

Among the primary divine emblems (*Āyudhas*) held in the secondary hands of South Indian deities—notably Gaṇeśa, Śiva, Durgā, and various forms of Viṣṇu—the *Aṅkuśa* (elephant goad) and *Pāśa* (cosmic noose) are invaluable chronological touchstones.

#### Section I: Theological Meaning of the Emblems
* **Aṅkuśa (The Elephant Goad):** Represents the power of divine restraint and discipline (*Jñāna-śakti*). Just as a wild elephant is subdued by the goad, the unruly human ego (*Ahaṅkāra*) and sensual desires are subdued by divine wisdom.
* **Pāśa (The Cosmic Noose):** Represents divine attachment and cosmic liberation (*Kriyā-śakti*). The noose binds the devotee away from worldly illusions (*Māyā*) and draws the soul back to the cosmic source.

#### Section II: Morphological Evolution Across Dynasties

| Dynastic Epoch | Century | Aṅkuśa (Elephant Goad) Characteristics | Pāśa (Cosmic Noose) Characteristics |
| :--- | :--- | :--- | :--- |
| **Pallava** | 7th–9th C. CE | Simple, utilitarian hook; short shaft; direct resemblance to practical elephant-driver's tool | Naturalistic, flexible rope loop; single cord without decorative flourishes |
| **Early Chola** | 10th–11th C. CE | Slender, beautifully balanced weapon; pointed hook emerging with a subtle flame finial (*Jvālā*) | Elegant double-looped rope; graceful central knot; fluid tension cast in bronze |
| **Later Chola** | 12th–13th C. CE | Hook flanked by pronounced lateral flame tongues; stepped socket ring on shaft | More complex knotting; rope splits into three stylized parallel cord loops |
| **Vijayanagara** | 14th–16th C. CE | Highly ornate; hook engulfed in elaborate baroque flame crests; heavy ribbed handle | Rigid, decorative loop terminating in ornate tassel pendants and floral knobs |

#### Section III: Grip and Axis Alignment
In Early Chola bronzes, the *Āyudhas* are held naturally between the index and middle fingers (*Kartarīmukha*) with the weapon upright and self-supporting. In later periods, the weapon is often cast with a supporting lotus stalk (*Padma-nāla*) connecting it solidly to the deity's hand or palm for structural reinforcement.

Source: Kāśyapa Śilpa Śāstra; Mānasāra; Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

# ==============================================================================
# MYTHICS (SERIES 5) — BATCH 2 (PLATES 9 TO 16)
# ==============================================================================
MYTHICS_BATCH2 = [
    {
        "id": "pl_mythics_009",
        "study_id": "s_mythics_006",
        "title": "Mythics #6: Aṣṭa-Nāga (The Eight Sacred Serpent Kings)",
        "caption": "The eight primordial serpent kings presiding over the subterranean realms (Pātāla) and celestial waters in South Indian iconography.",
        "text": """### Mythics #6: Aṣṭa-Nāga (The Eight Sacred Serpent Kings)

In Hindu mythology and *Śilpa Śāstra* iconography, the **Aṣṭa-Nāgas** are the eight sovereign serpent kings who dwell in the subterranean cosmic realm of *Pātāla*. Revered as primordial guardians of the subterranean treasures (*Nidhi*), fertility, and the cosmic waters, they occupy a revered position in temple architecture and sacred bronzes.

#### Section I: Canonical Taxonomy of the Eight Serpent Kings

| Sanskrit Name | Cardinal Direction | Distinguishing Form & Color | Theological Attribute |
| :--- | :--- | :--- | :--- |
| **Ananta (Śeṣa)** | Center / Cosmic Nadir | Multi-headed (seven or thousand hoods), white as autumn moon | The Eternal couch of Viṣṇu supporting the cosmos; cosmic timelessness |
| **Vāsuki** | East | Seven-hooded, pearl-white or glistening gold | The celestial churning rope of Mt. Mandara during *Samudra Manthana*; Śiva’s neck ornament |
| **Takṣaka** | North | Nine-hooded, fiery crimson / blood-red | Sovereign king of serpents; master of lethal speed and esoteric wisdom |
| **Karkoṭaka** | West | Three- or seven-hooded, dark azure or obsidian black | The transformer of King Nala; wielder of transformative venom |
| **Padma** | South | Five-hooded, lotus-pink or iridescent emerald | Custodian of celestial lotuses and sovereign aquatic wealth |
| **Mahāpadma** | Southeast | Seven-hooded, brilliant golden white | Guardian of transcendent treasures (*Padma-nidhi*) and sacred lakes |
| **Śaṅkha** | Northwest | Multi-hooded, pale yellow or conch-shell white | Bearer of primordial sound (*Śaṅkha*) and auspicious longevity |
| **Kulika** | Northeast | Nine-hooded, smoke-grey or deep amethyst | Sovereign mystic guardian of the celestial northeastern portal |

#### Section II: Iconographic Representations in Bronzes
In South Indian sacred bronzes, the Aṣṭa-Nāgas are cast in three canonical formats:
* **Theriomorphic (Pure Serpent):** Coiled bodies forming protective spirals with raised multi-hooded canopies (*Phana*), crowned with the luminous serpent gem (*Nāgamaṇi*).
* **Anthropo-zoomorphic (Nara-Nāga):** Human torso from the waist upward with serene divine countenance, hands joined in *Añjali Mudrā* (supplication), and coiled serpentine lower body.
* **Divine Attributes:** Adorning Śiva as sacred ornaments—Vāsuki around his neck, Karkoṭaka as a bangle, and Takṣaka as an ankle cord—symbolizing mastery over death and poison (*Viṣa*).

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao; Mayamata."""
    },
    {
        "id": "pl_mythics_010",
        "study_id": "s_mythics_007",
        "title": "Mythics #7: Aṣṭa-Dikpālaka (The Eight Directional Guardians & Their Vāhanas)",
        "caption": "The eight cosmic guardians of space presiding over the cardinal and intercardinal compass directions in temple iconography.",
        "text": """### Mythics #7: Aṣṭa-Dikpālaka (The Eight Directional Guardians & Their Vāhanas)

The **Aṣṭa-Dikpālakas** (Guardians of the Eight Quarters) are the divine Regents of Space (*Lokapālas*) appointed to protect the universe from entropy and demonic disruption. In classical temple architecture, they are enshrined in the ceiling panels (*Vitāna*) or cardinal niches of the *Maha-maṇḍapa*, framing the cosmic sanctum.

#### Section I: Canonical Roster of the Eight Directional Guardians

| Guardian Deity | Direction | Celestial Mount (*Vāhana*) | Primary Weapon (*Āyudha*) | Cosmic Dominion |
| :--- | :--- | :--- | :--- | :--- |
| **Indra** | East (*Pūrva*) | Airāvata (Multi-tusked white elephant) | Vajra (Thunderbolt) | Lord of the Celestials and Heavens (*Svarga*) |
| **Agni** | Southeast (*Āgneya*) | Meṣa (Ram) | Śakti / Jvālā (Fiery Spear & Flames) | God of Cosmic Fire and Vedic Sacrifices |
| **Yama** | South (*Dakṣiṇa*) | Mahiṣa (Wild black buffalo) | Daṇḍa / Pāśa (Staff of Justice & Noose) | Lord of Dharma, Death, and Cosmic Justice |
| **Nirṛti** | Southwest (*Nairṛtya*) | Naravāhana (Man / Corpse) | Khaḍga (Sacred Two-Edged Sword) | Lord of Decay, Dissolution, and Ancestral Shadows |
| **Varuṇa** | West (*Paścima*) | Makara (Aquatic monster / Crocodile) | Pāśa (The Unbreakable Cosmic Noose) | Sovereign of the Waters, Oceans, and Cosmic Law (*Ṛta*) |
| **Vāyu** | Northwest (*Vāyavya*) | Mṛga (Swift Antelope / Deer) | Dhvaja / Aṅkuśa (Banner of Wind & Goad) | God of the Cosmic Wind and Vital Breath (*Prāṇa*) |
| **Kubera** | North (*Uttara*) | Nara / Aśva (Man or Divine Steed) | Gadā / Nakulī (Mace & Mongoose spitting gems) | Lord of Riches, Earthly Treasures, and Yakṣas |
| **Īśāna** | Northeast (*Īśāna*) | Vṛṣabha (Nandi the sacred white bull) | Triśūla (Three-Pronged Trident) | Sovereign Auspicious Aspect of Śiva; Cosmic Wisdom |

#### Section II: Sculptural Characteristics
In *Pañcaloha* bronzes, the Dikpālakas are cast as two-armed or four-armed regal entities wearing royal crowns (*Kirīṭa* or *Karaṇḍa*), adorned with fine ornaments, and seated gracefully in *Sukhāsana* or *Lalītāsana* atop their distinctive mounts.

Source: Kāśyapa Śilpa Śāstra, Mānasāra; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_011",
        "study_id": "s_mythics_008",
        "title": "Mythics #8: Asuras (Demons, Antagonists & Chthonic Beings in Sacred Bronzes)",
        "caption": "Iconography and theology of demonic antagonists, subterranean Daityas, and their dynamic vanquishing in classical South Indian bronzes.",
        "text": """### Mythics #8: Asuras (Demons, Antagonists & Chthonic Beings in Sacred Bronzes)

In the Hindu cosmic order, the **Asuras** are the elder children of Sage Kaśyapa and Diti, engaged in eternal dynamic tension with the *Devas*. Far from simple personifications of evil, the Asuras represent the powerful forces of physical inertia, egotistical ambition (*Ahaṅkāra*), and material density that must be subjugated by divine wisdom (*Jñāna*).

#### Section I: Iconographic Codification of Demonic Beings
*Śilpa Śāstras* prescribe strict visual canons to distinguish Asuric figures from peaceful (*Śānta*) and divine deities:
* **Facial Features:** Bulging round eyes (*Vṛtta-netra*), ferocious curved fangs protruding from the lips (*Daṃṣṭra*), knitted eyebrows (*Bhrukuṭī*), and fiery flaming hair swept upward (*Ūrdhva-keśa*).
* **Body Habitus:** Burly, heavily muscled physiques representing brute material force, often posed in dynamic combative attitudes (*Ālīḍhāsana* or *Pratyālīḍhāsana*).
* **Primary Weapons:** Heavy clubs (*Gadā*), serrated swords (*Khaḍga*), and heavy leather shields (*Kheṭaka*).

#### Section II: Iconic Vanquished Asuras in South Indian Art

| Vanquished Asura | Subjugating Deity | Physical Form | Theological Symbolism |
| :--- | :--- | :--- | :--- |
| **Apasmāra-Puruṣa** | Śiva Naṭarāja | Diminutive dwarf holding a serpent beneath Śiva’s right foot | The crushing of spiritual ignorance and cosmic illusion |
| **Mahiṣāsura** | Durgā / Mahiṣāsuramardinī | Hybrid buffalo-man emerging from a decapitated buffalo body | Destruction of stubborn ignorance, tamas, and untamed animal fury |
| **Hiraṇyakaśipu** | Narasiṃha | King laid across divine thighs with chest cleaved open | The shattering of mortal arrogance and proof of divine omnipresence |
| **Jalandhara** | Śiva (Jalandharavadha) | Titan formed from ocean fire, cleaved by the divine discus | Overcoming arrogance born of invincible elemental boons |

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_mythics_012",
        "study_id": "s_mythics_009",
        "title": "Mythics #9: Aśvins (The Twin Celestials of Dawn & Divine Physicians)",
        "caption": "The twin horse-headed or youthful solar deities (Nāsatya and Dasra) presiding over medicine, divine rejuvenation, and the morning dawn.",
        "text": """### Mythics #9: Aśvins (The Twin Celestials of Dawn & Divine Physicians)

The **Aśvins** (also venerated as *Aśvinī-kumāras*, *Aśvinau*, or individually as *Nāsatya* and *Dasra*) are the twin divine physicians of the gods (*Deva-vaidyas*). Born to Sūrya (the Sun God) and his consort Saṃjñā while both took the form of mares (*Aśvā*), the twins embody the pre-dawn glow of twilight, vitality, medical healing, and eternal youth.

#### Section I: Canonical Typology and Iconography
* **Youthful Splendor:** Represented as exceptionally handsome, lustrous twin youths, perfectly matched in stature, facial features, and attire, embodying the harmony of paired opposites.
* **Equine Association:** They ride in a golden, three-wheeled chariot drawn by swift, untiring horses or celestial birds, preceding the dawn carriage of Sūrya.
* **Attributes:**
  - Right hands: Hold medicinal herbs (*Auṣadhi*) or a sacred spear.
  - Left hands: Hold jars filled with divine ambrosia (*Amṛta-kalaśa*) or sacred medicine books.
  - In certain regional representations, they are depicted with horse heads (*Aśva-mukha*) on human bodies, signifying their miraculous equestrian birth.

#### Section II: Theological Significance & Temple Worship
* In Vedic literature, the Aśvins are invoked to restore sight to the blind, youth to the aged (as in the famous rejuvenation of Sage Cyavana through *Cyavanaprāśa*), and to heal the wounded in battle.
* In South Indian temple precincts, the Aśvins are frequently installed flanking the central solar sanctum in *Sūrya-maṇḍalas*, serving as heralds of light and patrons of traditional Ayurvedic healers (*Vaidyas*).

Source: Rigveda Saṃhitā; Mayamata; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_013",
        "study_id": "s_mythics_010",
        "title": "Mythics #10: Bali / Mahābali (The Daitya King of Dharma & Devotion)",
        "caption": "The noble Asura sovereign Mahābali, renowned for supreme generosity, whose surrender to Vāmana-Trivikrama earned dominion over the netherworld.",
        "text": """### Mythics #10: Bali / Mahābali (The Daitya King of Dharma & Devotion)

**Mahābali** (or King Bali), the grandson of the devout Prahlāda and son of Virocana, stands as one of the most revered figures in Puranic lore. Though born of the Asura lineage, Bali was a monarch of unyielding righteousness (*Dharma*), boundless charity (*Dāna*), and profound devotion to truth.

#### Section I: The Vāmana-Trivikrama Encounter
Having performed ninety-nine *Aśvamedha* sacrifices, Bali’s moral sovereignty threatened the dominion of Indra and the Devas. Viṣṇu incarnated as the dwarf celibate youth **Vāmana** to restore cosmic equilibrium:
1. **The Three Paces:** Vāmana arrived at Bali’s sacrificial arena requesting merely three paces of land measured by his tiny feet. Despite the warning of his preceptor Śukrācārya, Bali affirmed his sacred promise.
2. **The Cosmic Expansion (*Trivikrama*):** As the water of the gift was poured (*Dāna-dhārā*), the boy assumed infinite cosmic proportions (*Viśvarūpa*). With one step he encompassed the earth, with the second the heavens.
3. **The Supreme Sacrifice:** Finding nowhere for the third step, Bali humbly bowed his crowned head, offering it as the footstool for the Lord’s stride. Pleased with his unshakeable integrity, Viṣṇu bestowed upon him sovereign rule over the paradise realm of *Sutala* (in *Pātāla*), promising to serve as his eternal personal gatekeeper.

#### Section II: Iconographic Representation in Temple Panels
In South Indian relief panels and bronzes celebrating the *Trivikrama* cosmic epiphany (as at Mahabalipuram and Ulagalantha Perumal temples):
* **King Bali:** Rendered beside Vāmana holding a golden water vessel (*Kamaṇḍalu*), performing the sacred rite of pouring water to seal the gift.
* **Retinue:** Flanked by his devoted queen Vindhyāvalī and the one-eyed preceptor Śukrācārya gesturing in warning.
* **Celebration:** His annual return from the netherworld to visit his beloved subjects forms the spiritual core of the vibrant harvest festival of **Oṇam** (*Tiruvōṇam*).

Source: Vāmana Purāṇa; Bhāgavata Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_014",
        "study_id": "s_mythics_011",
        "title": "Mythics #11: Bhūtas (The Elemental Spirits & Attendants of Śiva)",
        "caption": "The elemental spirits, nature goblins, and cosmic attendants of Śiva (Gaṇa-bhūtas) depicted with humorous, expressive vitality.",
        "text": """### Mythics #11: Bhūtas (The Elemental Spirits & Attendants of Śiva)

The **Bhūtas** (literally "those who have come into being") are elemental spirits and nature entities closely allied with Śiva's sacred retinue (*Gaṇa-bhūtas*). Created from the primal elements (*Pañcamahābhūtas*), they serve as cosmic gatekeepers, protectors of wilderness thresholds, and exuberant celebrants of divine dance.

#### Section I: Iconographic Codification of Bhūtas
In South Indian temple friezes and sacred bronzes, the Bhūtas are sculpted with extraordinary creative freedom and playful expressiveness:
* **Physique:** Diminutive height with swollen, pot-bellied torsos (*Kumbhodara*), short bowed legs, and round bulbous faces (*Vikṛtānana*).
* **Gestures and Postures:** Depicted in vigorous dancing postures (*Nṛtya*), leaping, rolling, or supporting heavy temple plinths (*Bhūta-mālā*) with both upraised hands.
* **Musical Roles:** Accompanists in the celestial orchestra of Śiva’s cosmic dance, playing percussion instruments (*Mṛdaṅga*, *Dundubhi*, *Ḍamaru*), blowing conch trumpets, or clashing cymbals (*Tāla*).
* **Zoomorphic Variations:** Many Bhūtas are sculpted with animal heads—lions, boars, owls, or rams—signifying their primal kinship with the untamed forces of nature.

#### Section II: Distinct Categories of Elemental Entities

| Entity Class | Defining Characteristics | Ritual Context |
| :--- | :--- | :--- |
| **Gaṇa-bhūta** | Playful, benign attendants of Śiva and Gaṇeśa | Integrated into temple base friezes and festive procession chariots |
| **Preta** | Emaciated spirits awaiting ancestral rites | Flanking cemetery guardians and fierce Śākta deities |
| **Piśāca** | Flesh-eating nocturnal entities | Attendants of Bhairava and Cāmuṇḍā |
| **Vetāla** | Vampiric entities possessing corporeal bodies | Steeds or heralds of sorcerous and protective village deities |

Source: Kālikā Purāṇa; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_015",
        "study_id": "s_mythics_012",
        "title": "Mythics #12: Dvārapālas (Temple Sanctuary Door Guardians & Sentinels)",
        "caption": "Monumental sanctuary sentinels flanking the Garbhagṛha door, bearing sectarian emblems and wielding the commanding mace of authority.",
        "text": """### Mythics #12: Dvārapālas (Temple Sanctuary Door Guardians & Sentinels)

**Dvārapālas** (Sanctuary Door Guardians) are monumental sentinels stationed in pairs flanking the entrance to the inner sanctum (*Garbhagṛha*) of Hindu temples. Their sacred duty is twofold: to protect the sanctum from psychic and physical impurity, and to test the spiritual readiness of approaching devotees before granting entry to the presence of the Supreme Divinity.

#### Section I: Canonical Stance and Weaponry
* **The Royal Mace (*Gadā*):** The guardian leans authoritatively on a massive, vertically placed mace, which represents sovereign power to discipline and destroy ignorance.
* **The Warning Gesture (*Tarjanī Mudrā*):** The raised forefinger warns the impure not to enter without solemn reverence and ethical purity.
* **Dynamic Stance (*Vīrāsana* / *Dvibhaṅga*):** One foot is planted firmly on the pedestal while the other rests casually on the coil of a serpent or mace flange, exuding supreme relaxed vigilance.

#### Section II: Sectarian Typologies Across Traditions

| Temple Sector | Canonical Guardian Pairs | Characteristic Emblems (*Āyudhas*) | Facial Demeanor |
| :--- | :--- | :--- | :--- |
| **Śaiva Shrines** | Nandi & Mahākāla; Heramba & Bhṛṅgi; Durmukha & Bījāpura | Triśūla (Trident), Paraśu (Axe), miniature horns in hair | Fierce gaze, sharp fangs (*Daṃṣṭra*), knitted brow, cobra cords |
| **Vaiṣṇava Shrines** | Jaya & Vijaya; Caṇḍa & Pracaṇḍa; Pūrṇa & Puṣkara | Śaṅkha (Conch) and Cakra (Discus) in upper hands | Regal, serene countenance, cylindrical Kirīṭamakuṭa |
| **Śākta Shrines** | Vetāla & Karata; Piṅgalākṣa & Bhrukuṭa; Raktākṣa & Sulocana | Kheṭaka (Shield), Khaḍga (Sword), Pāśa (Noose) | Intense, dynamic feminine or fierce sentinel demeanor |
| **Gaurī Shrines** | Jayā & Vijayā; Ajitā & Aparājitā; Vibhaktā & Maṅgalā | Lotus bud (*Padma*), fly-whisk (*Cāmara*), protective staff | Graceful, smiling feminine sentinels (*Dvārapālikās*) |

Source: Mayamata, Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_016",
        "study_id": "s_mythics_013",
        "title": "Mythics #13: Dīpalakṣmī (The Sacred Maiden of Perpetual Votive Light)",
        "caption": "The graceful anthropomorphic bronze lamp-bearer holding the consecrated oil basin, symbolizing continuous devotion and auspicious prosperity.",
        "text": """### Mythics #13: Dīpalakṣmī (The Sacred Maiden of Perpetual Votive Light)

**Dīpalakṣmī** (the Lady of the Lamp) is one of the most celebrated and beloved sculptural forms in South Indian sacred metallurgy. Consecrated as an anthropomorphic votive lamp (*Dīpa-stambha*), the bronze depicts an auspicious maiden holding an oil basin, embodying the eternal flame of devotion (*Nitya-ārādhanā*) and the domestic grace of Goddess Lakṣmī.

#### Section I: Iconographic Structure and Ornamentation
* **The Sacred Vessel (*Dīpa-pātra*):** The maiden holds a circular or shallow oval oil bowl between both hands directly before her waist or solar plexus. In elaborate ceremonial variants, multiple tiered oil wicks are balanced atop her head or held in cascading lateral lamps.
* **Bodily Posture:** Cast in graceful *Samabhaṅga* (erect balance) or subtle *Dvibhaṅga* (two-fold gentle flexion), resting upon a tiered circular lotus pedestal (*Padmapīṭha*).
* **Attire and Coiffure:**
  - Wears a tightly clinging pleated silk lower garment (*Antarīya*) incised with delicate floral lozenges.
  - The hair is dressed into an elaborate side bun (*Dhammilla*) or braided in a long, exquisite plait (*Keśapāśa*) cascading down the back, adorned with floral brooches.
  - A friendly sacred parrot (*Śuka*) is frequently perched upon her left shoulder, whispering divine mantras into her ear.

#### Section II: Metallurgical and Ritual Function
* In temple rituals, the continuous burning of the wick fueled by clarified cow’s butter (*Ghee*) or sesame oil represents the dispelling of spiritual darkness (*Tamas*) and the descent of divine illumination (*Sattva*).
* During the Later Chola, Nayaka, and Vijayanagara epochs, royal patrons and wealthy merchant guilds commissioned life-size *Dīpalakṣmī* bronzes to stand perpetually in the sanctum corridor, serving as perpetual proxies of the donor’s eternal supplication before the deity.

Source: South Indian Bronzes, C. Sivaramamurti; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch2():
    print("Beginning curation of Batch 2 (Plates 9 to 16) for Panchaloha Primer and Mythics...\n")
    
    # -------------------------------------------------------------------------
    # Phase 1: PostgreSQL Update
    # -------------------------------------------------------------------------
    print("--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    
    for plate in PRIMER_BATCH2:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH2:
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
    
    for plate in PRIMER_BATCH2:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH2:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Mythics] {plate['id']}: {plate['title']}")
        
    duck_conn.close()
    print("DuckDB updates committed successfully!\n")
    print("Batch 2 curation complete for both series!")

if __name__ == "__main__":
    curate_batch2()
