// ============================================================================
// INDIAN ICONOGRAPHY ARCHIVES — USING THE ARCHIVES & FAQ SINGLE SOURCE OF TRUTH
// Version 1.0 · 01 December 2026
// Zero backend CMS dependency · Zero archival/API calls on FAQ search
// ============================================================================

(function () {
  "use strict";

  const FAQ_CATEGORIES = [
    { id: "general-research", title: "General & Research", order: 1 },
    { id: "search-navigation", title: "Search & Navigation", order: 2 },
    { id: "membership-access", title: "Membership & Access", order: 3 },
    { id: "downloads-usage", title: "Downloads & Usage Rights", order: 4 },
    { id: "payments-refunds", title: "Payments, Cancellation & Refunds", order: 5 },
    { id: "account-support", title: "Account & Technical Support", order: 6 },
    { id: "research-integrity", title: "Research Integrity & Contributions", order: 7 },
  ];

  // All 49 published FAQ records (strictly omitting deferred Courses & Quiz)
  const FAQ_RECORDS = [
    // ── 1. General & Research (8) ───────────────────────────────────────────
    {
      id: "faq-01", num: "01", category: "general-research", published: true, revised: "2026-12-01",
      question: "What is the Indian Iconography Archives?",
      answer: "A growing digital research corpus dedicated to documenting, preserving and making traditional Indian iconography accessible through illustrated studies, photographs, concise descriptions and references.",
      keywords: ["about", "corpus", "five metal masonry", "indian iconography", "overview"],
    },
    {
      id: "faq-02", num: "02", category: "general-research", published: true, revised: "2026-12-01",
      question: "Who is the Archives intended for?",
      answer: "Students, scholars, researchers, practitioners, artists and anyone interested in understanding Indian iconography. No specialist background is necessary to begin exploring.",
      keywords: ["audience", "students", "scholars", "beginners", "artists", "researchers"],
    },
    {
      id: "faq-03", num: "03", category: "general-research", published: true, revised: "2026-12-01",
      question: "What is an archival plate?",
      answer: "An individual visual research unit, typically combining illustrations or photographs with concise iconographic information and references where available.",
      keywords: ["plate", "slide", "illustration", "visual unit", "record"],
    },
    {
      id: "faq-04", num: "04", category: "general-research", published: true, revised: "2026-12-01",
      question: "What are the sources used in the iconographic studies?",
      answer: "Traditional texts, scholarly books, articles, research papers, field documentation and insights from scholars, sthapatis and artisans inform the studies. Consult each plate for its specific references.",
      keywords: ["sources", "bibliography", "sthapati", "artisans", "field documentation", "references"],
    },
    {
      id: "faq-05", num: "05", category: "general-research", published: true, revised: "2026-12-01",
      question: "Are the studies based on traditional silpa-sastra texts?",
      answer: "Traditional silpa-sastra texts are an important source, alongside other textual traditions, scholarly literature and sculptural evidence. The sources vary by study.",
      keywords: ["shilpa shastra", "silpa-sastra", "agamas", "kashyapa", "mayamata", "manasara", "texts"],
    },
    {
      id: "faq-06", num: "06", category: "general-research", published: true, revised: "2026-12-01",
      question: "How frequently is new content added?",
      answer: "The corpus grows as research and documentation progress. There is no fixed publication schedule or guaranteed completion date for individual studies.",
      keywords: ["updates", "schedule", "new plates", "frequency", "roadmap"],
    },
    {
      id: "faq-07", num: "07", category: "general-research", published: true, revised: "2026-12-01",
      question: "What is the difference between Completed and Ongoing studies?",
      answer: "Completed indicates the authored study is complete; Ongoing indicates research or publication is continuing. Digital availability may differ from research completion status.",
      keywords: ["completed", "ongoing", "status", "availability", "upcoming"],
    },
    {
      id: "faq-08", num: "08", category: "general-research", published: true, revised: "2026-12-01",
      question: "Is the Archives a devotional or an academic resource?",
      answer: "The Archives is intended for education, documentation and research. Its focus is iconographic form, terminology, textual context and sculptural traditions rather than devotional instruction.",
      keywords: ["academic", "devotional", "education", "research", "purpose"],
    },

    // ── 2. Search & Navigation (7) ──────────────────────────────────────────
    {
      id: "faq-09", num: "09", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "How do I search across different iconographic studies?",
      answer: "Enter a term in Search the Archives and select All Iconographic Studies to search across published records. Use the study filter to narrow results.",
      keywords: ["search", "filter", "all studies", "query", "cross-series"],
      links: [{ label: "Search guide", action: "guide", target: "search" }],
    },
    {
      id: "faq-10", num: "10", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "What is the difference between List View and Visual Search?",
      answer: "List View presents ranked results as a list. Visual Search & Relevance Map presents the same results spatially, with closer nodes indicating stronger relevance. See Using the Archives.",
      keywords: ["list view", "visual search", "relevance map", "spatial", "nodes"],
      links: [{ label: "See Using the Archives", action: "guide", target: "relevance-map" }],
    },
    {
      id: "faq-11", num: "11", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "What does the relevance percentage indicate?",
      answer: "It indicates how closely a record matches the current search. It is not a scholarly accuracy rating or a measure of certainty.",
      keywords: ["relevance", "percentage", "score", "ranking", "tiers"],
      links: [{ label: "Understanding the Relevance Map", action: "guide", target: "relevance-map" }],
    },
    {
      id: "faq-12", num: "12", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "What are iconographic tags?",
      answer: "Tags identify concepts associated with a plate. Selecting a tag opens the Relevance Map in a separate tab to discover related records across the corpus.",
      keywords: ["tags", "taxonomy", "concepts", "related records", "cross-reference"],
      links: [{ label: "Explore using tags", action: "guide", target: "tags" }],
    },
    {
      id: "faq-13", num: "13", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "Can I search using alternate Sanskrit spellings?",
      answer: "Search supports approved spelling and transliteration variants where indexed. If a term yields no results, try another recognised spelling or a broader description.",
      keywords: ["sanskrit", "iast", "diacritics", "transliteration", "spelling", "aliases"],
      links: [{ label: "Searching effectively", action: "guide", target: "effective-search" }],
    },
    {
      id: "faq-14", num: "14", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "What is the difference between Study View and Book View?",
      answer: "Study View lets you browse individual plates and subjects. Book View presents the same study in its original reading sequence. Both respect the same access permissions.",
      keywords: ["study view", "book view", "reader", "bookshelf", "sequence"],
      links: [{ label: "Viewing modes", action: "guide", target: "study-views" }],
    },
    {
      id: "faq-15", num: "15", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "What are Plate Notes?",
      answer: "Structured notes organise information from the original plate to make it easier to read and discover. They are an aid to research; consult the original plate and its references for the authored wording.",
      keywords: ["plate notes", "structured notes", "metadata", "text", "viewer"],
      links: [{ label: "Understanding an archival plate", action: "guide", target: "plate-viewer" }],
    },
    {
      id: "faq-50", num: "50", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "How do I jump directly to a specific plate in a study?",
      answer: "Use the slide-over Study Index (shown as Karana Index in 108 Tāṇḍava, grouped across Sets 1–18). You can open it from the Study View header, the Book View toolbar or on-page overlay, or the Plate Viewer header, then filter by plate number or title to jump straight to that plate—including a directional page-flip in Book View. Member-only plates remain subject to normal membership access.",
      keywords: ["study index", "index", "table of contents", "toc", "jump", "karana index", "plate number", "navigate", "book view"],
      links: [{ label: "Study Index navigation guide", action: "guide", target: "study-views" }],
    },
    {
      id: "faq-51", num: "51", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "How does Dictionary View work inside the Dictionary of Iconography?",
      answer: "Inside the Dictionary of Iconography study, Dictionary View appears alongside Study View and Book View. You can browse alphabetically (A–Z, with empty letters disabled), filter by category, or search across headwords, approved aliases, English meanings, and verbatim definitions. Selecting View source plate opens the original plate with that entry highlighted, while Explore related plates opens the Visual Search & Relevance Map. Member-only dictionary plates remain governed by standard membership access.",
      keywords: ["dictionary", "dictionary view", "glossary", "headword", "source plate", "highlight", "aliases"],
      links: [{ label: "Dictionary View guide", action: "guide", target: "study-views" }],
    },
    {
      id: "faq-52", num: "52", category: "search-navigation", published: true, revised: "2026-12-01",
      question: "What is the difference between clicking an iconographic tag and clicking the small book icon next to it?",
      answer: "Clicking an iconographic tag opens the Visual Search & Relevance Map for that subject as usual. When an authorised authored definition exists in the Dictionary of Iconography, a separate small book icon appears beside the tag—clicking the book icon opens the concise dictionary definition in a popover (desktop) or bottom sheet (mobile) without leaving your current view, with direct links to open the source plate or explore related plates.",
      keywords: ["book icon", "contextual definition", "tag", "popover", "bottom sheet", "dictionary", "relevance map"],
      links: [{ label: "Contextual definitions guide", action: "guide", target: "study-views" }],
    },

    // ── 3. Membership & Access (7) ──────────────────────────────────────────
    {
      id: "faq-16", num: "16", category: "membership-access", published: true, revised: "2026-12-01",
      question: "Can I explore the Archives without a membership?",
      answer: "Yes. Public information and designated open-access material can be explored without a paid membership. Some functionality may require a free account.",
      keywords: ["free", "guest", "without membership", "public", "explore"],
    },
    {
      id: "faq-17", num: "17", category: "membership-access", published: true, revised: "2026-12-01",
      question: "What are Open-Access Plates?",
      answer: "Selected plates made available for viewing without a paid membership. Open access does not imply permission to redistribute or commercially reproduce the material.",
      keywords: ["open access", "free plates", "preview", "public plates"],
    },
    {
      id: "faq-18", num: "18", category: "membership-access", published: true, revised: "2026-12-01",
      question: "What is the difference between Student and Scholar memberships?",
      answer: "The Membership page sets out the current access privileges, eligibility and download rights for each plan. Compare those details before choosing a membership.",
      keywords: ["student", "scholar", "plans", "tiers", "comparison", "eligibility"],
      links: [{ label: "Compare Membership Plans", action: "tab", target: "member" }],
    },
    {
      id: "faq-19", num: "19", category: "membership-access", published: true, revised: "2026-12-01",
      question: "Are monthly and annual memberships available?",
      answer: "Student and Scholar plans are offered in monthly and annual terms. Current fees and applicable taxes are displayed at checkout.",
      keywords: ["monthly", "annual", "billing cycle", "terms", "pricing"],
      links: [{ label: "View Membership & Pricing", action: "tab", target: "member" }],
    },
    {
      id: "faq-20", num: "20", category: "membership-access", published: true, revised: "2026-12-01",
      question: "Can I upgrade my membership?",
      answer: "Contact Archives support for assistance with changing plans. Any available upgrade option, charge or adjustment will be confirmed before purchase.",
      keywords: ["upgrade", "change plan", "switch", "student to scholar"],
      links: [{ label: "Contact Support", action: "mailto", target: "archives@fivemetalmasonry.com" }],
    },
    {
      id: "faq-21", num: "21", category: "membership-access", published: true, revised: "2026-12-01",
      question: "Can international users become members?",
      answer: "International membership is intended for supported countries and payment methods. Select your country of residence and confirm your billing details at checkout to see applicable pricing and taxes.",
      keywords: ["international", "foreign", "global", "country", "overseas", "outside india"],
    },
    {
      id: "faq-22", num: "22", category: "membership-access", published: true, revised: "2026-12-01",
      question: "What happens when my membership expires?",
      answer: "Member-only online access and new restricted downloads cease. Public material remains available. Previously authorised downloads may be retained for personal reference under the Copyright & Usage Policy.",
      keywords: ["expire", "expiry", "renewal", "lapsed", "retain downloads"],
      links: [{ label: "Copyright & Usage Policy", action: "policy", target: "copyright-usage" }],
    },

    // ── 4. Downloads & Usage Rights (8) ─────────────────────────────────────
    {
      id: "faq-23", num: "23", category: "downloads-usage", published: true, revised: "2026-12-01",
      question: "Can I download individual archival plates?",
      answer: "Where permitted by your membership and the rights applicable to the plate, use the available Plate PDF download control. The Membership page describes the current entitlement, including fair-use PDF allowances and On-Demand PDF options.",
      keywords: ["download plate", "single plate", "pdf", "on-demand", "quota"],
      links: [{ label: "Membership & Download Policy", action: "tab", target: "member" }],
    },
    {
      id: "faq-24", num: "24", category: "downloads-usage", published: true, revised: "2026-12-01",
      question: "Can I download complete studies?",
      answer: "Where full-study PDF downloads are offered and included in your plan (or available On-Demand), the relevant download option will be available. Not every study or plan necessarily includes this privilege.",
      keywords: ["complete study", "full study", "series pdf", "download study", "bundle"],
      links: [{ label: "Membership & Download Policy", action: "tab", target: "member" }],
    },
    {
      id: "faq-25", num: "25", category: "downloads-usage", published: true, revised: "2026-12-01",
      question: "What is the resolution of downloadable plates?",
      answer: "The intended archival PDF download standard is 300 DPI where the source supports it, without unnecessary compression. Actual image dimensions and available quality depend on the original asset; check the download details.",
      keywords: ["resolution", "300 dpi", "quality", "print", "pdf quality"],
    },
    {
      id: "faq-26", num: "26", category: "downloads-usage", published: true, revised: "2026-12-01",
      question: "Can I use the material for academic research?",
      answer: "You may read, cite and use material for personal learning and research, subject to the Copyright & Usage Policy, applicable rights and lawful exceptions. Verify primary sources for formal scholarly reliance.",
      keywords: ["academic", "research", "thesis", "paper", "fair use", "learning"],
      links: [{ label: "Copyright & Usage Policy", action: "policy", target: "copyright-usage" }],
    },
    {
      id: "faq-27", num: "27", category: "downloads-usage", published: true, revised: "2026-12-01",
      question: "How should I cite Five Metal Masonry Archives?",
      answer: "Include the credited creator, subject or plate title, study title, plate or entry number, Indian Iconography Archives, permanent URL and access date. Retain original source credits where supplied. Example: Five Metal Masonry. “Apasmara.” Mythics, Entry 02. Indian Iconography Archives. [Permanent plate URL]. Accessed [date].",
      keywords: ["cite", "citation", "bibliography", "reference", "attribution", "format"],
    },
    {
      id: "faq-28", num: "28", category: "downloads-usage", published: true, revised: "2026-12-01",
      question: "Can I reproduce the illustrations in publications or presentations?",
      answer: "Obtain written permission where required, unless your use is separately licensed or permitted by law. Attribution alone does not authorise reproduction. Contact the Archives with details of your intended use.",
      keywords: ["reproduce", "publication", "presentation", "book", "lecture", "permission"],
      links: [{ label: "Copyright & Usage Policy", action: "policy", target: "copyright-usage" }],
    },
    {
      id: "faq-29", num: "29", category: "downloads-usage", published: true, revised: "2026-12-01",
      question: "Can I share downloaded material on social media?",
      answer: "Share a link to the archival record. Republishing protected plates, illustrations or PDFs requires permission unless otherwise licensed or permitted by law.",
      keywords: ["social media", "share", "instagram", "repost", "redistribute", "pdf"],
    },
    {
      id: "faq-30", num: "30", category: "downloads-usage", published: true, revised: "2026-12-01",
      question: "Can the material be used commercially?",
      answer: "Commercial reuse of protected material requires permission unless separately licensed or legally permitted. Membership does not transfer copyright. Third-party rights may also apply.",
      keywords: ["commercial", "copyright", "license", "merchandise", "rights"],
      links: [{ label: "Copyright & Usage Policy", action: "policy", target: "copyright-usage" }],
    },

    // ── 5. Payments, Cancellation & Refunds (7) ─────────────────────────────
    {
      id: "faq-31", num: "31", category: "payments-refunds", published: true, revised: "2026-12-01",
      question: "What payment methods are accepted?",
      answer: "Available payment methods are shown at checkout and depend on your location and the payment provider (Razorpay). Use only the secure payment interface provided by the Archives.",
      keywords: ["payment methods", "upi", "card", "netbanking", "razorpay", "checkout"],
    },
    {
      id: "faq-32", num: "32", category: "payments-refunds", published: true, revised: "2026-12-01",
      question: "Is GST included in the membership fee?",
      answer: "For Indian membership pricing, GST of 18% is extra. Checkout displays the base fee, applicable tax and total payable before payment. International tax treatment depends on qualifying billing and supply conditions.",
      keywords: ["gst", "tax", "18%", "india", "international tax", "export"],
    },
    {
      id: "faq-33", num: "33", category: "payments-refunds", published: true, revised: "2026-12-01",
      question: "Why do international membership fees differ?",
      answer: "Separate domestic and international pricing has been established for the Archives. Your applicable price is determined using residence and validated billing details; taxes are shown before confirmation.",
      keywords: ["international pricing", "domestic", "difference", "currency", "billing"],
    },
    {
      id: "faq-34", num: "34", category: "payments-refunds", published: true, revised: "2026-12-01",
      question: "Will I receive an invoice?",
      answer: "Once payment is confirmed, the applicable invoice or payment documentation will be made available through the implemented delivery method. Contact support if you cannot locate it.",
      keywords: ["invoice", "receipt", "billing", "gst invoice", "payment proof"],
    },
    {
      id: "faq-35", num: "35", category: "payments-refunds", published: true, revised: "2026-12-01",
      question: "How do I cancel my membership?",
      answer: "Refer to the renewal terms shown at checkout and the Membership & Refund Policy. Fixed-term plans expire unless renewed manually (no automatic debit); where automatic renewal is offered, use the disclosed cancellation procedure to stop future charges.",
      keywords: ["cancel", "cancellation", "auto-renew", "manual renewal", "stop"],
      links: [{ label: "Membership, Cancellation & Refund Policy", action: "policy", target: "membership-cancellation-refund" }],
    },
    {
      id: "faq-36", num: "36", category: "payments-refunds", published: true, revised: "2026-12-01",
      question: "What is the refund policy?",
      answer: "Please refer to the Membership & Refund Policy. Requests involving duplicate or erroneous charges, unauthorised payments or failure to provide purchased access are assessed under that policy and applicable law. Contact support with your transaction reference.",
      keywords: ["refund", "duplicate charge", "erroneous", "policy", "money back"],
      links: [{ label: "Membership, Cancellation & Refund Policy", action: "policy", target: "membership-cancellation-refund" }],
    },
    {
      id: "faq-37", num: "37", category: "payments-refunds", published: true, revised: "2026-12-01",
      question: "What should I do if my payment is successful but access is not activated?",
      answer: "Contact archives@fivemetalmasonry.com with your registered email and transaction reference. Do not make another payment until the issue is clarified or send card details, banking passwords or OTPs.",
      keywords: ["payment failed", "debited", "not activated", "transaction reference", "support"],
      links: [{ label: "Email Support", action: "mailto", target: "archives@fivemetalmasonry.com" }],
    },

    // ── 6. Account & Technical Support (6) ──────────────────────────────────
    {
      id: "faq-38", num: "38", category: "account-support", published: true, revised: "2026-12-01",
      question: "How do I register or sign in?",
      answer: "Register with the required account details or sign in with your registered email. Enter the six-digit verification code sent to your email. No password is required for member sign-in.",
      keywords: ["register", "sign in", "login", "otp", "verification code", "passwordless"],
    },
    {
      id: "faq-39", num: "39", category: "account-support", published: true, revised: "2026-12-01",
      question: "Why have I not received my email verification code?",
      answer: "Check the email address and spam or junk folder. Wait until the resend option is available, then request another code. Contact support if the problem persists. Never share your verification code.",
      keywords: ["otp not received", "spam", "junk", "resend", "verification code", "email"],
    },
    {
      id: "faq-40", num: "40", category: "account-support", published: true, revised: "2026-12-01",
      question: "Can I access the Archives on multiple devices?",
      answer: "Sign in using your registered account on supported devices, subject to the account and security terms. Membership is personal and credentials must not be shared.",
      keywords: ["devices", "multiple devices", "phone", "laptop", "tablet", "sharing"],
    },
    {
      id: "faq-41", num: "41", category: "account-support", published: true, revised: "2026-12-01",
      question: "Is the Archives accessible on mobile devices?",
      answer: "The Archives is designed for desktop and mobile browsers. Use the available zoom and viewing controls for detailed plates.",
      keywords: ["mobile", "iphone", "android", "browser", "responsive", "zoom"],
    },
    {
      id: "faq-42", num: "42", category: "account-support", published: true, revised: "2026-12-01",
      question: "What should I do if a plate does not load?",
      answer: "Check your connection, refresh the page and confirm your access privileges. If the problem persists, contact support with the plate URL and a description of the issue.",
      keywords: ["not loading", "broken image", "error", "refresh", "troubleshoot"],
    },
    {
      id: "faq-43", num: "43", category: "account-support", published: true, revised: "2026-12-01",
      question: "How do I contact support?",
      answer: "Email archives@fivemetalmasonry.com. Include the relevant plate URL or transaction reference where appropriate, but never send passwords, verification codes or sensitive payment credentials.",
      keywords: ["contact", "support", "email", "help", "grievance"],
      links: [
        { label: "archives@fivemetalmasonry.com", action: "mailto", target: "archives@fivemetalmasonry.com" },
        { label: "Contact & Grievance Redressal", action: "policy", target: "contact-grievance" },
      ],
    },

    // ── 7. Research Integrity & Contributions (6) ───────────────────────────
    {
      id: "faq-44", num: "44", category: "research-integrity", published: true, revised: "2026-12-01",
      question: "Is AI used in the Archives?",
      answer: "The original iconographic studies are authored by Five Metal Masonry through research, textual references, field documentation and study of sculptural traditions. AI-assisted technologies facilitate text extraction, organisation, terminology recognition, contextual tagging, indexing and retrieval. These processes enhance discoverability rather than replace the original research.",
      keywords: ["ai", "artificial intelligence", "ocr", "indexing", "authorship"],
    },
    {
      id: "faq-45", num: "45", category: "research-integrity", published: true, revised: "2026-12-01",
      question: "What is the difference between authored content and AI-assisted Plate Notes?",
      answer: "The authored plates preserve the original research presentation. AI-assisted notes organise extracted material into readable categories and may be reviewed or corrected. Use the original plate and references when verifying the precise wording.",
      keywords: ["authored content", "plate notes", "ai notes", "accuracy", "original plate"],
    },
    {
      id: "faq-46", num: "46", category: "research-integrity", published: true, revised: "2026-12-01",
      question: "Are the original archival plates modified by AI?",
      answer: "The original authored plates are preserved independently of AI-assisted processing. Crops or viewing derivatives may be used for navigation, but do not replace the original artwork.",
      keywords: ["original artwork", "unmodified", "crops", "preservation", "integrity"],
    },
    {
      id: "faq-47", num: "47", category: "research-integrity", published: true, revised: "2026-12-01",
      question: "How can I report an iconographic or textual error?",
      answer: "Email archives@fivemetalmasonry.com with the plate URL, the detail in question and supporting references where possible. Corrections will be considered in the context of the original research.",
      keywords: ["report error", "correction", "typo", "mistake", "feedback"],
      links: [{ label: "Report via Email", action: "mailto", target: "archives@fivemetalmasonry.com" }],
    },
    {
      id: "faq-48", num: "48", category: "research-integrity", published: true, revised: "2026-12-01",
      question: "Can I suggest a subject for a future study?",
      answer: "Yes. Send your suggestion to the Archives email address. Suggestions are welcome, although inclusion and publication dates cannot be guaranteed.",
      keywords: ["suggest", "future study", "topic", "contribution", "request"],
      links: [{ label: "Send a Suggestion", action: "mailto", target: "archives@fivemetalmasonry.com" }],
    },
    {
      id: "faq-49", num: "49", category: "research-integrity", published: true, revised: "2026-12-01",
      question: "How does my membership contribute to sustaining the Archives?",
      answer: "Five Metal Masonry Archives exists to document, preserve and make traditional Indian iconography accessible. Membership contributions help sustain the research, documentation and digital infrastructure required to keep this knowledge available.",
      keywords: ["sustain", "mission", "patronage", "funding", "infrastructure"],
    },
  ];

  // Verified published example queries (all confirmed to return live results)
  const GUIDE_EXAMPLE_QUERIES = [
    { objective: "Divine form", query: "Daksinamurti" },
    { objective: "Ornament", query: "Makara-kundala" },
    { objective: "Attribute", query: "Aksamala" },
    { objective: "Gesture", query: "Sarpa mudra" },
    { objective: "Posture", query: "Lalitasana" },
    { objective: "Technical concept", query: "Talamana" },
    { objective: "Contextual relationship", query: "Aruna" },
    { objective: "Iconometry", query: "Four-tala" },
    { objective: "Individual Karana", query: "Valitoru" },
    { objective: "Associated features", query: "Nataraja" },
  ];

  window.FMM_FAQ_CATEGORIES = FAQ_CATEGORIES;
  window.FMM_FAQS = FAQ_RECORDS;
  window.FMM_GUIDE_EXAMPLE_QUERIES = GUIDE_EXAMPLE_QUERIES;

  // Manual expansion state preserved when clearing FAQ search
  const _manualOpenCats = new Set(["general-research"]);
  const _manualOpenQuestions = new Set();
  let _faqSearchQuery = "";

  function _esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function _normalize(str) {
    return String(str || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function _getPublishedFaqs() {
    return (window.FMM_FAQS || []).filter(item => item && item.published !== false);
  }

  function _buildLinkEl(link) {
    if (!link || !link.label) return "";
    if (link.action === "mailto") {
      return `<a class="faq-inline-action" href="mailto:${_esc(link.target)}">${_esc(link.label)}</a>`;
    }
    if (link.action === "policy") {
      return `<a class="faq-inline-action" href="/${_esc(link.target)}" onclick="openPolicyPage('${_esc(link.target)}'); return false;">${_esc(link.label)} &rarr;</a>`;
    }
    if (link.action === "guide") {
      return `<a class="faq-inline-action" href="/using-the-archives#${_esc(link.target)}" onclick="openGuideSection('${_esc(link.target)}'); return false;">${_esc(link.label)} &rarr;</a>`;
    }
    if (link.action === "tab") {
      return `<a class="faq-inline-action" href="/${link.target === 'member' ? 'membership' : _esc(link.target)}" onclick="switchTab('${_esc(link.target)}'); return false;">${_esc(link.label)} &rarr;</a>`;
    }
    return "";
  }

  window.renderFaqPage = function () {
    const container = document.getElementById("faqAccordionRoot");
    const countEl = document.getElementById("faqSearchCount");
    const resetBtn = document.getElementById("faqSearchResetBtn");
    const emptyEl = document.getElementById("faqEmptyState");
    const pillBar = document.getElementById("faqCategoryJumpBar");
    if (!container) return;

    const published = _getPublishedFaqs();
    const qNorm = _normalize(_faqSearchQuery);
    const isSearching = qNorm.length > 0;

    if (resetBtn) resetBtn.style.display = isSearching ? "inline-flex" : "none";

    // Render quick-jump category pills with live published counts
    if (pillBar) {
      pillBar.innerHTML = FAQ_CATEGORIES.map(cat => {
        const catCount = published.filter(f => f.category === cat.id).length;
        if (catCount === 0) return "";
        return `<button type="button" class="faq-cat-pill" onclick="openFaqCategory('${cat.id}')">${_esc(cat.title)} <span class="faq-cat-pill-cnt">(${catCount})</span></button>`;
      }).join("");
    }

    let totalMatches = 0;
    const htmlParts = [];

    FAQ_CATEGORIES.forEach(cat => {
      const catItems = published.filter(f => f.category === cat.id);
      if (catItems.length === 0) return;

      const catTitleMatch = isSearching && _normalize(cat.title).includes(qNorm);
      const matchedItems = isSearching
        ? (catTitleMatch
            ? catItems
            : catItems.filter(item => {
                const hay = _normalize(
                  `${item.question} ${item.answer} ${cat.title} ${(item.keywords || []).join(" ")}`
                );
                return hay.includes(qNorm);
              }))
        : catItems;

      if (isSearching && matchedItems.length === 0) return;
      totalMatches += matchedItems.length;

      const catExpanded = isSearching ? true : _manualOpenCats.has(cat.id);
      const panelId = `faq-cat-panel-${cat.id}`;

      const questionsHtml = matchedItems.map(item => {
        const qExpanded = isSearching ? true : _manualOpenQuestions.has(item.id);
        const qPanelId = `faq-ans-${item.id}`;
        const linksHtml = (item.links && item.links.length)
          ? `<div class="faq-answer-links">${item.links.map(_buildLinkEl).join("")}</div>`
          : "";
        return `
          <div class="faq-item ${qExpanded ? "is-open" : ""}" id="${_esc(item.id)}">
            <h3 class="faq-item-heading">
              <button type="button" class="faq-q-trigger"
                aria-expanded="${qExpanded ? "true" : "false"}"
                aria-controls="${qPanelId}"
                onclick="toggleFaqQuestion('${_esc(item.id)}')">
                <span class="faq-q-num">${_esc(item.num)}.</span>
                <span class="faq-q-text">${_esc(item.question)}</span>
                <span class="faq-q-icon" aria-hidden="true">${qExpanded ? "&minus;" : "+"}</span>
              </button>
            </h3>
            <div class="faq-a-panel" id="${qPanelId}" ${qExpanded ? "" : "hidden"}>
              <p class="faq-a-text">${_esc(item.answer)}</p>
              ${linksHtml}
            </div>
          </div>
        `;
      }).join("");

      htmlParts.push(`
        <section class="faq-cat-group ${catExpanded ? "is-open" : ""}" id="cat-${_esc(cat.id)}" aria-labelledby="cat-btn-${_esc(cat.id)}">
          <h2 class="faq-cat-heading">
            <button type="button" class="faq-cat-trigger" id="cat-btn-${_esc(cat.id)}"
              aria-expanded="${catExpanded ? "true" : "false"}"
              aria-controls="${panelId}"
              onclick="toggleFaqCategory('${_esc(cat.id)}')">
              <span class="faq-cat-title">${_esc(cat.title)}</span>
              <span class="faq-cat-meta">
                <span class="faq-cat-count">${matchedItems.length} ${matchedItems.length === 1 ? "question" : "questions"}</span>
                <span class="faq-cat-chevron" aria-hidden="true">${catExpanded ? "&minus;" : "+"}</span>
              </span>
            </button>
          </h2>
          <div class="faq-cat-panel" id="${panelId}" ${catExpanded ? "" : "hidden"}>
            ${questionsHtml}
          </div>
        </section>
      `);
    });

    container.innerHTML = htmlParts.join("");

    if (countEl) {
      if (isSearching) {
        countEl.textContent = `${totalMatches} matching ${totalMatches === 1 ? "question" : "questions"} across ${published.length} published FAQs`;
      } else {
        countEl.textContent = `Showing all ${published.length} questions across ${FAQ_CATEGORIES.length} categories`;
      }
    }

    if (emptyEl) {
      emptyEl.style.display = (isSearching && totalMatches === 0) ? "block" : "none";
    }
  };

  window.handleFaqSearchInput = function (val) {
    _faqSearchQuery = String(val || "");
    window.renderFaqPage();
  };

  window.resetFaqSearch = function () {
    _faqSearchQuery = "";
    const inp = document.getElementById("faqSearchInput");
    if (inp) {
      inp.value = "";
      inp.focus();
    }
    window.renderFaqPage();
  };

  window.toggleFaqCategory = function (catId) {
    if (_faqSearchQuery.trim()) {
      // Allow toggling inline even while searching by toggling DOM directly
      const group = document.getElementById(`cat-${catId}`);
      if (!group) return;
      const btn = group.querySelector(".faq-cat-trigger");
      const panel = document.getElementById(`faq-cat-panel-${catId}`);
      const isOpen = group.classList.toggle("is-open");
      if (btn) btn.setAttribute("aria-expanded", String(isOpen));
      if (panel) panel.hidden = !isOpen;
      const chev = group.querySelector(".faq-cat-chevron");
      if (chev) chev.innerHTML = isOpen ? "&minus;" : "+";
      return;
    }
    if (_manualOpenCats.has(catId)) _manualOpenCats.delete(catId);
    else _manualOpenCats.add(catId);
    window.renderFaqPage();
  };

  window.toggleFaqQuestion = function (faqId) {
    if (_faqSearchQuery.trim()) {
      const item = document.getElementById(faqId);
      if (!item) return;
      const btn = item.querySelector(".faq-q-trigger");
      const panel = document.getElementById(`faq-ans-${faqId}`);
      const isOpen = item.classList.toggle("is-open");
      if (btn) btn.setAttribute("aria-expanded", String(isOpen));
      if (panel) panel.hidden = !isOpen;
      const ic = item.querySelector(".faq-q-icon");
      if (ic) ic.innerHTML = isOpen ? "&minus;" : "+";
      return;
    }
    if (_manualOpenQuestions.has(faqId)) _manualOpenQuestions.delete(faqId);
    else _manualOpenQuestions.add(faqId);
    window.renderFaqPage();
  };

  window.expandAllFaqCategories = function (expand) {
    _manualOpenCats.clear();
    if (expand) {
      FAQ_CATEGORIES.forEach(c => _manualOpenCats.add(c.id));
    }
    window.renderFaqPage();
  };

  window.openFaqCategory = function (catId, opts) {
    if (typeof switchTab === "function") {
      switchTab("faqs", Object.assign({ anchor: `cat-${catId}` }, opts || {}));
    }
    _manualOpenCats.add(catId);
    window.renderFaqPage();
    setTimeout(() => {
      const el = document.getElementById(`cat-${catId}`);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 60);
  };

  window.openFaqQuestion = function (faqId, opts) {
    const rec = _getPublishedFaqs().find(f => f.id === faqId);
    if (typeof switchTab === "function") {
      switchTab("faqs", Object.assign({ anchor: faqId }, opts || {}));
    }
    if (rec) {
      _manualOpenCats.add(rec.category);
      _manualOpenQuestions.add(rec.id);
    }
    window.renderFaqPage();
    setTimeout(() => {
      const el = document.getElementById(faqId);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 80);
  };

  window.openGuideSection = function (anchorId, opts) {
    if (typeof switchTab === "function") {
      switchTab("using_archives", Object.assign({ anchor: anchorId || "" }, opts || {}));
    }
    if (anchorId) {
      setTimeout(() => {
        const el = document.getElementById(anchorId);
        if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 80);
    }
  };

  // Run an approved example search from Using the Archives
  window.runGuideExampleSearch = function (query, mode) {
    if (!query) return;
    if (typeof switchTab === "function") switchTab("search");
    setTimeout(() => {
      const input = document.getElementById("scholarSearchInput");
      if (input) input.value = query;
      if (mode === "map" && typeof window.setSearchViewMode === "function") {
        window.setSearchViewMode("map");
      }
      if (typeof runScholarSearch === "function") {
        runScholarSearch({ isExplicit: true });
      } else {
        const btn = document.getElementById("scholarSearchBtn");
        if (btn) btn.click();
      }
    }, 80);
  };

  // Interactive read-only Tag -> Schematic Relevance Map demonstration on Using the Archives
  const _DEMO_TAG_MAPS = {
    "Nataraja": {
      center: "Nataraja",
      nodes: [
        { label: "Mythics — Apasmara", tier: "Primary", pct: "96% (Demo)", r: 46, angle: -90 },
        { label: "108 Tandava — Ananda", tier: "Material", pct: "84% (Demo)", r: 80, angle: -18 },
        { label: "Ayudha — Agni", tier: "Supporting", pct: "64% (Demo)", r: 112, angle: 120 },
        { label: "Panchaloha Primer", tier: "Indirect", pct: "34% (Demo)", r: 142, angle: 215 },
      ],
    },
    "Sarpa mudra": {
      center: "Sarpa mudra",
      nodes: [
        { label: "Dictionary of Iconography", tier: "Primary", pct: "94% (Demo)", r: 46, angle: -75 },
        { label: "Mythics — Apasmara", tier: "Material", pct: "81% (Demo)", r: 80, angle: 35 },
        { label: "Mudra & Hasta Study", tier: "Supporting", pct: "66% (Demo)", r: 112, angle: 165 },
        { label: "Abharana — Naga motifs", tier: "Indirect", pct: "36% (Demo)", r: 142, angle: 255 },
      ],
    },
    "Aksamala": {
      center: "Aksamala",
      nodes: [
        { label: "Ayudha — Aksamala", tier: "Primary", pct: "98% (Demo)", r: 46, angle: -90 },
        { label: "Daksinamurti Studies", tier: "Material", pct: "85% (Demo)", r: 80, angle: 22 },
        { label: "Brahma Iconography", tier: "Supporting", pct: "63% (Demo)", r: 112, angle: 145 },
        { label: "God is in the Details", tier: "Indirect", pct: "33% (Demo)", r: 142, angle: 235 },
      ],
    },
    "Kanthi": {
      center: "Kanthi",
      nodes: [
        { label: "Panchaloha Primer — Ornaments", tier: "Primary", pct: "95% (Demo)", r: 46, angle: -65 },
        { label: "Abharana — Neck Ornaments", tier: "Material", pct: "83% (Demo)", r: 80, angle: 40 },
        { label: "Mythics — Apasmara", tier: "Supporting", pct: "62% (Demo)", r: 112, angle: 170 },
        { label: "God is in the Details", tier: "Indirect", pct: "31% (Demo)", r: 142, angle: 265 },
      ],
    },
  };

  window.selectGuideTagDemo = function (tagName) {
    const data = _DEMO_TAG_MAPS[tagName] || _DEMO_TAG_MAPS["Nataraja"];
    document.querySelectorAll(".guide-demo-tag-btn").forEach(btn => {
      const active = btn.dataset.demoTag === data.center;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    });
    const centerEl = document.getElementById("guideDemoMapCenter");
    const listEl = document.getElementById("guideDemoMapResults");
    const tryLink = document.getElementById("guideDemoTrySearchLink");
    if (centerEl) centerEl.textContent = data.center;
    if (listEl) {
      listEl.innerHTML = data.nodes.map(n => `
        <div class="guide-demo-node-row">
          <span class="guide-demo-tier-badge tier-${n.tier.toLowerCase()}">${_esc(n.tier)}</span>
          <span class="guide-demo-node-label">${_esc(n.label)}</span>
          <span class="guide-demo-node-pct">${_esc(n.pct)}</span>
        </div>
      `).join("");
    }
    if (tryLink) {
      tryLink.onclick = (e) => {
        e.preventDefault();
        window.runGuideExampleSearch(data.center, "map");
      };
      tryLink.textContent = `Try “${data.center}” in live Search →`;
    }
  };

  window.renderGuideDynamicParts = function () {
    const tbody = document.getElementById("guideExampleQueriesBody");
    if (tbody) {
      tbody.innerHTML = GUIDE_EXAMPLE_QUERIES.map(item => `
        <tr>
          <td>${_esc(item.objective)}</td>
          <td>
            <a href="#search" class="guide-example-query-link"
              onclick="runGuideExampleSearch('${_esc(item.query)}'); return false;">
              ${_esc(item.query)} <span aria-hidden="true">&rarr;</span>
            </a>
          </td>
        </tr>
      `).join("");
    }
    window.selectGuideTagDemo("Nataraja");
  };
})();
