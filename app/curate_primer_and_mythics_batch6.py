"""
Curate Batch 6 (Plates 41 to 48) for both Panchaloha Primer (Series 1) and Mythics (Series 5).
Ensures proper markdown linebreaks, structured headings, canonical Shilpa Shastra scholarship,
clean titles, markdown tables, and complete elimination of 5 MM / FIV M M / URLs watermarks.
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
# PANCHALOHA PRIMER (SERIES 1) — BATCH 6 (PLATES 41 TO 48)
# ==============================================================================
PRIMER_BATCH6 = [
    {
        "id": "pl_primer_041",
        "study_id": "s_primer_034",
        "title": "Panchaloha Primer #34: Upāṅga (Part 1) — Akṣi (Eyes, Brow & Facial Features)",
        "caption": "Canonical anatomy of the minor facial features (Upāṅga): eyes (Akṣi), eyebrow curves (Bhrū), nose bridge (Nāsikā), and mouth contours.",
        "text": """### Panchaloha Primer #34: Upāṅga (Part 1) — Akṣi (Eyes, Brow & Facial Features)

In classical iconometry, the minor features (**Upāṅgas**) of the divine face are rendered with mathematical precision while adhering to lyrical nature metaphors (*Upamānas*). *Śilpa Śāstras* like the *Kāśyapa Śilpa Śāstra* and *Mānasāra* provide exhaustive nomenclature for the facial orifices and curves.

#### Section I: Anatomy of the Eyes and Eyebrows (*Akṣi & Bhrū*)

| Feature | Sanskrit Term | Anatomical Location & Form | Canonical Proportions |
| :--- | :--- | :--- | :--- |
| **Eyebrow** | **Bhrū** | Arched brow ridge above eye socket | Shaped like a delicate curved bow (*Cāpākāra*) |
| **Eyebrow Tail** | **Bhrū-puccha** | Outer tapering tail of the eyebrow | Extends smoothly toward the temple line |
| **Upper Eyelid** | **Ūrdhva-varma** | Upper curved lid covering the eyeball | Gently lowered in meditative introspection |
| **Lower Eyelid** | **Adho-varma** | Lower eyelid rim | Delicately delineated with subtle fleshy swell |
| **Pupil / Iris** | **Kanīnikā** | Center of the visual orb | Set in the upper-middle register; unblinking gaze (*Animīṣa*) |
| **Eye Corners** | **Netrānta** | Inner and outer canthi of the eye | Inner canthus dipped slightly; outer canthus tilted upward |

#### Section II: Canonical Eye Typologies (*Akṣi-Bheda*)
* **Padmapatrākṣī:** Shaped like an elongated lotus petal; radiates serenity and divine love (*Śānta* & *Śṛṅgāra*).
* **Mīnākṣī:** Shaped like a shimmering fish; characteristic of Goddess Mīnākṣī and maternal Devīs, symbolizing unceasing vigilance over devotees.
* **Utpalākṣī:** Shaped like a night-blooming water lily; gentle and contemplative.
* **Vṛttākṣī:** Circular, wide-open bulging eyes with fiery pupils; characteristic of *Ugra* divinities (Narasiṃha, Kālī, Bhairava).

#### Section III: The Nose and Mouth (*Nāsikā & Mukha*)
* **Nāsikā (The Nose):** The nasal bridge (*Ghoṇā* / *Nāsikā*) is straight and sharp like a sesame flower (*Tilapuṣpa*), flanked by delicate nostrils (*Nāsā-puṭa*) and terminating in a rounded tip (*Nāsāgra*).
* **Goji (The Philtrum):** The auspicious vertical groove running from the nasal septum to the upper lip.
* **Mukha (The Mouth):** Comprises the upper lip (*Uttarauṣṭha*), fleshy lower lip (*Adharauṣṭha*), smiling corners (*Sṛkkvā*), and chin dimple (*Cibuka*), shaped like a ripe bimba fruit (*Bimbādhara*).

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra; Mānasāra."""
    },
    {
        "id": "pl_primer_042",
        "study_id": "s_primer_035",
        "title": "Panchaloha Primer #35: Upāṅga (Part 2) — Karṇa (Ears, Nose & Facial Orifices)",
        "caption": "Anatomy of the ears (Karṇa), throat divisions (Kaṇṭha), palm features (Karatala), and finger digits (Aṅguli) in South Indian bronzes.",
        "text": """### Panchaloha Primer #35: Upāṅga (Part 2) — Karṇa (Ears, Nose & Facial Orifices)

This installment concludes the anatomical codification of the minor parts (**Upāṅgas**), delineating the structures of the ear, the neck, and the articulation of the hands and fingers.

#### Section I: Anatomy of the Divine Ear (*Karṇa*)

| Anatomical Part | Sanskrit Term | Description & Sculptural Guidance |
| :--- | :--- | :--- |
| **Upper Attachment** | **Karṇa-mūla** | Junction where the upper helix joins the temporal cranium |
| **Auditory Canal** | **Karṇa-srotas** | Concha depression hollowed out in the wax model |
| **Lower Attachment** | **Karṇa-veṣana** | Junction where the ear attaches to the cheek |
| **Pendulous Lobe** | **Karṇa-nāla** | Distended lobe drawn downward by the weight of golden rings |
| **Perforation Hole** | **Karṇa-maṇḍala** | Circular piercing in the lobe for receiving *Kuṇḍalas* |

#### Section II: The Neck and Throat (*Kaṇṭha / Gala*)
The divine neck measures exactly 4 Aṅgulas in vertical height, displaying three horizontal auspicious rings (**Kaṇṭha-rekhā** / Conch-lines). It comprises:
* **Grīvāgra:** Top of the cervical spine joining the jaw.
* **Gala:** The central throat column, rounded like a polished conch shell (*Kambu-grīvā*).
* **Hikkā:** The hollow suprasternal notch at the base of the throat.
* **Jatru:** The clavicles (collarbones) emerging horizontally toward the shoulders.

#### Section III: Hand and Finger Nomenclature (*Kara & Aṅguli*)
In lost-wax modeling, the hands must express divine grace (*Karatala-sauṣṭhava*):
* **Maṇibandha:** The wrist joint, bound by reinforcing bangles (*Kaṅkaṇa*).
* **Karatala:** The broad, soft palm displaying auspicious lines of longevity and sovereignty.
* **Śukodara:** The fleshy muscular mound between the root of the thumb and the wrist, shaped like the curved belly of a parrot.
* **The Five Digits:** *Aṅguṣṭha* (thumb), *Tarjanī* (index finger), *Madhyamā* (middle finger), *Anāmikā* (ring finger), and *Kaniṣṭhā* (little finger), terminating in rounded, polished nails (*Nakha*).

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_043",
        "study_id": "s_primer_036",
        "title": "Panchaloha Primer #36: Supporting Structures — Prabhāvalī / Tiruvācci (Aureole Arch)",
        "caption": "Architectural and symbolic anatomy of the flame-fringed aureole arch (Prabhāvalī / Tiruvācci) framing South Indian processional bronzes.",
        "text": """### Panchaloha Primer #36: Supporting Structures — Prabhāvalī / Tiruvācci (Aureole Arch)

The **Prabhāvalī** (also celebrated as *Prabhāmaṇḍala* or in Tamil as **Tiruvācci**) is the grand ornamental arch of effulgence framing classical South Indian *Pañcaloha* bronzes. While cast separately from the divine figure, it forms an indispensable liturgical and visual aureole, translating cosmic radiation (*Tejas*) into solid metalwork.

#### Section I: Architectural Anatomy of the Prabhāvalī
* **The Twin Pillars (*Stambhas*):** Two vertical columns rise on either side from the pedestal (*Pīṭha*), often resting upon composite leogryphs (*Gaja-śārdūla*) or decorative floral bases.
* **The Makara Brackets:** Atop each pillar perches an aquatic chimera (**Makara**) with wide-open jaws, discharging a glorious torrent of scrolling vegetal arabesques (*Patra-latā*).
* **The Central Crest (*Kīrtimukha*):** The two Makara arches meet at the apex above the deity’s crown, crowned by the terrifying leonine Face of Glory (**Kīrtimukha**), whose top serves as the arch finial.
* **The Ring of Flames (*Jvālā-mālā*):** Radiating around the outer perimeter of the arch is an unbroken series of flame tongues, typically three-pointed (*Tri-śikhā*) or five-pointed, representing the cosmic fire of creation and dissolution.

#### Section II: Tantric and Solar Symbolism
In Tantric and Agamic theology, the deity is visualized as emerging out of the solar or lunar orb (**Sūryamaṇḍala** / **Candramaṇḍala**):
* The arch represents the expanding cosmic sphere (*Brahmāṇḍa*).
* In the iconic **Naṭarāja** bronze, the circular Prabhāvalī represents the wheel of cosmic time and the cycle of five divine activities (*Pañcakṛtya*).

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; South Indian Bronzes, C. Sivaramamurti; Kāśyapa Śilpa Śāstra."""
    },
    {
        "id": "pl_primer_044",
        "study_id": "s_primer_037",
        "title": "Panchaloha Primer #37: Supporting Structures — Kīrtimukha (The Face of Glory)",
        "caption": "The mythological origin, architectural function, and spiritual symbolism of the grotesque protective lion-mask Kīrtimukha crowning sacred arches.",
        "text": """### Panchaloha Primer #37: Supporting Structures — Kīrtimukha (The Face of Glory)

The **Kīrtimukha** (literally "The Face of Glory") is the protective, grotesque leonine mask that crowns the pinnacle of temple doorways, niche pediments, and the *Prabhāvalī* aureoles of South Indian sacred bronzes. Appearing as early as the 2nd century CE, it is one of the most enduring apotropaic motifs in Asian sacred art.

#### Section I: The Puranic Legend of Total Surrender
The origin of the Kīrtimukha is recounted in the *Skanda Purāṇa*:
1. The arrogant Asura monarch Jalandhara dispatched his messenger Rāhu to demand that Śiva surrender his consort Pārvatī.
2. In furious wrath, Śiva opened his third eye, manifesting a terrifying lion-headed monster with blazing eyes and bristling hair that leaped forward to devour the messenger.
3. Terrified, the messenger sought refuge at Śiva’s feet, begging for mercy. Bound by the laws of hospitality, Śiva granted protection.
4. Starving, the monster asked: "Lord, I am consumed with ravenous hunger; whom shall I eat?"
5. Śiva commanded: "Eat your own body." Without hesitation, the loyal creature devoured its own limbs, torso, and belly, until only its face and jaws remained.
6. Delighted by this supreme act of unconditional obedience and self-effacement, Śiva blessed it: "You shall be known as **Kīrtimukha** (The Face of Glory). No worship in my temples shall be complete without you stationed above my sanctum, protecting my devotees."

#### Section II: Iconographic Portrayal
* **Facial Features:** Bulging round eyes (*Vṛtta-netra*), wide-open jaws with prominent curved fangs (*Daṃṣṭra*), wrinkled brow, and rolling tongue.
* **Architectural Integration:** Issues forth cascades of pearl festoons, flower garlands, and twin Makara scrolls from its jaws, uniting the ferocious with the auspicious.
* **Metaphysical Symbolism:** Represents the threshold of the Void: before entering the presence of Supreme Truth, the devotee must surrender mortal ego and carnal identity.

Source: Skanda Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },
    {
        "id": "pl_primer_045",
        "study_id": "s_primer_038",
        "title": "Panchaloha Primer #38: Supporting Structures — Pīṭha (Canonical Pedestals: Bhadra & Padma)",
        "caption": "Architectural moldings of sacred pedestals: rectangular Bhadrapīṭha, lotus Padmapīṭha, drainage channels, and festival carrying lugs.",
        "text": """### Panchaloha Primer #38: Supporting Structures — Pīṭha (Canonical Pedestals: Bhadra & Padma)

The pedestal (**Pīṭha**) provides the architectural foundation, metaphysical grounding, and structural stability for South Indian *Pañcaloha* bronzes. Cast in solid or hollow bronze, the pedestal must adhere to strict modular moldings codified in temple architectural manuals (*Vāstu Śāstras*).

#### Section I: Principal Canonical Pedestal Types

| Pedestal Typology | Sanskrit Term | Architectural Form | Deities & Ritual Use |
| :--- | :--- | :--- | :--- |
| **Auspicious Plinth** | **Bhadrapīṭha** | Rectangular or stepped square base with tiered classical moldings | Standard base for seated male divinities, Śaiva and Vaiṣṇava shrines |
| **Lotus Pedestal** | **Padmapīṭha** | Circular or oval base carved with blossoming lotus petals | Consecrated for dancing divinities, female Devīs, and standing icons |
| **Composite Plinth** | **Bhadra-Padma** | Lower Bhadrapīṭha surmounted by an upper Padmapīṭha | The grand standard for sovereign Chola processional master bronzes |
| **Tortoise Pedestal** | **Kūrmapīṭha** | Base carved in the silhouette of a sacred tortoise | Tantric deities, Yoginīs, and grounding foundations of cosmic stability |

#### Section II: Classical Architectural Moldings of the Bhadrapīṭha
From bottom to top, the Bhadrapīṭha comprises distinct tiered members:
1. **Upāna:** The flat, unadorned bottom plinth resting on the altar.
2. **Jagātī:** The vertical riser molding.
3. **Kumuda:** The convex, rounded or multi-faceted torus molding.
4. **Galā / Kaṇṭha:** The recessed necking band, often embellished with miniature pilasters.
5. **Paṭṭikā:** The broad projecting upper cornice slab upon which the icon's feet are anchored.

#### Section III: Functional Ritual Additions
* **Lugs (*Kaḍai-kombu*):** Heavy cast rings or protruding corner lugs at the base through which wooden or bronze poles are passed to carry the deity in street processions.
* **Drainage Spout (*Praṇāla*):** A subtle channel carved into the upper surface to collect and drain consecrated ablution fluids (*Abhiṣeka-tīrtha*).

Source: Mānasāra; Mayamata; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_046",
        "study_id": "s_primer_039",
        "title": "Panchaloha Primer #39: Supporting Structures — Vāhana (Zoomorphic Sacred Mounts)",
        "caption": "The sacred zoomorphic mounts (Vāhanas) of the Hindu pantheon, their metallurgical integration, and philosophical symbolism.",
        "text": """### Panchaloha Primer #39: Supporting Structures — Vāhana (Zoomorphic Sacred Mounts)

In classical Indian iconography, the deities are paired with specific zoomorphic mounts (**Vāhanas**). Far from mere beasts of burden, the Vāhanas represent the cosmic energies, elemental forces, and psychological faculties that the deity harmonizes, masters, and rides.

#### Section I: Canonical Deity and Vāhana Concordance

| Deity | Sacred Mount (*Vāhana*) | Animal Form | Theological Representation |
| :--- | :--- | :--- | :--- |
| **Śiva** | **Nandi** | White Humped Bull (*Vṛṣabha*) | Unshakeable Dharma, sexual continence, and patient devotion |
| **Viṣṇu** | **Garuḍa** | Celestial Golden Raptor / Eagle | The solar flight of Vedic wisdom (*Sāma Veda*) across space |
| **Devī / Durgā** | **Siṃha / Śārdūla** | Asiatic Lion or Tiger | Untamed sensory fury and royal valor subdued in divine service |
| **Subrahmaṇya** | **Mayūra** | Crested Peacock (*Śikhī*) | Annihilation of ego and victory over the serpent of illusion |
| **Gaṇapati** | **Mūṣaka** | Field Mouse / Shrew (*Ākhu*) | Restless nocturnal desire and worldly obstacles conquered |
| **Brahmā / Sarasvatī** | **Haṃsa** | Celestial Swan | Pure spiritual discrimination (*Nīrakṣīra-viveka*) |
| **Indra** | **Airāvata** | Multi-Tusked White Elephant | Sovereign temporal majesty and life-giving monsoon clouds |
| **Yama** | **Mahiṣa** | Wild Black Water Buffalo | Relentless physical mortality and cosmic justice (*Dharma*) |

#### Section II: Metallurgical and Sculptural Integration
In *Pañcaloha* bronzes, the Vāhana is articulated in three canonical configurations:
1. **Subordinate Pedestal Placement:** The animal is cast at miniature scale seated quietly upon the lower plinth, gazing reverently upward at the principal deity.
2. **Dynamic Mount:** The deity sits directly astride the beast in *Lalītāsana* or *Mahārājalīlāsana* (e.g., Durgā riding her lion, Subrahmaṇya riding the peacock).
3. **Monumental Freestanding Processional Vāhanas:** Enormous silver- or bronze-plated wooden mounts used during temple festival nights (*Vāhana-sevā*).

Source: Mayamata; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_047",
        "study_id": "s_primer_040",
        "title": "Panchaloha Primer #40: Language of Gestures (Combined & Dynamic Mudrās)",
        "caption": "Codification of advanced dynamic mudrās: Añjali (supplication), Cin-mudrā (consciousness), Daṇḍahasta (elephant trunk), and Tarjanī (warning).",
        "text": """### Panchaloha Primer #40: Language of Gestures (Combined & Dynamic Mudrās)

Beyond the static individual hand formations, classical South Indian iconography utilizes complex dynamic gestures (**Mudrās**) that orchestrate entire limbs into a cohesive theological statement.

#### Section I: Advanced Sacred Mudrās

| Sacred Gesture | Sanskrit Term | Structural Hand & Arm Formation | Theological Function |
| :--- | :--- | :--- | :--- |
| **Gesture of Supplication** | **Añjali Mudrā** | Both palms pressed together flat before the chest, fingers vertical | Supreme devotional surrender (*Śaraṇāgati*); characteristic of Garuḍa, Hanumān, and saints |
| **Gesture of Consciousness** | **Cin-mudrā / Jñāna Mudrā** | Tip of the index finger touches the tip of the thumb, forming a circle; other three fingers held open | Non-dual union of individual soul (*Ātman*) with the Supreme (*Brahman*); held by Dakṣiṇāmūrti |
| **Elephant-Trunk Hand** | **Daṇḍahasta / Gajahasta** | Arm thrown diagonally across the chest, limp wrist pointing toward the lifted foot | In Naṭarāja bronzes, points directly to the upraised foot, indicating the path of liberation (*Mokṣa*) |
| **Warning Gesture** | **Tarjanī Mudrā** | Forefinger pointed vertically like a weapon, thumb folded, other fingers clenched | Stern admonition to demonic forces and warning to devotees against ethical deviation |
| **Lion-Ear Gesture** | **Siṃhakarṇa** | Fingers curled inward touching thumb, mimicking a lion's rounded ear | Elegant posture for holding fresh lotus stalks or divine garlands |

#### Section II: Sculptural Balance and Energy Vectors
In *Pañcaloha* casting, dynamic gestures act as physical and spiritual energy vectors (*Nāḍī-sūtras*). In Naṭarāja’s *Ānanda Tāṇḍava*, the four hands establish the cosmic fivefold activities (**Pañcakṛtya**):
1. **Sṛṣṭi (Creation):** Ḍamaru drum in upper right hand.
2. **Sthiti (Preservation):** Abhaya mudrā in lower right hand.
3. **Saṃhāra (Dissolution):** Blazing fire in upper left hand.
4. **Tirobhāva (Veiling Grace):** Foot planted upon Apasmāra.
5. **Anugraha (Liberating Grace):** Gajahasta arm pointing to the upraised foot.

Source: Kāśyapa Śilpa Śāstra; Nāṭya Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_048",
        "study_id": "s_primer_041",
        "title": "Panchaloha Primer #41: Language of Postures (Sthānaka, Āsīna & Bodily Stances)",
        "caption": "Deep classification of standing stances (Samapāda, Vaiśākha, Ālīḍha), seated attitudes (Yogāsana, Sukhāsana), and reclining forms (Śayana).",
        "text": """### Panchaloha Primer #41: Language of Postures (Sthānaka, Āsīna & Bodily Stances)

The spiritual energy of a *Pañcaloha* bronze is anchored in its stance. The canonical postures are divided into three broad physical states: standing (**Sthānaka**), seated (**Āsīna**), and reclining (**Śayana**).

#### Section I: Standing Stances (Sthānaka-Bheda)
* **Samapāda-Sthānaka:** Both feet placed flat and parallel upon the pedestal, heels and toes touching; plumb line passes dead center. Expresses unyielding cosmic rectitude (standing Viṣṇu, Sūrya).
* **Vaiśākha-Sthānaka:** Feet placed 12 Aṅgulas apart with toes turned outward at 45 degrees, providing athletic stability for archer deities (Rāma Kodaṇḍapāṇi).
* **Ālīḍhāsana:** The martial hero's lunge—right leg advanced and bent at the knee while the left leg is stretched back tautly; stance of aggressive warrior divinities (Durgā, Vīrabhadra).
* **Pratyālīḍhāsana:** The inverse of Ālīḍha—left leg advanced and bent while the right leg is extended backward in defensive readiness.

#### Section II: Seated Attitudes (Āsīna-Bheda)
* **Yogāsana (or Dhyānāsana):** Both legs crossed in Padmāsana with knees bound by a woven strap (**Yogapaṭṭa**) to the waist, stabilizing the spine for deep meditation (Yoga-Narasiṃha, Yoga-Dakṣiṇāmūrti).
* **Sukhāsana (Posture of Ease):** One leg folded horizontally upon the seat while the other hangs relaxed down the pedestal front.
* **Mahārājalīlāsana (Royal Ease):** One knee raised vertically to chest height with the forearm resting casually upon it, while the other leg rests flat upon the seat.

#### Section III: Reclining Postures (Śayana-Mūrtis)
Exclusively reserved for **Mahāviṣṇu** reclining upon the cosmic serpent Śeṣa (*Śeṣaśayana*):
* **Yoga-śayana:** Reclining in cosmic contemplation, half-closed eyes, minimal attendants; worshipped for spiritual liberation.
* **Bhoga-śayana:** Reclining accompanied by consorts Śrī and Bhū Devī, surrounded by celestial Gandharvas; worshipped for worldly prosperity.
* **Vīra-śayana:** Reclining accompanied by celestial weapons (*Āyudhas*); worshipped by kings for military victory.

Source: Kāśyapa Śilpa Śāstra; Vaikhānasāgama; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    }
]

# ==============================================================================
# MYTHICS (SERIES 5) — BATCH 6 (PLATES 41 TO 48)
# ==============================================================================
MYTHICS_BATCH6 = [
    {
        "id": "pl_mythics_041",
        "study_id": "s_mythics_038",
        "title": "Mythics #38: Piśācas (The Flesh-Eating Nocturnal Spirits)",
        "caption": "The emaciated, flesh-eating nocturnal spirits inhabiting cremation grounds, serving as grim attendants to fierce deities like Bhairava and Kālī.",
        "text": """### Mythics #38: Piśācas (The Flesh-Eating Nocturnal Spirits)

In the darker registers of Hindu demonology and iconography, the **Piśācas** are malevolent nocturnal entities associated with death, charnel grounds (*Śmaśāna*), and the decay of carnal forms. Ranked alongside *Pretas* (famished departed spirits) and *Bhūtas*, they serve as grim attendants in the terrifying retinues of **Bhairava**, **Cāmuṇḍā**, and **Kālī**.

#### Section I: Canonical Iconographic Form
In temple relief sculptures and bronze friezes:
* **Emaciated Physique:** Rendered with protruding ribcages, sunken hollow abdomens (*Śuṣkodara*), exposed veins, and skeletal limbs.
* **Grotesque Features:** Sunken eye sockets with burning embers for pupils, gaping toothless or fang-filled mouths, and wild, disheveled flaming red hair (*Piṅgala-mūrdhaja*) standing upright.
* **Charnel Demeanor:** Depicted dancing in frenzied ecstasy among cremation fires, gnawing upon skeletal fragments, or drinking from skull cups (*Kapāla*).

#### Section II: Puranic Origin & Metaphysical Role
According to the *Mahābhārata*, Piśācas were created by Brahmā from the chaotic, decaying matter left over after the primary creation of the cosmic beings. Far from purposeless monsters, they perform an essential cosmic function: consuming the decaying physical remnants of mortality and recycling base elements back into the cosmic matrix.

Source: Mahābhārata; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_042",
        "study_id": "s_mythics_039",
        "title": "Mythics #39: Pūtanā (The Demonic Hag of Infant Pestilence)",
        "caption": "The demonic enchantress Pūtanā sent by Kaṃsa to poison infant Kṛṣṇa, who suckled her life-breath and elevated her soul to maternal liberation.",
        "text": """### Mythics #39: Pūtanā (The Demonic Hag of Infant Pestilence)

In the childhood lore of Śrī Kṛṣṇa (*Bāla-līlā*), **Pūtanā** was a fearsome shapeshifting demoness (*Rākṣasī*) dispatched by King Kaṃsa of Mathurā to assassinate all newborn infants in the region of Vraja.

#### Section I: The Mythological Episode
1. **The Disguise:** Assuming the radiant form of an ethereal celestial maiden of breathtaking beauty, Pūtanā entered the home of Yaśodā in Gokula unhindered.
2. **The Poisoned Milk:** Taking baby Kṛṣṇa onto her lap, she offered him her breast, which had been smeared with lethal *Kālakūṭa* venom.
3. **The Divine Retribution:** Knowing her true nature, the divine child closed his eyes and clamped his lips upon her breast, sucking not only the venomous milk but her very vital life-breath (**Prāṇa**).
4. **The Monstrous Revelation:** Screaming in agony, her illusion shattered; she collapsed across the countryside, resuming her true gargantuan demonic form spanning several miles.

#### Section II: Theological Significance & Liberation
In the *Śrīmad Bhāgavatam*, Pūtanā’s story is the supreme testament to divine grace:
* Even though she came with homicidal intent, because she acted outwardly in the sacred role of a nursing mother offering milk, the Lord bestowed upon her the eternal status of a celestial foster mother in Vaikuṇṭha.
* In iconography, Pūtanā is sculpted in two phases: either as the beautiful maiden seated with baby Kṛṣṇa at her breast, or as the fallen colossal giantess over whose body the triumphant child crawls fearlessly.

Source: Bhāgavata Purāṇa; Harivaṃśa; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_043",
        "study_id": "s_mythics_040",
        "title": "Mythics #40: Rambhā (The Queen of Celestial Apsarases)",
        "caption": "The sovereign queen of celestial water nymphs (Apsarases), famed for peerless beauty, celestial dance, and performing arts in Indra's court.",
        "text": """### Mythics #40: Rambhā (The Queen of Celestial Apsarases)

**Rambhā** is celebrated across classical Sanskrit literature as the paramount queen of the celestial nymphs (**Apsarases**) dwelling in the heavens of Indra (*Svarga*). Born during the Churning of the Ocean (*Samudra Manthana*), she is the divine archetype of peerless feminine charm, theatrical mastery (*Nāṭya-kalā*), and musical cadence.

#### Section I: Mythological Episodes
* **Court Preeminence:** Designated by Indra as the supreme prima ballerina (*Nartakī*) of the celestial court, surpassing all others in the refinement of her *Abhinaya* (dramatic expression).
* **The Encounter with Sage Śukra:** Dispatched on multiple occasions by Indra to test the austerities of powerful sages, testing their mastery over sensory desires.
* **The Curse of Viśvāmitra:** When dispatched to disrupt Sage Viśvāmitra, the ascetic seer recognized the ruse and cursed her to turn into a stone statue for ten thousand years, until liberated by a virtuous brāhmaṇa.

#### Section II: Iconographic Portrayal in Temple Brackets
In Hoysala, Chola, and Vijayanagara temple architecture, Rambhā is the beloved model for **Madanikās** and **Śālabhañjikās** (bracket maidens):
* **Dynamic Dance Postures:** Sculpted in complex dance stances (*Karaṇas*), adjusting her gem-encrusted anklets (*Nūpura*), admiring her reflection in a polished bronze mirror, or wringing water from her fragrant hair.
* **Anatomical Grace:** Slender waist (*Kṣīṇa-madhya*), expansive hips (*Pṛthu-śroṇī*), and delicate fingers positioned in classical *Nṛtya Hastas*.

Source: Mahābhārata; Rāmāyaṇa; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_044",
        "study_id": "s_mythics_041",
        "title": "Mythics #41: Rākṣasas (The Fierce Nocturnal Guardians & Chthonic Titans)",
        "caption": "Iconography of the Rākṣasa titans: nine-tāla or twelve-tāla proportions, sharp fangs (Daṃṣṭra), and formidable weapons in temple sculpture.",
        "text": """### Mythics #41: Rākṣasas (The Fierce Nocturnal Guardians & Chthonic Titans)

In Indian mythology, the **Rākṣasas** are powerful, shapeshifting chthonic beings descended from Sage Pulastya. Roaming the earth primarily at twilight and night (*Niśācaras*), they embody raw elemental vitality, untamed physical power, and the fierce defense of sovereign subterranean realms.

#### Section I: Canonical Proportions and Iconography
*Śilpa Śāstras* prescribe distinct iconometric standards for Rākṣasas depending on their royal or demonic rank:
* **Proportions (*Tālamāna*):** Normal Rākṣasas are sculpted in the **Navatāla** (9 Tālas = 108 Aṅgulas) or heroic **Daśatāla** scale. Monumental titans (such as Kumbhakarṇa or Rāvaṇa) are prescribed colossal **Dvādaśatāla** (12 Tālas = 144 Aṅgulas) or **Trayodaśatāla** (13 Tālas = 156 Aṅgulas) dimensions.
* **Facial Features:** Bulging round eyes, sharp fangs (*Daṃṣṭra*) curving over the lower lips, flared nostrils, and bristling flaming hair swept upward (*Ūrdhva-keśa*).
* **Armaments:** Wielding massive iron clubs (*Gadā*), serrated cleavers (*Khaḍga*), and heavy battle-shields (*Kheṭaka*).

#### Section II: The Distinction Between Asuras and Rākṣasas
While Asuras dwell in subterranean *Pātāla* and battle cosmic *Devas* for heaven, Rākṣasas dwell primarily on earth (in fortresses like Laṅkā or ancient forests), guarding material wealth and boundaries against mortal intrusion.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Kāśyapa Śilpa Śāstra; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_045",
        "study_id": "s_mythics_042",
        "title": "Mythics #42: Rāvaṇa (The Ten-Headed Sovereign of Laṅkā)",
        "caption": "The formidable ten-headed sovereign of Laṅkā, master of the Sāma Veda and protagonist of the celebrated Rāvaṇānugraha Kailāsa relief.",
        "text": """### Mythics #42: Rāvaṇa (The Ten-Headed Sovereign of Laṅkā)

**Rāvaṇa** (the Ten-Headed Sovereign of Laṅkā) is one of the most complex, formidable, and tragic titans in Hindu lore. Born of Sage Viśravas and the Rākṣasī Kaikasī, he was endowed with unmatched intellect, mastery over the four Vedas, and sovereign boons from Brahmā.

#### Section I: Canonical Iconographic Anatomy
*Śilpa Śāstras* codify the colossal form of Rāvaṇa:
* **Ten Heads (*Daśakaṇṭha* / *Daśagrīva*):** Arranged horizontally in a majestic arc; nine mortal heads flanking the supreme central crowned head.
* **Twenty Arms (*Viṃśati-bhuja*):** Radiating laterally like a wheel of power, wielding all the weapons of the three worlds.
* **Complexion & Hair:** Tawny reddish complexion (*Piṅgala-varṇa*) with flaming blood-red hair (*Rakta-mūrdhaja*), peg-like pointed ears (*Śaṅku-karṇa*), and heroic physique (*Mahākāya*).

#### Section II: The Iconic Rāvaṇānugraha Episode
The supreme masterpiece of South Indian relief sculpture (as at Ellora Cave 16 and Chola bronzes):
1. Returning victorious across the Himalayas in his aerial car *Puṣpaka*, Rāvaṇa found his path blocked by Mount Kailāsa.
2. Arrogantly thrusting his twenty arms beneath the mountain, he began shaking the cosmic peak (*Kailāsa-kampana*).
3. As Pārvatī trembled in alarm, Śiva smiled serenely and pressed his big toe (**Pādāṅguṣṭha**) down upon the rock, crushing Rāvaṇa’s arms beneath unimaginable cosmic weight.
4. Realizing his hubris, Rāvaṇa severed one of his own heads and arms, fashioning a makeshift lute (*Vīṇā*) using his sinews as strings, singing the sublime *Śiva Tāṇḍava Stotram*.
5. Pleased by his profound musical devotion, Śiva released him, bestowing upon him the invincible divine sword **Candrahāsa**.

Source: Rāmāyaṇa; Agni Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_046",
        "study_id": "s_mythics_043",
        "title": "Mythics #43: Ṛṣis (The Seven Primordial Seers & Sages)",
        "caption": "The enlightened Vedic seers (Ṛṣis) sculpted in Aṣṭatāla proportions with flowing beards, matted hair crowns, rosaries, and water pots.",
        "text": """### Mythics #43: Ṛṣis (The Seven Primordial Seers & Sages)

In the Hindu sacred continuum, the **Ṛṣis** (seers, sages, and ascetics, derived from the Sanskrit root *ṛṣ*, "to perceive with intuition") are the enlightened masters who direct humanity toward cosmic order (*Dharma*). They are the immortal transmitters of the Vedic hymns, spiritual sciences (*Vidyās*), and *Śilpa Śāstras*.

#### Section I: Canonical Hierarchy of Sages
* **Brahmarṣis:** Supreme seers who have realized Brahman (e.g., Vasiṣṭha, Viśvāmitra).
* **Devarṣis:** Celestial seers roaming between the heavens and earth (e.g., Nārada).
* **Rājarṣis:** Royal kings who attained sagehood through renunciation (e.g., Janaka).
* **Maharṣis:** Great foundational compilers (e.g., Vyāsa, Vālmīki).

#### Section II: Iconographic Codification in Sacred Art
*Śilpa Śāstras* prescribe strict canons for sculpting sages:
* **Proportions:** Standardized in the **Aṣṭatāla** measure (8 Tālas = 96 Aṅgulas), signifying mortal perfection without divine exaggeration.
* **Coiffure & Beard:** Long flowing matted hair braided and bound into an ascetic crown (*Jaṭābhāra* or *Jaṭāmakuṭa*), accompanied by a long, pointed beard (*Kūrca*).
* **Attributes:**
  - Right hand: Holds the sacred rosary (*Akṣamālā*) or gestures in *Cin-mudrā*.
  - Left hand: Holds the ascetic water gourd (*Kamaṇḍalu*).
* **Attire:** Clad in simple bark-cloth (*Cīra*) or deer skin (*Kṛṣṇājina*) draped over the left shoulder, with a sacred thread (*Yajñopavīta*) of woven Kuśa grass.
* **Historic South Indian Masters:** The great sages **Agastya** (dwarf sage of Tamil grammar), **Vyāghrapāda** (sage with tiger claws), and **Patañjali** (sage with serpent coils) are enshrined in monumental bronze masterworks.

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_047",
        "study_id": "s_mythics_044",
        "title": "Mythics #44: Śārṅga (The Personified Solar Bow of Viṣṇu)",
        "caption": "Viṣṇu's cosmic bow of horn personified as the celestial hermaphrodite guardian Śārṅgapuruṣa riding upon a storm cloud.",
        "text": """### Mythics #44: Śārṅga (The Personified Solar Bow of Viṣṇu)

**Śārṅga** is the invincible celestial bow of Lord Viṣṇu and Śrī Kṛṣṇa, crafted from the divine horn of a sacred beast. As one of the **Pañcāyudhas** (the five supreme weapons of Viṣṇu), Śārṅga is celebrated in Agamic theology as an independent personified divinity (**Āyudhapuruṣa**).

#### Section I: Personified Iconography of Śārṅgapuruṣa
In temple Agamas (such as the *Pāñcarātra* and *Vaikhānasāgama*):
* **Sanctuary Guardianship:** Stationed as the divine sentinel guarding the left side of the entrance to Viṣṇu's fifth concentric temple enclosure (*Āvaraṇa*), paired with the personified sword **Nandaka** on the right side.
* **Androgynous Form (*Napuṃsaka*):** Conceived as a hermaphroditic celestial entity, uniting the tensile strength of the masculine shaft with the supple curving flexibility of the feminine bowstring.
* **Mount & Standard:**
  - Rides upon a dark rain cloud (**Megha-vāhana**).
  - His heraldic battle standard displays an arrow (**Śara-dhvaja**).
  - Upon his crowned head rests the miniature silhouette of the triple-curved bow (*Śirasi cāpa-dharaḥ*).

#### Section II: Theological Meaning
In the *Viṣṇu Purāṇa*, Śārṅga represents the cosmic ego (**Ahaṅkāra**) in its divine, creative aspect, while the arrows (*Bāṇas*) shooting from it represent the sensory faculties (*Indriyas*) and mental impulses directed with laser precision toward the destruction of ignorance.

Source: Viṣṇu Purāṇa; Vaikhānasāgama; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_048",
        "study_id": "s_mythics_045",
        "title": "Mythics #45: Śārdūla / Vyāla (The Rampant Leogryph of Cosmic Vitality)",
        "caption": "The composite lion-griffin Śārdūla (Vyāla/Yāḷi) rampant upon elephants on South Indian temple pillars, embodying solar vitality.",
        "text": """### Mythics #45: Śārdūla / Vyāla (The Rampant Leogryph of Cosmic Vitality)

The **Śārdūla** (also known as **Vyāla** or in Tamil as **Yāḷi**) is the quintessential chimeric beast of South Indian temple architecture and sacred sculpture. Ubiquitous across pillar brackets and mandapa colonnades of the Chola, Hoysala, Vijayanagara, and Nayaka epochs, the creature embodies the untamed, concentrated vital force of the cosmos.

#### Section I: Composite Anatomy of the Leogryph
The Śārdūla is not an animal of nature, but a supreme artistic chimera combining the strengths of multiple predators:
* **Body:** Muscular, rampant feline body of an Asiatic lion or tiger (*Siṃha* / *Śārdūla*).
* **Head:** Ferocious leonine head with flared jaws, curved fangs, horn-like crests, and bulging eyes; or composite variants:
  - *Gaja-vyāla:* Leonine body with the trunk and tusks of an elephant.
  - *Aśva-vyāla:* Leonine body with the spirited head of a war stallion.
  - *Simha-vyāla:* Pure leonine leogryph.
* **Tail & Claws:** Long, muscular curling tail looped upward like a serpent, and sharp razor talons.
* **Rider:** Often depicted with a tiny, fearless warrior perched heroically upon its back, pulling its reins.

#### Section II: The Gaja-Śārdūla Motif (Lion Trampling Elephant)
The most celebrated sculptural composition in South Indian mandapas depicts the rampant Śārdūla rearing upon its hind legs, pinning a terrified wild elephant (*Gaja*) beneath its forepaws:
* Metaphysically, the elephant represents the massive physical density of the material world and sensory illusion (*Māyā*).
* The rampant Śārdūla represents the solar fire of spiritual awakening (*Jñāna*) effortlessly overpowering material inertia.

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao; Mayamata."""
    }
]

def curate_batch6():
    print("Beginning curation of Batch 6 (Plates 41 to 48) for Panchaloha Primer and Mythics...\n")
    
    # -------------------------------------------------------------------------
    # Phase 1: PostgreSQL Update
    # -------------------------------------------------------------------------
    print("--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    
    for plate in PRIMER_BATCH6:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH6:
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
    
    for plate in PRIMER_BATCH6:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH6:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Mythics] {plate['id']}: {plate['title']}")
        
    duck_conn.close()
    print("DuckDB updates committed successfully!\n")
    print("Batch 6 curation complete for both series!")

if __name__ == "__main__":
    curate_batch6()
