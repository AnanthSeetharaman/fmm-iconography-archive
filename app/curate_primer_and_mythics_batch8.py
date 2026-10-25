"""
Curate Batch 8 for Panchaloha Primer (Plates 57–58, COMPLETED!) and Mythics (Plates 57–62).
Ensures proper markdown linebreaks, structured headings, canonical Shilpa Shastra scholarship,
clean titles, markdown tables, and complete elimination of 5 MM / FIVE / URLs watermarks.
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
# PANCHALOHA PRIMER (SERIES 1) — BATCH 8 (PLATES 57 TO 58 — COMPLETING SERIES 1!)
# ==============================================================================
PRIMER_BATCH8 = [
    {
        "id": "pl_primer_057",
        "study_id": "s_primer_050",
        "title": "Panchaloha Primer #50: Key Iconographical Attributes — Gaṇeśa",
        "caption": "Canonical iconographic criteria and measurement canons for Lord Gaṇapati in sitting, standing, and dancing forms.",
        "text": """### Panchaloha Primer #50: Key Iconographical Attributes — Gaṇeśa

In classical Āgamic and Śilpa texts, **Gaṇeśa** (Vighneśvara, Mahāgaṇapati) occupies a foundational position as the remover of obstacles (*Sarvavighnahara*). His iconographic parameters require a harmonious fusion of elephantine features (*Gajamukha*) and dwarfish corpulence (*Lambodara*), governed by specific iconometric ratios.

#### Section I: Postural & Seat Canons (*Āsana & Sthānaka*)
* **Sitting Posture (*Upaviṣṭa*):** According to standard Āgamic rules, the left leg is folded and resting flat horizontally on the pedestal (*Padmāsana*), while the right leg is drawn up vertically (*Utkuṭikāsana*) or crossed so its foot rests near the left thigh. Due to the capacious belly (*Lambodara*), classical Sthapatis often place the right foot firmly on the pedestal or folded slightly to support the physical balance of the bronze casting.
* **Standing Posture (*Sthānaka*):** Depicted in *Samabhaṅga* (erect balance), *Dvibhaṅga* (subtle hip tilt), or *Tribhaṅga* (triple flexure in narrative and playful bronzes).
* **Dancing Posture (*Nṛtta Gaṇapati*):** Shown balancing dynamically on one foot with the other raised in *Kuñcita* or *Bhujaṅgatrāsita* pose, surrounded by a flame prabhāmaṇḍala.
* **Seats & Mounts (*Āsana / Vāhana*):** Usually seated upon an expanded double lotus (*Viśvapadmāsana*), or mounted upon his celestial rodent vehicle (*Mūṣika*), or in rare tantric forms, upon a majestic lion (*Siṃhāsana* / *Heramba Gaṇapati*).

#### Section II: Anatomical & Iconographic Specifications

| Anatomical Feature | Canonical Canon | Sculptural Significance |
| :--- | :--- | :--- |
| **Abdomen (*Udara*)** | **Lambodara** | Vast, capacious belly containing the cosmic egg (*Brahmāṇḍa*); encircled by the serpent belt (*Udara-bandha*) |
| **Trunk (*Tuṇḍa*)** | **Idampuri vs. Valampuri** | Usually curled gracefully to the left (*Idampuri*), dipping into the modaka sweetmeat; rarely curled to the right (*Valampuri*), representing intense solar energy |
| **Ears (*Karṇa*)** | **Śūrpakarṇa** | Large, broad winnowing basket ears symbolizing the winnowing of truth (*Dharma*) from cosmic illusion (*Māyā*) |
| **Tusks (*Danta*)** | **Ekadanta** | Intact right tusk and broken left tusk (sacrificed to inscribe the *Mahābhārata* or hurled at the moon) |
| **Crown (*Makuṭa*)** | **Karaṇḍa Makuṭa** | Tiered basket-shaped crown adorned with pearl strings, lotus rosettes, and an auspicious crescent moon (*Candra-kalā*) |
| **Sacred Cord (*Upavīta*)** | **Vyāla / Nāga Yajñopavīta** | Sacred thread fashioned from a live serpent or pearl strand draped across the left shoulder down to the right hip |

#### Section III: Typical Four-Armed Armament (*Caturbhuja Gaṇapati*)
1. **Upper Right Hand (*Ūrdhva-hasta*):** Holds the elephant goad (**Aṅkuśa**), symbolizing impulse control and directional discipline.
2. **Upper Left Hand (*Ūrdhva-hasta*):** Holds the divine noose (**Pāśa**), symbolizing the ensnaring of worldly attachments.
3. **Lower Right Hand (*Pūrva-hasta*):** Holds the broken tusk (**Danta**) or displays the gesture of reassurance (**Abhaya-hasta**).
4. **Lower Left Hand (*Pūrva-hasta*):** Holds the sweet modaka bowl (**Modaka-pātra**), upon which the tip of his trunk delicately rests.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_primer_058",
        "study_id": "s_primer_051",
        "title": "Panchaloha Primer #51: Canonical Conclusion & Archival Colophon",
        "caption": "The definitive structural synthesis of the Sūtra plumb-line system, lost-wax metallurgy, and traditional Sthapati transmission.",
        "text": """### Panchaloha Primer #51: Canonical Conclusion & Archival Colophon

The casting of a South Indian sacred bronze (**Pañcaloha Vigraha**) is the ultimate synthesis of sacred geometry (*Śilpa Śāstra*), ritual technology (*Āgama*), and metallurgical mastery (*Cire-perdue* / *Madhūcchiṣṭa-vidhāna*). This concluding plate synthesizes the foundational coordinate axes and the hereditary lineage that sustain this living tradition.

#### Section I: The Six Fundamental Plumb-Lines (*Ṣaṭ-Sūtra*)
Every sacred bronze is structured around a three-dimensional coordinate matrix established prior to wax sculpting:

| Plumb-Line (*Sūtra*) | Directional Axis | Canonical Definition & Sculptural Function |
| :--- | :--- | :--- |
| **Brahmasūtra** | Central Vertical Axis | The primary axial plumb-line dropping vertically from the crown (*Uṣṇīṣa*), through the forehead, navel, and genitals to the midpoint between the heels. |
| **Pṛṣṭhasūtra** | Posterior Axial Line | The vertical plumb-line along the spine, defining dorsal curvature, shoulder blade alignment, and postural flexion. |
| **Pārśvasūtras (2)** | Lateral Flank Lines | Bilateral vertical lines dropping from the armpits (*Kakṣa*) down the lateral flanks to the outer ankle bones (*Gulphau*). |
| **Kakṣasūtras (2)** | Axillary Boundary Lines | Auxiliary lateral cords defining thoracic breadth, chest expansion, and breast symmetry. |
| **Mānasūtra** | Primary Proportion Line | The baseline of proportional measures defining vertical intervals in *Aṅgulas* and *Tālamānas*. |

#### Section II: Summary of the Lost-Wax Casting Cycle (*Madhūcchiṣṭa-vidhāna*)
1. **Wax Model Creation (*Ālekhya / Madana-nirmāṇa*):** Prepared using beeswax, dammar resin (*Vṛkṣa-dhūpa*), and sesame oil according to exact tāla ratios.
2. **Clay Mould Encasement (*Karu-kattal*):** Application of three successive coats of Cauvery alluvial silt (fine inner silt, sandy loam, and reinforced cow-dung/chaff outer core).
3. **Dewaxing (*Karu-urukkal*):** Inverting the dried mould and firing it to melt and expel the wax core, leaving an intricate negative cavity.
4. **Alloy Fusion & Pouring (*Loha-drāvaṇa & Vārcchi*):** Melting the Pañcaloha alloy (copper, zinc, tin, silver, gold) and pouring the molten stream continuously into the red-hot preheated mould.
5. **Chiselling & Finishing (*Cittirai-vēlai*):** Breaking the cooled mould, grinding sprues, detailed chasing of ornamentation, and the climactic consecration ritual of opening the eyes (**Netronmīlana**).

#### Archival Colophon
* **Monograph Series:** Five Metal Masonry Iconographical Studies — Series 1: Panchaloha Primer.
* **Archival Plates Completed:** 58 of 58 Plates catalogued, cleansed, enriched, and canonized.
* **Canonical Authorities Consulted:** *Kāśyapa Śilpa Śāstra*, *Mānasāra*, *Mayamata*, *Śilpa Ratna*, *Kāraṇāgama*, *Vaikhānasāgama*, and the authoritative research of Prof. S.K. Ramachandra Rao & T.A. Gopinatha Rao."""
    }
]

# ==============================================================================
# MYTHICS (SERIES 5) — BATCH 8 (PLATES 57 TO 62)
# ==============================================================================
MYTHICS_BATCH8 = [
    {
        "id": "pl_mythics_057",
        "study_id": "s_mythics_053",
        "title": "Mythics #54: Uccaiḥśravas (The Seven-Headed Divine Stallion & King of Horses)",
        "caption": "The primordial seven-headed white stallion born of the Samudra Manthana, mount of Indra and king of horses.",
        "text": """### Mythics #54: Uccaiḥśravas (The Seven-Headed Divine Stallion & King of Horses)

In Hindu mythology and classical iconography, **Uccaiḥśravas** (literally 'He of the High Neigh' or 'Upright Ears') is the monarch of all equine beings and the personal mount (*Vāhana*) of Indra, sovereign of the celestial gods.

#### Section I: Mythological Origins & Emergence
* **The Churning of the Ocean (*Samudra Manthana*):** When Devas and Asuras churned the cosmic ocean of milk using Mount Mandara and the serpent Vāsuki, Uccaiḥśravas arose as one of the fourteen miraculous treasures (*Ratnas*).
* **The Quintessence of Whiteness:** He is praised in the *Mahābhārata* and *Viṣṇu Purāṇa* as the whitest of all horses, radiating the pure luster of camphor, pearl, and the autumn moon.
* **The Celestial Steed of Indra:** Recognizing his peerless speed and divine beauty, Indra claimed Uccaiḥśravas as his royal vehicle. In the *Bhagavad Gītā* (10.28), Lord Kṛṣṇa declares his supreme manifestation among horses: *"Among horses, know Me to be Uccaiḥśravas, begotten of nectar"* (*Uccaiḥśravasam aśvānāṃ viddhi mām amṛtodbhavam*).

#### Section II: Iconographical Specifications

| Feature | Canonical Representation | Symbolism & Textual Citation |
| :--- | :--- | :--- |
| **Heads (*Śiras*)** | Seven equine heads arranged harmoniously or fanned laterally | Mastery over the seven solar rays (*Sapta-raśmi*) and the seven horses of Sūrya |
| **Color (*Varṇa*)** | Resplendent immaculate white (*Śaṅkhendu-dhavala*) | Sāttvika purity and luminous celestial speed |
| **Mane & Headbands** | Flowing silky manes adorned with gem-encrusted diadems | Celestial majesty; harnesses decorated with bells (*Kiṅkiṇī*) |
| **Posture (*Gati*)** | Prancing, cantering, or in full aerial stride (*Aśva-gati*) | Boundless kinetic power and uninhibited speed across celestial spheres |
| **Adornment** | Ornate saddlecloth, pearl-fringed breastbands, and gilded stirrups | Royal sovereign mount of the lord of heaven |

#### Narrative & Cultural Context
In the *Mahābhārata* (Ādi Parva), Uccaiḥśravas becomes the subject of a famous wager between the serpent mother Kadrū and the eagle mother Vinatā regarding the color of his tail. Kadrū ordered her black serpents to attach themselves to his tail, deceiving Vinatā and enslaving her until Garuḍa redeemed her by bringing the nectar of immortality.

Source: Mahābhārata (Ādi Parva); Viṣṇu Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_058",
        "study_id": "s_mythics_054",
        "title": "Mythics #55: Urvaśī (The Sovereign Celestial Apsaras Born of Nārāyaṇa's Thigh)",
        "caption": "The foremost celestial nymph, born of the thigh of Sage Nārāyaṇa to humble the pride of Indra.",
        "text": """### Mythics #55: Urvaśī (The Sovereign Celestial Apsaras Born of Nārāyaṇa's Thigh)

**Urvaśī** is regarded in classical Purāṇic literature and temple sculpture as the foremost of all celestial nymphs (*Apsarases*), celebrated for her peerless grace, virtuoso dancing in Indra's court, and her legendary mortal romance with King Purūravas.

#### Section I: Primordial Genesis from Nārāyaṇa's Thigh
* **Subduing Indra's Pride:** When Sage Nārāyaṇa was performing severe tapas in the Himalayas (Badarikāśrama), Indra felt threatened and dispatched legions of celestial sirens and Kāmadeva to disturb his meditation.
* **The Miraculous Creation:** Undisturbed, Sage Nārāyaṇa struck his thigh (**Ūru**) with a flower stalk. Instantly, a maiden of unearthly radiance manifested from his thigh, whose beauty completely eclipsed all of Indra's Apsarases combined. Named **Urvaśī** because she emerged from his thigh (*Ūru*), Nārāyaṇa presented her to Indra as a gift, utterly humbling Indra's celestial pride.

#### Section II: Iconographical Anatomy & Ornaments

| Iconographic Element | Canonical Specification | Aesthetic & Symbolic Significance |
| :--- | :--- | :--- |
| **Facial Countenance** | Single head, youthful, radiating serene erotic charm (*Śṛṅgāra-rasa*) | Supreme celestial beauty, almond eyes (*Padmapatrākṣī*) |
| **Coiffure (*Keśabandha*)** | Elongated, highly ornate topknot decorated with floral garlands and gems | Royal dancer coiffure (*Dhammilla* or *Makuṭa-keśa*) |
| **Posture (*Bhaṅga*)** | Pronounced triple flexure (**Tribhaṅgāsana**) | Fluidity of movement, rhythmic grace, and feminine charm |
| **Upper Limbs (*Bāhu*)** | Two arms (*Dvibhuja*): Right hand holds a blooming blue lotus (*Nīlotpala* / *Padma*); Left hand hangs gracefully along the hip (*Lola-hasta*) or holds drapery | Floral fragrance and nonchalant aristocratic poise |
| **Thorax & Waist** | Full, firm breasts (*Pīna-payodharā*) and extremely narrow waist (*Tanumadhyā*) | Classical poetic ideal of female perfection (*Padmiṇī-jāti*) |
| **Necklaces (*Hāra*)** | Multi-strand pearl chains draping between breasts (*Stanahāra*) | Luminous ornamentation contrasting with smooth gilded bronze |
| **Girdle (*Mekhalā*)** | Heavy jeweled hip-belt (*Ratna-avyāṅga* / *Kāñcī*) with lion-face buckle | Securement of fine diaphanous silk (*Kṣauma-vastra*) |
| **Leg Ornaments** | Beaded anklets (*Nūpura*) and foot rings | Resonating acoustic cadence during sacred celestial dance |

Source: Śrīmad Bhāgavatam; Matsya Purāṇa; Kālidāsa's *Vikramorvaśīyam*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_059",
        "study_id": "s_mythics_055",
        "title": "Mythics #56: Vāsuki (The Sovereign Serpent King & Cosmic Churning Rope)",
        "caption": "The supreme Nāgarāja who served as the cosmic churning cord at the Ocean of Milk and as Śiva's neck ornament.",
        "text": """### Mythics #56: Vāsuki (The Sovereign Serpent King & Cosmic Churning Rope)

In Hindu mythology, **Vāsuki** is celebrated as the sovereign king of the serpentine realm (*Nāgarāja* / *Nāgendra*). Renowned among the eight celestial serpents (*Aṣṭanāgas*), he personifies subterranean cosmic endurance, yogic mastery over venom, and unswerving devotion to Lord Śiva.

#### Section I: Mythological Origins & Cosmic Exploits
* **Lineage:** Born as the son of the progenitor sage Kaśyapa and Kadrū, the mother of all serpents. Along with Śeṣa and Takṣaka, Vāsuki rules the subterranean netherworld of *Pātāla*.
* **The Churning of the Ocean (*Samudra Manthana*):** When gods and demons sought the nectar of immortality (*Amṛta*), Vāsuki magnanimously offered his immense serpentine body as the churning rope wound around Mount Mandara. Despite enduring searing friction, intense heat, and spitting potent venom, he sustained the churning until the nectar and divine treasures emerged.
* **The Bowstring of Tripurasaṃhāra:** When Śiva set out in his cosmic chariot to destroy the three flying citadels of the Asuras (*Tripura*), Mount Meru served as his bow (*Pināka*), and Vāsuki offered himself as the bowstring.
* **Śiva's Sacred Adornment (*Sarpa-bhūṣaṇa*):** Pleased by his endurance and devotion, Lord Śiva wears Vāsuki perpetually coiled around his divine neck as an auspicious ornament, symbolizing transformed ego and harnessed cosmic energy.
* **Guardian of the Nether Regions:** In cosmological texts, Vāsuki is also revered among the directional guardians (*Dikpālas*), presiding over the nadir (downward direction).

#### Section II: Iconographical Characteristics

| Structural Feature | Theriomorphic (Serpent) Form | Anthropomorphic (Composite) Form |
| :--- | :--- | :--- |
| **Hood (*Phaṇā*)** | Three, five, or seven expansive cobra hoods fanned out symmetrically | Seven-hooded serpent canopy sheltering the human head |
| **Crest Jewel (*Nāga-maṇi*)** | Brilliant radiant gem affixed to the center of the middle hood | Crowned head with a glowing crested gem dispelling darkness |
| **Body (*Śarīra*)** | Long undulating coils in dynamic loop (*Bhujaga-bandha*) | Human torso down to the hips, terminating in serpentine coils below |
| **Arms & Mudrās** | Naturally devoid of limbs in pure reptilian representations | Two or four arms holding conch, lotus, or folded in *Añjali-mudrā* |

Source: Mahābhārata; Harivaṃśa; Śilpa Ratna; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_060",
        "study_id": "s_mythics_056",
        "title": "Mythics #57: Vidyādharas (Celestial Wisdom Bearers & Aerial Devotees)",
        "caption": "Airborne celestial spirits possessing magical knowledge, mantras, and aerial mobility, hovering in temple friezes.",
        "text": """### Mythics #57: Vidyādharas (Celestial Wisdom Bearers & Aerial Devotees)

**Vidyādharas** (literally 'Holders of Knowledge/Wisdom') constitute an exalted class of semi-divine aerial celestials (*Khecaras*). Endowed with esoteric sciences (*Vidyās*), mystical spells, and shape-shifting powers (*Kāmarūpiṇaḥ*), they inhabit the higher ether and mountain retreats of the Himalayas.

#### Section I: Theological Status & Temple Stationing
* **Aerial Devotees:** In classical Hindu temple architecture and iconography, Vidyādharas are depicted hovering in the upper registers of relief panels and niches, showering blossoms (*Puṣpavṛṣṭi*) upon consecrated divinities.
* **Vimānārcanākalpa Prescriptions:** The *Vimānārcanākalpa* (a canonical Vaikhānasa Āgama treatise) stipulates that Vidyādharas must be stationed in the **fifth enclosure (*Pañcama-prākāra*)** of a grand Viṣṇu temple.
* **Agamic Appearance:** The text prescribes that they possess dark reddish-brown complexions (*Śyāmābha*), wear crimson garments (*Rakta-vastra*), have reddish hair, and display small projecting tusks (*Daṃṣṭrā-mukha*), underscoring their supernatural vitality.

#### Section II: Iconographical Typology

| Attribute | Canonical Description | Sculptural Treatment |
| :--- | :--- | :--- |
| **Flight Posture (*Khecara-mudrā*)** | Body bent horizontally in mid-air with knees sharply tucked and feet pointed backwards | Conveys effortless weightless flight across the cosmic skies |
| **Limbs & Hands (*Bāhu*)** | Two-armed (*Dvibhuja*): Holding flower garlands, gem bowls, mace (*Gadā*), or hand-drum (*Ḍamaru*) | Offering veneration to the central sanctum deity |
| **Mount (*Vāhana*)** | Celestial buffalo (*Mahiṣa-vāhana*) or flying cloud-chariot | Symbolic of grounding primordial earthly energy into aerial flight |
| **Consorts (*Vidyādharī*)** | Accompanied by their graceful spouses in matching synchronized flight | Balanced dual flight compositions in temple lintels and bracket capitals |
| **Attire & Ornaments** | Classical high crown (*Karaṇḍa* or *Kirīṭa*), ear ornaments (*Kuṇḍalas*), pearl armlets | Aristocratic celestial courtiers praising the supreme deity |

Source: Vimānārcanākalpa; Bṛhat Saṃhitā; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_061",
        "study_id": "s_mythics_057",
        "title": "Mythics #58: Vijaya (Sanctum Gatekeeper of Vaikuṇṭha)",
        "caption": "The formidable guardian of the inner portal of Lord Viṣṇu's transcendental abode, paired with Jaya.",
        "text": """### Mythics #58: Vijaya (Sanctum Gatekeeper of Vaikuṇṭha)

In the Vaiṣṇava Āgamic tradition, **Jaya and Vijaya** are the twin primordial gatekeepers (*Dvārapālakas*) who guard the innermost threshold of **Vaikuṇṭha**, the supreme transcendental abode of Lord Viṣṇu. In temple architecture, Vijaya stands stationed on the left side of the ardhamandapa or sanctum doorway, while Jaya commands the right.

#### Section I: Canonical Agamic Mandates
* **Nāradīya Saṃhitā Canon:** Prescribes that the gatekeepers be installed at the entrance of the half-pavilion (*Ardha-maṇḍapa*). In this tradition, Vijaya is depicted as **two-armed (*Dvibhuja*)**, holding a heavy combat club (*Gadā* / Cudgel) and marked with the sacred conch (**Śaṅkha**), while Jaya is distinguished by the discus (*Cakra*).
* **Viśvāmitra Saṃhitā Canon:** Depicts the gatekeepers as **four-armed (*Caturbhuja*)**, mirroring the majestic sovereign appearance of Lord Viṣṇu Himself.
* **The Warning Gesture (*Tarjanī-hasta*):** In standard temple bronzes and stone carvings, one hand always rests firmly upon the tall upright mace, while the index finger of the opposite hand is raised in the terrifying gesture of warning or threat (**Tarjanī-mudrā** or *Sūcī-hasta*), reminding pilgrims to cast aside mundane illusions before entering the divine presence.

#### Section II: Iconographical Anatomy & Comparison

| Iconographic Feature | Jaya (Right Portal) | Vijaya (Left Portal) |
| :--- | :--- | :--- |
| **Primary Hand Gesture** | Rested upon mace with *Abhaya* or *Tarjanī* gesture | Hand upon mace; opposite hand in sharp *Tarjanī* threat gesture |
| **Upper Hands (*Ūrdhva-hasta*)** | Holds the flaming Discus (**Sudarśana Cakra**) | Holds the radiant Conch (**Pāñcajanya Śaṅkha**) |
| **Facial Expression** | Royal, commanding, slightly raised eyebrows (*Vīra-rasa*) | Fierce countenance, small curved canine tusks (*Daṃṣṭrā*), curled moustache |
| **Crown (*Makuṭa*)** | Ornate cylindrical crown (*Kirīṭa Makuṭa*) | Ornate cylindrical crown (*Kirīṭa Makuṭa*) adorned with floral crests |
| **Garlands (*Mālā*)** | Adorned with forest flower garland (*Vanamālā*) | Adorned with forest flower garland (*Vanamālā*) and pearl armor |

Source: Nāradīya Saṃhitā; Viśvāmitra Saṃhitā; Bhāgavata Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_062",
        "study_id": "s_mythics_058",
        "title": "Mythics #59: Vṛṣabha / Nandikeśvara (The Cosmic White Bull Mount of Śiva)",
        "caption": "The sacred white bull mount of Lord Śiva, personification of Dharma and guardian of Mount Kailāsa.",
        "text": """### Mythics #59: Vṛṣabha / Nandikeśvara (The Cosmic White Bull Mount of Śiva)

In Śaiva iconography, **Vṛṣabha** (literally 'The Vigorous Bull', commonly known as **Nandi**) is the primordial vehicle (*Vāhana*) of Lord Śiva, the chief of his retinue (*Gaṇanāyaka*), and the vigilant guardian of Mount Kailāsa. He is the living embodiment of cosmic righteousness (**Dharma**), virility, and unshakeable meditative contemplation.

#### Section I: Canonical Canons & Agamic Installations
* **Matsya Purāṇa & Śilpa Ratna Canons:** Celebrate Vṛṣabha as an extraordinary (*Adbhutam*) celestial bull whose presence invokes peace and stability.
* **Somaśambhupaddhati Prescriptions:** Mandates that in every Śaiva temple, Vṛṣabha must be installed in a dedicated pavilion (*Nandi Maṇḍapa*) positioned on the main axial plumb-line directly facing the sacred *Śivaliṅga*. His gaze never wavers from the sanctum, symbolizing the individual soul (*Jīvātman*) perpetually contemplating the Supreme Reality (*Paramātman*).
* **Two Iconographic Modes:**
  1. **Zoomorphic Bull Form (*Vṛṣabha*):** The recumbent or standing bovine mount adorned with temple bells and silk cloths.
  2. **Anthropomorphic Divine Form (*Nandikeśvara*):** Four-armed divine attendant standing in *Samabhaṅga*, holding the trident (*Triśūla*) and battle-axe (*Paraśu*) in upper hands, with lower hands folded in adoration (*Añjali-mudrā*).

#### Section II: Canonical Zoomorphic Specifications (*Śilpa Ratna*)

| Anatomical Characteristic | Canonical Sanskrit Specification | Visual & Symbolic Significance |
| :--- | :--- | :--- |
| **Coat Color** | **Śaṅkhendu-dhavala** | Dazzling, pristine white like a fresh conch or the autumn moon; represents absolute *Sattva* |
| **Horns (*Śṛṅga*)** | **Kṛṣṇa-śṛṅga** | Glossy black horns curving forward gracefully like crescents |
| **Ears (*Karṇa*)** | **Dīrgha-karṇa** | Long, alert ears cocked to receive the eternal sound of Śiva's cosmic drum |
| **Hump (*Kakud*)** | **Kakudmanta** | High, robust, muscular shoulder hump resembling Mount Kailāsa |
| **Hooves (*Khura*)** | **Ati-rakta-khura** | Deep crimson-red hooves grounded firmly upon the stone base |
| **Tail (*Lāṅgūla*)** | **Nīla-lāṅgūla-kūrca** | Luxurious dark-blue or black bushy tuft curled neatly beside the right flank |
| **Bells & Garlands** | **Ghaṇṭā-mālā & Kañcuka** | Heavy bronze bell collars ringing with every cosmic movement, draped in embroidered robes |

Source: Śilpa Ratna; Matsya Purāṇa; Somaśambhupaddhati; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    }
]

def curate_batch8():
    print("Beginning curation of Batch 8 (Primer Plates 57–58 & Mythics Plates 57–62)...")
    
    # -------------------------------------------------------------------------
    # Phase 1: PostgreSQL Update
    # -------------------------------------------------------------------------
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    
    for plate in PRIMER_BATCH8:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH8:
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
    
    for plate in PRIMER_BATCH8:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH8:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Mythics] {plate['id']}: {plate['title']}")
        
    duck_conn.close()
    print("DuckDB updates committed successfully!\n")
    print("Batch 8 curation complete for both series!")

if __name__ == "__main__":
    curate_batch8()
