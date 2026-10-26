"""
Curate Batch 4 for Dictionary of Iconography (Plates 28 to 36).
Series: Series 2 (Dictionary of Iconography — Archival Reference Index, study_id: 's_dict_archival_index')
Plates: pl_dict_idx_028 to pl_dict_idx_036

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

BATCH_4_PLATES = [
    {
        "id": "pl_dict_idx_028",
        "title": "Dictionary of Iconography #28: Master Facial Iconometry & Sensory Axes",
        "caption": "The canonical geometry of facial proportions, sensory planes (Mukhapaṭṭa), eye levels, and nasal projections.",
        "text": """### Dictionary of Iconography #28: Master Facial Iconometry & Sensory Axes

In the classical canon of *Mukhapramāṇa* (facial iconometry), the divine visage is divided into three perfectly equal modular sections of 4 *aṅgulas* each, establishing supreme serenity (*Śānta-rasa*) and geometric perfection.

#### Section I: The Classical Tripartite Facial Division (*Tri-bhāga*)

| Facial Zone | Anatomical Horizon | Canonical Height | Key Sculptural Features |
| :--- | :--- | :--- | :--- |
| **Forehead (*Lalāṭa*)** | Hairline (*Keśānta*) to Eyebrows (*Bhrū*) | 4 *Aṅgulas* | Gentle convex curvature; third eye (*Jñānanetra*) inscribed vertically at median. |
| **Nose & Cheeks (*Nāsā*)** | Eyebrows (*Bhrū*) to Base of Columella (*Nāsāgra*) | 4 *Aṅgulas* | Sesame-flower contour (*Tilapuṣpa*); straight bridge; nostrils like cowrie shells. |
| **Lips & Chin (*Cibuka*)** | Nostril Base to Apex of Chin (*Hanu*) | 4 *Aṅgulas* | Lips resembling bimba fruit (*Bimbādhara*); chin cleft subtly defined with auspicious crease. |

#### Section II: Sensory Axes & Eye Profiles (*Netra-lakṣaṇa*)
* **Pupillary Axis (*Akṣisūtra*):** Transverses the exact centers of both pupils, set 1 *aṅgula* below the eyebrow line.
* **Canthal Clearance:** The distance between the inner eye corners (*Antaḥ-kanīnikā*) is exactly 2 *aṅgulas* (the width of the nose bridge).
* **Four Canonical Eye Contours:**
  1. **Cāpākāra (Bow-Shaped):** Serene eyes resembling an archer's bow, canonical to ascetic and meditative divinities (**Śiva**, **Yoganarasimha**).
  2. **Matsyodara (Fish-Belly):** Elliptical eyes resembling the curving belly of a fish, characteristic of compassionate goddesses (**Kāmākṣī**, **Mīnākṣī**).
  3. **Utpalapatra (Lotus-Petal):** Expansive, graceful almond eyes denoting royal nobility and sovereign calm (**Viṣṇu**, **Rāma**).
  4. **Padmagarbha (Lotus-Heart):** Wide, wide-open eyes conveying supreme cosmic transcendence or fierce apotropaic vigilance.

Source: Kāśyapa Śilpa Śāstra, Paṭala 7; Mānasāra, Chap. 65; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_029",
        "title": "Dictionary of Iconography #29: Lexicon K (Part I) — Kadalī to Kāmadhenu",
        "caption": "Canonical terms under K covering plantains, pleated dhotis, tortoises, crows, time personified, pitchers, and celestial wish-cows.",
        "text": """### Dictionary of Iconography #29: Lexicon K (Part I) — Kadalī to Kāmadhenu

This plate documents foundational iconographical terms under the initial letter **K**, exploring botanical offerings, aquatic lore, temporal cycles, and sacred animals:

#### Lexical Catalog & Analysis

* **Kadalī (The Plantain / Banana):** The sacred banana fruit held in the lower right or left hand of **Gaṇeśa**, symbolizing agrarian abundance, sweetness of devotion, and vegetative fecundity.
* **Kaccha (The Pleated Dhoti Fold):** The classical method of tucking and pleating the lower garment (*Antarīya*), gathering the fabric in front and drawing the central pleated fold between the thighs to secure it at the rear waistband (*Pṛṣṭha-kaṭisūtra*).
* **Kacchapa (The Sacred Tortoise / Kūrma):** The amphibious chelonian revered as the foundation of the cosmos and the second avatāra of Lord Viṣṇu, symbolizing the supreme withdrawal of the senses into the inner Self.
* **Kacchapeśvara (Lord of the Tortoise):** A renowned theophany of Lord **Śiva** venerated in Kāñcīpuram, where Viṣṇu in his Kūrma form worshipped Śiva to obtain cosmic endurance during the churning of the ocean.
* **Kāka (The Crow):** The black avian vehicle (**Vāhana**) of the planetary deity **Śani** (Saturn) and the fierce protective goddess **Dhūmāvatī**, symbolic of austerity, misfortune turned into detachment, and ancestral realms (*Pitṛs*).
* **Kāla (Cosmic Time & Death):** The personification of inexorable cosmic time and dissolution (*Saṃhāra*), often equated with **Yamarāja** or the destructive temporal aspect of **Śiva Mahākāla**.
* **Kalaśa (Sacred Pitcher / Temple Spire Finial):** A globular metallic or terracotta vase filled with consecrated water, mango leaves, and a coconut. In architecture, the gilded brass finial crowning the summit of the temple vimāna or gopuram.
* **Kalhāra (White Water-Lily):** The nocturnal blossom opening to the rays of the moon, held by consorts and river deities.
* **Kairava (White Lotus):** The fragrant white day-lotus, symbolizing immaculate purity and unblemished consciousness.
* **Kāliya (The Multi-Hooded Aquatic Serpent):** The venomous serpent king who fouled the Yamunā river, subdued by the child-god **Kṛṣṇa** dancing upon his flaring hoods (*Kāṅya-mardana*).
* **Kalpa (The Cosmic Aeon):** An immense cosmic epoch comprising 4.32 billion human solar years, representing a single daytime of the cosmic creator **Brahmā**.
* **Kāmadhenu (The Celestial Wish-Cow):** The miraculous celestial bovine that emerged from the churning ocean, capable of instantly granting all righteous material and spiritual desires.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_030",
        "title": "Dictionary of Iconography #30: Lexicon K (Part II) — Kambugrīva to Kapālin",
        "caption": "Canonical terms under K covering conch necks, lotuses, girdles, water pots, skeletons, skull-cups, and skull-garlands.",
        "text": """### Dictionary of Iconography #30: Lexicon K (Part II) — Kambugrīva to Kapālin

This plate continues the lexical inventory for the letter **K**, detailing anatomical marks of beauty, botanical emblems, ascetic armor, and Tantric skeletal insignias:

#### Lexical Catalog & Analysis

* **Kambugrīva (Conch-Shell Neck):** The aesthetic ideal in classical sculpture wherein the divine neck features three horizontal folds or rings resembling the ridges of a sacred conch shell, denoting sovereign majesty and musical resonance.
* **Kamala (The Sacred Lotus / Padma):** The paramount floral symbol of Indian art, rooted in subterranean mud yet blossoming untainted on the water surface, embodying immaculate spiritual manifestation, purity, and beauty.
* **Kamalākṣamālā (Lotus-Seed Rosary):** A rosary strung from fifty-four or one hundred and eight dried black lotus seeds, wielded by solar and creative divinities during meditation.
* **Kamalanayana (Lotus-Eyed):** The canonical literary and sculptural epithet of Lord **Viṣṇu**, whose gaze resembles the elongated, blooming petals of the red lotus (*Raktotpala*).
* **Kamalāsana (The Lotus Seat / Padmāsana):** The circular or elliptical pedestal composed of carved upward (*Ūrdhva-padma*) and downward (*Adhaḥ-padma*) lotus petals upon which divinities sit or stand.
* **Kāñcīdāma (Bell-Studded Hip Girdle):** An opulent feminine belt made of interlocking golden loops to which rows of miniature tinkling bells are suspended, sounding melodies at every step.
* **Kañcuka (Protective Cuirass / Tailored Coat):** A fitted cloth or metallic armor protecting the torso, worn by temple sentinels, door guardians, and northern solar deities.
* **Kamaṇḍalu (Ascetic Water-Vessel):** A ritual water-jug equipped with a slender spout and an overhead arched carrying handle, fashioned from a dried gourd, wood, or bronze. Carried by **Brahmā**, **Śiva**, and wandering ascetics.
* **Kaṇiśa (Ear of Ripe Paddy):** A sheaf of golden rice grain held in the lower hand of **Gaṇeśa**, celebrating agricultural abundance and nourishment.
* **Kaṅkāla (The Skeletal Form):** A raw skeleton or emaciated skeletal theophany (e.g., **Cāmuṇḍā**, **Bhairava**, or sage **Bhṛṅgi**) symbolizing the transience of physical flesh and the eternal nature of pure consciousness.
* **Kaṅkāladaṇḍa (Skeletal Staff):** A long staff or mace surmounted by the ribcage or skull of a slain demon, carried by Lord **Śiva Kaṅkālamūrti**.
* **Kaṅkaṇa / Valaya (Wrist Bangle):** A circular metallic or ivory bracelet worn around the wrists by deities of both genders.
* **Kaṇṭhī (Torque / Short Collar):** A tight-fitting necklace of gold, pearls, or gems sitting directly against the throat.
* **Kapāla (Human Cranial Skull-Cup):** The upper hemisphere of a human skull used as an alms bowl, libation vessel, or drinking cup by wrathful and ascetic deities (**Bhairava**, **Cāmuṇḍā**, **Kālī**). Symbolizes the destruction of human ego and the transcendence of duality.
* **Kapālamālā (Garland of Skulls):** A macabre necklace composed of severed heads or cranial bones strung together, worn across the torso by wrathful Tantric divinities.
* **Kapālin (The Skull-Bearer):** An ancient Vedic and Āgamic title of Lord **Śiva**, commemorating his penance of wandering the earth carrying the fifth severed head of **Brahmā** until reaching the sacred soil of Vārāṇasī.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_031",
        "title": "Dictionary of Iconography #31: Lexicon K (Part III) — Kaparda to Kaṭakamudrā",
        "caption": "Canonical terms under K covering shell coiffures, dance gestures, basket crowns, cymbals, earrings, and the flower-holding mudrā.",
        "text": """### Dictionary of Iconography #31: Lexicon K (Part III) — Kaparda to Kaṭakamudrā

This plate documents essential terms under the letter **K**, focusing on ascetic coiffures, classical hand mudrās, crowns, cymbals, and floral attributes:

#### Lexical Catalog & Analysis

* **Kaparda (Spiral Shell Coiffure):** An ascetic hairstyle wherein matted locks are coiled tightly upward in the shape of a cowrie shell or spiraling snail shell, celebrated in the Ṛgveda as an attribute of **Rudra** and **Pūṣan**.
* **Kapittha (The Wood-Apple):** The hard, round fruit of the elephant-apple tree (*Feronia elephantum*), an auspicious offering highly sacred to Lord **Gaṇeśa**.
* **Kapitthamudrā (Wood-Apple Hand Gesture):** A classical hand gesture wherein the thumb presses over the tip of the bent index finger while the remaining three fingers are curled inward against the palm, used in dance and sculpture to hold long attributes or sacred scepters.
* **Karaka (Consecrated Lustral Pot):** A spouted water pot adorned with mango sprigs and sacred thread, used for ceremonial purification during temple consecrations.
* **Karaṇahasta (Classical Kinetic Dance Pose):** A theatrical dance gesture wherein the hand is extended horizontally from the torso, index and little fingers stretched out while the thumb presses the middle and ring fingers flat against the palm.
* **Karaṇḍamukuṭa (Tiered Basket Crown):** A small conical or cylindrical crown resembling an inverted basket or stacked bowls (*Karaṇḍa*). Canonically worn by female consorts (**Pārvatī**, **Lakṣmī**, **Bhūdevī**), youthful gods (**Skanda**, **Gaṇapati**), and minor celestial attendants.
* **Karatāla / Tāla (Brass Cymbals):** Handheld metal cymbals struck together to maintain rhythmic meters (*Tāla*) during ecstatic temple chanting and dance worship.
* **Karṇapūra (Floral Ear Stud):** An ear ornament shaped like an open blossom placed directly into the pierced earlobe.
* **Karṇikā (Round Seed-Pod Earring):** An earring modeled upon the circular pericarp of a lotus flower (*Padma-karṇikā*).
* **Kaśā (The Leather Whip):** A horse whip held by equestrian guardian deities (**Aiyaṉār**) and royal charioteers, symbolizing control over worldly drives.
* **Kāśyapamudrā (Tortoise-Shell Mudrā):** An intricate liturgical hand gesture with fingers intertwined to evoke the protective shell of the cosmic tortoise.
* **Kaṭakamudrā / Kaṭakāmukha (The Flower-Holding Clasp):** The most widespread hand gesture in South Indian bronzes. The tips of the thumb and middle/index fingers are joined to form an open ring, while the ring and little fingers bend gracefully, creating an opening specifically designed to receive a freshly plucked lotus, lily, or ritual flower.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_032",
        "title": "Dictionary of Iconography #32: Lexicon K (Part IV) — Kaṭibandha to Khaḍga",
        "caption": "Canonical terms under K covering waistbands, hip-resting gestures, divine maces, ascetic loincloths, hair arrangements, and swords.",
        "text": """### Dictionary of Iconography #32: Lexicon K (Part IV) — Kaṭibandha to Khaḍga

This plate examines foundational iconographical terms under the letter **K**, detailing posture resting stances, celestial armaments, armor, hairstyles, and swords:

#### Lexical Catalog & Analysis

* **Kaṭibandha / Kaṭisūtra (Waistband / Belt):** The decorative textile or metallic sash securing the lower garment around the waist, fitted with lion-head clasps and festoon loops.
* **Kaṭihasta (Arm Resting on Hip):** A relaxed bodily posture wherein the arm drops gracefully from the shoulder with the wrist bent and the palm resting lightly against the hip or pelvic crest.
* **Kaṭyavalambita-mudrā (Posture of Royal Ease):** A sculptural stance expressing sovereignty and composure, wherein the left arm hangs down straight or gently bent, resting firmly against the loin or outer hip (*Kati*).
* **Kaumodakī (The Mace of Viṣṇu):** The celebrated personified club (**Āyudhapuruṣa**) of Lord Viṣṇu, embodying the primordial intellect (*Buddhi-tattva*) capable of shattering demonic illusion.
* **Kaupīna (The Ascetic Loincloth):** A narrow strip of coarse cloth suspended between the legs by a thin waist cord, the quintessential garb of strict celibate ascetics, monks, and **Śiva Bhikṣāṭana**.
* **Kavaca (Sacred Body Armor):** A metallic breastplate or protective mantle shielding the chest and back, worn by warrior divinities and temple processional icons.
* **Keśa / Kesara (Mane / Hair Locks):** The luxuriant radiant locks of hair adorning divine countenances, or the fierce lion-mane of **Narasiṃha**.
* **Keśava (He with Radiant Hair):** The supreme primordial name of Lord **Viṣṇu**, celebrating his long, luminous tresses and supreme sovereignty.
* **Keśabandha (The Classic Feminine Hair Knot):** An elegant feminine coiffure wherein the hair is combed smoothly backward from the forehead and bound into a rounded chignon or coiled bun at the crown.
* **Keśamukuṭa (The Hair-Crown):** A hairstyle wherein natural hair locks are intricately twisted, braided, and stacked into a towering crown-like structure without metallic framework.
* **Keyūra (The Upper Armlet):** A circular jewelled band worn around the bicep, adorned with floral palmettes and makara terminals.
* **Khaḍga (The Sacred Sword):** The double-edged thrusting blade, symbolizing pure discriminating intellect (*Prajñā*), spiritual valor, and the severing of ignorance (*Avidyā*). Held by **Durgā**, **Kālī**, and warrior regents.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_033",
        "title": "Dictionary of Iconography #33: Lexicon K (Part V) — Khaṭvāṅga to Kṛttivāsa",
        "caption": "Canonical terms under K covering skull-staffs, shields, conical crowns, sacred deer pelts, antelope sacred threads, and tiger hides.",
        "text": """### Dictionary of Iconography #33: Lexicon K (Part V) — Khaṭvāṅga to Kṛttivāsa

This plate documents essential terms under the letter **K**, focusing on ascetic Tantric implements, shields, regal crowns, and ritual animal hides:

#### Lexical Catalog & Analysis

* **Khaṭvāṅga (The Skull-Surmounted Bone Staff):** A terrifying ascetical staff or mace fashioned from a human femur or long arm-bone surmounted by a grinning skull, or a wooden bedpost wrapped in bone plates. Carried by **Śiva**, **Bhairava**, and **Kālī** as an emblem of ultimate mastery over mortality.
* **Kheṭa / Kheṭaka (The Defensive Shield):** A circular, oval, or rectangular battle shield forged of steel, hardened leather, or wicker, paired with the sword (**Khaḍga**) to protect cosmic Dharma.
* **Kiṅkiṇī (Tiny Jingling Bells):** Miniature hollow bronze bells enclosing loose pebbles or metal pellets, strung upon girdles, armlets, and anklets to produce rhythmic musical chimes.
* **Kirīṭa / Kirīṭamukuṭa (The Imperial Conical Crown):** A towering, cylindrical crown tapering upward slightly to an ornate pointed finial, embellished with tiers of precious gems and central floral bosses. Exclusively reserved for Lord **Viṣṇu** and supreme cosmic sovereigns (*Cakravartins*).
* **Kodaṇḍa (The Bow of Śrī Rāma):** The glorious longbow wielded by Lord Rāma during his earthly avatāra, celebrated for its unwavering accuracy and embodiment of righteous duty.
* **Kokāmukhā (Wolf-Faced Goddess):** An archaic therianthropic goddess possessing the head of a wolf and the body of a maiden, member of the retinue of **Durgā**.
* **Kośa (The Pouch / Receptacle):** A leather purse, sheath, or gem bag, carried by **Kubera** as a mongoose purse spitting gems (*Nakulī-kośa*).
* **Kṛpāṇa (Sacrificial Dagger / Scimitar):** A curved short sword or heavy sacrificial knife used in esoteric rituals to sever demonic bonds.
* **Kṛṣṇājina (Skin of the Black Antelope):** The sacred pelt of the black buck (*Antilope cervicapra*), celebrated in the Vedas as the garment of brahmacārins and ascetics.
* **Kṛṣṇājinayajñopavīta (Antelope-Skin Sacred Thread):** A sacerdotal cord fashioned from a twisted cord of black buck skin, draped across the chest of youthful ascetic deities like **Vāmana** and **Dakṣiṇāmūrti**.
* **Kṛtti (Animal Pelt / Tiger Skin):** The raw skin of a ferocious predator (tiger, elephant, or lion) flayed and worn around the loins by **Śiva**.
* **Kṛttivāsa (Clothed in Animal Skins):** The classical Purāṇic epithet of Lord **Śiva**, who wears the flayed tiger pelt (*Vyāghracarma*) as his sovereign ascetic attire.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_034",
        "title": "Dictionary of Iconography #34: Lexicon K (Part VI) — Kuliśa to Kuṭhāra",
        "caption": "Canonical terms under K covering thunderbolts, breastbands, roosters, fire altars, earrings, tortoises, and axes.",
        "text": """### Dictionary of Iconography #34: Lexicon K (Part VI) — Kuliśa to Kuṭhāra

This plate completes the lexical survey for the letter **K**, detailing primordial thunderbolts, sacred water pots, avian mounts, chelonian gestures, and axes:

#### Lexical Catalog & Analysis

* **Kuliśa (The Thunderbolt / Vajra):** The double-ended cosmic weapon forged from the diamond-hard bones of sage Dadhīci, brandished by **Indra** and **Skanda**.
* **Kumbha (The Sacred Pot / Water Pitcher):** A rounded earthen or metallic vessel symbolizing maternal fullness, primordial water, and the cosmic womb.
* **Kucabandha (The Sacred Breastband):** A broad horizontal cloth or jewelled band bound tightly across the breasts of mature married goddesses (**Lakṣmī**, **Bhūdevī**, **Pārvatī**). In South Indian bronzes, the presence of the *Kucabandha* definitively identifies **Lakṣmī** when paired with Viṣṇu.
* **Kukkuṭa (The Sacred Rooster):** The spirited wild cock carried upon the battle banner (**Kukkuṭa-dhvaja**) or held in the left hand of Lord **Subrahmaṇya** (Muruga) and the folk guardian **Aiyaṉār**. Symbolizes the radiant dawn dispelling nocturnal darkness.
* **Kukkuṭāsana (The Rooster Posture):** An advanced haṭha-yoga balance posture wherein the hands are threaded through the crossed knees of *Padmāsana* to plant palms on the earth, lifting the entire body suspended in air.
* **Kuṇḍa (The Fire Altar Receptacle):** The consecrated pit or vessel wherein sacrificial fires (*Homa*) are maintained.
* **Kuṇḍala (The Sacred Earring):** The circular or ornamental ear jewel inserted through the stretched lobes of Indian statues.
* **Kuṇḍikā (Ascetic Spouted Bowl):** A small bowl-shaped pitcher similar to the *Kamaṇḍalu*, carried by celibate forest hermits.
* **Kūrma (The Primordial Tortoise):** The second incarnation of Lord Viṣṇu who sustained the churning Mount Mandara upon his diamond back.
* **Kūrmamudrā (Tortoise Hand Gesture):** A mudrā wherein the hands are cupped together with thumbs and little fingers extended, forming the domed shell of a tortoise, used to offer flowers during pūjā.
* **Kūrmāsana (The Tortoise Seat):** A consecrated low wooden or stone stool carved in the profile of a crouching tortoise.
* **Kūrpara (The Elbow Joint):** A primary iconometrical reference joint used to measure forearm clearance and lateral sūtra alignments.
* **Kuśa (Sacred Darbha Grass):** The sacred pointed grass (*Desmostachya bipinnata*) used in Vedic yajñas to purify ceremonial precincts.
* **Kuṭhāra (The Hatchet / Small Axe):** A short-handled battle-axe wielded by forest hunters, forest deities, and martial manifestations of Śiva.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_035",
        "title": "Dictionary of Iconography #35: Chronological Typology: Flora, Fauna & Musical Implements",
        "caption": "Evolutionary survey tracing parrots, flutes, hourglass drums, bells, antelopes, and mirrors across South Indian bronzes.",
        "text": """### Dictionary of Iconography #35: Chronological Typology: Flora, Fauna & Musical Implements

Beyond martial weapons, the representation of handheld flora, fauna, and musical instruments provides nuanced chronological criteria for dating South Indian sculptures.

#### Section I: Comparative Chronological Matrix of Animal & Musical Attributes

| Attribute | Textual Association | Pallava & Early Chola Treatment | Later Chola & Vijayanagara Treatment |
| :--- | :--- | :--- | :--- |
| **Śuka (Parrot)** | Held by **Mīnākṣī**, **Āṇḍāḷ**, **Kāmākṣī** | Perched naturally on the wrist or finger; smooth plumage, alert realistic head. | Highly stylized, tail feathers curl into elaborate decorative scrolls; perched atop an ornate metallic floral rod. |
| **Veṇu / Muralī (Flute)** | Transverse reed played by **Kṛṣṇa** | Simple slender bamboo cylinder held lightly between fingertips without elaborate keying. | Ornate metallic flute with flared trumpet ends and hanging silk tassels at both extremities. |
| **Ḍamaru (Hand-Drum)** | Rhythm drum of **Śiva Naṭarāja** | Compact hourglass body; snake entwined around waist is natural; sound cords clearly modeled. | Heavily flaring ends; sound cords replaced by rigid cast bronze ribbing; elaborate ribbon streamers flutter from waist. |
| **Mṛga (Antelope / Gazelle)** | Held leaping on fingertips of **Śiva** | Naturalistic two-toed deer leaping horizontally away from fingers; ears perked alertly. | Highly stylized miniature animal rearing vertically on hind legs; body stiffens into heraldic pose. |
| **Darpaṇa (Mirror)** | Metallic mirror of **Pārvatī** | Round polished face on plain slender handle; resembles functional bronze mirror. | Ornate circular frame encircled by projecting jewel beads and surmounted by a flaming kīrtimukha crest. |

#### Section II: Iconological Significance of Musical Attributes
Musical instruments in the hands of deities (*Ḍamaru* of Śiva, *Veṇu* of Kṛṣṇa, *Vīṇā* of Sarasvatī) signify that the cosmos is sustained through harmonic acoustic vibrations (*Nāda-brahman*), linking divine ritual with cosmic order.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_036",
        "title": "Dictionary of Iconography #36: Lexicon L (Part I) — Laguḍa to Lekhanī",
        "caption": "Canonical terms under L covering clubs, characteristics, royal ease postures, leaf earrings, large bellies, ploughs, and styluses.",
        "text": """### Dictionary of Iconography #36: Lexicon L (Part I) — Laguḍa to Lekhanī

This plate documents foundational iconographical terms under the initial letter **L**, surveying martial clubs, bodily marks of divinity, royal postures, and writing styluses:

#### Lexical Catalog & Analysis

* **Laguḍa (The Heavy Wooden Club / Gadā):** A solid bludgeon carved from hardwood or shod with iron rings, carried by door guardians, cowherd guardians, and fierce warriors.
* **Lakṣaṇa (Auspicious Mark / Canonical Characteristic):** The prescriptive physical marks, proportions, and attributes specified in *Śilpa Śāstras* that identify a divine image and guarantee its ritual efficacy.
* **Lalitāsana (Posture of Royal Ease / Sukhavihāra):** A seated posture of serene nobility and relaxation. The deity sits upon a high pedestal with one leg folded flat along the throne surface while the other leg dangles gracefully downward to rest upon a lotus footstool (*Padmapīṭha*). Characteristic of **Śiva Somāskanda**, **Viṣṇu**, and enthroned devīs.
* **Lambaka (Cascading Pendant):** A tear-shaped or floral gold pendant suspended from the center of a necklace or girdle, hanging gracefully between the breasts or thighs.
* **Lambapatra (Long-Leaf Earring):** An elongated palm-leaf scroll earring inserted into the stretched left earlobe of Lord **Śiva**, contrasting with the makara earring in his right ear to express his androgyne integration of male and female principles.
* **Lambodara (Large-Bellied One):** The beloved epithet of Lord **Gaṇeśa**, celebrating his immense rotund belly (*Mahodara*) which symbolically contains within itself all the cosmic eggs of creation (*Brahmāṇḍas*).
* **Lāṅgala (The Agricultural Plough):** The iron-tipped ploughshare wielded by **Balarāma**, embodying cosmic cultivation.
* **Lāṅgalin (The Plough-Wielder):** A celebrated title of **Balarāma**, elder brother of Kṛṣṇa.
* **Lāṅgulamudrā (Tail Gesture / Fruit Mudrā):** A classical hand posture wherein the palm is cupped, middle finger curled inward, while the ring finger extends outward, used to indicate holding small round berries, fruit, or the tip of an animal's tail.
* **Lāsya (The Lyrical Dance of Grace):** The gentle, lyrical, romantic feminine dance mode personified by Goddess **Pārvatī**, presented as the serene cosmic counterpart to the fierce masculine dance (**Tāṇḍava**) of Lord Śiva.
* **Lekhanī (The Iron Stylus / Reed Pen):** A pointed writing instrument carved from iron or reed, held in the hand of **Gaṇeśa** (as scribe of the *Mahābhārata*), **Brahmā**, and **Citragupta** (the cosmic record-keeper of karmic deeds).

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch_4():
    print("Beginning curation of Batch 4 (Plates 28 to 36)...")
    
    # -------------------------------------------------------------------------
    # 1. PostgreSQL (Supabase)
    # -------------------------------------------------------------------------
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    for plate in BATCH_4_PLATES:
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
    for plate in BATCH_4_PLATES:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB] {plate['id']}: {plate['title']}")
    duck_conn.close()
    print("DuckDB updates committed successfully!")
    print("\n>>> Batch 4 (Plates 28 to 36) successfully curated and synchronized across all databases! <<<\n")

if __name__ == "__main__":
    curate_batch_4()
