"""
Curate Batch 1 for Dictionary of Iconography (Plates 01 to 09).
Series: Series 2 (Dictionary of Iconography — Archival Reference Index, study_id: 's_dict_archival_index')
Plates: pl_dict_idx_001 to pl_dict_idx_009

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

BATCH_1_PLATES = [
    {
        "id": "pl_dict_idx_001",
        "title": "Dictionary of Iconography #01: Master Iconometric Sūtras & Plumbline Systems",
        "caption": "The architectural grid of primary vertical plumb lines (Sūtras) and transverse levels governing divine proportions in Shilpa Shastra.",
        "text": """### Dictionary of Iconography #01: Master Iconometric Sūtras & Plumbline Systems

In classical Indian iconometry (*Tālamāna* / *Śilpa Śāstra*), sacred images are constructed upon a rigorous mathematical coordinate matrix established by vertical plumb lines (**Sūtras**) and transverse horizontal planes. These invisible axes guarantee equilibrium (*Sama-bhaṅga*), posture balance, and aesthetic gravitas across all sacred Panchaloha castings and stone sculptures.

#### Section I: Canonical Vertical Plumblines (*Sūtra-Pramāṇa*)

| Sūtra Name | Canonical Translation | Anatomical Alignment & Spatial Trajectory |
| :--- | :--- | :--- |
| **Brahmasūtra** | Central Cosmic Plumb Line | Suspended from the crown of the head (*Uṣṇīṣa*), bisecting the forehead, tip of the nose, chin, chest, navel, groin, and falling exactly between the heels. |
| **Pṛṣṭhasūtra** | Posterior Axial Line | The corresponding vertical plumb line suspended along the spine from the back of the skull (*Kākali*) to the coccyx. |
| **Pārśvasūtra** | Lateral Profile Plumb Lines | Symmetrical vertical lines dropped from the acromion of the shoulders, traversing the outer hips, knees, and lateral ankles. |
| **Kakṣasūtra** | Armpit Plumb Lines | Vertical plumb lines dropped from the armpit (*Kakṣa*), measuring the torso's lateral expanse and posture flexions. |
| **Karṇasūtra** | Ear Plumb Lines | Vertical lines suspended through the lobules of the ears (*Karṇa*), calibrating the posture tilt of the head (*Śiro-bhaṅga*). |

#### Section II: Transverse Anatomical Levels & Proportions
The vertical axis is segmented into canonical horizontal divisions:
* **Keśānta:** The natural hairline marking the upper boundary of the facial plane (*Mukha*).
* **Bhrūsūtra:** Horizontal plane traversing the line of the eyebrows.
* **Akṣisūtra:** Horizontal plane aligned with the pupils of the eyes.
* **Nāsāgra / Nāsāputa:** Plane marking the apex and nostrils of the nose.
* **Hikkāsūtra:** The line of the suprasternal notch at the base of the throat.
* **Vakṣasūtra / Stanasūtra:** The horizontal level connecting the centers of the breasts (*Stanamandala*).
* **Nābhisūtra:** The transverse plane bisecting the center of the navel (*Nābhi*).
* **Medhrasūtra:** The baseline of the pubic groin.
* **Jānumūrdha & Jānvadhaḥsūtra:** The upper and lower margins of the patella.
* **Gulphaparyanta:** The level of the ankle malleoli.
* **Bhūmisūtra:** The ground baseline of the pedestal (*Pīṭha*).

Source: Kāśyapa Śilpa Śāstra, Paṭala 4; Śilpa Ratna, Chap. 4; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_002",
        "title": "Dictionary of Iconography #02: Archival Reference Schema & Alphabetic Taxonomy",
        "caption": "The systematic taxonomic framework and lexical key organizing Indian iconographical nomenclature from A to Z.",
        "text": """### Dictionary of Iconography #02: Archival Reference Schema & Alphabetic Taxonomy

The **Dictionary of Iconography** serves as an exhaustive, canonical reference index to the dense terminological vocabulary of South Indian sacred sculpture, bronze casting, and temple ritual iconography. It bridges classical Sanskrit treatises (*Śilpa Śāstras*, *Āgamas*, and *Purāṇas*) with regional Tamil artisan traditions (*Viśvakarma Sthapatis*).

#### Section I: Taxonomic Categories of the Lexicon
Every iconographical entry catalogued across this archive falls within one or more of seven foundational ontological categories:

1. **Āyudhas (Weapons & Implements):** Sacred hand-held attributes embodying divine cosmic powers (e.g., *Cakra*, *Śūla*, *Paraśu*, *Gadā*, *Pāśa*, *Aṅkuśa*).
2. **Mudrās & Hastas (Gestures & Hand Postures):** Symbolic codes conveying cosmic states, protection, bestowal of boons, and esoteric doctrines (e.g., *Abhaya*, *Varada*, *Cinmudrā*, *Vismaya*, *Gajahasta*).
3. **Āsanas & Sthānakas (Seats & Postures):** Seated and standing kinetic stances expressing composure (*Śānta*), dynamism (*Līlā*), or heroic vigilance (*Vīra*).
4. **Bhūṣaṇas & Ābharaṇas (Ornaments & Jewelry):** Canonical adornments distinguishing specific divine ranks (e.g., *Kirīṭamukuṭa*, *Jaṭāmukuṭa*, *Kuṇḍala*, *Keyūra*, *Kaṭisūtra*, *Channavīra*).
5. **Vāhanas (Divine Mounts & Animal Vehicles):** Theriomorphic embodiments of natural and psychological energies subordinated to the deities (e.g., *Vṛṣabha*, *Garuḍa*, *Mūṣika*, *Mayūra*, *Siṃha*).
6. **Iconometric & Cast Principles:** Technical foundry terms (*Madhūcchiṣṭa-vidhāna*, *Pañcaloha*, *Tālamāna*, *Brahmasūtra*).
7. **Murti-Bhedas (Theophanies & Manifestation Typologies):** Classifications of divine manifestation (*Dhruvabera*, *Utsavabera*, *Vyakta*, *Avyakta*).

#### Section II: Alphabetic Schema & Diacritic Standard
The archive utilizes the International Alphabet of Sanskrit Transliteration (IAST) to preserve exact Vedic and Āgamic phonetics. Where vowel length and retroflex consonants alter theological meanings (e.g., *Śūla* vs. *Sula*, *Pāśa* vs. *Pasa*), strict diacritic fidelity is maintained.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_003",
        "title": "Dictionary of Iconography #03: Archival Introduction & Scope of the Tome",
        "caption": "Curatorial introduction detailing the purpose, scholastic scope, and methodological principles of the FMM Iconographical Dictionary.",
        "text": """### Dictionary of Iconography #03: Archival Introduction & Scope of the Tome

The **Dictionary of Iconography** is an archival and analytical reference tome conceived to decode the visual language of South Indian sacred arts. Conceived as a rapid-reference manual for epigraphists, curators, sthapatis, and scholars of traditional metallurgy, each plate presents concise, authoritative definitions paired with historical and theological context.

#### Section I: Curatorial Objective & Methodology
* **De-obscuring Canonical Symbolism:** Traditional Indian temple imagery operates as a multidimensional visual literature. A gesture as subtle as the angle of an index finger (*Sūcīmudrā*) or the presence of a single beaded loop (*Urumālā*) differentiates an apotropaic guardian from a benevolent manifestation.
* **Synthesizing Textual Canons:** Entries correlate injunctive passages from early canonical texts including:
  * *Kāśyapa Śilpa Śāstra* (authoritative canon for South Indian metal and stone icons)
  * *Mānasāra* and *Mayamata* (classic treatises on architecture and iconometry)
  * *Śilpa Ratna* of Śrīkumāra (comprehensive Kerala-Tamil compendium)
  * *Vimānārcanākalpa* of Marīci (authoritative Vaikhānasa Āgama treatise)
  * *Kāraṇāgama* and *Kāmikāgama* (foundational Śaiva Āgamas)

#### Section II: Archival Structure
The seventy-one plates of this monograph are structured into two alternating modalities:
1. **Alphabetical Lexical Plates:** Exhaustive semantic and iconographical entries arranged from A to Z with Sanskrit etymologies and iconological functions.
2. **Typological & Chronological Plates:** Synoptic visual charts demonstrating the chronological evolution of specific ornaments, weapons, and plumblines across the major southern dynasties: Pallava (c. 600–850 CE), Early Chola (c. 850–985 CE), Later Chola (c. 985–1279 CE), Vijayanagara (c. 1336–1565 CE), and Nayaka (c. 16th–17th centuries).

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_004",
        "title": "Dictionary of Iconography #04: Canonical Plumblines & Transverse Anatomical Levels",
        "caption": "Diagrammatic exposition of vertical sūtras and transverse anatomical markers governing three-dimensional equilibrium.",
        "text": """### Dictionary of Iconography #04: Canonical Plumblines & Transverse Anatomical Levels

Iconometric accuracy in the traditional *lost-wax* (*cire perdue*) casting method begins with the master armature (*Kūrca*) aligned to five primary vertical plumblines (**Pañca-sūtras**) and eleven transverse horizontal cross-sections (**Pradeśa-rekhās**).

#### Section I: The Five Primary Vertical Sūtras

| Sūtra Name | Linear Alignment | Functional Role in Sculptural Composition |
| :--- | :--- | :--- |
| **Brahmasūtra** | Central plumbline through apex of cranium to median pedestal | Governs central axis and balance in *Samabhaṅga* (erect stance) |
| **Pṛṣṭhasūtra** | Plumbline dropped along vertebral spine from dorsal occiput | Establishes the spinal curvature and backwards thrust of shoulders |
| **Pārśvasūtra (Dakṣiṇa & Vāma)** | Lateral plumblines through mid-shoulder, lateral hip, and outer malleolus | Calibrates lateral flexion (*Bhaṅga*) and asymmetry of hips |
| **Kakṣasūtra** | Plumbline grazing the inner armpit folds | Fixes the clearance of hands, torso contours, and waist contours |
| **Karṇasūtra** | Plumbline traversing ear lobules | Regulates head inclination and facial rotation |

#### Section II: Vertical Anatomical Intervals (*Māna & Unmāna*)
In the canonical *Daśatāla* system (120 or 124 *aṅgulas*):
* **Face Length (*Mukhāyāma*):** Exactly 1 *tāla* (12 *aṅgulas*), measured from hairline (*Keśānta*) to chin tip (*Cibuka*).
* **Neck Height (*Grīvocchraya*):** 4 *aṅgulas*, connecting the chin to the *Hikkāsūtra*.
* **Chest Interval (*Hikkā-stanamandala*):** 1 *tāla* (12 *aṅgulas*).
* **Torso Interval (*Stana-nābhi*):** 1 *tāla* (12 *aṅgulas*).
* **Pelvic Interval (*Nābhi-medhra*):** 1 *tāla* (12 *aṅgulas*).
* **Thigh Length (*Ūru*):** 2 *tālas* (24 *aṅgulas*), from groin to patella center.
* **Knee Joint (*Jānu*):** 4 *aṅgulas*.
* **Shin Length (*Jaṅghā*):** 2 *tālas* (24 *aṅgulas*), from patella base to ankle.
* **Foot Height (*Pādocchraya*):** 4 *aṅgulas*, from ankle malleolus to pedestal surface.

Source: Kāśyapa Śilpa Śāstra, Paṭala 5; Mayamata, Adhyāya 22; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_005",
        "title": "Dictionary of Iconography #05: Lexicon A (Part I) — Ādarśa to Añjali-mudrā",
        "caption": "Canonical terms under the letter A including mirrors, divine gestures, bodily flexions, animal mounts, and rosaries.",
        "text": """### Dictionary of Iconography #05: Lexicon A (Part I) — Ādarśa to Añjali-mudrā

This plate documents foundational iconographical terms under the initial letter **A**, encompassing symbolic attributes, postures, ritual vessels, and hand gestures:

#### Lexical Catalog & Analysis

* **Ādarśa (Mirror / Darpaṇa):** A circular polished metallic mirror, usually cast in bell-metal. An attribute held in the hand of feminine divinities such as **Pārvatī**, the **Nava Durgās**, **Śrī Devī**, and the female half of **Ardhanārīśvara**. Symbolizes self-realization, pristine cosmic reflection (*Māyā*), and feminine auspiciousness (*Maṅgala*).
* **Abhaya-varada:** A composite mudrā or posture in which a single deity simultaneously beckons protection and offers boons, often expressed through dual hands or an intermediate welcoming inflection of the fingers.
* **Ābhaṅga (Slight Bodily Flexion):** A graceful standing stance wherein the center of gravity shifts slightly onto one leg while the other remains relaxed, producing a gentle single curve in the torso. Characteristic of consorts (**Pārvatī**, **Lakṣmī**, **Bhūdevī**) and divine youths (**Kṛṣṇa**, **Subrahmaṇya**).
* **Ajina (Antelope / Deer Skin):** An animal pelt (particularly the black buck / *Kṛṣṇājina*) draped over the left shoulder, worn across the torso as an ascetic sash, or held in the hand. Distinguishes ascetic divinities like **Śiva Bhikṣāṭana**, **Dakṣiṇāmūrti**, and **Brahmacārin** sages.
* **Abhaya-mudrā (Gesture of Fearlessness):** The primary reassuring gesture of Hindu iconography. The right forearm is elevated with the palm turned outward and the fingers pointing vertically upward. Conveys cosmic protection, dispelling mortal terrors and reassuring devotees of divine grace.
* **Ājyapātra (Clarified Butter Vessel):** A sacrificial ladle-bowl containing ghee (*Ājya*) used for libations in Vedic *Yajñas*. Carried by **Agni** (fire god), **Brahmā** (cosmic creator), and sacerdotal sages.
* **Ākhu (Mouse / Rat Vehicle):** The humble rodent serving as the canonical mount (**Vāhana**) of Lord **Gaṇeśa**. Symbolizes the subjugation of subterranean burrowing desires, pervasive stealth, and untamed egoism beneath divine intellect.
* **Ākhuratha (Having the Mouse as Chariot):** A prominent Purāṇic and liturgical epithet of **Gaṇeśa**, celebrating his victory over the demon Gajamukhāsura transformed into a rodent mount.
* **Akṣamālā (Rosary of Sacred Beads):** A continuous string of rosary beads, typically fifty or one hundred and eight, composed of *Rudrākṣa* seeds (in Śaiva icons), *Tulasī* beads or pearls (in Vaiṣṇava icons), or dried lotus seeds. Symbolizes the cyclic rotation of cosmic time (*Kāla*), perpetual prayer, and mastery over the fifty phonemes of the Sanskrit alphabet (*Mātṛkā-varṇa*).
* **Aṅgula (Canonical Finger-Breadth Unit):** The fundamental modular unit of iconometrical measurement. Equal to the width of the middle segment of the master artisan's middle finger. Twelve *aṅgulas* constitute one *tāla*.
* **Añjali-mudrā (Gesture of Reverence):** A posture of profound supplication and respectful greeting wherein both palms are joined flat against each other, fingers pointing upright, held against the chest or forehead. Common to attendant deities (**Garuḍa**, **Hanumān**), door guardians (**Dvārapālakas**), and donor royalty.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_006",
        "title": "Dictionary of Iconography #06: Lexicon A (Part II) — Aṅkuśa to Āyudhapuruṣa",
        "caption": "Canonical terms under the letter A including the elephant goad, hand gestures, postures, and personified divine weapons.",
        "text": """### Dictionary of Iconography #06: Lexicon A (Part II) — Aṅkuśa to Āyudhapuruṣa

This plate completes the lexical catalog for the letter **A**, surveying sacred weaponry, Mudrās, skeletal insignia, and anthropomorphic personifications:

#### Lexical Catalog & Analysis

* **Aṅkuśa (Elephant Goad):** A sharp, pointed metallic hook attached to a wooden or metal staff. The primary attribute of **Gaṇeśa**, **Skanda**, **Tripurasundarī**, and various forms of **Devī**. Symbolizes the restraint of errant sensory impulses and the guiding of the mind along righteous paths.
* **Ardhacandra-mudrā (Crescent-Moon Gesture):** A hand gesture in which the thumb is stretched outward from the index finger while the remaining fingers are pressed straight together, creating a crescent arc between thumb and palm. Used to carry flame (*Agni*) in the left hand of **Naṭarāja**.
* **Ardhañjali-mudrā (Single-Hand Salutation):** A devotional gesture wherein one hand is raised against the chest with fingers held in reverent half-supplication, frequently seen in dynamic dancing attendants or subservient divinities.
* **Ardhapatāka-mudrā (Half-Flag Gesture):** A hand posture formed by bending the little finger and the ring finger inward against the palm while the index and middle fingers remain upright. Used to indicate temples, knife blades, horn implements, and lightning strikes.
* **Ardhasama-sthānaka (Half-Equiposed Stance):** A standing stance intermediate between rigid symmetry (*Samabhaṅga*) and marked flexion (*Ābhaṅga*), wherein the heels remain aligned but the weight rests slightly predominantly on one foot.
* **Āsana (Seat / Pedestal / Posture):** A comprehensive term denoting both a consecrated physical seat (e.g., *Padmāsana*, *Bhadrapīṭha*, *Kūrmāsana*) and a specific meditative yogic posture.
* **Asthi (Skeletal Bone):** Human bones or fragments held as emblems by wrathful Tantric and ascetic deities such as **Bhairava**, **Cāmuṇḍā**, and **Vīrabhadra**.
* **Asthimālin (Garlanded with Bones):** An epithet applied to **Bhairava** and wrathful cremation-ground theophanies who wear necklaces made of skeletal phalanges and skulls.
* **Asthimañjūṣā (Bone Reliquary / Basket):** A ceremonial bowl-shaped basket or urn intended for retaining sacred ancestral bones or funerary ashes.
* **Aśva (The Horse):** The noble equine mount serving as the vehicle of **Kubera**, the village guardian deity **Aiyaṉār** (Śāstā), **Sūrya** (seven horses), and the planetary regent **Śukra** (Venus).
* **Aśvamastaka (Horse-Headed):** Therianthropic iconography depicting a divine human torso surmounted by an equine head. The paramount manifestation is **Hayagrīva**, the Vaiṣṇava deity of supreme learning who recovered the Vedas from the ocean depths.
* **Āyudha (Sacred Weapon / Attribute):** The generic term for all sacred arms, missiles, and liturgical instruments held in the multiple arms of deities.
* **Āyudhapuruṣa (Personified Divine Weapon):** The anthropomorphic depiction of weapons as handsome youths or maidens. The weapon is portrayed either resting upon their crowned head or held within their hands while their arms are clasped in *Añjali-mudrā* (e.g., *Cakrapuruṣa*, *Gadādevī*, *Śaṅkhapuruṣa*).

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_007",
        "title": "Dictionary of Iconography #07: Chronological Typology: Weapons — Evolution of Paraśu & Triśūla",
        "caption": "Evolutionary timeline tracing stylistic transformations of the sacred battle-axe (Paraśu) and trident (Triśūla) across South Indian dynasties.",
        "text": """### Dictionary of Iconography #07: Chronological Typology: Weapons — Evolution of Paraśu & Triśūla

In South Indian art history and connoisseurship, the stylistic rendering of hand-held weapons (**Āyudhas**)—especially the battle-axe (**Paraśu**) and the trident (**Triśūla**)—provides one of the most reliable criteria for dating sacred bronzes and stone reliefs.

#### Section I: Stylistic Trajectory of the Battle-Axe (*Paraśu*)

| Dynastic Era | Chronological Period | Morphological Characteristics of Paraśu |
| :--- | :--- | :--- |
| **Pallava** | c. 7th – 9th Century CE | Naturalistic, utilitarian design. The axe blade is plain, crescent-curved, and fitted snugly to a simple wooden or metal haft without excessive decorative flanges or ribbons. |
| **Early Chola** | c. 10th Century CE (Parāntaka I to Rājarāja I) | Balanced classical restraint. A small bell-shaped ornamental socket (*Kūḍu*) connects the axe head to the handle. Blade develops elegant flaring terminal points. |
| **Later Chola** | c. 11th – 13th Century CE | Elaborate socketing. The blade edge deepens into a broader semi-circle. Flowing flame-tongues (*Jvālās*) and ribbon scrolls emanate from the socket junctions. |
| **Chalukya / Hoysala** | c. 11th – 13th Century CE | High Baroque floridity. Multiple concentric serrations, beaded borders, and miniature mythical monster-heads (*Kīrtimukhas*) adorn the blade spine. |
| **Vijayanagara** | c. 14th – 16th Century CE | Rigid stylized profile. Prominent projecting lateral prongs, sharply angular flame appendages, and rigid metallic tassels flanking the shaft. |

#### Section II: Stylistic Trajectory of the Trident (*Triśūla*)
* **Pallava Triśūla:** The central prong is tall and slender with naturalistic lance curvature. The two lateral prongs sweep outward and upward in wide, graceful lyre-shaped arcs.
* **Early Chola Triśūla:** The lateral prongs curve sharply inward toward the central blade before flaring outwards at their sharp tips. The base socket features a distinct lotus-pod collar (*Padmāsana*).
* **Later Chola & Vijayanagara Triśūla:** The outer prongs are surmounted by prominent flaming curls (*Jvālās*). A circular medallion or cross-guard is placed at the throat of the three prongs, often accompanied by hanging silk tassels.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao, Vol. I & II; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_008",
        "title": "Dictionary of Iconography #08: Lexicon B — Bāṇa to Brahmasūtra",
        "caption": "Canonical terms under the letter B including arrows, armlets, sashes, nimbuses, alms bowls, and the cosmic central axis.",
        "text": """### Dictionary of Iconography #08: Lexicon B — Bāṇa to Brahmasūtra

This plate documents foundational iconographical terms under the letter **B**, covering martial attributes, jewelry bands, mendicant vessels, and cosmometric plumblines:

#### Lexical Catalog & Analysis

* **Bāṇa (Arrow / Śara):** The standard pointed arrow or short projectile shaft. Associated primarily with **Rāma**, **Kāmadeva** (who wields five floral arrows / *Pañcabāṇa*), **Śiva Tripurāntaka** (who employed Mount Meru as bow and Viṣṇu as arrow), and **Durgā**.
* **Bāhuvalaya (Upper Arm Bangle):** A circular metallic band worn on the upper arm by both male and female deities. In earlier dynasties (Pallava, Early Chola) it remains simple and unornamented; in Vijayanagara sculpture, it acquires ornate central gem bosses and makara terminals.
* **Bandha (Sash / Binding Band):** A general term applied to textile ribbons, ties, and leather clasps binding garments or hair (e.g., *Keśabandha* for hair, *Udarabandha* for stomach, *Kaṭibandha* for waist).
* **Bājībandha (Beaded Armlet):** An ornate band composed of multiple strands of pearls or gold beads fastened securely above the elbow.
* **Bhāmaṇḍala (Aureole / Radiant Halo):** A luminous circle or oval of divine light portrayed directly behind the head or encircling the entire divine body. Akin to *Prabhāmaṇḍala* and *Thiruvāchi*, symbolizing transcendent omniscience and cosmic radiance.
* **Bhikṣāpātra (Alms Bowl):** The begging receptacle carried by wandering mendicants. Frequently confused with the raw skull-cup (*Kapāla*), the *Bhikṣāpātra* is often fashioned from bell-metal or gourds and carried in the left hand of **Śiva Bhikṣāṭana** or **Kaṅkālamūrti** to collect offerings from the wives of the sages in the Dārukāvana forest.
* **Bhṛṅgīpāda (Ascetic Leg-Bell of Bhṛṅgi):** A small hollow bell or jingling anklet attached to a leather strap worn on the right lower leg or knee of **Śiva Naṭarāja** and certain ecstatic Śaiva dancers, symbolizing dynamic rhythm and ascetic endurance.
* **Bhūtamālā (Garland of the Elements):** The cosmic garland of Viṣṇu (also celebrated as *Vanamālā*), composed of five alternating tiers of precious gems and fragrant woodland flowers: pearls (water), rubies (fire), emeralds (earth), sapphires (air), and diamonds (ether).
* **Brahmacakra (Cosmic Wheel of Creation):** The wheel of Brahmā representing the periodic cyclic revolutions of universal manifestation, cosmic order (*Ṛta*), and temporal duration (*Kalpa*).
* **Brahmasūtra (Central Cosmometric Plumbline):** The foundational vertical plumb line in Shilpa Shastra suspended from the cranial apex (*Uṣṇīṣa*) directly to the pedestal plane. It serves as the primary axis of symmetry around which all limbs and attributes are mathematically proportioned.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_009",
        "title": "Dictionary of Iconography #09: Chronological Typology: Drapery & Waistbands — Kaṭisūtra & Mekhalā across Dynasties",
        "caption": "Evolutionary timeline tracing waistbands, floral clasps, ribbon loops, and side tassels from Pallava to Vijayanagara.",
        "text": """### Dictionary of Iconography #09: Chronological Typology: Drapery & Waistbands — Kaṭisūtra & Mekhalā across Dynasties

The treatment of waistbands (**Kaṭisūtra** in male icons, **Mekhalā** in female icons) and their attendant textile draperies provides an unmistakable chronological hallmark for South Indian metalwork and stone sculpture.

#### Section I: Dynastic Evolution of Waistband Clasps & Folds

| Dynastic Era | Dominant Waistband Style | Clasp & Loop Typology |
| :--- | :--- | :--- |
| **Early Pallava** (c. 7th – 8th Century CE) | Broad, flat textile band tied loosely around hips. | A simple flat ribbon knot (*Pāśa*) with broad fabric ends hanging naturally at the sides; lion-head clasp (*Siṃhamukha*) is entirely absent. |
| **Late Pallava** (c. 9th Century CE) | Double-stranded ribbon with embryonic metallic clasps. | Symmetrical semi-circular loops emerge at the hips; modest central buckle appears without elaborate decorative floral crests. |
| **Early Chola** (c. 10th Century CE) | Refined golden belt (*Svarṇa-mekhalā*) hugging hip contours. | The *Siṃhamukha* (lion clasp) appears in restrained majesty. Graceful ribbon loops droop gently over the upper thighs, terminating in elegant swallow-tail folds. |
| **Later Chola** (c. 11th – 13th Century CE) | Multi-tiered beaded bands with intricate festoons. | Proliferation of beaded loops (*Urumālā*) descending to the mid-thigh. Lion face grows more pronounced, disgorging pearls and jewelled tassels from its open jaws. |
| **Vijayanagara** (c. 14th – 16th Century CE) | Highly formalized, rigid architectural girdle. | Geometric symmetry with heavy hanging festoons; lateral projecting leaf-plates (*Pakṣa-tāraka*) jut out stiffly from the hip joints. |

#### Section II: Distinctive Male vs. Female Waistband Features
* **Kaṭisūtra (Male Deities):** Features a central buckle securing the lower dhoti (*Antarīya*), often reinforced with a secondary sword sash or ceremonial hip cloth folded into a thick roll (*Kaccha*).
* **Mekhalā (Female Deities):** Consists of multiple concentric rows of gems (*Ratna-mekhalā*) and small suspended tinkling bells (*Kāñcīdāma*), highlighting the feminine ideal of wide hips and narrow waist (*Kṣīṇa-madhyā*).

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch_1():
    print("Beginning curation of Batch 1 (Plates 01 to 09)...")
    
    # -------------------------------------------------------------------------
    # 1. PostgreSQL (Supabase)
    # -------------------------------------------------------------------------
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    for plate in BATCH_1_PLATES:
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
    for plate in BATCH_1_PLATES:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB] {plate['id']}: {plate['title']}")
    duck_conn.close()
    print("DuckDB updates committed successfully!")
    print("\n>>> Batch 1 (Plates 01 to 09) successfully curated and synchronized across all databases! <<<\n")

if __name__ == "__main__":
    curate_batch_1()
