"""
Curate Batch 5 for Dictionary of Iconography (Plates 37 to 45).
Series: Series 2 (Dictionary of Iconography — Archival Reference Index, study_id: 's_dict_archival_index')
Plates: pl_dict_idx_037 to pl_dict_idx_045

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

BATCH_5_PLATES = [
    {
        "id": "pl_dict_idx_037",
        "title": "Dictionary of Iconography #37: Lexicon L (Part II) — Līlā to Lolahasta-mudrā",
        "caption": "Canonical terms under L covering cosmic divine play, lost-wax metallurgy (Lohaja), and graceful pendant arm gestures.",
        "text": """### Dictionary of Iconography #37: Lexicon L (Part II) — Līlā to Lolahasta-mudrā

This plate completes the lexical survey for the letter **L**, exploring the philosophy of divine play, metallurgical casting traditions, and lyrical bodily gestures:

#### Lexical Catalog & Analysis

* **Līlā (Cosmic Divine Sport / Play):** The fundamental theological doctrine in Indian metaphysics positing that the creation, preservation, and dissolution of the cosmos are not driven by necessity, desire, or deficiency, but represent the effortless, joyful, spontaneous sport (*Līlā*) of the Supreme Divinity. Exemplified in the *Kṛṣṇa-līlā* and *Śiva-līlā*.
* **Lohaja (Lost-Wax Metal Castings / Cire Perdue):** Sacred images fashioned from molten metals (*Loha*), specifically the revered five-metal alloy (**Pañcaloha**). In Shilpa Shastra treatises (*Kāśyapa Śilpa Śāstra*, *Mānasāra*), *Lohaja* images are cast exclusively via the ancient cire perdue (*Madhūcchiṣṭa-vidhāna*) technique, ensuring that every consecrated bronze is an indivisible, hollow-free solid casting (*Ghana-bimba*).
* **Lolahasta-mudrā (The Dangling Pendant Arm Gesture):** A sculptural and dance gesture wherein the arm dangles effortlessly and languidly down along the side of the torso like the relaxed tail of a grazing cow (*Lolamudrā*). Expresses sovereign ease, tranquility, and natural anatomical grace in standing goddesses and youth icons.

Source: Kāśyapa Śilpa Śāstra, Paṭala 8; Śilpa Ratna, Chap. 2; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_038",
        "title": "Dictionary of Iconography #38: Canonical Image Classification — Manifestation & Disposition",
        "caption": "Foundational taxonomies of divine imagery: dimensionality (Citra/Citrārdha/Citrābhāsa), anthropomorphism, and emotional disposition.",
        "text": """### Dictionary of Iconography #38: Canonical Image Classification — Manifestation & Disposition

Classical Shilpa treatises and Āgamas classify all sacred imagery across three interlocking taxonomic dimensions: physical dimensionality, anthropomorphic manifestation, and liturgical disposition (*Bhāva*).

#### Section I: Dimensionality & Relief Classification

| Dimensional Class | Sanskrit Designation | Technical Definition & Architectural Placement |
| :--- | :--- | :--- |
| **Fully in the Round** | **Citra** | Completely three-dimensional sculpture carved on all sides; fully freestanding. Reserved for primary sanctum images (*Mūlabera*) and processional bronzes (*Utsavabera*). |
| **High / Half Relief** | **Citrārdha** | High-relief sculpture where the front and sides project boldly from the stone wall, but the back remains attached to the architectural slab. Common on temple niche walls (*Koṣṭhas*). |
| **Low Relief & Fresco** | **Citrābhāsa** | Flat pictorial representations, low bas-reliefs, and frescoes painted upon plaster walls, wooden boards, or consecrated fabrics (*Paṭa*). |

#### Section II: Anthropomorphic Manifestation Modes
* **Vyakta (Manifest / Anthropomorphic):** Divinities depicted with recognizable anatomical bodily forms, faces, limbs, and attributes (e.g., *Somāskanda*, *Viṣṇu*, *Durgā*).
* **Avyakta (Unmanifest / Aniconic):** Transcendental divine presence without anatomical limbs or human features, preeminently embodied by the sacred cylindrical **Liṅga** and the fossilized **Śālagrāma**.
* **Vyaktāvyakta (Manifest-Unmanifest / Semi-Iconic):** Intermediate composite forms uniting aniconic shafts with sculpted facial features, notably the **Mukhaliṅga** (bearing one to four sculpted heads of Śiva).

#### Section III: Emotional & Liturgical Dispositions
* **Śānta / Saumya (Peaceful & Pacified):** Serene icons characterized by gentle smiling countenances, conferring blessings, protection, and spiritual liberation to householders.
* **Ugra / Raudra (Fierce & Wrathful):** Terrifying theophanies endowed with flaming crowns, protruding fangs, and brandished weapons (*Bhairava*, *Narasimha*, *Cāmuṇḍā*), incinerating cosmic evil.
* **Ābhicārika (Subjugating & Protective):** Images consecrated in remote forests, mountains, or borders to confound invaders and protect the realm, rarely worshipped within peaceful town settlements.

Source: Kāśyapa Śilpa Śāstra, Paṭala 3; Mānasāra, Chap. 51; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_039",
        "title": "Dictionary of Iconography #39: Lexicon M (Part I) — Madhūcchiṣṭa-vidhāna to Māṃsa",
        "caption": "Canonical terms under M covering lost-wax foundry methods, honey vessels, buffaloes, aquatic makaras, and garlands.",
        "text": """### Dictionary of Iconography #39: Lexicon M (Part I) — Madhūcchiṣṭa-vidhāna to Māṃsa

This plate documents foundational iconographical terms under the initial letter **M**, detailing lost-wax casting metallurgy, sacred vessels, animal mounts, and aquatic chimeras:

#### Lexical Catalog & Analysis

* **Madhūcchiṣṭa-vidhāna (The Sacred Lost-Wax Casting Process):** The ancient foundry science codified in the *Kāśyapa Śilpa Śāstra* and *Mānasāra*. An exact model of the icon is sculpted in pure bee's wax blended with dammar resin (*Guggulu*), coated with multiple fine layers of alluvial clay from the Kāverī river, dried, heated to evacuate the molten wax (*Madhūcchiṣṭa*), and immediately filled with molten **Pañcaloha** alloy to produce an unblemished solid bronze.
* **Madhupātra (Vessel of Honey / Sweet Nectar):** A circular bowl filled with wild honey, held as a signature attribute by **Balarāma**, **Vāruṇī**, and pastoral divinities.
* **Mahāpariṣada (Therianthropic Retinue of Gaṇas):** The eccentric, devoted retinue of animal-faced, bird-headed, and pot-bellied dwarf attendants (**Gaṇas**) who accompany Lord **Śiva** and Lord **Skanda**.
* **Mahāpīṭha (The Great Consecrated Pedestal):** A multi-tiered architectural throne composed of successive moldings: plinth (*Upāna*), lotus cushion (*Padma*), torus (*Kumuda*), and crowning cornice (*Paṭṭikā*).
* **Mahārājalīlāsana (Posture of Regal Splendor):** An aristocratic seated pose wherein the deity reclines upon the throne with one knee bent vertically upward while the corresponding arm rests casually across the knee, embodying supreme royal sovereignty.
* **Mahiṣa (The Water Buffalo):** The powerful, dark bovine serving as the sacred mount (**Vāhana**) of **Yama** (the god of cosmic justice and death) and the theriomorphic form assumed by the titan **Mahiṣāsura**.
* **Makara (The Mythical Aquatic Monster):** The primordial aquatic chimera synthesized from the jaws of a crocodile, the trunk of an elephant, the tusks of a wild boar, the scaly body of a fish, and the flamboyant tail plumage of a peacock. Serves as the vehicle of Goddess **Gaṅgā** and the insignia on the love-god **Kāmadeva's** banner (*Makaradhvaja*).
* **Makarakuṇḍala (Makara-Shaped Earring):** An opulent earring sculpted in the form of a leaping makara disgorging gems from its jaws, canonically worn in the right ear of Lord **Śiva** and both ears of Lord **Viṣṇu**.
* **Makarāsana (The Makara Throne / Mount):** A throne supported by aquatic makara brackets, or the stance of **Gaṅgā** standing gracefully upon the back of a swimming makara.
* **Mālā (Sacred Garland / Rosary):** A continuous string of flowers, seeds, or gems adorning the neck and torso.
* **Māṃsa (Flesh / Sacrificial Offering):** Meat or flesh, presented in esoteric Śākta rites to wrathful deities who consume mortality.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_040",
        "title": "Dictionary of Iconography #40: Lexicon M (Part II) — Mandara to Mātuluṅga",
        "caption": "Canonical terms under M covering cosmic churning mountains, jewels, anklets, double drums, inkstands, and citron fruits.",
        "text": """### Dictionary of Iconography #40: Lexicon M (Part II) — Mandara to Mātuluṅga

This plate continues the lexical survey for the letter **M**, examining mythological churning mountains, precious gems, ritual percussion, scribal inkpots, and citrus attributes:

#### Lexical Catalog & Analysis

* **Mandara (The Cosmic Churning Rod):** The golden mythical mountain employed by the gods (*Devas*) and titans (*Asuras*) as the churning rod during the Churning of the Ocean (*Samudra Manthana*), sustained upon the carapace of Viṣṇu's **Kūrma** avatāra.
* **Maṇḍūka (The Frog):** The amphibious creature symbolizing the silent underworld, transformation, and subterranean moisture.
* **Maṇḍūkāsana (The Frog Posture):** A haṭha-yoga sitting posture wherein the knees are spread wide apart while the inner feet touch the earth, resembling a resting frog.
* **Maṇi (Sacred Wish-Fulfilling Gem / Cintāmaṇi):** A radiant luminous pearl or jewel possessing supernatural powers, radiating divine light and granting all spiritual desires.
* **Maṇikarṇikā (Jewelled Ear Stud / Sacred Cremation Ghāṭ):** An exquisite earring set with central rubies and radiating pearls; also the celebrated riverfront ghāṭ in Vārāṇasī where Lord Śiva whispers the liberating Tāraka mantra into the ears of the departed.
* **Maṇimālā (Necklace of Precious Jewels):** A multi-stranded collar strung with rubies, emeralds, and diamonds.
* **Mañjīra (Elliptical Ankle Ring):** An arched, hollow anklet containing loose brass or gold balls, resting directly over the instep of the foot, jingling softly during rhythmic movements.
* **Marakata (The Sacred Emerald):** The deep green beryl sacred to the planetary god **Budha** (Mercury); renowned in South Indian temple lore for monumental monolithic emerald Liṅgas (*Marakata-liṅgas*).
* **Mardala (Double-Headed Hand Drum / Tamil Mattalam):** The classical elongated barrel-drum beaten with the palms, essential for providing rhythmic accompaniment to temple dancers and ritual processions.
* **Masībhājana (Scribal Inkstand):** A small cylindrical jar containing black soot ink, carried alongside the stylus (**Lekhanī**) by **Brahmā**, **Agni**, and **Piṅgala Gaṇapati**.
* **Mastaka (Cranium / Divine Head):** The anatomical head and cranium, serving as the seat of transcendent consciousness and crowned by the mukuṭa.
* **Mātaṅga (The Noble Elephant):** The classical Sanskrit poetical term for the tusker, denoting its massive stride and majesty.
* **Mātaṅganakra (Elephant-Crocodile Hybrid):** A mythical monster combining the forequarters of a trumpeting elephant with the armored tail of a crocodile.
* **Mātuluṅga (The Sacred Citron / Pomegranate):** The yellow citrus fruit (*Citrus medica*) held in the lower hand of Lord **Gaṇeśa**, symbolizing the seed-filled universe (*Brahmāṇḍa*), fertility, and the containment of infinite cosmic energies.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_041",
        "title": "Dictionary of Iconography #41: Lexicon M (Part III) — Mayūra to Mudgara",
        "caption": "Canonical terms under M covering peacocks, hand gestures, waist girdles, rams, sweet modakas, deer, corpses, and heavy war mallets.",
        "text": """### Dictionary of Iconography #41: Lexicon M (Part III) — Mayūra to Mudgara

This plate examines foundational iconographical terms under the letter **M**, surveying avian vehicles, hand mudrās, offerings, animal mounts, and martial hammers:

#### Lexical Catalog & Analysis

* **Mayūra (The Sacred Peacock):** The magnificent avian mount (**Vāhana**) of Lord **Subrahmaṇya** (Muruga / Kārttikeya) and **Sarasvatī**. Symbolizes victory over serpentine ego (*Nāgas*), vibrant celestial plumage, and the transmutation of venom into spiritual radiance.
* **Mayūramudrā (The Peacock Hand Gesture):** A classical gesture wherein the tip of the ring finger touches the tip of the thumb while the middle finger bends slightly forward and the index and little fingers extend straight, mimicking the graceful head and crest of a peacock.
* **Mayūrapattra (Peacock Feather):** The radiant iridescent feather worn as a crest in the crown of **Bāla Kṛṣṇa** and **Skanda**.
* **Mayūrāsana (The Peacock Yogic Posture):** An advanced haṭha-yoga posture wherein the abdomen balances horizontally upon the elbows while the legs extend backward, resembling a peacock with folded wings.
* **Mekhalā (The Jewelled Hip Girdle):** A wide ornamental belt composed of multiple strands of pearls, gold links, and floral clasps hugging the hips of goddesses.
* **Meṣa (The Horned Ram / Goat):** The fierce, agile horned ram serving as the sacred mount (**Vāhana**) of **Agni** (fire god), **Kubera**, and the planetary god **Varuṇa**.
* **Modaka (Sweet Steamed Rice Ball):** The traditional dumpling prepared from rice flour filled with grated coconut and jaggery, held in the lower left hand or trunk of **Gaṇeśa**, symbolizing the supreme sweet reward of spiritual enlightenment (*Mahāsukha*).
* **Mṛdaṅga (Classical Concert Barrel Drum):** The ancient ceramic or wooden two-headed drum tuned with river clay paste, played by celestial musicians (**Gandharvas**) and sage **Nārada**.
* **Mṛga (The Spotted Antelope / Gazelle):** A young black buck or gazelle held leaping upon the tips of the upper left fingers of Lord **Śiva**. Symbolizes the swift, wandering nature of the human mind (*Manas*) restrained and tamed by divine consciousness.
* **Mṛgasiṃhāsana (The Deer-Lion Throne):** A royal pedestal carved with alternating friezes of gazelles and lions.
* **Mṛtaka / Mṛtakāsana (The Prostrate Corpse / Apasmāra):** A prostrate human body lying beneath the feet of wrathful deities. Preeminently depicted as the dwarf demon of cosmic forgetfulness (**Apasmāra-puruṣa** / **Muyalakan**) pinned under the right foot of **Śiva Naṭarāja**, or the inert corpse of Śiva upon which **Kālī** dances to signify that consciousness without energy is inert.
* **Mṛtyupāśa (The Inescapable Noose of Death):** The dark binding cord wielded by **Yamarāja** to extract the subtle life-breath (*Prāṇa*) from mortal beings at the termination of their karmic lifespan.
* **Mudgara (The Heavy Iron War-Hammer / Mallet):** A dense bludgeoning hammer made of solid iron or lead, wielded by guardians and fierce aspects of **Durgā** to crush armored foes.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_042",
        "title": "Dictionary of Iconography #42: Lexicon M (Part IV) — Muktāsana to Muṣṭimudrā",
        "caption": "Canonical terms under M covering yogic postures, bud gestures, flutes, crowns, wooden pestles, skull garlands, and fist mudrās.",
        "text": """### Dictionary of Iconography #42: Lexicon M (Part IV) — Muktāsana to Muṣṭimudrā

This plate completes the lexical survey for the letter **M**, detailing meditative seating, lotus-bud gestures, trans-sensory music, crowns, and warrior mudrās:

#### Lexical Catalog & Analysis

* **Muktāsana (The Posture of Liberation):** A seated meditative posture wherein the left heel is placed against the perineum and the right ankle rests comfortably over the left foot, keeping the spine straight and senses internalized.
* **Mukulamudrā (The Lotus-Bud Gesture):** A hand gesture in which the tips of all four fingers are brought together to touch the tip of the thumb, forming the pointed shape of an unopened flower bud or offering morsel.
* **Muralī (The Transverse Bamboo Flute / Veṇu):** The simple side-blown reed flute played by Lord **Kṛṣṇa** in the pastures of Vṛndāvana, producing divine acoustic melodies that awaken the sleeping soul to its eternal relationship with the Supreme.
* **Mūṣa / Mūṣaka (The Divine Mouse / Rodent Mount):** The faithful theriomorphic mount of **Gaṇeśa**, symbolizing the quiet mastery over insidious subterranean doubts and sensory appetites.
* **Mudrā (Sacred Seal / Symbolic Hand Gesture):** The expressive, communicative code formed by specific finger and hand postures, acting as a direct conduit of spiritual transmission.
* **Muktā (The Natural Ocean Pearl):** The precious gem harvested from oysters in the Gulf of Mannar, extensively utilized in South Indian bronzes for strings of necklaces (*Muktāhāra*) and pearl-fringed crowns.
* **Mukuṭa (Sacred Crown / Diadem):** The consecrated headdress worn by divinities and consecrated monarchs, classified into distinct typologies (*Kirīṭamukuṭa*, *Jaṭāmukuṭa*, *Karaṇḍamukuṭa*, *Keśamukuṭa*).
* **Musala (The Heavy Wooden Threshing Pestle):** A cylindrical wooden beam shod with an iron ring at the striking end, wielded as an agricultural weapon by **Balarāma** and the boar-headed goddess **Vārāhī**.
* **Muṇḍamālā (Garland of Severed Heads):** A long, terrifying necklace composed of fifty freshly severed human heads strung together, worn by Goddess **Kālī** and **Cāmuṇḍā**. Symbolizes the fifty letters of the Sanskrit alphabet (*Varṇamālā*) and the severance of mortal delusion.
* **Muṣṭimudrā (The Clenched Fist Gesture):** A powerful martial hand gesture wherein the four fingers are clenched tightly into the palm with the thumb wrapped firmly across their middle phalanges, employed in sculpture to grasp heavy shafts of spears, maces, and clubs.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_043",
        "title": "Dictionary of Iconography #43: Chronological Typology: Necklaces & Torques — Hāra & Mālā across Dynasties",
        "caption": "Evolutionary survey tracing throat collars (Kaṇṭhī), long pearl necklaces (Hāra), crescent torques, and dynastic metalwork.",
        "text": """### Dictionary of Iconography #43: Chronological Typology: Necklaces & Torques — Hāra & Mālā across Dynasties

Neck adornments in South Indian sacred bronzes are canonically grouped into two major classes: short, form-fitting throat torques (**Kaṇṭhī** / **Graiveyaka**) and long, cascading garlands (**Hāra** / **Niṣka**).

#### Section I: Stylistic Progression of Necklaces across Dynasties

| Dynastic Era | Dominant Necklace Styles | Characteristic Morphological Features |
| :--- | :--- | :--- |
| **Pallava** (c. 650–850 CE) | **Ekāvalī** & simple broad collars | A single, unornamented strand of large globular pearls or a flat gold ribbon sitting close to the neck. Fasteners are modest and without dangling pendants. |
| **Early Chola** (c. 850–1000 CE) | **Candrahāra** & multi-tiered torques | Exquisite balance and restraint. Concentric rows of fine seed pearls interspersed with faceted ruby beads; subtle central floral drop resting precisely at the suprasternal notch (*Hikkāsūtra*). |
| **Later Chola** (c. 1000–1279 CE) | **Śukahāra** & cascading gem festoons | Necklaces multiply in tiers down to the mid-torso. Intricate motifs including confronting parrots (**Śuka**) perched upon the collar terminals; cascading pearl fringes cover the clavicles. |
| **Vijayanagara** (c. 1336–1565 CE) | Heavy **Ratnahāra** & architectural torques | Dense, rigid bronze collars with deeply chased geometric settings; long beaded hāras extend all the way down to the waistband (*Kaṭisūtra*), ending in heavy square pendants. |

#### Section II: Distinctive Classical Necklace Typologies
* **Candrahāra (Crescent Necklace):** A semi-circular necklace composed of cascading golden swags mimicking the waxing crescent moon.
* **Śukahāra (Parrot Torque):** An ornate royal necklace featuring paired facing parakeets clasping a central emerald or ruby in their beaks.
* **Muktāvalī / Ekāvalī:** A single pristine strand of ocean pearls representing pure, unfragmented consciousness (*Śuddha-caitanya*).

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_044",
        "title": "Dictionary of Iconography #44: Lexicon N (Part I) — Nābhi to Naravāhana",
        "caption": "Canonical terms under the letter N covering the cosmic navel, serpent beings, snake jewelry, sacred swords, and the white bull mount.",
        "text": """### Dictionary of Iconography #44: Lexicon N (Part I) — Nābhi to Naravāhana

This plate documents foundational iconographical terms under the initial letter **N**, examining cosmic anatomy, ophidian iconography, swords of wisdom, and divine mounts:

#### Lexical Catalog & Analysis

* **Nābhi (The Cosmic Navel):** The deep central depression of the abdomen. In Vaiṣṇava cosmology, it represents the primordial womb (*Nābhipadma*) from which the cosmic golden lotus sprouts, bearing **Brahmā** to inaugurate universal creation.
* **Nāga (Semi-Divine Serpent Beings):** Mythical serpentine divinities possessing human upper torsos crowned by multi-headed cobra hoods (*Phaṇās*) and coiled serpent tails. Guardians of subterranean mineral wealth, fresh springs, and esoteric occult sciences.
* **Nāgakuṇḍala (Serpent-Coiled Earring):** An earring fashioned from a coiled cobra with expanded hood, worn by **Śiva**, **Bhairava**, and **Gaṇeśa**.
* **Nāgavalaya (Serpent Bangle / Armlet):** A bracelet or bicep band forged in the shape of a coiling snake, worn on the forearms of Śaiva deities.
* **Nāgayajñopavīta (Serpent Sacred Thread):** A living snake draped across the torso as a sacerdotal thread, celebrated in representations of **Gaṇeśa** and **Bhairava**.
* **Nāgamudrā (The Serpent-Hood Hand Gesture):** A hand gesture in which the fingers are cupped tightly together with the tips bent forward, mimicking the flaring hood of an aroused cobra.
* **Nāgapāśa (The Venomous Serpent Noose):** A lethal binding lasso fashioned from a venomous living serpent, brandished by **Varuṇa**, **Garuḍa**, and fierce Śākta goddesses.
* **Nagna (Transcendent Nudity / Digambara):** The sacred state of unclothed physical being displayed by **Śiva Bhikṣāṭana**, **Bhairava**, and **Kālī**, signifying that the Absolute is clothed solely by the infinite quarters of space (*Digambara*) and unbound by social illusions.
* **Namaskāra-mudrā (Gesture of Reverent Prostration):** A posture of supplication similar to *Añjali-mudrā*, but with the joined palms raised to touch the forehead (*Lalāṭa*), expressing utter humility before the Supreme.
* **Nandaka (The Sword of Viṣṇu):** The glorious double-edged celestial blade personified as the **Nandaka Āyudhapuruṣa**, embodying pure spiritual wisdom (*Vidyā*) that cuts through ignorance.
* **Nandī (The Sacred Bull / Nandikeśvara):** The pure white humped zebu bull serving as the supreme devotee, gatekeeper, and vehicle (**Vāhana**) of Lord **Śiva**. Symbolizes unswerving devotion, steadfast dharma, and virile spiritual strength.
* **Naranārī (The Androgyne / Ardhanārīśvara):** The composite form uniting the masculine right half of **Śiva** with the feminine left half of **Pārvatī**, demonstrating the inseparable unity of Consciousness (*Puruṣa*) and Creative Energy (*Prakṛti*).
* **Naravāhana (He whose Mount is a Human):** The canonical title of **Kubera**, the lord of wealth, who is transported upon a palanquin or chariot borne upon the shoulders of men (*Naras*).

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_045",
        "title": "Dictionary of Iconography #45: Lexicon N (Part II) — Nārikela to Nūpura",
        "caption": "Canonical terms under N covering coconuts, dramaturgy, eye mudrās, sleeping gestures, blue lotuses, necklaces, and anklets.",
        "text": """### Dictionary of Iconography #45: Lexicon N (Part II) — Nārikela to Nūpura

This plate completes the lexical survey for the letter **N**, surveying auspicious fruits, classical dance treatises, eye gestures, blue water-lilies, and jingling anklets:

#### Lexical Catalog & Analysis

* **Nārikela / Nālikera (The Sacred Coconut):** The fruit of the *Kalpavṛkṣa* (coconut palm), broken at the threshold of temple shrines. The hard fibrous outer husk represents the physical body, the inner shell represents ego (*Ahaṅkāra*), and the pure sweet water within symbolizes the unblemished soul (*Ātman*).
* **Nāṭyaśāstra (The Canonical Science of Dramaturgy):** The foundational treatise authored by sage Bharata Muni codifying classical Indian aesthetics, dance stances (*Cārīs*), emotional sentiments (*Rasas*), and the 108 cosmic dance postures (**Kāraṇas**) performed by Lord Śiva.
* **Nāṭyasthāna (Classical Dance Stance):** Any dynamic kinetic posture drawn from the dance canon, depicted in sculptures of **Śiva Naṭarāja**, **Kālī**, **Kṛṣṇa Kāliyamardana**, and dancing **Gaṇapati**.
* **Netramudrā (The Eye Gesture):** An esoteric liturgical hand gesture wherein the thumb and little finger are linked while the index, middle, and ring fingers extend upward in front of the eyes, used in invocation rites to open the third eye of the icon.
* **Nidrārahasta-mudrā (The Reclining Hand Gesture):** The specific disposition of the lower arm in reclining theophanies (such as **Anantaśayana Viṣṇu** / Raṅganātha), wherein the forearm rests horizontally along the serpentine coils supporting the crowned head.
* **Nīlotpala (The Blue Night Lotus / Water-Lily):** The slender, blue nocturnal water-lily (*Nymphaea stellata*) held in the hand of Goddess **Pārvatī**, **Śrī Devī**, and **Bhū Devī**, distinguishing them from icons holding the day lotus (*Padma*).
* **Niṣka (Golden Coin Necklace / Hāra):** A traditional necklace composed of minted gold coins strung along a cord, celebrated from Vedic literature through Chola epigraphy as an emblem of royal wealth.
* **Nūpura (The Resonant Anklet):** A circular hollow silver or bronze anklet filled with miniature loose bells or pellets, worn around the ankles by dancing divinities and consorts, emitting musical tones with every step.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch_5():
    print("Beginning curation of Batch 5 (Plates 37 to 45)...")
    
    # -------------------------------------------------------------------------
    # 1. PostgreSQL (Supabase)
    # -------------------------------------------------------------------------
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    for plate in BATCH_5_PLATES:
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
    for plate in BATCH_5_PLATES:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB] {plate['id']}: {plate['title']}")
    duck_conn.close()
    print("DuckDB updates committed successfully!")
    print("\n>>> Batch 5 (Plates 37 to 45) successfully curated and synchronized across all databases! <<<\n")

if __name__ == "__main__":
    curate_batch_5()
