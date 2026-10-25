"""
Curate Batch 4 (Plates 25 to 32) for both Panchaloha Primer (Series 1) and Mythics (Series 5).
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
# PANCHALOHA PRIMER (SERIES 1) — BATCH 4 (PLATES 25 TO 32)
# ==============================================================================
PRIMER_BATCH4 = [
    {
        "id": "pl_primer_025",
        "study_id": "s_primer_019",
        "title": "Panchaloha Primer #19: Classification of Images (Part 1: Cala, Acala & Calācala)",
        "caption": "Primary Agamic classification of temple idols into moveable (Cala), immoveable (Acala), and dual (Calācala) categories.",
        "text": """### Panchaloha Primer #19: Classification of Images (Part 1: Cala, Acala & Calācala)

In classical temple Agamas and *Śilpa Śāstras*, sacred images (*Beras* / *Vigrahas*) are classified into three fundamental categories based on their mobility, ritual consecration, and material constitution. Understanding this distinction is essential for appreciating the distinct role of *Pañcaloha* sacred bronzes within temple worship.

#### Section I: The Three Primary Classes of Images

| Category | Sanskrit Term | Material Constitution | Architectural Location & Ritual Function |
| :--- | :--- | :--- | :--- |
| **Moveable** | **Cala** | Cast in sacred *Pañcaloha* bronze alloy | Portable subsidiary icons taken out for processions, daily ablutions, and festival rites |
| **Immoveable** | **Acala** | Carved from monolithic granite stone (*Śilā*) | The central presiding icon (*Mūla-vigraha* / *Dhruva-bera*), permanently fixed in the sanctum |
| **Moveable-Immoveable** | **Calācala** | Carved from stone, wood, or solid metal | Central presiding deity permanently consecrated in the sanctum, yet mobilized for monumental chariot festivals (*Rathotsava*) |

#### Section II: Functional Typology of Cala (Moveable) Metal Bronzes
Within the temple sanctum, the immovable stone *Dhruva-bera* is served by specialized metal *Pañcaloha* subsidiary icons (*Beras*):
* **Kautuka-bera:** Miniature bronze icon permanently stationed at the sanctum altar, receiving daily offerings (*Arcanā*).
* **Utsava-bera:** The principal processional deity, richly adorned and carried through temple streets during festival circumambulations (*Brahmotsava*).
* **Bali-bera:** Dedicated bronze idol taken out during the daily temple rounds to receive food oblations (*Bali*) offered to attendant retinue deities (*Parivāra-devatās*).
* **Snapana-bera:** The consecrated icon designated for elaborate sacred ceremonial baths (*Abhiṣeka*).
* **Śayana-bera:** The bronze image carried to the bedchamber (*Śayyāgṛha*) each evening for ceremonial rest.

#### Section III: Iconic Examples of Calācala Deities
Notable historical examples of the *Calācala* class include:
* **Śrī Naṭarāja at Chidambaram:** The monumental solid bronze *Ānanda Tāṇḍava* icon serves as the sanctum's presiding divinity yet is brought forth into the thousand-pillared hall during *Ārdrā Darśanam*.
* **Śrī Jagannātha at Puri:** Carved of sacred neem wood (*Dāru*), the deities reside on the *Ratnavedī* but emerge annually for the world-famous *Ratha Yātrā*.

Source: Kāśyapa Śilpa Śāstra; Suprabhedāgama; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_026",
        "study_id": "s_primer_020",
        "title": "Panchaloha Primer #20: Classification of Images (Part 2: Śānta, Ugra & Raudra Mūrtis)",
        "caption": "Four secondary Agamic classifications: by spiritual disposition (Yoga, Bhoga, Vīra, Ābhicārika), plastic dimension, manifestation, and countenance.",
        "text": """### Panchaloha Primer #20: Classification of Images (Part 2: Śānta, Ugra & Raudra Mūrtis)

Beyond the basic tripartite division of mobility, classical *Śilpa Śāstras* delineate four secondary systems of classification governing the spiritual disposition, plastic dimension, degree of manifestation, and countenance of sacred icons.

#### Section I: Classification by Spiritual Disposition (*Bhāva*)
Principally codified for Vaiṣṇava and Śaiva consecrated icons (*Dhruva-beras*):
* **Yoga-mūrti:** Characterized by meditative absorption (*Dhyāna*). Installed in solitary hermitages, sacred forests, or hilltops, worshipped by ascetics seeking self-realization (*Mokṣa*).
* **Bhoga-mūrti:** Depicted accompanied by divine consorts, holding auspicious emblems. Consecrated in towns and villages for householders seeking worldly prosperity, domestic harmony, and progeny.
* **Vīra-mūrti:** Portrayed in regal, combative, or standing martial stances. Installed in administrative capitals and fortified cities, worshipped by kings and warriors for military victory and sovereign power.
* **Ābhicārika-mūrti:** Dark, fierce forms installed in remote boundary wildernesses or facing enemy frontiers, intended to repel foreign invasions and dispel hostile sorcery.

#### Section II: Classification by Plastic Dimension
* **Citra (In-the-Round):** Fully sculpted three-dimensional images displaying front, lateral, and posterior anatomy with complete freestanding modeling (standard for *Pañcaloha* bronzes).
* **Citrārdha (High Relief):** Half-round sculptures projecting from a stone background wall or architectural pilaster.
* **Citrābhāsa (Pictorial Form):** Two-dimensional sacred depictions executed as murals on lime plaster walls, painted wooden panels, or consecrated textiles (*Paṭa*).

#### Section III: Classification by Degree of Manifestation
* **Vyakta (Manifest):** Anthropomorphic icons possessing clearly articulated limbs, facial countenances, and crowns (e.g., Viṣṇu, Śiva, Devī).
* **Vyaktāvyakta (Semi-Manifest):** Hybrid forms combining aniconic and manifest features (e.g., the *Mukhaliṅga* possessing Śiva's faces emerging from the shaft).
* **Avyakta (Non-Manifest):** Completely aniconic primordial symbols (e.g., the plain *Śivaliṅga*, *Śālagrāma-śilā*, or sacred *Yantra*).

#### Section IV: Classification by Countenance (*Rasas*)
* **Śānta / Saumya (Tranquil):** Serene facial expression, smiling countenance, eyes gently open in benevolence; dispels fear and radiates grace.
* **Raudra / Ugra (Fierce):** Bulging round eyes, exposed fangs, knitted brows, flaming hair (*Ūrdhva-keśa*), destroying evil and terrifying the demonic.

Source: Kāśyapa Śilpa Śāstra; Mayamata; Vaikhānasāgama; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_027",
        "study_id": "s_primer_021",
        "title": "Panchaloha Primer #21: Elements of Iconography — Sacred Weapons (Āyudhas)",
        "caption": "Codification of sacred offensive and defensive weapons (Khaḍga, Kheṭaka, Dhanus, Bāṇa, Hala, Khaṭvāṅga, Ṭaṅka, Śakti, Vajra).",
        "text": """### Panchaloha Primer #21: Elements of Iconography — Sacred Weapons (Āyudhas)

In classical Indian iconography, divine weapons (*Āyudhas*) are not merely martial instruments of war, but metaphysical emblems representing cosmic powers (*Śaktis*), spiritual virtues, and the destruction of mortal ignorance (*Avidyā*).

#### Section I: Canonical Typology of Sacred Weapons

| Weapon Name | Sanskrit Term | Canonical Form & Metallurgy | Theological Symbolism & Presiding Deities |
| :--- | :--- | :--- | :--- |
| **Sword** | **Khaḍga** | Straight or curved steel blade; single- or double-edged with decorated hilt | The razor-sharp sword of spiritual wisdom (*Jñāna*) cutting illusion; held by Durgā, Kālī, Kārtavīrya |
| **Shield** | **Kheṭaka** | Circular buckler or oblong rectangular shield with central boss | Spiritual armor of self-restraint and righteousness; paired with the Khaḍga |
| **Pestle** | **Musala** | Heavy cylindrical rod fashioned from hardened ironwood | The power of focused crushing force; held by Balarāma and Vārāhī |
| **Bow** | **Dhanus / Cāpa** | Triple-curved composite bow (*Śārṅga*, *Pināka*, *Kodaṇḍa*) | The focused mind bending cosmic energy toward liberation; held by Rāma and Śiva |
| **Arrow** | **Bāṇa / Śara** | Wooden or reed shaft tipped with a sharp triangular steel point | The focused senses directed unswervingly at the target of Truth |
| **Plough** | **Hala** | Ancient agricultural ploughshare with curved wooden beam and iron coulter | Subjugation of wild nature and cosmic harvest; emblem of Balarāma |
| **Skull-Staff** | **Khaṭvāṅga** | Long club fashioned from a human leg bone crowned with an eight-faced skull | Supreme mastery over mortality and ascetic detachment; held by Bhairava |
| **Stone Chisel** | **Ṭaṅka** | Small, heavy steel chisel used by temple stone sculptors | The shaping of primordial reality into divine order; held in Śiva’s upper hands |
| **Fire** | **Agni** | Blazing flame resting on the palm or held in a shallow vessel (*Agni-pātra*) | Cosmic dissolution (*Pralaya*) and sacrificial purification; held by Naṭarāja |
| **Spear / Lance** | **Śakti / Vel** | Leaf-shaped elliptical blade mounted on a long shaft | Undivided celestial intellect (*Jñāna-śakti*); emblem of Subrahmaṇya |
| **Thunderbolt** | **Vajra** | Double-ended club with tripartite or five-pronged splayed prongs | Diamond-like indestructibility of cosmic reality; held by Indra and Durgā |

#### Section II: Sculptural Articulation in Pañcaloha Bronzes
In fine lost-wax casting, weapons are integrated into the secondary hands using the *Kartarīmukha* gesture. Master sculptors cast delicate flame bursts (*Jvālā*) around the socket and tip, ensuring the metal flows smoothly through slender sprues without casting porosity.

Source: Kāśyapa Śilpa Śāstra; Mānasāra; Mayamata; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_028",
        "study_id": "s_primer_022",
        "title": "Panchaloha Primer #22: Elements of Iconography — Implements, Animals & Sacred Objects",
        "caption": "Codification of musical instruments (Vīṇā, Ḍamaru), living attributes (Mṛga, Kukkuṭa, Śuka), and sacred botanical/ritual vessels.",
        "text": """### Panchaloha Primer #22: Elements of Iconography — Implements, Animals & Sacred Objects

In addition to martial armaments, South Indian deities hold a diverse repertoire of musical instruments, living animals, botanical blossoms, and ritual implements, each codified by classical *Śilpa Śāstras*.

#### Section I: Musical Instruments

| Instrument | Sanskrit Term | Structural Description | Deities & Symbolic Resonance |
| :--- | :--- | :--- | :--- |
| **Divine Lute** | **Vīṇā** | Long fretted neck with two gourds, played with both hands | Primordial cosmic vibration (*Nāda-Brahma*); held by Sarasvatī and Vīṇādhara Dakṣiṇāmūrti |
| **Hourglass Drum** | **Ḍamaru** | Small hourglass drum with knotted clapper string | The pulse of cosmic creation and primordial time; held in Naṭarāja’s upper right hand |
| **Flute** | **Muralī / Veṇu** | Bamboo transversal reed held horizontally to the lips | The divine call drawing wandering souls to God; held by Kṛṣṇa Veṇugopāla |
| **Ritual Bell** | **Ghaṇṭā** | Handbell with a handled finial shaped as a trident or discus | Audible embodiment of sound (*Śabda*) dispelling demonic forces |

#### Section II: Living Creatures Held in the Hands
* **Mṛga (Sacred Deer):** Leaping black buck held between the fingers of Śiva's upper left hand in *Kartarīmukha*; symbolizes the restless human mind subdued by divine consciousness.
* **Kukkuṭa (Rooster):** Fierce crested cockerel held in Skanda’s left hand; the herald of dawn, dispelling darkness and ignorance.
* **Śuka / Kiḷi (Sacred Parrot):** Perched upon the shoulder or hand of Goddess Mīnākṣī, Lalitā, and Āṇḍāḷ; conveys the divine word and spiritual wisdom.

#### Section III: Botanical and Ritual Implements
* **Padma & Nīlotpala:** Open daytime lotus (*Padma*) and night-blooming blue water lily (*Nīlotpala*); emblems of purity, beauty, and cosmic unfolding.
* **Kamaṇḍalu:** Gourd- or bronze-shaped ascetic water pot with handle and spout; represents contemplative renunciation and purifying water.
* **Sruk & Sruva:** Sacred sacrificial ladles with hemispherical and flat bowls; used for offering clarified butter (*Ghee*) into Vedic fire altars; held by Brahmā and Annapūrṇā.
* **Kapāla:** Skull-cup fashioned from the crown of a human cranium; symbol of cosmic impermanence held by Bhairava and Cāmuṇḍā.
* **Akṣamālā:** Rosary of 50 or 108 Rudrākṣa or crystal beads; represents the letters of the Sanskrit alphabet (*Mātṛkā*) and perpetual contemplation.
* **Darpaṇa:** Highly polished circular metal mirror held by Devīs, symbolizing self-reflection and the luminous manifestation of the universe.

Source: Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },
    {
        "id": "pl_primer_029",
        "study_id": "s_primer_023",
        "title": "Panchaloha Primer #23: Ornaments — Kuṇḍala (Ear Ornaments: Makara, Patra, Ratna)",
        "caption": "Morphology of sacred ear ornaments (Patra-kuṇḍala, Śaṅkhapatra, Makara-kuṇḍala, Ratna-kuṇḍala) and asymmetric theological ear adornment.",
        "text": """### Panchaloha Primer #23: Ornaments — Kuṇḍala (Ear Ornaments: Makara, Patra, Ratna)

In South Indian *Pañcaloha* iconography, the adornment of the divine ears (*Kuṇḍala*) constitutes one of the most expressive and chronologically significant ornamental features. The *Śilpa Śāstras* codify five principal types of ear ornaments, each associated with specific deities, genders, and spiritual qualities.

#### Section I: Canonical Typology of Ear Ornaments

| Kuṇḍala Type | Material & Morphological Form | Gender / Deity Association | Symbolic Resonance |
| :--- | :--- | :--- | :--- |
| **Patra-kuṇḍala** | Rolled strip of sacred palm-leaf (*Tālapātra*) or gold sheet forming a hollow open ring | Female deities, Devīs; also Śiva’s left ear (*Ardhanārīśvara*) | Auspicious vegetation, feminine fertility, and receptive grace |
| **Śaṅkhapatra** | Spiraling disc sliced from a natural marine conch shell | Sages, youthful gods, Skanda, and ascetic divinities | Primordial sound vibration (*Nāda*) and oceanic purity |
| **Makara-kuṇḍala** | Jeweled aquatic chimera with open mouth emitting pearl festoons | Sovereign male deities: Viṣṇu, Sūrya, Śiva’s right ear | Supreme royal majesty and cosmic lordship over the waters |
| **Ratna-kuṇḍala** | Circular floral medallion encrusted with precious cabochon gems | Regal divinities, kings, and celestial monarchs | Solar radiance, imperial wealth, and sovereign illumination |
| **Sarpa-kuṇḍala** | Live coiled serpent looped through the distended earlobe | Fierce Śaiva forms: Bhairava, Kālī, Vīrabhadra | Mastery over venom, cosmic time, and yogic Kuṇḍalinī energy |

#### Section II: Distended Earlobe Aesthetics
South Indian bronzes feature significantly distended earlobes (*Pralamba-karṇa*), an ancient sign of aristocratic breeding and spiritual enlightenment resulting from the heavy gold weights worn since youth. In certain Pallava and Chola bronzes, the earlobe remains empty but gracefully elongated down to the shoulder collarbone (*Karṇa-patra*).

#### Section III: The Non-Dual Asymmetry of Śiva's Ears
Śiva's ears uniquely feature asymmetric adornment:
* **Right Ear:** Adorned with the masculine, formidable *Makara-kuṇḍala* (representing Puruṣa, Consciousness).
* **Left Ear:** Adorned with the feminine, delicate *Patra-kuṇḍala* (representing Prakṛti, Creation).

This visual duality reminds the devotee that Śiva is inseparable from Goddess Umā, manifesting the transcendent non-dual reality (*Advaita*) in every breath.

Source: C. Sivaramamurti, South Indian Bronzes; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_030",
        "study_id": "s_primer_024",
        "title": "Panchaloha Primer #24: Ornaments — Hāra (Necklaces & Chest Garlands)",
        "caption": "Codification of neckwear and chest adornments (Kaṇṭhī, Hāra, Graiveyaka, Cannavīra, Uras-sūtra) across dynastic South Indian schools.",
        "text": """### Panchaloha Primer #24: Ornaments — Hāra (Necklaces & Chest Garlands)

The adornment of the divine neck and chest in South Indian bronzes is celebrated for its harmonious integration with human anatomy. *Śilpa Śāstras* prescribe distinct categories of necklaces (*Hāras*) and garlands, designed to enhance the chest's athletic or sensuous curvature without obscuring sacred bodily proportions.

#### Section I: Canonical Typology of Chest Adornments

| Ornament Name | Sanskrit Term | Morphological Structure | Anatomical Course |
| :--- | :--- | :--- | :--- |
| **Neck Choker** | **Kaṇṭhī** | Narrow, tight-fitting collar band of gold or pearls | Worn snugly around the throat base |
| **Pearl Necklace** | **Hāra** | Single or multiple strands of pearls (*Muktāhāra*) | Loops gracefully across the upper chest down to the sternum |
| **Wide Collar** | **Graiveyaka** | Broad, ornate torque encrusted with inset gems | Covers the collarbones, resting flat upon the upper chest |
| **Cross-Belt** | **Cannavīra** | Two crossed ornamental straps crossing at the breastbone | Traverses over both shoulders, crossing in an X-pattern front and back |
| **Shoulder Ribbon** | **Skandamālā** | Jeweled rosette with cascading floral leafy festoons | Rests upon the acromion of each shoulder, falling down the outer arms |
| **Breast-Band** | **Kucabandha** | Tight horizontal ribbon of cloth or gold | Worn across the breasts of unmarried goddesses and warrior queens |

#### Section II: Dynastic Evolution of Chest Adornments
* **Pallava (7th–9th C.):** Restrained, naturalistic elegance. Figures wear a simple single pearl strand (*Ekāvalī*) or a plain, unadorned torque that accentuates natural muscular modeling.
* **Early Chola (10th–11th C.):** Attains peak aesthetic perfection. Necklaces consist of two or three delicately differentiated tiers—a tight Kaṇṭhī, a medium Graiveyaka, and a long cascading Hāra—rendered with crisp, openwork bronze detailing.
* **Later Chola / Vijayanagara (12th–16th C.):** Neckwear merges into a solid, heavily chased breast-plate encrusted with dense rows of pearl strings, hanging teardrop pendants, and prominent central cabochons.

Source: South Indian Bronzes, C. Sivaramamurti; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_primer_031",
        "study_id": "s_primer_025",
        "title": "Panchaloha Primer #25: Yajñopavīta — The Sacred Cord Across Dynastic Epochs",
        "caption": "Comparative analysis of the sacred thread (Yajñopavīta) from Pallava broad-ribbon form to Chola triple-twist to Vijayanagara multi-cord.",
        "text": """### Panchaloha Primer #25: Yajñopavīta — The Sacred Cord Across Dynastic Epochs

The **Yajñopavīta** (sacerdotal sacred thread) is worn diagonally across the left shoulder and cascading down to the right hip. Regarded as one of the most reliable diagnostic indicators for dating South Indian sculptures and bronzes, its form underwent continuous evolution across dynastic epochs.

#### Section I: Stylistic Progression Across Historical Eras

| Dynastic Era | Historical Epoch | Fabric / Metal Form | Ribbon Course & Clasp Detailing |
| :--- | :--- | :--- | :--- |
| **Pallava** | 7th–9th C. CE | Broad, flat ribbon-like textile band (*Vastra-yajñopavīta*) | Traverses diagonally across the chest and loops directly over the right forearm; simple tied cloth knot |
| **Early Chola** | 10th–11th C. CE | Composed of three distinct twisted strands (*Muppuri-nūl*) | Flows smoothly across chest, dividing gracefully below the pectorals; double clasp (*Brahmagranthi*) with delicate downward tongue |
| **Later Chola** | 12th–13th C. CE | Multi-stranded cord with secondary parallel strands | Higher chest course; a secondary ribbon branches out to loop down toward the belt; ornate circular clasp |
| **Vijayanagara** | 14th–16th C. CE | Heavily segmented, multi-stringed beaded rope | Rigid, angular path across torso with multiple subsidiary loop cords; heavy jewel clasp with rigid vertical extensions |

#### Section II: Theological Significance
In Agamic theology, the three strands of the Yajñopavīta symbolize the threefold cosmic debts (*Ṛṇas*):
1. **Deva-ṛṇa:** Debt to the gods for sustaining the cosmic elements.
2. **Ṛṣi-ṛṇa:** Debt to the ancient seers for revealing sacred wisdom.
3. **Pitri-ṛṇa:** Debt to ancestors for transmitting physical and cultural lineage.

In divine iconography, wearing the thread signifies that even the Supreme Divinity submits to the universal laws of *Dharma* and sacrificial order (*Yajña*).

Source: C. Sivaramamurti, South Indian Bronzes; Elements of Hindu Iconography, T.A. Gopinatha Rao; Mayamata."""
    },
    {
        "id": "pl_primer_032",
        "study_id": "s_primer_026a",
        "title": "Panchaloha Primer #26A: Hairdo — Jaṭā & Its Canonical Forms (Jaṭāmakuṭa & Jaṭābhāra)",
        "caption": "Morphology of sacred matted coiffures (Jaṭāmakuṭa, Jaṭābhāra, Jaṭāmaṇḍala) and divine celestial emblems woven into the locks.",
        "text": """### Panchaloha Primer #26A: Hairdo — Jaṭā & Its Canonical Forms (Jaṭāmakuṭa & Jaṭābhāra)

The sacred matted hair (*Jaṭā*) of Śiva and ascetic divinities represents the boundless cosmic wilderness and the uncontained energy of the universe. In *Pañcaloha* bronzes, master *Sthapatis* express Śiva's diverse spiritual states through distinct coiffure formations codified in the *Śilpa Śāstras*.

#### Section I: The Three Canonical Matted Hair Typologies

| Coiffure Form | Architectural Structure | Deities & Ritual Context |
| :--- | :--- | :--- |
| **Jaṭāmakuṭa** | Matted locks tightly braided and coiled vertically into a tall, stately cylindrical crown | Canonical crown for Śiva in serene sovereign forms (Candraśekhara, Somāskanda), Brahmā, and Ṛṣis |
| **Jaṭābhāra** | Vast, bulbous hemispherical mass of dense curly locks framing both sides of the head | Worn in wandering mendicant and ascetic forms (Bhikṣāṭana, Kaṅkālamūrti) |
| **Jaṭāmaṇḍala** | Radiating disc of whirling dreadlocks flaring horizontally like solar rays | Worn in the ecstatic cosmic dance of destruction and creation (Naṭarāja, Bhairava, Kālī) |

#### Section II: Divine Emblems Woven in Śiva's Locks
According to classical iconographic canons, Śiva's *Jaṭā* serves as a cosmic cosmos housing celestial symbols:
* **Candra-kalā (Crescent Moon):** Tucked on the left side, representing the nectar of immortality (*Soma*) and mastery over cosmic time.
* **Goddess Gaṅgā:** Depicted as a miniature mermaid-maiden nestling among the locks with hands in *Añjali Mudrā*, commemorating her celestial descent (*Gaṅgāvataraṇa*).
* **Kapāla (Human Skull):** Positioned centrally on the brow, representing the dissolution of mortal ego and mastery over cosmic destruction.
* **Sarpa (Cobra):** Coiling through the dreadlocks with raised hood, symbolizing transformed sensual desires and Kundalinī energy.
* **Dhattūra & Mandāra Blossoms:** Auspicious wild flowers tucked behind the ear, representing beauty born of wilderness austerity.

Source: Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao; South Indian Bronzes, C. Sivaramamurti."""
    }
]

# ==============================================================================
# MYTHICS (SERIES 5) — BATCH 4 (PLATES 25 TO 32)
# ==============================================================================
MYTHICS_BATCH4 = [
    {
        "id": "pl_mythics_025",
        "study_id": "s_mythics_022",
        "title": "Mythics #22: Kāliya (The Multi-Hooded Yamunā Serpent Subdued by Kṛṣṇa)",
        "caption": "The venomous multi-hooded serpent king Kāliya subdued in the Yamunā by child Kṛṣṇa in the iconic Kāliya-mardana dance.",
        "text": """### Mythics #22: Kāliya (The Multi-Hooded Yamunā Serpent Subdued by Kṛṣṇa)

In Vaiṣṇava lore, **Kāliya** was a venomous multi-headed serpent king who took refuge in a deep pool of the Yamunā river. His lethal venom was so potent that boiling fumes scorched the surrounding trees, and birds flying overhead dropped dead into the blackened waters.

#### Section I: The Dance of Cosmic Subjugation (*Kāliya-Mardana*)
The child Kṛṣṇa leaped into the river to liberate the waters:
1. **The Cosmic Dance:** Jumping onto the spreading hoods of the enraged serpent, Kṛṣṇa danced the miraculous **Kāliya-mardana** dance (*Kāliya-phaṇa-nṛtya*), trampling each hood whenever it attempted to strike.
2. **The Posture:** In South Indian sacred bronzes, Kṛṣṇa is depicted as an agile youth dancing gracefully:
   - Left foot planted firmly upon the central serpent hood.
   - Right leg raised in the dynamic dance step of *Kuṭṭita*.
   - Left hand grasping the thrashing tail of Kāliya.
   - Right hand raised in the *Abhaya Mudrā* of universal reassurance.
3. **The Surrender:** Vomiting blood and having his deadly pride crushed, Kāliya was spared when his serpent consorts (**Nāgapatnīs**) emerged from the water with tears, pleading for his life with folded hands in *Añjali Mudrā*. Kṛṣṇa spared him, commanding him to depart for the distant island of Ramaṇaka without fear of Garuḍa.

#### Section II: Theological Significance
Kāliya represents the poisonous, multi-headed ego (*Ahaṅkāra*) and sensory attachments that poison the river of human consciousness. The divine dance of the Lord upon the serpent's head allegorizes the effortless subjugation of mortal pride by divine grace.

Source: Bhāgavata Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_026",
        "study_id": "s_mythics_023",
        "title": "Mythics #23: Kaumodakī (The Personified Divine Mace of Viṣṇu)",
        "caption": "Viṣṇu's divine mace personified as the graceful goddess Gadādevī, embodying cosmic intellect (Buddhi) and sovereign discipline.",
        "text": """### Mythics #23: Kaumodakī (The Personified Divine Mace of Viṣṇu)

**Kaumodakī** is the divine mace (*Gadā*) of Lord Viṣṇu, celebrated in classical Sanskrit literature and *Śilpa Śāstras* as one of the most prominent **Āyudhapuruṣas** (weapons anthropomorphized into personal divine beings).

#### Section I: The Concept of Āyudhapuruṣa
In classical Hindu aesthetics, the divine emblems held in the hands of the gods are endowed with sentience and individual personalities. When personified:
* Masculine nouns (e.g., *Cakra*, *Śaṅkha*, *Khaḍga*) take handsome male anthropomorphic forms (*Āyudhapuruṣas*).
* Feminine nouns (e.g., *Gadā*, *Śakti*) take graceful feminine anthropomorphic forms (*Āyudha-devīs*).

#### Section II: Iconographic Portrayal of Gadādevī
In South Indian and post-Gupta sculpture:
* **Physique & Pose:** Rendered as a slender, youthful goddess standing gracefully beside Viṣṇu, resting one hand upon her hip (*Kaṭyavilambita*) while looking upward at her Lord with devotion.
* **Crest Emblem:** Her crown (*Karaṇḍamakuṭa*) or halo is carved with the miniature silhouette of the fluted mace head, identifying her canonical essence.
* **Viṣṇu's Gesture:** Viṣṇu's lower right hand gently rests upon her head or shoulder, expressing loving ownership and cosmic authority.

#### Section III: Theological Connotation
In the *Viṣṇu Purāṇa*, Kaumodakī represents the primordial intellect (**Buddhi**) and the cosmic power of illusion (*Mahat-tattva*). Just as the heavy mace smashes physical obstacles, divine intellect destroys false identifications and guides the soul toward liberation.

Source: Viṣṇu Purāṇa; Viṣṇudharmottara Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_027",
        "study_id": "s_mythics_024",
        "title": "Mythics #24: Kinnara & Kinnarī (The Avian-Human Celestial Minstrels)",
        "caption": "The bird-human celestial minstrels of the Himalayas, famed for enchanting melodies, lifelong fidelity, and sacred flute music.",
        "text": """### Mythics #24: Kinnara & Kinnarī (The Avian-Human Celestial Minstrels)

The **Kinnaras** (male) and **Kinnarīs** (female) are an enchanting class of semi-divine celestial choristers dwelling in the enchanted forests of Mount Himavat and Mount Meru. Renowned for their extraordinary musical voices and perpetual devotion to their mates, they are celebrated in Indian art as the very archetype of lyrical romance.

#### Section I: Hybrid Iconographic Anatomy
*Śilpa Śāstras* codify the Kinnara form as a graceful composite creature:
* **Upper Body:** The head, arms, and torso of a handsome human being, adorned with delicate jewelry, flower garlands, and a small conical crown (*Karaṇḍamakuṭa*).
* **Lower Body:** The feathered body, wings, and clawed legs of a celestial swan or bird (*Pakṣi-deha*), terminating in an ornate scrolling plumage tail.
* **Musical Implements:** Depicted playing stringed instruments (*Vīṇā*), blowing double flutes, or holding small finger cymbals (*Tāla*).

#### Section II: Distinction from Gandharvas
While Gandharvas are purely anthropomorphic celestial singers dwelling in Indra’s heavenly court (*Svarga*), Kinnaras are forest-dwelling avian-human chimeras intimately connected with the untamed mountain wilderness. In Buddhist and Hindu Jātaka tales, Kinnaras symbolize inviolable marital fidelity, said to weep inconsolably if separated from their beloved for even a single night.

#### Section III: Architectural Function
In South Indian temple mandapas and pillar brackets (*Kalasas*), Kinnara figures are sculpted supporting ceiling beams or hovering in decorative corner friezes, infusing the stone architecture with the illusion of celestial music and weightless flight.

Source: Mayamata; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_028",
        "study_id": "s_mythics_025",
        "title": "Mythics #25: Kṛṣṇa-Mṛga (The Sacred Black Buck of Śiva)",
        "caption": "The leaping sacred deer held in Śiva's upper left hand, symbolizing the wild restless mind subdued by supreme consciousness.",
        "text": """### Mythics #25: Kṛṣṇa-Mṛga (The Sacred Black Buck of Śiva)

In classical South Indian Śaiva iconography, the **Kṛṣṇa-Mṛga** (black buck or leaping deer) is one of the most prominent living attributes held in Śiva’s upper left hand, paired harmoniously with the battle-axe (*Paraśu*) in his upper right hand.

#### Section I: The Legend of Dārukāvana Forest
The origin of the deer emblem is recounted in the *Kūrma Purāṇa* and *Śiva Purāṇa*:
1. The arrogant sages of the Dārukāvana forest believed that rituals alone (*Karma-kāṇḍa*) held supreme power, denying the necessity of divine grace.
2. Śiva visited the forest disguised as a resplendent mendicant (**Bhikṣāṭana**), inspiring spontaneous adoration among the sages’ wives.
3. Incensed, the sages performed a malevolent sacrifice, generating monstrous entities (*Kṛtyās*) from the fire pit to slay Śiva:
   - First, a ferocious magical tiger: Śiva peeled its hide with his thumbnail and wrapped it around his waist.
   - Next, a monstrous black deer with horns of lightning: Śiva effortlessly caught the leaping creature in his left hand, subduing its fury instantly.

#### Section II: Iconographic Presentation
In *Pañcaloha* bronzes (such as *Candraśekhara*, *Somāskanda*, and *Bhikṣāṭana*):
* The deer is held between the index and middle fingers in the *Kartarīmukha* gesture.
* Sculpted in energetic profile, with two front legs leaping upward, head turned backward toward Śiva’s ear as if listening to divine instruction.
* In *Bhikṣāṭana* bronzes, the deer is sculpted freestanding on the pedestal, joyfully leaping up to feed grass from Śiva’s fingertips.

#### Section III: Philosophical Symbolism
The deer is renowned in Indian poetics for its fleet-footed restlessness, wandering incessantly through the wilderness. In yogic philosophy, the deer symbolizes the erratic human mind (*Citta*). Held securely in Śiva’s hand, it allegorizes the mind stilled in divine contemplation (*Samādhi*).

Source: Śiva Purāṇa; Kūrma Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_029",
        "study_id": "s_mythics_029",
        "title": "Mythics #26: Kukkuṭa (The Sacred Rooster Emblem of Skanda-Kārttikeya)",
        "caption": "The fierce wild cockerel with flaming comb held by Lord Muruga and emblazoned upon his victorious battle standard (Kukkuṭa-dhvaja).",
        "text": """### Mythics #26: Kukkuṭa (The Sacred Rooster Emblem of Skanda-Kārttikeya)

The **Kukkuṭa** (wild cockerel or rooster) with its radiant flaming comb is the sacred emblem of Lord **Muruga** (Skanda, Kārttikeya, Subrahmaṇya). In South Indian temple bronzes, Kārttikeya holds the bird nestled in his left hand or displays it emblazoned upon his triumphant battle standard (*Kukkuṭa-dhvaja* / *Seval-kodi*).

#### Section I: Mythological Origin: The Cleaving of Sūrapadma
According to the *Skanda Purāṇa* (*Kanda Purāṇam*):
1. During the cosmic battle between Muruga and the demon emperor Sūrapadma at Tiruchendur, the defeated asura assumed the form of a gigantic mango tree to evade destruction.
2. Muruga hurled his sacred lance (**Vel** / *Śakti*), cleaving the tree in twain.
3. Rather than destroying the demon, Muruga transformed the two halves into eternal instruments of divine service:
   - One half became the magnificent **Peacock** (*Mayūra*), serving as his personal mount.
   - The other half became the victorious **Rooster** (*Kukkuṭa*), serving as his triumphant banner.

#### Section II: Personified Iconography (*Caraṇāyudha*)
In classical texts, the Kukkuṭa is praised as an independent divine entity:
* Described as **Caraṇāyudha** ("one whose claws are its weapons").
* Body lustrous as molten gold (*Hemābha-deha-dyutiḥ*), neck and legs adorned with divine ornaments.
* Flaming pale-red comb resembling the sacred lotus (*Gaurī-hasta-saroja-śikhāḥ*), and bright red beak.

#### Section III: Theological Meaning
The rooster’s crow heralds the dawn, dispelling the darkness of night. Symbolically, the Kukkuṭa represents the awakening of divine consciousness, dispelling the pitch darkness of ignorance (*Avidyā*) and announcing the arrival of divine wisdom (*Jñāna*).

Source: Skanda Purāṇa; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_030",
        "study_id": "s_mythics_030",
        "title": "Mythics #27: Makara (The Primordial Aquatic Beast & Architectural Foliage)",
        "caption": "The ancient aquatic chimera combining crocodile, shark, and elephant attributes; mount of Gaṅgā and source of Makara-toraṇa arches.",
        "text": """### Mythics #27: Makara (The Primordial Aquatic Beast & Architectural Foliage)

The **Makara** is the most ancient and ubiquitous mythical chimera in classical Indian art, appearing as early as the Maurya and Śuṅga periods (Bharhut, 2nd C. BCE). Sharing attributes of a crocodile, shark, elephant, and peacock, it represents the primordial generative powers of the cosmic ocean.

#### Section I: Composite Anatomy
*Śilpa Śāstras* define the Makara as a marvelous chimera composed of diverse creatures:
* Jaws and teeth of an estuarine crocodile (*Kumbhīra*).
* Curled prehensile trunk of an elephant (*Gaja-śuṇḍā*).
* Scaled body of a fish or shark with fins.
* Luxuriant scrolling tail of a peacock with blooming vegetal foliage (*Patra-latā*).

#### Section II: Roles in Iconography and Architecture
* **The Sacred Vāhana:** Serves as the personal mount of **Goddess Gaṅgā** (the sacred river) and **Varuṇa** (Lord of the Cosmic Waters), signifying lordship over life-giving waters.
* **The Makara-Toraṇa (Aureole Arch):** In South Indian bronzes and stone doorways, two facing Makaras sit at the base of the arch (*Prabhāvalī*), their open jaws discharging a glorious cascade of jeweled scrolling floral arabesques that crest in the central *Kīrtimukha* mask.
* **Makara-Kuṇḍala:** Elaborate earring worn by major male divinities, symbolizing sovereign aquatic vitality.
* **Gargoyles (*Praṇāla*):** Temple drainage spouts carrying sacred ablution water (*Abhiṣeka-tīrtha*) from the sanctum are universally sculpted in the form of an open-mouthed Makara.

Source: Mayamata; Kāśyapa Śilpa Śāstra; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_031",
        "study_id": "s_mythics_031",
        "title": "Mythics #28: Mayūra (The Sacred Peacock Mount of Muruga)",
        "caption": "The iridescent thousand-eyed peacock mount (Mayūra) of Lord Muruga, celebrated as the slayer of serpents (Bhujangabhuk).",
        "text": """### Mythics #28: Mayūra (The Sacred Peacock Mount of Muruga)

The **Mayūra** (peacock) is renowned across Indian iconography for its splendid iridescent crown (*Śikhī*), deep sapphire-blue throat (*Nīlakaṇṭha*), and magnificent fanning tail adorned with thousand-eyed plumes (*Citra-piñchaka*).

#### Section I: Mount of Lord Muruga
In South Indian temple bronzes, the peacock is the consecrated vahana of Lord **Muruga** (Kārttikeya, Subrahmaṇya):
* Muruga is sculpted standing gracefully beside the peacock or seated majestically atop its back (*Mayūra-vāhana*).
* The peacock is sculpted with fierce vitality, frequently holding a writhing snake (*Sarpa*) securely in its beak or claws.
* This attribute gives the peacock its famous epithet **Bhujangabhuk** ("eater of serpents").

#### Section II: Puranic Legend of Indra's Form
In the *Rāmāyaṇa*, during the cosmic war with Rāvaṇa, the king of gods, Indra, assumed the protective form of a peacock. In gratitude, Indra bestowed upon the peacock its lustrous plumage, declaring that its fanning tail would display a thousand luminous eyes (*Sahasrākṣa*), echoing Indra's own thousand-eyed divine vision.

#### Section III: Philosophical Symbolism
The snake held in the peacock’s beak represents the poisonous venom of human arrogance (*Ahaṅkāra*), sensory desires, and karmic illusion (*Māyā*). By consuming the serpent without being poisoned, the peacock symbolizes the total eradication of base passions, transforming poison into the radiant beauty of spiritual illumination.

Source: Skanda Purāṇa; Rāmāyaṇa; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_032",
        "study_id": "s_mythics_032",
        "title": "Mythics #29: Mahiṣāsura (The Buffalo Titan Subdued by Durgā)",
        "caption": "The formidable buffalo-titan Mahiṣāsura, slain by Goddess Durgā as Mahiṣāsuramardinī in the triumph of cosmic Dharma.",
        "text": """### Mythics #29: Mahiṣāsura (The Buffalo Titan Subdued by Durgā)

**Mahiṣāsura** (the Buffalo Titan) was a mighty Asura king born of Sage Kaśyapa and the she-buffalo Mahiṣī. Granted an invincible boon by Brahmā that no god, demon, or man could slay him, Mahiṣāsura conquered the three worlds and drove the Devas out of their celestial abodes.

#### Section I: The Manifestation of Durgā
Unable to conquer him individually, the supreme gods united their fiery wrath (*Tejas*):
1. From the concentrated radiance of Śiva, Viṣṇu, Brahmā, and the Lokapālas emerged the supreme eight- or ten-armed Goddess **Durgā**.
2. Each god bestowed his supreme weapon upon her: Śiva his Trident, Viṣṇu his Discus, Varuṇa his Conch, Indra his Thunderbolt, and Himavat the Lion mount.
3. In the monumental cosmic battle, Durgā dismantled the Asura's shapeshifting illusions, cleaving his buffalo form and earning the glorious title **Mahiṣāsuramardinī**.

#### Section II: Iconographic Portrayal in South Indian Bronzes
In classical Pallava and Chola bronzes and rock reliefs:
* **The Hybrid Warrior:** Depicted as an athletic human warrior with sharp buffalo horns sprouting from his brow, wielding a heavy mace or sword.
* **The Severed Buffalo:** Depicted as a decapitated buffalo carcass from whose neck springs forth the human torso of the demon, struggling desperately.
* **The Triumph:** Durgā plants her delicate foot firmly on the demon’s body, her trident (*Triśūla*) piercing his breast, while her lion mount sinks its fangs into his flank. Despite his defeat, the demon looks up into the Goddess’s face, receiving instant spiritual liberation (*Mokṣa*) through her touch.

Source: Devī Māhātmyam; Mārkaṇḍeya Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch4():
    print("Beginning curation of Batch 4 (Plates 25 to 32) for Panchaloha Primer and Mythics...\n")
    
    # -------------------------------------------------------------------------
    # Phase 1: PostgreSQL Update
    # -------------------------------------------------------------------------
    print("--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    
    for plate in PRIMER_BATCH4:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH4:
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
    
    for plate in PRIMER_BATCH4:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH4:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Mythics] {plate['id']}: {plate['title']}")
        
    duck_conn.close()
    print("DuckDB updates committed successfully!\n")
    print("Batch 4 curation complete for both series!")

if __name__ == "__main__":
    curate_batch4()
