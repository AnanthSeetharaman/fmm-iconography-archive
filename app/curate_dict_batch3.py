"""
Curate Batch 3 for Dictionary of Iconography (Plates 19 to 27).
Series: Series 2 (Dictionary of Iconography — Archival Reference Index, study_id: 's_dict_archival_index')
Plates: pl_dict_idx_019 to pl_dict_idx_027

Eliminates all watermarks, corrupted OCR dumps, and letter-spaced artifacts.
Provides canonical Sanskrit terms with full IAST diacritics, rich markdown formatting,
comparative tables, and canonical Shilpa Shastra & Agama citations.
Updates both PostgreSQL (Supabase) and DuckDB (backend/data/fmm_archive.duckdb).
"""
import sys
import os
import duckdb

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from database import get_db

BATCH_3_PLATES = [
    {
        "id": "pl_dict_idx_019",
        "title": "Dictionary of Iconography #19: Lexicon G (Part II) — Garuḍāsana to Guptāsana",
        "caption": "Canonical terms under G covering eagle seats, sacred cows, bells, collar torques, vultures, and concealed yogic postures.",
        "text": """### Dictionary of Iconography #19: Lexicon G (Part II) — Garuḍāsana to Guptāsana

This plate completes the lexical catalog for the letter **G**, documenting sacred theriomorphic vehicles, percussion bells, neck ornaments, and yogic postures:

#### Lexical Catalog & Analysis

* **Garuḍāsana (The Eagle Stance / Mount Throne):** A yogic posture wherein one leg is twisted tightly around the other while standing, or an ornate processional throne (*Pīṭha*) supported by dynamic kneeling figures of **Garuḍa** with outspread wings.
* **Gaus (The Sacred Cow / Kāmadhenu):** The sacred bovine embodying celestial abundance, the nourishing earth (*Pṛthivī*), and cosmic maternal grace. Receptive vehicle of pastoral divinities.
* **Ghaṇṭā (The Sacred Ritual Bell):** The bronze ceremonial bell rung during liturgical worship to invoke benevolent divinities and expel malignant entities. The bell's ringing tone embodies acoustic space (*Ākāśa*) and primordial vibration (*Nāda*). Carried by **Śiva**, **Durgā**, and **Skanda**.
* **Ghaṇṭāmālā (Garland of Bells):** A decorative garland composed of small resonant brass or gold bells strung upon a cord, worn around the waist of divinities or adorning temple door lintels and sacrificial bulls.
* **Gokarṇa (Spouted Libation Vessel / Cow-Ear Pitcher):** A distinctive ritual vessel endowed with a spout curved like a cow's ear (*Gau-karṇa*). Held in the lower hand of **Śiva Viṣāpaharaṇamūrti** to receive or administer celestial antidote for the ocean poison.
* **Gopāla / Govinda (Protector of Cattle):** The beloved pastoral theophany of Lord **Kṛṣṇa** in Vṛndāvana, depicted playing the flute (*Veṇugopāla*) leaning against a milch cow, captivating all animate and inanimate creation.
* **Graiveyaka (Broad Jewelled Collar Torque):** An ornate, close-fitting necklace or collar forged of interlocking gold segments set with precious gems, sitting flush against the clavicles.
* **Gṛdhra (The Vulture):** The bird of prey associated with cremation grounds, austerity, and karmic retribution. Serves as the canonical mount (**Vāhana**) of the planetary deity **Śani** (Saturn) and the fierce goddess **Nirṛti**.
* **Gṛdhramastaka (Vulture-Headed):** A rare zoomorphic depiction portraying an ascetic deity with the head and beak of a vulture, symbolic of swift discernment between temporal decay and eternal spirit.
* **Guṇa (Cosmic Qualities / Strands of Nature):** The three fundamental constituent qualities of cosmic nature (*Prakṛti*): *Sattva* (light, harmony, purity), *Rajas* (passion, dynamism, ego), and *Tamas* (darkness, inertia, decay).
* **Guptāsana (Concealed Yogic Posture):** An advanced meditative sitting posture resembling *Vīrāsana*, wherein the ankles are drawn under the pelvis such that the heels and feet remain completely concealed beneath the folds of the lower dhoti.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_020",
        "title": "Dictionary of Iconography #20: Master Iconometric Grid — Horizontal Plumblines & Transverse Sutras",
        "caption": "Authoritative diagrammatic inventory of horizontal bodily plumblines (Sūtras) calibrating divine anatomical proportions.",
        "text": """### Dictionary of Iconography #20: Master Iconometric Grid — Horizontal Plumblines & Transverse Sutras

In the classical sculpting of divine forms (*Bimba-nirmāṇa*), vertical plumblines must intersect eleven precise transverse horizontal levels (**Sūtras**). These horizontal coordinates govern the accurate placement of facial features, muscular transitions, joints, and garments.

#### Section I: The Eleven Transverse Horizontal Sūtras

| Transverse Level | Sanskrit Nomenclature | Anatomical Horizon & Curatorial Alignment |
| :--- | :--- | :--- |
| **1. Cranial Vertex** | **Uṣṇīṣa-sūtra** | The supreme horizontal line marking the apex of the skull dome or crest base. |
| **2. Hairline** | **Keśānta-sūtra** | The upper boundary of the forehead where matted locks or crown emerge. |
| **3. Eyebrow Axis** | **Bhrū-sūtra** | The horizontal transverse plane passing through the root and arches of the eyebrows. |
| **4. Pupillary Axis** | **Akṣi-sūtra** | Transverse line bisecting the pupils, tear ducts, and upper ear attachments. |
| **5. Nostril Axis** | **Nāsāputa-sūtra** | The baseline of the nasal columella, nostrils, and lower ear lobule margins. |
| **6. Throat Notch** | **Hikkā-sūtra** | The level of the suprasternal jugular notch at the root of the clavicles. |
| **7. Nipple Horizon** | **Vakṣasthalā-sūtra** | Transverse line traversing the center of both breasts (*Stana-cūcuka*). |
| **8. Navel Axis** | **Nābhi-sūtra** | The horizontal plane bisecting the center of the deep navel depression. |
| **9. Pelvic Groin** | **Medhra-sūtra** | The transverse line across the lower pubic arch and perineum baseline. |
| **10. Knee Joints** | **Jānu-sūtras** | Dual planes marking the upper margin (*Jānumūrdha*) and lower margin (*Jānvadhaḥ*) of the patella. |
| **11. Ankle & Base** | **Gulpha & Bhūmi-sūtra** | The malleolus level (*Gulphānta*) and the final ground baseline of the pedestal (*Bhūmi*). |

#### Section II: Sculptural Harmonics
When an icon is cast in the triple-bend posture (**Tribhaṅga**), the *Brahmasūtra* remains plumb, while the horizontal *sūtras* tilt at calibrated complementary angles. If the *Bhrūsūtra* tilts slightly to the right, the *Hikkāsūtra* tilts leftward, and the *Nābhisūtra* counters back to the right, achieving dynamic equilibrium without structural collapse.

Source: Kāśyapa Śilpa Śāstra, Paṭala 6; Mayamata, Chap. 26; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_021",
        "title": "Dictionary of Iconography #21: Lexicon H (Part I) — Halāsana to Hastasvastika",
        "caption": "Canonical terms under the letter H covering ploughs, cosmic venom, wild geese, thrones, necklaces, and crossed-hand gestures.",
        "text": """### Dictionary of Iconography #21: Lexicon H (Part I) — Halāsana to Hastasvastika

This plate documents foundational iconographical terms under the initial letter **H**, surveying agricultural weaponry, primordial poisons, aquatic mounts, and devotional postures:

#### Lexical Catalog & Analysis

* **Halāsana (The Plough Posture):** A classical haṭha-yoga posture wherein the practitioner lies supine and lifts the legs straight over the head until the toes touch the earth behind, resembling the curved iron ploughshare.
* **Hala (The Agricultural Plough / Lāṅgala):** The heavy curved wooden beam fitted with a sharp metallic blade. The signature martial attribute of **Balarāma** (hence his epithets *Haladhara* and *Halāyudha*), **Varāhī**, and **Trivikrama**. Symbolizes the furrowing of cosmological space, agrarian fertility, and the unearthing of hidden spiritual knowledge.
* **Halāhala (The Primordial Ocean Venom):** The lethal, virulent blue poison that surfaced from the churning of the Milk Ocean (*Samudra Manthana*), threatening to incinerate the cosmos. Lord **Śiva** consumed the venom out of supreme compassion, arresting it within his throat which turned deep sapphire-blue, earning him the glorious title **Nīlakaṇṭha**.
* **Haṃsa (The Sacred Swan / Wild Goose):** The mythical aquatic bird celebrated in Indian philosophy for its supreme faculty of discernment (*Viveka*—the miraculous capacity to separate milk from water). Serves as the radiant vehicle (**Vāhana**) of **Brahmā** and **Sarasvatī**. Symbolizes the enlightened soul (*Paramahaṃsa*) soaring beyond worldly illusion.
* **Haṃsamudrā (The Swan Hand Gesture):** A classical dance and iconographical gesture wherein the tips of the thumb, forefinger, and middle finger are joined together while the ring and little fingers extend gracefully outward, evoking the slender head and beak of a swimming swan.
* **Haṃsasiṃhāsana (The Goose-Lion Throne):** An imperial consecrated pedestal or throne whose supporting plinth legs are sculpted as alternating rampant lions (*Siṃha*) and stately geese (*Haṃsa*), harmonizing royal martial majesty with serene spiritual wisdom.
* **Haṃsavāhana (He whose Mount is the Swan):** The canonical liturgical epithet of the cosmic creator **Brahmā**, surveying universal architecture from his celestial avian chariot.
* **Hāra (The Long Beaded Garland / Necklace):** A long, opulent necklace composed of pearls, gold beads, or gems hanging down over the chest. In Pallava sculpture, hāras are broad and compact; by Late Chola and Vijayanagara times, they lengthen into cascading multi-tiered strands extending to the navel.
* **Hasta (Symbolic Hand Posture / Mudrā):** The precise anatomical configuration of the hands and fingers. In iconographical treatises, *hasta* specifically designates the disposition of the whole arm and hand in space, whereas *mudrā* denotes the communicative gesture of the fingers.
* **Hastasvastika (Crossed-Hands Devotional Stance):** A posture of reverent surrender and submission wherein the wrists are crossed over the chest with palms turned inward or outward, frequently seen in attendant statues and captured demonic supplicants.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_022",
        "title": "Dictionary of Iconography #22: Lexicon H (Part II) — Hayasiṃhāsana to Huḍukka",
        "caption": "Canonical terms under the letter H covering horse thrones, the golden deer, cosmic womb, equine wisdom, and sacred folk drums.",
        "text": """### Dictionary of Iconography #22: Lexicon H (Part II) — Hayasiṃhāsana to Huḍukka

This plate concludes the lexical inventory for the letter **H**, examining composite thrones, epic mirages, primordial cosmic origins, and ritual percussion:

#### Lexical Catalog & Analysis

* **Hayasiṃhāsana (The Horse-Lion Throne):** A royal or divine throne supported by carved equestrian (*Haya*) and leonine (*Siṃha*) brackets, uniting swift military mobility with sovereign courage.
* **Hemamṛga (The Golden Deer):** The dazzling mirage deer with sapphire hooves and golden hide adopted by the demon **Mārīca** in the *Rāmāyaṇa* to lure Lord **Rāma** away from the hermitage, enabling the abduction of Sītā. Symbolizes the deceptive allure of sensory desires (*Māyā*).
* **Hastin (The Noble Elephant / Gaja):** The majestic tusker, revered as the bedrock of royal armies, the living embodiment of rain clouds, and the primordial guardian of the quarters of space (*Aṣṭadiggajas*).
* **Hiraṇyagarbha (The Golden Womb / Primordial Egg):** The luminous cosmic golden egg floating upon the primordial waters of non-manifestation from which **Brahmā** and the universe manifested at the dawn of creation (*Sṛṣṭi*).
* **Haya (The Equine Steed / Horse):** Emblem of solar brilliance, virility, and speed. In the theophany of **Hayagrīva**, the equine head personifies divine wisdom, Vedic chanting, and the revelation of sacred knowledge.
* **Huḍukka (The Hourglass Wand Drum / Uḍukkai):** A small hourglass-shaped friction drum played with the fingers while a strap is squeezed beneath the arm to modulate the pitch. Sacred to folk rituals of **Māriyamman**, **Śāstā**, and esoteric forms of **Śiva**.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_023",
        "title": "Dictionary of Iconography #23: Chronological Typology: Sacred Thread (Yajñopavīta) & Gaṇapati Bands",
        "caption": "Evolutionary timeline tracing sacred cords, buckled cross-belts, and stomach bands across South Indian sculpture.",
        "text": """### Dictionary of Iconography #23: Chronological Typology: Sacred Thread (Yajñopavīta) & Gaṇapati Bands

The sacred sacerdotal cord (**Yajñopavīta**) worn diagonally across the left shoulder and descending to the right hip represents one of the most reliable indices for dynastic dating in South Indian iconography.

#### Section I: Dynastic Evolution of the Yajñopavīta

| Dynastic Era | Structural Morphology | Fastener & Breast Clasp Treatment |
| :--- | :--- | :--- |
| **Pallava** (c. 650–850 CE) | Broad, flat ribbon-like band (*Vastra-yajñopavīta*). | Extends boldly over the right forearm in three-dimensional sculpture; fastened at the left chest by a simple double loop without elaborate buckles. |
| **Early Chola** (c. 850–1000 CE) | Slender, multi-stranded cord composed of three fine threads (*Trivṛt-sūtra*). | Clasp features a delicate floral knot or circular pearl blossom. The cord bifurcates at the chest, one strand draping down toward the stomach band (*Udarabandha*). |
| **Later Chola** (c. 1000–1279 CE) | Prominent beaded cord with ornate circular medallions. | Heavy, multi-strand braiding; jewel buckles at the clavicle disgorge suspended pearl drops. |
| **Vijayanagara** (c. 1336–1565 CE) | Rigid, metallic architectural band with high-relief clasps. | Sits stiffly across the chest; sharp geometric edges and prominent raised circular studs; never touches or crosses the right forearm. |

#### Section II: The Gaṇapati Sacred Band (*Sarpa-yajñopavīta*)
In images of Lord **Gaṇeśa**, the conventional cotton or silk thread is canonically replaced by a living serpent (**Sarpa-yajñopavīta**):
* **Pallava Gaṇapati:** The snake thread is simple, its small hooded head resting gently near the left nipple.
* **Chola Gaṇapati:** The serpent coils dynamically around the pot-belly, its expanded multi-fold hood (*Phaṇā*) raised dramatically against the left chest, tail coiled near the hip.
* **Vijayanagara Gaṇapati:** Highly stylized serpent with prominent diamond scale patterns, jewel eyes, and sharp raised hood.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_024",
        "title": "Dictionary of Iconography #24: Lexicon I & Ī — Ikṣu to Īśvara",
        "caption": "Canonical terms under the letters I and Ī including sugarcane bows, composite hybrid beasts, wish-granting mudrās, and supreme lordship.",
        "text": """### Dictionary of Iconography #24: Lexicon I & Ī — Ikṣu to Īśvara

This plate documents essential iconographical terms under the vowels **I** and **Ī**, surveying botanical attributes, composite mythical beasts, and divine sovereignty:

#### Lexical Catalog & Analysis

* **Ikṣu / Ikṣudaṇḍa (Sugarcane Stalk):** A tall, segmented stalk of sweet sugarcane held as an auspicious emblem by **Gaṇeśa**, **Kāmākṣī**, **Lalitā Tripurasundarī**, and **Rājarājeśvarī**. Symbolizes the sweet essence of spiritual bliss (*Ānanda*) and the cosmic mind.
* **Iḍāpātra (Oblong Libation Vessel):** An oblong wooden or metallic ceremonial cup equipped with a central handle, used by priests in Vedic *Yajñas* to hold consecrated milk and ghee offerings.
* **Ihamṛga (Composite Mythical Chimera):** A fabulous zoomorphic hybrid creature synthesizing anatomies of disparate beasts, birds, and reptiles (e.g., the aquatic **Makara**, the leonine bird-predator **Śarabha**, and the horned lion **Śārdūla**). Deployed in architectural friezes to ward off negative spirits.
* **Ikṣukodaṇḍa (Sugarcane Bow):** The celebrated bow strung with honeybees and fashioned from a bendable sugarcane stalk, wielded by **Kāmadeva** and Goddess **Tripurasundarī**. Symbolizes the mind projecting sensory inclinations.
* **Indracāpa / Indradhanus (Indra's Celestial Rainbow):** The multicolored cosmic bow displayed across the heavens by the king of the gods, symbolizing victory over rainstorms and universal covenant.
* **Īśa / Īśāna (The Supreme Ruler):** The northeastern cosmic aspect of Lord **Śiva**, representing the supreme quintessence of wisdom, ether (*Ākāśa*), and absolute transcendence.
* **Iṣṭaprada-mudrā (Wish-Fulfilling Gesture):** A theological variant of the boon-granting gesture (**Varadamudrā**), wherein the deity's hand extends downward with open palm facing the devotee, guaranteeing the granting of all righteous desires (*Iṣṭa*).
* **Indu (The Moon / Soma):** The celestial orb presiding over botanical growth, mind (*Manas*), and cooling nectar, represented as a crescent adorning the crest of Śiva.
* **Iṣu (The Swift Arrow / Bāṇa):** The feathered projectile symbolizing focused psychic intention and the swift destruction of demonic ego.
* **Īśvara (The Supreme Sovereign Lord):** The theological designation of God as the personal, omnipotent, and omniscient ruler, creator, sustainer, and dissolver of the cosmos.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_025",
        "title": "Dictionary of Iconography #25: Canonical Image Typology: Beras & Cult Classifications",
        "caption": "The foundational tripartite classification of sacred temple icons (Achala, Cala, Calācala) and the fivefold ritual beras (Pañcabera).",
        "text": """### Dictionary of Iconography #25: Canonical Image Typology: Beras & Cult Classifications

In Āgamic temple administration and Shilpa Shastra, consecrated sacred images (**Beras** or **Vigrahas**) are classified according to mobility, material permanence, and specific liturgical function.

#### Section I: The Primary Tripartite Mobility Classification

| Classification | Mobility Status | Material Composition & Liturgical Function |
| :--- | :--- | :--- |
| **Achala (Mūlabera / Dhruvabera)** | Immovable / Permanently Fixed | Sculpted from hard stone (*Śilā*) or mortar (*Sudhā*); consecrated permanently in the sanctum sanctorum (*Garbhagṛha*); receives core ablutions. |
| **Cala (Utsavabera / Calabera)** | Fully Movable | Cast in sacred five-metal alloy (**Pañcaloha**); carried out in temple chariots and palanquins during public festivals (*Brahmotsava*). |
| **Calācala** | Conditionally Movable | Icons of intermediate size (such as large bronze festival deities or relief panels) that can be shifted within the sanctum precincts for specialized annual rites. |

#### Section II: The Fivefold Ritual Bera System (*Pañcabera*)
In major Vaikhānasa and Śaiva temple complexes, the divine presence is channeled through five distinct specialized icons:
1. **Dhruvabera:** The primordial stationary stone icon that anchors cosmic energy within the sanctum.
2. **Kautukabera:** A miniature metallic image kept permanently in the sanctum, receiving the daily morning and evening water libations (*Nityābhiseka*).
3. **Utsavabera:** The magnificent processional bronze adorned with silk vestments and gold crowns, carried through the streets to grant darśana to all devotees.
4. **Snānabera:** A specialized bronze icon dedicated exclusively to daily elaborate ceremonial baths.
5. **Balibera:** The compact bronze deity carried by priests three times daily around the temple corridors to supervise the distribution of consecrated food offerings (*Bali*) to guardian spirits.

Source: Vimānārcanākalpa of Marīci; Kāśyapa Śilpa Śāstra, Paṭala 2; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_026",
        "title": "Dictionary of Iconography #26: Lexicon J (Part I) — Jala to Jīva",
        "caption": "Canonical terms under J covering cosmic waters, aquatic chimeras, matted locks, vulture kings, door guardians, and the embodied soul.",
        "text": """### Dictionary of Iconography #26: Lexicon J (Part I) — Jala to Jīva

This plate documents foundational iconographical terms under the initial letter **J**, exploring cosmic hydrology, matted ascetical hairstyles, epic guardians, and the soul:

#### Lexical Catalog & Analysis

* **Jala (The Cosmic Waters):** The primordial primordial ocean (*Kāraṇa-salila*) from which all manifest life emerges during creation and into which it dissolves during cosmic dissolution (*Pralaya*).
* **Jalaśāyin / Jalaśayana (Reclining upon the Waters):** The sublime cosmic theophany of Lord **Viṣṇu** reclining in yogic slumber (*Yoganidrā*) upon the thousand-headed serpent **Śeṣa** afloat on the Milk Ocean, contemplating the next cycle of universal creation.
* **Jala-turaga (The Water-Horse):** A mythical aquatic chimera possessing the forequarters of a prancing horse and the scaly curled tail of a fish or makara, carved in maritime temple brackets.
* **Jala-hastin / Jalebha (The Water-Elephant):** An aquatic chimera combining the head and tusks of an elephant with the body and flippers of a marine creature, serving as a mount for nature spirits (**Yakṣas** and **Yakṣīs**).
* **Jaṭā (Matted Ascetic Locks):** The twisted, uncombed cords of hair maintained by ascetics, sages, and Lord **Śiva**, symbolizing absolute renunciation of worldly vanity and mastery over spiritual energies.
* **Jaṭābandha / Jaṭābhāra / Jaṭāmukuṭa (The Matted Lock Crown):** An elaborate sculptural hairstyle wherein the long matted locks are gathered, braided, and piled high into a towering cylindrical crown adorned with the crescent moon (*Candra*), a skull (*Kapāla*), and the river goddess **Gaṅgā**.
* **Jaṭāmaṇḍala (The Radiating Halo of Dreadlocks):** A terrifying ascetical hairstyle wherein the matted locks flare outward radially around the head like a fiery halo, characteristic of wrathful divinities such as **Bhairava**, **Cāmuṇḍā**, and **Vīrabhadra**.
* **Jaṭāyu (The King of Vultures):** The noble son of Aruṇa who valiantly battled the demon king **Rāvaṇa** in mid-air to rescue the abducted **Sītā**, sacrificing his life in the service of Dharma.
* **Jaya (Sanctum Door Guardian):** One of the twin celestial door-keepers (**Dvārapālakas**) of Lord Viṣṇu's heavenly realm Vaikuṇṭha, standing on the sanctum flank paired with **Vijaya**.
* **Jharī (Long-Necked Spouted Pitcher):** A ceremonial silver or bronze water-jug endowed with an elongated slender neck and curving spout, used for pouring lustral water during royal consecrations.
* **Jihvā (The Divine Tongue):** The tongue, especially the terrifying protruding tongue of **Kālī** signifying the devouring of time and ego, or the seven tongues of the sacrificial fire god **Agni** (*Saptajihvā*).
* **Jīva (The Individual Embodied Soul):** The eternal spiritual conscious entity (*Jīvātman*) undergoing transmigratory cycles (*Saṃsāra*) until achieving liberation (*Mokṣa*) through union with the Supreme.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_027",
        "title": "Dictionary of Iconography #27: Lexicon J (Part II) — Jñāna to Jvālāmukhī",
        "caption": "Canonical terms under J covering gestures of wisdom, sacrificial ladles, sacred ash pouches, and flaming halos of wrathful deities.",
        "text": """### Dictionary of Iconography #27: Lexicon J (Part II) — Jñāna to Jvālāmukhī

This plate concludes the lexical inventory for the letter **J**, detailing transcendent gnostic hand mudrās, sacrificial ladles, sacred ash sacks, and aureoles of living fire:

#### Lexical Catalog & Analysis

* **Jñāna (Transcendental Wisdom):** Spiritual gnosis and direct metaphysical realization of the non-dual Absolute, surpassing mere intellectual or bookish knowledge.
* **Jñānabhaṇḍa (The Vessel of Wisdom):** An emblematic pot or spherical vessel containing the nectar of pure wisdom, held by Goddess **Sarasvatī** or celestial preceptors.
* **Jñānamudrā (The Gesture of Knowledge):** The contemplative hand gesture wherein the tip of the index finger touches the tip of the thumb to form a perfect circle while the hand is held against the center of the chest (distinguished from *Cinmudrā* which is held near the right knee). Symbolizes the realization of the indwelling Self.
* **Jñānanetra (The Eye of Wisdom):** The vertical frontal third eye situated between the eyebrows of Lord **Śiva**, capable of incinerating cosmic ignorance and perceived reality with transcendent spiritual insight.
* **Juhu (The Sacrificial Wooden Spoon):** A long-handled ceremonial wooden ladle with a tongue-shaped bowl, carved from sacred *Palāśa* wood and used by the Hotṛ priest in Vedic rituals to pour clarified butter into the sacred fire.
* **Jūlī (The Ascetic Ash-Bag):** A small cloth sack or leather pouch containing consecrated cow-dung ashes (**Vibhūti**), carried suspended from the shoulder by wandering ascetic theophanies of **Śiva**.
* **Jvālā (Cosmic Fire Tongue):** The upward-leaping tongues of pure flame emanating from the rim of the halo, the crown of Agni, or the weapons of wrathful divinities.
* **Jvālākeśa / Jvalitaśikhā (Flaming Hair):** An apotropaic iconographical feature wherein the hair is depicted standing stiffly erect and blazing into sharp tongues of flame, canonical to **Agni**, **Bhairava**, and fierce aspects of **Durgā**.
* **Jvālāmālā (Garland / Aureole of Flames):** A continuous radiant halo composed of interlocking fiery tongues encircling the entire divine body, celebrated in images of **Naṭarāja** as the blazing wheel of cosmic time.
* **Jvālāmukhī (Fire-Mouthed Goddess):** A fearsome Śākta manifestation whose mouth disgorges radiant volcanic fire, incinerating the demonic hosts.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch_3():
    print("Beginning curation of Batch 3 (Plates 19 to 27)...")
    
    # -------------------------------------------------------------------------
    # 1. PostgreSQL (Supabase)
    # -------------------------------------------------------------------------
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    for plate in BATCH_3_PLATES:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG] {plate['id']}: {plate['title']}")
    pg_conn.commit()
    pg_conn.close()
    print("PostgreSQL updates committed successfully!")
    
    # -------------------------------------------------------------------------
    # 2. DuckDB (backend/data/fmm_archive.duckdb)
    # -------------------------------------------------------------------------
    print("\n--- Phase 2: Updating DuckDB ---")
    duck_conn = duckdb.connect("backend/data/fmm_archive.duckdb")
    for plate in BATCH_3_PLATES:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB] {plate['id']}: {plate['title']}")
    duck_conn.close()
    print("DuckDB updates committed successfully!")
    print("\n>>> Batch 3 (Plates 19 to 27) successfully curated and synchronized across all databases! <<<\n")

if __name__ == "__main__":
    curate_batch_3()
