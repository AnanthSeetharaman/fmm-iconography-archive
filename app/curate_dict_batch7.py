"""
Curate Batch 7 for Dictionary of Iconography (Plates 55 to 63).
Series: Series 2 (Dictionary of Iconography — Archival Reference Index, study_id: 's_dict_archival_index')
Plates: pl_dict_idx_055 to pl_dict_idx_063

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

BATCH_7_PLATES = [
    {
        "id": "pl_dict_idx_055",
        "title": "Dictionary of Iconography #55: Lexicon S (Part III) — Śikhī to Śṛṅga",
        "caption": "Canonical terms under S covering peacocks, lions, nimbuses, sixteen arms, jackals, the Śrīvatsa mark, and battle horns.",
        "text": """### Dictionary of Iconography #55: Lexicon S (Part III) — Śikhī to Śṛṅga

This plate documents foundational iconographical terms under the sibilant **Ś** and **S**, surveying royal leonine mounts, head nimbuses, sixteen-armed forms, and the mark of fortune:

#### Lexical Catalog & Analysis

* **Śikhī / Śikhin (The Crested Peacock / Agni):** The peacock bearing a royal feathered crown (*Śikhā*); also an ancient epithet of the fire god **Agni**, celebrating his rising crest of flames.
* **Siṃha (The Royal Lion):** The noble feline serving as the sacred mount (**Vāhana**) of Goddess **Durgā** and sovereign monarchs. Symbolizes fearless courage, royal dignity, and mastery over beasts.
* **Siṃhakuṇḍala (Lion-Head Earring):** An earring sculpted in the form of a roaring lion's head with jewel-encrusted eyes, worn by warrior divinities.
* **Siṃhamukha (The Lion-Mask / Kīrtimukha):** The apotropaic roaring lion face carved as the central buckle on waistbands or crowning the apex of temple arches (*Prabhāvalī*), warding off evil.
* **Siṃhāsana (The Lion Throne):** The paramount imperial throne supported by four sculpted lions at the corners, symbolizing supreme temporal and spiritual dominion.
* **Sīra (The Agricultural Plough / Hala):** The heavy curved beam shod with iron, carried by **Balarāma** as an emblem of cosmic fertility.
* **Śiraścakra (The Cranial Lotus Halo):** The circular or star-shaped bronze lotus wheel affixed behind the head of South Indian bronze statues, symbolizing the radiant aura of enlightenment.
* **Śirastraka (The Royal Turban):** An elaborate textile turban or headdress wrapped around the head, worn by attendants, celestial bards, and ancient Kuṣāṇa/Śuṅga aristocratic donors.
* **Ṣoḍaśabhuja (Sixteen-Armed Theophany):** The majestic sixteen-armed morphology displayed by supreme warrior manifestations, including **Ṣoḍaśabhuja Durgā** and **Sudarśana Cakra-Narasimha**, each arm brandishing a celestial weapon.
* **Śṛgāla (The Jackal):** The nocturnal canine inhabiting burning grounds, serving as the attendant and mount of Goddess **Cāmuṇḍā** and fierce cremation-ground aspects of **Kālī**.
* **Śrīvatsa (The Auspicious Mark of Fortune):** The celebrated mark of auspiciousness situated on the right chest of Lord **Viṣṇu**. Symbolizes the permanent indwelling presence of his eternal consort Goddess **Lakṣmī** (Śrī).
* **Śṛṅga (The Musical War-Horn):** A curved animal or bronze horn blown in battle to sound alarms or during temple rituals to announce the arrival of the deity.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_056",
        "title": "Dictionary of Iconography #56: Lexicon S (Part IV) — Stanabandha to Surabhimudrā",
        "caption": "Canonical terms under S covering breastbands, needle gestures, sacrificial ladles, sacred parrots, tridents, and wish-cows.",
        "text": """### Dictionary of Iconography #56: Lexicon S (Part IV) — Stanabandha to Surabhimudrā

This plate continues the lexical survey for the letter **S**, detailing feminine adornments, sacrificial ladles, parakeets, tridents, and bovine mudrās:

#### Lexical Catalog & Analysis

* **Stanabandha (The Sacred Breastband / Kucabandha):** A broad horizontal textile or jewelled band bound across the breasts of mature married devīs (**Lakṣmī**, **Bhūdevī**, **Pārvatī**), signifying auspicious domesticity.
* **Stanahāra (Breast-Garland):** A long necklace of pearls or gems cascading down between the breasts to rest upon the upper abdomen.
* **Sūcī / Sūcīmudrā (The Needle-Finger Gesture):** A dramatic hand gesture wherein the index finger is extended straight upward or downward like a sharp needle while the remaining fingers and thumb form a fist. Used to point toward specific attributes, admonish demonic foes, or indicate directional trajectories.
* **Sruk (The Large Sacrificial Ghee Ladle):** A large ceremonial wooden ladle carved with a square bowl and an elongated pouring spout, used by priests in Vedic *Yajñas* to pour clarified butter into the roaring fire.
* **Sruva (The Small Dipping Spoon):** A small, round-bowled wooden spoon used to scoop melted ghee from the vessel (*Ājyapātra*) to fill the larger *Sruk*.
* **Śuka (The Sacred Parakeet):** The emerald-green parakeet perched upon the hand, wrist, or floral rod of Goddess **Mīnākṣī** of Madurai, **Kāmākṣī**, and saint-poetess **Āṇḍāḷ**, reciting the sweet wisdom of the Vedas into the divine ear.
* **Śukatuṇḍa-mudrā (Parrot-Beak Hand Gesture):** A classical gesture wherein the index and ring fingers are bent inward while the thumb and middle finger touch, mimicking the curved hooked beak of a parrot.
* **Sukhāsana (Posture of Ease & Composure):** A peaceful seated posture wherein the deity sits cross-legged upon a throne with one leg folded flat while the other leg rests comfortably slightly lowered or dangling. Canonical to **Śiva Somāskanda** and domestic divine couples.
* **Śūla (The Sacred Trident / Triśūla):** The three-pronged spear wielded by Lord **Śiva** and Goddess **Durgā**, embodying mastery over the three cosmic powers (*Icchā*, *Jñāna*, *Kriyā*) and the three temporal dimensions (past, present, future).
* **Surabhi (The Celestial Wish-Cow / Kāmadhenu):** The celestial bovine of Indra's paradise possessing an inexhaustible udder, providing sacred milk for divine offerings.
* **Surabhimudrā (The Cow-Udder Hand Gesture):** An esoteric liturgical mudrā wherein the fingers of both hands are crossed and joined pairwise (little finger of right to ring finger of left, etc.) to mimic the four teats of a cow's udder, consecrated during pūjā to yield immortal nectar.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_057",
        "title": "Dictionary of Iconography #57: Lexicon S (Part V) — Śūrpa to Śyena",
        "caption": "Canonical terms under S covering winnowing baskets, elephant ears, royal charioteers, sacred dogs, svastika postures, and celestial hawks.",
        "text": """### Dictionary of Iconography #57: Lexicon S (Part V) — Śūrpa to Śyena

This plate concludes the extensive lexical inventory for the letter **S**, surveying agrarian winnowing implements, canine vehicles, auspicious cross-legged postures, and birds of prey:

#### Lexical Catalog & Analysis

* **Śūrpa (The Wicker Winnowing Basket):** A flat, spade-shaped tray woven from split bamboo, used by farmers to winnow harvested grain by throwing it into the wind, separating wheat from chaff.
* **Śūrpakarṇa (He with Winnowing-Basket Ears):** The profound philosophical epithet of Lord **Gaṇeśa**, celebrating his immense ears shaped like winnowing baskets (*Śūrpa*). Symbolizes the spiritual capacity of the wise disciple to retain the pure grain of spiritual truth while casting away the light chaff of worldly delusion.
* **Sūta (The Royal Charioteer & Bard):** The ancient courtly caste of noble charioteers who steered kings in battle and memorized genealogical epics and Purāṇas to recite during great sacrifices.
* **Śvan (The Sacred Dog):** The faithful canine serving as the canonical companion and mount (**Vāhana**) of Lord **Bhairava** (Śiva in his wandering ascetic aspect) and the four hounds accompanying **Dattātreya** representing the four Vedas.
* **Svastikāsana (The Auspicious Sitting Posture):** A traditional haṭha-yoga sitting posture wherein both feet are placed flat between the thigh and calf of the opposite legs, sitting erect with spine stabilized in an auspicious cross.
* **Śvāsa (Divine Vital Breath):** The vital respiration (*Prāṇa*) animating all living beings, regulated through prāṇāyāma in yogic discipline.
* **Śyena (The Celestial Hawk / Falcon):** The swift bird of prey celebrated in Vedic sacrificial texts (*Śyenaciti*—the altar built in the profile of a flying falcon), symbolizing swift soaring ascent into higher realms of consciousness.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_058",
        "title": "Dictionary of Iconography #58: Canonical Image Classification: Stationary Icons (Achala / Dhruvabera)",
        "caption": "Authoritative tripartite classification of stationary sanctum icons into Sthānaka (standing), Āsana (sitting), and Śayana (reclining).",
        "text": """### Dictionary of Iconography #58: Canonical Image Classification: Stationary Icons (Achala / Dhruvabera)

In South Indian temple architecture and Āgama treatises, the primary stationary stone icons (**Dhruvaberas** / **Mūlavigrahas**) permanently installed within the sanctum sanctorum (*Garbhagṛha*) are classified according to three fundamental bodily postures (**Sthānas**).

#### Section I: The Tripartite Postural Matrix of Dhruvaberas

| Postural Class | Sanskrit Nomenclature | Canonical Examples | Symbolic Cosmic Function |
| :--- | :--- | :--- | :--- |
| **Standing** | **Sthānaka-mūrti** | **Viṣṇu Veṅkaṭeśvara**, **Śiva Liṅgodbhava**, **Sūrya** | Sovereign alertness; cosmic vigilance; active governance of cosmic law (*Dharma*). |
| **Seated** | **Āsana-mūrti** | **Śiva Somāskanda**, **Yoganarasimha**, **Dakṣiṇāmūrti** | Meditative serenity; sovereign repose (*Sukha*); revelation of sacred gnosis. |
| **Reclining** | **Śayana-mūrti** | **Viṣṇu Raṅganātha** (Anantaśayana), **Padmanābhasvāmī** | Cosmic involution (*Yoganidrā*); gestation of universes between dissolution and creation. |

#### Section II: Four Functional Dispositional Sub-Varieties
Each of the three postures above is further subdivided across four functional spiritual modes:
1. **Yoga-mūrti:** Intended for ascetics and yogis seeking spiritual liberation (*Mokṣa*); depicted in solitude without elaborate ornaments, installed away from bustling towns.
2. **Bhoga-mūrti:** Intended for householders desiring material prosperity, health, and family longevity; flanked by loving consorts (**Śrī** and **Bhū**), surrounded by celestial attendants.
3. **Vīra-mūrti:** Intended for monarchs and military commanders seeking victory, courage, and dominion; depicted brandishing multiple weapons in heroic stances.
4. **Ābhicārika-mūrti:** Consecrated in remote wildernesses, border fortresses, or dark caves to subjugate enemy armies, dispel pestilence, and neutralize demonic sorcery.

Source: Vimānārcanākalpa of Marīci; Kāśyapa Śilpa Śāstra, Paṭala 2; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_059",
        "title": "Dictionary of Iconography #59: Lexicon T (Part I) — Ṭaṅka to Tripādaka",
        "caption": "Canonical terms under T covering stone chisels, threatening gestures, proportional canons (Tālamāna), and triple flexures.",
        "text": """### Dictionary of Iconography #59: Lexicon T (Part I) — Ṭaṅka to Tripādaka

This plate documents foundational iconographical terms under the consonants **Ṭ** and **T**, detailing sculptural chisels, admonitory mudrās, proportional canons, and dynamic body flexures:

#### Lexical Catalog & Analysis

* **Ṭaṅka (The Stone-Mason's Chisel / Small Axe):** A pointed steel chisel or small hatchet mounted upon a short shaft. Carried in the upper hand of Lord **Śiva**, symbolizing the cutting away of karmic encrustations and the shaping of pure consciousness.
* **Tarjanīmudrā (The Admonitory Threatening Gesture):** A fearsome hand gesture wherein the hand forms a fist with the index finger extended and pointing menacingly upward or forward. Employed by wrathful guardian deities (**Dvārapālakas**) and goddesses to warn demonic entities against desecrating sacred space.
* **Tāla (The Canonical Modular Unit):** The fundamental unit of iconometric proportion, defined as the distance between the hairline (*Keśānta*) and chin tip (*Cibuka*), equal to 12 *aṅgulas*.
* **Tālamāna (The Canonical Science of Proportions):** The mathematical system codified in Shilpa Shastra governing divine sculptural ratios, classified into five major canons: *Uttama-daśatāla* (124 aṅgulas for supreme gods), *Madhyama-daśatāla* (120 aṅgulas for goddesses), *Adhama-daśatāla* (116 aṅgulas for minor gods), *Navatāla* (108 aṅgulas for mortal kings), and *Pañcatāla* (60 aṅgulas for dwarfs and Gaṇas).
* **Tāṭaṅka (Heavy Circular Ear Spool):** A massive, circular gold or lead ear ornament inserted through the distended earlobe of goddesses, famously celebrated in the *Śrī Lalitā Sahasranāma* (*Tāṭaṅka-yugala-bhūṣitā*).
* **Tilaka (Auspicious Forehead Mark):** A vertical or circular mark inscribed upon the brow using sandalwood paste, vermilion (*Kuṅkuma*), or sacred ashes.
* **Tiryakpuṇḍra (The Three Horizontal Ash Stripes / Tripuṇḍra):** The sacred Śaiva mark drawn horizontally across the forehead with consecrated cow-dung ashes (**Vibhūti**), symbolizing the burning away of the three impurities (*Āṇava*, *Kārma*, *Māyā*).
* **Tomara (The Heavy Iron Lance / Javelin):** A formidable thrusting spear or iron club wielded by warrior divinities.
* **Tribhaṅga (The Triple-Bend Posture):** The most lyrical, celebrated body flexion in Indian sculpture. The body curves in three complementary directions: head tilts to one side, torso sways to the opposite side, and hips shift back toward the original side, creating an exquisite S-curve of dynamic grace.
* **Tridaṇḍa (The Triple Ascetic Staff):** A staff composed of three bamboo rods bound together with a sacred cord, carried by renunciates of the Viśiṣṭādvaita Vaiṣṇava tradition, symbolizing mastery over thought, word, and deed.
* **Trilocana / Trinetra / Trinayana (The Three-Eyed One):** The universal epithet of Lord **Śiva**, whose three eyes represent the Sun (right eye), the Moon (left eye), and Cosmic Fire (vertical third frontal eye).
* **Trimukha (The Three-Faced One):** A theophany displaying three visible countenances, representing the cosmic triad (**Trimūrti**: Brahmā, Viṣṇu, Śiva).
* **Tripādaka (The Three-Footed Ascetic):** An epithet applied to the emaciated Śaiva sage **Bhṛṅgi**, blessed by Śiva with a third skeletal leg to support his ecstatic dancing when his flesh and blood were withdrawn by Pārvatī.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_060",
        "title": "Dictionary of Iconography #60: Lexicon T (Part II) — Triphalā to Turaga",
        "caption": "Canonical terms under T covering three fruits, tridents, beauty folds, quivers, flutes, pot-bellies, and divine steeds.",
        "text": """### Dictionary of Iconography #60: Lexicon T (Part II) — Triphalā to Turaga

This plate completes the lexical catalog for the letter **T**, examining medicinal triads, tridents, waist folds, arrow quivers, and swift celestial mounts:

#### Lexical Catalog & Analysis

* **Triphalā (The Three Medicinal Fruits):** The classical Āyurvedic restorative triad comprising Harītakī (*Terminalia chebula*), Bibhītakī (*Terminalia bellirica*), and Āmalakī (*Phyllanthus emblica*), offered to divine healers.
* **Triśūla (The Cosmic Trident):** The three-pronged celestial staff of Lord **Śiva** and Goddess **Durgā**, cutting through temporal ignorance and upholding universal balance.
* **Trivalī (The Three Folds of Beauty):** Three subtle, undulating horizontal folds or creases of flesh depicted across the abdomen or neck of feminine icons and robust youths, venerated in classical Indian poetics as a supreme mark of physical beauty and auspiciousness.
* **Tṛṇa (Bundle of Sacred Kuśa Grass):** A sheaf of wild sacrificial grass used to seat priests and deities during domestic fire sacrifices (*Homa*).
* **Tūṇa (The Archer's Quiver):** A cylindrical leather case slung across the right shoulder of archer deities (**Rāma**, **Kāma**, **Durgā**), packed with swift feathered arrows.
* **Tūṇava (The Ancient Reed Flute):** An archaic Vedic wind instrument carved from reed or wood, played during agrarian rites.
* **Tuṇḍa / Tuṇḍaka (Elephant Trunk / Bird Beak):** The sinuous trunk of Lord **Gaṇeśa**, curved either to the left (*Iḍampuri*) or right (*Valampuri*), clasping a modaka sweet.
* **Tuṇḍila (The Pot-Bellied Form):** The rotund, swollen belly characteristic of **Gaṇeśa**, **Kubera**, and **Yakṣas**, symbolizing prosperity, material fullness, and digestive containment of the cosmos.
* **Turaga (The Swift Equine Mount / Horse):** The noble steed embodying the solar flight of day, swiftness of thought, and royal cavalry majesty.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_061",
        "title": "Dictionary of Iconography #61: Chronological Typology: Śrīvatsa Symbol Evolution across Dynasties",
        "caption": "Evolutionary survey tracing the Śrīvatsa mark on Viṣṇu's chest from aniconic S-curves to anthropomorphic seated goddesses.",
        "text": """### Dictionary of Iconography #61: Chronological Typology: Śrīvatsa Symbol Evolution across Dynasties

The **Śrīvatsa** (literally 'Babe of Fortune' or 'Beloved of Śrī') inscribed upon the right breast of Lord **Viṣṇu** provides art historians with one of the most remarkable stylistic transformations in Indian religious iconography.

#### Section I: Dynastic Evolution of the Śrīvatsa Symbol

| Dynastic Era | Chronological Period | Morphological Treatment on Viṣṇu's Chest |
| :--- | :--- | :--- |
| **Kushan & Gupta** | c. 2nd – 6th Century CE | Purely aniconic, linear symbol resembling a vertical cruciform splay, an endless knot (*Śrīvatsa*), or a stylized flowering vertical tree with curling lateral arms. |
| **Pallava** | c. 7th – 9th Century CE | A sunken triangular cavity or shallow raised triangle on the right breast, sometimes filled with a vertical leaf-stalk; highly abstract. |
| **Early Chola** | c. 10th Century CE | The symbol undergoes dramatic anthropomorphism: within an inverted triangular or bell-shaped frame, a tiny four-armed or two-armed seated figure of Goddess **Lakṣmī** appears. |
| **Later Chola** | c. 11th – 13th Century CE | The seated Goddess figure expands in scale, crowned with a distinct *Karaṇḍamukuṭa*, seated in *Padmāsana* holding lotuses, fully identifiable as **Śrī Devī**. |
| **Vijayanagara** | c. 14th – 16th Century CE | Formalized into a sharp, rigid triangular plaque set with gemstone borders, retaining the miniature seated goddess inside a deep architectural niche. |

#### Section II: Theological Significance
In Śrīvaiṣṇava theology (*Śrī Vacana Bhūṣaṇa*), the permanent indwelling presence of Lakṣmī as the *Śrīvatsa* ensures that Lord Viṣṇu can never unleash unmitigated wrath upon errant souls, as Goddess Śrī continuously acts as the compassionate mediatrix (*Puruṣakāra*) pleading for their salvation.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao, Vol. I; Sivaramamurti, C., *The Śrīvatsa Symbol*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_062",
        "title": "Dictionary of Iconography #62: Lexicon U (Part I) — Uccaiḥśravas to Ūrdhva",
        "caption": "Canonical terms under U covering celestial steeds, stomach bands, sacred fig trees, wrathful theophanies, owls, and chest bands.",
        "text": """### Dictionary of Iconography #62: Lexicon U (Part I) — Uccaiḥśravas to Ūrdhva

This plate documents foundational iconographical terms under the initial vowels **U** and **Ū**, surveying celestial horses, stomach bands, wrathful dispositions, and sacred fig trees:

#### Lexical Catalog & Analysis

* **Uccaiḥśravas (The Celestial Stallion):** The dazzling seven-headed pure white horse that emerged from the churning of the Milk Ocean, claimed by **Indra** as his celestial steed. Symbolizes the irresistible dawn of solar rays and royal speed.
* **Udarabandha (The Sacred Stomach Band):** A broad horizontal cloth or gold belt worn around the upper abdomen directly above the navel, worn by **Viṣṇu**, **Gaṇeśa**, and royal youthful princes to contain the abdomen.
* **Udumbara (The Sacred Cluster-Fig Tree):** The sacred fig (*Ficus racemosa*) celebrated in the *Atharvaveda* and sacred to Lord **Dattātreya**; its wood is prescribed for carving royal coronation thrones (*Siṃhāsanas*) and sacred amulets.
* **Udvāhita (The Shifted Pelvis Dance Stance):** A dynamic dance movement wherein one side of the pelvis is lifted higher than the other while the torso flexes, creating kinetic tension in dancing deities.
* **Ugra (Wrathful & Fierce Disposition):** The terrifying, wrathful emotional mood (*Raudra-rasa*) displayed by deities during the destruction of cosmic evil, characterized by glaring round eyes (*Vṛttākṣa*), protruding fangs, and brandished weapons.
* **Ugramūrti (Fierce Manifestations):** The collective class of wrathful theophanies including **Narasiṃha**, **Vīrabhadra**, **Bhairava**, and **Mahiṣāsuramardinī**.
* **Ulūka (The Sacred Owl):** The nocturnal raptor serving as the vehicle (**Vāhana**) of Goddess **Lakṣmī** in Bengal traditions (symbolizing the hidden wealth of the night) and the bird sacred to the shadow planet **Rāhu**.
* **Upacāra (The Liturgical Offerings):** The sixteen canonical devotional offerings (*Ṣoḍaśopacāra*) presented to an enthroned deity during temple pūjā: invocation (*Āvāhana*), throne (*Āsana*), water for feet (*Pādya*), water for hands (*Arghya*), sipping water (*Ācamana*), bath (*Snāna*), vestments (*Vastra*), sacred thread (*Upavīta*), sandalwood (*Gandha*), flowers (*Puṣpa*), incense (*Dhūpa*), light (*Dīpa*), food offering (*Naivedya*), betel (*Tāmbūla*), circumambulation (*Pradakṣiṇa*), and dismissal (*Visarjana*).
* **Upavīta (The Sacerdotal Thread / Yajñopavīta):** The consecrated triple-cord worn over the left shoulder.
* **Uraḥ-sūtra (The Chest Ribbon):** A slender gold chain or cloth strap crossing the breastbone horizontally, seen in sculptures of **Śiva Naṭarāja**.
* **Ūrdhva (Vertical Standing Drum):** A tall, single-headed cylindrical wooden drum standing vertically on the plinth, struck with sticks during battle dances.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_063",
        "title": "Dictionary of Iconography #63: Lexicon U (Part II) — Urumālā to Utsavabera",
        "caption": "Canonical terms under U covering thigh festoons, flaming dreadlocks, cranial protuberances, forehead marks, and festival bronzes.",
        "text": """### Dictionary of Iconography #63: Lexicon U (Part II) — Urumālā to Utsavabera

This plate concludes the lexical inventory for the vowels **U** and **Ū**, detailing thigh festoons, erect hair coiffures, sectarian forehead marks, and processional icons:

#### Lexical Catalog & Analysis

* **Urumālā (Thigh Festoons / Beaded Swags):** Cascading loops of pearls, ribbon streamers, and golden chains descending symmetrically from the waistband (**Kaṭisūtra**) to drape over the upper and mid-thighs.
* **Urusaṃsthitamudrā (Hand Resting on Thigh):** An iconographical resting pose wherein the hand drops naturally to rest its palm flat against the upper thigh (*Ūru*).
* **Ūrdhvakeśa (Hair Flaming Upward):** An apotropaic hairstyle wherein the hair strands stand stiffly erect, crackling like leaping flames around the head, characteristic of **Bhairava**, **Agni**, and fierce **Durgā**.
* **Uṣṇīṣa (The Cranial Vertex Protuberance / Royal Headdress):** The natural fleshy protuberance at the crown of the head in Buddhist iconography signifying transcendent enlightenment; in Hindu Shilpa treatises, the royal folded turban crowning monarchs and sages.
* **Ūrdhvapuṇḍra (Vertical Vaiṣṇava Sectarian Mark):** The sacred mark inscribed upon the forehead of Vaiṣṇava deities and devotees. Composed of two white vertical lines of refined white clay (*Thirumaṇ*) symbolizing the divine feet of Viṣṇu, enclosing a central red or yellow vertical line (*Śrīcūrṇam*) representing Goddess Lakṣmī.
* **Uṣṭra (The Desert Camel):** The humped desert quadruped serving as the sacred mount (**Vāhana**) of the planetary deity **Śukra** (Venus) and certain folk guardian divinities.
* **Utkaṭāsana (The Squatting Ascetic Stance):** A rigorous sitting posture wherein the deity squats on the balls of the feet with heels lifted and knees spread apart, maintaining vertical balance.
* **Utkuṭikāsana (The Bound-Knee Yogic Posture):** A seated meditative posture wherein one or both knees are bent vertically upward and held securely against the torso by a woven band (**Yogapaṭṭa**). Canonical to **Śiva Dakṣiṇāmūrti**, **Ayyappan** (Śāstā), and **Yoganarasimha**.
* **Utpala (The Night-Blooming Blue Water-Lily):** The slender nocturnal blossom held in the hands of devīs and river goddesses.
* **Utsavabera (The Consecrated Processional Bronze):** The exquisitely cast **Pañcaloha** bronze deity that leaves the quiet sanctuary to be carried in palanquins and chariots through the public temple streets during festivals (*Utsavas*), making the divine presence accessible to all beings.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch_7():
    print("Beginning curation of Batch 7 (Plates 55 to 63)...")
    
    # -------------------------------------------------------------------------
    # 1. PostgreSQL (Supabase)
    # -------------------------------------------------------------------------
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    for plate in BATCH_7_PLATES:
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
    for plate in BATCH_7_PLATES:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB] {plate['id']}: {plate['title']}")
    duck_conn.close()
    print("DuckDB updates committed successfully!")
    print("\n>>> Batch 7 (Plates 55 to 63) successfully curated and synchronized across all databases! <<<\n")

if __name__ == "__main__":
    curate_batch_7()
