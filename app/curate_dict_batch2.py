"""
Curate Batch 2 for Dictionary of Iconography (Plates 10 to 18).
Series: Series 2 (Dictionary of Iconography — Archival Reference Index, study_id: 's_dict_archival_index')
Plates: pl_dict_idx_010 to pl_dict_idx_018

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

BATCH_2_PLATES = [
    {
        "id": "pl_dict_idx_010",
        "title": "Dictionary of Iconography #10: Lexicon C (Part I) — Cāpa to Cihna",
        "caption": "Canonical terms under the letter C covering bows, discs, crescent emblems, chalices, umbrellas, and daggers.",
        "text": """### Dictionary of Iconography #10: Lexicon C (Part I) — Cāpa to Cihna

This plate documents foundational iconographical terms under the initial letter **C**, detailing martial attributes, multi-headed theophanies, crossed body ornaments, and emblems:

#### Lexical Catalog & Analysis

* **Cāpa / Cāpaka (The Bow / Dhanus):** The classical archer's bow, crafted from wood, horn, or bamboo. Emblematic of solar and heroic divinities including **Śrī Rāma** (*Kodaṇḍa*), **Kāmadeva** (*Puṣpadhanus* or *Ikṣukodaṇḍa*), **Śiva Tripurāntaka** (*Pināka*), and **Durgā**. Symbolizes resolute focus, psychic will, and the projection of divine decree across space.
* **Cakra (Discus / Sacred Wheel):** The flaming revolving disc. In Vaiṣṇava iconography, it represents the **Sudarśana Cakra**, personified as the cosmic mind (*Manas*) and the wheel of time that cuts through cosmic illusion (*Māyā*). In Śākta and Buddhist contexts, it denotes supreme universal sovereignty (*Dharmacakra*).
* **Candramaṇḍala / Candrabimba (Lunar Crescent):** The crescent moon ornament (*Ardhendu*) adorning the matted hair of **Śiva** (*Candraśekhara*) or held within the hand of cosmic goddesses. Represents the nectar of immortality (*Soma*), temporal cycles, and yogic mind-control.
* **Caṣaka (Ritual Wine Chalice):** A small cylindrical or stemmed drinking cup held in the upper or lower left hand of **Kubera** (lord of treasures), **Balarāma**, **Kūṣmāṇḍā Durgā**, and Tantric divinities. Associated with intoxicating nectar (*Amṛta*) or sacrificial libations.
* **Caturbhuja (Four-Armed):** The quintessential bodily configuration of classical Hindu divinities, possessing four arms representing omnipotence, mastery over the four cardinal directions, and the four goals of human life (*Puruṣārthas*: *Dharma*, *Artha*, *Kāma*, *Mokṣa*).
* **Caturmukha / Caturānana (Four-Faced):** The quadruple-headed manifestation, canonical to **Brahmā** (surveying the four Vedas and four quarters of space) and esoteric multi-faceted Liṅgas (*Caturmukhaliṅga* representing Tatpuruṣa, Aghora, Sadyojāta, and Vāmadeva).
* **Channavīra (Cross-Torso Warrior Harness):** A ceremonial ornament formed of two broad jewelled chains crossing diagonally across the chest and back, joined at the center of the breastbone by a flat circular medallion (*Padma-padaka*). Worn by warrior divinities, huntresses (**Durgā**, **Aiyaṉār**), and young princes (**Rāma**, **Lakṣmaṇa**, **Kṛṣṇa**).
* **Chattra (Royal Parasol):** An umbrella surmounted by an ornate finial, symbolizing supreme spiritual and temporal sovereignty (*Cakravartin*), cosmic shelter, and protection from solar heat.
* **Churī / Churikā (Sacrificial Knife / Dagger):** A short sharp thrusting blade tucked into the waist sash or held in hand by wrathful Śākta goddesses (**Durgā**, **Kālī**, **Cāmuṇḍā**) to sever demonic ignorance.
* **Cihna (Cognizance / Divine Insignia):** The generic term for any distinctive visual symbol, emblem, or mark identifying a specific god, goddess, or sectarian school.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_011",
        "title": "Dictionary of Iconography #11: Lexicon C (Part II) — Cinmudrā to Cīraka",
        "caption": "Canonical terms under C including the gesture of supreme consciousness, patterned vestments, robes, and crest jewels.",
        "text": """### Dictionary of Iconography #11: Lexicon C (Part II) — Cinmudrā to Cīraka

This plate completes the lexical survey for the letter **C**, focusing on sublime esoteric mudrās, northern-style solar apparel, and classical head ornaments:

#### Lexical Catalog & Analysis

* **Cinmudrā (Gesture of Pure Consciousness):** The preeminent mudrā of transcendent philosophical realization, famously held in the lower right hand of **Dakṣiṇāmūrti** (Śiva as supreme preceptor). The tip of the thumb (symbolizing the Supreme Spirit / *Paramātman*) touches the tip of the index finger (the individual soul / *Jīvātman*) to form an unbroken circle of unity, while the remaining three fingers extend straight upward, signifying detachment from the three gunas (*Sattva*, *Rajas*, *Tamas*) and three impurities (*Āṇava*, *Kārma*, *Māyā*).
* **Citravastra (Embroidered / Polychrome Garment):** Sacred fabric woven or printed with intricate floral, geometric, or narrative friezes. Canonical to supreme manifestations such as **Śiva Śrīkaṇṭha**, sovereigns, and processional Utsava deities.
* **Colaka (Long Tailored Tunic):** A high-necked, ankle-length tailored coat or tunic of Central Asian / Northern (*Udīcya-veṣa*) origin. Distinctive of North Indian depictions of the Sun God **Sūrya**, accompanied by high equestrian boots (*Kharapās*).
* **Cūḍāmaṇi (Crest-Jewel of the Vertex):** A radiant spherical or floral gem set in gold, pinned directly to the crest of the hair bun or base of the crown (*Mukuṭa*). Canonical in royal portraits and gifted by **Sītā** to Hanumān in the *Rāmāyaṇa*.
* **Cīraka (Four-Strand Pearl Necklace):** A lavish collar necklace composed of four graduated parallel strands of natural ocean pearls joined by a ruby clasp, adorning royal and celestial feminine deities.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_012",
        "title": "Dictionary of Iconography #12: Chronological Typology: Kaṭisūtra & Loops — Girdle Evolution",
        "caption": "Typological investigation of the waistband system detailing ribbon knots, makara clasps, hip festoons, and descending tassels.",
        "text": """### Dictionary of Iconography #12: Chronological Typology: Kaṭisūtra & Loops — Girdle Evolution

The morphological transition of the **Kaṭisūtra** (waistband) and **Mekhalā** (girdle) reflects the broader evolution of South Indian metal sculpture from supple naturalism to complex ornamental virtuosity.

#### Section I: Anatomical Components of the Girdle

| Component | Technical Name | Sculptural Treatment & Stylistic Significance |
| :--- | :--- | :--- |
| **Central Buckle** | **Siṃhamukha / Grāsa** | The frontal clasp shaped as a horned lion-head. Absent in early Pallava; subtle in Early Chola; intensely ornate in Vijayanagara. |
| **Lateral Loops** | **Pakṣa-sūtra / Urumālā** | Symmetrical semicircular cords or cloth festoons draping across the upper thighs from the central buckle. |
| **Side Tassels** | **Lambaka-gucchā** | Vertical braided tassels terminating in pearls or bells, suspended along the lateral outer seams of the legs. |
| **Median Splay** | **Antarīya-kaccha** | The central pleated strip of dhoti fabric hanging between the legs from beneath the buckle, often fanning into a fishtail (*Matsya-puccha*). |

#### Section II: Chronological Hallmarks

* **Pallava Era (c. 650–850 CE):**
  * The waistband is simple and textile-like, resembling a folded ribbon.
  * Tied in a natural square knot or simple loop (*Pāśa*) without animal or monster heads.
  * Side ribbons hang flat against the thighs with natural downward gravity.
* **Early Chola Era (c. 850–1000 CE):**
  * Introduction of the cast metal belt (*Svarṇa-kaṭisūtra*) with embossed jewel bosses.
  * Restrained *Siṃhamukha* clasp appears, its mouth releasing gentle beaded strings.
  * Crisp, shallow loops hug the thighs tightly without obstructing the muscular anatomical contour.
* **Later Chola Era (c. 1000–1279 CE):**
  * Multiple tiers of swag-loops descend down to the mid-thigh.
  * Buckle lion disgorges double pearls; side festoons curl outward in dynamic stylized horn-shapes.
* **Vijayanagara Era (c. 1336–1565 CE):**
  * Deep relief and sharp undercutting create heavy cast bronze cages around the hips.
  * Triangular side-plates (*Pakṣa-tāraka*) flare outward rigidly from the hips like architectural eaves.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_013",
        "title": "Dictionary of Iconography #13: Lexicon D (Part I) — Dhanamudrā to Dhātugarbha",
        "caption": "Canonical terms under the letter D including boon mudrās, hourglass drums, staffs, fanged teeth, bows, and reliquaries.",
        "text": """### Dictionary of Iconography #13: Lexicon D (Part I) — Dhanamudrā to Dhātugarbha

This plate documents essential iconographical terms under the initial letter **D**, detailing sacred percussion, mudrās, fanged physiognomy, and architectural reliquaries:

#### Lexical Catalog & Analysis

* **Dhanamudrā (Gesture of Bestowal):** An alternative theological term for the **Varadamudrā**, emphasizing the direct dispensation of spiritual and material riches (*Dhana*) to the devotee.
* **Ḍamaru (Hourglass Hand-Drum):** The small two-headed drum waisted in the middle like an hourglass, held in the upper right hand of **Śiva Naṭarāja**, **Bhairava**, and **Dakṣiṇāmūrti**. Symbolizes the primordial vibration (*Nāda-brahman*) from which the cosmic universe, acoustic space, and Sanskrit phonemes emanate during creation.
* **Ḍamaruhasta-mudrā (Drum-Holding Gesture):** The precise hand stance wherein the hourglass drum is suspended horizontally, balanced delicately between the thumb, index finger, and ring finger while the wrist executes rhythmic pulsations.
* **Daṇḍa (The Staff / Club):** A solid wooden, bamboo, or metallic rod carried as a sceptre of universal cosmic law, moral restraint (*Danda-nīti*), and punitive authority by **Yama** (god of death), **Aiyaṉār**, and **Brahmacārin** ascetics.
* **Daṇḍahasta-mudrā (Staff-Arm Gesture / Gajahasta):** The gesture wherein the arm is thrown across the body in a straight, rigid, or gently sloping diagonal like a heavy staff (*Daṇḍa*) or elephant trunk (*Gaja*), pointing toward the lifted foot of salvation as seen in **Naṭarāja**.
* **Dantura (Protruding Fangs):** The fearsome facial characteristic featuring long, sharp, curved canine fangs (*Daṃṣṭrā*) protruding from the corners of the mouth, canonical to wrathful manifestations including **Cāmuṇḍā**, **Bhairava**, **Narasimha**, and **Varāha**.
* **Daśabhuja (Ten-Armed):** The formidable ten-armed morphology displayed by multi-armed forms of **Durgā Mahiṣāsuramardinī**, **Mahāsadāśiva**, and **Virāṭ-Rūpa**, each hand wielding an authoritative divine weapon.
* **Daśakaṇṭha (Ten-Necked):** The classical epithet of the titan **Rāvaṇa**, lord of Laṅkā, representing his formidable mastery over the ten directions and the four Vedas alongside the six Vedāṅgas.
* **Dhammilla (The Bouffant Hair Knot):** An elegant, ornate feminine coiffure wherein luxuriant tresses are combed back, rolled into a voluptuous globular chignon or melon-shaped bun at the back or side of the head, and garlanded with pearl nets and jasmines. Canonical to devīs, consorts, and celestial apsarases.
* **Dhanus (The Bow):** The martial longbow, celebrated in epic literature as the paramount weapon of kingship and cosmic destruction (e.g., *Śārṅga* of Viṣṇu, *Kodaṇḍa* of Rāma, *Pināka* of Śiva).
* **Dhātugarbha (Reliquary Chamber / Stūpa Womb):** A dome-shaped or bell-shaped architectural receptacle housing sacred bodily relics (*Dhātu*), gems, or foundational yantras beneath the sanctum.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_014",
        "title": "Dictionary of Iconography #14: Lexicon D (Part II) — Dhenumudrā to Dvimukha",
        "caption": "Canonical terms under the letter D including cow gestures, stationary sanctum beras, banners, meditative mudrās, and directional guardians.",
        "text": """### Dictionary of Iconography #14: Lexicon D (Part II) — Dhenumudrā to Dvimukha

This plate concludes the lexical inventory for the letter **D**, surveying ritual sanctum classifications, meditative hand placements, and directional deities:

#### Lexical Catalog & Analysis

* **Dhenumudrā (Cow Gesture / Surabhimudrā):** An esoteric hand mudrā wherein the fingers of both hands are intertwined such that the right index finger touches the left middle finger, and the left index touches the right middle finger, forming the four teats of a cow's udder. Invoked during pūjā to transform consecrated water into celestial nectar (*Amṛta*).
* **Dhruvabera (Stationary Sanctum Icon / Mūlavigraha):** The primary consecrated stone, stucco, or metal image permanently installed (*Achala*) in the sanctum sanctorum (*Garbhagṛha*). It is never moved from its pedestal and receives the primary daily bathing and rites.
* **Dhūrjaṭi (He with Heavy Dreadlocks):** A revered epithet of Lord **Śiva**, celebrating his immense mass of matted, smoke-colored ascetical locks (*Jaṭābhāra*) capable of arresting the catastrophic terrestrial descent of the celestial river Gaṅgā.
* **Dīpa (Sacred Lamp / Illumination):** A consecrated flame vessel containing sesame oil or clarified butter, presented as one of the essential sixteen ritual offerings (*Upacāras*), dispelling spiritual darkness (*Tamas*).
* **Dhvaja (Sacred Banner / Insignia Flag):** A ceremonial standard mounted upon a staff, bearing the distinct theriomorphic cognizance of the presiding deity (e.g., *Garuḍa-dhvaja* for Viṣṇu, *Vṛṣabha-dhvaja* for Śiva, *Mayūra-dhvaja* for Skanda).
* **Dhvajastambha (Sacred Flag-Mast):** The towering monumental mast erected in the outer courtyard of South Indian temples directly aligned with the sanctum icon, demarcating the boundary within which solemn temple festivals (*Brahmotsavas*) are consecrated.
* **Dukūla (Fine Silk / Diaphanous Muslin):** An exquisite, sheer, translucent textile woven from wild silk bark fibers or fine cotton, worn by celestial goddesses and portrayed on the feminine left half of **Ardhanārīśvara**.
* **Dhyānahasta-mudrā (Meditative Stance / Samādhimudrā):** The supreme gesture of deep yogic absorption. Both hands rest in the lap upon crossed thighs, right palm placed flat over the upturned left palm with thumbs gently touching, embodying complete tranquility.
* **Dvibhaṅga (Two-Fold Bodily Flexion):** A sculptural posture displaying two distinct bends in the bodily axis—one at the waist/hips and another at the neck/head. Infuses the bronze casting with lyrical, dynamic grace.
* **Dikpāla / Dikpālaka (Guardians of the Directions):** The eight cosmic regent divinities (*Aṣṭadikpālas*) presiding over the four cardinal and four intermediate compass points: Indra (East), Agni (Southeast), Yama (South), Nirṛti (Southwest), Varuṇa (West), Vāyu (Northwest), Kubera (North), and Īśāna (Northeast).
* **Dvimukha / Dviśiras (Two-Headed):** A dual-headed iconography representing complementary cosmological principles (e.g., **Agni** depicted with two heads symbolizing sacrificial fire and domestic hearth).

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_015",
        "title": "Dictionary of Iconography #15: Chronological Typology: Head Nimbuses & Aureoles — Śiraścakra & Prabhamandala",
        "caption": "Evolutionary timeline tracing circular head discs (Śiraścakra), radiant lotus halos, and full-body nimbuses from Pallava to Vijayanagara.",
        "text": """### Dictionary of Iconography #15: Chronological Typology: Head Nimbuses & Aureoles — Śiraścakra & Prabhamandala

The **Śiraścakra** (head-disc) affixed to the rear of the crown and the **Prabhāmaṇḍala** (aureole of flames) encircling sacred bronzes are crucial chronological signposts in South Indian metallurgy.

#### Section I: Stylistic Evolution of the Head-Disc (*Śiraścakra*)

| Dynastic Era | Structural Shape | Decorative Petal & Finial Treatment |
| :--- | :--- | :--- |
| **Pallava** (c. 650–850 CE) | Plain circular disc, relatively small, placed flat against the occiput. | Eight simple radiating lotus petals (*Aṣṭadala-padma*) without hanging tassels; central hub is flat or gently domed. |
| **Early Chola** (c. 850–1000 CE) | Perfectly proportioned circular wheel with scalloped petal rims. | Exquisite craftsmanship; radiating floral petals terminate in miniature pearls; central boss projects like an open lotus bud. |
| **Later Chola** (c. 1000–1279 CE) | Expanded diameter extending beyond the ears; fiery rim curls. | The outer perimeter sprouts stylized flame-tongues (*Jvālās*); a lower tassel ribbon hangs down to the shoulder blades. |
| **Vijayanagara** (c. 1336–1565 CE) | Large wheel-like bronze structure with dramatic perimeter prongs. | Flamboyant pointed flame prongs around the entire circumference; pronounced central conical knob projecting outward. |

#### Section II: The Cosmic Arch of Glory (*Prabhāvalī / Thiruvāchi*)
* **Pallava Era:** Horseshoe-shaped single arch resting on two simple pillars without rampant monster figures.
* **Chola Era:** An expansive elliptical or circular arch springing from the open mouths of two facing mythical crocodilian beasts (**Makaras**) perched atop side pilasters. The outer crest is crowned by a ferocious lion-mask (**Kīrtimukha**), while the rim is lined with evenly spaced three-tongued or five-tongued flame clusters.
* **Vijayanagara & Nayaka Eras:** Monumental multi-tiered flaming archways incorporating rampant lions (**Yāḷis**), celestial kinnaras, and nested circular flaming borders creating a dazzling celestial theatre.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_016",
        "title": "Dictionary of Iconography #16: Lexicon E — Ekacakra to Emuṣa",
        "caption": "Canonical terms under the letter E covering solar single-wheeled chariots, mukhaliṅgas, composite theophanies, and single tusks.",
        "text": """### Dictionary of Iconography #16: Lexicon E — Ekacakra to Emuṣa

This plate documents foundational iconographical terms under the initial letter **E**, surveying cosmic solar mechanics, composite trimūrti theophanies, and sacred boar lore:

#### Lexical Catalog & Analysis

* **Ekacakra (The Single-Wheeled Chariot):** The colossal cosmic chariot of the Sun God **Sūrya**, traversing the heavens upon a solitary golden wheel (*Eka-cakra*). The single wheel symbolizes the indivisible circle of the solar year (*Samvatsara*), drawn by seven radiant green or red steeds representing the seven meters of Vedic prosody (*Gāyatrī*, *Triṣṭubh*, *Anuṣṭubh*, etc.) and the spectrum of light.
* **Ekamukhaliṅga (Single-Faced Liṅga):** A stone or metallic phallic emblem (*Liṅga*) bearing a single sculpted human face of Lord **Śiva** protruding from its cylindrical shaft. The carved face represents **Tatpuruṣa** (or **Iśāna**), embodying the transcendent manifest-unmanifest (*Vyakta-avyakta*) nature of the Absolute.
* **Ekapādamūrti (The One-Footed Manifestation):** A profound composite theological theophany of South Indian Śaivism. Lord **Śiva** stands majestically upon a solitary leg (*Ekapāda*). From his left and right flanks emerge the half-torsos of **Viṣṇu** (holding conch and disc) and **Brahmā** (holding rosary and water-pot) with joined hands, proclaiming Śiva as the single primordial pillar from whom the creator and preserver manifest.
* **Ekapādāsana (One-Legged Ascetic Stance):** A rigorous yogic posture (*Tapas*) wherein the ascetic or divinity stands erect on one foot while the other leg is bent with the sole resting against the opposite inner knee, arms raised aloft in penance.
* **Ekadanta / Ekadaṃṣṭra (The Single-Tusked One):** The universal epithet of Lord **Gaṇeśa**, commemorating his possession of only one complete ivory tusk. Canonical lore recounts how he sacrificed the other tusk as a stylus to inscribe the vast epic *Mahābhārata* dictated by sage Vyāsa, symbolizing the sacrifice of physical beauty for spiritual wisdom.
* **Ekāvalī (Single-Strand Pearl Necklace):** A delicate, unadorned single necklace of uniform pearls or gold beads, worn tight across the throat by deities and aristocratic figures.
* **Ekaveṇī (Single Unornamented Braid):** A single long unadorned braid of hair falling down the back, worn by women in mourning, chaste wives separated from their spouses (*Virahiṇī*), and penitent consorts such as **Sītā** during her captivity in Laṅkā.
* **Emuṣa (The Primordial Cosmic Boar):** The ancient Vedic name for the divine Boar incarnation (**Varāha**) mentioned in the *Śatapatha Brāhmaṇa*, who plunged into the cosmic deluge to lift Mother Earth (*Bhūdevī*) aloft on his radiant snout.

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_017",
        "title": "Dictionary of Iconography #17: Chronological Typology: Armlets & Bangles — Keyūra & Kaṅkaṇa across Dynasties",
        "caption": "Evolutionary timeline tracing armlets (Keyūra), shoulder sashes, and bracelets (Kaṅkaṇa) from early dynastic simplicity to Vijayanagara filigree.",
        "text": """### Dictionary of Iconography #17: Chronological Typology: Armlets & Bangles — Keyūra & Kaṅkaṇa across Dynasties

Arm adornments in South Indian iconographical metalwork—specifically upper armbands (**Keyūra** / **Bāhuvalaya**) and wrist bangles (**Kaṅkaṇa** / **Valaya**)—furnish definitive evolutionary criteria.

#### Section I: Stylistic Progression of the Upper Armband (*Keyūra*)

| Dynastic Era | Morphological Characteristics | Ornamental Profiles & Terminals |
| :--- | :--- | :--- |
| **Pallava** (c. 650–850 CE) | Flat metallic band, simple cylindrical sleeve hugging the bicep. | A single raised central ridge or modest round floral boss; no dramatic lateral projection. |
| **Early Chola** (c. 850–1000 CE) | Finely chased serpentine or beaded band. | An elegant leaf-shaped crest (*Patra-śikhā*) rises from the center of the band; makara heads at the rear joinery. |
| **Later Chola** (c. 1000–1279 CE) | Elaborate three-tiered floral circlet. | The central crest flares into an ornate triangular palmette; dangling beaded loops grace the bicep contours. |
| **Vijayanagara** (c. 1336–1565 CE) | Heavy architectural band with high-relief bosses. | Exuberant filigree; projecting winged flanges jutting horizontally outward from the deltoid and tricep. |

#### Section II: Evolution of Wrist Bangles (*Kaṅkaṇa*)
* **Pallava Era:** One or two smooth, thick, solid rings around the wrist, devoid of gemstone settings.
* **Early Chola Era:** Sets of three distinct bangles—two thin pearl strands flanking a broader central faceted bangle (*Ratna-valaya*).
* **Later Chola & Vijayanagara Eras:** Dense stacks of bangles extending up the forearm, culminating in a heavy horned clasp over the base of the palm.

Source: Elements of Hindu Iconography, T.A. Gopinatha Rao; Sivaramamurti, C., *South Indian Bronzes*; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_dict_idx_018",
        "title": "Dictionary of Iconography #18: Lexicon G (Part I) — Gadā to Garuḍa",
        "caption": "Canonical terms under the letter G covering clubs, elephants, elephant-gestures, goads, cosmic dances, and the sun-bird vehicle.",
        "text": """### Dictionary of Iconography #18: Lexicon G (Part I) — Gadā to Garuḍa

This plate documents foundational iconographical terms under the initial letter **G**, exploring sacred weapons, elephant symbolism, cosmic dance modes, and divine mounts:

#### Lexical Catalog & Analysis

* **Gadā (The Mace / Kaumodakī):** A heavy, fluted, bludgeoning weapon carried in the lower or upper hand of Lord **Viṣṇu**. Symbolizes primordial cosmic intellect (*Buddhi*), sovereignty, and the irresistible force of universal justice against demonic disorder.
* **Gaja (The Elephant / Hasti / Mātaṅga):** The magnificent pachyderm venerated throughout Indian art as the embodiment of torrential monsoon clouds, royal sovereignty, wisdom, and fertility. Serves as the guardian of the cardinal directions (*Diggaja*).
* **Gajānana (Elephant-Faced):** The ubiquitous epithet of **Gaṇeśa**, celebrating his elephantine countenance which unites macrocosmic power with profound philosophical discernment.
* **Gajahasta-mudrā (Elephant-Trunk Gesture):** A dramatic iconographical posture wherein one arm is thrown diagonally across the chest, the forearm and hand dangling gracefully like an elephant's trunk, pointing toward the salvation-bestowing foot as seen in **Naṭarāja**.
* **Gajamukha / Gajamastaka (Elephant-Headed):** Any zoomorphic or therianthropic figure endowed with an elephant head, encompassing **Gaṇeśa**, **Vighneśvara**, and the demon **Gajamukhāsura**.
* **Gajāṅkuśa (Elephant Goad):** The sharp metallic hook used by mahouts to direct elephants, wielded by deities to conquer inner passions and egoistic pride.
* **Gajatāṇḍava (Dance over the Elephant Demon):** The heroic cosmic dance of Lord **Śiva** celebrating his slaughter of the demon Gajāsura (*Gajasaṃhāramūrti*). Śiva flays the beast and flings the gory hide aloft, dancing ecstatically within the inverted elephant skin which forms an arch of triumph around him.
* **Gajavāhana (Elephant-Mounted):** An epithet applied to **Indra** (riding the multi-tusked white celestial elephant **Airāvata**) and **Aiyaṉār** / Śāstā.
* **Gajavṛṣabha (Composite Elephant-Bull Hybrid):** A celebrated sculptural visual puzzle (*Chitra-kāvya*) found in Chola and Vijayanagara temples (e.g., Airāvata Temple, Dārāsuram), where a single composite carving shares one head such that viewed from one side it is an elephant (*Gaja*) and from the other a humped bull (*Vṛṣabha*).
* **Galantī / Galantikā (Perforated Libation Vessel):** A small water pitcher with a perforated sieve base, suspended above a sacred Liṅga or Śālagrāma to allow continuous, slow droplets of water to cool the deity.
* **Garuḍa (The Golden Solar Eagle):** The divine avian vehicle (**Vāhana**) of Lord **Viṣṇu**. Portrayed with the muscular torso and head of a human, a sharp aquiline nose resembling an eagle's beak, magnificent feathered wings, and arms clasped in *Añjali-mudrā*. Symbolizes the solar flight of Vedic wisdom (*Sāma Veda*) and fierce animosity toward serpentine ignorance (*Nāgas*).

Source: Kāśyapa Śilpa Śāstra; Śilpa Ratna; Elements of Hindu Iconography, T.A. Gopinatha Rao; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    }
]

def curate_batch_2():
    print("Beginning curation of Batch 2 (Plates 10 to 18)...")
    
    # -------------------------------------------------------------------------
    # 1. PostgreSQL (Supabase)
    # -------------------------------------------------------------------------
    print("\n--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    for plate in BATCH_2_PLATES:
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
    for plate in BATCH_2_PLATES:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB] {plate['id']}: {plate['title']}")
    duck_conn.close()
    print("DuckDB updates committed successfully!")
    print("\n>>> Batch 2 (Plates 10 to 18) successfully curated and synchronized across all databases! <<<\n")

if __name__ == "__main__":
    curate_batch_2()
