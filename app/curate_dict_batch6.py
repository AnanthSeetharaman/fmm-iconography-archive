"""
Curate Batch 6 for Dictionary of Iconography (Plates 46 to 54).
Series: Series 2 (Dictionary of Iconography — Archival Reference Index, study_id: 's_dict_archival_index')
Plates: pl_dict_idx_046 to pl_dict_idx_054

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

BATCH_6_PLATES = [
    {
        "id": "pl_dict_idx_046",
        "title": "Dictionary of Iconography #46: Chronological Typology: Weapons & Ritual Implements Overview",
        "caption": "Synoptic morphological survey classifying hand-held weapons, hafting methods, blades, and ritual attributes across dynasties.",
        "text": """### Dictionary of Iconography #46: Chronological Typology: Weapons & Ritual Implements Overview

The artistic rendering of divine weaponry (**Āyudhas**) and ritual accoutrements embodies a profound dialogue between functional martial engineering and symbolic religious transcendence.

#### Section I: Taxonomic Classification of Sacred Implements

| Functional Category | Sanskrit Class | Canonical Implements | Primary Symbolic Significance |
| :--- | :--- | :--- | :--- |
| **Piercing & Thrusting** | **Viddha-śastra** | **Śūla** (Trident), **Śakti** (Javelin), **Bāṇa** (Arrow), **Tomara** (Lance) | Piercing concentration; penetrating cosmic ignorance; diamond will. |
| **Cutting & Severing** | **Chidra-śastra** | **Paraśu** (Battle-axe), **Khaḍga** (Sword), **Ṭaṅka** (Chisel), **Churikā** (Dagger) | Severing karmic bonds; cutting illusion (*Māyā*); sharp spiritual discernment. |
| **Bludgeoning & Striking** | **Ghanatara-śastra** | **Gadā** (Mace), **Mudgara** (Hammer), **Musala** (Pestle), **Vajra** (Thunderbolt) | Shattering demonic arrogance; unyielding cosmic justice; irresistible power. |
| **Entangling & Subduing** | **Bandhana-yantra** | **Pāśa** (Noose), **Aṅkuśa** (Goad), **Nāgapāśa** (Serpent lasso) | Subjugating unruly passions; reining in sensory drives; divine containment. |
| **Acoustic & Invocation** | **Nādātmaka** | **Ḍamaru** (Hourglass drum), **Śaṅkha** (Conch), **Ghaṇṭā** (Bell), **Veṇu** (Flute) | Primordial vibration (*Nāda-brahman*); cosmic breath; spiritual awakening. |

#### Section II: Chronological Hallmarks of Weapon Fabrication
* **Pallava Era (c. 650–850 CE):** Weapons are thick, heavy, functional, and held naturally within the full grasp of the fingers.
* **Early Chola Era (c. 850–1000 CE):** Weapons balance lightly between the tips of the index and middle fingers (*Kartarīmukha-mudrā*); delicate ribbon streamers flutter symmetrically from blade sockets.
* **Vijayanagara Era (c. 1336–1565 CE):** Weapons sprout flamboyant lateral fire-prongs (*Jvālās*), sharp metallic flukes, and rigid cast tassels, becoming high-relief architectural emblems.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_047",
        "title": "Dictionary of Iconography #47: Lexicon O & P (Part I) — Oṣadhi to Pādukā",
        "caption": "Canonical terms under O and P covering medicinal herbs, footstools, crossed-leg dance stances, lotuses, and sacred sandals.",
        "text": """### Dictionary of Iconography #47: Lexicon O & P (Part I) — Oṣadhi to Pādukā

This plate documents foundational iconographical terms under the vowels **O** and the consonant **P**, surveying botanical medicine, footstools, dance stances, lotuses, and sacred footprints:

#### Lexical Catalog & Analysis

* **Oṣadhi (Healing Medicinal Herbs):** Life-restoring botanicals, celebrated in the *Ṛgveda* and the *Rāmāyaṇa* (notably the *Sañjīvanī* herb retrieved from Mount Droṇa by **Hanumān** to revive Lakṣmaṇa).
* **Oṣadhipātra (Medicinal Herb Vessel):** A consecrated bronze or ceramic bowl containing healing herbs and restorative elixirs, held in the hand of the celestial twin physicians **Aśvins** and the divine surgeon **Dhanvantari**.
* **Pādapīṭha (Low Footstool / Pedestal Cushion):** A rectangular, oval, or lotus-shaped low bronze stool positioned directly beneath an enthroned deity, providing a resting plinth for the dangling foot in *Lalitāsana*.
* **Pādasara (Anklet Chain / Foot Jewelry):** A slender golden or silver chain worn loosely over the instep of the foot, connecting the ankle ring to the toe rings (*Aṅguṣṭhaka*).
* **Pādarakṣā (Protective Wooden Sandals):** Elevated wooden or metal clogs fitted with an upright toe-peg, worn by ascetic sages, hermits, and wandering mendicants to preserve ritual purity.
* **Pādasvastika (Crossed-Leg Dance Stance):** A dynamic standing stance drawn from classical dance (*Cārī*) wherein one leg is crossed over the shin of the other, with the ball of the crossed foot resting delicately on the plinth. Characteristic of **Kṛṣṇa Veṇugopāla** playing the flute and **Śiva Vṛṣabhavāhanamūrti** leaning against his bull.
* **Padma (The Sacred Lotus / Kamala):** The preeminent botanical symbol of spiritual emergence and cosmic unblemished beauty, rising through terrestrial waters to blossom in solar light.
* **Padmapīṭha / Padmāsana (Lotus Pedestal / Seated Posture):** A circular or oval pedestal composed of outward-radiating lotus petals (*Ūrdhva-padma* and *Adhaḥ-padma*); also the classic cross-legged yogic posture with soles turned upward upon the thighs.
* **Padmapatra (Lotus-Leaf Earring):** An ear ornament shaped like an unfurled lotus petal, worn in the pierced earlobe.
* **Pādukā (Sacred Wooden Clogs / Divine Footprints):** The consecrated sandals of the preceptor (*Guru*) or deity, revered as the ultimate conduit of grace and refuge (*Śaraṇāgati*), famously enshrined by **Bharata** upon the throne of Ayodhyā.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_048",
        "title": "Dictionary of Iconography #48: Lexicon P (Part II) — Pāṇapatra to Pātra",
        "caption": "Canonical terms under P covering libation cups, battle-axes, five-metal alloy science (Pañcaloha), binding nooses, and flag mudrās.",
        "text": """### Dictionary of Iconography #48: Lexicon P (Part II) — Pāṇapatra to Pātra

This plate examines foundational terms under the letter **P**, focusing on sacrificial cups, battle-axes, metallurgy, five-faced theophanies, and binding cords:

#### Lexical Catalog & Analysis

* **Pāṇapatra (Sacrificial Drinking Cup):** A shallow metallic or stone vessel used for imbibing soma, madhu, or consecrated wine, held by **Balarāma**, **Kubera**, and **Kūṣmāṇḍā**.
* **Paṇava (Small Rhythmic Drum / Cymbal):** An ancient percussion instrument mentioned in the epics, played during royal processions and martial encampments.
* **Paraśu (The Sacred Battle-Axe):** A crescent-shaped iron or bronze axe mounted upon a slender staff. The signature weapon of Lord **Śiva** and his sixth avatāra **Paraśurāma**, symbolizing the severance of mortal attachments and the clearing of spiritual forests.
* **Pariṣada (Therianthropic Gaṇa Retinue):** The celestial company of dwarf, animal-faced, and mythical attendants surrounding **Śiva** on Mount Kailāsa.
* **Pañcaloha (The Five-Metal Sacred Alloy):** The canonical alloy prescribed in *Śilpa Śāstras* for casting temple bronzes. Composed fundamentally of five sacred elements: Copper (*Tāmra* ~80%), Brass/Zinc (*Pittalā* ~15%), Lead/Iron (*Tīkṣṇa* ~5%), with micro-additions of Gold (*Svarṇa*) and Silver (*Rajatā*) during royal consecration. Symbolizes the harmonious synthesis of the five cosmic elements (*Pañcamahābhūtas*).
* **Pañcamukha / Pañcānana (Five-Faced Theophany):** The quintuple-headed manifestation displayed by **Śiva Sadāśiva** (representing the five cosmic faces: Īśāna, Tatpuruṣa, Aghora, Vāmadeva, Sadyojāta) and **Pañcamukha Hanumān** (combining monkey, lion, eagle, boar, and horse countenances).
* **Pāśa (The Sacred Binding Noose):** A looped cord or serpent lasso held by **Gaṇeśa**, **Yama**, **Varuṇa**, and **Devī**, symbolizing the power to ensnare and bind demonic arrogance, ignorance, and errant desires.
* **Paśu (The Bound Soul / Living Creature):** In Śaiva Siddhānta philosophy, the individual embodied soul held in bondage (*Pāśa*) by the cosmic master (**Pati**), awaiting divine liberation.
* **Patākamudrā (The Flag Hand Gesture):** A classical gesture wherein all fingers are held straight and closely joined together with the thumb bent against the side of the palm, held horizontally or upright to indicate flags, banners, open expanses, and benedictions.
* **Pātra (Sacred Receptacle / Alms Vessel):** The generic term for any bowl, vessel, cup, or begging bowl deployed in sacred rituals or ascetic life.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_049",
        "title": "Dictionary of Iconography #49: Lexicon P (Part III) — Patrakuṇḍala to Pustaka",
        "caption": "Canonical terms under P covering leaf earrings, radiant halos, wish-vessels, the cosmic spirit, flower mudrās, and palm-leaf manuscripts.",
        "text": """### Dictionary of Iconography #49: Lexicon P (Part III) — Patrakuṇḍala to Pustaka

This plate completes the lexical survey for the letter **P**, examining ear ornaments, aureoles of divine light, cosmic fullness vases, and sacred manuscripts:

#### Lexical Catalog & Analysis

* **Patrakuṇḍala (Palm-Leaf Scroll Earring):** An ear ornament fashioned from a strip of dried palm leaf rolled into a tight spiral cylinder or simulated in chased sheet gold, worn predominantly in the left earlobe of feminine deities and **Ardhanārīśvara**.
* **Phala (Fruit / Karmic Harvest):** The ripe fruit offered at temple altars, embodying the mature fruition of spiritual actions (*Karma-phala*) dedicated to the Supreme.
* **Pīṭha (Consecrated Pedestal / Altar):** The structural base upon which an icon is installed, providing geometric stability and grounding cosmic currents.
* **Prabhāmaṇḍala / Prabhāvalī (Radiant Aureole of Glory):** The expansive oval or circular bronze arch framing sacred images, sprouting stylized flame clusters along its perimeter and crowned by a protective lion-mask (**Kīrtimukha**).
* **Prasādamudrā (Gesture of Divine Favor):** An alternate name for the boon-granting gesture (**Varadamudrā**), emphasizing the descending influx of divine grace (*Prasāda*).
* **Pūrṇakalaśa (Vase of Abundance):** A ceremonial water jar overflowing with lush lotus blossoms, creepers, and mango leaves, symbolizing cosmic fullness, agrarian wealth, and hospitable welcome.
* **Pūrṇakumbha (Overflowing Water Pot):** The sacred vessel filled to the brim with pure spring water and topped with a coconut and betel leaves, presented during temple honors.
* **Puruṣa (The Cosmic Primordial Spirit):** The eternal, conscious masculine principle of cosmic creation, celebrated in the *Puruṣa Sūkta* as the universal organism from whose limbs the cosmos manifested.
* **Puṣpa (Sacred Blossom / Flower):** Fresh blossoms offered during liturgical worship (*Pūjā*), embodying olfactory beauty, devotion, and transience.
* **Puṣpamudrā (Flower-Offering Hand Gesture):** A gesture wherein both hands are cupped together upward with fingers slightly opened like a blooming flower, used by priests and devotees to scatter blossoms at the divine feet.
* **Pustaka (Sacred Palm-Leaf Manuscript):** A rectangular bundle of incised palm leaves (*Tālapattra*) bound with cord between wooden cover boards. Held in the hand of **Brahmā**, **Sarasvatī**, and **Dakṣiṇāmūrti** as an emblem of revealed Vedic literature and esoteric philosophical knowledge.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_050",
        "title": "Dictionary of Iconography #50: Chronological Typology: Ear Ornaments — The Classical Kuṇḍalas",
        "caption": "Comparative typology detailing the seven canonical ear ornaments (Kuṇḍalas) and their stylistic evolution across South Indian dynasties.",
        "text": """### Dictionary of Iconography #50: Chronological Typology: Ear Ornaments — The Classical Kuṇḍalas

In South Indian sculpture, ear adornments (**Kuṇḍalas**) inserted into long, stretched earlobes (*Karṇa-patra*) serve as primary indicators of divine status, gender synthesis, and sectarian affiliation.

#### Section I: The Seven Canonical Kuṇḍala Typologies

| Kuṇḍala Typology | Structural Form | Divine Associations & Theological Meaning |
| :--- | :--- | :--- |
| **1. Makarakuṇḍala** | Leaping aquatic monster (*Makara*) with curling tail disgorging pearls. | Worn in both ears of **Viṣṇu**; worn exclusively in the masculine right ear of **Śiva**. Symbolizes mastery over oceanic cosmic depths. |
| **2. Śaṅkhapatrakuṇḍala** | Polished disc cut from the transverse section of a sacred conch shell. | Worn by youthful divinities (**Bāla Kṛṣṇa**, **Skanda**) and benevolent sages; conveys pristine purity. |
| **3. Patrakuṇḍala** | Tightly rolled cylinder of palm leaf or sheet gold with chased scrollwork. | Worn in the ears of devīs (**Pārvatī**, **Lakṣmī**) and the feminine left ear of **Śiva** / **Ardhanārīśvara**. |
| **4. Ratnakuṇḍala** | Circular or teardrop hoop encrusted with rubies, diamonds, and pearls. | Sovereign ornament of royal divinities and celestial kings (**Indra**, **Viṣṇu**). |
| **5. Karṇikā** | Flat circular disc modeled on the seed-pod of a blooming lotus flower. | Worn by consorts and aristocratic donor figures. |
| **6. Sarpatuṇḍa / Sarpakuṇḍala** | Living coiled snake with flaring cobra hood protruding forward. | Characteristic of fierce ascetic divinities (**Bhairava**, **Cāmuṇḍā**, **Vīrabhadra**). |
| **7. Pretakuṇḍala / Mṛtakuṇḍala** | Ear ornament featuring a suspended miniature human corpse or skull. | Exclusively worn in the left ear of the terrifying cremation-ground goddess **Cāmuṇḍā**. |

#### Section II: Dynastic Hallmarks
* **Pallava Era:** Massive, heavy *Patrakuṇḍalas* that distend the earlobe down to touch the collarbones; simple, unadorned surfaces.
* **Early Chola Era:** Refined, lightweight *Makarakuṇḍalas* with finely articulated scales; earrings swing clear of the shoulders.
* **Later Chola & Vijayanagara Eras:** Cascading clusters of dangling pearl fringes (*Muktā-gucchā*) attached to the lower rim of the kuṇḍala, resting upon the shoulders.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_051",
        "title": "Dictionary of Iconography #51: Lexicon R — Rājāsana to Rūpa",
        "caption": "Canonical terms under the letter R covering royal thrones, talismans, demons, aesthetic rasas, chariots, gems, and iconic forms.",
        "text": """### Dictionary of Iconography #51: Lexicon R — Rājāsana to Rūpa

This plate documents foundational iconographical terms under the initial letter **R**, surveying imperial thrones, demonic antagonists, aesthetic theory, and sacred gems:

#### Lexical Catalog & Analysis

* **Rājāsana (The Imperial Sovereign Throne):** A magnificent consecrated throne adorned with carved lions, elephants, and makara brackets, reserved for supreme cosmic rulers and royal manifestations.
* **Rakṣā (Protective Talisman / Amulet Thread):** A consecrated cord dyed with turmeric or tied with protective amulets, bound around the wrist of deities during consecration rituals (*Rakṣā-bandhana*).
* **Rākṣasa (Demonic Nocturnal Being):** A class of powerful, shape-shifting demonic titans inhabiting subterranean or nocturnal realms, characterized by fangs, wild flaming hair, and insatiable appetites.
* **Rākṣasamuṇḍa (Severed Demonic Head):** The bleeding head of a slain demon titan held by the hair in the lower left hand of Goddess **Kālī** and **Durgā**, symbolizing the annihilation of mortal egoism.
* **Rasa (Aesthetic Essence / Emotional Sentiment):** The nine transcendental aesthetic sentiments codified in the *Nāṭyaśāstra* (*Navarasas*): *Śṛṅgāra* (love), *Hāsya* (mirth), *Karuṇā* (compassion), *Raudra* (fury), *Vīra* (heroism), *Bhayānaka* (terror), *Bībhatsa* (disgust), *Adbhuta* (wonder), and *Śānta* (serene peace).
* **Ratha (The Cosmic Temple Chariot):** A monumental wooden chariot carved with hundreds of sacred reliefs, drawn through temple streets during annual chariot festivals (*Rathotsava*).
* **Ratna (Precious Gemstone):** The nine celestial gemstones (*Navaratnas*) used to encrust crowns and weapons, harmonizing planetary energies.
* **Ratnakuṇḍala (Gem-Encrusted Earring):** An opulent earring set with rubies, diamonds, and emeralds, adorning royal theophanies.
* **Ratnamekhalā (Jewelled Waist Girdle):** A multi-stranded girdle set with alternating cabochon rubies and emeralds.
* **Ratnamukuṭa (Gem-Studded Crown):** An imperial crown encrusted with precious stones worn by sovereign deities.
* **Ratnapaṭṭa (Gem-Studded Headband):** A decorative gold fillet tied around the forehead above the hairline to secure the base of the crown.
* **Ṛṣabha (The Sacred Bull / Nandī):** The noble humped zebu bull, embodiment of virility, righteous Dharma, and unwavering devotion.
* **Rudrākṣa (Eye of Rudra / Sacred Berries):** The dried corrugated seeds of the *Elaeocarpus ganitrus* tree, worn as rosaries and necklaces by Śaiva devotees and ascetics.
* **Rūpa (The Manifest Iconic Form):** The visible, sculpted, or painted physical morphology through which the formless Absolute (*Arūpa*) reveals itself to human contemplation.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_052",
        "title": "Dictionary of Iconography #52: Chronological Typology: Gadā (Mace) Evolution across Dynasties",
        "caption": "Evolutionary survey tracing the sacred mace (Gadā) of Lord Viṣṇu from heavy fluted barrels to slender ribbed Chola shafts.",
        "text": """### Dictionary of Iconography #52: Chronological Typology: Gadā (Mace) Evolution across Dynasties

The divine mace (**Gadā** / **Kaumodakī**) held in the hand of Lord **Viṣṇu** provides an exceptionally clear chronological timeline across two millennia of Indian art.

#### Section I: Dynastic Evolution of the Gadā

| Dynastic Era | Chronological Period | Morphological Features & Striking Head Profile |
| :--- | :--- | :--- |
| **Gupta & Kushan** | c. 4th – 6th Century CE | Massive, barrel-shaped bludgeon; fluted body tapers slightly toward the grip; resting solidly on the ground; anthropomorphized as **Gadādevī**. |
| **Pallava** | c. 7th – 9th Century CE | Heavy, stout club with naturalistic wooden or bronze contours; multiple horizontal ribbed bands; resting on the ground with Viṣṇu's hand placed casually on top. |
| **Early Chola** | c. 10th Century CE | Slender, aristocratic shaft; striking head shrinks into an elegant cup-shaped or ringed bulb; weapon is held aloft or suspended lightly clear of the pedestal. |
| **Later Chola** | c. 11th – 13th Century CE | Elaborate multi-tiered finials; pronounced ornamental ribs; delicate ribbon streamers (*Patta-bandha*) flutter symmetrically from the handle joint. |
| **Vijayanagara** | c. 14th – 16th Century CE | Highly stylized architectural profile; striking head expands into a multi-tiered lotus-pod crowned with sharp conical points and heavy metallic tassels. |

#### Section II: Iconological Significance of the Gadā
In Vaiṣṇava theology (*Viṣṇu Purāṇa*), the Gadā represents the cosmic intellect (**Buddhi** or **Mahat-tattva**), the primal power of cosmic wisdom that smashes through ignorance, delusion, and demonic arrogance.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao, Vol. I; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_053",
        "title": "Dictionary of Iconography #53: Lexicon S (Part I) — Samapāda-sthānaka to Sarajā",
        "caption": "Canonical terms under S covering equiposed stances, reverent mudrās, spears, conches, erect stances, six heads, and seven tongues.",
        "text": """### Dictionary of Iconography #53: Lexicon S (Part I) — Samapāda-sthānaka to Sarajā

This plate documents foundational iconographical terms under the initial letter **S**, surveying erect standing stances, conch shells, spears, and multi-headed countenances:

#### Lexical Catalog & Analysis

* **Samapāda-sthānaka (Equiposed Standing Posture):** The strictly vertical, balanced standing posture wherein both feet are placed firmly and symmetrically upon the pedestal, heels and toes aligned, with the body weight equally distributed between both legs. Conveys immutable stability, cosmic balance, and sovereignty; canonical to **Viṣṇu**, **Sūrya**, and **Śiva Liṅgodbhava**.
* **Sañjalimudrā (Joined Palms Gesture):** A variant of the devotional *Añjali-mudrā* wherein a fresh blossom, fruit, or sacred emblem is held reverently enclosed between the cupped palms.
* **Śakti (The Sacred Spear / Divine Power):** The sharp, leaf-shaped javelin or lance brandished by Lord **Subrahmaṇya** (Kārttikeya), forged by the cosmic architect Viśvakarma from the dazzling rays of the Sun. Symbolizes transcendent spiritual discernment and invincible divine will (*Icchā-śakti*, *Jñāna-śakti*, *Kriyā-śakti*).
* **Śaṅkha (The Sacred Conch Shell / Pāñcajanya):** The marine gastropod shell held in the upper left hand of Lord **Viṣṇu**. When blown, its deep sonic resonance dispels demonic forces and awakens cosmic awareness; personified as **Śaṅkhapuruṣa**.
* **Samabhaṅga (The Unbent Stance):** A sculptural posture displaying complete absence of bodily flexion, the central plumb line (**Brahmasūtra**) bisecting the crown, nose, chest, and feet with absolute geometric symmetry.
* **Śaṅkhapatra (Conch-Shell Ear Ornament):** A round or spiral earring carved from a cross-section of a natural conch shell.
* **Saṇmukha (The Six-Headed One):** The six-faced theophany of Lord **Skanda** (Muruga / Ṣaḍānana), born from the six divine sparks of Śiva's third eye and nursed by the six Kṛttikās (Pleiades). Symbolizes mastery over the six directions of space and the six subtle chakras.
* **Saptajihvā (The Seven-Tongued One):** The classical Vedic epithet of the sacrificial fire god **Agni**, celebrating his seven luminous flickering flames named Kālī, Karālī, Manojavā, Sulohitā, Sudhūmravarṇā, Sphuliṅginī, and Viśvarucī.
* **Sārasa (The Sacred Crane):** The graceful water bird celebrated in Indian poetry as an emblem of marital fidelity, contemplative patience, and pure waters.
* **Sarajā (The Chameleon / Lizard):** The reptile associated with subtle camouflage and planetary transmutations.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_054",
        "title": "Dictionary of Iconography #54: Lexicon S (Part II) — Sarpakucabandha to Śikharamudrā",
        "caption": "Canonical terms under S covering serpent breastbands, snake jewelry, mythical horned lions, grain bowls, and peak hand mudrās.",
        "text": """### Dictionary of Iconography #54: Lexicon S (Part II) — Sarpakucabandha to Śikharamudrā

This plate continues the lexical survey for the letter **S**, detailing serpentine body ornaments, mythical chimera lions, grain vessels, and warrior mudrās:

#### Lexical Catalog & Analysis

* **Sarpakucabandha (Serpent Breastband):** A living snake tied horizontally across the chest to support the breasts, worn by fierce wrathful goddesses (**Cāmuṇḍā**, **Bhairavī**).
* **Sarpakuṇḍala (Serpent Earring):** An ear ornament shaped like a coiling cobra with raised hood.
* **Sarpamālā (Garland of Serpents):** A necklace or garland composed of entwined snakes, worn by **Śiva** and **Bhairava**.
* **Sarpamastaka (Serpent-Headed Armlet):** An armlet whose decorative terminal features a rearing cobra head.
* **Sarpavalaya (Serpent Bracelet):** A bangle fashioned from a coiled snake.
* **Sarpayajñopavīta (Serpent Sacred Thread):** A long living snake worn diagonally across the left shoulder as a sacerdotal thread, characteristic of Lord **Gaṇeśa**.
* **Śārdūla (The Mythical Horned Lion / Vyāla):** The fearsome mythical leonine chimera combining the body of a rampant lion with the horns of a ram or antelope and the trunk of an elephant, sculpted rearing on temple pilasters to protect sacred space.
* **Sasyapātra (Bowl of Ripe Grains):** A ceremonial bowl filled with harvested grains, held by Mother Earth (**Bhūmidevī**) to signify terrestrial nourishment.
* **Sarpa (The Sacred Serpent / Snake):** The reptile revered across all Indian traditions as the embodiment of subterranean regeneration, psychic energy (*Kuṇḍalinī*), and cosmic eternity.
* **Śavamālā (Garland of Corpses):** A macabre necklace composed of human corpses or severed limbs, worn by esoteric cremation-ground theophanies.
* **Śavāsana (The Corpse Posture):** The supine yogic posture of complete physical relaxation; in iconography, the inert body of **Śiva** lying beneath the dancing feet of **Kālī**.
* **Senā (The Divine Celestial Host / Consort):** The celestial army of the gods, personified as the devoted consort of Lord **Subrahmaṇya** (Devasenā).
* **Śeṣa (The Primordial Serpent Ādiśeṣa):** The infinite, thousand-headed cosmic serpent upon whose coils Lord Viṣṇu reclines upon the Milk Ocean, sustaining the weight of all manifest planetary systems.
* **Śikharamudrā (The Spire / Peak Hand Gesture):** A classical martial hand gesture wherein the fingers are clenched tightly into a fist while the thumb stands straight erect like a temple spire (*Śikhara*), used to hold bows, swords, and emblems of victory.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch_6():
    print("Beginning curation of Batch 6 (Plates 46 to 54)...")
    
    # -------------------------------------------------------------------------
    # 1. PostgreSQL (Supabase)
    # -------------------------------------------------------------------------
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    for plate in BATCH_6_PLATES:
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
    for plate in BATCH_6_PLATES:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB] {plate['id']}: {plate['title']}")
    duck_conn.close()
    print("DuckDB updates committed successfully!")
    print("\n>>> Batch 6 (Plates 46 to 54) successfully curated and synchronized across all databases! <<<\n")

if __name__ == "__main__":
    curate_batch_6()
