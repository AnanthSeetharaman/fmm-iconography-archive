"""
Curate Batch 5 (Plates 33 to 40) for both Panchaloha Primer (Series 1) and Mythics (Series 5).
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
# PANCHALOHA PRIMER (SERIES 1) — BATCH 5 (PLATES 33 TO 40)
# ==============================================================================
PRIMER_BATCH5 = [
    {
        "id": "pl_primer_033",
        "study_id": "s_primer_026b",
        "title": "Panchaloha Primer #26B: Hairdo — Keśabandha (Devī Coiffure & Feminine Adornment)",
        "caption": "Canonical feminine hairstyles (Keśabandha, Dhammilla, Alaka, Eka-veṇī) and decorative fillets in South Indian Devī bronzes.",
        "text": """### Panchaloha Primer #26B: Hairdo — Keśabandha (Devī Coiffure & Feminine Adornment)

In South Indian *Pañcaloha* bronzes, the treatment of the hair in feminine divinities (*Devīs*) showcases the master sthapati's supreme delicacy. *Śilpa Śāstras* codify distinct methods of dressing, braiding, and adorning the sacred tresses, collectively designated as **Keśabandha**.

#### Section I: Canonical Typologies of Feminine Coiffure

| Coiffure Style | Sanskrit Term | Morphological Construction | Canonical Deities & Attributes |
| :--- | :--- | :--- | :--- |
| **Bound Braided Crest** | **Keśabandha** | Hair dressed in soft horizontal waves or braids, bound by jeweled fillets | Consorts of Viṣṇu (Śrī Devī, Bhū Devī), Pārvatī, and youthful goddesses |
| **Voluptuous Chignon** | **Dhammilla** | Hair coiled into an expansive dome-shaped or side-swept bun secured by gem-nets | Regal nayikās, royal queens, and consorts of sovereign monarchs |
| **Single Long Plait** | **Eka-veṇī** | Hair woven into a single long braid cascading straight down the spine | Goddesses in separation (*Viraha*), ascetic queens, and devoted saints |
| **Curled Ringlets** | **Alaka-cūḍaka** | Hair parted in the center, framing both temples in cascading ringlets | Young goddesses, youthful attendants, and celestial maidens |
| **Forehead Curls** | **Bhramaraka** | Tiny, delicate crescent curls arranged across the upper forehead | Delicate aesthetic accent mimicking black bees hovering over a lotus face |

#### Section II: Decorative Bands and Fillets (*Paṭṭas*)
The elaborate hair arrangements are secured and adorned by canonical bands:
* **Ratna-paṭṭa:** Broad golden fillet encrusted with rubies, emeralds, and pearls circling the hairline.
* **Puṣpa-paṭṭa:** Fragrant floral garland fillet woven of jasmine buds (*Mallikā*) or lotus blossoms.
* **Patra-paṭṭa:** Foliated gold ribbon engraved with scrolling creepers and leaves.
* **Śikhāmaṇi:** The radiant crest-gem pinned at the pinnacle or center of the hair knot.

Source: Kāśyapa Śilpa Śāstra; Mānasāra; South Indian Bronzes, C. Sivaramamurti."""
    },
    {
        "id": "pl_primer_034",
        "study_id": "s_primer_027",
        "title": "Panchaloha Primer #27: Ornaments — Makuṭa (Karaṇḍamakuṭa & Kirīṭamakuṭa)",
        "caption": "Architectural anatomy of the tiered basket crown (Karaṇḍamakuṭa) and tall imperial crown (Kirīṭamakuṭa) in classical iconography.",
        "text": """### Panchaloha Primer #27: Ornaments — Makuṭa (Karaṇḍamakuṭa & Kirīṭamakuṭa)

The consecrated crown (*Makuṭa*) represents cosmic sovereignty, spiritual elevation, and the crystallization of divine light (*Tejas*). *Śilpa Śāstras* prescribe strict architectural typologies for crowns, among which the **Karaṇḍamakuṭa** and **Kirīṭamakuṭa** are the most ubiquitous.

#### Section I: Karaṇḍamakuṭa (The Tiered Basket Crown)
* **Etymology & Structure:** Derived from *Karaṇḍa* (the round, ribbed bamboo basket). The crown is shaped as a series of bell-shaped or bowl-like ribbed tiers stacked in diminishing diameter, typically in three, five, or seven tiers.
* **Anatomical Components:**
  - Base tier: Surrounded by the jeweled brow band (*Ratnapaṭṭa*).
  - Central body: Tiered ribbed segments resembling stacked lotus cups.
  - Apex: Crowned with a floral finial and the auspicious crest-gem (*Śikhāmaṇi*).
* **Canonical Allocation:** Prescribed for female divinities (Devīs, Lakṣmī, Sarasvatī), subordinate deities, child forms (Skanda, Bāla Kṛṣṇa), and royal consorts.

#### Section II: Kirīṭamakuṭa (The Imperial Conical Crown)
* **Structure:** A tall, majestic cylindrical crown gently tapering toward the top, symbolizing supreme solar authority.
* **Four Anatomical Divisions:**
  1. **Ratnapaṭṭa:** The heavy base brow band encrusted with diamonds, rubies, and pearls.
  2. **Mukhamani:** The prominent central medallion featuring a magnificent cabochon gem set directly over the brow.
  3. **Gātra:** The tall cylindrical body richly engraved with floral lozenges, palmettes, and scrolling ribbons.
  4. **Śikhāmaṇi:** The pointed lotus bud finial capping the crown apex.
* **Canonical Allocation:** Exclusively reserved for **Mahāviṣṇu** (the Preserver of the Cosmos) and paramount sovereign emperors (*Cakravartins*).

Source: Kāśyapa Śilpa Śāstra; Elements of Hindu Iconography, T.A. Gopinatha Rao; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },
    {
        "id": "pl_primer_035",
        "study_id": "s_primer_028",
        "title": "Panchaloha Primer #28: Ābharaṇa — Traditional Jewelry, Rings & Armlets",
        "caption": "Traditional jewellery of the limbs: finger rings (Aṅgulīyaka), armlets (Keyūra/Aṅgada), bracelets (Kaṅkaṇa), and foot anklets (Pādasaras).",
        "text": """### Panchaloha Primer #28: Ābharaṇa — Traditional Jewelry, Rings & Armlets

In South Indian *Pañcaloha* metallurgy, the adornment of the divine limbs (*Ābharaṇa*) serves both an aesthetic and a sacred structural function. Each ornament is cast with metallurgical precision, creating openwork undercuts that capture light while reinforcing slender wax appendages.

#### Section I: Canonical Limb Adornments

| Ornament | Sanskrit Term | Anatomical Placement | Canonical Varieties & Materials |
| :--- | :--- | :--- | :--- |
| **Finger Rings** | **Aṅgulīyaka** | Fingers of both hands (except middle finger) | *Ratnāṅgulīyaka* (gem-set gold ring), *Mudrikā* (signet ring bearing divine emblems) |
| **Upper Armlet** | **Keyūra / Aṅgada** | Wrapped firmly above the bicep | Cast with prominent central crests (*Tulā-bandha*) shaped as palmettes, Makaras, or scrolling foliage |
| **Wrist Bangles** | **Kaṅkaṇa / Valaya** | Worn around the wrists in sets of 2, 3, 4, or 7 | *Suvarṇa-kaṅkaṇa* (gold), *Śaṅkha-valaya* (conch shell), *Maṇi-kaṅkaṇa* (gemmed), *Mṛṇāla-valaya* (lotus stem) |
| **Foot Anklets** | **Pādasaras / Mañjīra** | Resting loosely upon the instep, below ankles | Cast with hollow chambers containing tiny bronze pellets (*Kiṅkiṇī*) that produce musical resonance |
| **Toe Rings** | **Pādāṅgulīya** | Worn on the second toe of both feet | Auspicious symbol of married sovereignty worn by all consecrated Devīs |

#### Section II: Sculptural Application
In masterworks of the Chola period, sthapatis meticulously chiseled away the wax behind the *Keyūras* and *Kaṅkaṇas* to ensure they appear as freestanding jewelry resting lightly on divine skin, rather than fused bands.

Source: Mayamata; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati; South Indian Bronzes, C. Sivaramamurti."""
    },
    {
        "id": "pl_primer_036",
        "study_id": "s_primer_029",
        "title": "Panchaloha Primer #29: Vastra — Sacred Drapery, Lower Garments & Kucabandha",
        "caption": "Sacred textiles and girdles: breast-bands (Kucabandha), stomach-bands (Udarabandha), cross-belts (Cannavīra), and lower drapes (Antarīya).",
        "text": """### Panchaloha Primer #29: Vastra — Sacred Drapery, Lower Garments & Kucabandha

The delineation of clothing (*Vastra*) in *Pañcaloha* bronzes is characterized by transparent realism. The bronze garment clings tightly to the divine body, revealing underlying muscular modeling while displaying intricate engraved textile motifs, borders, and cascading pleats.

#### Section I: Canonical Bands and Girdles

| Garment / Band | Sanskrit Term | Anatomical Course | Symbolic Function |
| :--- | :--- | :--- | :--- |
| **Breast-Band** | **Kucabandha** | Tight horizontal band worn across the breasts | Worn by unmarried goddesses, warrior forms (Durgā), and consecrated queens |
| **Stomach-Band** | **Udarabandha** | Flat ornamental ribbon secured just above the navel | Demarcates the chest (*Hṛdaya*) from the abdomen (*Udara*); worn by male divinities |
| **Cross-Belt** | **Cannavīra** | Crossed straps traversing shoulders and chest in an X-pattern | The military breastplate of valor; worn by warriors (Rāma, Skanda) and great Devīs |
| **Waist Girdle** | **Kaṭisūtra / Mekhalā** | The central belt securing the lower garment | Embellished with the *Simhamukha* lion clasp and looping festoons (*Urudāma*) |
| **Upper Cloth** | **Uttarīya** | Fine silk sash draped across shoulders | Floats freely in graceful side loops or hangs vertically along the flanks |
| **Lower Garment** | **Antarīya / Antaravāsa** | Draped around hips down to ankles or mid-thigh | Pleated silk dhoti (*Vēṣṭi*) or sari adorned with geometric wave patterns |

#### Section II: Dynastic Textile Styling
* **Pallava Era:** Drapery is thick, smooth, and naturalistic, falling in heavy, relaxed folds with a broad side-sash loop.
* **Early Chola Era:** Fabric becomes transparent and gossamer-thin, adorned with delicate incised floral stars, terminating in symmetrical swallow-tail pleats.
* **Vijayanagara Era:** Textiles become stiff, formal, and heavily textured, featuring crisp zigzag fan-folds that project rigidly from the thighs.

Source: Kāśyapa Śilpa Śāstra; South Indian Bronzes, C. Sivaramamurti; Mayamata."""
    },
    {
        "id": "pl_primer_037",
        "study_id": "s_primer_030",
        "title": "Panchaloha Primer #30: Ābharaṇa & Vastra — Integrated Master Ornamental Analysis",
        "caption": "Comprehensive master anatomical correlation of all sacred ornaments and textiles from crown to toe across classical South Indian icons.",
        "text": """### Panchaloha Primer #30: Ābharaṇa & Vastra — Integrated Master Ornamental Analysis

This master synthesis correlates the full spectrum of canonical adornments (*Ābharaṇa*) and sacred textiles (*Vastra*) across the vertical anatomy of classical South Indian *Pañcaloha* icons, providing an exhaustive reference for connoisseurs and conservators.

#### Section I: Anatomical Top-to-Base Adornment Matrix

| Bodily Region | Ornaments (*Ābharaṇa*) | Textiles & Girdles (*Vastra*) |
| :--- | :--- | :--- |
| **Head & Crown** | *Śikhāmaṇi* (crest gem), *Ratnapaṭṭa* (brow band), *Mukha-maṇi* (central jewel) | *Kirīṭamakuṭa*, *Karaṇḍamakuṭa*, *Jaṭāmakuṭa*, *Keśabandha* |
| **Ears & Forehead** | *Makara-kuṇḍala*, *Patra-kuṇḍala*, *Śaṅkhapatra*, *Karṇapuṣpa* (ear-flower) | *Alaka-cūḍaka* (temple ringlets), *Bhramaraka* (brow curls) |
| **Throat & Neck** | *Kaṇṭhī* (tight choker), *Upagrīva* (collar band), *Graiveyaka* (broad torque) | Fine folded neck-cloth ribbons |
| **Chest & Shoulders** | *Hāra* (pearl strand), *Skandamālā* (shoulder festoons), *Śrīvatsa* (chest emblem) | *Yajñopavīta* (sacred cord), *Kucabandha* (breast-band), *Cannavīra* (cross-belt) |
| **Arms & Hands** | *Keyūra* / *Aṅgada* (armlets), *Kaṅkaṇa* / *Valaya* (wristlets), *Aṅgulīyaka* (rings) | *Uttarīya* (flowing upper sash loop) |
| **Abdomen & Waist** | *Udarabandha* (stomach ribbon), *Kaṭisūtra* (waist cord), *Simhamukha* (lion clasp) | *Kaṭibandha* (waist sash), cascading side bows with swallow-tail ends |
| **Hips & Thighs** | *Mekhalā* (hip girdle), *Urudāma* (thigh pearl loops), *Pralamba-hāra* (pendants) | *Antarīya* / *Antaravāsa* (lower garment with incised patterns) |
| **Feet & Pedestal** | *Pādasaras* (instep chain), *Pādavalaya* (foot torque), *Pādāṅgulīya* (toe rings) | Pleated central sash fold (*Hastisauṇḍika* / elephant-trunk fold) touching base |

#### Section II: Aesthetic Principles of Balance
In canonical sculpture, no ornament is placed randomly. The jewelry frames the anatomical transition zones—neck to chest, bicep to forearm, waist to hips—highlighting the spiritual rhythm (*Chandas*) of the bronze.

Source: Kāśyapa Śilpa Śāstra; Mānasāra; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_primer_038",
        "study_id": "s_primer_031",
        "title": "Panchaloha Primer #31: Aṅga-bhāva — Emotional Expression & Divine Stance",
        "caption": "The science of sacred emotional aesthetics (Aṅga-bhāva) expressing the nine classical Rasas through bodily disposition and stance.",
        "text": """### Panchaloha Primer #31: Aṅga-bhāva — Emotional Expression & Divine Stance

In Indian sacred aesthetics, bodily posture and facial expression are united in the science of **Aṅga-bhāva** (bodily manifestation of emotional states). Derived from Bharata Muni’s *Nāṭya Śāstra* and adapted for temple metallurgy by the *Śilpa Śāstras*, an icon must radiate one or more of the nine classical sentiments (**Navarasas**).

#### Section I: The Nine Rasas in Sacred Bronzes

| Sentiment (*Rasa*) | Emotional Essence | Sculptural Posture & Demeanor | Iconic Examples |
| :--- | :--- | :--- | :--- |
| **Śānta** | Transcendent Peace & Stillness | Perfect vertical balance (*Samabhaṅga*), meditative eyes, gentle inward smile | Yoga Dakṣiṇāmūrti, Buddha, Tīrthaṅkaras |
| **Śṛṅgāra** | Aesthetic Love & Divine Beauty | Graceful *Tribhaṅga* curve, soft glances, hand holding a blooming lotus | Veṇugopāla, Pārvatī, Śrī Devī |
| **Karuṇā** | Divine Compassion & Grace | *Varada* and *Abhaya* gestures, head tilted gently downward toward devotees | Somāskanda, Kodandarāma, Avalokiteśvara |
| **Vīra** | Heroic Valor & Righteous Might | Firm upright stance (*Vīrāsana*), shoulders squared, weapons held ready | Rāma victorious, Durgā, Skanda |
| **Raudra** | Cosmic Wrath & Fury | Dynamic lunging stance (*Ālīḍhāsana*), bulging round eyes, flaming locks | Narasiṃha disemboweling Hiraṇyakaśipu, Bhairava |
| **Bhayānaka** | Terror-Inspiring Awe | Fierce posture, sharp fangs, wielding severed heads and skull cups | Kālī, Cāmuṇḍā, Vīrabhadra |
| **Adbhuta** | Cosmic Wonder & Awe | Upraised hands, wide eyes (*Vismaya Mudrā*), expanded chest | Trivikrama stepping across the cosmos |
| **Hāsya** | Joyful Humor & Merriment | Rotund bellies, playful postures, broad cheerful smiles | Gaṇapati, Pramatha-gaṇas |
| **Bībhatsa** | Transcendence of Carnal Form | Emaciated ascetic limbs, protruding ribs, intense inward devotion | Kāraikkāl Ammaiyār |

#### Section II: The Inner Life of the Bronze (*Prāṇa*)
A sacred bronze is considered artistically alive only when the sthapati infuses it with **Prāṇa** (cosmic breath). This is achieved through the subtle outward swell of the chest and thighs, suggesting that the solid bronze figure is gently inhaling the primordial breath of life.

Source: Nāṭya Śāstra; Kāśyapa Śilpa Śāstra; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },
    {
        "id": "pl_primer_039",
        "study_id": "s_primer_032",
        "title": "Panchaloha Primer #32: Aṅga (Part 1) — Śiras (The Head & Cranial Dimensions)",
        "caption": "Iconometric canons of the primary limb (Aṅga): the head (Śiras), cranial curvature, forehead proportions, and the egg-contour canon.",
        "text": """### Panchaloha Primer #32: Aṅga (Part 1) — Śiras (The Head & Cranial Dimensions)

In classical iconometry, the human body is subdivided into major primary limbs (**Aṅgas**), secondary subsidiary limbs (**Pratyaṅgas**), and minute features (**Upāṅgas**). Among the Aṅgas, the head (**Śiras**) is paramount, functioning as the fundamental module (*Tāla*) governing the entire image.

#### Section I: Canonical Proportions of the Cranium and Face

| Cranial / Facial Segment | Canonical Measurement (Aṅgulas) | Sculptural Guidance |
| :--- | :--- | :--- |
| **Total Height of Head** | 16 Aṅgulas | From the base of the chin (*Cibuka*) to the crown finial (*Uṣṇīṣa*) |
| **Face Length (*Mukha-māna*)** | 12 Aṅgulas | Standard 1 Tāla: hairline (*Keśānta*) to chin base |
| **Forehead Height (*Lalāṭa*)** | 4 Aṅgulas | Hairline to eyebrow center (*Bhrū-madhya*) |
| **Nose Length (*Nāsikā*)** | 4 Aṅgulas | Eyebrow center to nose tip (*Nāsāgra*) |
| **Lower Face Height** | 4 Aṅgulas | Nose tip to chin base (*Cibuka*) |
| **Face Width (*Mukha-vistāra*)** | 12 Aṅgulas | Across the earlobes; forms a perfect 12 × 12 modular square |

#### Section II: The Egg-Contour Canon (*Kukkuṭāṇḍākāra*)
*Śilpa Śāstras* specify that the divine countenance must not be circular or square, but sculpted in the likeness of a bird's egg (**Kukkuṭāṇḍākāra** / hen's egg form):
* Broad and gently domed across the cranial vault.
* Tapering organically through the jawline toward a softly rounded, firm chin.
* Radiating unblemished serenity, devoid of mortal stress wrinkles.

Source: Kāśyapa Śilpa Śāstra; Mānasāra; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    },
    {
        "id": "pl_primer_040",
        "study_id": "s_primer_033",
        "title": "Panchaloha Primer #33: Aṅga (Part 2) — Madhya Deha (Torso, Chest & Pelvic Proportions)",
        "caption": "Canonical dimensions of the central torso (Madhya Deha): broad chest (Uraḥ), lion-waist (Siṃhakaṭi), and tripartite pelvic folds (Trivali).",
        "text": """### Panchaloha Primer #33: Aṅga (Part 2) — Madhya Deha (Torso, Chest & Pelvic Proportions)

The central body (**Madhya Deha** / Torso) extends from the base of the neck (*Gala*) to the pubic crest (*Medhra*). Comprising three equal 12-Aṅgula tiers totaling 36 Aṅgulas, it embodies the physical strength, vital breath, and sovereign majesty of the deity.

#### Section I: The Three Tiers of the Torso

| Torso Division | Span in Aṅgulas | Anatomical Boundaries | Diagnostic Canonical Markers |
| :--- | :--- | :--- | :--- |
| **Upper Torso (Chest / Uraḥ)** | 12 Aṅgulas | Clavicle base (*Jatru*) to heart/nipple line (*Hṛdaya-sūtra*) | Broad, muscular chest expanding with vital breath (*Prāṇa*); nipple centers placed 8 Aṅgulas apart |
| **Middle Torso (Stomach / Udara)** | 12 Aṅgulas | Nipple line to the navel center (*Nābhi*) | Gentle inward taper; navel sculpted as an auspicious clockwise vortex (*Dakṣiṇāvarta*) |
| **Lower Torso (Pelvis / Kaṭi)** | 12 Aṅgulas | Navel center to the pubic crest (*Medhra*) | Demarcated by the *Kaṭisūtra* belt and the firm horizontal abdominal shelf |

#### Section II: The Canonical Metaphors (*Upamānas*)
In traditional sculpture, anatomy is guided by organic poetic similes:
* **The Lion's Waist (*Siṃha-kaṭi*):** The male divine torso tapers powerfully like that of a regal Asiatic lion, broad across the chest and lean across the waist.
* **The Damaru Contour:** In dynamic dancing figures, the torso curves inward like the waist of an hourglass drum (*Ḍamaru*).
* **The Three Folds (*Trivali*):** In feminine Devī figures, the abdomen above the navel displays three delicate horizontal skin folds, praised by Sanskrit poets as ripples formed by the river of beauty.

Source: Kāśyapa Śilpa Śāstra; Mayamata; Indian Sculpture & Iconography, Dr. V. Ganapati Sthapati."""
    }
]

# ==============================================================================
# MYTHICS (SERIES 5) — BATCH 5 (PLATES 33 TO 40)
# ==============================================================================
MYTHICS_BATCH5 = [
    {
        "id": "pl_mythics_033",
        "study_id": "s_mythics_030",
        "title": "Mythics #30: Menakā (The Enchanting Celestial Apsaras)",
        "caption": "The celebrated celestial nymph Menakā, dispatched by Indra to test Sage Viśvāmitra; mother of Śakuntalā and embodiment of lyrical dance.",
        "text": """### Mythics #30: Menakā (The Enchanting Celestial Apsaras)

In Hindu mythology, **Menakā** is celebrated as one of the most enchanting and radiant of the celestial water maidens (**Apsarases**) dwelling in Indra’s heavenly realm of *Svarga*. Born from the Churning of the Ocean (*Samudra Manthana*) or created directly by Brahmā, she represents the pinnacle of lyrical beauty, seductive charm, and divine dance.

#### Section I: The Viśvāmitra Legend
Menakā’s most famous Puranic episode involves Sage **Viśvāmitra**:
1. Alarmed by Viśvāmitra’s severe austerities (*Tapas*), which threatened to eclipse the heavens, Indra dispatched Menakā to break his meditation.
2. Descending to the sage’s lakeside hermitage, Menakā danced as the celestial breeze gently parted her diaphanous silk garments.
3. Enchanted by her divine grace, Viśvāmitra broke his decade-long vow. From their union was born **Śakuntalā**, the celebrated heroine of the *Mahābhārata* and Kālidāsa's masterpiece, who became the mother of Emperor Bharata.

#### Section II: Iconographic Portrayal in Temple Art
In South Indian temple friezes and brackets:
* **Bodily Form:** Sculpted in pronounced *Tribhaṅga* (three-fold flexion), with a slender waist, rounded hips, and billowing celestial drapery (*Uttarīya*).
* **Gestures:** Hands poised in classical *Nāṭya* mudrās—holding the edge of her fluttering sari, adjusting a jewel on her brow, or playing with an auspicious lotus flower.
* **Ornamentation:** Bedecked with fine pearl festoons (*Muktāhāra*), bell-anklets (*Mañjīra*), and an elaborate chignon (*Dhammilla*) adorned with jasmine blossoms.

Source: Mahābhārata; Kālidāsa’s Abhijñāna Śākuntalam; Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao."""
    },
    {
        "id": "pl_mythics_034",
        "study_id": "s_mythics_031",
        "title": "Mythics #31: Mūṣaka / Ākhu (The Sacred Rodent Mount of Gaṇapati)",
        "caption": "The sacred mouse mount (Mūṣaka/Ākhu) of Lord Gaṇeśa, representing restless desire and stealth subdued beneath divine wisdom.",
        "text": """### Mythics #31: Mūṣaka / Ākhu (The Sacred Rodent Mount of Gaṇapati)

The **Mūṣaka** (or *Ākhu*, the mouse or field shrew) is the consecrated mount (*Vāhana*) of Lord **Gaṇeśa** (Gaṇapati). Despite the humorous visual contrast between the colossal elephant-headed deity and the diminutive rodent, their union embodies profound Agamic and philosophical truths.

#### Section I: Mythological Origin: The Subjugation of Krauñca
According to the *Gaṇeśa Purāṇa*:
1. The celestial Gandharva **Krauñca** accidentally stepped on the foot of Sage Vāmadeva in Indra's assembly.
2. The enraged sage cursed him to become a colossal, destructive rodent that burrowed through the earth, destroying hermitages and gnawing crops.
3. Arriving at the hermitage of Sage Parāśara where young Gaṇeśa was dwelling, the monstrous rodent created havoc.
4. Gaṇeśa cast his unerring golden noose (**Pāśa**), catching the rodent around its neck and subduing its destructive fury.
5. Humbled, the creature begged for forgiveness and surrendered, becoming the Lord's eternal mount.

#### Section II: Iconographic Placement
In South Indian *Pañcaloha* bronzes:
* **The Pedestal Mount:** The Mūṣaka is sculpted seated upon the *Padmapīṭha* directly in front of or beside Gaṇeśa, looking upward in adoration.
* **Attributes:** Holds a sweet sweetmeat (**Modaka**) or jewel between its tiny forepaws, nibbling with devotion.
* **Processional Icons:** In temple chariot festivals, Gaṇeśa’s processional car is preceded by a large silver or bronze Mūṣaka.

#### Section III: Philosophical Symbolism
The mouse is an animal of nocturnal darkness that burrows underground, capable of gnawing through solid obstacles, symbolizing the stealthy, gnawing desires of the human ego (*Ahaṅkāra*). By riding atop the mouse, Gaṇapati demonstrates that spiritual wisdom effortlessly tames the hidden passions of the subconscious mind.

Source: Gaṇeśa Purāṇa; Mudgala Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_035",
        "study_id": "s_mythics_032",
        "title": "Mythics #32: Muyalaka / Apasmāra-Puruṣa (The Dwarf of Spiritual Ignorance)",
        "caption": "The demonic dwarf Muyalaka (Apasmāra) crushed beneath Śiva Naṭarāja's right foot, holding a cobra and gazing upward in grateful redemption.",
        "text": """### Mythics #32: Muyalaka / Apasmāra-Puruṣa (The Dwarf of Spiritual Ignorance)

In Tamil Śaiva traditions, **Muyalakan** (the Tamil equivalent of the Sanskrit **Apasmāra-Puruṣa**) is the demonic dwarf representing spiritual amnesia, mortal ignorance, and cosmic inertia. He is immortalized in South Indian sacred bronzes lying pinned beneath the right foot of **Śiva Naṭarāja** in the *Ānanda Tāṇḍava* (Cosmic Dance of Bliss).

#### Section I: Iconographic Anatomy of Muyalakan
In Chola master bronzes (e.g., Chidambaram, Tiruvalangadu):
* **Physique:** Sculpted as a dwarf lying prone upon the lotus pedestal (*Padmapīṭha*), his back bent under the weight of the dancing Lord's foot.
* **Attributes:**
  - Holds a venomous cobra (*Sarpa*) in his left hand, which curls harmlessly around his wrist.
  - Right hand raised in *Añjali* or gesturing in awe.
* **Countenance:** Unlike grotesque Western demonic figures, Muyalakan does not grimace in agony; rather, he looks upward into Śiva’s serene face, bearing a peaceful, blissfully reconciled smile as the heavy foot dispels his existential ignorance.

#### Section II: Philosophical Necessity of His Preservation
In Śaiva Siddhānta philosophy, Apasmāra-Muyalaka is never destroyed or killed by Śiva:
* If spiritual ignorance were permanently annihilated, cosmic creation, individual free will, and the cycle of karmic learning would cease to exist.
* Therefore, Śiva keeps Muyalakan perpetually subdued beneath his planted right foot (**Sthita-pāda**), neutralizing his poison while using him as the solid launching pad from which his left foot (**Kuñcita-pāda**) kicks upward, offering eternal liberation (*Mokṣa*) to humanity.

Source: Tirumandiram; Śiva Purāṇa; Elements of Hindu Iconography, T.A. Gopinatha Rao; South Indian Bronzes, C. Sivaramamurti."""
    },
    {
        "id": "pl_mythics_036",
        "study_id": "s_mythics_033",
        "title": "Mythics #33: Nāgas (Sacred Serpent Stones & Chthonic Guardians)",
        "caption": "The sacred serpent stones (Nāga-kallu) consecrated beneath sacred trees for fertility, agricultural prosperity, and subterranean balance.",
        "text": """### Mythics #33: Nāgas (Sacred Serpent Stones & Chthonic Guardians)",

In South Indian folk and Agamic religion, the veneration of **Nāgas** (serpent deities) is one of the most ancient continuous traditions. Consecrated across thousands of village groves and temple tanks, stone serpent slabs known as **Nāga-kallu** are installed beneath the sacred intertwined shade of the Peepal (*Aśvattha*) and Neem (*Vēppam*) trees.

#### Section I: Canonical Typology of Nāga-Kallu Stones

| Form | Tamil / Sanskrit Term | Visual Representation | Spiritual Connotation |
| :--- | :--- | :--- | :--- |
| **Theriomorphic Cobra** | **Eka-phaṇa / Bahu-phaṇa** | Single, three, five, or seven-hooded rearing cobra (*Phana*) | Guardian of subterranean water springs and subterranean gold |
| **Entwined Mating Serpents** | **Nāga-Nāginī / Dampati** | Two serpents coiling together in caduceus-like union | Consecrated by childless couples for fertility, healthy progeny, and long marriage |
| **Anthropo-Zoomorphic** | **Nāga-deva** | Human torso from the waist up, serpent hoods above head, coiled snake lower body | Demigod protector installed along sacred boundaries |

#### Section II: Rites of Consecration (*Nāga-Pratiṣṭhā*)
The installation of a Nāga stone requires rigorous Agamic rituals:
1. The stone slab is immersed in water for six months to cool its chthonic heat (*Jalādhivāsa*).
2. Consecrated through the chanting of the *Sarpa-sūkta* and bathed in milk and turmeric.
3. Installed under the sacred married trees, receiving daily offerings of milk, eggs, and vermilion.

While stone carvings are universal across South India, cast *Pañcaloha* bronze images of independent Nāgas are exceptionally rare, preserved primarily as processional hoods or temple altar guardians.

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_037",
        "study_id": "s_mythics_034",
        "title": "Mythics #34: Nāgadeva & Nāginī (The Anthropo-Zoomorphic Serpent Divinities)",
        "caption": "The divine serpent demigods depicted with human torso above the navel and coiled serpent coils below, codified in the Aṃśumadbhedāgama.",
        "text": """### Mythics #34: Nāgadeva & Nāginī (The Anthropo-Zoomorphic Serpent Divinities)

While ordinary serpents are depicted theriomorphically, **Nāgadeva** (male) and **Nāginī** (female) are exalted serpent divinities worshipped in their own right. The *Aṃśumadbhedāgama* and *Śilparatna* provide comprehensive iconographic canons for sculpting these semi-divine guardians.

#### Section I: Canonical Iconographic Canon (*Śilparatna*)
The *Śilparatna* prescribes the exact anatomical bifurcation:
* **Above the Navel (*Nābher ūrdhvaṃ narakṛtiḥ*):** The form must be completely human—a youthful, handsome male (*Nāga*) or graceful female (*Nāginī*), crowned with a jewel-encrusted *Kirīṭamakuṭa* and adorned with divine necklaces.
* **Below the Navel (*Sarpākāraṃ adho-bhāgam*):** The form transforms seamlessly into thick, glistening serpentine coils resting upon the pedestal.
* **The Celestial Canopy (*Mastake bhoga-maṇḍalam*):** Above the head flares a majestic cobra canopy consisting of three, five, seven, or nine splayed hoods, each hood displaying a split tongue (*Dvi-jihvā*).

#### Section II: Hand Attributes and Stance
* **Two-Armed Form:**
  - Right hand: Holds a sharp sword (*Khaḍga*) or gestures in the *Abhaya Mudrā* of protection.
  - Left hand: Holds a defensive shield (*Kheṭaka*) or gestures in the *Varada Mudrā* of grace.
* **Four-Armed Form:** Upper hands hold the sacred conch (*Śaṅkha*) and water pot (*Kamaṇḍalu*), while lower hands rest in supplication (*Añjali Mudrā*).

#### Section III: Sanctuary Guardianship
In monumental temple architecture, pairs of Nāgadeva and Nāginī flank sanctum doorways and cave temples (as at Badami and Ellora), guarding the subterranean threshold between mortal earth and the divine realms.

Source: Aṃśumadbhedāgama; Śilparatna; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_038",
        "study_id": "s_mythics_035",
        "title": "Mythics #35: Nakula (The Sacred Mongoose Spitting Jewels)",
        "caption": "The sacred mongoose attribute of Kubera and Jambhala, spitting pearls and precious gems to shower devotees with prosperity.",
        "text": """### Mythics #35: Nakula (The Sacred Mongoose Spitting Jewels)

In classical Hindu, Buddhist, and Jain iconography, the **Nakula** (mongoose / ichneumon) is the sacred companion and attribute of deities presiding over wealth, subterranean treasures, and prosperity—most notably **Kubera** (the King of Yakṣas) and **Jambhala**.

#### Section I: The Miracle of Jewel-Spitting (*Ratna-Vamanī*)
In temple bronzes and stone friezes:
* The mongoose is clutched in Kubera's left hand or rests peacefully beside his foot.
* Sculpted with its mouth opened wide, actively vomiting a continuous cascade of pearls, gems, and gold coins (*Ratna-vamanī*) into a jewel-vessel (*Nidhi-kumbha*) placed on the floor.
* Devotees worship this iconographic form to receive spiritual and material abundance.

#### Section II: Zoological and Mythological Rationale
Why was the humble mongoose elevated into a dispenser of celestial riches?
1. **Subterranean Foraging:** Mongooses live in deep underground burrows, naturally associating them with the hidden treasures of the earth (*Nidhi*).
2. **Mastery Over Serpents:** In Indian lore, serpents (*Nāgas*) are the greedy guardians of subterranean jewel caches. The mongoose, possessing natural immunity and agility to slay serpents, extracts the jewels from their grasp and generously distributes them to humanity.

#### Section III: Association with Kubera's Vāhana
While Kubera's primary mount is often specified as **Nara** (a human being, hence his title *Naravāhana*), his personal purse or pet attribute is universally the jewel-spitting mongoose, cast in solid bronze with exquisite descriptive fidelity.

Source: Encyclopedia of Indian Iconography, Prof. S.K. Ramachandra Rao; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_039",
        "study_id": "s_mythics_036",
        "title": "Mythics #36: Nandi (The Divine Bull Mount & Chief Gatekeeper of Śiva)",
        "caption": "The sacred white bull mount (Vṛṣabha-vāhana) and chief gatekeeper of Śiva, embodiment of supreme unblinking devotion.",
        "text": """### Mythics #36: Nandi (The Divine Bull Mount & Chief Gatekeeper of Śiva)

**Nandi** (the Joyous One) is the beloved sacred white bull, chief of Śiva’s divine retinue (*Gaṇas*), and primary door-guardian (*Dvārapālaka*) of Mount Kailāsa. So exalted is his status that texts declare him to be a second manifestation of Śiva himself (*Dvitīyam iva Śaṅkaram*).

#### Section I: Mythological Roles and Transmission of Dance
1. **The Origin of Tāṇḍava:** Nandi is closely identified with the ancient Sage **Taṇḍu**, whom Śiva instructed in the martial, cosmic male dance; Taṇḍu subsequently transmitted the principles of **Tāṇḍava** to Bharata Muni for the *Nāṭya Śāstra*.
2. **The Chief Sentinel:** Stationed directly facing the sanctum doorway, no being—human or divine—can enter the presence of Śiva without Nandi's prior permission.

#### Section II: Iconographic Representations
In South Indian sacred architecture and bronzes, Nandi appears in two distinct forms:
* **Recumbent Bull (*Vṛṣabha*):**
  - Sculpted as a majestic hump-backed zebu bull (*Bos indicus*) reclining peacefully on a raised pedestal.
  - Adorned with bells, flower garlands, pearl necklaces, and an embroidered back-saddle (*Kūbarā*).
  - Positioned in the **Nandi-maṇḍapa** directly aligned with the central *Śivaliṅga*, gazing with unblinking devotion (*Dṛṣṭi*) through the open doorway.
* **Anthropo-Zoomorphic Bull-Faced Deity (*Adhikāra-Nandi*):**
  - Standing four-armed deity with a radiant human or bull face, holding the axe (*Paraśu*) and antelope (*Mṛga*), with front hands folded in *Añjali Mudrā*.

#### Section III: The Lesson of Unblinking Surrender
Nandi’s calm, unmoving gaze toward the Liṅga represents the perfected mind: free of distractions, eternally centered on divine consciousness, waiting patiently for the Lord’s silent command.

Source: Śiva Purāṇa; Kāśyapa Śilpa Śāstra; South Indian Bronzes, C. Sivaramamurti; Elements of Hindu Iconography, T.A. Gopinatha Rao."""
    },
    {
        "id": "pl_mythics_040",
        "study_id": "s_mythics_037",
        "title": "Mythics #37: Pāñcajanya (The Sacred Conch Shell of Kṛṣṇa-Viṣṇu)",
        "caption": "The primordial conch shell Pāñcajanya won from the sea-demon Pañcajana, emitting the cosmic sound of victory in Viṣṇu's upper left hand.",
        "text": """### Mythics #37: Pāñcajanya (The Sacred Conch Shell of Kṛṣṇa-Viṣṇu)

**Pāñcajanya** is the celebrated cosmic conch shell (*Śaṅkha*) of Lord Viṣṇu and Śrī Kṛṣṇa. Held in the deity's upper left hand in the *Kartarīmukha* gesture, its blare heralds the dawn of cosmic righteousness (*Dharma*) and shatters the hearts of demonic forces.

#### Section I: The Puranic Origin in the Bhagavata Purāṇa
The legend of Pāñcajanya is recounted in the *Śrīmad Bhāgavatam*:
1. While completing their sacred studies at the gurukula of Sage Sāndīpani in Avanti, Kṛṣṇa and his brother Balarāma requested what gift they could offer as teacher's fee (*Guru-dakṣiṇā*).
2. The grieving preceptor asked for the restoration of his beloved young son, who had drowned while bathing in the ocean at Prabhāsa-tīrtha.
3. Kṛṣṇa marched to the sea and confronted Varuṇa, learning that the boy had been swallowed by the dreaded demon **Pañcajana**, who dwelt inside an enormous marine conch in the ocean depths.
4. Kṛṣṇa plunged into the abyss, slew the demon, and rescued his guru's son from the realm of Yama.
5. From the carcass of the demon, Kṛṣṇa took the magnificent spiraling conch shell, which was ever after celebrated as **Pāñcajanya** ("born of Pañcajana").

#### Section II: Iconographic Attributes & Worship
* **In Pañcaloha Bronzes:** Held vertically between the index and middle fingers, adorned with graceful flame finials (*Jvālā*) and fluttering silk ribbons (*Paṭṭa*).
* **The Sacred Triad (*Nāmam*):** In South Indian Śrīvaiṣṇava tradition, the Śaṅkha, Cakra, and upright forehead mark (*Ūrdhvapuṇḍra*) form the supreme sacred triad, cast in gleaming bronze and installed above doorways and temple gopurams.
* **Primordial Sound (*Śabda-Brahma*):** When blown, Pāñcajanya resonates with the sacred syllable **OṂ**, awakening dormant souls from the slumber of cosmic illusion.

Source: Bhāgavata Purāṇa; Mahābhārata; Elements of Hindu Iconography, T.A. Gopinatha Rao; South Indian Bronzes, C. Sivaramamurti."""
    }
]

def curate_batch5():
    print("Beginning curation of Batch 5 (Plates 33 to 40) for Panchaloha Primer and Mythics...\n")
    
    # -------------------------------------------------------------------------
    # Phase 1: PostgreSQL Update
    # -------------------------------------------------------------------------
    print("--- Phase 1: Updating PostgreSQL ---")
    pg_conn = get_db()
    
    for plate in PRIMER_BATCH5:
        pg_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [PG - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH5:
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
    
    for plate in PRIMER_BATCH5:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Primer] {plate['id']}: {plate['title']}")
        
    for plate in MYTHICS_BATCH5:
        duck_conn.execute("""
            UPDATE study_slides
            SET slide_title = ?, caption = ?, cleaned_text = ?
            WHERE id = ?
        """, (plate["title"], plate["caption"], plate["text"], plate["id"]))
        print(f"  [DuckDB - Mythics] {plate['id']}: {plate['title']}")
        
    duck_conn.close()
    print("DuckDB updates committed successfully!\n")
    print("Batch 5 curation complete for both series!")

if __name__ == "__main__":
    curate_batch5()
