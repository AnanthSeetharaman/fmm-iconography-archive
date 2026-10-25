"""
Curate Batch 7 (Plates 49 to 56) for both Panchaloha Primer (Series 1) and Mythics (Series 5).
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
# PANCHALOHA PRIMER (SERIES 1) — BATCH 7 (PLATES 49 TO 56)
# ==============================================================================
PRIMER_BATCH7 = [
    {
        "id": "pl_primer_049",
        "study_id": "s_primer_042",
        "title": "Panchaloha Primer #42: Multiplicity of Limbs — Number of Arms (Bāhu-bheda)",
        "caption": "The historical and theological evolution of multi-armed divine iconography (Dvibhuja, Caturbhuja, Aṣṭabhuja, Daśabhuja, Sahasrabhuja).",
        "text": """### Panchaloha Primer #42: Multiplicity of Limbs — Number of Arms (Bāhu-bheda)

In classical Indian iconography, the depiction of deities with multiple arms (**Bāhu-bheda**) is not a crude anatomical monstrosity, but a profound visual theology. Multiple limbs visually manifest divine omnipresence, supernatural capacity, and the simultaneous execution of cosmic functions (*Pañcakṛtya*).

#### Section I: Historical Evolution of Multiplicity
* **Early Aniconic & Two-Armed Phase:** The ancient Śivaliṅga at Gudimallam (Andhra Pradesh, 3rd C. BCE – 1st C. CE) depicts Śiva with only two arms (*Dvibhuja*). Early Tamil Sangam literature praises deities like Māyōn (Viṣṇu), Cēyōn (Muruga), and Perumāl, noting their radiant complexions and banners, without mentioning multiple arms.
* **Vedic Roots:** The concept of cosmic multiplicity originated in Vedic hymns (e.g., the *Puruṣa Sūkta*, describing the Supreme Being with a thousand heads, eyes, and feet) and reached full expression in the *Bhagavad Gītā* (the *Viśvarūpa* epiphany).
* **Early Historical Emergence:** The earliest four-armed Viṣṇu sculpture discovered at Malhar (Madhya Pradesh) dates to approximately 100 BCE. By the Gupta and Pallava epochs, four arms became the universal canon for consecrated temple deities.

#### Section II: Canonical Arm Classifications (*Bāhu-Māna*)

| Multiplicity | Sanskrit Term | Typical Deities & Iconic Forms | Theological Significance |
| :--- | :--- | :--- | :--- |
| **Two Arms** | **Dvibhuja** | Mortal incarnations (Rāma, Kṛṣṇa), consort Devīs, saints, and Ṛṣis | Human accessibility, tender intimacy, and historical incarnation |
| **Three Arms** | **Tribhuja** | Unique to **Ardhanārīśvara** (Śiva side has 2 arms; Pārvatī side has 1 arm) | Non-dual fusion of masculine consciousness and feminine nature |
| **Four Arms** | **Caturbhuja** | Standard canonical form of Viṣṇu, Śiva, Gaṇapati, Devī | Mastery over the 4 cardinal directions, 4 Vedas, and 4 aims of life (*Puruṣārthas*) |
| **Six Arms** | **Ṣaḍbhuja** | Specialized forms of Subrahmaṇya, Śiva, and protective Devīs | Cosmic command over the 6 seasons and 6 Cakras |
| **Eight Arms** | **Aṣṭabhuja** | Durgā, Kālī, Aṣṭabhuja Viṣṇu, Veṇugopāla, Bhairava | Supreme imperial combat, holding all major weapons of the pantheon |
| **Ten Arms** | **Daśabhuja** | Mahiṣāsuramardinī, Mahāgaṇapati, Sadāśiva | Supreme cosmic defense and execution of universal activities |
| **Twelve Arms** | **Dvādaśabhuja** | Kārttikeya / Shanmukha (12 arms balancing his 6 heads) | Command over the 12 solar months (*Ādityas*) and celestial realms |
| **Sixteen Arms** | **Ṣoḍaśabhuja** | Sudarśana Cakra-Rāja, Śāradā, Mahāmāyā | Transcendent martial invincibility and complete esoteric knowledge |
| **Thousand Arms** | **Sahasrabhuja** | Viśvarūpa Viṣṇu, Sahasrabhuja Avalokiteśvara | Unbounded cosmic omnipresence sustaining the infinite universe |

Source: Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_primer_050",
        "study_id": "s_primer_043",
        "title": "Panchaloha Primer #43: Classification of Āyudhas (Sāttvika, Rājasa & Tāmasa Weapons)",
        "caption": "The tripartite Guṇa classification of divine attributes: contemplative Sāttvika, festive/musical Rājasika, and martial Tāmasika weapons.",
        "text": """### Panchaloha Primer #43: Classification of Āyudhas (Sāttvika, Rājasa & Tāmasa Weapons)

In Agamic philosophy, all objects, implements, and armaments held in divine hands (**Āyudhas**) are categorized according to the three primary cosmic qualities (**Guṇas**): *Sattva* (purity, contemplation), *Rajas* (action, royalty, music), and *Tamas* (destruction, dissolution, force).

#### Section I: The Tripartite Guṇa Classification

| Category | Qualitative Essence | Sacred Implements & Attributes | Theological Purpose |
| :--- | :--- | :--- | :--- |
| **Sāttvika** | Pure, tranquil, spiritual, and contemplative | *Akṣamālā* (rosary), *Pustaka* (sacred manuscript), *Kamaṇḍalu* (water pot), *Padma* (lotus), *Sruk & Sruva* (ladles), *Darpaṇa* (mirror), *Lekhanī* (stylus) | Bestowing spiritual knowledge (*Jñāna*), yogic calm, and meditative illumination |
| **Rājasika** | Active, sovereign, celebratory, and musical | *Modaka* (sweet), *Phala* (fruit), *Puṣpa-patra* (paddy sheaf/flowers), *Śaṅkha* (conch), *Ḍamaru*, *Ghaṇṭā* (bell), *Vīṇā* (lute), *Veṇu* (flute), *Mṛdaṅga* | Fostering life, joy, domestic prosperity (*Bhoga*), and cosmic harmony |
| **Tāmasika** | Forceful, combative, destructive, and dissolutionary | Martial weapons: swords, spears, tridents, clubs, bows, fire, skulls, serpents, and predator attributes | Subjugating evil, shattering demonic arrogance, and cosmic dissolution (*Saṃhāra*) |

#### Section II: Subdivisions of Tāmasika Weapons
The martial *Tāmasika* category is further engineered into three mechanical functional types:
1. **Praharaṇa (Hand-to-Hand Striking Weapons):** Retained firmly in the grip to strike: *Khaḍga* (sword), *Śakti* (spear), *Paraśu* (battle-axe), *Musala* (pestle), *Ṭaṅka* (chisel), *Khaṭvāṅga* (skull-staff).
2. **Pāṇi-Mukta (Hand-Discharged Projectiles):** Thrown directly from the hand: *Cakra* (discus), *Śūla* (lance/trident), *Vajra* (thunderbolt).
3. **Yantra-Mukta (Mechanically Launched Projectiles):** Released via a mechanical launching implement: *Bāṇa* (arrow released from the *Dhanus* bow).

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_051",
        "study_id": "s_primer_044",
        "title": "Panchaloha Primer #44: Floral Motifs (Part 1 of 4) — Agamic Overview & Canon",
        "caption": "The traditional Sthapati science of Karukkani foliation: distilling organic nature into stylized rhythmic beauty across bronze iconography.",
        "text": """### Panchaloha Primer #44: Floral Motifs (Part 1 of 4) — Agamic Overview & Canon

In South Indian traditional bronze casting and temple architecture, decorative foliation is known as **Karukkani** (or **Karukku**). Far from mere surface ornamentation, Karukkani represents the Sthapati’s mastery over organic life, translating the vital sap of nature into rhythmic bronze relief.

#### Section I: Philosophy of Stylized Form (*Pratikṛti* vs. Essence)
Classical *Śilpa Śāstras* strictly reject mechanical photographic reproduction (**Pratikṛti**):
* Real leaves wither and real flowers fade; an exact replica in metal would capture only decaying mortal nature.
* Instead, the sthapati extracts the **intangible spiritual essence** of the botanical form—its upward surge, its rhythmic coiling, its symmetry—crystallizing it into immortal decorative lines.
* Applied across crowns, aureoles (*Prabhāvalī*), belt clasps, and pedestal cornices.

#### Section II: The Nine Canonical Classes of Karukkani
Traditional hereditary guild treatises classify decorative foliation into nine primary canons:
1. **Maiyyappallai Karukku:** Central core rosettes.
2. **Mūlai Karukku:** Corner quadrant flourishes.
3. **Vaṭṭa Karukku:** Circular scrolling medallions.
4. **Koḍik Karukku:** Flowing creeper tendrils.
5. **Śuḍar Karukku:** Radiant flame motifs.
6. **Vāla Karukku:** Peacock and Makara tail scrolls.
7. **Ilai Karukku:** Leaf-blade borders.
8. **Malai Karukku:** Lotus-petal garlands.
9. **Kūḍu Karukku:** Architectural horseshoe foliage.

Source: Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra; Mayamata."""
    },
    {
        "id": "pl_primer_052",
        "study_id": "s_primer_045",
        "title": "Panchaloha Primer #45: Floral Motifs (Part 2 of 4) — Maiyyappallai Karukku (Central & Corner Motifs)",
        "caption": "Morphology of central decorative medallions (Maiyyappallai) and corner quadrant flourishes (Mūlai Karukku) in South Indian bronzes.",
        "text": """### Panchaloha Primer #45: Floral Motifs (Part 2 of 4) — Maiyyappallai Karukku (Central & Corner Motifs)

Among the decorative canons of South Indian *Pañcaloha* metallurgy, the **Maiyyappallai Karukku** (Central Rosette) and **Mūlai Karukku** (Corner Flourish) establish the structural anchors around which all surrounding ornamental foliage flows.

#### Section I: Maiyyappallai Karukku (The Central Rosette)
* **Architectural Definition:** *Maiyya* (center) + *Pallai* (medallion/plate). It forms the dominant central axis of decorative surfaces.
* **Sculptural Application:**
  - **Simhamukha Belt Buckles:** Positioned directly below the lion clasp on the *Kaṭisūtra*, discharging radiating scrolls across the thighs.
  - **Breastplate Medallions:** Centered upon the *Graiveyaka* collar band, anchoring the chest adornment.
  - **Pedestal Centerpieces:** Engraved in the middle of the *Paṭṭikā* cornice of rectangular *Bhadrapīṭhas*.

#### Section II: Mūlai Karukku (Corner Foliage Flourishes)
* **Architectural Definition:** *Mūlai* refers to the 90-degree corner junction.
* **Sculptural Function:** When rectangular pedestals, architectural cornices, or throne backs meet at sharp corners, the abrupt transition is softened by casting ornate corner flourishes.
* **Morphology:** Originates from a tight corner spiral, unfurling outward into three or five serrated leaves that gracefully wrap around the corner edge, eliminating sharp, hazardous angles on processional bronzes.

Source: Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; South Indian Bronzes, C. Sivaramamurti; Mayamata."""
    },
    {
        "id": "pl_primer_053",
        "study_id": "s_primer_046",
        "title": "Panchaloha Primer #46: Floral Motifs (Part 3 of 4) — Vaṭṭa Karukku & Koḍik Karukku (Circular & Creeper Motifs)",
        "caption": "Anatomy of circular aureole medallions (Vaṭṭa Karukku) and running botanical creeper scrolls (Koḍik Karukku / Patra-latā).",
        "text": """### Panchaloha Primer #46: Floral Motifs (Part 3 of 4) — Vaṭṭa Karukku & Koḍik Karukku (Circular & Creeper Motifs)

Circular and running linear scrolls constitute the dynamic visual movement in classical South Indian sacred bronzes, guiding the devotee’s eye toward the divine countenance.

#### Section I: Vaṭṭa Karukku (Circular Scrolling Medallions)
* **Morphological Structure:** *Vaṭṭa* (circular/concentric). It consists of a tight central floral bud encircled by concentric scrolling leaves that coil outward with mathematical harmony.
* **Sculptural Placements:**
  - **Śiraścakra:** Forms the central ornamental disc of the rear head halo.
  - **Ear Medallions:** Cast into the flat face of circular *Patra-kuṇḍalas*.
  - **Shoulder Brooches:** Forms the circular rosettes anchoring the *Skandamālā* festoons.

#### Section II: Koḍik Karukku (Running Creeper Scrolls / Patra-latā)
* **Morphological Structure:** *Koḍi* (creeper / vine). A continuous, sinuous wave-line from whose rhythmic troughs and crests sprout unfurling leaves, lotus buds, and ripening fruit clusters.
* **Architectural & Sculptural Placements:**
  - **Prabhāvalī Arch:** Runs along the outer curvature of the aureole arch, issuing forth from the jaws of the *Makaras*.
  - **Drapery Borders:** Chased along the hems and borders of the *Antarīya* dhoti.
  - **Pedestal Bands:** Fills the recessed *Kaṇṭha* necking molding of grand processional pedestals.
* **Philosophical Meaning:** The unbroken running vine (**Patra-latā**) symbolizes the unending cycle of cosmic vitality (*Prāṇa*), spiritual growth, and the lineage of sacred tradition (*Saṃpradāya*).

Source: Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_054",
        "study_id": "s_primer_047",
        "title": "Panchaloha Primer #47: Floral Motifs (Part 4 of 4) — Śuḍar Karukku & Vāla Karukku (Flame & Tail Motifs)",
        "caption": "Dynamic kinetic motifs: leaping flame tongues (Śuḍar Karukku / Jvālā) and scrolling peacock/Makara tail arabesques (Vāla Karukku).",
        "text": """### Panchaloha Primer #47: Floral Motifs (Part 4 of 4) — Śuḍar Karukku & Vāla Karukku (Flame & Tail Motifs)

This concluding installment on decorative foliation explores the kinetic motifs that impart fire, wind, and dynamic energy to South Indian sacred bronzes.

#### Section I: Śuḍar Karukku (Leaping Flame Motifs / Jvālā)
* **Morphology:** *Śuḍar* (flame / radiance). Stylized tongues of blazing cosmic fire, rendered with crisp, curling tips.
* **Varieties:**
  - **Tri-śikhā:** Three-pointed flame crest with a dominant central tongue flanked by two curving side spurs.
  - **Pañca-śikhā:** Five-pointed grand flame cluster.
* **Sculptural Application:**
  - **Prabhāvalī Rim:** Encircles the entire outer circumference of the aureole arch, representing the blazing fire of cosmic dissolution and re-creation.
  - **Weapon Finials:** Flanks the blades and prongs of *Cakra*, *Śaṅkha*, *Triśūla*, and *Aṅkuśa*.

#### Section II: Vāla Karukku (Plumage and Tail Scrolls)
* **Morphology:** *Vāla* (tail/plumage). Derived from the luxuriant tail of the peacock (*Mayūra-piccha*) and the aquatic tail of the mythical *Makara*.
* **Artistic Treatment:** The feathers are stylized into deeply chased, interlocking volutes and spiraling scrollwork, giving solid bronze the appearance of weightless, foaming water or swirling feathers.
* **Placement:** Crowns the arch terminals of the *Tiruvācci*, the tails of processional *Vāhanas*, and the side flourishes of the *Kīrtimukha*.

Source: Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; South Indian Bronzes, C. Sivaramamurti; Mayamata."""
    },
    {
        "id": "pl_primer_055",
        "study_id": "s_primer_048",
        "title": "Panchaloha Primer #48: Netronmīlana — The Sacred Eye-Opening Ritual of the Icon",
        "caption": "The culminating consecration rite (Netronmīlana): opening the divine eyes with a golden needle, invoking cosmic light (Dṛṣṭi-dāna).",
        "text": """### Panchaloha Primer #48: Netronmīlana — The Sacred Eye-Opening Ritual of the Icon

In the creation of a South Indian sacred bronze, the final and most solemn act performed by the master *Sthapati* is **Netronmīlana** (the Opening of the Eyes, also known as *Akṣi-mocana* or *Dṛṣṭi-dāna*). Until this sacred rite is completed, the bronze remains merely an inert alloy of five metals; through Netronmīlana, it becomes a living embodiment of the Supreme Divinity.

#### Section I: The Ritual Protocol of Netronmīlana
1. **Auspicious Muhūrta:** Performed at an astrologically calculated moment (*Śubha-muhūrta*) before sunrise, after the sthapati has completed fasting and purification rites.
2. **Sacred Implements:** The sculptor uses an unbroken golden needle (**Suvarṇa-śalākā**) or diamond-tipped chisel (*Vajra-ṭaṅka*), anointed with honey and clarified butter (*Ghee*).
3. **The Incision:** In complete silence behind a protective white curtain, the master artisan incises the pupil of the right eye first (associated with the Sun), then the left eye (associated with the Moon), and finally the third eye (fire) if present.

#### Section II: The First Gaze and Protection Against Tejas
The initial glance (*Prathama-dṛṣṭi*) radiating from the freshly opened eyes of a consecrated deity is believed to carry an overpowering burst of cosmic energy (**Tejas**), capable of harming mortals:
* Therefore, the icon’s eyes are immediately presented with auspicious reflective surfaces:
  - A vessel of clarified butter (*Ghee*), which absorbs the fiery brilliance.
  - A polished bronze mirror (*Darpaṇa*), reflecting the divinity’s own splendour back upon itself.
  - The auspicious rear flank of a sacred cow (*Kapiḷā-gau*).
  - A heap of golden paddy grain.

Only after this initial cooling glance are the temple priests (*Ācāryas*) and devotees permitted to approach the sanctum for the first divine audience (*Darśanam*).

Source: Kāśyapa Śilpa Śāstra; Suprabhedāgama; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_056",
        "study_id": "s_primer_049",
        "title": "Panchaloha Primer #49: Key Iconographical Attributes — Viṣṇu",
        "caption": "Master canonical iconographic synthesis of Mahāviṣṇu: Kirīṭamakuṭa, Sudarśana Cakra, Pāñcajanya Śaṅkha, Śrīvatsa mark, and Kaustubha gem.",
        "text": """### Panchaloha Primer #49: Key Iconographical Attributes — Viṣṇu

This plate synthesizes the canonical iconographic attributes of **Mahāviṣṇu** (the Preserver and Sustainer of the Cosmos), providing a definitive reference for South Indian standing (*Sthānaka*) temple bronzes.

#### Section I: Canonical Anatomy and Hand Dispositions

| Hand Position | Attribute / Gesture | Physical Placement | Theological Symbolism |
| :--- | :--- | :--- | :--- |
| **Upper Right Hand** | **Sudarśana Cakra** (Discus) | Held between index and middle fingers in *Kartarīmukha* | The cosmic mind, wheel of time (*Kālacakra*), and solar weapon of protection |
| **Upper Left Hand** | **Pāñcajanya Śaṅkha** (Conch) | Held between index and middle fingers in *Kartarīmukha* | Primordial sound (*Nāda-Brahma*) and cosmic space (*Ākāśa*) |
| **Lower Right Hand** | **Abhaya Mudrā** | Palm raised facing outward at chest height | Supreme divine reassurance, dispelling existential fear |
| **Lower Left Hand** | **Kaṭyavilambita** or **Gadā** | Resting on the hip or leaning upon the *Kaumodakī* mace | Sovereign authority, resting in divine readiness to aid the devotee |

#### Section II: Regal Adornments and Auspicious Marks
* **Kirīṭamakuṭa:** Tall, cylindrical conical crown encrusted with jewels, signifying sovereign universal kingship.
* **Śrīvatsa:** Auspicious triangular or goddess emblem on the right chest, marking the eternal dwelling place of Goddess Lakṣmī.
* **Kaustubha Gem:** The peerless ocean-born jewel worn upon the chest, representing pure unconditioned consciousness (*Citta*).
* **Vaijayantī-Mālā:** A long floral and jeweled garland cascading past the knees, representing the five elements (*Pañcamahābhūtas*).
* **Pītāmbara:** Clad in brilliant golden-yellow silk lower drapery, secured by the *Kaṭisūtra* with its majestic *Simhamukha* lion clasp.

Source: Kāśyapa Śilpa Śāstra; Vaikhānasāgama; Elements of Hindu Iconography, T.A. Gopinatha Rao; South Indian Bronzes, C. Sivaramamurti."""
    }
]

# ==============================================================================
# MYTHICS (SERIES 5) — BATCH 7 (PLATES 49 TO 56)
# ==============================================================================
MYTHICS_BATCH7 = [
    {
        "id": "pl_mythics_049",
        "study_id": "s_mythics_046",
        "title": "Mythics #46: Śālabhañjikā / Vṛkṣakā (The Sacred Tree Maiden & Bracket Dryad)",
        "caption": "The sacred bracket tree-maiden grasping the blossoming branch; archetype of feminine fertility, botanical life-force, and temple elegance.",
        "text": """### Mythics #46: Śālabhañjikā / Vṛkṣakā (The Sacred Tree Maiden & Bracket Dryad)

The **Śālabhañjikā** (also celebrated as *Vṛkṣakā*, *Surasundarī*, or in Hoysala art as *Madanikā*) is the iconic sacred tree-maiden who stands at the nexus of classical Indian art and botanical folklore. Sculpted on temple pillar brackets, torana gateways, and mandapa ceilings, she represents the creative vitality of feminine nature.

#### Section I: The Ancient Dohada Ritual
The word *Śālabhañjikā* literally means "she who breaks the bough of the Śāla tree":
* According to ancient Indian poetic tradition (**Dohada**), certain sacred trees are so sensitive to feminine beauty that they burst into bloom only when touched by a virtuous maiden:
  - The *Aśoka* tree blooms when kicked gently by her left foot adorned with bell-anklets (*Nūpura*).
  - The *Bakula* tree blooms when sprinkled with wine from her lips.
  - The *Campaka* tree blooms at her radiant smile.

#### Section II: Iconographic Stance and Articulation
In monumental stone sculpture and temple pillar brackets:
* **The Classical Pose:** Depicted in graceful *Tribhaṅga* (three-fold flexion), reaching overhead with one arm to grasp the blossoming branch of a sacred tree, while her leg crosses in front or rests against the trunk.
* **Ornaments:** Dressed in transparent silk garments, adorned with heavy ear-ornaments (*Patra-kuṇḍalas*), pearl girdles, and intricate coiffures woven with wild blossoms.
* **Metaphysical Meaning:** Embodying the auspicious power of fertility (*Śrī*), she ensures that the sacred temple building remains vibrant, protected from psychic decay, and imbued with vegetative abundance.

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao; Mayamata."""
    },
    {
        "id": "pl_mythics_050",
        "study_id": "s_mythics_047",
        "title": "Mythics #47: Sarpa (The Sacred Serpent in Divine Adornment)",
        "caption": "The sacred cobra (Sarpa) worn as Śiva's necklace, sacred cord, belt, and armlets, symbolizing mastery over cosmic time and Kuṇḍalinī energy.",
        "text": """### Mythics #47: Sarpa (The Sacred Serpent in Divine Adornment)

In South Indian Śaiva iconography, the **Sarpa** (cobra / sacred serpent) is one of the most intimate and pervasive attributes of Lord Śiva. Rather than an animal to be feared, the venomous serpent is transformed into sacred jewelry adorning every part of the divine anatomy.

#### Section I: The Serpents Across Śiva's Form
In *Pañcaloha* bronzes, serpents adorn Śiva's body in specific canonical placements:
* **In the Hair (*Jaṭā-sarpa*):** Coiling through the matted locks with hood flared beside the crescent moon.
* **As Earrings (*Sarpa-kuṇḍala*):** Looped through the distended earlobes, particularly in fierce Bhairava forms.
* **As Necklace (*Sarpa-hāra*):** The great serpent king Vāsuki draped around his blue throat (*Nīlakaṇṭha*), soothed by the cool waters of Gaṅgā.
* **As Sacred Cord (*Nāga-yajñopavīta*):** A living serpent draped diagonally across the left shoulder and chest in place of a cotton thread.
* **As Waist Belt (*Nāga-kaṭisūtra*):** Bound tightly around the waist, with its hooded head and tail meeting over the navel.
* **As Armlets & Anklets (*Sarpa-valaya*):** Coiling securely around the wrists, biceps, and ankles.

#### Section II: Theological and Yogic Symbolism
* **Mastery Over Poison and Death:** Wearing deadly vipers demonstrates Śiva's supreme transcendence over mortality (*Mṛtyuñjaya*) and cosmic poison (*Kālakūṭa*).
* **Cosmic Time (*Kāla*):** The shedding of serpent skin allegorizes the continuous renewal and shedding of cosmic ages (*Yugas*).
* **Kuṇḍalinī Śakti:** In yogic exegesis, the serpent represents the primordial dormant spiritual energy (*Kuṇḍalinī*) uncoiling through the spinal Cakras to unite with pure consciousness in the Sahasrāra.

Source: Śiva Purāṇa; Kāśyapa Śilpa Śāstra; South Indian Bronzes, C. Sivaramamurti."""
    },
    {
        "id": "pl_mythics_051",
        "study_id": "s_mythics_048",
        "title": "Mythics #48: Siṃha (The Sacred Solar Lion Mount)",
        "caption": "The majestic Asiatic lion (Siṃha), sovereign vahana of Goddess Durgā and emblem of universal solar sovereignty (Siṃhāsana).",
        "text": """### Mythics #48: Siṃha (The Sacred Solar Lion Mount)

The **Siṃha** (Asiatic lion) is the supreme royal predator in Indian iconography, embodying courage, noble valor (*Vīrya*), and unyielding spiritual authority. Across millennia of sacred art, the lion represents both the sovereign seat of earthly kings and the personal mount (*Vāhana*) of supreme warrior divinities.

#### Section I: The Mount of Goddess Durgā
* In the *Devī Māhātmyam*, when the gods manifested Goddess Durgā to slay the buffalo titan Mahiṣāsura, the mountain god **Himavat** gifted her the supreme Lion mount.
* During the cosmic battle, the lion fights fiercely beside the Goddess: tearing through demonic ranks, pouncing upon elephants, and sinking its fangs into Mahiṣāsura's shoulder.
* Iconographically sculpted with a muscular chest, sweeping curling mane, flared nostrils, and claws pinned firmly to the plinth.

#### Section II: The Siṃhāsana (The Lion Throne)
In temple sanctums and imperial courts, the sovereign seat of the monarch or consecrated deity is universally known as the **Siṃhāsana** ("Lion Throne"):
* Supported at the four corners by roaring lions, symbolizing that true sovereignty rests upon righteous valor, self-restraint, and the defense of Dharma.
* In Buddhism and Jainism, the Buddha and Tīrthaṅkaras are likewise enthroned upon the Siṃhāsana, praised as the "Lions of the Śākyas" (*Śākyasiṃha*).

Source: Devī Māhātmyam; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_052",
        "study_id": "s_mythics_049",
        "title": "Mythics #49: Takṣaka (The Sovereign Serpent King of Khāṇḍava)",
        "caption": "Takṣaka, sovereign serpent king of Khāṇḍava and ally of Indra, celebrated in the Mahābhārata and revered as one of the eight Aṣṭa-Nāgas.",
        "text": """### Mythics #49: Takṣaka (The Sovereign Serpent King of Khāṇḍava)

**Takṣaka** is one of the most prominent, powerful, and feared sovereign serpent kings (**Aṣṭa-Nāgas**) in Hindu mythology. The son of Sage Kaśyapa and Kadrū, he ruled the vast subterranean realm of *Pātāla* and established his earthly kingdom in the lush forests of **Khāṇḍava**.

#### Section I: Epic Episodes in the Mahābhārata
Takṣaka plays pivotal roles in the foundational narrative of the *Mahābhārata*:
1. **The Burning of Khāṇḍava Forest:** When Agni consumed the Khāṇḍava forest with the assistance of Kṛṣṇa and Arjuna, Takṣaka was saved through his close alliance with Indra, though his family was dispersed.
2. **The Curse of King Parīkṣit:** When King Parīkṣit (grandson of Arjuna) was cursed by Sage Śṛṅgin to die of snakebite within seven days, the king took refuge in a fortress guarded by physicians. Takṣaka shapeshifted into a tiny worm inside a sacrificial fruit, emerged, and bit the king, fulfilling the curse.
3. **The Snake Sacrifice (*Sarpa Satra*):** In revenge, Parīkṣit’s son King Janamejaya initiated the monumental *Sarpa Satra* sacrifice, drawing millions of serpents into the sacrificial flames. Takṣaka sought refuge around Indra’s celestial throne, until Sage Āstīka intervened to stop the slaughter and preserve the serpent race.

#### Section II: Iconographic Portrayal
* **Canopy Form:** Sculpted with a majestic nine-hooded cobra canopy (*Nava-phaṇa*), with radiant ruby eyes and glistening blood-red or dark crimson scales.
* **Anthropo-Zoomorphic Form:** Crowned human torso with hands in *Abhaya* or holding water vessels, resting upon thick coiled serpentine coils.

Source: Mahābhārata; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_053",
        "study_id": "s_mythics_050",
        "title": "Mythics #50: Taṇḍu (The Primordial Gatekeeper & Master of Tāṇḍava Dance)",
        "caption": "The divine attendant Taṇḍu, gatekeeper of Kailāsa and master disciple whom Śiva instructed in the cosmic masculine Tāṇḍava dance.",
        "text": """### Mythics #50: Taṇḍu (The Primordial Gatekeeper & Master of Tāṇḍava Dance)

In classical Indian performing arts and Śaiva lore, **Taṇḍu** is an exalted attendant (*Gaṇa*) and gatekeeper (*Dvārapālaka*) of Mount Kailāsa. He is eternally celebrated as the direct recipient and compiler of the masculine, cosmic dance of Śiva, which ever after took his name as **Tāṇḍava**.

#### Section I: The Transmission of Dance to Bharata Muni
According to the fourth chapter of Bharata Muni’s *Nāṭya Śāstra*:
1. After Śiva witnessed the performance of the drama *Tripuradāha* (The Burning of the Three Cities) by Bharata and his celestial troupe, he recalled his own dynamic cosmic dances.
2. Śiva commanded his attendant **Taṇḍu**: "Instruct Bharata in the profound art of my masculine dance (*Tāṇḍava*), complete with its 108 rhythmic units (**Karaṇas**) and 32 movement combinations (**Aṅgahāras**)."
3. Taṇḍu faithfully transmitted this sacred kinetic discipline to humanity, ensuring that temple ritual dance preserves the cosmic rhythm of Kailāsa.

#### Section II: Iconographic and Symbolic Significance
While rarely sculpted as an independent cult deity, Taṇḍu is represented in temple friezes:
* Stationed among the inner circle of Śiva’s attendants, often playing the sacred drum (*Mṛdaṅga*) or marking time with bronze cymbals (*Tāla*).
* In Chidambaram and Thanjavur Brihadisvara temples, the 108 *Karaṇas* sculpted along the gateway gopurams are direct monumental testaments to Taṇḍu’s canonical lineage.

Source: Nāṭya Śāstra of Bharata Muni; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_054",
        "study_id": "s_mythics_051",
        "title": "Mythics #51: Tilottamā (The Peerless Celestial Apsaras Created of Gems)",
        "caption": "The celestial nymph Tilottamā fashioned from the finest atom (Tila) of every precious jewel in the cosmos, who delivered the world from demon twins.",
        "text": """### Mythics #51: Tilottamā (The Peerless Celestial Apsaras Created of Gems)

**Tilottamā** is one of the most celebrated and philosophically intriguing celestial nymphs (**Apsarases**) in the *Mahābhārata*. Her name is derived from the Sanskrit *Tila* (the smallest sesame seed or minute atom) and *Uttama* (supreme/finest), signifying "she who was fashioned from the finest particles of every precious jewel in the universe."

#### Section I: Creation to Vanquish Sunda and Upasunda
The legend of Tilottamā is recounted in the *Ādi Parva* of the *Mahābhārata*:
1. The demon brothers **Sunda** and **Upasunda** had conquered the three worlds through indivisible brotherly devotion and severe austerities. Granted a boon that neither god nor mortal could harm them, and that they could die only by each other’s hands, they ruled unchecked.
2. To restore cosmic equilibrium, Brahmā commanded the divine architect **Viśvakarmā** to create an ethereal maiden of irresistible beauty.
3. Viśvakarmā collected the most exquisite, luminous particle (*Tila*) from every gem, blossom, and celestial star across the universe, blending them into the peerless form of **Tilottamā**.
4. Dispatched to the forest where the demon brothers resided, both titans instantly fell madly in love with her. Blinded by passion, each brother demanded her hand, drawing their clubs and battling fiercely until both fell dead simultaneously upon the ground.

#### Section II: Iconographic Portrayal
In classical temple sculpture and relief medallions:
* Depicted as a maiden of radiant symmetry and poise, dressed in gossamer garments adorned with floral jewels.
* Hands poised in classical *Nāṭya* gestures, carrying a golden cosmetic box or lotus bud.
* Embodying the philosophical truth that even invincible material power collapses when fractured by unrestrained sensual desire.

Source: Mahābhārata; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_055",
        "study_id": "s_mythics_052",
        "title": "Mythics #52: Tumburu (The Horse-Faced Celestial Gandharva Musician)",
        "caption": "The horse-faced celestial Gandharva Tumburu, peerless musician of Indra's court, accompanying Nārada in divine processions and temple panels.",
        "text": """### Mythics #52: Tumburu (The Horse-Faced Celestial Gandharva Musician)

**Tumburu** is one of the most celebrated celestial musicians belonging to the class of **Gandharvas**. Famed throughout the three worlds for his extraordinary vocal mastery and divine lute playing, he is frequently depicted in sacred literature and iconography paired with Sage **Nārada**.

#### Section I: Iconographic Codification
In classical *Śilpa Śāstras* and temple relief panels:
* **Anthropo-Zoomorphic Form:** Rendered with a youthful, muscular human torso, limbs, and royal attire, surmounted by the noble head of a horse (**Aśva-mukha**).
* **Musical Attribute:** Holds the divine lute (**Vīṇā**), with right hand plucking the strings and left hand guiding the melody.
* **Celestial Demeanor:** Often depicted flying in the air (*Vidyādhara* posture) among clouds, singing hymns of adoration.

#### Section II: Enshrinement in Major Iconographic Compositions
Temple manuals (*Pāñcarātra* and *Śaiva Agamas*) prescribe Tumburu’s inclusion in specific major panels:
* **Uttama Bhoga-Śayanaka Viṣṇu:** In the supreme reclining form of Viṣṇu, Tumburu and Nārada are depicted floating above the divine sleeper, singing melodies of cosmic preservation.
* **Śiva Kaṅkālamūrti:** In the mendicant form of Śiva carrying the skeletal staff, texts mandate that Tumburu and Nārada walk alongside, leading the celestial choir of Gandharvas and Siddhas.

Source: Pāñcarātra Saṃhitās; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_056",
        "study_id": "s_mythics_053",
        "title": "Mythics #53: Tulasī (The Sacred Holy Basil & Herb of Devotion)",
        "caption": "The sacred basil plant personified as Goddess Tulasī/Vṛndā, seated in Padmāsana with lotuses, embodying supreme devotion and purity.",
        "text": """### Mythics #53: Tulasī (The Sacred Holy Basil & Herb of Devotion)

**Tulasī** (the Holy Basil, *Ocimum sanctum*) is the most revered sacred plant in the Hindu tradition, worshipped as the living earthly incarnation of **Goddess Lakṣmī** and the beloved consort of Lord Viṣṇu (**Vṛndā**). No worship of Viṣṇu or his avatāras is complete without offering fresh Tulasī leaves (*Tulasī-dala*).

#### Section I: Puranic Origins & Legends
The sanctity of Tulasī is celebrated across the *Padma Purāṇa*, *Skanda Purāṇa*, and *Devī Bhāgavata Purāṇa*:
* **Goddess Vṛndā:** Born as the devoted, chaste queen Vṛndā, her spiritual fidelity protected her husband Śaṅkhacūḍa. Following divine intervention to restore cosmic order, she entered the sacred fire and was transformed into the auspicious Tulasī plant.
* **The Wedding of Tulasī (*Tulasī Kalyāṇam*):** Celebrated annually on Kārttika Śukla Dvādaśī, where the Tulasī plant is ceremonially wedded to the *Śālagrāma-śilā* (Viṣṇu) in every traditional Hindu household.

#### Section II: Personified Iconography (*Tulasī-Devī*)
While worshipped primarily in the botanical form within a decorated stone container (**Vṛndāvana**), the *Agamas* provide an anthropomorphic iconographic form for meditation:
* **Physique & Pose:** Rendered with a dark, lustrous emerald complexion (*Śyāmā*), eyes shaped like gentle lotus petals (*Kamala-locanā*), seated serenely in the lotus posture (**Padmāsana**).
* **Four-Armed Form:**
  - Lower right hand: *Abhaya Mudrā* (protection).
  - Lower left hand: *Varada Mudrā* (boon-bestowing).
  - Upper right hand: Holds a red lotus blossom (*Padma*).
  - Upper left hand: Holds a blue water lily (*Kalhāra*).
* **Adornments:** Bedecked in golden silk and jewels, radiating maternal tranquility (*Prasanna*).

Source: Padma Purāṇa; Skanda Purāṇa; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    }
]

def curate_batch7():
    print("Beginning curation of Batch 7 (Plates 49 to 56) for Panchaloha Primer and Mythics...\n")
    
    # -------------------------------------------------------------------------
    # Phase 1: PostgreSQL Update
    # -------------------------------------------------------------------------
    print("--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    
    for plate in PRIMER_BATCH7:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH7:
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
    
    for plate in PRIMER_BATCH7:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH7:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Mythics] {plate['id']}: {plate['title']}")
        
    duck_conn.close()
    print("DuckDB updates committed successfully!\n")
    print("Batch 7 curation complete for both series!")

if __name__ == "__main__":
    curate_batch7()
