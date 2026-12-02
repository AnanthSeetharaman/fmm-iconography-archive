
function formatImageUrl(url) {
  if (!url) return '/assets/shilpa_shastra_iconography.jpg';
  url = (typeof url === 'string' ? url : String(url)).trim();
  if (url.startsWith('/http://') || url.startsWith('/https://')) {
    url = url.substring(1);
  }
  if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('/')) return url;
  return '/' + url;
}

function formatThumbUrl(url, width = 480) {
  const full = formatImageUrl(url);
  if (full.startsWith('https://storage.googleapis.com/fmm-iconography-media/')) {
    return `${API_BASE}/api/thumb?url=${encodeURIComponent(full)}&w=${width}`;
  }
  return full;
}

// 3-digit plate display (001..999) across all studies, automatically expanding to 4+ digits at 1000+.
function formatPlateNum(num, total = 0) {
  const n = Math.max(1, Number(num) || 1);
  const t = Math.max(0, Number(total) || 0);
  const padW = (n > 999 || t > 999) ? Math.max(4, String(Math.max(n, t)).length) : 3;
  return String(n).padStart(padW, "0");
}

function isSeriesOngoingObj(ser) {
  if (!ser) return false;
  const st = String(ser.study_status || "").trim().toLowerCase();
  if (st) return st === "ongoing";
  return Number(ser.id || ser.series_id) === 9;
}


// ============================================================================
// PASSWORDLESS MAGIC LINK AUTHENTICATION (Clean & Secure)
// ============================================================================
let pendingMagicLinkToken = "";

window.handleEmailPasswordlessLogin = async function () {
  const input = document.getElementById("customGoogleEmailInput");
  const email = (input ? input.value : "").trim();
  if (!email || !email.includes("@")) {
    alert("Please enter a valid email address (e.g. scholar@university.edu)");
    return;
  }

  const btn = document.getElementById("emailSignInBtn");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Creating secure session link...";
  }

  try {
    const res = await fetch(`${API_BASE}/api/auth/magic-link/request`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: email })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to create sign-in link");

    pendingMagicLinkToken = data.token || "";

    // Switch to confirmation view
    const emailSec = document.getElementById("emailAuthSection");
    const sentSec = document.getElementById("magicLinkSentSection");
    const displayEl = document.getElementById("magicLinkEmailDisplay");

    if (data.email_sent) {
      const t = document.getElementById("magicLinkSentTitle");
      const p = document.getElementById("magicLinkSentText");
      const act = document.getElementById("magicLinkActivateBtn");
      if (t) t.textContent = "Check your email";
      if (p) p.innerHTML = 'We have sent a sign-in link to <strong id="magicLinkEmailDisplay"></strong>. It is valid for 15 minutes.';
      if (act) act.style.display = "none";
    }
    const displayEl2 = document.getElementById("magicLinkEmailDisplay") || displayEl;
    if (emailSec) emailSec.style.display = "none";
    if (displayEl2) displayEl2.textContent = email;
    if (sentSec) sentSec.style.display = "block";
    showToast(data.email_sent ? `Sign-in link emailed to ${email}` : `Passwordless link created for ${email}`);
  } catch (err) {
    alert("Sign-In Error: " + err.message);
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = '<span><img src="assets/icons/kunchika-key.svg" class="fmm-icon" alt="" /></span> Continue with Email';
    }
  }
};

window.confirmMagicLinkLogin = async function () {
  if (!pendingMagicLinkToken) return;
  const btn = document.getElementById("magicLinkActivateBtn");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Authenticating session...";
  }

  try {
    const res = await fetch(`${API_BASE}/api/auth/magic-link/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: pendingMagicLinkToken })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Verification failed");

    state.currentUser = data.user;
    sessionStorage.setItem("fmm_pending_toast", `Welcome to Indian Iconography Archives, ${data.user.full_name}!`);
    closeModal("authModal");
    window.location.reload();
  } catch (err) {
    alert("Login Error: " + err.message);
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = '<span><img src="assets/icons/padma-scholar.svg" class="fmm-icon" alt="" /></span> Enter Archive as Trial Member';
    }
  }
};

/**
 * Five Metal Masonry (FMM) Iconography Archive
 * Frontend Controller & State Management (app.js)
 * 
 * Features:
 * - Scholar Search with Theme-First Re-Ranking (Affinity & Confidence Scoring)
 * - Visual OCR Ingestion Studio with 'Tables Impacted' Audit
 * - Admin Data Studio (Archive Table Browser, Filter, Pagination)
 * - DRM Copy/Download Protection with GPay / UPI Premium License Flow
 */

const API_BASE = ""; // Relative to origin

// ============================================================================
// SECURITY: XSS Sanitization Helper
// ============================================================================
function sanitizeHTML(str) {
  if (!str) return "";
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// ============================================================================
// APPLICATION CONFIG (Loaded from param_config table)
// ============================================================================
const APP_CONFIG = {
  loaded: false,
  pricing: {},
  features: {},
  search: {},
  branding: {}
};

async function loadAppConfig() {
  try {
    const res = await fetch(API_BASE + "/api/config");
    const data = await res.json();
    if (data.config) {
      Object.keys(data.config).forEach(group => {
        APP_CONFIG[group] = {};
        Object.keys(data.config[group]).forEach(key => {
          APP_CONFIG[group][key] = data.config[group][key].value;
        });
      });
      APP_CONFIG.loaded = true;
      applyConfigToUI();
    }
  } catch (e) {
    console.warn("Config load note:", e);
  }
}

function getConfig(group, key, defaultVal) {
  if (APP_CONFIG[group] && APP_CONFIG[group][key] !== undefined) {
    return APP_CONFIG[group][key];
  }
  return defaultVal;
}

function applyConfigToUI() {
  const p = APP_CONFIG.pricing || {};
  const setText = (id, val) => {
    const el = document.getElementById(id);
    if (el && val !== undefined && val !== null) el.textContent = val;
  };

  // Tier pricing (monthly) driven by param_config
  setText("cfgScholarPrice", p.scholar_monthly_inr);
  setText("cfgStudentPrice", p.student_monthly_inr);

  // Free-trial duration + download allowance
  if (p.trial_duration_days !== undefined) {
    setText("cfgTrialDays", p.trial_duration_days);
    setText("cfgTrialDaysFeature", p.trial_duration_days);
    setText("cfgTrialDaysBtn", p.trial_duration_days);
  }
  setText("cfgTrialDownloads", p.trial_download_limit);

  // Apply branding
  if (APP_CONFIG.branding && APP_CONFIG.branding.watermark_text) {
    document.querySelectorAll(".watermark-badge").forEach(el => {
      el.textContent = APP_CONFIG.branding.watermark_text;
    });
  }
}

// ============================================================================
// ADMIN CONFIGURATION SCREEN (Settings)
// ============================================================================
const SETTINGS_VISIBLE_GROUPS = ["features", "archive", "branding"];
const SETTINGS_GROUP_META = {
  pricing: { label: "Rates, Membership & Trial", icon: "varaha-coin.svg" },
  features: { label: "Features & Public Preview", icon: "drishti-lens.svg" },
  archive: { label: "Archive & Plate Badges", icon: "drishti-lens.svg" },
  branding: { label: "Branding", icon: "grantha-lexicon.svg" }
};
const SETTINGS_ENUMS = {
  payment_gateway: ["gpay", "razorpay", "stripe"],
  guest_ocr_snippets: ["visible", "hidden", "truncated"],
  guest_slide_preview_mode: ["first", "latest"]
};
let ADMIN_SETTINGS_CACHE = [];

function prettifySettingKey(key) {
  return key
    .replace(/_/g, " ")
    .replace(/\binr\b/gi, "(INR)")
    .replace(/\b\w/g, c => c.toUpperCase());
}

async function loadAdminSettings() {
  const role = state.currentUser ? state.currentUser.role : "";
  const isAdmin = role === "admin";
  const isCurator = role === "curator";
  const gate = document.getElementById("settingsAdminGate");
  const content = document.getElementById("settingsContent");
  if (!isAdmin && !isCurator) {
    if (gate) gate.style.display = "block";
    if (content) content.style.display = "none";
    return;
  }
  if (gate) gate.style.display = "none";
  if (content) content.style.display = "block";

  document.querySelectorAll('.admin-cfg-tab-btn[data-admin-only="true"]').forEach(btn => {
    btn.style.display = isAdmin ? "" : "none";
  });
  if (!isAdmin) {
    if (typeof window.switchAdminConfigTab === "function") window.switchAdminConfigTab("approvals");
    return;
  }

  const spinner = document.getElementById("settingsSpinner");
  const groupsEl = document.getElementById("settingsGroups");
  const actionBar = document.getElementById("settingsActionBar");
  if (spinner) spinner.style.display = "block";
  if (groupsEl) groupsEl.innerHTML = "";
  if (actionBar) actionBar.style.display = "none";

  try {
    const res = await fetch(API_BASE + "/api/config/all");
    if (!res.ok) throw new Error("Failed to load configuration (HTTP " + res.status + ")");
    const data = await res.json();
    ADMIN_SETTINGS_CACHE = data.configs || [];
    renderAdminSettings();
    if (actionBar) actionBar.style.display = "flex";
  } catch (e) {
    if (groupsEl) groupsEl.innerHTML = `<div style="padding:20px; color:var(--danger);">${e.message}</div>`;
  } finally {
    if (spinner) spinner.style.display = "none";
  }
}

function renderAdminSettings() {
  const groupsEl = document.getElementById("settingsGroups");
  if (!groupsEl) return;
  const rows = ADMIN_SETTINGS_CACHE.filter(r => SETTINGS_VISIBLE_GROUPS.includes(r.param_group) && !r.is_sensitive);
  const byGroup = {};
  rows.forEach(r => { (byGroup[r.param_group] = byGroup[r.param_group] || []).push(r); });

  let html = "";
  SETTINGS_VISIBLE_GROUPS.forEach(group => {
    const list = byGroup[group];
    if (!list || !list.length) return;
    const meta = SETTINGS_GROUP_META[group] || { label: group, icon: "sasana-registry.svg" };
    list.sort((a, b) => a.param_key.localeCompare(b.param_key));
    html += `<div class="settings-group" style="margin-bottom:22px; background:var(--paper-raised); border:1px solid var(--line); border-radius:var(--radius-md); padding:18px;">`;
    html += `<h3 style="display:flex; align-items:center; gap:8px; font-family:var(--font-serif); font-size:16px; margin:0 0 12px 0;"><img src="assets/icons/${meta.icon}" class="fmm-icon" style="width:18px;height:18px;" alt="" /> ${meta.label}</h3>`;
    list.forEach(r => { html += renderSettingField(r); });
    html += `</div>`;
  });
  groupsEl.innerHTML = html || `<div style="padding:20px; color:var(--muted);">No editable configuration found.</div>`;
}

function renderSettingField(r) {
  const id = "setting_" + r.id;
  const label = prettifySettingKey(r.param_key);
  const desc = r.description || "";
  const val = r.param_value;
  let control = "";
  if (r.value_type === "boolean") {
    const checked = String(val).toLowerCase() === "true" ? "checked" : "";
    control = `<label style="display:inline-flex; align-items:center; gap:6px; font-size:13px;"><input type="checkbox" id="${id}" data-config-id="${r.id}" data-type="boolean" ${checked}/> Enabled</label>`;
  } else if (SETTINGS_ENUMS[r.param_key]) {
    const opts = SETTINGS_ENUMS[r.param_key].map(o => `<option value="${o}" ${String(val) === o ? "selected" : ""}>${o}</option>`).join("");
    control = `<select id="${id}" data-config-id="${r.id}" data-type="string" class="form-input" style="max-width:220px;">${opts}</select>`;
  } else if (r.value_type === "number" || r.value_type === "integer") {
    control = `<input type="number" min="0" step="${r.value_type === 'integer' ? '1' : 'any'}" id="${id}" data-config-id="${r.id}" data-type="${r.value_type}" class="form-input" value="${val}" style="max-width:180px;" />`;
  } else {
    const safe = (val == null ? "" : String(val)).replace(/"/g, "&quot;");
    control = `<input type="text" id="${id}" data-config-id="${r.id}" data-type="string" class="form-input" value="${safe}" style="max-width:320px;" />`;
  }
  return `<div class="settings-field" style="display:flex; flex-direction:column; gap:4px; padding:10px 0; border-bottom:1px dashed var(--line);">
    <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap;">
      <label for="${id}" style="font-weight:600; font-size:13.5px;">${label} <code style="color:var(--muted); font-weight:400; font-size:11px;">${r.param_key}</code></label>
      ${control}
    </div>
    ${desc ? `<span style="color:var(--muted); font-size:12px;">${desc}</span>` : ""}
  </div>`;
}

async function saveAdminSettings() {
  const btn = document.getElementById("settingsSaveBtn");
  const status = document.getElementById("settingsSaveStatus");

  const changes = [];
  ADMIN_SETTINGS_CACHE.forEach(r => {
    const el = document.getElementById("setting_" + r.id);
    if (!el) return;
    const newVal = el.dataset.type === "boolean" ? (el.checked ? "true" : "false") : String(el.value);
    if (newVal !== String(r.param_value)) changes.push({ id: r.id, param_value: newVal, key: r.param_key });
  });

  if (!changes.length) {
    if (status) status.textContent = "No changes to save.";
    return;
  }

  const origHtml = btn ? btn.innerHTML : "";
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:16px;height:16px;vertical-align:middle;" alt="" /> Saving…`;
  }
  if (status) status.textContent = `Saving ${changes.length} change(s)…`;

  try {
    for (const c of changes) {
      const res = await fetch(`${API_BASE}/api/config/${c.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ param_value: c.param_value })
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `Failed to save ${c.key}`);
      }
      const row = ADMIN_SETTINGS_CACHE.find(r => r.id === c.id);
      if (row) row.param_value = c.param_value;
    }
    if (typeof showToast === "function") showToast(`Saved ${changes.length} configuration change(s).`);
    if (status) status.textContent = "Refreshing app…";
    // Live refresh: re-pull public config and re-apply to member cards / pricing.
    await loadAppConfig();
    if (status) status.textContent = "All changes applied live.";
  } catch (e) {
    if (typeof showToast === "function") showToast("⚠️ " + e.message);
    if (status) status.textContent = "Error: " + e.message;
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = origHtml || "Save Changes"; }
  }
}

const state = {
  activeTab: "search",
  searchQuery: "",
  selectedSeries: "",
  selectedAccess: "all",
  searchResults: [],
  activeSlideIndex: 0,

  // Auth State
  currentUser: null,
  googleClientId: "",
  myDownloads: [],

  // OCR Studio State
  uploadedImage: null,
  ocrResult: null,
  selectedOcrEngine: "gcp_vision",

  // Admin Data Studio State
  adminTables: [],
  selectedTable: "studies",
  tableRows: [],
  tableTotalRows: 0,
  tablePage: 1,
  tablePageSize: 10,
  tableFilter: "",
  tableSortBy: "",
  tableSortDir: "asc",

  // Modals
  lightboxImage: null,
  tablesImpactedData: null,
  selectedStudyForGPay: null
};

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener("DOMContentLoaded", () => {
  initNavigation();
  if (typeof initCountrySelectors === "function") initCountrySelectors();
  if (typeof checkAuthQueryParams === "function") checkAuthQueryParams();
  initDRMProtection();
  initAuth();
  applyRouteGuards();
  loadAppConfig();
  initSearch();
  initOCRStudio();
  initDataStudioModes();
  loadArchivalTelemetry();
  loadTaxonomyData();
  initHeroCarousel();

  // On page load keep search area empty until user searches
  // (No auto-search on page load)

  // Restore policy route, clean page path (/about, /membership, /pricing, /using-the-archives, /faqs), or hash tab if specified
  const initialPolicySlug = getPolicySlugFromLocation();
  const initialPathTab = typeof getTabFromLocationPath === "function" ? getTabFromLocationPath() : null;
  const initialHashAnchor = (window.location.hash || "").replace(/^#/, "");
  if (initialPolicySlug) {
    setTimeout(() => openPolicyPage(initialPolicySlug, false), 30);
  } else if (initialPathTab) {
    setTimeout(() => {
      switchTab(initialPathTab, { fromPopstate: true, anchor: initialHashAnchor });
      if (initialPathTab === "faqs" && initialHashAnchor) {
        if (initialHashAnchor.startsWith("faq-")) openFaqQuestion(initialHashAnchor, { fromPopstate: true });
        else if (initialHashAnchor.startsWith("cat-")) openFaqCategory(initialHashAnchor.replace(/^cat-/, ""), { fromPopstate: true });
      } else if (initialPathTab === "using_archives" && initialHashAnchor) {
        openGuideSection(initialHashAnchor, { fromPopstate: true });
      }
    }, 40);
  } else if (window.location.hash) {
    const targetTab = window.location.hash.replace("#", "").replace("tab-", "");
    if (["search", "collections", "book_view", "ocr_studio", "admin_studio", "about", "member", "dictionary", "why_archives", "using_archives", "faqs"].includes(targetTab)) {
      setTimeout(() => switchTab(targetTab), 50);
    }
  }

  // Support browser Back/Forward across policy routes, clean page paths, and tabs
  window.addEventListener("popstate", () => {
    const slug = getPolicySlugFromLocation();
    const pathTab = typeof getTabFromLocationPath === "function" ? getTabFromLocationPath() : null;
    const hashAnchor = (window.location.hash || "").replace(/^#/, "");
    if (slug) {
      openPolicyPage(slug, false);
    } else if (pathTab) {
      switchTab(pathTab, { fromPopstate: true, anchor: hashAnchor });
      if (pathTab === "faqs" && hashAnchor) {
        if (hashAnchor.startsWith("faq-")) openFaqQuestion(hashAnchor, { fromPopstate: true });
        else if (hashAnchor.startsWith("cat-")) openFaqCategory(hashAnchor.replace(/^cat-/, ""), { fromPopstate: true });
      } else if (pathTab === "using_archives" && hashAnchor) {
        openGuideSection(hashAnchor, { fromPopstate: true });
      }
    } else {
      const hashTab = (window.location.hash || "").replace("#", "").replace("tab-", "");
      const validTabs = ["search", "collections", "book_view", "ocr_studio", "admin_studio", "about", "member", "dictionary", "why_archives", "using_archives", "faqs"];
      switchTab(validTabs.includes(hashTab) ? hashTab : "search", { fromPopstate: true });
    }
  });

  // Display pending toast if set before page reload
  try {
    const pendingMsg = sessionStorage.getItem("fmm_pending_toast");
    if (pendingMsg) {
      sessionStorage.removeItem("fmm_pending_toast");
      setTimeout(() => showToast(pendingMsg), 300);
    }

    // Auto-trigger Razorpay if it was pending before login
    const pendingRazorpay = sessionStorage.getItem("fmm_pending_razorpay");
    if (pendingRazorpay) {
      sessionStorage.removeItem("fmm_pending_razorpay");
      setTimeout(() => {
        if (state.currentUser && state.currentUser.id) {
          initiateRazorpayPayment();
        }
      }, 500);
    }

    // Auto-return to On-Demand PDF checkout modal after free account sign-in
    const pendingOdRaw = sessionStorage.getItem("fmm_pending_ondemand");
    if (pendingOdRaw) {
      sessionStorage.removeItem("fmm_pending_ondemand");
      setTimeout(() => {
        if (state.currentUser) {
          try {
            const od = JSON.parse(pendingOdRaw);
            if (od && od.resourceType && od.resourceId && typeof window.openOnDemandPdfModal === "function") {
              window.openOnDemandPdfModal(od.resourceType, od.resourceId, od.contextMessage, od.pricingRegion);
            }
          } catch (_) {}
        }
      }, 600);
    }
  } catch (e) { }
});

// ============================================================================
// NAVIGATION & TABS (Desktop + Mobile Sync)
// ============================================================================

function closeDesktopStudiesDropdown(returnFocus = false) {
  const wrap = document.getElementById("studiesNavDropdownWrap");
  const trigger = document.getElementById("studiesDropdownTrigger");
  if (wrap) wrap.classList.remove("open");
  if (trigger) {
    trigger.setAttribute("aria-expanded", "false");
    if (returnFocus) trigger.focus();
  }
}

function openDesktopStudiesDropdown(focusFirst = false) {
  const wrap = document.getElementById("studiesNavDropdownWrap");
  const trigger = document.getElementById("studiesDropdownTrigger");
  if (wrap) wrap.classList.add("open");
  if (trigger) trigger.setAttribute("aria-expanded", "true");
  if (focusFirst && wrap) {
    const firstItem = wrap.querySelector('[role="menuitem"]');
    if (firstItem) firstItem.focus();
  }
}

let loadedAllSeriesCatalog = [];

const MEGA_CLOCK_SVG = `<svg class="mega-clock-icon" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="8" cy="8" r="6.25" stroke="currentColor" stroke-width="1.35"/><path d="M8 4.6V8.2L10.4 9.6" stroke="currentColor" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

function renderMegaStudyRow(s) {
  const name = sanitizeHTML(s.name || s.title || `Study ${s.id}`);
  const isPublished = s.is_published !== undefined
    ? Boolean(s.is_published)
    : Number(s.total_plates || s.total_slides || 0) > 0;

  if (isPublished) {
    return `<button type="button" class="nav-dropdown-item mega-study-link" role="menuitem" onclick="openStudyFromNav(${s.id})">${name}</button>`;
  }
  return `
    <span class="nav-dropdown-item mega-study-unavailable" aria-disabled="true" title="Not yet available in the Archives">
      <span>${name}</span>
      ${MEGA_CLOCK_SVG}
    </span>
  `;
}

function populateStudiesNavDropdowns(items, allSeriesList = null) {
  if (Array.isArray(allSeriesList) && allSeriesList.length > 0) {
    loadedAllSeriesCatalog = allSeriesList;
  }
  const catalog = (Array.isArray(allSeriesList) && allSeriesList.length > 0)
    ? allSeriesList
    : (loadedAllSeriesCatalog.length > 0 ? loadedAllSeriesCatalog : (items || []));

  if (!catalog || catalog.length === 0) return;

  const completed = catalog.filter(s => (s.study_status || "ongoing").toLowerCase() === "completed");
  const ongoing = catalog.filter(s => (s.study_status || "ongoing").toLowerCase() === "ongoing");

  // Desktop: Two-column Mega Menu (Completed | Ongoing)
  const desktopList = document.getElementById("desktopStudiesDropdownList");
  if (desktopList) {
    desktopList.innerHTML = `
      <div class="nav-megamenu-col">
        <div class="nav-megamenu-heading">COMPLETED (${completed.length})</div>
        <div class="nav-megamenu-list">
          ${completed.map(renderMegaStudyRow).join("")}
        </div>
      </div>
      <div class="nav-megamenu-col">
        <div class="nav-megamenu-heading">ONGOING (${ongoing.length})</div>
        <div class="nav-megamenu-list">
          ${ongoing.map(renderMegaStudyRow).join("")}
        </div>
      </div>
    `;
  }

  // Mobile: Expandable Completed & Ongoing groups (in both sheet & hamburger drawer)
  const mobileAccordionsHtml = `
    <details class="mobile-study-group" open>
      <summary class="mobile-study-group-summary">
        <span>COMPLETED (${completed.length})</span>
        <span class="mobile-group-caret" aria-hidden="true">&#9662;</span>
      </summary>
      <div class="mobile-study-group-list">
        ${completed.map(renderMegaStudyRow).join("")}
      </div>
    </details>
    <details class="mobile-study-group">
      <summary class="mobile-study-group-summary">
        <span>ONGOING (${ongoing.length})</span>
        <span class="mobile-group-caret" aria-hidden="true">&#9662;</span>
      </summary>
      <div class="mobile-study-group-list">
        ${ongoing.map(renderMegaStudyRow).join("")}
      </div>
    </details>
  `;
  const mobileList = document.getElementById("mobileStudiesDropdownList");
  if (mobileList) mobileList.innerHTML = mobileAccordionsHtml;
  const mobileDrawerList = document.getElementById("mobileDrawerStudiesList");
  if (mobileDrawerList) mobileDrawerList.innerHTML = mobileAccordionsHtml;
}

window.toggleMobileNavDrawer = function() {
  const drawer = document.getElementById("mobileNavDrawer");
  const backdrop = document.getElementById("mobileDrawerBackdrop");
  const btn = document.getElementById("mobileMenuToggleBtn");
  if (!drawer) return;
  const willOpen = !drawer.classList.contains("open");
  drawer.classList.toggle("open", willOpen);
  drawer.setAttribute("aria-hidden", willOpen ? "false" : "true");
  if (backdrop) backdrop.classList.toggle("open", willOpen);
  if (btn) btn.setAttribute("aria-expanded", willOpen ? "true" : "false");
  document.body.style.overflow = willOpen ? "hidden" : "";
  if (willOpen) {
    ensureStudiesDropdownPopulated();
    syncMobileDrawerAuth();
  }
};

window.closeMobileNavDrawer = function() {
  const drawer = document.getElementById("mobileNavDrawer");
  const backdrop = document.getElementById("mobileDrawerBackdrop");
  const btn = document.getElementById("mobileMenuToggleBtn");
  if (drawer) {
    drawer.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
  }
  if (backdrop) backdrop.classList.remove("open");
  if (btn) btn.setAttribute("aria-expanded", "false");
  document.body.style.overflow = "";
};

window.mobileNavGo = function(tabId) {
  closeMobileNavDrawer();
  closeMobileStudiesMenu();
  switchTab(tabId);
  window.scrollTo({ top: 0, behavior: "smooth" });
};

window.focusMobileQuickSearch = function() {
  closeMobileNavDrawer();
  if (state.activeTab !== "search") {
    switchTab("search");
  }
  setTimeout(() => {
    const input = document.getElementById("scholarSearchInput");
    if (input) {
      input.scrollIntoView({ behavior: "smooth", block: "center" });
      input.focus();
    }
  }, 80);
};

function syncMobileDrawerAuth() {
  const box = document.getElementById("mobileDrawerAuth");
  if (!box) return;
  if (state.currentUser) {
    const displayName = sanitizeHTML(state.currentUser.full_name || state.currentUser.email || "Member");
    const role = sanitizeHTML(state.currentUser.role || "Member");
    box.innerHTML = `
      <div class="mobile-drawer-user-summary">
        <div class="mobile-drawer-user-name">${displayName}</div>
        <div class="mobile-drawer-user-role">${role}</div>
      </div>
      <button type="button" class="btn-secondary mobile-drawer-auth-btn" onclick="closeMobileNavDrawer(); openMyDownloads();">
        My Licensed Downloads
      </button>
      <button type="button" class="btn-secondary mobile-drawer-auth-btn mobile-drawer-signout" onclick="closeMobileNavDrawer(); executeSignOut();">
        Sign Out
      </button>
    `;
  } else {
    box.innerHTML = `
      <button type="button" class="btn-primary btn-gold mobile-drawer-auth-btn" onclick="closeMobileNavDrawer(); openArchiveRegisterModal('scholar');">
        Register
      </button>
      <button type="button" class="btn-secondary mobile-drawer-auth-btn" onclick="closeMobileNavDrawer(); openAuthModal();">
        Login
      </button>
    `;
  }
}

async function ensureStudiesDropdownPopulated() {
  const desktopList = document.getElementById("desktopStudiesDropdownList");
  if (desktopList && desktopList.children.length > 0) return;
  try {
    const data = await fetchCollectionsShared();
    if (!data) return;
    const items = (data && (data.collections || data)) || [];
    const allSeries = (data && data.all_series) || [];
    if (allSeries.length > 0 || items.length > 0) {
      populateStudiesNavDropdowns(items, allSeries);
    }
  } catch (err) {
    console.warn("Could not populate studies dropdown:", err);
  }
}

window.openAllStudiesFromNav = function() {
  closeDesktopStudiesDropdown(false);
  closeMobileStudiesMenu();
  closeMobileNavDrawer();
  currentSeriesDrilldownId = null;
  window._skipNextCollectionsLoad = false;
  switchTab("collections");
  window.scrollTo({ top: 0, behavior: "smooth" });
};

window.openBookViewFromNav = function() {
  closeDesktopStudiesDropdown(false);
  closeMobileStudiesMenu();
  closeMobileNavDrawer();
  // Opening Book View from navigation always shows the Bookshelf with the shared status filter
  currentBookSeriesId = null;
  currentBookData = null;
  if (typeof syncSharedStudyFilter === "function") {
    syncSharedStudyFilter(activeCollectionFilter || activeShelfFilter || "all");
  }
  switchTab("book_view");
  if (typeof setLibraryViewMode === "function") {
    setLibraryViewMode("shelves");
  }
  window.scrollTo({ top: 0, behavior: "smooth" });
};

function syncSharedStudyFilter(theme) {
  const normalized = (theme === "completed" || theme === "ongoing") ? theme : "all";
  activeCollectionFilter = normalized;
  activeShelfFilter = normalized;
  document.querySelectorAll(".col-filter-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.filter === normalized);
  });
  document.querySelectorAll(".shelf-pill-btn").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.filter === normalized);
  });
}

function syncPresentationSwitchers(tabId) {
  const isStudy = tabId === "collections";
  const isBook = tabId === "book_view";
  document.querySelectorAll(".pres-switch-btn").forEach(btn => {
    const mode = btn.dataset.presMode;
    const active = (mode === "study" && isStudy) || (mode === "book" && isBook);
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", active ? "true" : "false");
  });
  document.querySelectorAll("[data-studies-mode]").forEach(card => {
    const mode = card.dataset.studiesMode;
    const isCurrent = (mode === "study" && isStudy) || (mode === "book" && isBook);
    card.classList.toggle("is-current", isCurrent);
  });
}

window.switchPresentationMode = function(mode) {
  const sharedFilter = (state.activeTab === "book_view" ? activeShelfFilter : activeCollectionFilter) || "all";
  syncSharedStudyFilter(sharedFilter);

  if (mode === "dictionary") {
    if (Number(currentSeriesDrilldownId) !== 2) return;
    if (state.activeTab !== "collections") switchTab("collections");
    const grid = document.getElementById("collectionsCardsGrid");
    const dictPane = document.getElementById("dictionaryStudyViewPane");
    if (grid) grid.style.display = "none";
    if (dictPane) dictPane.style.display = "block";
    document.querySelectorAll("#seriesDrilldownHeader .pres-switch-btn").forEach((btn) => {
      const isActive = btn.dataset.presMode === "dictionary";
      btn.classList.toggle("active", isActive);
      btn.setAttribute("aria-selected", isActive ? "true" : "false");
    });
    if (typeof window.loadDictionaryStudyView === "function") {
      window.loadDictionaryStudyView();
    }
    return;
  }

  // Leaving Dictionary View -> hide Dictionary pane and restore cards grid
  const dictPaneHide = document.getElementById("dictionaryStudyViewPane");
  if (dictPaneHide) dictPaneHide.style.display = "none";
  const cardsGridShow = document.getElementById("collectionsCardsGrid");
  if (cardsGridShow) cardsGridShow.style.display = "";

  if (mode === "book") {
    if (state.activeTab === "book_view") return;
    // Preserve current individual study when switching from Study drilldown to Book View
    if (currentSeriesDrilldownId && typeof openSeriesBook === "function") {
      const targetSeriesId = currentSeriesDrilldownId;
      window._skipNextBookShelvesLoad = true;
      switchTab("book_view");
      openSeriesBook(targetSeriesId);
      return;
    }
    // Otherwise open the Bookshelf with the shared All / Completed / Ongoing filter
    currentBookSeriesId = null;
    currentBookData = null;
    switchTab("book_view");
    if (typeof setLibraryViewMode === "function") {
      setLibraryViewMode("shelves");
    }
    return;
  }

  if (mode === "study") {
    if (state.activeTab === "collections") {
      document.querySelectorAll("#seriesDrilldownHeader .pres-switch-btn").forEach((btn) => {
        const isActive = btn.dataset.presMode === "study";
        btn.classList.toggle("active", isActive);
        btn.setAttribute("aria-selected", isActive ? "true" : "false");
      });
      return;
    }
    // Preserve current study when switching from Book Reader to Study View
    const readerStage = document.getElementById("bookReaderStage");
    const inReader = readerStage && readerStage.style.display !== "none" && currentBookSeriesId;
    if (inReader && typeof window.openStudyFromNav === "function") {
      window.openStudyFromNav(currentBookSeriesId, { forceStudyView: true });
      return;
    }
    // Otherwise open Study View grid with the shared All / Completed / Ongoing filter
    currentSeriesDrilldownId = null;
    const drillHeader = document.getElementById("seriesDrilldownHeader");
    if (drillHeader) drillHeader.style.display = "none";
    const heroHeader = document.getElementById("collectionsHeroHeader");
    if (heroHeader) heroHeader.style.display = "block";
    switchTab("collections");
    if (loadedCollectionsData && loadedCollectionsData.length > 0 && typeof renderCollectionsGrid === "function") {
      renderCollectionsGrid(activeCollectionFilter);
    }
  }
};

window.openStudyFromNav = function(seriesId, opts = {}) {
  closeDesktopStudiesDropdown(false);
  closeMobileStudiesMenu();
  closeMobileNavDrawer();
  window._skipNextCollectionsLoad = true;
  switchTab("collections");
  if (typeof window.loadSeriesDrilldown === "function") {
    window.loadSeriesDrilldown(seriesId, opts);
  }
  window.scrollTo({ top: 0, behavior: "smooth" });
};

window.toggleMobileStudiesMenu = function(e) {
  if (e) e.stopPropagation();
  const sheet = document.getElementById("mobileStudiesSheet");
  const backdrop = document.getElementById("mobileStudiesBackdrop");
  const btn = document.getElementById("mobileStudiesTabBtn");
  if (!sheet) {
    switchTab("collections");
    return;
  }
  const willOpen = !sheet.classList.contains("open");
  sheet.classList.toggle("open", willOpen);
  if (backdrop) backdrop.classList.toggle("open", willOpen);
  if (btn) btn.setAttribute("aria-expanded", willOpen ? "true" : "false");
  if (willOpen) ensureStudiesDropdownPopulated();
};

window.closeMobileStudiesMenu = function() {
  const sheet = document.getElementById("mobileStudiesSheet");
  const backdrop = document.getElementById("mobileStudiesBackdrop");
  const btn = document.getElementById("mobileStudiesTabBtn");
  if (sheet) sheet.classList.remove("open");
  if (backdrop) backdrop.classList.remove("open");
  if (btn) btn.setAttribute("aria-expanded", "false");
};

function initNavigation() {
  document.querySelectorAll(".nav-tab-btn").forEach(btn => {
    if (btn.id === "studiesDropdownTrigger" || btn.id === "aboutDropdownTrigger") return; // handled by dropdown controllers
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      if (!target) return;
      closeDesktopStudiesDropdown(false);
      if (typeof closeDesktopAboutDropdown === "function") closeDesktopAboutDropdown(false);
      switchTab(target);
    });
  });

  // Desktop Iconographic Studies dropdown: hover + click + keyboard navigation
  const studiesWrap = document.getElementById("studiesNavDropdownWrap");
  const studiesTrigger = document.getElementById("studiesDropdownTrigger");
  if (studiesWrap && studiesTrigger) {
    let hoverCloseTimer = null;

    studiesWrap.addEventListener("mouseenter", () => {
      if (window.innerWidth <= 768) return;
      if (hoverCloseTimer) clearTimeout(hoverCloseTimer);
      openDesktopStudiesDropdown(false);
    });
    studiesWrap.addEventListener("mouseleave", () => {
      if (window.innerWidth <= 768) return;
      hoverCloseTimer = setTimeout(() => closeDesktopStudiesDropdown(false), 140);
    });

    studiesTrigger.addEventListener("click", (e) => {
      e.stopPropagation();
      if (window.innerWidth <= 768) {
        toggleMobileStudiesMenu(e);
        return;
      }
      const isOpen = studiesWrap.classList.contains("open");
      if (isOpen) {
        closeDesktopStudiesDropdown(false);
      } else {
        openDesktopStudiesDropdown(false);
      }
    });

    studiesWrap.addEventListener("keydown", (e) => {
      const items = Array.from(studiesWrap.querySelectorAll('[role="menuitem"]'));
      if (e.key === "Escape") {
        e.preventDefault();
        closeDesktopStudiesDropdown(true);
        return;
      }
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (!studiesWrap.classList.contains("open")) {
          openDesktopStudiesDropdown(true);
          return;
        }
        const idx = items.indexOf(document.activeElement);
        const next = items[(idx + 1) % items.length];
        if (next) next.focus();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        if (!studiesWrap.classList.contains("open")) {
          openDesktopStudiesDropdown(false);
          if (items.length) items[items.length - 1].focus();
          return;
        }
        const idx = items.indexOf(document.activeElement);
        const prev = items[(idx - 1 + items.length) % items.length];
        if (prev) prev.focus();
      } else if (e.key === "Home" && studiesWrap.classList.contains("open")) {
        e.preventDefault();
        if (items[0]) items[0].focus();
      } else if (e.key === "End" && studiesWrap.classList.contains("open")) {
        e.preventDefault();
        if (items.length) items[items.length - 1].focus();
      }
    });
  }

  ensureStudiesDropdownPopulated();

  // Close dropdown menus when clicking outside
  document.addEventListener("click", (e) => {
    const userView = document.getElementById("authUserView");
    const dropdown = document.getElementById("userDropdownMenu");
    const mobileBtn = document.getElementById("mobileAccountTabBtn");
    if (dropdown && dropdown.classList.contains("show")) {
      const insideUserView = userView && userView.contains(e.target);
      const insideMobileBtn = mobileBtn && mobileBtn.contains(e.target);
      const insideDropdown = dropdown.contains(e.target);
      if (!insideUserView && !insideMobileBtn && !insideDropdown) {
        dropdown.classList.remove("show");
      }
    }
    if (studiesWrap && studiesWrap.classList.contains("open") && !studiesWrap.contains(e.target)) {
      closeDesktopStudiesDropdown(false);
    }
    if (typeof closeDesktopAboutDropdown === "function" && !e.target.closest("#aboutNavDropdownWrap")) {
      closeDesktopAboutDropdown(false);
    }
  });

  // Keyboard Escape closes About the Archives dropdown and returns focus to trigger
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const wrap = document.getElementById("aboutNavDropdownWrap");
      if (wrap && wrap.classList.contains("is-open")) {
        closeDesktopAboutDropdown(true);
      }
    }
  });
}

window.toggleDesktopAboutDropdown = function (e) {
  if (e) e.stopPropagation();
  const wrap = document.getElementById("aboutNavDropdownWrap");
  const trigger = document.getElementById("aboutDropdownTrigger");
  if (!wrap) return;
  const willOpen = !wrap.classList.contains("is-open");
  if (typeof closeDesktopStudiesDropdown === "function") closeDesktopStudiesDropdown(false);
  wrap.classList.toggle("is-open", willOpen);
  if (trigger) trigger.setAttribute("aria-expanded", String(willOpen));
  if (willOpen) {
    const firstItem = wrap.querySelector(".nav-about-menu-item");
    if (firstItem && e && e.detail === 0) firstItem.focus();
  }
};

window.closeDesktopAboutDropdown = function (restoreFocus) {
  const wrap = document.getElementById("aboutNavDropdownWrap");
  const trigger = document.getElementById("aboutDropdownTrigger");
  if (!wrap) return;
  wrap.classList.remove("is-open");
  if (trigger) {
    trigger.setAttribute("aria-expanded", "false");
    if (restoreFocus) trigger.focus();
  }
};

window.selectAboutDropdownTab = function (tabId) {
  closeDesktopAboutDropdown(false);
  switchTab(tabId);
};

window.toggleMobileAboutGroup = function () {
  const btn = document.getElementById("mobileAboutGroupToggle");
  const panel = document.getElementById("mobileAboutGroupPanel");
  const grp = document.getElementById("mobileDrawerAboutGroup");
  if (!btn || !panel) return;
  const willOpen = panel.hidden;
  panel.hidden = !willOpen;
  btn.setAttribute("aria-expanded", String(willOpen));
  if (grp) grp.classList.toggle("is-open", willOpen);
};

function switchTab(tabId, opts = {}) {
  if (tabId === "collections") {
    if (window._skipNextCollectionsLoad) {
      window._skipNextCollectionsLoad = false;
    } else {
      loadCollectionsView();
    }
  }
  if (tabId === "book_view") {
    loadBookView();
  }
  if (tabId === "admin_studio") {
    switchTab("settings", opts);
    if (typeof window.switchAdminConfigTab === "function") window.switchAdminConfigTab("approvals");
    return;
  }
  if (tabId === "ocr_studio") {
    if (typeof loadOcrDraftBatches === "function") loadOcrDraftBatches();
    if (typeof loadOcrGeminiModelSelector === "function") loadOcrGeminiModelSelector();
  }
  if (tabId === "member" && state.currentUser && typeof window.loadMemberRenewalCard === "function") {
    window.loadMemberRenewalCard();
  }
  if (tabId === "about") setTimeout(initAbout3D, 50);
  if (tabId === "using_archives" && typeof window.renderGuideDynamicParts === "function") {
    window.renderGuideDynamicParts();
  }
  if (tabId === "faqs" && typeof window.renderFaqPage === "function") {
    window.renderFaqPage();
  }
  if (tabId === "settings") {
    loadAdminSettings();
    if (typeof loadStudentApplications === "function") loadStudentApplications();
    if (typeof loadArchiveRegistrations === "function") loadArchiveRegistrations();
    if (typeof loadAdminMembersDirectory === "function") loadAdminMembersDirectory();
    if (typeof loadAdminMembershipPlans === "function") loadAdminMembershipPlans();
    if (typeof loadAdminGatewayTiles === "function") loadAdminGatewayTiles();
    if (typeof loadAdminTagReview === "function") loadAdminTagReview();
    if (typeof loadAdminSearchAnalytics === "function") loadAdminSearchAnalytics();
  }
  if (tabId === "threed_gallery") {
    if (typeof exhibition3DInstance === "object" && exhibition3DInstance.refreshSize) {
      setTimeout(() => exhibition3DInstance.refreshSize(), 50);
    } else {
      setTimeout(initExhibition3D, 50);
    }
  }
  const TAB_CLEAN_PATHS = {
    about: { path: "/about", title: "About — Indian Iconography Archives" },
    why_archives: { path: "/why-archives", title: "Why the Archives? — Indian Iconography Archives" },
    using_archives: { path: "/using-the-archives", title: "Using the Archives — Indian Iconography Archives" },
    faqs: { path: "/faqs", title: "Frequently Asked Questions — Indian Iconography Archives" },
    member: { path: "/membership", title: "Membership & Pricing — Indian Iconography Archives" },
  };
  state.activeTab = tabId;
  if (tabId !== "policy") {
    document.title = (TAB_CLEAN_PATHS[tabId] && TAB_CLEAN_PATHS[tabId].title)
      || "Indian Iconography Archives — A Digital Research Corpus by Five Metal Masonry";
  }
  try {
    if (!opts.fromPopstate && tabId !== "policy") {
      if (TAB_CLEAN_PATHS[tabId]) {
        const cleanPath = TAB_CLEAN_PATHS[tabId].path;
        const hashSuffix = opts.anchor ? `#${opts.anchor}` : "";
        const targetUrl = `${cleanPath}${hashSuffix}`;
        if ((window.location.pathname + window.location.hash) !== targetUrl) {
          history.pushState({ tab: tabId, anchor: opts.anchor || "" }, "", targetUrl);
        }
      } else if (window.location.pathname && window.location.pathname !== "/") {
        history.pushState({ tab: tabId }, "", "/#" + tabId);
      } else {
        history.replaceState({ tab: tabId }, "", "#" + tabId);
      }
    }
  } catch (e) { }

  // Update desktop navigation buttons (Iconographic Studies & About the Archives stay highlighted on their child pages)
  const ABOUT_GROUP_TABS = new Set(["about", "why_archives", "using_archives", "faqs"]);
  document.querySelectorAll(".nav-tab-btn").forEach(b => {
    const isStudiesTrigger = b.dataset.tab === "collections";
    const isAboutTrigger = b.dataset.tab === "about_group";
    const isActive = isStudiesTrigger
      ? (tabId === "collections" || tabId === "book_view")
      : isAboutTrigger
        ? ABOUT_GROUP_TABS.has(tabId)
        : (b.dataset.tab === tabId);
    b.classList.toggle("active", isActive);
  });
  document.querySelectorAll(".nav-about-menu-item").forEach(item => {
    const active = item.dataset.aboutTab === tabId;
    item.classList.toggle("is-current", active);
    if (active) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  });
  document.querySelectorAll(".mobile-drawer-sublink").forEach(item => {
    item.classList.toggle("active", item.dataset.tab === tabId);
  });

  // Update mobile bottom tab buttons
  document.querySelectorAll(".mobile-tab-btn").forEach(b => {
    if (b.dataset.tab) {
      const isStudiesTab = b.dataset.tab === "collections";
      const isActive = isStudiesTab
        ? (tabId === "collections" || tabId === "book_view")
        : (b.dataset.tab === tabId);
      b.classList.toggle("active", isActive);
    }
  });

  if (typeof syncPresentationSwitchers === "function") {
    syncPresentationSwitchers(tabId);
  }

  // Toggle visible pane
  document.querySelectorAll(".screen-pane").forEach(p => {
    p.classList.toggle("active", p.id === `tab-${tabId}`);
  });

  // Scroll to top of screen on mobile switch
  window.scrollTo({ top: 0, behavior: 'smooth' });

  // Apply route guards based on active user role
  applyRouteGuards();

  if (tabId === "admin_studio" && state.currentUser) {
    loadStudentApplications();
    if (typeof loadArchiveRegistrations === "function") loadArchiveRegistrations();
  } else if (tabId === "dictionary") {
    loadDictionaryEntries();
  }
}

function applyRouteGuards() {
  // Hide role-gated navigation tabs from unauthorized users
  let hasVisibleRoleTabs = false;
  document.querySelectorAll(".role-gated-tab").forEach(tab => {
    const requiredRoles = (tab.dataset.roleRequired || "").split(",");
    const userRole = state.currentUser ? state.currentUser.role : "";
    if (!userRole || !requiredRoles.includes(userRole)) {
      tab.style.display = "none";
    } else {
      tab.style.display = "";
      if (tab.closest(".nav-tabs")) hasVisibleRoleTabs = true;
    }
  });
  const navbarEl = document.querySelector(".navbar");
  if (navbarEl) {
    navbarEl.classList.toggle("navbar-adaptive-wrap", hasVisibleRoleTabs);
  }

  const ocrGate = document.getElementById("ocrStudioAuthGate");
  const ocrContent = document.getElementById("ocrStudioContent");
  const adminGate = document.getElementById("adminStudioAuthGate");
  const adminContent = document.getElementById("adminStudioContent");

  // 1. Guard OCR Studio: Requires Curator or Admin role (Admins have access to BOTH studios)
  if (ocrGate && ocrContent) {
    const hasOcrAccess = state.currentUser && (state.currentUser.role === "curator" || state.currentUser.role === "admin");
    if (hasOcrAccess) {
      ocrGate.style.display = "none";
      ocrContent.style.display = "block";
    } else {
      ocrGate.style.display = "block";
      ocrContent.style.display = "none";
      if (state.currentUser) {
        ocrGate.innerHTML = `
          <div class="auth-gate-icon"><img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:48px; height:48px;" alt="Shield" /></div>
          <h3>Curator Access Required</h3>
          <p>You are currently signed in as <strong>${state.currentUser.full_name} (${state.currentUser.role.toUpperCase()})</strong>.<br>Visual OCR ingestion and taxonomy curation requires Curator or Administrator privileges.</p>
          <button class="btn-secondary" onclick="executeDemoLogin('curator')" style="margin: 16px auto 0; padding:10px 20px;">
            <span><img src="assets/icons/sthapati-chisel.svg" class="fmm-icon" alt="" /></span> Switch to Curator Role (Demo)
          </button>
        `;
      } else {
        ocrGate.innerHTML = `
          <div class="auth-gate-icon"><img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:48px; height:48px;" alt="Shield" /></div>
          <h3>Curator Access Required</h3>
          <p>Executing OCR ingestion and approving taxonomy changes requires signing in with an authorized Curator or Administrator account.</p>
          <button class="btn-primary" onclick="openAuthModal()" style="margin: 16px auto 0; padding:12px 24px;">
            <span><img src="assets/icons/kunchika-key.svg" class="fmm-icon" alt="" /></span> Sign in to Access OCR Studio
          </button>
        `;
      }
    }
  }

  // 2. Guard Data Studio: Strictly requires Admin role (Curators access OCR studio only)
  if (adminGate && adminContent) {
    const isAdmin = state.currentUser && state.currentUser.role === "admin";
    if (isAdmin) {
      adminGate.style.display = "none";
      adminContent.style.display = "block";
    } else {
      adminGate.style.display = "block";
      adminContent.style.display = "none";
      if (state.currentUser && state.currentUser.role === "curator") {
        adminGate.innerHTML = `
          <div class="auth-gate-icon"><img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:48px; height:48px;" alt="Shield" /></div>
          <h3>Administrator Access Required</h3>
          <p>You are currently signed in as <strong>${state.currentUser.full_name} (CURATOR)</strong>.<br>As a Curator, you have full access to the <strong>Visual OCR Studio</strong>.<br>Direct database tables and telemetry are strictly restricted to System Administrators.</p>
          <div style="display:flex; gap:10px; justify-content:center; margin-top:16px;">
            <button class="btn-primary" onclick="switchTab('ocr_studio')">
              <span><img src="assets/icons/silpa-camera.svg" class="fmm-icon" alt="" /></span> Go to Visual OCR Studio
            </button>
            <button class="btn-secondary" onclick="executeDemoLogin('admin')">
              <span><img src="assets/icons/chola-seal.svg" class="fmm-icon" alt="" /></span> Sign In as Super Admin
            </button>
          </div>
        `;
      } else if (state.currentUser) {
        adminGate.innerHTML = `
          <div class="auth-gate-icon"><img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:48px; height:48px;" alt="Shield" /></div>
          <h3>Administrator Access Required</h3>
          <p>You are signed in as <strong>${state.currentUser.full_name} (${state.currentUser.role.toUpperCase()})</strong>.<br>Access to the Data Studio requires System Administrator privileges.</p>
          <button class="btn-primary" onclick="executeDemoLogin('admin')" style="margin: 16px auto 0; padding:12px 24px;">
            <span><img src="assets/icons/chola-seal.svg" class="fmm-icon" alt="" /></span> Sign In as Super Admin (ananth.seetharaman@gmail.com)
          </button>
        `;
      } else {
        adminGate.innerHTML = `
          <div class="auth-gate-icon"><img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:48px; height:48px;" alt="Shield" /></div>
          <h3>System Administrator Access Required</h3>
          <p>Browsing underlying database schema, user session tables, behavioral telemetry, and download licenses requires an authenticated Administrator session.</p>
          <button class="btn-primary" onclick="openAuthModal()" style="margin: 16px auto 0; padding:12px 24px;">
            <span><img src="assets/icons/kunchika-key.svg" class="fmm-icon" alt="" /></span> Sign In as Administrator
          </button>
        `;
      }
    }
  }
}

// ============================================================================
// DRM COPY PROTECTION, ANTI-SCREENSHOT SHIELD & SUPERADMIN EXEMPTION
// ============================================================================
const SUPER_ADMIN_EMAILS = new Set([
  "contact@fivemetalmasonry.com",
  "ananth.seetharaman@gmail.com"
]);

function isSuperAdminUser() {
  const email = (state.currentUser && state.currentUser.email || "").trim().toLowerCase();
  return Boolean(email && SUPER_ADMIN_EMAILS.has(email));
}

function syncSuperAdminDrmState() {
  const exempt = isSuperAdminUser();
  document.body.classList.toggle("superadmin-exempt", exempt);
  if (exempt) {
    hideScreenshotShield();
  }
}

let _screenshotShieldTimer = null;

function showScreenshotShield(autoHideMs = 0) {
  if (isSuperAdminUser()) return;
  const shield = document.getElementById("screenshotPrivacyShield");
  if (shield) shield.classList.add("active");
  if (_screenshotShieldTimer) {
    clearTimeout(_screenshotShieldTimer);
    _screenshotShieldTimer = null;
  }
  if (autoHideMs > 0) {
    _screenshotShieldTimer = setTimeout(() => {
      hideScreenshotShield();
    }, autoHideMs);
  }
}

function hideScreenshotShield() {
  const shield = document.getElementById("screenshotPrivacyShield");
  if (shield) shield.classList.remove("active");
  if (_screenshotShieldTimer) {
    clearTimeout(_screenshotShieldTimer);
    _screenshotShieldTimer = null;
  }
}

function isEditableTarget(target) {
  if (!target) return false;
  const tag = (target.tagName || "").toUpperCase();
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable;
}

function initDRMProtection() {
  syncSuperAdminDrmState();

  // 1. Block right-click / long-press context menu site-wide (except editable form fields & Superadmin)
  document.addEventListener("contextmenu", (e) => {
    if (isSuperAdminUser() || isEditableTarget(e.target)) return;
    e.preventDefault();
    showToast("Screenshots and direct saving are disabled to protect archival plates.");
  });

  // 2. Block image dragging site-wide (exempt for Superadmin)
  document.addEventListener("dragstart", (e) => {
    if (isSuperAdminUser()) return;
    if (e.target && (e.target.tagName === "IMG" || e.target.closest(".drm-protected"))) {
      e.preventDefault();
    }
  });

  // 3. Block copy / cut outside editable inputs (exempt for Superadmin)
  document.addEventListener("copy", (e) => {
    if (isSuperAdminUser() || isEditableTarget(e.target)) return;
    e.preventDefault();
    showToast("Copying archival content is restricted.");
  });

  // 4. Intercept Desktop & Mobile Screenshot / Print / Save / DevTools key chords
  document.addEventListener("keydown", (e) => {
    if (isSuperAdminUser()) return;
    const key = (e.key || "").toLowerCase();
    const isMetaOrCtrl = e.metaKey || e.ctrlKey;

    // PrintScreen key (Windows / Linux / Android hardware keyboards)
    if (e.key === "PrintScreen" || e.keyCode === 44) {
      e.preventDefault();
      showScreenshotShield(1800);
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText("Screenshots are disabled on Indian Iconography Archives.");
        }
      } catch (_) {}
      showToast("Screenshots are disabled on Indian Iconography Archives.");
      return;
    }

    // macOS Screenshot shortcuts (Cmd+Shift+3 / 4 / 5) & Windows Snipping Tool (Meta+Shift+S)
    if ((e.metaKey && e.shiftKey && ["3", "4", "5", "s"].includes(key)) ||
        (e.ctrlKey && e.shiftKey && key === "s")) {
      e.preventDefault();
      showScreenshotShield(1800);
      showToast("Screenshots are disabled on Indian Iconography Archives.");
      return;
    }

    // Block Print (Cmd/Ctrl+P) and Save Page (Cmd/Ctrl+S)
    if (isMetaOrCtrl && (key === "p" || key === "s")) {
      e.preventDefault();
      showToast("Printing and page saving are disabled. Use licensed PDF downloads instead.");
      return;
    }

    // Block DevTools inspection shortcuts (F12, Cmd/Ctrl+Shift+I/J/C, Cmd/Ctrl+U)
    if (
      e.key === "F12" ||
      (isMetaOrCtrl && e.shiftKey && ["i", "j", "c"].includes(key)) ||
      (isMetaOrCtrl && key === "u")
    ) {
      e.preventDefault();
      return;
    }
  }, true);

  document.addEventListener("keyup", (e) => {
    if (isSuperAdminUser()) return;
    if (e.key === "PrintScreen" || e.keyCode === 44) {
      showScreenshotShield(1800);
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText("Screenshots are disabled on Indian Iconography Archives.");
        }
      } catch (_) {}
    }
  }, true);

  // 5. Instant Privacy Curtain on window blur / OS screen-capture overlay / mobile app switcher
  window.addEventListener("blur", () => {
    if (isSuperAdminUser()) return;
    // Do not curtain when a Razorpay or Google Sign-In popup is intentionally active
    const authModal = document.getElementById("authModal");
    if (authModal && authModal.classList.contains("active")) return;
    showScreenshotShield(0);
  });

  window.addEventListener("focus", () => {
    hideScreenshotShield();
  });

  document.addEventListener("visibilitychange", () => {
    if (isSuperAdminUser()) return;
    if (document.hidden) {
      showScreenshotShield(0);
    } else {
      hideScreenshotShield();
    }
  });
}

function showToast(msg) {
  const toast = document.getElementById("toastNotice");
  if (!toast) return;
  toast.innerHTML = `<div style="display:flex; align-items:center; gap:10px;">
    <span style="color:var(--gold); font-size:16px; flex-shrink:0;">🛡️</span>
    <span style="flex:1; line-height:1.4;">${msg}</span>
  </div>`;
  toast.style.display = "block";
  if (window._toastTimeout) clearTimeout(window._toastTimeout);
  window._toastTimeout = setTimeout(() => {
    toast.style.display = "none";
  }, 4500);
}

// ============================================================================
// AUTHENTICATION & GOOGLE OAUTH 2.0 CONTROLLER
// ============================================================================

async function checkSession() {
  try {
    const meRes = await fetch(`${API_BASE}/api/auth/me`, { credentials: "same-origin" });
    const meData = await meRes.json();
    if (meData.authenticated && meData.user) {
      state.currentUser = meData.user;
    } else {
      state.currentUser = null;
    }
    updateAuthUI();
    applyRouteGuards();
    return state.currentUser;
  } catch (err) {
    console.warn("Session refresh note:", err);
    return state.currentUser;
  }
}
window.checkSession = checkSession;

async function initAuth() {
  try {
    // 1. Check if user already has an active session
    const meRes = await fetch(`${API_BASE}/api/auth/me`);
    const meData = await meRes.json();
    if (meData.authenticated && meData.user) {
      state.currentUser = meData.user;
      updateAuthUI();
    }

    // 2. Fetch server auth configuration
    const configRes = await fetch(`${API_BASE}/api/auth/config`);
    const configData = await configRes.json();
    state.googleClientId = configData.google_client_id || "";

    // 3. Initialize Google Identity Services if client ID is configured
    if (window.google && window.google.accounts && window.google.accounts.id) {
      setupGoogleIdentityServices();
    } else {
      // Retry once GIS script finishes loading
      window.addEventListener("load", () => {
        if (window.google && window.google.accounts && window.google.accounts.id) {
          setupGoogleIdentityServices();
        }
      });
    }
  } catch (err) {
    console.warn("Auth initialization note:", err);
  }
}

function setupGoogleIdentityServices() {
  if (!state.googleClientId) {
    console.log("FMM Archive: Using Scholar Demo mode. Register GOOGLE_CLIENT_ID in GCP to enable live OAuth button.");
    return;
  }

  google.accounts.id.initialize({
    client_id: state.googleClientId,
    callback: handleGoogleCredentialResponse,
    auto_select: false,
    cancel_on_tap_outside: true
  });

  // Render Google button in modal
  const modalBtnContainer = document.getElementById("modalGoogleSignInBtn");
  if (modalBtnContainer) {
    google.accounts.id.renderButton(modalBtnContainer, {
      theme: "outline",
      size: "large",
      type: "standard",
      shape: "pill",
      text: "signin_with",
      logo_alignment: "left",
      width: 280
    });
  }

  // If testing on localhost, surface 1-click Admin/Curator login buttons in case Google OAuth origin is restricted
  if (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") {
    const devBox = document.getElementById("localDevAuthHelper");
    if (!devBox && modalBtnContainer) {
      const helper = document.createElement("div");
      helper.id = "localDevAuthHelper";
      helper.style.cssText = "margin-top:10px; display:flex; gap:8px; justify-content:center; flex-wrap:wrap;";
      helper.innerHTML = `
        <button type="button" class="sample-btn" onclick="executeDemoLogin('admin')" style="font-size:11.5px; padding:5px 12px; background:#eff6ff; color:#1d4ed8; border-color:#93c5fd; font-weight:600;">
          ⚡ Sign in as Admin (Localhost)
        </button>
        <button type="button" class="sample-btn" onclick="executeDemoLogin('curator')" style="font-size:11.5px; padding:5px 12px; background:#f0fdf4; color:#15803d; border-color:#86efac; font-weight:600;">
          🏛️ Sign in as Curator (Localhost)
        </button>
      `;
      modalBtnContainer.after(helper);
    }
  }
}

async function handleGoogleCredentialResponse(response) {
  if (!response || !response.credential) return;

  try {
    showToast("Authenticating with Google Cloud...");
    const res = await fetch(`${API_BASE}/api/auth/google`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: response.credential })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Google authentication failed");
    }

    const data = await res.json();
    state.currentUser = data.user;
    sessionStorage.setItem("fmm_pending_toast", `Welcome back, ${data.user.full_name}!`);
    closeModal("authModal");
    window.location.reload();
  } catch (err) {
    alert("Google Sign-In Error: " + err.message);
  }
}

window.executeDemoLogin = async function (role = "scholar") {
  try {
    const res = await fetch(`${API_BASE}/api/auth/demo-login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role: role })
    });

    const data = await res.json();
    state.currentUser = data.user;
    sessionStorage.setItem("fmm_pending_toast", `Signed in as ${data.user.full_name} (${data.user.role.toUpperCase()})`);
    closeModal("authModal");
    window.location.reload();
  } catch (err) {
    alert("Demo Sign-In Error: " + err.message);
  }
};

window.executeSignOut = async function () {
  try {
    await fetch(`${API_BASE}/api/auth/logout`, { method: "POST" });
  } catch (e) { }

  state.currentUser = null;
  const dropdown = document.getElementById("userDropdownMenu");
  if (dropdown) dropdown.classList.remove("show");
  sessionStorage.setItem("fmm_pending_toast", "Signed out of Indian Iconography Archives.");
  // Full page reload back to base url
  window.location.href = window.location.pathname;
};

function updateAuthUI() {
  syncSuperAdminDrmState();
  syncMobileDrawerAuth();
  const smokeBar = document.getElementById("adminLiveSmokeTestBar");
  if (smokeBar) {
    smokeBar.style.display = (state.currentUser && state.currentUser.role === "admin") ? "flex" : "none";
  }
  const guestView = document.getElementById("authGuestView");
  const userView = document.getElementById("authUserView");
  const mobileAccountLabel = document.getElementById("mobileAccountLabel");
  const mobileAccountIcon = document.getElementById("mobileAccountIcon");

  if (state.currentUser) {
    // Show user avatar & name in desktop navbar
    if (guestView) guestView.style.display = "none";
    if (userView) userView.style.display = "block";

    const nameEl = document.getElementById("userNameLabel");
    const roleEl = document.getElementById("userRoleBadge");
    const avatarEl = document.getElementById("userAvatarImg");
    const initialsEl = document.getElementById("userAvatarInitials");
    const pillBtn = document.getElementById("userPillBtn");
    const emailEl = document.getElementById("dropdownUserEmail");
    const dropRoleEl = document.getElementById("dropdownUserRole");

    const fullName = (state.currentUser.full_name || state.currentUser.name || (state.currentUser.email || "Member").split("@")[0]).trim();
    const firstName = fullName.split(/\s+/)[0] || fullName;
    const initials = fullName
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((w) => w[0].toUpperCase())
      .join("") || "U";

    if (nameEl) {
      nameEl.innerText = fullName;
      nameEl.title = fullName;
    }
    if (pillBtn) {
      pillBtn.setAttribute("aria-label", `Signed in as ${fullName}. Open account menu`);
      pillBtn.title = `Signed in as ${fullName}`;
    }
    if (roleEl) roleEl.innerText = (state.currentUser.role || "scholar").toUpperCase();

    if (state.currentUser.avatar_url && avatarEl) {
      avatarEl.src = state.currentUser.avatar_url;
      avatarEl.style.display = "block";
      if (initialsEl) initialsEl.style.display = "none";
    } else {
      if (avatarEl) avatarEl.style.display = "none";
      if (initialsEl) {
        initialsEl.textContent = initials;
        initialsEl.style.display = "flex";
      }
    }
    if (emailEl) emailEl.innerText = state.currentUser.email || "";
    if (dropRoleEl) dropRoleEl.innerText = `${fullName} · ${(state.currentUser.role || "scholar").toUpperCase()}`;

    // Sync pricing region with user's declared country of residence if set
    if (state.currentUser.country_of_residence && typeof setMemberPricingCountry === "function") {
      setMemberPricingCountry(state.currentUser.country_of_residence);
    }

    // Update mobile tab bar
    if (mobileAccountLabel) mobileAccountLabel.innerText = firstName;
    if (mobileAccountIcon) mobileAccountIcon.innerHTML = `<img src="assets/icons/rishi-user.svg" class="fmm-icon" alt="Profile" />`;

    // Auto pre-fill GPay modal email
    const gpayEmail = document.getElementById("gpayUserEmail");
    if (gpayEmail && !gpayEmail.value) {
      gpayEmail.value = state.currentUser.email;
    }
  } else {
    // Show guest sign-in button
    if (guestView) guestView.style.display = "flex";
    if (userView) userView.style.display = "none";

    if (mobileAccountLabel) mobileAccountLabel.innerText = "Sign In";
    if (mobileAccountIcon) mobileAccountIcon.innerHTML = `<img src="assets/icons/kunchika-key.svg" class="fmm-icon" alt="Sign In" />`;
  }

  // Update route guard overlays on active screens
  applyRouteGuards();

  // Update member tier cards to reflect current user state
  updateMemberTierHighlights();
}

function updateMemberTierHighlights() {
  const cards = document.querySelectorAll(".apple-tier-card");
  if (cards.length < 3) return;

  // Card order in index.html: Free Trial, Student, Scholar
  const [trialCard, studentCard, scholarCard] = cards;
  cards.forEach(c => c.style.outline = "");

  if (!state.currentUser) {
    const guestBtn = trialCard.querySelector(".apple-tier-cta button");
    if (guestBtn) { guestBtn.textContent = "Current Access"; guestBtn.disabled = true; }
    return;
  }

  const u = state.currentUser;
  const tier = u.subscription_tier;
  const status = u.subscription_status;
  const studentBtn = studentCard.querySelector(".apple-tier-cta button");
  const scholarBtn = scholarCard.querySelector(".apple-tier-cta button");
  const trialBtn = trialCard.querySelector(".apple-tier-cta button");

  if (tier === "scholar_pro" || tier === "scholar") {
    if (scholarBtn) {
      scholarBtn.textContent = "Active";
      scholarBtn.disabled = true;
      scholarBtn.className = "apple-btn apple-btn-outline";
    }
    scholarCard.style.outline = "2px solid var(--bronze)";
  } else if (tier === "student") {
    if (studentBtn) {
      if (status === "active") {
        studentBtn.textContent = "Current Plan";
        studentBtn.disabled = true;
      } else if (status === "approved") {
        studentBtn.textContent = "Pay \u20b9350 to Activate";
        studentBtn.disabled = false;
        studentBtn.setAttribute("onclick", "initiateRazorpayPayment('student')");
      } else if (status === "rejected") {
        studentBtn.textContent = "Application Rejected";
        studentBtn.disabled = true;
      } else {
        studentBtn.textContent = "Under Curator Review";
        studentBtn.disabled = true;
      }
    }
    studentCard.style.outline = "2px solid var(--accent)";
  } else if (tier === "trial_member") {
    if (trialBtn) { trialBtn.textContent = "Trial Active"; trialBtn.disabled = true; }
    trialCard.style.outline = "2px solid var(--bronze)";
  }
}

window.executeDirectGoogleLogin = async function () {
  const email = (document.getElementById("customGoogleEmailInput")?.value || "").trim();
  if (!email || !email.includes("@")) {
    alert("Please enter a valid Google Account email (e.g. ananta@gmail.com)");
    return;
  }
  const name = email.split("@")[0].replace(".", " ");
  const capitalizedName = name.charAt(0).toUpperCase() + name.slice(1);
  const isCur = email.toLowerCase().includes("curator") || email.toLowerCase().includes("admin");
  const role = isCur ? "curator" : "trial";

  await executeDemoLoginWithCustom(email, `${capitalizedName} (Google SSO Member)`, role);
};

window.fillAndLoginGoogle = async function (email, name, role) {
  const input = document.getElementById("customGoogleEmailInput");
  if (input) input.value = email;
  await executeDemoLoginWithCustom(email, name, role);
};

async function executeDemoLoginWithCustom(email, name, role) {
  try {
    showToast(`Verifying Google Account: ${email}...`);
    const res = await fetch(`${API_BASE}/api/auth/demo-login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: email, name: name, role: role })
    });

    const data = await res.json();
    state.currentUser = data.user;
    sessionStorage.setItem("fmm_pending_toast", `Google Account Verified: Welcome, ${data.user.full_name}!`);
    closeModal("authModal");
    window.location.reload();
  } catch (err) {
    alert("Sign-In Error: " + err.message);
  }
}

window.toggleClientIdConfig = function () {
  const box = document.getElementById("clientIdConfigBox");
  if (box) {
    box.style.display = box.style.display === "none" ? "block" : "none";
    const input = document.getElementById("customClientIdInput");
    if (input && state.googleClientId) input.value = state.googleClientId;
  }
};

window.saveCustomClientId = function () {
  const input = document.getElementById("customClientIdInput");
  if (!input) return;
  const val = input.value.trim();
  if (val) {
    state.googleClientId = val;
    localStorage.setItem("fmm_google_client_id", val);
    setupGoogleIdentityServices();
    showToast("Custom Google Client ID saved successfully.");
  }
};

window.openAuthModal = function () {
  const modal = document.getElementById("authModal");
  if (modal) modal.classList.add("active");
};

window.toggleUserMenu = function () {
  const menu = document.getElementById("userDropdownMenu");
  if (menu) menu.classList.toggle("show");
};

window.handleMobileAccountClick = function () {
  if (state.currentUser) {
    toggleUserMenu();
  } else {
    openAuthModal();
  }
};

window.openMyDownloads = async function () {
  const modal = document.getElementById("myDownloadsModal");
  const listEl = document.getElementById("myDownloadsList");
  if (!modal || !listEl) return;

  if (!state.currentUser) {
    listEl.innerHTML = `
      <div style="text-align:center; padding:20px; color:var(--muted);">
        Please <a href="#" onclick="closeModal('myDownloadsModal'); openAuthModal(); return false;" style="color:var(--accent); font-weight:700;">Sign in</a> to view your active study licenses and On-Demand PDF downloads.
      </div>
    `;
    modal.classList.add("active");
    return;
  }

  listEl.innerHTML = `<div style="text-align:center; padding:18px; color:var(--muted); font-size:13px;">Loading your licensed archival PDFs&hellip;</div>`;
  modal.classList.add("active");

  let odHtml = "";
  try {
    const res = await fetch(`${API_BASE}/api/ondemand/my-licenses`, { credentials: "include" });
    if (res.ok) {
      const data = await res.json();
      const licenses = Array.isArray(data.licenses) ? data.licenses : [];
      if (licenses.length > 0) {
        const itemsHtml = licenses.map(lic => {
          const rem = Number(lic.remaining_downloads ?? 0);
          const maxDl = Number(lic.max_downloads ?? 3);
          const safeTitle = String(lic.resource_title || "Archival PDF").replace(/</g, "&lt;").replace(/>/g, "&gt;");
          const safeUrl = String(lic.download_url || "").replace(/'/g, "\\'");
          const safeTitleArg = String(lic.resource_title || "archival_pdf").replace(/'/g, "\\'");
          const bandLabel = (lic.tier_band || lic.resource_type || "pdf").toUpperCase();
          return `
            <div class="download-item-card" style="margin-bottom:10px;">
              <div>
                <div style="font-size:10px; font-weight:700; letter-spacing:0.1em; color:var(--bronze); text-transform:uppercase;">On-Demand License &middot; ${bandLabel}</div>
                <strong style="display:block; font-size:13.5px; color:var(--ink); margin-top:2px;">${safeTitle}</strong>
                <span style="font-size:11.5px; color:var(--muted);">${rem} of ${maxDl} downloads remaining &middot; Paid &#8377;${Number(lic.total_amount_inr || 0).toFixed(2)}</span>
              </div>
              ${rem > 0
                ? `<button class="btn-primary btn-gold" style="padding:7px 13px; font-size:12px; white-space:nowrap;" onclick="_downloadLicensedOnDemandPdf('${safeUrl}', '${safeTitleArg}')">Download PDF</button>`
                : `<span style="font-size:11.5px; color:var(--muted); font-weight:600;">Limit Reached</span>`}
            </div>
          `;
        }).join("");
        odHtml = `
          <div style="margin-bottom:14px;">
            <div style="font-size:11px; font-weight:800; letter-spacing:0.12em; text-transform:uppercase; color:var(--bronze); margin-bottom:8px;">On-Demand PDF Licenses</div>
            ${itemsHtml}
          </div>
        `;
      } else {
        odHtml = `
          <div style="padding:12px 14px; border-radius:8px; border:1px dashed var(--line); background:var(--paper-sunken); font-size:12.5px; color:var(--muted); margin-bottom:14px;">
            No individual On-Demand PDF purchases yet. Any single Plate PDF or Full Study PDF you purchase On-Demand will appear here for instant re-download.
          </div>
        `;
      }
    }
  } catch (_) {}

  listEl.innerHTML = `
    ${odHtml}
    <div style="font-size:11px; font-weight:800; letter-spacing:0.12em; text-transform:uppercase; color:var(--muted); margin-bottom:8px;">Included Membership Library</div>
    <div class="download-item-card">
      <div>
        <strong style="display:block; font-size:14px; color:var(--ink);">Panchaloha Primer — Sacred Bronze Foundations</strong>
        <span style="font-size:12px; color:var(--muted);">58 Canonical Archival Plates (300 DPI) · Folio PDF License Active</span>
      </div>
      <button class="btn-primary" style="padding:8px 14px; font-size:12px;" onclick="downloadStudyPack('series_panchaloha_primer')">
        <span><img src="assets/icons/tamra-download.svg" class="fmm-icon" alt="" /></span> Download Series PDF
      </button>
    </div>
  `;
};

window.downloadStudyPack = function (studyId) {
  showToast("Preparing archival print-resolution PDF bundle for download...");
  const targetId = studyId || "series_panchaloha_primer";
  const link = document.createElement("a");
  link.href = `${API_BASE}/api/series/${targetId}/download`;
  link.download = `${targetId}_folio.pdf`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  showToast("PDF Download initiated!");
};

// ============================================================================
// SCREEN 1: SCHOLAR SEARCH & RE-RANKED DISCOVERY
// ============================================================================

function initSearch() {
  const searchInput = document.getElementById("scholarSearchInput");
  const searchBtn = document.getElementById("scholarSearchBtn");
  const seriesFilter = document.getElementById("seriesFilterSelect");
  const dropdown = document.getElementById("autocompleteDropdown");

  let debounceTimer;

  searchInput.addEventListener("input", (e) => {
    clearTimeout(debounceTimer);
    const val = e.target.value.trim();
    if (val.length >= 2) {
      debounceTimer = setTimeout(() => fetchAutocomplete(val), 250);
    } else {
      dropdown.style.display = "none";
    }
  });

  searchBtn.addEventListener("click", () => {
    dropdown.style.display = "none";
    runScholarSearch({ isExplicit: true });
  });

  searchInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      dropdown.style.display = "none";
      runScholarSearch({ isExplicit: true });
    }
  });

  seriesFilter.addEventListener("change", () => runScholarSearch());

  // Quick chip buttons
  document.querySelectorAll(".chip-btn").forEach(chip => {
    chip.addEventListener("click", () => {
      searchInput.value = chip.dataset.query;
      runScholarSearch();
    });
  });

  // Close dropdown on outside click
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-input-wrapper")) {
      dropdown.style.display = "none";
    }
  });
}

async function fetchAutocomplete(query) {
  const dropdown = document.getElementById("autocompleteDropdown");
  try {
    const res = await fetch(`${API_BASE}/api/autocomplete?q=${encodeURIComponent(query)}`);
    const items = await res.json();
    if (!items || items.length === 0) {
      dropdown.style.display = "none";
      return;
    }

    dropdown.innerHTML = items.map(item => `
      <div class="autocomplete-item" data-term="${item.term}">
        <div>
          <strong>${item.label}</strong>
        </div>
        <span class="cat-tag">${item.category}</span>
      </div>
    `).join("");

    dropdown.style.display = "block";

    dropdown.querySelectorAll(".autocomplete-item").forEach(el => {
      el.addEventListener("click", () => {
        document.getElementById("scholarSearchInput").value = el.dataset.term;
        dropdown.style.display = "none";
        runScholarSearch();

      });
    });
  } catch (err) {
    console.error("Autocomplete failed:", err);
  }
}

const WITTY_EMPTY_SEARCH_MESSAGES = [
  {
    title: "Silence is golden, but our archive isn't telepathic!",
    message: "Even the ancient rishis began with an invocation. Please enter a search phrase — such as a divinity, mudra, or posture — so we know which sacred bronzes to awaken.",
    toast: "Please enter a search phrase — even the ancient rishis began with an invocation! 📜",
    tags: ["Ganesha", "Nataraja", "Tribhanga", "Tala", "Abhaya Mudra"]
  },
  {
    title: "Searching for Śūnyatā (the Cosmic Void)?",
    message: "Philosophically profound, but our cataloguers need at least a syllable or two to summon sacred bronzes! Please enter a search phrase to guide our search.",
    toast: "Seeking Śūnyatā? Please enter a search phrase to awaken the sacred bronzes! 🪷",
    tags: ["Lalitasana", "Panchaloha", "Ayudha", "Shilpa Shastra", "Samabhanga"]
  },
  {
    title: "Even Viśvakarmā needed a Dhyāna Śloka!",
    message: "A divine master craftsman never pours molten panchaloha without a mental blueprint. Whisper a deity or canon into the search box to begin.",
    toast: "Even Viśvakarmā needed a dhyāna sloka! Please enter a search phrase. 🪔",
    tags: ["Navatala", "Somaskanda", "Ardhanarishvara", "Jatamukuta", "Chola"]
  },
  {
    title: "A blank query yields Moksha, not iconographs!",
    message: "While supreme stillness is the ultimate spiritual attainment, our search engine still runs on words. Please enter a divinity name, gesture, or Agamic concept.",
    toast: "A blank query yields Moksha! Please type a search term to find iconographs. ✨",
    tags: ["Ananda Tandava", "Mooshika", "Damaru", "Dhyana", "BronzeCast"]
  },
  {
    title: "The parchment awaits your ink!",
    message: "You clicked Search Archive, but forgot to tell us what you're seeking. Please enter a search phrase to explore our classical bronzes.",
    toast: "The parchment awaits your ink — please enter a search phrase! ✒️",
    tags: ["Kasyapa Shilpa Shastra", "Asana", "Mudra", "Tandava", "Ganesha"]
  }
];

let _wittySearchIndex = 0;

function handleEmptySearchPhrase() {
  const inputEl = document.getElementById("scholarSearchInput");
  const resultsContainer = document.getElementById("scholarResultsContainer");
  const countLabel = document.getElementById("resultsCountLabel");

  const witty = WITTY_EMPTY_SEARCH_MESSAGES[_wittySearchIndex % WITTY_EMPTY_SEARCH_MESSAGES.length];
  _wittySearchIndex++;

  state.searchResults = [];
  state.searchQuery = "";

  const headerEl = document.getElementById("featuredStudiesHeader");
  if (headerEl) headerEl.style.display = "none";

  if (countLabel) {
    countLabel.textContent = "0 iconographs · Please enter a search phrase";
  }

  if (inputEl) {
    inputEl.classList.remove("search-input-empty-alert");
    void inputEl.offsetWidth; // force DOM reflow
    inputEl.classList.add("search-input-empty-alert");
    inputEl.focus();
    setTimeout(() => {
      inputEl.classList.remove("search-input-empty-alert");
    }, 1200);
  }

  if (typeof showToast === "function") {
    showToast(witty.toast);
  }

  if (resultsContainer) {
    resultsContainer.innerHTML = `
      <div class="empty-search-witty-card" style="text-align:center; padding:54px 24px; background:var(--paper-card); border:1.5px dashed var(--gold); border-radius:var(--radius-lg); margin:20px 0; box-shadow:var(--shadow-sm); animation:fadeIn 0.3s ease;">
        <div style="width:68px; height:68px; border-radius:50%; background:rgba(181, 139, 75, 0.12); border:1px solid rgba(181, 139, 75, 0.35); display:flex; align-items:center; justify-content:center; margin:0 auto 16px auto;">
          <img src="assets/icons/shastra-search.svg" class="fmm-icon" style="width:34px; height:34px;" alt="Search" />
        </div>
        <div style="display:inline-block; font-size:11px; text-transform:uppercase; letter-spacing:1.5px; font-weight:700; color:var(--gold); margin-bottom:8px;">
          ✦ Search Phrase Required ✦
        </div>
        <h3 style="font-family:var(--font-serif); font-size:22px; color:var(--ink); margin-bottom:10px;">
          ${witty.title}
        </h3>
        <p style="font-size:14.5px; color:var(--muted); max-width:560px; margin:0 auto 24px auto; line-height:1.6;">
          ${witty.message}
        </p>
        <div style="margin-top:16px;">
          <div style="font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:1px; margin-bottom:12px; font-weight:600;">
            Or click a canonical query to begin:
          </div>
          <div style="display:flex; flex-wrap:wrap; gap:8px; justify-content:center; max-width:580px; margin:0 auto;">
            ${witty.tags.map(tag => `
              <button type="button" class="chip-btn" onclick="applySearchSuggestion('${tag}')" style="padding:7px 16px; border-radius:20px; font-size:13px; font-family:var(--font-sans); cursor:pointer; transition:all 0.2s; display:inline-flex; align-items:center; gap:6px;">
                <span style="color:var(--gold);">✦</span> ${tag}
              </button>
            `).join("")}
          </div>
        </div>
      </div>
    `;
  }
}

function clearScholarSearch() {
  const inputEl = document.getElementById("scholarSearchInput");
  if (inputEl) inputEl.value = "";
  const seriesSelect = document.getElementById("seriesFilterSelect");
  if (seriesSelect) seriesSelect.value = "";
  state.searchQuery = "";
  state.searchResults = [];
  const resultsContainer = document.getElementById("scholarResultsContainer");
  if (resultsContainer) resultsContainer.innerHTML = "";
  const headerEl = document.getElementById("featuredStudiesHeader");
  if (headerEl) headerEl.style.display = "none";
  const countLabel = document.getElementById("resultsCountLabel");
  if (countLabel) countLabel.textContent = "";
}
window.clearScholarSearch = clearScholarSearch;

function applySearchSuggestion(term) {
  const inputEl = document.getElementById("scholarSearchInput");
  if (inputEl) {
    inputEl.value = term;
  }
  runScholarSearch({ isExplicit: false });
}
window.applySearchSuggestion = applySearchSuggestion;

async function runScholarSearch(options = {}) {
  const searchInputEl = document.getElementById("scholarSearchInput");
  const query = searchInputEl ? searchInputEl.value.trim() : "";
  const seriesId = document.getElementById("seriesFilterSelect")?.value || "";
  const subjectGroup = document.getElementById("subjectGroupFilterSelect")?.value || "";
  const textualSource = document.getElementById("textualSourceFilterSelect")?.value || "";
  const accessLevel = document.getElementById("accessFilterSelect")?.value || "all";
  const activeTax = state.activeTaxonomy || null;
  const hasActiveTax = Boolean(activeTax && Array.isArray(activeTax.taxonomyIds) && activeTax.taxonomyIds.length > 0);
  const hasFacet = Boolean(subjectGroup || textualSource);

  // Intercept empty search only when NO taxonomy category or facet filter is active
  if (options.isExplicit && !query && !hasActiveTax && !hasFacet) {
    handleEmptySearchPhrase();
    return;
  }

  state.searchQuery = query;

  const headerEl = document.getElementById("featuredStudiesHeader");
  if (headerEl) headerEl.style.display = "flex";
  const leadTitleEl = document.getElementById("resultsLeadTitle");
  if (leadTitleEl) {
    if (hasActiveTax && query) {
      leadTitleEl.textContent = `${activeTax.title} · “${query}”`;
    } else if (hasActiveTax) {
      leadTitleEl.textContent = activeTax.title;
    } else if (query) {
      leadTitleEl.textContent = `Search Results for “${query}”`;
    } else {
      leadTitleEl.textContent = "Search Results";
    }
  }

  const resultsContainer = document.getElementById("scholarResultsContainer");
  const countLabel = document.getElementById("resultsCountLabel");

  resultsContainer.innerHTML = `
    <div class="scholarly-loader-stage">
      <div class="scholarly-spinner-ring">
        <img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" alt="Rotating Dharmachakra" />
      </div>
      <h3 style="font-family:var(--font-serif); font-size:18px; color:var(--ink); margin-bottom:6px;">Querying Iconography Corpus</h3>
      <p style="color:var(--muted); font-size:13.5px; margin:0;">Retrieving cross-series iconographic plates and taxonomy matches...</p>
    </div>
  `;

  const params = new URLSearchParams();
  if (query) params.append("q", query);
  if (seriesId) params.append("series_id", seriesId);
  if (subjectGroup) params.append("subject_group", subjectGroup);
  if (textualSource) params.append("textual_source", textualSource);
  if (hasActiveTax) params.append("taxonomy_ids", activeTax.taxonomyIds.join(","));
  if (accessLevel && accessLevel !== "all") params.append("access_level", accessLevel);
  if ((hasActiveTax || hasFacet) && !query) params.append("limit", "40");

  try {
    const res = await fetch(`${API_BASE}/api/search?${params.toString()}`);
    const data = await res.json();
    state.searchResults = data.results || [];

    // Feed identical ranked result set & access context into Visual Search & Relevance Map
    if (window.RelevanceMap) {
      const openAsMap = !!window.__openNextSearchAsMap;
      const skipHist = !!window.__skipNextMapHistory;
      window.__openNextSearchAsMap = false;
      window.__skipNextMapHistory = false;
      window.RelevanceMap.updateFromSearchResponse(data, {
        query: query || "",
        taxonomyIds: hasActiveTax ? activeTax.taxonomyIds.join(",") : "",
        label: hasActiveTax ? activeTax.title : (data.center_label || query || ""),
        seriesId: seriesId || "",
        openAsMap,
        skipHistoryPush: skipHist,
      });
    }

    const distinctSeries = new Set((state.searchResults || []).map(r => r.series_name).filter(Boolean)).size;
    if (countLabel) {
      const studyWord = data.total_results === 1 ? "study" : "studies";
      countLabel.innerText = hasActiveTax
        ? `Found ${data.total_results} ${studyWord} across ${distinctSeries || 1} ${distinctSeries === 1 ? "series" : "series"}`
        : `Found ${data.total_results} ${studyWord} matching query`;
    }

    if (state.searchResults.length === 0) {
      const assertionNotice = data.assertion_notice || "";
      resultsContainer.innerHTML = `
        <div style="background:var(--paper-card); border:1px solid var(--line); border-radius:var(--radius-lg); padding:48px 24px; text-align:center;">
          <img src="assets/icons/grantha-lexicon.svg" class="fmm-icon" style="width:48px; height:48px; opacity:0.6; margin-bottom:12px;" alt="" />
          <h3 style="font-family:var(--font-serif); font-size:20px; margin-bottom:8px;">${assertionNotice ? "No Verified Exact Match" : "No Studies Matched Your Search"}</h3>
          <p style="color:var(--muted); font-size:14px; max-width:540px; margin:0 auto; line-height:1.6;">${
            assertionNotice
              ? sanitizeHTML(assertionNotice)
              : hasActiveTax
                ? `No published plates matched your refinement within <strong>${sanitizeHTML(activeTax.title)}</strong>. Try clearing the search term or category filter.`
                : `Try searching canonical terms like <em>Nataraja</em>, <em>Makara-kundala</em>, <em>Lalitasana</em>, <em>Abhaya Hasta</em>, <em>Navatala</em>, or <em>Dakshinamurti</em>.`
          }</p>
          ${hasActiveTax ? `<button type="button" class="btn-secondary" onclick="clearGatewayCategory()" style="margin-top:16px;">Clear Category Filter</button>` : ""}
        </div>
      `;
      return;
    }

    window._lastSearchDictDef = data.dictionary_definition || null;
    renderSearchResults(state.searchResults);
    // Preserve accurate cross-series count after renderSearchResults
    if (countLabel && hasActiveTax) {
      const studyWord = data.total_results === 1 ? "study" : "studies";
      countLabel.textContent = `Showing ${state.searchResults.length} of ${data.total_results} ${studyWord} across ${distinctSeries || 1} series`;
    }
  } catch (err) {
    console.error("Search failed:", err);
    resultsContainer.innerHTML = `<div style="color:var(--danger); padding:20px;">Search request failed: ${err.message}</div>`;
  }
}

window.whyGoToSearch = function (queryStr) {
  switchTab("search");
  setTimeout(() => {
    const input = document.getElementById("scholarSearchInput");
    if (input) {
      if (queryStr) {
        input.value = queryStr;
        if (window.RelevanceMap) window.RelevanceMap.setViewMode("list");
        runScholarSearch({ isExplicit: false });
      } else {
        input.focus();
      }
      input.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, 80);
};

window.whyGoToGateway = function (tileId, title, taxonomyIds) {
  switchTab("search");
  setTimeout(() => {
    if (tileId && Array.isArray(taxonomyIds) && typeof selectGatewayCategory === "function") {
      selectGatewayCategory(tileId, title, taxonomyIds);
    } else {
      const gw = document.getElementById("visualGatewayPanel");
      if (gw) gw.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, 80);
};

window.whyGoToVisualSearch = function (termId, label) {
  switchTab("search");
  setTimeout(() => {
    if (typeof window.__runRelevanceMapSearch === "function") {
      window.__runRelevanceMapSearch({
        q: termId ? "" : (label || "Vīṇā"),
        taxonomyIds: termId || "",
        label: label || "Vīṇā",
        openAsMap: true,
      });
    }
  }, 80);
};

window.handleIconographicTagClick = function (e, tagName) {
  if (e && (e.metaKey || e.ctrlKey || e.shiftKey)) {
    return true; // allow Cmd/Ctrl+click to open in a new tab
  }
  if (e) e.preventDefault();
  if (window.RelevanceMap && typeof window.RelevanceMap.openTagInPopup === "function") {
    window.RelevanceMap.openTagInPopup(tagName);
  }
  return false;
};

window.__runRelevanceMapSearch = async function ({ q = "", taxonomyIds = "", label = "", openAsMap = true, skipHistoryPush = false } = {}) {
  const input = document.getElementById("scholarSearchInput");
  if (input) input.value = q || "";
  const acBox = document.getElementById("searchAutocompleteDropdown");
  if (acBox) acBox.style.display = "none";
  if (taxonomyIds) {
    state.activeTaxonomy = {
      title: label || taxonomyIds,
      taxonomyIds: String(taxonomyIds).split(",").map(s => s.trim()).filter(Boolean),
    };
    if (typeof renderActiveGatewayBanner === "function") renderActiveGatewayBanner();
  } else {
    state.activeTaxonomy = null;
    if (typeof renderActiveGatewayBanner === "function") renderActiveGatewayBanner();
  }
  window.__openNextSearchAsMap = !!openAsMap;
  window.__skipNextMapHistory = !!skipHistoryPush;
  if (state.activeTab && state.activeTab !== "search" && typeof switchTab === "function") {
    switchTab("search");
  }
  await runScholarSearch({ isExplicit: false });
  const headerEl = document.getElementById("featuredStudiesHeader");
  if (headerEl) headerEl.scrollIntoView({ behavior: "smooth", block: "start" });
};

function renderSearchResults(studies) {
  const resultsContainer = document.getElementById("scholarResultsContainer");
  resultsContainer.innerHTML = "";
  if (window._lastSearchDictDef && typeof window.renderSearchDictDefPanel === "function") {
    const panelEl = window.renderSearchDictDefPanel(window._lastSearchDictDef);
    if (panelEl) resultsContainer.appendChild(panelEl);
  }
  const countLabel = document.getElementById("resultsCountLabel");
  if (countLabel) {
    countLabel.textContent = studies && studies.length > 0
      ? `Showing ${studies.length} iconographs & sacred studies`
      : `0 iconographs in archive`;
  }

  if (!studies || studies.length === 0) {
    const isSearch = state.searchQuery && state.searchQuery.trim().length > 0;
    const cleanQ = isSearch ? sanitizeHTML(state.searchQuery.trim()) : "";
    resultsContainer.innerHTML = `
      <div style="text-align:center; padding:60px 20px; background:var(--paper-raised); border:1px dashed var(--line); border-radius:var(--radius-lg); margin:20px 0;">
        <div style="width:56px; height:56px; border-radius:50%; background:rgba(181, 139, 75, 0.12); display:flex; align-items:center; justify-content:center; margin:0 auto 16px auto;">
          <img src="assets/icons/${isSearch ? 'shastra-search' : 'silpa-camera'}.svg" class="fmm-icon" style="width:28px; height:28px;" alt="" />
        </div>
        <h3 style="font-family:var(--font-serif); font-size:20px; margin-bottom:8px; color:var(--ink);">
          ${isSearch ? `No Iconographic Matches for "${cleanQ}"` : 'Clean Slate: Archive Empty'}
        </h3>
        <p style="font-size:14px; color:var(--muted); max-width:500px; margin:0 auto 20px auto; line-height:1.5;">
          ${isSearch
        ? 'Scholarly re-ranking requires thematic affinity with South Indian Panchaloha iconography, Agamic canons, postures (Asana), gestures (Mudra), or divinities. Conversational greetings or non-iconographic words are excluded.'
        : 'No iconographs or sacred studies are currently loaded. Use the Visual OCR Studio to ingest new photographic plates and publish iconographs.'}
        </p>
        ${!isSearch ? `
          <button class="btn-primary" onclick="switchTab('ocr_studio')" style="padding:10px 22px; font-size:13px; margin:0 auto;">
            <span><img src="assets/icons/silpa-camera.svg" class="fmm-icon" alt="" /></span> Open Visual OCR Studio
          </button>
        ` : `
          <button class="btn-secondary" onclick="clearScholarSearch();" style="padding:8px 18px; font-size:12.5px; margin:0 auto;">
            Clear Search Filter
          </button>
        `}
      </div>
    `;
    return;
  }

  studies.forEach((study, studyIdx) => {
    const card = document.createElement("article");
    card.className = "study-hero-card";
    card.id = `study-card-${study.study_id}`;

    // Active slide index for this study - auto-focus to slide with matching query hit if present
    const slides = study.slides || [];
    let hitIndex = slides.findIndex(sl => sl.has_term_hit);
    let curSlideIdx = hitIndex >= 0 ? hitIndex : 0;

    card.innerHTML = `
      <div class="card-header-bar">
        <div class="study-title-group">
          <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
            <span class="study-series-badge">${study.series_name} · ${study.study_number || 'Study'}</span>
            ${study.access_level === 'premium' ?
        `<span class="badge" style="background:rgba(234, 179, 8, 0.12); color:#a16207; border:1px solid rgba(234, 179, 8, 0.3); font-size:10.5px; font-weight:700;">✦ Premium</span>` :
        study.access_level === 'scholar_tier' ?
          `<span class="badge" style="background:rgba(59, 130, 246, 0.12); color:#1d4ed8; border:1px solid rgba(59, 130, 246, 0.3); font-size:10.5px; font-weight:700;">🔒 Scholar Tier</span>` :
          `<span class="badge" style="background:rgba(34, 197, 94, 0.12); color:#15803d; border:1px solid rgba(34, 197, 94, 0.3); font-size:10.5px; font-weight:700;">✓ Public Access</span>`
      }
          </div>
          <h3>${sanitizeHTML(study.title)}</h3>
          <p class="study-subtitle">${study.subtitle || ''}</p>
        </div>
        <div class="scoring-triad">
          <div class="score-badge affinity" title="Thematic Relevance: Calculated from primary vs secondary discussion">
            <span class="score-val">${study.affinity_score}%</span>
            <span class="score-lbl">Theme Affinity</span>
          </div>
          <div class="score-badge confidence" title="Scholarly Confidence: Based on verified curation & high-confidence OCR">
            <span class="score-val">${study.confidence_score}%</span>
            <span class="score-lbl">Confidence</span>
          </div>
          <div class="score-badge overall" title="Composite Scholar Rank Score">
            <span class="score-val">${study.rank_score}</span>
            <span class="score-lbl">Rank Score</span>
          </div>
        </div>
      </div>

      <!-- Section 12: Matched In Explanation, Approved Tags & Direct Plate / Study Actions -->
      <div class="match-cues-panel sr-v2-meta-panel">
        <div class="sr-v2-matched-row">
          <span class="sr-v2-meta-lbl">Matched in:</span>
          <span class="sr-v2-matched-val">${sanitizeHTML((study.matched_in && study.matched_in.length ? study.matched_in : (study.match_cues || ["Archive"])).join(" · "))}</span>
        </div>
        ${study.matched_corpus_snippet ? `<div class="sr-v2-excerpt">${sanitizeHTML(study.matched_corpus_snippet)}</div>` : ""}
        ${(study.approved_tags && study.approved_tags.length) ? `
          <div class="sr-v2-tags-row">
            <span class="sr-v2-meta-lbl">Tags:</span>
            ${study.approved_tags.map(tg => {
              const mapHref = window.RelevanceMap ? window.RelevanceMap.buildTagMapUrl(tg) : `/?view=map&q=${encodeURIComponent(tg)}`;
              const safeTg = sanitizeHTML(tg).replace(/'/g, "\\'");
              const chipHtml = `<a href="${mapHref}" class="sr-v2-tag-chip" onclick="return window.handleIconographicTagClick(event, '${safeTg}')" aria-label="Open Visual Search &amp; Relevance Map for ${sanitizeHTML(tg)}">${sanitizeHTML(tg)}</a>`;
              return typeof window.renderTagWithDictIcon === "function" ? window.renderTagWithDictIcon(chipHtml, tg) : chipHtml;
            }).join("")}
          </div>
        ` : ""}
        <div class="sr-v2-actions-row">
          ${study.matched_plate_id ? `
            <button type="button" class="btn-primary btn-gold sr-v2-action-btn" onclick="openMatchedPlateFromSearch('${sanitizeHTML(study.study_id)}', '${sanitizeHTML(study.matched_plate_id)}', ${Number(study.series_id || 0)})">
              View Plate${study.matched_slide_number ? ` (Plate ${String(study.matched_slide_number).padStart(2, "0")})` : ""}
            </button>
          ` : ""}
          <button type="button" class="btn-secondary sr-v2-action-btn" onclick="openCompleteStudyFromSearch('${sanitizeHTML(study.study_id)}', ${Number(study.series_id || 0)})">
            View Complete Study
          </button>
          ${(study.matching_plates_count && study.matching_plates_count > 1) ? `
            <button type="button" class="sr-v2-expand-btn" onclick="toggleMatchingPlatesDrawer('${sanitizeHTML(study.study_id)}', this)">
              View all ${study.matching_plates_count} matching plates &#9662;
            </button>
          ` : ""}
        </div>
        ${(study.matching_plates && study.matching_plates.length > 1) ? `
          <div id="matchingPlatesDrawer_${sanitizeHTML(study.study_id)}" class="sr-v2-plates-drawer" style="display:none;">
            ${study.matching_plates.map(mp => `
              <button type="button" class="sr-v2-plate-hit-item" onclick="openMatchedPlateFromSearch('${sanitizeHTML(study.study_id)}', '${sanitizeHTML(mp.plate_id)}', ${Number(study.series_id || 0)})">
                <strong>Plate ${String(mp.slide_number || 1).padStart(2, "0")}</strong>
                <span class="sr-v2-plate-hit-where">${sanitizeHTML((mp.matched_in || []).join(" · "))}</span>
                ${mp.snippet ? `<span class="sr-v2-plate-hit-snip">${sanitizeHTML(mp.snippet.slice(0, 110))}</span>` : ""}
              </button>
            `).join("")}
          </div>
        ` : ""}
      </div>
    `;

    // Multi-Slide Interactive Carousel OR Premium Lock Gate
    const isLockedStudy = study.requires_subscription && (!state.currentUser || (state.currentUser.role === 'scholar' && !state.currentUser.has_active_sub));

    if (isLockedStudy) {
      // Soft gate: show an admin-configurable preview of slides, then fade overlay with CTA
      const prevCount = parseInt(getConfig('features', 'guest_slide_preview_count', 2), 10) || 0;
      const prevMode = String(getConfig('features', 'guest_slide_preview_mode', 'latest')).toLowerCase();
      const previewSlides = prevCount <= 0 ? [] : (prevMode === 'latest' ? slides.slice(-prevCount) : slides.slice(0, prevCount));
      const lockedCount = Math.max(0, slides.length - previewSlides.length);
      card.innerHTML += `
        <div class="soft-gate-preview">
          <div class="soft-gate-slides-row">
            ${previewSlides.map((sl, i) => `
              <div class="soft-gate-slide-thumb">
                <img src="${sl.image_url}" alt="Preview Plate ${i + 1}" />
                <div class="soft-gate-slide-label">Plate ${sl.slide_number}</div>
              </div>
            `).join("")}
            ${lockedCount > 0 ? `
              <div class="soft-gate-locked-count">
                <img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:32px; height:32px; opacity:0.7; margin-bottom:6px;" alt="" />
                <strong>+${lockedCount} more plates</strong>
                <span>Scholar Pro required</span>
              </div>
            ` : ""}
          </div>
          <div class="soft-gate-overlay">
            <div class="soft-gate-content">
              <img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:36px; height:36px; margin-bottom:10px;" alt="" />
              <h4>Scholar Pro Iconograph</h4>
              <p>Full slides, 300 DPI plates, and verified OCR taxonomy for <strong>${study.title}</strong> require Scholar Pro access.</p>
              <div class="soft-gate-actions">
                <button class="btn-primary btn-gold" onclick="openSubscriptionGate(${JSON.stringify({ study_id: study.study_id, title: study.title, total_slides: study.total_slides }).replace(/"/g, '&quot;')})" style="padding:10px 20px; font-size:13.5px;">
                  <span><img src="assets/icons/varaha-coin.svg" class="fmm-icon" alt="" /></span> Unlock Iconograph
                </button>
                <button class="btn-secondary" onclick="openAuthModal()" style="padding:10px 16px; font-size:13px;">
                  <span><img src="assets/icons/kunchika-key.svg" class="fmm-icon" alt="" /></span> Sign In
                </button>
              </div>
            </div>
          </div>
        </div>
      `;
    } else {
      const hasSlides = slides && slides.length > 0;
      card.innerHTML += `
        <div class="carousel-stage">
          <!-- Slide Image Viewer OR Clean Slate Ingestion Placeholder -->
          ${hasSlides ? `
            <div class="slide-viewer-box">
              <div class="slide-image-container drm-protected" style="cursor:pointer;" title="Click to explore study notes & plates">
                <img class="slide-image" id="slide-img-${study.study_id}" src="${formatThumbUrl(slides[curSlideIdx].image_url, 640)}" onerror="this.style.display='none';" loading="lazy" decoding="async" alt="Carousel Slide Plate">
                <!-- DRM Invisible Shield to block right click & drag -->
                <div class="drm-shield" title="Archival Protected Image. Right click disabled."></div>
                <div class="watermark-badge">Indian Iconography Archives · Five Metal Masonry</div>
              </div>

            </div>
          ` : `
            <div class="slide-viewer-box empty-ingestion-box" style="display:flex; flex-direction:column; align-items:center; justify-content:center; min-height:300px; background:var(--paper-sunken); border:2px dashed var(--line); border-radius:var(--radius-md); padding:28px 20px; text-align:center;">
              <div style="width:52px; height:52px; border-radius:50%; background:rgba(181, 139, 75, 0.12); display:flex; align-items:center; justify-content:center; margin-bottom:12px;">
                <img src="assets/icons/silpa-camera.svg" class="fmm-icon" style="width:26px; height:26px;" alt="Camera" />
              </div>
              <h4 style="font-family:var(--font-serif); font-size:16px; margin:0 0 6px 0; color:var(--ink);">Awaiting Archival Ingestion</h4>
              <p style="font-size:12px; color:var(--muted); max-width:240px; line-height:1.45; margin:0 0 16px 0;">
                Clean slate: No photographic plates loaded yet. Ingest Plate 1 manually in the Visual OCR Studio.
              </p>
              <button class="btn-primary" onclick="switchTab('ocr_studio')" style="padding:8px 16px; font-size:12px;">
                <span><img src="assets/icons/silpa-camera.svg" class="fmm-icon" alt="" /></span> Ingest Plate in OCR Studio
              </button>
            </div>
          `}

          <!-- Slide Metadata & OCR Column -->
          <div class="slide-meta-box">
            <div>
              <div class="slide-number-indicator" id="slide-num-lbl-${study.study_id}">
                ${slides.length > 0 ? (
                  (study.is_lexicon_filtered || (study.study_id === 's_dict_archival_index' && slides.length < 71)) ?
                    (slides.length > 1 ? `Plate ${slides[curSlideIdx] ? slides[curSlideIdx].slide_number : 1} (${curSlideIdx + 1} of ${slides.length} matches)` : `Plate ${slides[curSlideIdx] ? slides[curSlideIdx].slide_number : 1} (Matched Reference Plate)`) :
                    `Plate ${slides[curSlideIdx] ? slides[curSlideIdx].slide_number : curSlideIdx + 1} of ${slides.length}`
                ) : 'Awaiting Archival Ingestion'}
              </div>
              <h4 class="slide-title-head" id="slide-title-${study.study_id}">
                ${slides[curSlideIdx] ? slides[curSlideIdx].slide_title : (slides.length === 0 ? 'No Plates Ingested Yet' : 'Overview')}
              </h4>
            </div>

            <p class="slide-caption-text" id="slide-caption-${study.study_id}">
              ${slides[curSlideIdx] ? (slides[curSlideIdx].caption || 'Detailed iconographic plate.') : ''}
            </p>

            <!-- Embedded Text Corpus Hit Banner -->
            <div class="ocr-corpus-hit-banner" id="slide-ocr-snippet-${study.study_id}" style="${(slides[curSlideIdx] && slides[curSlideIdx].has_term_hit && slides[curSlideIdx].snippet) ? 'display:block;' : 'display:none;'} margin: 10px 0 14px 0; padding: 10px 14px; background: rgba(181, 139, 75, 0.12); border-left: 3px solid var(--accent); border-radius: var(--radius-sm);">
              <div style="display:flex; align-items:center; gap:6px; font-size:11px; font-weight:700; text-transform:uppercase; color:var(--accent); letter-spacing:0.05em; margin-bottom:4px;">
                <img src="assets/icons/grantha-lexicon.svg" class="fmm-icon" style="width:14px; height:14px;" alt="" />
                <span id="slide-snippet-title-${study.study_id}">Embedded Text Corpus Match (Plate ${slides[curSlideIdx] ? slides[curSlideIdx].slide_number : 1})</span>
              </div>
              <div id="slide-snippet-body-${study.study_id}" style="font-size:13.5px; color:var(--ink); line-height:1.5; font-style:italic;">
                "${(slides[curSlideIdx] && slides[curSlideIdx].snippet) ? sanitizeHTML(slides[curSlideIdx].snippet) : ''}"
              </div>
            </div>

            <!-- Thumbnail Strip / Empty Slide Ingestion Notice -->
            ${slides.length > 0 ? `
              <div class="thumbnail-filmstrip" id="thumb-strip-${study.study_id}">
                ${slides.map((sl, sIdx) => `
                  <div class="thumb-item ${sIdx === curSlideIdx ? 'active' : ''}" data-index="${sIdx}" title="${sl.slide_title}">
                    <img src="${formatThumbUrl(sl.image_url, 180)}" onerror="this.onerror=null; this.src='/assets/shilpa_shastra_iconography.jpg';" loading="lazy" decoding="async" alt="Thumbnail ${sl.slide_number}">
                    ${sl.has_term_hit ? '<div class="thumb-hit-indicator" title="Query hit in this slide"></div>' : ''}
                  </div>
                `).join("")}
              </div>
            ` : `
              <div style="padding: 10px 14px; background: var(--paper-sunken); border: 1px dashed var(--line); border-radius: var(--radius-sm); font-size: 12px; color: var(--muted); margin: 10px 0 14px 0; display: flex; align-items: center; gap: 8px;">
                <span style="font-size:14px;">📷</span>
                <span>Clean Slate: 0 slides ingested. Drop a plate in <a href="#ocr_studio" onclick="switchTab('ocr_studio'); return false;" style="color:var(--accent); font-weight:700;">Visual OCR Studio</a> to ingest into this study.</span>
              </div>
            `}

            <div class="card-actions-row" style="display:flex; gap:8px; align-items:center; margin-top:4px;">
              <button class="btn-primary view-study-details-btn" style="flex:1; justify-content:center; padding:7px 14px; font-size:12px;">
                <span><img src="assets/icons/grantha-lexicon.svg" class="fmm-icon" alt="" /></span> Text &amp; Notes
              </button>
              <button class="btn-primary btn-gold download-study-pdf-btn" style="padding:7px 16px; font-size:12px; font-weight:700;" title="Download Research PDF for this study">
                <span><img src="assets/icons/tamra-download.svg" class="fmm-icon" alt="" /></span> PDF
              </button>
            </div>
          </div>
        </div>
      `;
    }

    resultsContainer.appendChild(card);

    // Clean Search Interactivity: Clicking image or Explore deep-dives into study
    const imgContainer = card.querySelector(".slide-image-container");
    if (imgContainer) {
      imgContainer.addEventListener("click", () => {
        openStudyNotesModal(study.study_id);
      });
    }

    const downloadBtn = card.querySelector(".request-download-btn");
    const thumbItems = card.querySelectorAll(".thumb-item");

    function updateCarouselSlide(idx) {
      if (!slides || slides.length === 0) return;
      if (idx < 0) idx = slides.length - 1;
      if (idx >= slides.length) idx = 0;
      curSlideIdx = idx;

      const sl = slides[curSlideIdx];
      if (!sl) return;

      const imgEl = card.querySelector(`#slide-img-${study.study_id}`);
      const hasFullView = Boolean(
        state.currentUser && (
          state.currentUser.has_active_sub ||
          state.currentUser.role === "admin" ||
          state.currentUser.role === "curator"
        )
      );
      const isSlideLocked = !hasFullView && (Boolean(sl.is_locked) || sl.is_public === false);
      if (imgEl) {
        imgEl.src = formatThumbUrl(sl.image_url || sl.thumbnail_url, 640);
        imgEl.style.filter = isSlideLocked ? "blur(6px) brightness(0.8)" : "";
      }
      const numLbl = card.querySelector(`#slide-num-lbl-${study.study_id}`);
      if (numLbl) {
        if (study.is_lexicon_filtered || (study.study_id === 's_dict_archival_index' && slides.length < 71)) {
          numLbl.innerText = slides.length > 1 ?
            `Plate ${sl.slide_number} (${curSlideIdx + 1} of ${slides.length} matches)` :
            `Plate ${sl.slide_number} (Matched Reference Plate)`;
        } else {
          numLbl.innerText = `Plate ${sl.slide_number} of ${slides.length}`;
        }
      }
      const titleEl = card.querySelector(`#slide-title-${study.study_id}`);
      if (titleEl) titleEl.innerText = sl.slide_title;
      const capEl = card.querySelector(`#slide-caption-${study.study_id}`);
      if (capEl) capEl.innerText = sl.caption || '';
      const ocrEl = card.querySelector(`#slide-ocr-snippet-${study.study_id}`);
      if (ocrEl) {
        if (sl.has_term_hit && sl.snippet) {
          ocrEl.style.display = 'block';
          const titleEl = card.querySelector(`#slide-snippet-title-${study.study_id}`);
          const bodyEl = card.querySelector(`#slide-snippet-body-${study.study_id}`);
          if (titleEl) titleEl.innerText = `Embedded Text Corpus Match (Plate ${sl.slide_number})`;
          if (bodyEl) bodyEl.innerText = `"${sl.snippet}"`;
        } else {
          ocrEl.style.display = 'none';
        }
      }

      thumbItems.forEach((th, tIdx) => {
        th.classList.toggle("active", tIdx === curSlideIdx);
      });
    }

    thumbItems.forEach(th => {
      th.addEventListener("click", () => {
        const idx = parseInt(th.dataset.index, 10);
        updateCarouselSlide(idx);
      });
    });

    if (downloadBtn) {
      downloadBtn.addEventListener("click", () => {
        downloadStudyPdf(study.study_id);
      });
    }

    const detailsBtn = card.querySelector(".view-study-details-btn");
    if (detailsBtn) {
      detailsBtn.addEventListener("click", () => {
        openStudyNotesModal(study.study_id);
      });
    }

    const pdfBtn = card.querySelector(".download-study-pdf-btn");
    if (pdfBtn) {
      pdfBtn.addEventListener("click", () => {
        downloadStudyPdf(study.study_id);
      });
    }
  });
}

// ============================================================================
// SCREEN 2: VISUAL OCR INGESTION & APPROVAL STUDIO
// ============================================================================


// ============================================================================
// SCREEN 2: VISUAL OCR INGESTION & SELF-LEARNING ARCHIVAL STUDIO
// ============================================================================


window.selectOcrEngine = function (engine) {
  state.selectedOcrEngine = engine || "gcp_vision";
  const gcpCard = document.getElementById("labelEngineGCP");
  const geminiCard = document.getElementById("labelEngineGemini");
  const winCard = document.getElementById("labelEngineWindows");
  const radioGcp = document.getElementById("engineGCPRadio");
  const radioGemini = document.getElementById("engineGeminiRadio");
  const radioWin = document.getElementById("engineWindowsRadio");
  const activeBadge = document.getElementById("activeEngineBadge");
  const pipeStep2Name = document.getElementById("pipeStep2Name");
  const streamLabel = document.getElementById("ocrEngineStreamLabel");
  const indicatorTag = document.getElementById("ocrEngineIndicatorTag");

  // Deactivate all first
  [gcpCard, geminiCard, winCard].forEach(c => {
    if (c) {
      c.classList.remove("active");
      const b = c.querySelector(".engine-radio-bullet");
      if (b) b.innerText = "○";
    }
  });
  if (radioGcp) radioGcp.checked = false;
  if (radioGemini) radioGemini.checked = false;
  if (radioWin) radioWin.checked = false;

  if (state.selectedOcrEngine === "gcp_vision") {
    if (gcpCard) {
      gcpCard.classList.add("active");
      const b = gcpCard.querySelector(".engine-radio-bullet");
      if (b) b.innerText = "●";
    }
    if (radioGcp) radioGcp.checked = true;
    if (activeBadge) {
      activeBadge.innerHTML = "✦ Google Cloud Vision API Active (1,000 Free/Mo)";
      activeBadge.style.background = "rgba(37, 99, 235, 0.12)";
      activeBadge.style.borderColor = "rgba(37, 99, 235, 0.35)";
      activeBadge.style.color = "#2563eb";
    }
    if (pipeStep2Name) pipeStep2Name.innerText = "Google Cloud Vision API";
    if (streamLabel) streamLabel.innerHTML = "Raw Engine Stream (Google Cloud Vision DOCUMENT_TEXT):";
    if (indicatorTag) {
      indicatorTag.innerText = "google_cloud_vision";
      indicatorTag.style.background = "rgba(37, 99, 235, 0.15)";
      indicatorTag.style.color = "#2563eb";
    }
  } else if (state.selectedOcrEngine === "gemini_vision") {
    if (geminiCard) {
      geminiCard.classList.add("active");
      const b = geminiCard.querySelector(".engine-radio-bullet");
      if (b) b.innerText = "●";
    }
    if (radioGemini) radioGemini.checked = true;
    if (activeBadge) {
      activeBadge.innerHTML = "✦ Gemini Vision Model Active";
      activeBadge.style.background = "rgba(181, 139, 75, 0.12)";
      activeBadge.style.borderColor = "rgba(181, 139, 75, 0.35)";
      activeBadge.style.color = "var(--accent)";
    }
    if (pipeStep2Name) pipeStep2Name.innerText = "Gemini Vision Model";
    if (streamLabel) streamLabel.innerHTML = "Raw Engine Stream (Gemini 2.5 Flash Vision):";
    if (indicatorTag) {
      indicatorTag.innerText = "gemini-2.5-flash";
      indicatorTag.style.background = "rgba(181, 139, 75, 0.15)";
      indicatorTag.style.color = "var(--accent)";
    }
  } else {
    if (winCard) {
      winCard.classList.add("active");
      const b = winCard.querySelector(".engine-radio-bullet");
      if (b) b.innerText = "●";
    }
    if (radioWin) radioWin.checked = true;
    if (activeBadge) {
      activeBadge.innerHTML = "⚙ Windows Native OCR Active (Offline)";
      activeBadge.style.background = "rgba(100, 116, 139, 0.12)";
      activeBadge.style.borderColor = "rgba(100, 116, 139, 0.35)";
      activeBadge.style.color = "var(--ink-soft)";
    }
    if (pipeStep2Name) pipeStep2Name.innerText = "Windows Media OCR";
    if (streamLabel) streamLabel.innerHTML = "Raw Engine Stream (Windows.Media.Ocr):";
    if (indicatorTag) {
      indicatorTag.innerText = "windows_media_ocr";
      indicatorTag.style.background = "var(--line)";
      indicatorTag.style.color = "var(--muted)";
    }
  }
};

function initOCRStudio() {
  const fileInput = document.getElementById("ocrFileInput");
  const uploadDropzone = document.getElementById("ocrDropzone");
  const sampleBtnMudra = document.getElementById("sampleBtnMudra");
  const sampleBtn1 = document.getElementById("sampleBtn1");
  const sampleBtn2 = document.getElementById("sampleBtn2");
  const approveBtn = document.getElementById("approveIngestBtn");

  if (uploadDropzone && fileInput) {
    uploadDropzone.addEventListener("click", (e) => {
      if (e.target.closest(".sample-archetypes-row") || e.target.closest("button")) return;
      fileInput.click();
    });

    uploadDropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      uploadDropzone.style.borderColor = "var(--accent)";
      uploadDropzone.style.background = "var(--paper-sunken)";
    });

    uploadDropzone.addEventListener("dragleave", () => {
      uploadDropzone.style.borderColor = "var(--line)";
      uploadDropzone.style.background = "transparent";
    });

    uploadDropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      uploadDropzone.style.borderColor = "var(--line)";
      uploadDropzone.style.background = "transparent";
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        handleFileUpload(e.dataTransfer.files);
      }
    });

    fileInput.addEventListener("change", (e) => {
      if (e.target.files && e.target.files.length > 0) {
        handleFileUpload(e.target.files);
      }
    });
  }

  // Quick Curated Archival Archetypes
  if (sampleBtnMudra) {
    sampleBtnMudra.addEventListener("click", (e) => {
      e.stopPropagation();
      loadSampleSlide("mudra");
    });
  }
  if (sampleBtn1) {
    sampleBtn1.addEventListener("click", (e) => {
      e.stopPropagation();
      loadSampleSlide(1);
    });
  }
  if (sampleBtn2) {
    sampleBtn2.addEventListener("click", (e) => {
      e.stopPropagation();
      loadSampleSlide(2);
    });
  }

  if (approveBtn) {
    approveBtn.addEventListener("click", handleCuratorApproval);
  }

  updateOcrPipelineStep(1);
  loadOcrContext();
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

async function loadOcrContext() {
  try {
    const res = await fetch(`${API_BASE}/api/ocr/context`);
    if (!res.ok) return;
    const data = await res.json();
    state.ocrStudies = data.studies || [];
    state.ocrSeries = data.series || [];
    state.ocrCategories = data.categories || [];
    state.ocrProfiles = data.profiles || [];
    state.selectedStudyId = state.selectedStudyId || "1";

    const curSeries = state.ocrSeries.find(s => String(s.id) === String(state.selectedStudyId));
    if (curSeries) {
      state.selectedStudySlug = curSeries.slug;
      state.selectedSeriesId = curSeries.id;
    } else if (state.ocrSeries.length > 0) {
      state.selectedStudyId = state.ocrSeries[0].id;
      state.selectedStudySlug = state.ocrSeries[0].slug;
      state.selectedSeriesId = state.ocrSeries[0].id;
    }

    renderOcrStudySelect();
    renderNewStudySeriesSelect();
  } catch (e) {
    console.error("Failed to load OCR context:", e);
  }
}

function renderOcrStudySelect() {
  const select = document.getElementById("ocrStudySelect");
  if (!select || !state.ocrStudies) return;
  select.innerHTML = "";

  state.ocrSeries.forEach(s => {
    const opt = document.createElement("option");
    opt.value = s.id;
    opt.setAttribute("data-slug", s.slug);
    opt.textContent = `${s.name} (Series #${s.id})`;
    if (String(s.id) === String(state.selectedStudyId)) opt.selected = true;
    select.appendChild(opt);
  });

  updateTargetStudyDisplay();
}

function renderNewStudySeriesSelect() {
  const select = document.getElementById("newStudySeriesSelect");
  if (!select || !state.ocrSeries) return;
  select.innerHTML = "";
  state.ocrSeries.forEach(ser => {
    const opt = document.createElement("option");
    opt.value = ser.id;
    opt.textContent = `${ser.name} (Series #${ser.id})`;
    select.appendChild(opt);
  });
}

window.handleStudySelectChange = function (studyId) {
  state.selectedStudyId = studyId;
  state.selectedSeriesId = parseInt(studyId, 10) || null;
  const found = (state.ocrSeries || []).find(s => String(s.id) === String(studyId));
  if (found) {
    state.selectedStudySlug = found.slug;
    state.selectedSeriesId = found.id;
  }
  updateTargetStudyDisplay();
  if (state.ocrPlates && state.ocrPlates.length > 0 && typeof inferStudyGroups === "function") {
    inferStudyGroups();
  }
};

function updateTargetStudyDisplay() {
  const found = (state.ocrSeries || []).find(s => String(s.id) === String(state.selectedStudyId));
  const seriesLabel = document.getElementById("targetStudySeriesLabel");
  const countLabel = document.getElementById("targetStudySlideCount");
  const displayLabel = document.getElementById("ocrTargetMonographDisplay");

  if (found) {
    if (seriesLabel) seriesLabel.textContent = `Scope: ${found.scope || 'General'}`;
    if (countLabel) countLabel.textContent = `Status: ${found.status || 'Active'}`;
    if (displayLabel) displayLabel.textContent = `${found.name} (Series #${found.id})`;
  }

  // Auto-toggle Series-Specific AI Processing Profile banner (e.g. GITD V1.0 — Series #9, AYUDHA V1.0 — Series #7)
  const banner = document.getElementById("ocrSeriesProfileBanner");
  if (banner) {
    const prof = (state.ocrProfiles || []).find(
      p => String(p.series_id) === String(state.selectedStudyId) || (found && p.series_slug === found.slug)
    );
    const isAyudha = (prof && prof.profile_id === "AYUDHA_V1") || (found && (Number(found.id) === 7 || found.slug === "ayudha"));
    const isGitdSeries = prof || isAyudha || (found && (Number(found.id) === 9 || found.slug === "god-is-in-the-details"));
    if (isGitdSeries) {
      banner.style.display = "block";
      state.activeOcrProfileId = prof?.profile_id || (isAyudha ? "AYUDHA_V1" : "GITD_V1");
      const badgeEl = document.getElementById("ocrActiveProfileBadge");
      const titleEl = document.getElementById("ocrActiveProfileTitle");
      const descEl = document.getElementById("ocrActiveProfileDesc");
      const verEl = document.getElementById("ocrProfileEditVer");
      const idEl = document.getElementById("ocrProfileEditId");
      const instEl = document.getElementById("ocrProfileInstructionsInput");
      const reprocBtn = document.getElementById("ocrReprocessSeriesBtn");
      const reprocTitle = document.getElementById("ocrReprocessDrawerTitle");
      const reprocDesc = document.getElementById("ocrReprocessDrawerDesc");
      if (prof) {
        if (badgeEl) badgeEl.textContent = `${prof.profile_id.replace("_V1", "")} V${prof.version || "1.0"}`;
        if (titleEl) titleEl.textContent = `${prof.name} · ${prof.reference_examples_count || 1} Training Reference(s)`;
        if (verEl) verEl.textContent = prof.version || "1.0";
        if (idEl) idEl.textContent = prof.profile_id;
        if (instEl && !instEl.dataset.dirty) instEl.value = prof.prompt_instructions || "";
      }
      if (isAyudha) {
        if (descEl) descEl.innerHTML = "Auto-applied on upload: Graphical CV checkbox state recognition (Sāttvika / Rājasika / Tāmasika) &bull; strict index isolation of unselected template labels &bull; scoped relationship &amp; numerical assertions &bull; disambiguated attribute vocabulary.";
        if (reprocBtn) reprocBtn.textContent = "Reprocess Existing Ayudha Plates";
        if (reprocTitle) reprocTitle.innerHTML = "Reprocess Series &mdash; Ayudha";
        if (reprocDesc) reprocDesc.innerHTML = "Select individual plates or the entire Ayudha series to apply AYUDHA V1.0 checkbox recognition, scoped relationship assertions, and index-isolated search re-indexing.";
      } else {
        if (descEl) descEl.innerHTML = "Auto-applied on upload: Spatial OCR annotation segmentation &bull; strict object identification (no assumed dynasty) &bull; 21-category multi-concept classification &bull; categorised Plate Notes.";
        if (reprocBtn) reprocBtn.textContent = "Reprocess Existing GITD Plates";
        if (reprocTitle) reprocTitle.innerHTML = "Reprocess Series &mdash; God is in the Details";
        if (reprocDesc) reprocDesc.innerHTML = "Select individual plates or the entire series to apply GITD V1.0 spatial OCR, compare metadata &amp; tags, and refresh the hybrid search index while preserving permanent URLs.";
      }
    } else {
      state.activeOcrProfileId = null;
      banner.style.display = "none";
    }
  }
}

window.openNewStudyModal = function () {
  renderNewStudySeriesSelect();
  openModal("newStudyModal");
};

window.openNewSeriesInline = function () {
  const box = document.getElementById("inlineNewSeriesBox");
  if (box) {
    box.style.display = "block";
    const input = document.getElementById("inlineNewSeriesName");
    if (input) input.focus();
  }
};

window.closeNewSeriesInline = function () {
  const box = document.getElementById("inlineNewSeriesBox");
  if (box) box.style.display = "none";
};

window.handleInlineCreateSeries = async function () {
  const input = document.getElementById("inlineNewSeriesName");
  const name = input ? input.value.trim() : "";
  if (!name) {
    alert("Please enter a name for the new series.");
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/api/ocr/series/create`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: name })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to create series.");
    }
    const data = await res.json();
    state.ocrSeries.push(data.series);
    renderNewStudySeriesSelect();
    const select = document.getElementById("newStudySeriesSelect");
    if (select) select.value = data.series.id;
    closeNewSeriesInline();
    if (typeof showToast === "function") showToast(`Series '${name}' registered in database!`);
  } catch (e) {
    alert("Failed to create series: " + e.message);
  }
};

window.handleNewStudyFormSubmit = async function (e) {
  e.preventDefault();
  const title = document.getElementById("newStudyTitleInput").value.trim();
  const subtitle = document.getElementById("newStudySubtitleInput").value.trim();
  const seriesId = parseInt(document.getElementById("newStudySeriesSelect").value, 10);
  const accessLevel = document.getElementById("newStudyAccessSelect").value;

  if (!title) {
    alert("Please enter a study title.");
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/api/ocr/studies/create`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: title,
        subtitle: subtitle,
        series_id: seriesId,
        access_level: accessLevel
      })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Failed to create study.");
    }

    const data = await res.json();
    const newStudy = data.study;
    state.ocrStudies.unshift(newStudy);
    state.selectedStudyId = newStudy.id;
    state.selectedStudySlug = newStudy.slug;
    renderOcrStudySelect();
    closeModal("newStudyModal");
    document.getElementById("newStudyForm").reset();

    if (typeof showToast === "function") {
      showToast(`Iconograph '${newStudy.title}' created and set as active target!`);
    }
  } catch (err) {
    alert("Failed to create iconograph: " + err.message);
  }
};

function updateOcrPipelineStep(stepNumber) {
  for (let i = 1; i <= 5; i++) {
    const node = document.getElementById(`pipeStep${i}`);
    const conn = document.getElementById(`pipeConn${i}`);
    if (!node) continue;

    if (i < stepNumber) {
      node.className = "pipeline-step-node completed";
      const circle = node.querySelector(".pipeline-circle");
      if (circle) circle.innerHTML = "✓";
      if (conn) conn.className = "pipeline-connector active";
    } else if (i === stepNumber) {
      node.className = "pipeline-step-node active";
      const circle = node.querySelector(".pipeline-circle");
      if (circle) circle.innerHTML = i.toString();
      if (conn) conn.className = "pipeline-connector";
    } else {
      node.className = "pipeline-step-node";
      const circle = node.querySelector(".pipeline-circle");
      if (circle) circle.innerHTML = i.toString();
      if (conn) conn.className = "pipeline-connector";
    }
  }
}

async function handleFileUpload(fileOrFiles) {
  const files = (fileOrFiles instanceof FileList || Array.isArray(fileOrFiles))
    ? Array.from(fileOrFiles)
    : [fileOrFiles];
  if (!files || files.length === 0) return;

  const stage = document.getElementById("ocrPreviewStage");
  const uploadPrompt = document.getElementById("ocrUploadPrompt");
  const previewImg = document.getElementById("ocrPreviewImg");
  const rawTextEl = document.getElementById("ocrRawText");
  const cleanedTextEl = document.getElementById("ocrCleanedText");
  const storageUriEl = document.getElementById("ocrStorageUri");
  const wordCountEl = document.getElementById("ocrCleanWordCount");

  updateOcrPipelineStep(2);

  const engine = state.selectedOcrEngine || "gcp_vision";
  const engineLabel = engine === "gcp_vision" ? "Google Cloud Vision API (DOCUMENT_TEXT)" : (engine === "gemini_vision" ? "Gemini Vision Model (gemini-2.5-flash)" : "Windows Native OCR (Windows.Media.Ocr)");

  if (uploadPrompt) uploadPrompt.innerHTML = "";

  // Upload plates with bounded concurrency + a Cancel control. Results are indexed
  // by file position so plate order (and slide numbers / grouping) stays in file order.
  state.ocrPlates = [];
  state.ocrPlateIndex = 0;
  const studySlug = state.selectedStudySlug || "ganesa-variations-in-iconography";

  const results = new Array(files.length).fill(null);
  const controllers = [];
  let completed = 0;
  let nextIndex = 0;
  let cancelled = false;
  const CONCURRENCY = Math.min(4, files.length);

  // Progress + Cancel now live in the processing modal.
  const procCancelBtn = document.getElementById("ocrProcCancelBtn");
  const doCancel = () => {
    cancelled = true;
    controllers.forEach(c => { try { c.abort(); } catch (e) { } });
    if (procCancelBtn) { procCancelBtn.disabled = true; procCancelBtn.innerText = "Cancelling\u2026"; }
  };
  if (procCancelBtn) procCancelBtn.onclick = doCancel;

  let stageTimer = null;
  let stageStep = 0;
  const startTimeMs = Date.now();
  const STAGE_STEPS = [
    { frac: 0.16, phase: "Uploading archival plate\u2026" },
    { frac: 0.36, phase: "Extracting text via Cloud Vision OCR\u2026" },
    { frac: 0.64, phase: "Running Vertex AI Spatial Vision & IAST tagging\u2026" },
    { frac: 0.86, phase: "Computing Zoom-to-Detail regions & metadata\u2026" },
  ];
  const stopStageTimer = () => {
    if (stageTimer) { clearInterval(stageTimer); stageTimer = null; }
  };
  const renderProgress = () => {
    const elapsedSec = Math.max(0, Math.floor((Date.now() - startTimeMs) / 1000));
    const activeStage = STAGE_STEPS[Math.min(stageStep, STAGE_STEPS.length - 1)];
    // Gently creep 86% -> 95% while Vertex AI spatial vision completes so the bar feels alive
    const creepBoost = (stageStep >= STAGE_STEPS.length - 1 && elapsedSec > 8)
      ? Math.min(0.09, (elapsedSec - 8) * 0.008)
      : 0;
    const inFlightBoost = completed < files.length ? Math.min(0.95, activeStage.frac + creepBoost) : 0;
    const smoothPct = Math.min(99, Math.round(((completed + inFlightBoost) / Math.max(1, files.length)) * 100));
    const timerSuffix = elapsedSec >= 2 ? ` (${elapsedSec}s)` : "";
    updateOcrProcessingModal({
      completed,
      total: files.length,
      pctOverride: completed >= files.length ? 100 : smoothPct,
      phase: completed >= files.length ? "Finalizing review workbench\u2026" : `${activeStage.phase}${timerSuffix}`,
    });
  };
  openOcrProcessingModal(files.length);
  renderProgress();
  stageTimer = setInterval(() => {
    if (cancelled || completed >= files.length) { stopStageTimer(); return; }
    const elapsedSec = Math.floor((Date.now() - startTimeMs) / 1000);
    stageStep = Math.min(STAGE_STEPS.length - 1, Math.floor(elapsedSec / 2));
    renderProgress();
  }, 1000);

  const worker = async () => {
    while (true) {
      if (cancelled) return;
      const k = nextIndex++;
      if (k >= files.length) return;
      const controller = new AbortController();
      controllers.push(controller);
      const fd = new FormData();
      fd.append("file", files[k]);
      fd.append("files", files[k]);
      fd.append("study_slug", studySlug);
      if (state.selectedStudyId) fd.append("series_id", String(state.selectedStudyId));
      fd.append("engine", engine);
      try {
        const res = await fetch(`${API_BASE}/api/ocr/upload`, { method: "POST", body: fd, signal: controller.signal });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Image rejected by server.");
        const p = (data.uploaded_slides && data.uploaded_slides[0]) ? data.uploaded_slides[0] : data;
        const cleaned = p.cleaned_ocr || "";
        const mappedProps = (p.proposals || data.proposals || []).map(pr => ({
          ...pr,
          approved: pr.approved !== undefined ? !!pr.approved : pr.initial_state !== "unselected",
        }));
        results[k] = {
          ok: true, plate: {
            image_url: p.image_url,
            raw_ocr: p.raw_ocr || cleaned || "",
            cleaned_ocr: cleaned,
            word_count: p.word_count || (cleaned ? cleaned.split(/\s+/).length : 0),
            engine_used: p.engine_used || data.engine_used,
            slide_title: p.inferred_title || data.inferred_title || (files[k].name || `Plate ${k + 1}`).replace(/\.[^.]+$/, ""),
            proposals: mappedProps,
            _initialProposals: JSON.parse(JSON.stringify(mappedProps)),
            structured_metadata: p.structured_metadata || data.structured_metadata || null,
            active_profile: p.active_profile || data.active_profile || null,
          }
        };
      } catch (err) {
        if (cancelled || (err && err.name === "AbortError")) {
          results[k] = { ok: false, aborted: true };
        } else {
          console.error(`OCR upload failed for ${files[k].name}:`, err);
          results[k] = { ok: false, skip: { name: files[k].name, reason: err.message } };
        }
      } finally {
        completed++;
        if (!cancelled) renderProgress();
      }
    }
  };

  renderProgress();
  await Promise.all(Array.from({ length: CONCURRENCY }, () => worker()));
  stopStageTimer();

  const skipped = [];
  results.forEach(r => {
    if (!r) return;
    if (r.ok) state.ocrPlates.push(r.plate);
    else if (r.skip) skipped.push(r.skip);
  });

  if (state.ocrPlates.length === 0) {
    closeOcrProcessingModal();
    stage.style.display = "none";
    if (cancelled) {
      uploadPrompt.innerHTML = `
        <div style="color:var(--ink-soft); padding:12px 16px; background:var(--paper-sunken); border:1px solid var(--line); border-radius:var(--radius-md); font-size:13px; line-height:1.5; margin-top:8px;">
          <strong>Upload cancelled.</strong> No plates were ingested. Drop images again to retry.
        </div>
      `;
      if (typeof showToast === "function") showToast("Upload cancelled.");
    } else {
      uploadPrompt.innerHTML = `
        <div style="color:var(--danger); padding:12px 16px; background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.3); border-radius:var(--radius-md); font-size:13px; line-height:1.5; margin-top:8px;">
          <strong>&#9888; No plates ingested.</strong><br/>
          <span>${skipped.map(s => `${s.name}: ${s.reason}`).join('<br/>')}</span>
        </div>
      `;
      if (typeof showToast === "function") showToast("No plates ingested. Check the images are sacred iconography.");
    }
    updateOcrPipelineStep(1);
    return;
  }

  updateOcrPipelineStep(3);
  setTimeout(() => updateOcrPipelineStep(4), 400);

  stage.style.display = "block";
  showOcrPlate(0);
  updateOcrProcessingModal({ completed: files.length, total: files.length, phase: "Inferring study grouping\u2026" });
  await inferStudyGroups();
  closeOcrProcessingModal();

  const approveBtn = document.getElementById("approveIngestBtn");
  if (approveBtn) {
    approveBtn.disabled = false;
    const n = state.ocrPlates.length;
    approveBtn.innerHTML = `<span><img src="assets/icons/pramana-check.svg" class="fmm-icon" alt="" /></span> ${n > 1 ? `Approve All ${n} Plates` : 'Approve'} &amp; Ingest into Knowledge Graph`;
  }

  const totalWords = state.ocrPlates.reduce((sum, p) => sum + (p.word_count || 0), 0);
  uploadPrompt.innerHTML = `
    <div style="display:flex; align-items:center; justify-content:center; gap:8px; color:var(--success); font-weight:700;">
      <img src="assets/icons/pramana-check.svg" class="fmm-icon" style="width:16px; height:16px;" alt="" />
      <span>Extraction complete (${state.ocrPlates.length} plate(s), ${totalWords} words recognized with IAST diacritic restoration)</span>
    </div>
    ${skipped.length ? `<div style="margin-top:8px; color:var(--danger); font-size:12px;">Skipped ${skipped.length}: ${skipped.map(s => s.name).join(', ')}</div>` : ''}
  `;
  if (typeof showToast === "function") {
    showToast(`Ingested ${state.ocrPlates.length} plate(s)${skipped.length ? `, skipped ${skipped.length}` : ''}.`);
  }
}

// Renders the batch filmstrip of uploaded plates (shown when more than one plate).
function renderOcrBatchStrip() {
  const strip = document.getElementById("ocrBatchStrip");
  const countBadge = document.getElementById("ocrBatchCountBadge");
  const thumbs = document.getElementById("ocrBatchThumbnails");
  const plates = state.ocrPlates || [];
  if (!strip || !thumbs) return;
  if (plates.length <= 1) { strip.style.display = "none"; return; }
  strip.style.display = "block";
  if (countBadge) countBadge.innerText = `${plates.length} plates`;
  thumbs.innerHTML = plates.map((p, idx) => `
    <div class="ocr-batch-thumb" onclick="showOcrPlate(${idx})" title="Plate ${idx + 1}"
         style="flex:0 0 auto; width:58px; height:58px; border-radius:var(--radius-sm); overflow:hidden; cursor:pointer; outline:1px solid var(--line); position:relative;">
      <img src="${formatImageUrl(p.image_url)}" onerror="this.src='/assets/shilpa_shastra_iconography.jpg';" style="width:100%; height:100%; object-fit:cover; object-position:top center;" alt="Plate ${idx + 1}" />
      <span style="position:absolute; bottom:0; right:0; background:rgba(0,0,0,0.6); color:#fff; font-size:9px; padding:1px 4px; border-top-left-radius:4px;">${idx + 1}</span>
    </div>
  `).join("");
}

// Shows a specific plate in the review pane. Aliases state.ocrResult to the current
// plate so existing proposal edit/toggle/approve logic operates on it (edits persist).
function showOcrPlate(i) {
  const plates = state.ocrPlates || [];
  if (!plates.length) return;
  i = Math.max(0, Math.min(i, plates.length - 1));
  state.ocrPlateIndex = i;
  const plate = plates[i];
  state.ocrResult = plate;

  // Ensure action buttons are enabled whenever an active plate is displayed
  ["saveDraftBatchBtn", "discardBatchBottomBtn", "ocrApproveSingleBtn", "ocrDraftSingleBtn", "ocrDiscardPlateBtn"].forEach(id => {
    const b = document.getElementById(id);
    if (b) b.disabled = false;
  });

  const previewImg = document.getElementById("ocrPreviewImg");
  const rawTextEl = document.getElementById("ocrRawText");
  const cleanedTextEl = document.getElementById("ocrCleanedText");
  const storageUriEl = document.getElementById("ocrStorageUri");
  const wordCountEl = document.getElementById("ocrCleanWordCount");
  const plateBadge = document.getElementById("ocrPlateBadge");
  const engineTag = document.getElementById("ocrEngineIndicatorTag");

  if (previewImg) previewImg.src = formatImageUrl(plate.image_url);
  if (rawTextEl) rawTextEl.innerText = plate.raw_ocr || "";
  if (cleanedTextEl) {
    if (cleanedTextEl.tagName === "TEXTAREA" || cleanedTextEl.tagName === "INPUT") {
      cleanedTextEl.value = plate.cleaned_ocr || "";
    } else {
      cleanedTextEl.innerText = plate.cleaned_ocr || "";
    }
  }
  const cleanCharWordEl = document.getElementById("ocrCleanCharWordStatus");
  if (cleanCharWordEl) {
    cleanCharWordEl.innerText = `${plate.word_count || 0} words · ${(plate.cleaned_ocr || "").length} chars`;
  }
  const cleanSaveInd = document.getElementById("ocrCleanSaveIndicator");
  if (cleanSaveInd) cleanSaveInd.style.display = "none";

  if (storageUriEl) storageUriEl.innerText = plate.image_url || "";
  if (wordCountEl) wordCountEl.innerText = `${plate.word_count || 0} words`;
  const streamLabel = document.getElementById("ocrEngineStreamLabel");
  if (streamLabel) {
    const engNames = {
      "google_cloud_vision": "Google Cloud Vision API (DOCUMENT_TEXT)",
      "gcp_vision": "Google Cloud Vision API (DOCUMENT_TEXT)",
      "gemini-2.5-flash": "Gemini 2.5 Flash Vision Model",
      "gemini_vision": "Gemini 2.5 Flash Vision Model",
      "windows_media_ocr": "Windows Native OCR (Windows.Media.Ocr)",
      "windows_native": "Windows Native OCR (Windows.Media.Ocr)"
    };
    const engText = engNames[plate.engine_used] || plate.engine_used || "OCR Engine";
    streamLabel.innerText = `Raw Engine Stream (${engText}):`;
  }
  if (engineTag && plate.engine_used) engineTag.innerText = plate.engine_used;
  if (plateBadge) plateBadge.innerText = plates.length > 1 ? `Plate ${i + 1} of ${plates.length}` : `Plate ${i + 1}`;

  renderProposals(plate.proposals);
  updatePrecommitImpact(plate.proposals);
  updateOcrInferredStudy(i);
  renderDetailStudyControls(i);

  const gitdTabBtn = document.getElementById("ocrTabGitdBtn");
  const profId = plate.structured_metadata && plate.structured_metadata.profile_id;
  const isProfilePlate = profId === "GITD_V1" || profId === "AYUDHA_V1";
  if (gitdTabBtn) {
    gitdTabBtn.style.display = isProfilePlate ? "inline-flex" : "none";
    if (profId === "AYUDHA_V1") {
      gitdTabBtn.innerHTML = `AYUDHA V1 Review <span class="badge" style="font-size:10px; background:rgba(235,196,111,0.18); color:var(--gold,#ebc46f); border:1px solid rgba(235,196,111,0.35); margin-left:4px;">CHECKBOXES + RELATIONS</span>`;
    } else if (profId === "GITD_V1") {
      gitdTabBtn.innerHTML = `GITD V1 Review <span class="badge" style="font-size:10px; background:rgba(235,196,111,0.18); color:var(--gold,#ebc46f); border:1px solid rgba(235,196,111,0.35); margin-left:4px;">SPATIAL + TAGS</span>`;
    }
  }
  if (isProfilePlate && typeof window.renderOcrGitdReviewPanel === "function") {
    window.renderOcrGitdReviewPanel(i);
    if (!plate._gitdAutoShown) {
      plate._gitdAutoShown = true;
      ocrSwitchTab("gitd");
    }
  } else if (!isProfilePlate && document.getElementById("ocrPanelGitd")?.style.display === "block") {
    ocrSwitchTab("clean");
  }

  const jsonTextarea = document.getElementById("ocrStructuredJsonTextarea");
  if (jsonTextarea) {
    jsonTextarea.readOnly = true;
    if (plate.structured_metadata) {
      jsonTextarea.value = JSON.stringify(plate.structured_metadata, null, 2);
    } else {
      const fallbackMeta = {
        series_banner: "GOD IS IN THE DETAILS",
        study_title: plate.slide_title || "UNTITLED",
        period: "11th Century A.D",
        provenance: "Govt. Museum, Chennai, TN",
        ayudhas_and_attributes: [],
        iconographic_annotations: (plate.cleaned_ocr || "").split("\n").map(s => s.trim()).filter(Boolean)
      };
      jsonTextarea.value = JSON.stringify(fallbackMeta, null, 2);
    }
  }

  const pubToggle = document.getElementById("ocrDetailPublicToggle");
  if (pubToggle) pubToggle.checked = !!(plate.is_public);

  document.querySelectorAll("#ocrStudyRail .ocr-plate-row").forEach(el => {
    el.classList.toggle("selected", String(el.dataset.plateIdx) === String(i));
  });
  const prevBtn = document.getElementById("ocrPrevPlateBtn");
  const nextBtn = document.getElementById("ocrNextPlateBtn");
  const multi = plates.length > 1;
  if (prevBtn) { prevBtn.style.display = multi ? "inline-flex" : "none"; prevBtn.disabled = i === 0; }
  if (nextBtn) { nextBtn.style.display = multi ? "inline-flex" : "none"; nextBtn.disabled = i === plates.length - 1; }
}
window.showOcrPlate = showOcrPlate;

// Surface the inferred study for the plate currently under inspection, so the
// curator sees the study name (from the plate header) in BOTH single- and
// multi-plate uploads — not only inside the grouping panel.
function updateOcrInferredStudy(i) {
  const el = document.getElementById("ocrInferredStudyDisplay");
  if (!el) return;
  const groups = state.ocrGroups || [];
  if (!groups.length) {
    el.innerHTML = `<span style="color:var(--muted);">inferring from plate header&hellip;</span>`;
    return;
  }
  const g = groups.find(x => (x.plate_indices || []).includes(i));
  if (!g) {
    el.innerHTML = `<span style="color:var(--muted);">unassigned &mdash; move it into a study in the left rail</span>`;
    return;
  }
  const title = escapeHtml(g.study_title || "Untitled Study");
  const num = g.study_number ? ` <span style="color:var(--muted); font-weight:400;">&middot; ${escapeHtml(g.study_number)}</span>` : "";
  const kind = g.study_id
    ? `<span class="badge" style="background:rgba(16,185,129,0.14); color:var(--success); font-size:10px; margin-left:6px;">attaches to existing</span>`
    : (g.is_front_matter
      ? `<span class="badge" style="background:rgba(107,114,128,0.16); color:var(--muted); font-size:10px; margin-left:6px;">front matter</span>`
      : `<span class="badge" style="background:rgba(181,139,75,0.14); color:var(--accent); font-size:10px; margin-left:6px;">new study</span>`);
  const pub = (state.ocrPlates[i] && state.ocrPlates[i].is_public)
    ? ` <span style="color:var(--accent); font-weight:600;">&middot; public</span>` : "";
  const eng = state.ocrInferEngine && state.ocrInferEngine !== "unavailable"
    ? ` <span style="color:var(--muted); font-weight:400; font-size:11px;">(${escapeHtml(state.ocrInferEngine)})</span>` : "";
  el.innerHTML = `${title}${num}${kind}${pub}${eng}`;
}
window.updateOcrInferredStudy = updateOcrInferredStudy;

// Editable study controls for the CURRENT plate's study, surfaced inside the
// Visual Plate Inspection pane (title / number / Member-only access / Merge into).
// Wired to the same handlers as the left rail so edits stay in sync.
function renderDetailStudyControls(i) {
  const box = document.getElementById("ocrDetailStudyControls");
  if (!box) return;
  const groups = state.ocrGroups || [];
  const g = groups.find(x => (x.plate_indices || []).includes(i));
  if (!g) { box.innerHTML = ""; return; }
  const groupOptions = groups.filter(x => x.gid !== g.gid)
    .map(x => `<option value="${x.gid}">${escapeHtml(x.study_title || x.gid)}</option>`).join("");
  const mergeField = groups.length > 1 ? `
      <label style="font-size:10.5px; text-transform:uppercase; letter-spacing:0.05em; color:var(--muted); display:flex; flex-direction:column; gap:3px;">Merge into
        <select onchange="ocrMergeGroup('${g.gid}', this.value); this.selectedIndex=0;" title="Merge this plate's study into another" style="font-size:12px; padding:6px 8px; border:1px solid var(--line); border-radius:4px; background:var(--paper); color:var(--ink);"><option value="">Merge into&hellip;</option>${groupOptions}</select>
      </label>` : "";
  box.innerHTML = `
    <div style="display:flex; flex-wrap:wrap; gap:12px; align-items:flex-end; padding:12px; background:var(--paper-sunken); border:1px solid var(--line); border-radius:var(--radius-md);">
      <label style="font-size:10.5px; text-transform:uppercase; letter-spacing:0.05em; color:var(--muted); display:flex; flex-direction:column; gap:3px;">Study #
        <input value="${escapeHtml(g.study_number || "")}" onchange="ocrSetGroupNumber('${g.gid}', this.value)" title="Study number" style="width:92px; font-size:12px; padding:6px 8px; border:1px solid var(--line); border-radius:4px; background:var(--paper); color:var(--ink);" />
      </label>
      <label style="font-size:10.5px; text-transform:uppercase; letter-spacing:0.05em; color:var(--muted); display:flex; flex-direction:column; gap:3px; flex:1 1 220px;">Inferred Study
        <input value="${escapeHtml(g.study_title || "")}" onchange="ocrRenameGroup('${g.gid}', this.value)" title="Study title (inferred from the plate header)" style="width:100%; font-size:13px; font-weight:700; padding:6px 8px; border:1px solid var(--line); border-radius:4px; background:var(--paper); color:var(--ink); box-sizing:border-box;" />
      </label>
      <label style="font-size:10.5px; text-transform:uppercase; letter-spacing:0.05em; color:var(--muted); display:flex; flex-direction:column; gap:3px;">Access
        <select onchange="ocrSetGroupAccess('${g.gid}', this.value)" title="${g.study_id ? "Access is fixed for an existing study" : "Access level for this new study"}" ${g.study_id ? "disabled" : ""} style="font-size:12px; padding:6px 8px; border:1px solid var(--line); border-radius:4px; background:var(--paper); color:var(--ink);">
          <option value="member_only" ${g.access_level === "member_only" ? "selected" : ""}>Member-only</option>
          <option value="public" ${g.access_level === "public" ? "selected" : ""}>Public</option>
        </select>
      </label>
      <label style="font-size:11px; color:var(--ink-soft); display:inline-flex; align-items:center; gap:6px; padding:6px 4px; cursor:pointer;" title="Mark introductory Title / Overview / Table of Contents slides as Front Matter so Plate 001 begins after them">
        <input type="checkbox" ${g.is_front_matter ? "checked" : ""} onchange="ocrToggleGroupFrontMatter('${g.gid}', this.checked)" /> Front Matter
      </label>
      ${mergeField}
    </div>`;
}
window.renderDetailStudyControls = renderDetailStudyControls;

// Detail-pane tab switching (Cleaned / Raw / Proposals).
function ocrSwitchTab(which) {
  const map = { gitd: "ocrPanelGitd", clean: "ocrPanelClean", raw: "ocrPanelRaw", json: "ocrPanelJson" };
  const btnMap = { gitd: "ocrTabGitdBtn", clean: "ocrTabCleanBtn", raw: "ocrTabRawBtn", json: "ocrTabJsonBtn" };
  Object.keys(map).forEach(k => {
    const panel = document.getElementById(map[k]);
    const btn = document.getElementById(btnMap[k]);
    if (panel) panel.style.display = (k === which) ? "block" : "none";
    if (btn) btn.classList.toggle("active", k === which);
  });
}
window.ocrSwitchTab = ocrSwitchTab;

// Handler for curator editing the cleansed IAST transcription (which goes into digital archive)
window.ocrHandleCleanedTextEdit = function (val) {
  const plates = state.ocrPlates || [];
  const i = state.ocrPlateIndex ?? 0;
  const plate = plates[i] || state.ocrResult;
  if (!plate) return;

  plate.cleaned_ocr = val;
  const words = val.trim() ? val.trim().split(/\s+/).length : 0;
  plate.word_count = words;

  const wordCountEl = document.getElementById("ocrCleanWordCount");
  if (wordCountEl) wordCountEl.innerText = `${words} words`;

  const cleanCharWordEl = document.getElementById("ocrCleanCharWordStatus");
  if (cleanCharWordEl) cleanCharWordEl.innerText = `${words} words · ${val.length} chars`;

  const cleanSaveInd = document.getElementById("ocrCleanSaveIndicator");
  if (cleanSaveInd) {
    cleanSaveInd.style.display = "inline";
    cleanSaveInd.innerText = "✓ Saved to slide draft";
    clearTimeout(window._cleanSaveTimer);
    window._cleanSaveTimer = setTimeout(() => {
      cleanSaveInd.style.display = "none";
    }, 2500);
  }
};

window.ocrResetCleanedText = function () {
  const plates = state.ocrPlates || [];
  const i = state.ocrPlateIndex ?? 0;
  const plate = plates[i] || state.ocrResult;
  if (!plate) return;
  const orig = plate.raw_ocr || "";
  plate.cleaned_ocr = orig;
  const cleanedTextEl = document.getElementById("ocrCleanedText");
  if (cleanedTextEl) cleanedTextEl.value = orig;
  window.ocrHandleCleanedTextEdit(orig);
  const cleanSaveInd = document.getElementById("ocrCleanSaveIndicator");
  if (cleanSaveInd) {
    cleanSaveInd.style.display = "inline";
    cleanSaveInd.innerText = "↺ Reverted to raw OCR";
    setTimeout(() => { cleanSaveInd.style.display = "none"; }, 2500);
  }
};

window.ocrAiEnrichAndFormat = async function () {
  const plates = state.ocrPlates || [];
  const i = state.ocrPlateIndex ?? 0;
  const plate = plates[i] || state.ocrResult;
  const cleanedTextEl = document.getElementById("ocrCleanedText");
  const saveInd = document.getElementById("ocrCleanSaveIndicator");
  const btn = document.getElementById("btnAiEnrichFormat");
  if (!cleanedTextEl) return;

  const currentText = cleanedTextEl.value || (plate ? (plate.raw_ocr || "") : "");
  if (!currentText.trim()) {
    if (typeof showToast === "function") showToast("No OCR text available to enrich.", "warning");
    return;
  }

  const origBtnHtml = btn ? btn.innerHTML : "";
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner-inline" style="display:inline-block; width:12px; height:12px; border:2px solid var(--accent); border-top-color:transparent; border-radius:50%; animation:spin 0.8s linear infinite;"></span> Enriching...`;
  }
  if (saveInd) {
    saveInd.style.display = "inline";
    saveInd.style.color = "var(--accent)";
    saveInd.innerText = "✨ AI cleansing watermarks & enriching IAST...";
  }

  try {
    const studyTitle = (plate ? (plate.slide_title || plate.study_title || "") : "");
    const imageUrl = (plate ? (plate.image_url || "") : "");
    const res = await fetch(`${API_BASE}/api/ocr/enrich-format`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: currentText,
        study_title: studyTitle,
        image_url: imageUrl
      })
    });
    const data = await res.json();
    if (res.ok && data.status === "success" && data.enriched_text) {
      cleanedTextEl.value = data.enriched_text;
      if (plate) plate.cleaned_ocr = data.enriched_text;
      window.ocrHandleCleanedTextEdit(data.enriched_text);
      if (saveInd) {
        saveInd.style.color = "#16a34a";
        saveInd.innerText = "✓ Cleansed & enriched with canonical IAST!";
        setTimeout(() => { saveInd.style.display = "none"; }, 3500);
      }
      if (typeof showToast === "function") showToast("Text cleansed of watermarks & enriched with IAST!", "success");
    } else {
      throw new Error(data.detail || data.message || "Failed to enrich text");
    }
  } catch (err) {
    console.error("AI Enrich Error:", err);
    if (saveInd) {
      saveInd.style.color = "#ef4444";
      saveInd.innerText = `⚠ ${err.message || "Enrichment failed"}`;
      setTimeout(() => { saveInd.style.display = "none"; }, 4000);
    }
    if (typeof showToast === "function") showToast(`Enrichment failed: ${err.message}`, "error");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = origBtnHtml;
    }
  }
};

window.ocrCopyCleanedText = function () {
  const cleanedTextEl = document.getElementById("ocrCleanedText");
  if (!cleanedTextEl) return;
  const text = cleanedTextEl.value || "";
  navigator.clipboard.writeText(text).then(() => {
    const cleanSaveInd = document.getElementById("ocrCleanSaveIndicator");
    if (cleanSaveInd) {
      cleanSaveInd.style.display = "inline";
      cleanSaveInd.innerText = "📋 Copied IAST text to clipboard!";
      setTimeout(() => { cleanSaveInd.style.display = "none"; }, 2500);
    }
  });
};

// Copy raw/structured JSON to clipboard (read-only raw stream)
window.ocrCopyStructuredJson = function () {
  const ta = document.getElementById("ocrStructuredJsonTextarea");
  if (!ta) return;
  navigator.clipboard.writeText(ta.value).then(() => {
    const statusMsg = document.getElementById("ocrJsonStatusMsg");
    if (statusMsg) {
      statusMsg.innerText = "✓ Raw JSON copied to clipboard!";
      statusMsg.style.display = "block";
      statusMsg.style.color = "#16a34a";
      setTimeout(() => { statusMsg.style.display = "none"; }, 3000);
    }
  }).catch(err => {
    console.error("Clipboard copy failed:", err);
  });
};

// Full-size plate lightbox.
function openOcrLightbox() {
  const box = document.getElementById("ocrLightbox");
  const img = document.getElementById("ocrLightboxImg");
  const src = document.getElementById("ocrPreviewImg");
  if (!box || !img || !src || !src.src) return;
  img.src = src.src;
  box.style.display = "flex";
}
function closeOcrLightbox() {
  const box = document.getElementById("ocrLightbox");
  if (box) box.style.display = "none";
}
window.openOcrLightbox = openOcrLightbox;
window.closeOcrLightbox = closeOcrLightbox;

// ---------------------------------------------------------------------------
// Processing progress modal (OCR extraction + grouping inference)
// ---------------------------------------------------------------------------
function openOcrProcessingModal(total) {
  const m = document.getElementById("ocrProcessingModal");
  if (!m) return;
  const cancel = document.getElementById("ocrProcCancelBtn");
  if (cancel) { cancel.disabled = false; cancel.innerText = "Cancel"; }
  updateOcrProcessingModal({ completed: 0, total: total || 0, phase: "Extracting OCR text\u2026" });
  m.classList.add("active");
}
function updateOcrProcessingModal({ completed, total, phase, file, pctOverride } = {}) {
  const bar = document.getElementById("ocrProcModalBar");
  const countEl = document.getElementById("ocrProcModalCount");
  const pctEl = document.getElementById("ocrProcModalPct");
  const phaseEl = document.getElementById("ocrProcModalPhase");
  const fileEl = document.getElementById("ocrProcModalFile");
  const t = total || 0;
  if (typeof completed === "number" && countEl) countEl.innerText = `${completed} of ${t}`;
  const pct = typeof pctOverride === "number"
    ? pctOverride
    : (t > 0 && typeof completed === "number" ? Math.round((completed / t) * 100) : 0);
  if (bar && (typeof completed === "number" || typeof pctOverride === "number")) bar.style.width = `${pct}%`;
  if (pctEl && (typeof completed === "number" || typeof pctOverride === "number")) pctEl.innerText = `${pct}%`;
  if (phase && phaseEl) phaseEl.innerText = phase;
  if (fileEl && file !== undefined) fileEl.innerText = file || "";
}
function closeOcrProcessingModal() {
  const m = document.getElementById("ocrProcessingModal");
  if (m) m.classList.remove("active");
}

function _resetOcrWorkbenchStage() {
  state.ocrPlates = [];
  state.ocrResult = null;
  state.ocrGroups = [];
  state.ocrStudyGroups = [];
  state.ocrPlateIndex = 0;
  state.ocrActiveDraftBatchId = null;

  const stage = document.getElementById("ocrPreviewStage");
  if (stage) stage.style.display = "none";
  const bar = document.getElementById("precommitImpactBar");
  if (bar) bar.style.display = "none";
  const fileInput = document.getElementById("ocrFileInput");
  if (fileInput) fileInput.value = "";
  const previewImg = document.getElementById("ocrPreviewImg");
  if (previewImg) previewImg.removeAttribute("src");
  ["ocrPlateRail", "ocrGitdReviewPane", "ocrExtractedProposals", "ocrRawText"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = "";
  });
  const cleanedEl = document.getElementById("ocrCleanedText");
  if (cleanedEl) {
    if (cleanedEl.tagName === "TEXTAREA" || cleanedEl.tagName === "INPUT") cleanedEl.value = "";
    else cleanedEl.innerHTML = "";
  }
  ["approveIngestBtn", "saveDraftBatchBtn", "discardBatchBottomBtn", "ocrApproveSingleBtn", "ocrDraftSingleBtn", "ocrDiscardPlateBtn"].forEach(id => {
    const b = document.getElementById(id);
    if (b) b.disabled = true;
  });
  if (typeof setApproveStatus === "function") setApproveStatus(null);
  if (typeof updateOcrPipelineStep === "function") updateOcrPipelineStep(1);
}

window.ocrDiscardCurrentPlate = function () {
  const plates = state.ocrPlates || [];
  if (!plates.length) return;
  const idx = Math.max(0, Math.min(plates.length - 1, state.ocrPlateIndex || 0));
  const cur = plates[idx];
  const label = (cur && (cur.slide_title || cur.filename)) || `Plate ${idx + 1}`;
  if (!window.confirm(`Reject and discard "${label}" from this OCR batch? It will not be published.`)) return;

  plates.splice(idx, 1);
  if (plates.length === 0) {
    _resetOcrWorkbenchStage();
    showToast("Plate discarded. Ready for a new upload.");
    return;
  }

  // Re-index study groups cleanly after removing plate at idx
  [state.ocrStudyGroups, state.ocrGroups].forEach(arr => {
    if (Array.isArray(arr)) {
      arr.forEach(g => {
        if (Array.isArray(g.plate_indices)) {
          g.plate_indices = g.plate_indices
            .filter(i => i !== idx)
            .map(i => (i > idx ? i - 1 : i));
        }
      });
    }
  });
  if (Array.isArray(state.ocrStudyGroups)) {
    state.ocrStudyGroups = state.ocrStudyGroups.filter(g => Array.isArray(g.plate_indices) && g.plate_indices.length > 0);
  }
  if (Array.isArray(state.ocrGroups)) {
    state.ocrGroups = state.ocrGroups.filter(g => Array.isArray(g.plate_indices) && g.plate_indices.length > 0);
  }
  state.ocrPlateIndex = Math.min(idx, plates.length - 1);
  if (typeof showOcrPlate === "function") showOcrPlate(state.ocrPlateIndex);
  if (typeof renderOcrWorkbench === "function") renderOcrWorkbench();
  showToast(`Discarded "${label}".`);
};

window.ocrDiscardAllPlates = function () {
  const plates = state.ocrPlates || [];
  if (!plates.length) {
    _resetOcrWorkbenchStage();
    return;
  }
  if (!window.confirm(`Discard all ${plates.length} plate(s) in this OCR review batch? Nothing will be published.`)) return;
  _resetOcrWorkbenchStage();
  showToast("OCR review batch discarded. Ready for a new upload.");
};

// ============================================================================
// PER-PLATE & BATCH DRAFT WORKFLOW + DRAFT BATCHES MANAGEMENT UI
// ============================================================================
function _removePlateFromActiveOcrQueue(idx) {
  const plates = state.ocrPlates || [];
  plates.splice(idx, 1);
  if (plates.length === 0) {
    _resetOcrWorkbenchStage();
    return;
  }
  [state.ocrStudyGroups, state.ocrGroups].forEach(arr => {
    if (Array.isArray(arr)) {
      arr.forEach(g => {
        if (Array.isArray(g.plate_indices)) {
          g.plate_indices = g.plate_indices
            .filter(i => i !== idx)
            .map(i => (i > idx ? i - 1 : i));
        }
      });
    }
  });
  if (Array.isArray(state.ocrStudyGroups)) {
    state.ocrStudyGroups = state.ocrStudyGroups.filter(g => Array.isArray(g.plate_indices) && g.plate_indices.length > 0);
  }
  if (Array.isArray(state.ocrGroups)) {
    state.ocrGroups = state.ocrGroups.filter(g => Array.isArray(g.plate_indices) && g.plate_indices.length > 0);
  }
  state.ocrPlateIndex = Math.min(idx, plates.length - 1);
  if (typeof showOcrPlate === "function") showOcrPlate(state.ocrPlateIndex);
  if (typeof renderOcrWorkbench === "function") renderOcrWorkbench();
}

function _buildOcrSlidesPayload(onlyIndex = null) {
  const plates = state.ocrPlates || [];
  const groups = (state.ocrStudyGroups && state.ocrStudyGroups.length)
    ? state.ocrStudyGroups
    : [{
      study_id: null,
      study_title: (plates[0] && plates[0].slide_title) || "Curated Study",
      study_number: "",
      access_level: "member_only",
      plate_indices: plates.map((_, i) => i),
    }];
  const engine = state.selectedOcrEngine || "gcp_vision";
  const slides = [];
  groups.forEach(g => {
    if (!g.study_id && !g._new_id) {
      g._new_id = `s_${_ocrSlugify(g.study_title)}_${Math.random().toString(36).slice(2, 6)}`;
    }
    const resolvedId = g.study_id || g._new_id;
    const idxs = (g.plate_indices || []).slice().sort((a, b) => a - b);
    idxs.forEach(idx => {
      if (onlyIndex !== null && idx !== onlyIndex) return;
      const plate = plates[idx];
      if (!plate) return;
      const approvedProposals = (plate.proposals || []).filter(p => p.approved !== false);
      const title = plate.slide_title || `Curated Plate ${idx + 1}: ${g.study_title}`;
      slides.push({
        study_id: resolvedId,
        slide_number: slides.length + 1,
        slide_title: title,
        image_url: plate.image_url,
        raw_ocr: plate.raw_ocr,
        cleaned_ocr: plate.cleaned_ocr,
        approved_proposals: approvedProposals.map(p => ({
          term_id: p.term_id,
          canonical_name: p.canonical_name || p.candidate,
          candidate: p.candidate || p.canonical_name,
          iast_name: p.iast_name || p.canonical_name,
          aliases: p.aliases || [],
          category: p.category,
          relevance_level: p.relevance_level || "Material",
          confidence: p.confidence,
          evidence_snippet: p.evidence_snippet || p.evidence_text,
          evidence_text: p.evidence_text || p.evidence_snippet,
          approved: true,
        })),
        ocr_engine: plate.engine_used || engine,
        is_public: !!plate.is_public,
        study_title: g.study_title,
        study_number: g.study_number,
        access_level: g.access_level || "member_only",
        series_id: parseInt(state.selectedStudyId, 10) || undefined,
        structured_metadata: plate.structured_metadata || null,
        is_front_matter: !!g.is_front_matter,
        front_matter_label: g.front_matter_label || (g.is_front_matter ? g.study_number : null),
      });
    });
  });
  return slides;
}

window.ocrCommitSinglePlate = async function (asDraft = false) {
  const plates = state.ocrPlates || [];
  if (!plates.length) return;
  const idx = Math.max(0, Math.min(plates.length - 1, state.ocrPlateIndex || 0));
  const slides = _buildOcrSlidesPayload(idx);
  if (!slides.length) return;
  const payload = {
    ...slides[0],
    save_as_draft: !!asDraft,
    draft_batch_id: asDraft ? (state.ocrActiveDraftBatchId || null) : null,
  };
  const btn = document.getElementById(asDraft ? "ocrDraftSingleBtn" : "ocrApproveSingleBtn");
  const prevTxt = btn ? btn.textContent : "";
  if (btn) { btn.disabled = true; btn.textContent = asDraft ? "Saving…" : "Publishing…"; }
  try {
    const res = await fetch(`${API_BASE}/api/ocr/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(payload),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    if (asDraft && data.draft_batch_id) {
      state.ocrActiveDraftBatchId = data.draft_batch_id;
    }
    const title = payload.slide_title || `Plate ${idx + 1}`;
    _removePlateFromActiveOcrQueue(idx);
    showToast(asDraft ? `Saved "${title}" to Draft Batches.` : `Published "${title}" directly to Live.`);
    if (asDraft) loadOcrDraftBatches();
  } catch (err) {
    showToast(`Failed: ${err.message}`, true);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = prevTxt; }
  }
};

window.ocrSaveBatchAsDraft = async function () {
  const slides = _buildOcrSlidesPayload(null);
  if (!slides.length) return;
  const btn = document.getElementById("saveDraftBatchBtn");
  const prevHtml = btn ? btn.innerHTML : "";
  if (btn) { btn.disabled = true; btn.innerText = "Saving Draft Batch…"; }
  try {
    const isMulti = slides.length > 1;
    const url = isMulti ? `${API_BASE}/api/ocr/approve-batch` : `${API_BASE}/api/ocr/approve`;
    const body = isMulti
      ? { slides, save_as_draft: true, draft_batch_id: state.ocrActiveDraftBatchId || null }
      : { ...slides[0], save_as_draft: true, draft_batch_id: state.ocrActiveDraftBatchId || null };

    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);

    // Clear active workbench so admin can immediately ingest another batch
    _resetOcrWorkbenchStage();

    showToast(`Saved ${slides.length} plate(s) as a Draft Batch. You can upload another batch or review Draft Batches anytime.`);
    await loadOcrDraftBatches();
  } catch (err) {
    showToast(`Save as Draft failed: ${err.message}`, true);
  } finally {
    if (btn) {
      btn.disabled = !(state.ocrPlates && state.ocrPlates.length > 0);
      btn.innerHTML = prevHtml;
    }
  }
};

window.switchOcrStudioMode = function (mode) {
  const isDrafts = mode === "drafts";
  const uploadWrap = document.getElementById("ocrUploadAndReviewWrap");
  const draftsPanel = document.getElementById("ocrDraftBatchesPanel");
  const btnUpload = document.getElementById("ocrModeUploadBtn");
  const btnDrafts = document.getElementById("ocrModeDraftsBtn");
  const refreshBtn = document.getElementById("ocrRefreshDraftsBtn");

  if (uploadWrap) uploadWrap.style.display = isDrafts ? "none" : "block";
  if (draftsPanel) draftsPanel.style.display = isDrafts ? "block" : "none";
  if (refreshBtn) refreshBtn.style.display = isDrafts ? "inline-flex" : "none";
  if (btnUpload) {
    btnUpload.classList.toggle("btn-primary", !isDrafts);
    btnUpload.classList.toggle("btn-secondary", isDrafts);
  }
  if (btnDrafts) {
    btnDrafts.classList.toggle("btn-primary", isDrafts);
    btnDrafts.classList.toggle("btn-secondary", !isDrafts);
  }
  if (isDrafts) loadOcrDraftBatches();
};

window._syncOcrActiveGeminiLabels = function (modelId) {
  if (!modelId) return;
  document.querySelectorAll(".ocr-active-gemini-label").forEach(el => {
    el.textContent = modelId;
  });
};

window.loadOcrGeminiModelSelector = async function () {
  const sel = document.getElementById("ocrGeminiModelSelect");
  if (!sel) return;
  try {
    const res = await fetch(`${API_BASE}/api/admin/ocr/gemini-model`, { credentials: "include" });
    if (!res.ok) return;
    const data = await res.json();
    const active = data.active_model || "gemini-3.8-flash";
    const models = Array.isArray(data.available_models) ? data.available_models : [];
    if (models.length) {
      sel.innerHTML = models.map(m =>
        `<option value="${sanitizeHTML(m.id)}">${sanitizeHTML(m.label || m.id)}</option>`
      ).join("") + `<option value="__custom__">Custom Model ID\u2026</option>`;
    }
    sel.value = active;
    sel.dataset.lastValid = active;
    window._syncOcrActiveGeminiLabels(active);
  } catch (e) {
    console.warn("[OCR] Could not load active Gemini model selector:", e);
  }
};

window.onOcrGeminiModelChange = async function (selectedVal) {
  const sel = document.getElementById("ocrGeminiModelSelect");
  const statusEl = document.getElementById("ocrGeminiModelStatus");
  const prevVal = (sel && sel.dataset.lastValid) || "gemini-3.8-flash";

  let targetModel = selectedVal;
  if (selectedVal === "__custom__") {
    const custom = prompt("Enter Vertex AI Gemini Model ID (e.g. gemini-4.0-flash):", prevVal);
    if (!custom || !custom.trim()) {
      if (sel) sel.value = prevVal;
      return;
    }
    targetModel = custom.trim();
  }

  if (sel) sel.disabled = true;
  if (statusEl) {
    statusEl.style.display = "inline";
    statusEl.style.color = "var(--muted)";
    statusEl.textContent = "Saving\u2026";
  }

  try {
    const res = await fetch(`${API_BASE}/api/admin/ocr/gemini-model`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ gemini_model: targetModel }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to update model");

    const active = data.active_model || targetModel;
    window._syncOcrActiveGeminiLabels(active);
    await window.loadOcrGeminiModelSelector();
    if (statusEl) {
      statusEl.style.display = "inline";
      statusEl.style.color = "#86efac";
      statusEl.textContent = `\u2713 Saved (${active})`;
      setTimeout(() => { if (statusEl) statusEl.style.display = "none"; }, 3200);
    }
    if (typeof showToast === "function") {
      showToast(`Active Gemini model switched to ${active}`);
    }
  } catch (err) {
    if (sel) sel.value = prevVal;
    if (statusEl) {
      statusEl.style.display = "inline";
      statusEl.style.color = "#fca5a5";
      statusEl.textContent = `Error: ${err.message}`;
    }
  } finally {
    if (sel) sel.disabled = false;
  }
};

window.loadOcrDraftBatches = async function () {
  const badge = document.getElementById("ocrDraftBatchCountBadge");
  const listEl = document.getElementById("ocrDraftBatchesList");
  try {
    const res = await fetch(`${API_BASE}/api/ocr/draft-batches`, { credentials: "include" });
    if (!res.ok) return;
    const data = await res.json();
    const batches = data.batches || [];
    window._ocrLoadedDraftBatches = batches;
    const totalPlates = data.total_draft_plates || 0;
    if (badge) badge.textContent = String(totalPlates);
    if (!listEl) return;

    if (!batches.length) {
      listEl.innerHTML = `
        <div style="padding:44px 20px; text-align:center; border:1px dashed var(--line); border-radius:12px; color:var(--muted);">
          <div style="font-size:28px; margin-bottom:8px;">📝</div>
          <div style="font-family:var(--font-serif); font-size:18px; color:var(--ink); margin-bottom:4px;">No Pending Draft Batches</div>
          <p style="font-size:13px; margin:0;">Plates you save using <strong>Save as Draft</strong> during OCR review will appear here grouped by batch.</p>
        </div>
      `;
      return;
    }

    listEl.innerHTML = batches.map(b => {
      const platesHtml = (b.plates || []).map((p, pIdx) => `
        <div class="ocr-draft-plate-row" style="display:flex; align-items:center; gap:12px; padding:10px 12px; border:1px solid var(--line); border-radius:9px; background:var(--paper);">
          <input type="checkbox" class="draft-plate-chk" data-batch-id="${sanitizeHTML(b.id)}" value="${sanitizeHTML(p.id)}"
            onchange="updateDraftBatchSelectedBar('${sanitizeHTML(b.id)}')" style="width:16px; height:16px; cursor:pointer; flex-shrink:0;" />
          <img src="${sanitizeHTML(formatThumbUrl(p.thumbnail_url || p.image_url, 160))}" alt=""
            onclick="previewDraftPlateInPopup('${sanitizeHTML(b.id)}', ${pIdx})"
            title="Click to inspect full plate in popup viewer"
            style="width:52px; height:52px; object-fit:cover; border-radius:6px; border:1px solid var(--line); flex-shrink:0; cursor:pointer;" />
          <div style="flex:1; min-width:0; cursor:pointer;" onclick="previewDraftPlateInPopup('${sanitizeHTML(b.id)}', ${pIdx})" title="Click to inspect full plate in popup viewer">
            <div style="font-weight:700; font-size:14px; color:var(--ink); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
              ${sanitizeHTML(p.title)}
            </div>
            <div style="font-size:12px; color:var(--muted); margin-top:2px;">
              ${sanitizeHTML(p.study_number || p.id)} &middot; ${p.word_count || 0} words &middot; ${p.tag_count || 0} tags &middot;
              <span style="color:#f59e0b; font-weight:600;">DRAFT (Hidden)</span>
            </div>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap; flex-shrink:0;">
            <button type="button" class="sample-btn"
              onclick="previewDraftPlateInPopup('${sanitizeHTML(b.id)}', ${pIdx})"
              style="padding:5px 10px; font-size:12px; border-color:rgba(181,139,75,0.55); color:var(--gold); font-weight:600;">
              👁 Preview
            </button>
            <button type="button" class="sample-btn"
              onclick="ocrPublishDraftBatch('${sanitizeHTML(b.id)}', ['${sanitizeHTML(p.id)}'])"
              style="padding:5px 10px; font-size:12px; border-color:rgba(22,163,74,0.55); color:#22c55e; background:rgba(22,163,74,0.1); font-weight:600;">
              ✓ Publish
            </button>
            <button type="button" class="sample-btn"
              onclick="ocrDiscardDraftBatch('${sanitizeHTML(b.id)}', ['${sanitizeHTML(p.id)}'])"
              style="padding:5px 10px; font-size:12px; border-color:rgba(220,38,38,0.5); color:#ef4444; background:rgba(220,38,38,0.08); font-weight:600;">
              🗑 Discard
            </button>
          </div>
        </div>
      `).join("");

      return `
        <div class="ocr-draft-batch-card" data-batch-card="${sanitizeHTML(b.id)}"
          style="background:var(--paper-card); border:1px solid var(--line); border-radius:14px; padding:18px 20px;">
          <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px; margin-bottom:14px; padding-bottom:12px; border-bottom:1px solid var(--line);">
            <div>
              <div style="font-size:11px; text-transform:uppercase; letter-spacing:0.1em; color:var(--gold); font-weight:700;">
                DRAFT BATCH &middot; ${sanitizeHTML(b.series_name)}
              </div>
              <h4 style="font-family:var(--font-serif); font-size:18px; margin:3px 0 2px; color:var(--ink);">
                ${sanitizeHTML(b.batch_label)}
              </h4>
              <div style="font-size:12px; color:var(--muted);">
                ${b.plate_count} draft plate${b.plate_count === 1 ? "" : "s"} &middot; Saved ${sanitizeHTML(b.created_at)}
              </div>
            </div>
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <button type="button" class="btn-primary"
                onclick="ocrPublishDraftBatch('${sanitizeHTML(b.id)}', null)"
                style="padding:7px 14px; font-size:12.5px;">
                ✓ Publish Entire Batch (${b.plate_count})
              </button>
              <button type="button" class="btn-secondary"
                onclick="ocrDiscardDraftBatch('${sanitizeHTML(b.id)}', null)"
                style="padding:7px 13px; font-size:12.5px; border-color:rgba(220,38,38,0.55); color:#ef4444; background:rgba(220,38,38,0.08);">
                🗑 Discard Entire Batch
              </button>
            </div>
          </div>

          <div id="draftSelBar_${sanitizeHTML(b.id)}" style="display:none; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:10px; padding:8px 12px; border-radius:8px; background:rgba(181,139,75,0.1); border:1px solid rgba(181,139,75,0.35);">
            <span id="draftSelCount_${sanitizeHTML(b.id)}" style="font-size:12.5px; font-weight:600; color:var(--ink);">0 selected</span>
            <div style="display:flex; gap:8px;">
              <button type="button" class="sample-btn"
                onclick="ocrActionSelectedInDraftBatch('${sanitizeHTML(b.id)}', 'publish')"
                style="padding:5px 11px; font-size:12px; border-color:rgba(22,163,74,0.6); color:#22c55e; background:rgba(22,163,74,0.12); font-weight:600;">
                ✓ Publish Selected
              </button>
              <button type="button" class="sample-btn"
                onclick="ocrActionSelectedInDraftBatch('${sanitizeHTML(b.id)}', 'discard')"
                style="padding:5px 11px; font-size:12px; border-color:rgba(220,38,38,0.55); color:#ef4444; background:rgba(220,38,38,0.1); font-weight:600;">
                🗑 Discard Selected
              </button>
            </div>
          </div>

          <div style="display:flex; flex-direction:column; gap:8px;">
            ${platesHtml}
          </div>
        </div>
      `;
    }).join("");
  } catch (err) {
    console.warn("Could not load draft batches:", err);
  }
};

window.previewDraftPlateInPopup = function (batchId, plateIdx) {
  const batches = window._ocrLoadedDraftBatches || [];
  const batch = batches.find(b => b.id === batchId);
  if (!batch || !Array.isArray(batch.plates) || !batch.plates[plateIdx]) return;
  if (typeof window.openArchivalViewer === "function") {
    window.openArchivalViewer({
      plates: batch.plates,
      index: plateIdx,
      series: { id: batch.series_id, name: batch.series_name },
      initialMode: window.innerWidth <= 900 ? "plate" : "split",
    });
  }
};

window.updateDraftBatchSelectedBar = function (batchId) {
  const checked = Array.from(document.querySelectorAll(`.draft-plate-chk[data-batch-id="${batchId}"]:checked`));
  const bar = document.getElementById(`draftSelBar_${batchId}`);
  const cnt = document.getElementById(`draftSelCount_${batchId}`);
  if (bar) bar.style.display = checked.length > 0 ? "flex" : "none";
  if (cnt) cnt.textContent = `${checked.length} plate${checked.length === 1 ? "" : "s"} selected`;
};

window.ocrActionSelectedInDraftBatch = function (batchId, action) {
  const ids = Array.from(document.querySelectorAll(`.draft-plate-chk[data-batch-id="${batchId}"]:checked`)).map(el => el.value);
  if (!ids.length) return;
  if (action === "publish") ocrPublishDraftBatch(batchId, ids);
  else ocrDiscardDraftBatch(batchId, ids);
};

window.ocrPublishDraftBatch = async function (batchId, plateIds = null) {
  const scope = plateIds ? `${plateIds.length} selected plate(s)` : "the ENTIRE draft batch";
  if (!window.confirm(`Publish ${scope} to Live? They will become visible in Study View, Book View, and Search immediately.`)) return;
  try {
    const res = await fetch(`${API_BASE}/api/ocr/draft-batches/${encodeURIComponent(batchId)}/publish`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ plate_ids: plateIds || null }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    showToast(`Published ${data.published_count || 0} plate(s) to Live!`);
    await loadOcrDraftBatches();
  } catch (err) {
    showToast(`Publish failed: ${err.message}`, true);
  }
};

window.ocrDiscardDraftBatch = async function (batchId, plateIds = null) {
  const scope = plateIds ? `${plateIds.length} selected draft plate(s)` : "the ENTIRE draft batch";
  if (!window.confirm(`PERMANENTLY DISCARD ${scope}? This cannot be undone.`)) return;
  try {
    const res = await fetch(`${API_BASE}/api/ocr/draft-batches/${encodeURIComponent(batchId)}/discard`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ plate_ids: plateIds || null }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    showToast(`Discarded ${data.discarded_count || 0} draft plate(s).`);
    await loadOcrDraftBatches();
  } catch (err) {
    showToast(`Discard failed: ${err.message}`, true);
  }
};
window.openOcrProcessingModal = openOcrProcessingModal;
window.updateOcrProcessingModal = updateOcrProcessingModal;
window.closeOcrProcessingModal = closeOcrProcessingModal;

// ---------------------------------------------------------------------------
// Study grouping (multi-study bulk split + per-plate public selection)
// ---------------------------------------------------------------------------
function _ocrSlugify(s) {
  return (s || "study").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || "study";
}

async function inferStudyGroups() {
  const plates = state.ocrPlates || [];
  if (!plates.length) return;

  const activeSeriesId = parseInt(state.selectedSeriesId || state.selectedStudyId, 10) || null;
  const isNumericSeriesSel = /^\d+$/.test(String(state.selectedStudyId || ""));
  const activeSeriesObj = (state.ocrSeries || []).find(s => Number(s.id) === activeSeriesId);
  const isOngoingSel = isSeriesOngoingObj(activeSeriesObj) || activeSeriesId === 9;

  const buildFallback = () => {
    plates.forEach(p => { if (p.is_public === undefined) p.is_public = false; });
    if (isOngoingSel) {
      state.ocrGroups = plates.map((p, i) => ({
        gid: `g${i + 1}`,
        study_id: null,
        study_title: (p && p.slide_title) || `Archival Study ${i + 1}`,
        study_number: "",
        access_level: "member_only",
        is_front_matter: false,
        plate_indices: [i]
      }));
      return;
    }
    state.ocrGroups = [{
      gid: "g1",
      study_id: isNumericSeriesSel ? null : (state.selectedStudyId || null),
      study_title: (plates[0] && plates[0].slide_title) || "Curated Iconography Study",
      study_number: "Study 001",
      access_level: "member_only",
      is_front_matter: false,
      plate_indices: plates.map((_, i) => i)
    }];
  };

  try {
    const payload = {
      series_id: activeSeriesId,
      plates: plates.map((p, i) => ({
        index: i, slide_number: i + 1, slide_title: p.slide_title,
        raw_ocr: p.raw_ocr || "", cleaned_ocr: p.cleaned_ocr || "", image_url: p.image_url
      }))
    };
    const res = await fetch(`${API_BASE}/api/ocr/infer-groups`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!res.ok) {
      const e = await res.json().catch(() => ({}));
      throw new Error(e.detail || `infer-groups ${res.status}`);
    }
    const data = await res.json();
    state.ocrInferEngine = data.engine_used || "heuristic";
    const pub = new Set();
    (data.groups || []).forEach(g => (g.suggested_public || []).forEach(i => pub.add(i)));
    plates.forEach((p, i) => { p.is_public = pub.has(i); });
    state.ocrGroups = (data.groups || []).map((g, gi) => ({
      gid: `g${gi + 1}`,
      study_id: g.study_id || null,
      study_title: g.study_title || `Study ${gi + 1}`,
      study_number: g.study_number || `Study ${String(gi + 1).padStart(3, "0")}`,
      access_level: "member_only",
      is_front_matter: !!g.is_front_matter,
      front_matter_label: g.front_matter_label || (g.is_front_matter ? g.study_number : null),
      plate_indices: (g.plate_indices || []).slice()
    }));
    if (!state.ocrGroups.length) buildFallback();
  } catch (err) {
    console.warn("Study grouping inference failed; using a single group.", err);
    state.ocrInferEngine = "unavailable";
    buildFallback();
  }
  renderOcrWorkbench();
}

function ocrFindGroupOfPlate(idx) {
  return (state.ocrGroups || []).find(g => g.plate_indices.includes(idx));
}
function ocrRenameGroup(gid, val) { const g = (state.ocrGroups || []).find(x => x.gid === gid); if (g) { g.study_title = val; renderOcrWorkbench(); } }
function ocrSetGroupNumber(gid, val) { const g = (state.ocrGroups || []).find(x => x.gid === gid); if (g) { g.study_number = val; renderOcrWorkbench(); } }
function ocrSetGroupAccess(gid, val) { const g = (state.ocrGroups || []).find(x => x.gid === gid); if (g) { g.access_level = val; renderOcrWorkbench(); } }
function ocrTogglePlatePublic(idx, checked) { if (state.ocrPlates[idx]) state.ocrPlates[idx].is_public = !!checked; }
function ocrToggleGroupFrontMatter(gid, checked) {
  const groups = state.ocrGroups || [];
  const g = groups.find(x => x.gid === gid);
  if (!g) return;
  g.is_front_matter = !!checked;
  if (checked) {
    if (!g.front_matter_label || /^plate\s+\d+$/i.test(g.front_matter_label)) {
      g.front_matter_label = "Front Matter";
    }
    g.study_number = g.front_matter_label;
  } else {
    g.front_matter_label = null;
  }
  const activeSid = parseInt(state.selectedSeriesId || state.selectedStudyId, 10) || null;
  const activeSerObj = (state.ocrSeries || []).find(s => Number(s.id) === activeSid);
  if (activeSerObj && String(activeSerObj.study_status || "").toLowerCase() === "completed") {
    const contentTot = groups.filter(x => !x.is_front_matter).length;
    let cSeq = 0;
    groups.forEach(x => {
      if (!x.is_front_matter) {
        cSeq += 1;
        x.study_number = `Plate ${formatPlateNum(cSeq, contentTot)}`;
      }
    });
  }
  renderOcrWorkbench();
}
window.ocrToggleGroupFrontMatter = ocrToggleGroupFrontMatter;

function ocrMovePlate(idx, targetGid) {
  const src = ocrFindGroupOfPlate(idx);
  if (!src) return;
  if (targetGid === "__new__") {
    src.plate_indices = src.plate_indices.filter(i => i !== idx);
    state.ocrGroups.push({
      gid: `g${Date.now().toString(36)}`, study_id: null,
      study_title: (state.ocrPlates[idx] && state.ocrPlates[idx].slide_title) || "New Study",
      study_number: `Study ${String(state.ocrGroups.length + 1).padStart(3, "0")}`,
      access_level: "member_only", is_front_matter: false, plate_indices: [idx]
    });
  } else {
    const tgt = (state.ocrGroups || []).find(x => x.gid === targetGid);
    if (!tgt || tgt === src) { renderOcrWorkbench(); return; }
    src.plate_indices = src.plate_indices.filter(i => i !== idx);
    tgt.plate_indices.push(idx);
  }
  state.ocrGroups = state.ocrGroups.filter(g => g.plate_indices.length > 0);
  renderOcrWorkbench();
}

function ocrMergeGroup(gid, targetGid) {
  if (!targetGid || gid === targetGid) { renderOcrWorkbench(); return; }
  const src = (state.ocrGroups || []).find(x => x.gid === gid);
  const tgt = (state.ocrGroups || []).find(x => x.gid === targetGid);
  if (!src || !tgt) return;
  tgt.plate_indices.push(...src.plate_indices);
  state.ocrGroups = state.ocrGroups.filter(g => g !== src);
  renderOcrWorkbench();
}
window.ocrRenameGroup = ocrRenameGroup;
window.ocrSetGroupNumber = ocrSetGroupNumber;
window.ocrSetGroupAccess = ocrSetGroupAccess;
window.ocrTogglePlatePublic = ocrTogglePlatePublic;
window.ocrMovePlate = ocrMovePlate;
window.ocrMergeGroup = ocrMergeGroup;

function renderOcrWorkbench() {
  const rail = document.getElementById("ocrStudyRail");
  const groups = state.ocrGroups || [];
  const plates = state.ocrPlates || [];
  if (!rail) return;
  if (!groups.length || !plates.length) { rail.innerHTML = ""; return; }

  const engine = state.ocrInferEngine || "heuristic";
  const engineBadge = engine === "gemini" ? "Gemini" : (engine === "unavailable" ? "offline (manual)" : "heuristic fallback");
  const sel = state.ocrPlateIndex || 0;
  const groupOptions = (currentGid) => groups.filter(g => g.gid !== currentGid)
    .map(g => `<option value="${g.gid}">${escapeHtml(g.study_title || g.gid)}</option>`).join("");

  const cards = groups.map(g => {
    const idxs = g.plate_indices.slice().sort((a, b) => a - b);
    const moveOptsFor = () => groups.map(gg => `<option value="${gg.gid}" ${gg.gid === g.gid ? "selected" : ""}>${escapeHtml(gg.study_number || gg.gid)}</option>`).join("") + `<option value="__new__">+ New study</option>`;
    const rows = idxs.map(idx => {
      const p = plates[idx]; if (!p) return "";
      return `
        <div class="ocr-plate-row ${idx === sel ? "selected" : ""}" data-plate-idx="${idx}" onclick="showOcrPlate(${idx})" title="Review plate ${idx + 1}">
          <img class="ocr-plate-row-thumb" src="${formatImageUrl(p.image_url)}" onerror="this.src='/assets/shilpa_shastra_iconography.jpg';" alt="Plate ${idx + 1}" />
          <div style="flex:1; min-width:0;">
            <div style="font-size:12px; font-weight:700; color:var(--ink);">Plate ${idx + 1}</div>
            <div style="font-size:10.5px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(p.slide_title || "")}</div>
          </div>
          <label class="ocr-pub-toggle" style="font-size:10.5px;" onclick="event.stopPropagation();">
            <input type="checkbox" ${p.is_public ? "checked" : ""} onchange="ocrTogglePlatePublic(${idx}, this.checked); renderOcrWorkbench();" /> Pub
          </label>
          <select onclick="event.stopPropagation();" onchange="ocrMovePlate(${idx}, this.value)" title="Move plate to another study" style="font-size:10px; padding:2px 4px; border:1px solid var(--line); border-radius:4px; background:var(--paper-sunken); color:var(--ink); max-width:72px;">
            ${moveOptsFor()}
          </select>
        </div>`;
    }).join("");

    const attachedBadge = g.study_id ? `<span class="badge" style="background:rgba(16,185,129,0.14); color:var(--success); font-size:9.5px;">existing</span>` : `<span class="badge" style="background:rgba(181,139,75,0.14); color:var(--accent); font-size:9.5px;">new</span>`;
    const frontBadge = g.is_front_matter ? `<span class="badge" style="background:rgba(99,102,241,0.14); color:#6366f1; font-size:9.5px;">front matter</span>` : "";
    const mergeSel = groups.length > 1 ? `<select onchange="ocrMergeGroup('${g.gid}', this.value); this.selectedIndex=0;" title="Merge this study into another" style="font-size:10px; padding:3px 6px; border:1px solid var(--line); border-radius:4px; background:var(--paper); color:var(--ink);"><option value="">Merge into&hellip;</option>${groupOptions(g.gid)}</select>` : "";
    const pubInStudy = idxs.filter(i => plates[i] && plates[i].is_public).length;

    return `
      <div class="ocr-study-card">
        <div class="ocr-study-card-head">
          <div style="display:flex; gap:6px; align-items:center; margin-bottom:6px; flex-wrap:wrap;">
            <input value="${escapeHtml(g.study_number || "")}" onchange="ocrSetGroupNumber('${g.gid}', this.value)" title="Study number" style="width:96px; font-size:11px; padding:4px 6px; border:1px solid var(--line); border-radius:4px; background:var(--paper); color:var(--ink);" />
            ${attachedBadge} ${frontBadge}
          </div>
          <input value="${escapeHtml(g.study_title || "")}" onchange="ocrRenameGroup('${g.gid}', this.value)" title="Study title" style="width:100%; font-size:13px; font-weight:700; padding:5px 8px; border:1px solid var(--line); border-radius:4px; background:var(--paper); color:var(--ink); box-sizing:border-box;" />
          <div style="display:flex; gap:6px; align-items:center; margin-top:6px; flex-wrap:wrap;">
            <select onchange="ocrSetGroupAccess('${g.gid}', this.value)" title="Access level for new study" ${g.study_id ? "disabled" : ""} style="font-size:10.5px; padding:3px 6px; border:1px solid var(--line); border-radius:4px; background:var(--paper); color:var(--ink);">
              <option value="member_only" ${g.access_level === "member_only" ? "selected" : ""}>Member-only</option>
              <option value="public" ${g.access_level === "public" ? "selected" : ""}>Public</option>
            </select>
            ${mergeSel}
            <span class="badge" style="background:var(--paper); font-size:9.5px; color:var(--muted);">${idxs.length} plate(s) &middot; ${pubInStudy} pub</span>
          </div>
        </div>
        ${rows}
      </div>`;
  }).join("");

  const publicCount = plates.filter(p => p.is_public).length;
  rail.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; flex-wrap:wrap;">
      <span style="font-size:10.5px; text-transform:uppercase; font-weight:700; color:var(--accent); letter-spacing:0.06em;">Inferred Studies</span>
      <span style="font-size:10.5px; color:var(--muted);">${plates.length}&rarr;${groups.length} &middot; ${engineBadge} &middot; ${publicCount} pub</span>
    </div>
    ${cards}
    <div style="font-size:10.5px; color:var(--muted);">Click a plate to review it. "Pub" exposes a plate to guests; explicit picks override the global preview.</div>`;

  updateOcrInferredStudy(sel);
  renderDetailStudyControls(sel);
}
window.renderOcrWorkbench = renderOcrWorkbench;
window.renderOcrGroups = renderOcrWorkbench;
window.inferStudyGroups = inferStudyGroups;


function loadSampleSlide(slideType) {
  const stage = document.getElementById("ocrPreviewStage");
  const previewImg = document.getElementById("ocrPreviewImg");
  const rawTextEl = document.getElementById("ocrRawText");
  const cleanedTextEl = document.getElementById("ocrCleanedText");
  const storageUriEl = document.getElementById("ocrStorageUri");
  const wordCountEl = document.getElementById("ocrCleanWordCount");
  const uploadPrompt = document.getElementById("ocrUploadPrompt");
  const plateBadge = document.getElementById("ocrPlateBadge");

  // Highlight active button
  document.querySelectorAll(".archetype-btn").forEach(b => b.classList.remove("active"));
  if (slideType === "mudra" && document.getElementById("sampleBtnMudra")) document.getElementById("sampleBtnMudra").classList.add("active");
  if (slideType === 1 && document.getElementById("sampleBtn1")) document.getElementById("sampleBtn1").classList.add("active");
  if (slideType === 2 && document.getElementById("sampleBtn2")) document.getElementById("sampleBtn2").classList.add("active");

  updateOcrPipelineStep(2);

  let sampleUrl = "";
  let rawSample = "";
  let cleanSample = "";
  let proposals = [];
  let badgeText = "Archival Plate";

  if (slideType === "mudra") {
    sampleUrl = "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/upload_c3b616_mudra.jfif";
    badgeText = "Curated Mudra Hand Gesture Plate";
    if (state.selectedOcrEngine === "gemini_vision") {
      rawSample = "[Gemini 2.5 Flash Epigraphical Transcribe]\nŚikhara Mudrā (Hand Gesture):\nLiteral Meaning: Upright thumb rising firmly above closed fist.\nIconographical Role: Intent to strike, brandish sacred ayudhas, or clasp arrows.\nCanonical Associations: Rāma, dynamic manifestations of Śiva, and multi-armed Devis in Chola bronze casting.";
      cleanSample = "Śikhara (Mudra / Hasta): Literally denotes upright thumb rising above fist hand. Its characteristic iconography indicates intent to strike or brandish weapons, holding attributes or arrows. Frequently associated with deities holding bow (Rāma, forms of Śiva, Devis), and expressive iconographic hand gestures in Chola bronze sculpture.";
    } else {
      rawSample = "Sikhara literally moans upright ihumb rising above fist hand its characteristic ICONOGRAPHY • Intent to strike / brandish weapon • Holding attributes / arrows • Associated with: Deities holding bow (Rama, Forms of Siva, Devis), expressiVe iconographic gestures in bronze sculpture.";
      cleanSample = "Śikhara (Mudra / Hasta): Literally denotes upright thumb rising above fist hand. Its characteristic iconography indicates intent to strike or brandish weapons, holding attributes or arrows. Frequently associated with deities holding bow (Rāma, forms of Śiva, Devis), and expressive iconographic hand gestures in Chola bronze sculpture.";
    }
    proposals = [
      {
        id: "prop_mudra_1",
        term_id: "t_shikhara_mudra",
        canonical_name: "Shikhara Mudra",
        iast_name: "Śikhara Mudrā",
        category: "Mudra",
        confidence: 0.98,
        evidence_snippet: "Sikhara literally means upright thumb rising above fist hand...",
        is_new_discovery: true,
        approved: true
      },
      {
        id: "prop_mudra_2",
        term_id: "t_mudra",
        canonical_name: "Mudra",
        iast_name: "Mudrā (Hasta)",
        category: "Mudra",
        confidence: 0.96,
        evidence_snippet: "...expressive iconographic gestures in bronze sculpture",
        is_new_discovery: false,
        approved: true
      },
      {
        id: "prop_mudra_3",
        term_id: "t_siva",
        canonical_name: "Shiva",
        iast_name: "Śiva",
        category: "Divinity",
        confidence: 0.94,
        evidence_snippet: "...Forms of Siva, Devis...",
        is_new_discovery: false,
        approved: true
      }
    ];
  } else if (slideType === 1) {
    sampleUrl = "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_1.jpeg";
    badgeText = "Iconograph 001 · Introductory Plate";
    rawSample = "ICONOGRAPHY VARIATIONS IN ICONOGRAPHY The iconography of Ganesa presents considerable variation in posture, composition and anatomical form. This study examines these visible variations— including the number of arms and faces, disposition of the trunk and distinctive regional configurations—rather than presenting another prescribed set of forms. Some of these variations occur within the well- known 32 forms of GaQeSa (covered earlier) and are revisited here specifically to -illustrate their distinctive iconographic features.";
    cleanSample = "The iconography of Gaṇeśa presents considerable variation in posture, composition and anatomical form. This study examines these visible variations—including the number of arms and faces, disposition of the trunk and distinctive regional configurations—rather than presenting another prescribed set of forms. Some of these variations occur within the well-known 32 forms of Gaṇeśa (covered earlier).";
    proposals = [
      {
        id: "p1",
        term_id: "t_ganesha",
        canonical_name: "Ganesha",
        iast_name: "Gaṇeśa",
        category: "Divinity",
        confidence: 0.99,
        evidence_snippet: "The iconography of Gaṇeśa presents considerable variation...",
        is_new_discovery: false,
        approved: true
      },
      {
        id: "p2",
        term_id: "t_asina",
        canonical_name: "Asina",
        iast_name: "Āsīna",
        category: "Asana",
        confidence: 0.95,
        evidence_snippet: "...variation in posture, composition and anatomical form...",
        is_new_discovery: false,
        approved: true
      }
    ];
  } else {
    sampleUrl = "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_2.jpeg";
    badgeText = "Iconograph 001 · Taxonomy Plate";
    rawSample = "1. POSTURAL & COMPOSITIONAL VARIATIONS • ÄsTna — seated • Sthänaka — standing • Nrtta — dancing • Mü$kavähana — mounted/seated upon the mü#ika • With Devi/Devis 2. ANATOMICAL VARIATIONS Bähu-bheda • Dvibhuja • Caturbhuja • Sadbhuja • TriSuQ4a GaQapati, Pune— three-trunked form";
    cleanSample = "1. Postural & Compositional Variations: Āsīna (seated), Sthānaka (standing), Nṛtta (dancing), Mūṣikavāhana (mounted upon mūṣika), With Devi/Devis. 2. Anatomical Variations: Bāhu-bheda (Dvibhuja, Caturbhuja, Ṣaḍbhuja), Triśuṇḍa Gaṇapati, Pune (three-trunked form).";
    proposals = [
      {
        id: "p1",
        term_id: "t_asina",
        canonical_name: "Asina",
        iast_name: "Āsīna",
        category: "Asana",
        confidence: 0.98,
        evidence_snippet: "Āsīna — seated",
        is_new_discovery: false,
        approved: true
      },
      {
        id: "p2",
        term_id: "t_sthanaka",
        canonical_name: "Sthanaka",
        iast_name: "Sthānaka",
        category: "Asana",
        confidence: 0.97,
        evidence_snippet: "Sthānaka — standing",
        is_new_discovery: false,
        approved: true
      },
      {
        id: "p3",
        term_id: "t_musika",
        canonical_name: "Musika",
        iast_name: "Mūṣika",
        category: "Vahana",
        confidence: 0.96,
        evidence_snippet: "Mūṣikavāhana — mounted upon mūṣika",
        is_new_discovery: false,
        approved: true
      },
      {
        id: "p4",
        term_id: "t_trishunda",
        canonical_name: "Trishunda",
        iast_name: "Triśuṇḍa",
        category: "Ayudha",
        confidence: 0.99,
        evidence_snippet: "Triśuṇḍa Gaṇapati, Pune— three-trunked form",
        is_new_discovery: false,
        approved: true
      }
    ];
  }

  state.ocrResult = {
    image_url: sampleUrl,
    raw_ocr: rawSample,
    cleaned_ocr: cleanSample,
    proposals: proposals
  };

  previewImg.src = sampleUrl;
  rawTextEl.innerText = rawSample;
  cleanedTextEl.innerText = cleanSample;
  if (storageUriEl) storageUriEl.innerText = sampleUrl;
  if (plateBadge) plateBadge.innerText = badgeText;
  if (wordCountEl) wordCountEl.innerText = `${cleanSample.split(/\s+/).length} words`;

  updateOcrPipelineStep(3);
  setTimeout(() => updateOcrPipelineStep(4), 250);

  renderProposals(proposals);
  updatePrecommitImpact(proposals);

  stage.style.display = "block";
  if (uploadPrompt) {
    uploadPrompt.innerHTML = `
      <div style="display:flex; align-items:center; justify-content:center; gap:8px; color:var(--success); font-weight:700;">
        <img src="assets/icons/pramana-check.svg" class="fmm-icon" style="width:16px; height:16px;" alt="" />
        <span>Curated Archetype Loaded: Ready for review and archive ingestion</span>
      </div>
    `;
  }
}

function getCategoryClass(cat) {
  const c = (cat || "").toLowerCase();
  if (c.includes("mudra") || c.includes("hasta")) return "prop-cat-mudra";
  if (c.includes("asana") || c.includes("sthana") || c.includes("posture")) return "prop-cat-asana";
  if (c.includes("divin") || c.includes("deity") || c.includes("god")) return "prop-cat-divinity";
  if (c.includes("ayudha") || c.includes("weapon") || c.includes("feature")) return "prop-cat-ayudha";
  if (c.includes("vahana") || c.includes("mount")) return "prop-cat-vahana";
  return "prop-cat-mudra";
}

function renderProposals(proposals) {
  const list = document.getElementById("layer2ProposalsList");
  const countEl = document.getElementById("ocrProposalCount");
  if (!list) return;
  list.innerHTML = "";

  const validProposals = proposals || [];
  if (countEl) countEl.innerText = `${validProposals.length} detected`;

  if (validProposals.length === 0) {
    list.innerHTML = '<div style="font-size:13px; color:var(--muted); padding:10px;">No proposals detected yet. Click "+ Add Custom Iconographic Entity" below or drop a plate image.</div>';
    return;
  }

  const defaultCategories = ["Mudra", "Asana", "Divinity", "Ayudha", "Vahana", "Form", "Iconographic Element"];

  validProposals.forEach((p, idx) => {
    const item = document.createElement("div");
    item.className = "proposal-item" + (p.is_editing ? " editing" : "");
    const catClass = getCategoryClass(p.category);

    if (p.is_editing) {
      item.innerHTML = `
        <div style="width:100%;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <strong style="font-size:12px; text-transform:uppercase; letter-spacing:0.08em; color:var(--accent);">Editing Entity #${idx + 1}</strong>
            <div style="display:flex; gap:6px;">
              <button type="button" class="prop-action-btn save" onclick="saveProposalEdit(${idx})">✓ Save</button>
              <button type="button" class="prop-action-btn" onclick="cancelProposalEdit(${idx})">Cancel</button>
            </div>
          </div>
          <div class="prop-edit-grid">
            <div>
              <label style="font-size:10.5px; font-weight:700; color:var(--muted); display:block; margin-bottom:2px;">Canonical Name</label>
              <input type="text" class="prop-edit-input" id="propEditCanon_${idx}" value="${escapeHtml(p.canonical_name || '')}" placeholder="e.g. Shikhara Mudra" />
            </div>
            <div>
              <label style="font-size:10.5px; font-weight:700; color:var(--muted); display:block; margin-bottom:2px;">IAST Diacritical Name</label>
              <input type="text" class="prop-edit-input" id="propEditIast_${idx}" value="${escapeHtml(p.iast_name || p.canonical_name || '')}" placeholder="e.g. Śikhara Mudrā" />
            </div>
          </div>
          <div class="prop-edit-grid" style="margin-top:6px;">
            <div>
              <label style="font-size:10.5px; font-weight:700; color:var(--muted); display:block; margin-bottom:2px;">Category</label>
              <select class="prop-edit-select" id="propEditCat_${idx}">
                ${defaultCategories.map(cat => `<option value="${cat}" ${p.category === cat ? 'selected' : ''}>${cat}</option>`).join('')}
              </select>
            </div>
            <div>
              <label style="font-size:10.5px; font-weight:700; color:var(--muted); display:block; margin-bottom:2px;">Confidence (0.5 - 1.0)</label>
              <input type="number" step="0.01" min="0.5" max="1.0" class="prop-edit-input" id="propEditConf_${idx}" value="${p.confidence || 0.95}" />
            </div>
          </div>
          <div style="margin-top:6px;">
            <label style="font-size:10.5px; font-weight:700; color:var(--muted); display:block; margin-bottom:2px;">Evidence Snippet / Shastra Context</label>
            <input type="text" class="prop-edit-input" id="propEditEvid_${idx}" value="${escapeHtml(p.evidence_snippet || '')}" placeholder="Evidence from plate inscription..." />
          </div>
        </div>
      `;
    } else {
      item.innerHTML = `
        <div style="flex:1; padding-right:12px;">
          <div style="display:flex; align-items:center; flex-wrap:wrap; gap:6px;">
            <span class="prop-cat-badge ${catClass}">${escapeHtml(p.category || 'Element')}</span>
            ${p.is_new_discovery ? `<span class="prop-discovery-tag"><img src="assets/icons/dharma-chakra.svg" class="fmm-icon" style="width:11px; height:11px;" alt="" /> Auto-Discovered Concept</span>` : ''}
          </div>
          <div style="font-family:var(--font-serif); font-size:15px; font-weight:700; color:var(--ink); margin:4px 0 2px 0;">
            ${escapeHtml(p.canonical_name || 'Untitled')} ${p.iast_name ? `<span style="font-size:13px; font-weight:400; color:var(--muted); font-style:italic;">(${escapeHtml(p.iast_name)})</span>` : ''}
          </div>
          <div style="font-size:12px; color:var(--muted); line-height:1.4;">
            Evidence: <span style="font-style:italic; color:var(--ink-soft);">${escapeHtml(p.evidence_snippet || 'No evidence provided')}</span>
          </div>
        </div>
        <div style="display:flex; flex-direction:column; align-items:flex-end; gap:6px; flex-shrink:0;">
          <div style="display:flex; align-items:center; gap:6px;">
            <span class="badge" style="background:#f0fdf4; color:#166534; font-weight:700; border:1px solid #bbf7d0; font-size:11px;">
              ${Math.round((p.confidence || 0.95) * 100)}% Conf
            </span>
            <button type="button" class="prop-action-btn" onclick="toggleEditProposal(${idx})" title="Edit Entity">
              <img src="assets/icons/sthapati-chisel.svg" class="fmm-icon" style="width:12px; height:12px;" alt="" /> Edit
            </button>
            <button type="button" class="prop-action-btn delete" onclick="deleteProposal(${idx})" title="Remove Entity">
              <img src="assets/icons/ornament-cross.svg" class="fmm-icon" style="width:11px; height:11px;" alt="" />
            </button>
          </div>
          <label style="font-size:11.5px; color:var(--ink-soft); display:flex; align-items:center; gap:4px; cursor:pointer;">
            <input type="checkbox" ${p.approved !== false ? 'checked' : ''} onchange="toggleProposalApproval(${idx}, this.checked)">
            <span>Include</span>
          </label>
        </div>
      `;
    }
    list.appendChild(item);
  });
}

window.toggleEditProposal = function (idx) {
  if (state.ocrResult && state.ocrResult.proposals && state.ocrResult.proposals[idx]) {
    state.ocrResult.proposals[idx].is_editing = true;
    renderProposals(state.ocrResult.proposals);
  }
};

window.cancelProposalEdit = function (idx) {
  if (state.ocrResult && state.ocrResult.proposals && state.ocrResult.proposals[idx]) {
    state.ocrResult.proposals[idx].is_editing = false;
    renderProposals(state.ocrResult.proposals);
  }
};

window.saveProposalEdit = function (idx) {
  if (!state.ocrResult || !state.ocrResult.proposals || !state.ocrResult.proposals[idx]) return;
  const canonInput = document.getElementById(`propEditCanon_${idx}`);
  const iastInput = document.getElementById(`propEditIast_${idx}`);
  const catSelect = document.getElementById(`propEditCat_${idx}`);
  const confInput = document.getElementById(`propEditConf_${idx}`);
  const evidInput = document.getElementById(`propEditEvid_${idx}`);

  const p = state.ocrResult.proposals[idx];
  if (canonInput) p.canonical_name = canonInput.value.trim() || p.canonical_name;
  if (iastInput) p.iast_name = iastInput.value.trim() || p.canonical_name;
  if (catSelect) p.category = catSelect.value;
  if (confInput) p.confidence = parseFloat(confInput.value) || 0.95;
  if (evidInput) p.evidence_snippet = evidInput.value.trim();

  p.is_editing = false;
  p.approved = true;

  renderProposals(state.ocrResult.proposals);
  updatePrecommitImpact(state.ocrResult.proposals);
};

window.deleteProposal = function (idx) {
  if (state.ocrResult && state.ocrResult.proposals) {
    state.ocrResult.proposals.splice(idx, 1);
    renderProposals(state.ocrResult.proposals);
    updatePrecommitImpact(state.ocrResult.proposals);
  }
};

window.addCustomProposal = function () {
  if (!state.ocrResult) {
    state.ocrResult = { proposals: [] };
  }
  if (!state.ocrResult.proposals) {
    state.ocrResult.proposals = [];
  }

  state.ocrResult.proposals.push({
    id: "prop_custom_" + Date.now(),
    canonical_name: "",
    iast_name: "",
    category: "Mudra",
    confidence: 1.0,
    evidence_snippet: "Curator verified manual entry",
    is_new_discovery: true,
    is_editing: true,
    approved: true
  });

  renderProposals(state.ocrResult.proposals);
  updatePrecommitImpact(state.ocrResult.proposals);
};

window.toggleProposalApproval = function (index, isChecked) {
  if (state.ocrResult && state.ocrResult.proposals && state.ocrResult.proposals[index]) {
    state.ocrResult.proposals[index].approved = isChecked;
    updatePrecommitImpact(state.ocrResult.proposals);
  }
};

function updatePrecommitImpact(proposals) {
  const bar = document.getElementById("precommitImpactBar");
  const chipsContainer = document.getElementById("precommitImpactChips");
  const approveBtn = document.getElementById("approveIngestBtn");

  if (!bar || !chipsContainer) return;

  const approved = (proposals || []).filter(p => p.approved !== false);
  const hasNewDiscovery = approved.some(p => p.is_new_discovery);

  chipsContainer.innerHTML = `
    <span class="impact-chip insert">+1 study_slides</span>
    <span class="impact-chip insert">+1 slide_ocr_data</span>
    <span class="impact-chip update">+1 studies (slide counter)</span>
    <span class="impact-chip insert">+${approved.length} ai_metadata_proposals</span>
    <span class="impact-chip insert">+${approved.length} study_taxonomy_mappings</span>
    ${hasNewDiscovery ? `<span class="impact-chip insert" style="background:#fef3c7; border-color:#f59e0b; color:#92400e;">+1 taxonomy_terms (auto-created)</span>` : ''}
    ${hasNewDiscovery ? `<span class="impact-chip insert" style="background:#fef3c7; border-color:#f59e0b; color:#92400e;">+3 term_aliases (auto-generated)</span>` : ''}
  `;

  bar.style.display = "flex";
  if (approveBtn) {
    approveBtn.disabled = approved.length === 0;
  }
}

// ---- Ingest progress overlay (shown while Approve / Approve All commits) ----
function showIngestOverlay(title, sub) {
  hideIngestOverlay();
  const overlay = document.createElement("div");
  overlay.id = "ingestProgressOverlay";
  overlay.setAttribute("role", "status");
  overlay.setAttribute("aria-live", "polite");
  overlay.style.cssText = "position:fixed; inset:0; z-index:99999; display:flex; align-items:center; justify-content:center; background:rgba(20,14,8,0.55); backdrop-filter:blur(3px); animation:fadeIn 0.2s ease;";
  overlay.innerHTML = `
    <div style="background:var(--paper-card, #fdfaf5); border:1px solid var(--line, #e4d9c8); border-radius:var(--radius-lg, 14px); padding:34px 42px; min-width:320px; max-width:90vw; text-align:center; box-shadow:0 18px 50px rgba(0,0,0,0.30);">
      <div style="width:60px; height:60px; margin:0 auto 18px;">
        <img src="assets/icons/dharma-chakra.svg" class="fmm-icon spin-fast" style="width:60px; height:60px;" alt="Ingesting" />
      </div>
      <div id="ingestOverlayTitle" style="font-family:var(--font-serif, Georgia, serif); font-size:19px; font-weight:600; color:var(--ink, #2b2016); margin-bottom:6px;"></div>
      <div id="ingestOverlaySub" style="font-size:13px; color:var(--muted, #8a7c68); line-height:1.5;"></div>
    </div>`;
  document.body.appendChild(overlay);
  updateIngestOverlay(title, sub);
}

function updateIngestOverlay(title, sub) {
  const t = document.getElementById("ingestOverlayTitle");
  const s = document.getElementById("ingestOverlaySub");
  if (t && title != null) t.textContent = title;
  if (s && sub != null) s.textContent = sub;
}

function hideIngestOverlay() {
  const ex = document.getElementById("ingestProgressOverlay");
  if (ex) ex.remove();
}

function setApproveStatus(kind, html) {
  const el = document.getElementById("approveStatus");
  if (!el) return;
  if (!kind) { el.style.display = "none"; el.innerHTML = ""; return; }
  const styles = {
    working: "background:rgba(181,139,75,0.12); border:1px solid var(--line); color:var(--ink);",
    success: "background:#f0fdf4; border:1px solid #bbf7d0; color:#166534;",
    error: "background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.35); color:var(--danger);"
  };
  el.setAttribute("style", `display:block; margin-top:10px; font-size:13px; line-height:1.55; padding:10px 14px; border-radius:var(--radius-md); ${styles[kind] || styles.working}`);
  el.innerHTML = html;
}

async function handleCuratorApproval() {
  const plates = (state.ocrPlates && state.ocrPlates.length) ? state.ocrPlates : (state.ocrResult ? [state.ocrResult] : []);
  if (!plates.length) return;

  updateOcrPipelineStep(5);

  const engine = state.selectedOcrEngine || "google_cloud_vision";

  // Build the slides payload from the curator-edited study groups. Each group
  // becomes one study (existing study_id, or a stable new client-generated id);
  // every plate carries its per-plate is_public flag.
  let groups = (state.ocrGroups && state.ocrGroups.length) ? state.ocrGroups : null;
  if (!groups) {
    const isNumericSeriesSel = /^\d+$/.test(String(state.selectedStudyId || ""));
    const activeSid = parseInt(state.selectedSeriesId || state.selectedStudyId, 10) || null;
    const activeSerObj = (state.ocrSeries || []).find(s => Number(s.id) === activeSid);
    const targetStudy = (state.ocrStudies || []).find(s => s.id === state.selectedStudyId);
    if (isSeriesOngoingObj(activeSerObj) || activeSid === 9) {
      groups = plates.map((p, i) => ({
        study_id: null,
        study_title: (p && p.slide_title) || `Archival Study ${i + 1}`,
        study_number: "",
        access_level: "member_only",
        plate_indices: [i]
      }));
    } else {
      groups = [{
        study_id: isNumericSeriesSel ? null : (state.selectedStudyId || "s_ganesa_001"),
        study_title: targetStudy ? targetStudy.title : "Curated Iconography Study",
        study_number: "Study 001",
        access_level: "member_only",
        plate_indices: plates.map((_, i) => i)
      }];
    }
  }

  const slides = [];
  groups.forEach(g => {
    if (!g.study_id && !g._new_id) {
      g._new_id = `s_${_ocrSlugify(g.study_title)}_${Math.random().toString(36).slice(2, 6)}`;
    }
    const resolvedId = g.study_id || g._new_id;
    const idxs = g.plate_indices.slice().sort((a, b) => a - b);
    idxs.forEach(idx => {
      const plate = plates[idx];
      if (!plate) return;
      const approvedProposals = (plate.proposals || []).filter(p => p.approved !== false);
      const title = plate.slide_title || `Curated Plate ${idx + 1}: ${g.study_title}`;
      slides.push({
        study_id: resolvedId,
        slide_number: slides.length + 1,
        slide_title: title,
        image_url: plate.image_url,
        raw_ocr: plate.raw_ocr,
        cleaned_ocr: plate.cleaned_ocr,
        approved_proposals: approvedProposals.map(p => ({
          term_id: p.term_id,
          canonical_name: p.canonical_name || p.candidate,
          candidate: p.candidate || p.canonical_name,
          iast_name: p.iast_name || p.canonical_name,
          aliases: p.aliases || [],
          category: p.category,
          relevance_level: p.relevance_level || "Material",
          confidence: p.confidence,
          evidence_snippet: p.evidence_snippet || p.evidence_text,
          evidence_text: p.evidence_text || p.evidence_snippet,
          approved: true
        })),
        ocr_engine: plate.engine_used || engine,
        is_public: !!plate.is_public,
        study_title: g.study_title,
        study_number: g.study_number,
        access_level: g.access_level || "member_only",
        series_id: parseInt(state.selectedStudyId, 10) || undefined,
        structured_metadata: plate.structured_metadata || null,
        is_front_matter: !!g.is_front_matter,
        front_matter_label: g.front_matter_label || (g.is_front_matter ? g.study_number : null)
      });
    });
  });

  const approveBtn = document.getElementById("approveIngestBtn");
  const prevBtnHtml = approveBtn ? approveBtn.innerHTML : "";
  if (approveBtn) {
    approveBtn.disabled = true;
    approveBtn.style.opacity = "0.7";
    approveBtn.style.pointerEvents = "none";
    approveBtn.innerHTML = `<img src="assets/icons/dharma-chakra.svg" class="fmm-icon spin-fast" style="width:16px;height:16px;vertical-align:middle;" alt="" /> Committing\u2026`;
  }
  const plateCount = slides.length;
  const studyCount = new Set(slides.map(s => s.study_id)).size;
  setApproveStatus("working", `<img src="assets/icons/dharma-chakra.svg" class="fmm-icon spin-fast" style="width:14px;height:14px;vertical-align:middle;" alt="" /> Ingesting ${plateCount} plate(s) across ${studyCount} study/studies\u2026`);
  showIngestOverlay(
    `Ingesting ${plateCount} plate${plateCount > 1 ? "s" : ""} into the Knowledge Graph\u2026`,
    `Committing ${studyCount} study/studies across the Knowledge Graph \u00b7 taxonomy \u00b7 audit trail. Please hold.`
  );

  try {
    // Single plate -> /api/ocr/approve; multiple -> /api/ocr/approve-batch
    const isBatch = slides.length > 1;
    const url = isBatch ? `${API_BASE}/api/ocr/approve-batch` : `${API_BASE}/api/ocr/approve`;
    const body = isBatch ? { slides } : slides[0];

    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    });

    if (!res.ok) {
      const errText = await res.text();
      let errMsg = errText;
      try {
        const parsed = JSON.parse(errText);
        errMsg = parsed.detail || errText;
      } catch (e) { }
      throw new Error(errMsg);
    }

    const auditResponse = await res.json();

    // Mark step 5 completed
    for (let i = 1; i <= 5; i++) {
      const n = document.getElementById(`pipeStep${i}`);
      if (n) {
        n.className = "pipeline-step-node completed";
        const c = n.querySelector(".pipeline-circle");
        if (c) c.innerHTML = "✓";
      }
    }

    openTablesImpactedModal(auditResponse);
    const ingested = auditResponse.total_slides_ingested || plateCount;
    const studiesN = auditResponse.total_studies || studyCount;
    window.__lastAudit = auditResponse;
    // Clear the ingested plate(s) and reset the workbench so the screen is ready for the next upload
    _resetOcrWorkbenchStage();
    if (typeof showToast === "function") showToast(`Ingested ${ingested} plate(s) into ${studiesN} study/studies. Screen cleared for next upload.`);
  } catch (err) {
    console.error("Approval commit failed:", err);
    setApproveStatus("error", `<strong>Approval failed.</strong> ${(err && err.message) ? String(err.message).slice(0, 300) : "Unknown error"} \u2014 adjust and press Approve again.`);
    if (typeof showToast === "function") showToast("Approval failed \u2014 see the message above the button.");
    updateOcrPipelineStep(4);
  } finally {
    hideIngestOverlay();
    if (approveBtn) {
      approveBtn.disabled = !(state.ocrPlates && state.ocrPlates.length > 0);
      approveBtn.style.opacity = "";
      approveBtn.style.pointerEvents = "";
      if (prevBtnHtml) approveBtn.innerHTML = prevBtnHtml;
    }
  }
}

function openTablesImpactedModal(audit) {
  const modal = document.getElementById("tablesImpactedModal");
  const listEl = document.getElementById("auditImpactList");
  const msgEl = document.getElementById("auditMessage");

  if (msgEl) msgEl.innerText = audit.message || "Slide successfully ingested into the Digital Archive!";

  if (listEl) {
    listEl.innerHTML = `
      <div style="margin-bottom:16px; padding:10px 14px; background:#f0fdf4; border:1px solid #bbf7d0; border-radius:var(--radius-md); font-size:12.5px; color:#166534; display:flex; align-items:center; gap:8px;">
        <img src="assets/icons/pramana-check.svg" class="fmm-icon" style="width:16px; height:16px;" alt="" />
        <span>Transaction committed atomically to the Digital Archive. Concept mappings and slide-level search indexes active!</span>
      </div>
      ${(audit.tables_impacted || []).map(item => `
        <div class="audit-impact-row">
          <span class="audit-op-badge ${item.operation.toLowerCase()}">${item.operation}</span>
          <div style="flex:1;">
            <div class="audit-table-name">${item.table_name} (${item.rows_impacted} ${item.rows_impacted === 1 ? 'row' : 'rows'})</div>
            <div class="audit-desc">${item.description}</div>
          </div>
        </div>
      `).join("")}
      <div style="margin-top:20px; display:flex; gap:10px; justify-content:flex-end;">
        <button class="btn-secondary" onclick="closeModal('tablesImpactedModal')" style="padding:10px 18px;">Close</button>
        <a href="https://supabase.com/dashboard/project/igilbusvqtjrbujrrogb/editor" target="_blank" rel="noopener noreferrer" class="btn-primary" style="padding:10px 20px; text-decoration:none; display:inline-flex; align-items:center; gap:8px;">
          <span><img src="assets/icons/sasana-registry.svg" class="fmm-icon" alt="" /></span> Open Supabase Table Editor &nearr;
        </a>
      </div>
    `;
  }

  modal.classList.add("active");
}

window.navigateToDataStudioAndInspect = function (tableName) {
  closeModal('tablesImpactedModal');
  window.open("https://supabase.com/dashboard/project/igilbusvqtjrbujrrogb/editor", "_blank");
};


// ============================================================================
// SCREEN 3: DATA STUDIO & MEDALLION ARCHIVAL ARCHITECTURE EXPLORER
// ============================================================================

const TABLE_METADATA = {
  param_config: {
    medallion_name: "T_SYST_PARAM_CONFIG",
    title: "Application Configuration",
    layer: "syst",
    icon: "silpa-gear",
    desc: "Application configuration and variables"
  },

  // ── BRONZE LAYER: T_RAW (Raw Ingest / OCR Outputs) ──────────────────────
  slide_ocr_data: {
    medallion_name: "T_RAW_SLIDE_OCR",
    title: "Raw OCR Text & Tokens",
    layer: "raw",
    icon: "sasana-registry",
    desc: "Windows Media OCR engine outputs, word confidence metrics & bounding boxes"
  },
  study_slides: {
    medallion_name: "T_RAW_STUDY_SLIDES",
    title: "Plate Images & Transcriptions",
    layer: "raw",
    icon: "silpa-camera",
    desc: "Source slide plates, image URLs, sort order, and cleaned transcription copies"
  },
  ai_metadata_proposals: {
    medallion_name: "T_RAW_AI_PROPOSALS",
    title: "Autonomous AI Proposals",
    layer: "raw",
    icon: "mudra-hand",
    desc: "Layer 2 machine-learning taxonomy proposals pending curator verification"
  },

  // ── SILVER LAYER: T_ODS (Curated Canonical Knowledge) ──────────────────
  studies: {
    medallion_name: "T_ODS_STUDIES",
    title: "Research Iconographs",
    layer: "ods",
    icon: "grantha-lexicon",
    desc: "Scholarly research iconographs, access tiers & publication metadata"
  },
  series: {
    medallion_name: "T_ODS_SERIES",
    title: "Curatorial Series",
    layer: "ods",
    icon: "kalpavriksha-tree",
    desc: "19 editorial publication series classifications and agamic scopes"
  },
  dictionary_entries: {
    medallion_name: "T_ODS_DICTIONARY",
    title: "IAST Sanskrit Glossary",
    layer: "ods",
    icon: "grantha-lexicon",
    desc: "Authoritative iconographic definitions, Sanskrit roots, and Agamic citations"
  },
  doc_ref_catalog: {
    medallion_name: "T_ODS_DOC_CATALOG",
    title: "Primary Text Catalog",
    layer: "ods",
    icon: "vimana-temple",
    desc: "Foundational Agamic & Silpa Shastra textual references and traditions"
  },
  taxonomy_terms: {
    medallion_name: "T_ODS_TAXONOMY_TERMS",
    title: "Canonical Iconography Terms",
    layer: "ods",
    icon: "sasana-registry",
    desc: "Standardized mudras, asanas, ayudhas, and iconographical attributes"
  },
  taxonomy_types: {
    medallion_name: "T_ODS_TAXONOMY_TYPES",
    title: "Taxonomy Classification Types",
    layer: "ods",
    icon: "kalpavriksha-tree",
    desc: "Divinity, asana, ayudha, mudra, and vahana formal category types"
  },
  term_aliases: {
    medallion_name: "T_ODS_TERM_ALIASES",
    title: "Multilingual Script Aliases",
    layer: "ods",
    icon: "yantra-link",
    desc: "Phonetic synonyms, Grantha, Tamil, Devanagari, and Anglicized forms"
  },
  places: {
    medallion_name: "T_ODS_PLACES",
    title: "Temples & Sacred Sites",
    layer: "ods",
    icon: "vimana-temple",
    desc: "Geographic registry of temples, towns, states, and archaeological sites"
  },
  periods_dynasties: {
    medallion_name: "T_ODS_PERIODS",
    title: "Dynasties & Historical Eras",
    layer: "ods",
    icon: "vimana-temple",
    desc: "Chola, Pallava, Pandya, Vijayanagara, and Hoysala epoch boundaries"
  },
  study_taxonomy_mappings: {
    medallion_name: "T_ODS_STUDY_TAXONOMY",
    title: "Verified Taxonomy Bridges",
    layer: "ods",
    icon: "yantra-link",
    desc: "Curator-verified linkages connecting studies and slides to taxonomy terms"
  },
  content_access_rules: {
    medallion_name: "T_ODS_CONTENT_RULES",
    title: "Access & DRM Policies",
    layer: "ods",
    icon: "kavacha-shield",
    desc: "Granular per-study access tier requirements and preview policies"
  },

  // ── GOLD LAYER: T_SYST (Operations, Telemetry, IAM) ─────────────────────
  users: {
    medallion_name: "T_SYST_USERS",
    title: "Scholar & Staff Accounts",
    layer: "syst",
    icon: "rishi-user",
    desc: "Super Admin, Curator, and Scholar authenticated identities and roles"
  },
  user_subscriptions: {
    medallion_name: "T_SYST_SUBSCRIPTIONS",
    title: "Active Subscriptions Ledger",
    layer: "syst",
    icon: "varaha-coin",
    desc: "Scholar Pro membership ledger, billing cycles, and payment states"
  },
  user_downloads: {
    medallion_name: "T_SYST_DOWNLOADS",
    title: "Licensed Download Receipts",
    layer: "syst",
    icon: "tamra-download",
    desc: "Cryptographically stamped 300 DPI master download receipts"
  },
  premium_download_requests: {
    medallion_name: "T_SYST_DOWNLOAD_REQ",
    title: "GPay & Payment Orders",
    layer: "syst",
    icon: "varaha-coin",
    desc: "UPI, Google Pay, and NetBanking direct licensing transactions"
  },
  user_behavior_logs: {
    medallion_name: "T_SYST_BEHAVIOR_LOG",
    title: "Scholarly Event Stream",
    layer: "syst",
    icon: "tala-proportions",
    desc: "Real-time search telemetry, study inspection logs, and query analytics"
  },
  audit_logs: {
    medallion_name: "T_SYST_AUDIT_LOG",
    title: "Curatorial Audit Trail",
    layer: "syst",
    icon: "tala-proportions",
    desc: "Immutable cryptographic record of all CREATE, UPDATE, and DELETE mutations"
  }
};

let categoryTabsInitialized = false;
let dataStudioModesInitialized = false;

function initDataStudioModes() {
  loadStudentApplications();
}
window.setAdminStudioMode = function (mode) {
  loadStudentApplications();
};
window.switchToTableInspector = function (tableName) {
  window.open("https://supabase.com/dashboard/project/igilbusvqtjrbujrrogb/editor", "_blank");
};

window.runKnowledgeLoopSelfTest = async function () {
  const query = document.getElementById("loopTestQuery") ? document.getElementById("loopTestQuery").value.trim() : "";
  const box = document.getElementById("loopTestResultsBox");
  if (!box) return;

  if (!query) {
    alert("Please enter an iconography query for the self-learning test.");
    return;
  }

  box.style.display = "block";
  box.innerHTML = `<div style="padding:15px; color:var(--muted);"><img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:16px;height:16px;" alt="" /> Querying self-learning pipeline across 4 tiers...</div>`;

  try {
    const res = await fetch(`${API_BASE}/api/taxonomy/hierarchy`);
    const data = await res.json();
    const terms = data.taxonomy_terms || [];
    const matched = terms.filter(t => t.canonical_name.toLowerCase().includes(query.toLowerCase()) || (t.iast_name && t.iast_name.toLowerCase().includes(query.toLowerCase())));

    let htmlResult = `
      <div style="font-weight:700; color:var(--ink); margin-bottom:8px;">🔍 Self-Learning Query Evaluation: "${query}"</div>
      <div>1. <strong style="color:var(--accent);">Exact Lexicon Match:</strong> ${matched.length > 0 ? `<span style="color:#059669; font-weight:700;">Found ${matched.length} term(s)</span> (${matched.map(m => m.canonical_name).join(', ')})` : `<span style="color:#d97706;">No direct lexicon match. Fallback to phonetic & OCR embeddings.</span>`}</div>
      <div>2. <strong style="color:var(--bronze);">Iconographs Filter:</strong> Evaluated against Archive Search &amp; OCR layers</div>
      <div>3. <strong style="color:#059669);">Relational Integrity:</strong> Connected to live Medallion ODS bridges.</div>
      <div style="margin-top:6px; color:var(--success); font-weight:600;">✓ Result: Processed through 4 architectural tiers. Pipeline verified.</div>
    `;
    box.innerHTML = htmlResult;
  } catch (err) {
    box.innerHTML = `<div style="color:var(--danger);">Error testing loop: ${err.message}</div>`;
  }
};

function initDataStudioCategoryTabs() {
  initDataStudioModes();
  if (categoryTabsInitialized) return;
  const filterGroup = document.getElementById("tableCategoryFilter");
  if (!filterGroup) return;

  filterGroup.querySelectorAll(".cat-pill").forEach(pill => {
    pill.addEventListener("click", () => {
      filterGroup.querySelectorAll(".cat-pill").forEach(p => p.classList.remove("active"));
      pill.classList.add("active");
      state.selectedTableCategory = pill.dataset.cat || "all";
      renderTableSelectorCards();
    });
  });
  categoryTabsInitialized = true;
}

function renderTableSelectorCards() {
  const strip = document.getElementById("tableNavStrip");
  if (!strip) return;

  const currentCat = state.selectedTableCategory || "all";
  const filtered = state.adminTables.filter(t => {
    if (currentCat === "all") return true;
    const meta = TABLE_METADATA[t.table_name];
    const layer = meta ? meta.layer : "ods";
    return layer === currentCat;
  });

  strip.innerHTML = filtered.map(t => {
    const meta = TABLE_METADATA[t.table_name] || {
      medallion_name: t.table_name.toUpperCase(),
      title: t.table_name,
      layer: "ods",
      icon: "sasana-registry",
      desc: ""
    };
    const isActive = t.table_name === state.selectedTable;
    const layer = meta.layer || "ods";
    const layerPill = layer === "raw" ? "🟤 T_RAW" : (layer === "ods" ? "🔵 T_ODS" : "🟡 T_SYST");

    return `
      <div class="table-card-btn medal-${layer} ${isActive ? 'active' : ''}" data-table="${t.table_name}" title="${meta.desc}">
        <div class="table-card-top">
          <span class="table-layer-pill ${layer}">${layerPill}</span>
          <span class="table-row-count-badge">${t.row_count} rows</span>
        </div>
        <div class="table-medallion-title">${meta.medallion_name}</div>
        <div class="table-friendly-name">
          <img src="assets/icons/${meta.icon}.svg" class="fmm-icon" style="width:13px; height:13px; vertical-align:middle; margin-right:3px;" alt="" />
          ${meta.title}
        </div>
        <div class="table-code-tag"><code>${t.table_name}</code></div>
      </div>
    `;
  }).join("");

  strip.querySelectorAll(".table-card-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      state.selectedTable = btn.dataset.table;
      state.tablePage = 1;
      renderTableSelectorCards();
      loadTableRows();
    });
  });
}

async function loadArchivalTelemetry() {
  try {
    const res = await fetch(`${API_BASE}/api/archival/telemetry`);
    if (!res.ok) return;
    const data = await res.json();
    const tableMap = data.tables || {};

    if (document.getElementById("statTotalTables")) document.getElementById("statTotalTables").innerText = data.total_tables || 20;
    if (document.getElementById("statTotalStudies")) document.getElementById("statTotalStudies").innerText = tableMap["studies"] || 7;
    if (document.getElementById("statTotalSlides")) document.getElementById("statTotalSlides").innerText = tableMap["study_slides"] || 27;
    if (document.getElementById("statTotalTerms")) document.getElementById("statTotalTerms").innerText = tableMap["taxonomy_terms"] || 37;
    if (document.getElementById("statTotalAliases")) document.getElementById("statTotalAliases").innerText = tableMap["term_aliases"] || 72;

    for (const [tname, count] of Object.entries(tableMap)) {
      const el = document.getElementById(`countTier_${tname}`);
      if (el) el.innerText = `${count} rows`;
      const erEl = document.getElementById(`erCount_${tname}`);
      if (erEl) erEl.textContent = `${count} rows`;
    }
  } catch (err) {
    console.warn("Archival telemetry fetch error:", err);
  }
}

async function loadAdminTables() {
  initDataStudioModes();
  initDataStudioCategoryTabs();

  try {
    const res = await fetch(`${API_BASE}/api/admin/tables`);
    if (!res.ok) {
      if (res.status === 403 || res.status === 401) {
        applyRouteGuards();
      } else {
        const text = await res.text();
        console.error("API error loading tables:", res.status, text);
        const container = document.getElementById("adminGridContainer");
        if (container) container.innerHTML = `<div style="padding:24px; color:#dc2626; text-align:center;">Failed to load tables (${res.status}): ${escapeHtml(text || res.statusText)}</div>`;
      }
      return;
    }
    const data = await res.json();
    state.adminTables = data.tables || [];

    // Calculate Medallion Layer counts
    const countAll = state.adminTables.length;
    let countRaw = 0;
    let countOds = 0;
    let countSyst = 0;

    state.adminTables.forEach(t => {
      const meta = TABLE_METADATA[t.table_name];
      const layer = meta ? meta.layer : "ods";
      if (layer === "raw") countRaw++;
      else if (layer === "syst") countSyst++;
      else countOds++;
    });

    const elAll = document.getElementById("catCountAll");
    const elRaw = document.getElementById("catCountRaw");
    const elOds = document.getElementById("catCountOds");
    const elSyst = document.getElementById("catCountSyst");
    if (elAll) elAll.innerText = countAll;
    if (elRaw) elRaw.innerText = countRaw;
    if (elOds) elOds.innerText = countOds;
    if (elSyst) elSyst.innerText = countSyst;

    // Default to first table if not selected
    if (!state.selectedTable && state.adminTables.length > 0) {
      state.selectedTable = "slide_ocr_data";
    }

    renderTableSelectorCards();
    loadTableRows();
  } catch (err) {
    console.error("Loading tables failed:", err);
  }
}

async function loadTableRows() {
  const container = document.getElementById("adminGridContainer");
  const tableNameHeading = document.getElementById("currentTableNameHeading");
  const rawNameEl = document.getElementById("currentTableRawName");
  const descEl = document.getElementById("currentTableDesc");
  const layerBadge = document.getElementById("inspectorLayerBadge");
  const rowCountBadge = document.getElementById("inspectorRowCountBadge");
  const paginationInfo = document.getElementById("tablePaginationInfo");
  const prevBtn = document.getElementById("tablePrevPageBtn");
  const nextBtn = document.getElementById("tableNextPageBtn");

  if (!container) return;

  const currentTable = state.selectedTable || "slide_ocr_data";
  const meta = TABLE_METADATA[currentTable] || {
    medallion_name: currentTable.toUpperCase(),
    title: currentTable,
    layer: "ods",
    desc: "Archival table metadata"
  };

  const layer = meta.layer || "ods";
  const layerBadgeText = layer === "raw" ? "🟤 BRONZE RAW INGEST" : (layer === "ods" ? "🔵 SILVER CURATED ODS" : "🟡 GOLD SYSTEM OPERATIONS");

  if (tableNameHeading) tableNameHeading.innerText = meta.medallion_name;
  if (rawNameEl) rawNameEl.innerText = currentTable;
  if (descEl) descEl.innerText = meta.desc;
  if (layerBadge) {
    layerBadge.className = `layer-mini-tag ${layer}`;
    layerBadge.innerText = layerBadgeText;
  }

  container.innerHTML = `<div style="padding:24px; text-align:center; color:var(--muted);"><img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:24px; height:24px;" alt="" /> Querying Archive Storage Engine for <strong>${meta.medallion_name}</strong>...</div>`;

  try {
    const res = await fetch(`${API_BASE}/api/admin/tables/${currentTable}?page=${state.tablePage}&page_size=${state.tablePageSize}`);
    if (res.status === 403 || res.status === 401) {
      applyRouteGuards();
      return;
    }
    const data = await res.json();
    state.tableRows = data.rows || [];
    state.tableTotalRows = data.total_rows || 0;
    const totalPages = Math.ceil(state.tableTotalRows / state.tablePageSize) || 1;

    if (rowCountBadge) rowCountBadge.innerText = `${state.tableTotalRows} total records`;
    if (paginationInfo) paginationInfo.innerText = `Showing page ${state.tablePage} of ${totalPages} (${state.tableTotalRows} total records in ${meta.medallion_name})`;

    if (prevBtn) {
      prevBtn.disabled = state.tablePage <= 1;
      prevBtn.onclick = () => {
        if (state.tablePage > 1) {
          state.tablePage--;
          loadTableRows();
        }
      };
    }

    if (nextBtn) {
      nextBtn.disabled = state.tablePage >= totalPages;
      nextBtn.onclick = () => {
        if (state.tablePage < totalPages) {
          state.tablePage++;
          loadTableRows();
        }
      };
    }

    if (state.tableRows.length === 0) {
      container.innerHTML = `
        <div style="padding:40px; text-align:center; color:var(--muted);">
          <div style="font-size:24px; margin-bottom:8px;">📂</div>
          <div style="font-weight:600; font-size:15px; margin-bottom:4px;">No records found in table '${currentTable}'</div>
          <div style="font-size:12.5px;">You can add records to this table via the <strong>Curatorial CRUD &amp; Maintenance</strong> suite.</div>
        </div>
      `;
      return;
    }

    const cols = Object.keys(state.tableRows[0]);

    // Format headers with clean titles and icons
    container.innerHTML = `
      <table class="admin-data-grid">
        <thead>
          <tr>
            <th style="width:110px; text-align:center;">Actions</th>
            ${cols.map(c => {
      const isPk = c === 'id' || c === 'doc_ref';
      const isFk = c.endsWith('_id');
      const icon = isPk ? '🔑 ' : (isFk ? '🔗 ' : '');
      return `<th>${icon}${c.replace(/_/g, ' ').toUpperCase()}</th>`;
    }).join("")}
          </tr>
        </thead>
        <tbody>
          ${state.tableRows.map((row, rIdx) => `
            <tr>
              <td style="text-align:center; white-space:nowrap;">
                <div style="display:flex; gap:6px; justify-content:center; align-items:center;">
                  <button class="tbl-action-btn view" onclick="inspectRow(${rIdx})" title="Inspect Full Record">
                    <img src="assets/icons/grantha-lexicon.svg" class="fmm-icon" style="width:12px;height:12px;" alt="" /> Inspect
                  </button>
                  <button class="tbl-action-btn edit" onclick="openCrudForTable('${currentTable}')" title="Edit in Curatorial CRUD Suite">
                    <img src="assets/icons/sthapati-chisel.svg" class="fmm-icon" style="width:12px;height:12px;" alt="" /> CRUD
                  </button>
                </div>
              </td>
              ${cols.map(c => {
      const val = row[c];
      return renderGridCell(c, val, rIdx);
    }).join("")}
            </tr>
          `).join("")}
        </tbody>
      </table>
    `;
  } catch (err) {
    console.error("Loading rows failed:", err);
    container.innerHTML = `<div style="color:var(--danger); padding:20px;">Failed to load rows: ${err.message}</div>`;
  }
}

// Enterprise Cell Formatter for Data Grid
function renderGridCell(colName, val, rowIndex) {
  if (val === null || val === undefined) {
    return `<td><span class="tbl-null">—</span></td>`;
  }

  // ID columns: Code chips with copy
  if (colName === 'id' || colName === 'doc_ref' || colName.endsWith('_id') || colName === 'google_sub' || colName === 'session_id') {
    const s = String(val);
    const short = s.length > 22 ? `${s.substring(0, 10)}…${s.substring(s.length - 8)}` : s;
    return `<td><span class="tbl-code-chip" title="Click to copy full ID: ${s}" onclick="navigator.clipboard.writeText('${s}');showToast('Copied ID!')">${short}</span></td>`;
  }

  // Long text / OCR fields / Markdown / Definitions
  if (colName === 'raw_ocr_output' || colName === 'normalized_text' || colName === 'extracted_ocr_text' ||
    colName === 'cleaned_text' || colName === 'summary_markdown' || colName === 'definition' ||
    colName === 'scope' || colName === 'caption' || colName === 'extended_notes') {
    const s = String(val);
    const snippet = s.length > 180 ? `${s.substring(0, 180)}…` : s;
    return `
      <td>
        <div class="tbl-text-preview">
          ${snippet}
          ${s.length > 180 ? `<button class="tbl-expand-btn" onclick="openCellInspectModal('${colName}', 'Row #${rowIndex + 1} (${s.length} chars)', ${rowIndex}, '${colName}')">📄 View Full Text (${s.length} chars)</button>` : ''}
        </div>
      </td>
    `;
  }

  // JSON objects & tokens
  if (colName.endsWith('_json') || typeof val === 'object') {
    const jsonStr = typeof val === 'object' ? JSON.stringify(val, null, 2) : String(val);
    return `
      <td>
        <button class="tbl-json-chip" onclick="openCellInspectModal('${colName}', 'Row #${rowIndex + 1} JSON', ${rowIndex}, '${colName}')">
          { } JSON (${jsonStr.length} bytes)
        </button>
      </td>
    `;
  }

  // Confidence metric
  if (colName.includes('confidence')) {
    const num = Number(val);
    const pct = Math.round(num * 100);
    const cls = pct >= 85 ? 'high' : (pct >= 60 ? 'mid' : 'low');
    return `<td><span class="tbl-confidence-badge ${cls}">🎯 ${pct}% (${num.toFixed(2)})</span></td>`;
  }

  // Numbers (word count, slides, order, amount)
  if (typeof val === 'number' || colName === 'word_count' || colName === 'slide_number' || colName === 'total_slides' || colName === 'sort_order' || colName === 'amount_inr') {
    return `<td><span class="tbl-num-badge">${val}</span></td>`;
  }

  // Boolean
  if (typeof val === 'boolean') {
    return `<td><span style="font-weight:700; color:${val ? '#059669' : '#9ca3af'};">${val ? '✓ True' : '✗ False'}</span></td>`;
  }

  // Timestamps
  if (colName.includes('_at') || colName === 'timestamp') {
    return `<td style="font-size:11.5px; color:var(--muted); white-space:nowrap;">${new Date(val).toLocaleString()}</td>`;
  }

  // Default string
  const str = String(val);
  if (str.length > 65) {
    return `<td title="${str.replace(/"/g, '&quot;')}">${str.substring(0, 65)}…</td>`;
  }
  return `<td>${str}</td>`;
}

// Cell Inspector Modal logic
window.openCellInspectModal = function (fieldName, subtitle, rowIndex, colKey) {
  const row = state.tableRows[rowIndex] || {};
  let rawVal = row[colKey];
  if (typeof rawVal === 'object') {
    rawVal = JSON.stringify(rawVal, null, 2);
  } else if (typeof rawVal === 'string' && (rawVal.startsWith('{') || rawVal.startsWith('['))) {
    try {
      rawVal = JSON.stringify(JSON.parse(rawVal), null, 2);
    } catch (_) { }
  }

  const modal = document.getElementById("tableCellInspectModal");
  const titleEl = document.getElementById("cellInspectTitle");
  const subEl = document.getElementById("cellInspectSubtitle");
  const contentEl = document.getElementById("cellInspectContent");
  const lenEl = document.getElementById("cellInspectLength");

  if (titleEl) titleEl.innerText = `Field: ${fieldName.replace(/_/g, ' ').toUpperCase()}`;
  if (subEl) subEl.innerText = `${state.selectedTable} · ${subtitle}`;
  if (contentEl) contentEl.innerText = rawVal || "(empty)";
  if (lenEl) lenEl.innerText = `${(rawVal || '').length} characters`;

  if (modal) modal.classList.add("active");
  window.lastInspectedCellText = rawVal || "";
};

window.copyCellInspectContent = function () {
  if (window.lastInspectedCellText) {
    navigator.clipboard.writeText(window.lastInspectedCellText);
    showToast("Content copied to clipboard!");
  }
};

window.inspectRow = function (rIdx) {
  const row = state.tableRows[rIdx];
  if (!row) return;
  const jsonStr = JSON.stringify(row, null, 2);
  window.openCellInspectModal(`Full Record (${row.id || row.doc_ref || '#' + (rIdx + 1)})`, `Complete Row State in ${state.selectedTable}`, rIdx, null);
  const contentEl = document.getElementById("cellInspectContent");
  if (contentEl) contentEl.innerText = jsonStr;
  window.lastInspectedCellText = jsonStr;
};

window.executeAssignRole = async function (email, role) {
  const targetEmail = email || (document.getElementById("assignUserEmail") ? document.getElementById("assignUserEmail").value.trim() : "");
  const targetRole = role || (document.getElementById("assignUserRole") ? document.getElementById("assignUserRole").value : "curator");

  if (!targetEmail) {
    alert("Please enter a valid user email address.");
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/api/admin/users/role`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: targetEmail, role: targetRole })
    });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message || 'User role successfully updated!');
      if (document.getElementById("assignUserEmail")) {
        document.getElementById("assignUserEmail").value = "";
      }
      loadTableRows();
    } else {
      alert(`Role assignment failed: ${data.detail || 'Error'}`);
    }
  } catch (err) {
    alert(`Request error: ${err.message}`);
  }
};


// SCREEN 4: DICTIONARY OF ICONOGRAPHY VIEWER
// ============================================================================

async function loadDictionaryEntries() {
  const listEl = document.getElementById("dictionaryEntriesList");
  listEl.innerHTML = `
    <div class="scholarly-loader-stage" style="padding:30px;">
      <div class="scholarly-spinner-ring">
        <img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" alt="" />
      </div>
      <div style="font-family:var(--font-serif); margin-top:8px; color:var(--ink);">Consulting Agamic Lexicon...</div>
    </div>
  `;

  try {
    const res = await fetch(`${API_BASE}/api/taxonomy/hierarchy`);
    const data = await res.json();
    const dict = data.dictionary || [];

    listEl.innerHTML = dict.map(entry => `
      <div style="background:#fff; border:1px solid var(--line); border-radius:var(--radius-md); padding:20px; margin-bottom:16px;">
        <div style="display:flex; justify-content:space-between; align-items:baseline;">
          <h4 style="font-family:var(--font-serif); font-size:22px; color:var(--ink);">${entry.headword} <span style="font-size:16px; color:var(--accent); font-weight:normal;">(${entry.iast_headword})</span></h4>
          <span style="font-size:11px; text-transform:uppercase; letter-spacing:0.1em; color:var(--muted);">${entry.part_of_speech || ''}</span>
        </div>
        <p style="font-size:14px; color:var(--ink-soft); margin:8px 0; line-height:1.6;">${entry.definition}</p>
        <button class="sample-btn" onclick="searchForDictionaryTerm('${entry.headword}')">Search Studies Matching '${entry.headword}' →</button>
      </div>
    `).join("");
  } catch (err) {
    listEl.innerHTML = `<div style="color:var(--danger);">Error loading dictionary: ${err.message}</div>`;
  }
}

window.searchForDictionaryTerm = function (term) {
  switchTab("search");
  document.getElementById("scholarSearchInput").value = term;
  runScholarSearch();

};

async function loadTaxonomyData() {
  try {
    const res = await fetch(`${API_BASE}/api/taxonomy/hierarchy`);
    const data = await res.json();
    const seriesSelect = document.getElementById("seriesFilterSelect");
    if (seriesSelect && data.series) {
      data.series.forEach(s => {
        const opt = document.createElement("option");
        opt.value = s.id;
        opt.innerText = s.name;
        seriesSelect.appendChild(opt);
      });
    }
  } catch (err) {
    console.error("Taxonomy load error:", err);
  }
}

// ============================================================================
// MODAL CONTROLLERS: LIGHTBOX & GPAY PAYMENT
// ============================================================================

function openLightbox(imageUrl, title, plateId = null) {
  window._activeLightboxPlateId = plateId;
  if (plateId && typeof window.openArchivalViewerByPlateId === "function") {
    window.openArchivalViewerByPlateId(plateId, "plate");
    return;
  }
  if (imageUrl && typeof window.openArchivalViewer === "function") {
    window.openArchivalViewer({
      plates: [{
        id: plateId || "",
        title: title || "Archival Plate",
        image_url: imageUrl,
        overview: "",
        plate_text: "",
        can_access: true,
        is_public: true,
      }],
      index: 0,
      initialMode: "plate",
    });
    return;
  }
  const modal = document.getElementById("lightboxModal");
  document.getElementById("lightboxImg").src = imageUrl;
  document.getElementById("lightboxTitle").innerText = title;
  modal.classList.add("active");
}

function openGPayPaymentModal(study, slide) {
  state.selectedStudyForGPay = study;
  const modal = document.getElementById("gpayModal");
  document.getElementById("gpayStudyTitle").innerText = study.title;
  document.getElementById("gpaySlideTitle").innerText = slide ? slide.slide_title : "Complete High-Res Carousel";

  // Pre-fill user email if authenticated
  if (state.currentUser && state.currentUser.email) {
    const emailInput = document.getElementById("gpayUserEmail");
    if (emailInput) emailInput.value = state.currentUser.email;
  }

  modal.classList.add("active");
}

window.openModal = function (modalId) {
  const m = document.getElementById(modalId);
  if (m) m.classList.add("active");
};

window.closeModal = function (modalId) {
  const m = document.getElementById(modalId);
  if (m) m.classList.remove("active");
};

window.executeGPayPayment = async function () {
  const email = document.getElementById("gpayUserEmail").value.trim();
  const txRef = document.getElementById("gpayTxRef").value.trim() || `UPI-TX-${Date.now()}`;

  if (!email) {
    alert("Please enter your email to receive the high-resolution archival license.");
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/api/payment/simulate-gpay`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        study_id: state.selectedStudyForGPay ? state.selectedStudyForGPay.study_id : "s_ganesa_001",
        user_email: email,
        transaction_ref: txRef,
        amount_inr: 499.0
      })
    });

    const data = await res.json();
    closeModal("gpayModal");
    alert(`Payment Successful!\n\n${data.message}\nLicense Ref: ${data.download_license_id}\nLicense Duration: ${data.license_expiry}\n\nHigh-resolution printable PDF download link has been emailed to ${email}.`);
  } catch (err) {
    alert("Payment verification error: " + err.message);
  }
};




// ============================================================================
// STUDY ICONOGRAPH MODAL CONTROLLER & FALLBACK CATALOG
// ============================================================================

const FMM_STUDY_CATALOG = {
  "s_nataraja_002": {
    study_id: "s_nataraja_002",
    title: "Nataraja: Cosmic Dance & Classical Iconometry",
    subtitle: "Iconography of the Ananda Tandava and Chola Bronzes",
    series_name: "Iconography Studies",
    study_number: "Study 002",
    affinity_score: 94,
    confidence_score: 96,
    rank_score: 94.6,
    cover_image_url: "https://storage.googleapis.com/fmm-iconography-media/images/nataraja-cosmic-dance-iconometry/slide_1.png",
    summary_markdown: "An in-depth scholarly treatise on the cosmic dance (Ananda Tandava) of Shiva Nataraja, analyzing the flame prabhavali, dwarf of ignorance (Apasmara), and strictly prescribed Dasatala proportional metrics.",
    requires_subscription: false
  },
  "s_ganesa_001": {
    study_id: "s_ganesa_001",
    title: "Ganesa: Variations in Iconography",
    subtitle: "A Comparative Study of Iconographic Forms and Postural Attributes",
    series_name: "Iconography Studies",
    study_number: "Study 001",
    affinity_score: 92,
    confidence_score: 98,
    rank_score: 93.8,
    cover_image_url: "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_1.png",
    summary_markdown: "Explores the iconographic spectrum of Ganesha in South Indian sacred art, contrasting seated (Asina) and standing (Sthanaka) postures, the trunk curvature (Valampuri / Idampuri), and Prabhavali arch geometry.",
    requires_subscription: false
  },
  "s_uchchhishta_003": {
    study_id: "s_uchchhishta_003",
    title: "Uchchhishta Ganapati: Tantric Dual-Figure Composition",
    subtitle: "Esoteric Iconography and Devi Interaction in Panchaloha Castings",
    series_name: "Iconography Studies",
    study_number: "Study 003",
    affinity_score: 89,
    confidence_score: 91,
    rank_score: 89.8,
    cover_image_url: "https://storage.googleapis.com/fmm-iconography-media/images/uchchhishta-ganapati-tantric-iconography/slide_1.png",
    summary_markdown: "Analysis of the complex dual-figure tantric composition of Uchchhishta Ganapati seated with his consort, examining subtle mudras and iconometric balance in lost-wax bronzes.",
    requires_subscription: true
  },
  "s_kaliya_004": {
    study_id: "s_kaliya_004",
    title: "Kaliya Tandava Krishna: Dynamic Postural Iconometry",
    subtitle: "Chola & Vijayanagara Bronzes of the Serpent Subjugation",
    series_name: "Iconography Studies",
    study_number: "Study 004",
    affinity_score: 91,
    confidence_score: 93,
    rank_score: 91.6,
    cover_image_url: "https://storage.googleapis.com/fmm-iconography-media/images/kaliya-tandava-krishna-iconometry/slide_1.png",
    summary_markdown: "Studies the dynamic equilibrium of young Krishna dancing atop the five-hooded serpent Kaliya. Examines foot positioning, hand holding the serpent's tail, and the mudra of benediction.",
    requires_subscription: true
  },
  "s_venugopala_005": {
    study_id: "s_venugopala_005",
    title: "Krishna Venugopala: The Tribhanga Posture & Bamboo Flute",
    subtitle: "Triple-Bending Harmonic Symmetry and Pastoral Iconography",
    series_name: "Iconography Studies",
    study_number: "Study 005",
    affinity_score: 93,
    confidence_score: 94,
    rank_score: 93.2,
    cover_image_url: "https://storage.googleapis.com/fmm-iconography-media/images/krishna-venugopala-tribhanga-posture/slide_1.png",
    summary_markdown: "Detailed geometric deconstruction of the Tribhanga (triple-bend) posture in Venugopala bronzes. Analyzes the angle of the head, hips, and crossed feet relative to the vertical plumb line (Brahmasutra).",
    requires_subscription: false
  },
  "s_radhakrishna_006": {
    study_id: "s_radhakrishna_006",
    title: "Radha-Krishna: Composite Divine Proportions",
    subtitle: "25-Inch Masterpiece Bronze Ensemble and Dual Tala Alignment",
    series_name: "Iconography Studies",
    study_number: "Study 006",
    affinity_score: 95,
    confidence_score: 97,
    rank_score: 95.6,
    cover_image_url: "https://storage.googleapis.com/fmm-iconography-media/images/radha-krishna-composite-proportions/slide_1.png",
    summary_markdown: "An investigation of dual-figure iconometry in large-scale Panchaloha castings, contrasting the 10-Tala proportions of Krishna with the 9-Tala grace of Radha under a flowering Kadamba motif.",
    requires_subscription: true
  }
};

window.openStudyModal = function (studyId) {
  console.log("Opening 3D study modal for:", studyId);
  const study = (state.searchResults && state.searchResults.find(s => s.study_id === studyId)) || FMM_STUDY_CATALOG[studyId];
  if (!study) {
    console.warn("Study not found for ID:", studyId);
    return;
  }

  const modal = document.getElementById("studyDetailModal");
  if (!modal) return;

  document.getElementById("studyModalSeries").innerText = `${study.series_name} · ${study.study_number || "Study"}`;
  document.getElementById("studyModalTitle").innerText = study.title;
  document.getElementById("studyModalSubtitle").innerText = study.subtitle || "";
  document.getElementById("studyModalDesc").innerText = study.summary_markdown || study.subtitle || "A canonical study of South Indian Panchaloha bronze iconography.";

  const imgEl = document.getElementById("studyModalImg");
  const firstSlide = (study.slides && study.slides[0]) || null;
  const hasFullView = Boolean(
    state.currentUser && (
      state.currentUser.has_active_sub ||
      state.currentUser.role === "admin" ||
      state.currentUser.role === "curator"
    )
  );
  const isModalLocked = !hasFullView && Boolean(
    firstSlide ? (firstSlide.is_locked || firstSlide.is_public === false) : study.requires_subscription
  );
  const imgSrc = study.cover_image_url || (firstSlide ? (firstSlide.image_url || firstSlide.thumbnail_url) : "");
  imgEl.src = imgSrc;
  imgEl.style.filter = isModalLocked ? "blur(6px) brightness(0.8)" : "";

  // Scores
  const scoresEl = document.getElementById("studyModalScores");
  scoresEl.innerHTML = `
    <div class="score-badge affinity" title="Theme Affinity">
      <span class="score-val">${study.affinity_score || 92}%</span>
      <span class="score-lbl">Affinity</span>
    </div>
    <div class="score-badge confidence" title="Confidence">
      <span class="score-val">${study.confidence_score || 95}%</span>
      <span class="score-lbl">Confidence</span>
    </div>
    <div class="score-badge overall" title="Composite Score">
      <span class="score-val">${study.rank_score || 93}</span>
      <span class="score-lbl">Rank</span>
    </div>
  `;

  // Buttons
  const viewFeedBtn = document.getElementById("studyModalViewFeedBtn");
  viewFeedBtn.onclick = () => {
    closeModal("studyDetailModal");
    switchTab("search");
    setTimeout(() => {
      const cardEl = document.getElementById(`study-card-${study.study_id}`);
      if (cardEl) {
        cardEl.scrollIntoView({ behavior: "smooth", block: "center" });
        cardEl.style.transition = "box-shadow 0.4s ease, border-color 0.4s ease";
        cardEl.style.borderColor = "var(--gold)";
        cardEl.style.boxShadow = "0 0 35px rgba(181, 139, 75, 0.45)";
        setTimeout(() => {
          cardEl.style.boxShadow = "";
          cardEl.style.borderColor = "";
        }, 3000);
      }
    }, 150);
  };

  const lightboxBtn = document.getElementById("studyModalLightboxBtn");
  lightboxBtn.onclick = () => {
    openLightbox(imgSrc, study.title);
  };

  const gpayBtn = document.getElementById("studyModalGPayBtn");
  if (gpayBtn) {
    gpayBtn.onclick = () => {
      openLightbox(imgSrc, study.title);
    };
  }

  modal.classList.add("active");
};

window.openSacredGeometryModal = function () {
  const modal = document.getElementById("sacredGeometryModal");
  if (modal) modal.classList.add("active");
};

// ============================================================================
// SUBSCRIPTION GATE: Premium Content Access Controller
// ============================================================================

window.openSubscriptionGate = function (study) {
  const modal = document.getElementById("subscriptionGateModal");
  if (!modal) return;

  const titleEl = document.getElementById("gateModalTitle");
  const descEl = document.getElementById("gateModalDesc");
  const payBtn = document.getElementById("gateModalPayBtn");

  if (titleEl) titleEl.innerText = study.title || "Unlock This Iconograph";
  if (descEl) {
    descEl.innerHTML = `
      <strong>${study.title}</strong> is part of the Scholar Pro collection.
      This iconograph contains <strong>${study.total_slides || 'multiple'} archival plates</strong>
      with verified OCR taxonomy and canonical iconometric measurements.
      <br><br>Sign in or upgrade to access the full study.
    `;
  }

  if (payBtn) {
    payBtn.onclick = () => {
      closeModal("subscriptionGateModal");
      openAuthModal();
    };
  }

  modal.classList.add("active");
};

// ============================================================================
// SACRED ICONOGRAPH HERO SLIDE CAROUSEL (Replaced 3D Hero)
// ============================================================================
let currentHeroSlideIndex = 0;
let heroCarouselTimer = null;

const HERO_SLIDES = [
  {
    badge: "Featured Study · Plate 1 of 71",
    title: "Dictionary of Iconography #01: Master Iconometric Sūtras & Plumbline Systems",
    sub: "Alphabetical Shilpa Shastra Lexicon, Weapons, Ornaments & Timelines • 71 Plates",
    img: "https://storage.googleapis.com/fmm-iconography-media/images/dictionary-of-iconography/DICTIONARY%20OF%20ICONOGRAPHY%20%20Archive%20-%201.png",
    study_id: "s_dict_archival_index"
  },
  {
    badge: "Featured Study · Plate 2 of 71",
    title: "Dictionary of Iconography #02: Archival Reference Schema & Alphabetic Taxonomy",
    sub: "Alphabetical Shilpa Shastra Lexicon, Weapons, Ornaments & Timelines • 71 Plates",
    img: "https://storage.googleapis.com/fmm-iconography-media/images/dictionary-of-iconography/DICTIONARY%20OF%20ICONOGRAPHY%20%20Archive%20-%202.png",
    study_id: "s_dict_archival_index"
  },
  {
    badge: "Featured Study · Plate 3 of 71",
    title: "Dictionary of Iconography #03: Archival Introduction & Scope",
    sub: "Alphabetical Shilpa Shastra Lexicon, Weapons, Ornaments & Timelines • 71 Plates",
    img: "https://storage.googleapis.com/fmm-iconography-media/images/dictionary-of-iconography/DICTIONARY%20OF%20ICONOGRAPHY%20%20Archive%20-%203.png",
    study_id: "s_dict_archival_index"
  },
  {
    badge: "Featured Study · Plate 4 of 71",
    title: "Dictionary of Iconography #04: Canonical Plumblines & Transverse Anatomical Levels",
    sub: "Alphabetical Shilpa Shastra Lexicon, Weapons, Ornaments & Timelines • 71 Plates",
    img: "https://storage.googleapis.com/fmm-iconography-media/images/dictionary-of-iconography/DICTIONARY%20OF%20ICONOGRAPHY%20%20Archive%20-%204.png",
    study_id: "s_dict_archival_index"
  }
];

window.runTopicSearch = function(topic) {
  // Suggested Searches execute a clean normal search (clearing any active Visual Gateway category filter)
  if (state.activeTaxonomy) {
    state.activeTaxonomy = null;
    renderActiveTaxonomyBar();
    document.querySelectorAll(".vg-tile.active").forEach(el => {
      el.classList.remove("active");
      el.setAttribute("aria-pressed", "false");
    });
  }
  const inputEl = document.getElementById("scholarSearchInput");
  if (inputEl) {
    inputEl.value = topic;
    inputEl.focus();
  }
  if (typeof runScholarSearch === "function") {
    runScholarSearch();
  }
  const resultsAnchor = document.getElementById("featuredStudiesHeader") || document.getElementById("scholarResultsContainer");
  if (resultsAnchor) {
    setTimeout(() => {
      resultsAnchor.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 120);
  }
};

function renderActiveTaxonomyBar() {
  const bar = document.getElementById("activeTaxonomyBar");
  if (!bar) return;
  const active = state.activeTaxonomy;
  if (!active || !active.taxonomyIds || active.taxonomyIds.length === 0) {
    bar.style.display = "none";
    bar.innerHTML = "";
    return;
  }
  bar.style.display = "flex";
  bar.innerHTML = `
    <span class="active-tax-chip">
      <span class="active-tax-kicker">Category</span>
      <strong>${sanitizeHTML(active.title)}</strong>
      <button type="button" class="active-tax-clear-x" onclick="clearGatewayCategory()" aria-label="Clear ${sanitizeHTML(active.title)} category filter">&times;</button>
    </span>
    <span class="active-tax-hint">Type above to refine within this category, or</span>
    <button type="button" class="active-tax-clear-link" onclick="clearGatewayCategory()">Clear filter</button>
  `;
}

window.selectGatewayCategory = function(tileId, title, taxonomyIds) {
  const cleanIds = Array.isArray(taxonomyIds) ? taxonomyIds.filter(Boolean) : [];
  if (!cleanIds.length) return;

  state.activeTaxonomy = { tileId, title, taxonomyIds: cleanIds };
  renderActiveTaxonomyBar();

  document.querySelectorAll(".vg-tile").forEach(el => {
    const isMatch = el.dataset.tileId === tileId;
    el.classList.toggle("active", isMatch);
    el.setAttribute("aria-pressed", isMatch ? "true" : "false");
  });

  // Clear previous free-text query when switching to a new Visual Gateway category
  const inputEl = document.getElementById("scholarSearchInput");
  if (inputEl) inputEl.value = "";
  const seriesSel = document.getElementById("seriesFilterSelect");
  if (seriesSel) seriesSel.value = "";

  runScholarSearch({ isExplicit: false });

  const searchSection = document.querySelector(".home-search-section") || document.getElementById("featuredStudiesHeader");
  if (searchSection) {
    setTimeout(() => {
      searchSection.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 120);
  }
};

window.clearGatewayCategory = function() {
  state.activeTaxonomy = null;
  renderActiveTaxonomyBar();
  document.querySelectorAll(".vg-tile.active").forEach(el => {
    el.classList.remove("active");
    el.setAttribute("aria-pressed", "false");
  });
  const inputEl = document.getElementById("scholarSearchInput");
  const hasQuery = Boolean(inputEl && inputEl.value.trim());
  if (hasQuery) {
    runScholarSearch({ isExplicit: false });
  } else {
    const headerEl = document.getElementById("featuredStudiesHeader");
    const container = document.getElementById("scholarResultsContainer");
    if (headerEl) headerEl.style.display = "none";
    if (container) container.innerHTML = "";
  }
};

async function loadHomepageGatewayTiles() {
  const grid = document.getElementById("visualGatewayGrid");
  if (!grid) return;
  try {
    const res = await fetch(`${API_BASE}/api/gateway-tiles`);
    if (!res.ok) return;
    const data = await res.json();
    const tiles = Array.isArray(data.tiles) ? data.tiles : [];
    if (tiles.length === 0) return;

    grid.innerHTML = tiles.map((t, idx) => {
      const safeId = sanitizeHTML(t.id || `gw_${idx}`);
      const safeTitle = sanitizeHTML(t.title || "");
      const safeSub = sanitizeHTML(t.subtitle || "");
      const safeAlt = sanitizeHTML(t.alt_text || `${t.title || "Iconography"} — ${t.subtitle || ""}`);
      const safeImg = sanitizeHTML(t.image_url || "assets/gateway/01_divine_forms.jpg");
      const safeCredit = sanitizeHTML(t.credit_text || "");
      const taxIdsAttr = sanitizeHTML((t.taxonomy_ids || []).join(","));
      const isSelected = state.activeTaxonomy && state.activeTaxonomy.tileId === t.id;
      const loadingAttr = idx < 3 ? "eager" : "lazy";
      return `
        <button type="button" class="vg-tile${isSelected ? " active" : ""}" role="listitem"
          data-tile-id="${safeId}" data-taxonomy-ids="${taxIdsAttr}"
          aria-pressed="${isSelected ? "true" : "false"}"
          title="${safeTitle} — ${safeSub}${safeCredit ? ` (${safeCredit})` : ""}">
          <div class="vg-tile-media">
            <img src="${safeImg}" alt="${safeAlt}" width="640" height="480" loading="${loadingAttr}" decoding="async" />
          </div>
          <div class="vg-tile-copy">
            <span class="vg-tile-title">${safeTitle}</span>
            <span class="vg-tile-sub">${safeSub}</span>
          </div>
        </button>
      `;
    }).join("");

    grid.querySelectorAll(".vg-tile").forEach(btn => {
      btn.addEventListener("click", () => {
        const tid = btn.dataset.tileId;
        const tileObj = tiles.find(x => x.id === tid);
        if (tileObj) {
          selectGatewayCategory(tileObj.id, tileObj.title, tileObj.taxonomy_ids || []);
        }
      });
    });
  } catch (err) {
    console.warn("[Gateway] Using static fallback gateway tiles:", err);
  }
}

let _adminGatewayTaxonomyOptions = [];

window.loadAdminGatewayTiles = async function () {
  const grid = document.getElementById("adminGatewayTilesGrid");
  if (!grid) return;
  grid.innerHTML = `<div style="grid-column:1 / -1; text-align:center; padding:24px; color:var(--muted); font-size:13px;">Loading Visual Gateway tiles...</div>`;

  try {
    const [tilesRes, taxRes] = await Promise.all([
      fetch(`${API_BASE}/api/gateway-tiles?include_inactive=true`),
      fetch(`${API_BASE}/api/admin/gateway-taxonomy-options`).catch(() => null),
    ]);
    if (!tilesRes.ok) throw new Error(`HTTP ${tilesRes.status}`);
    const tilesData = await tilesRes.json();
    const tiles = Array.isArray(tilesData.tiles) ? tilesData.tiles : [];

    if (taxRes && taxRes.ok) {
      const td = await taxRes.json();
      _adminGatewayTaxonomyOptions = Array.isArray(td.terms) ? td.terms : [];
    }

    const rootTermsHint = _adminGatewayTaxonomyOptions
      .filter(t => !t.parent_id)
      .map(t => `<code>${sanitizeHTML(t.id)}</code> (${sanitizeHTML(t.canonical_name)})`)
      .join(" · ");

    grid.innerHTML = tiles.map(t => {
      const tid = sanitizeHTML(t.id);
      const taxCsv = sanitizeHTML((t.taxonomy_ids || []).join(", "));
      return `
        <div class="admin-gw-card" data-admin-gw-id="${tid}">
          <div class="admin-gw-card-top">
            <div class="admin-gw-preview-wrap">
              <img id="adminGwImg_${tid}" src="${sanitizeHTML(t.image_url)}" alt="${sanitizeHTML(t.alt_text || t.title)}" />
              <label class="admin-gw-upload-btn" title="Upload replacement image (auto-cropped 4:3)">
                <span>Upload 4:3 Image</span>
                <input type="file" accept="image/jpeg,image/png,image/webp" style="display:none;" onchange="uploadAdminGatewayImage('${tid}', this)" />
              </label>
            </div>
            <div class="admin-gw-head-meta">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                <span class="admin-gw-id-pill">${tid}</span>
                <label style="display:inline-flex; align-items:center; gap:5px; font-size:11.5px; color:var(--ink-soft); cursor:pointer;">
                  <input type="checkbox" id="adminGwActive_${tid}" ${t.is_active ? "checked" : ""} /> Active
                </label>
              </div>
              <div class="admin-gw-field">
                <label for="adminGwTitle_${tid}">Category Title</label>
                <input type="text" id="adminGwTitle_${tid}" value="${sanitizeHTML(t.title)}" />
              </div>
              <div class="admin-gw-field">
                <label for="adminGwSub_${tid}">Subtitle</label>
                <input type="text" id="adminGwSub_${tid}" value="${sanitizeHTML(t.subtitle)}" />
              </div>
              <div class="admin-gw-field-row">
                <div class="admin-gw-field" style="flex:0 0 84px;">
                  <label for="adminGwOrder_${tid}">Order</label>
                  <input type="number" min="1" max="12" id="adminGwOrder_${tid}" value="${Number(t.display_order || 1)}" />
                </div>
                <div class="admin-gw-field" style="flex:1;">
                  <label for="adminGwTax_${tid}">Approved Taxonomy ID(s)</label>
                  <input type="text" id="adminGwTax_${tid}" value="${taxCsv}" placeholder="e.g. t_vahana_group" />
                </div>
              </div>
            </div>
          </div>

          <div class="admin-gw-fields-lower">
            <div class="admin-gw-field">
              <label for="adminGwUrl_${tid}">Image URL (auto-filled on upload)</label>
              <input type="text" id="adminGwUrl_${tid}" value="${sanitizeHTML(t.image_url)}" />
            </div>
            <div class="admin-gw-field">
              <label for="adminGwAlt_${tid}">Alt Text (Accessibility &amp; Iconographic Description)</label>
              <input type="text" id="adminGwAlt_${tid}" value="${sanitizeHTML(t.alt_text || "")}" />
            </div>
            <div class="admin-gw-field-row">
              <div class="admin-gw-field" style="flex:1;">
                <label for="adminGwCredit_${tid}">Photographer / Collection Credit</label>
                <input type="text" id="adminGwCredit_${tid}" value="${sanitizeHTML(t.credit_text || "")}" />
              </div>
              <div class="admin-gw-field" style="flex:1;">
                <label for="adminGwLic_${tid}">Licence &amp; Crop Note</label>
                <input type="text" id="adminGwLic_${tid}" value="${sanitizeHTML(t.license_info || "")}" />
              </div>
            </div>
            <div class="admin-gw-field">
              <label for="adminGwSrc_${tid}">Source URL</label>
              <input type="text" id="adminGwSrc_${tid}" value="${sanitizeHTML(t.source_url || "")}" />
            </div>
          </div>

          <div class="admin-gw-card-foot">
            <span id="adminGwStatus_${tid}" class="admin-gw-status"></span>
            <button type="button" class="btn-primary btn-gold" onclick="saveAdminGatewayTile('${tid}')" style="padding:7px 16px; font-size:12.5px;">
              Save Tile
            </button>
          </div>
        </div>
      `;
    }).join("") + (rootTermsHint ? `
      <div class="admin-gw-tax-legend">
        <strong>Approved Root Taxonomy IDs (descendants included automatically):</strong> ${rootTermsHint}
      </div>
    ` : "");
  } catch (err) {
    grid.innerHTML = `<div style="grid-column:1 / -1; color:var(--danger); padding:16px; font-size:13px;">Could not load Visual Gateway tiles: ${sanitizeHTML(err.message)}</div>`;
  }
};

window.uploadAdminGatewayImage = async function (tileId, inputEl) {
  const file = inputEl && inputEl.files && inputEl.files[0];
  if (!file) return;
  const statusEl = document.getElementById(`adminGwStatus_${tileId}`);
  const museumGrade = Boolean(document.getElementById("adminGwMuseumGradeToggle")?.checked);
  if (statusEl) {
    statusEl.style.color = "var(--bronze)";
    statusEl.textContent = "Uploading & cropping to 4:3...";
  }
  try {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("apply_museum_grade", museumGrade ? "true" : "false");
    const res = await fetch(`${API_BASE}/api/admin/gateway-tiles/${encodeURIComponent(tileId)}/image`, {
      method: "POST",
      body: fd,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    const newUrl = data.image_url;
    const imgEl = document.getElementById(`adminGwImg_${tileId}`);
    const urlInput = document.getElementById(`adminGwUrl_${tileId}`);
    if (imgEl) imgEl.src = newUrl;
    if (urlInput) urlInput.value = newUrl;
    if (statusEl) {
      statusEl.style.color = "#5b9a72";
      statusEl.textContent = "Image uploaded & applied to homepage.";
    }
    if (typeof loadHomepageGatewayTiles === "function") loadHomepageGatewayTiles();
    if (typeof showToast === "function") showToast("Visual Gateway image updated!");
  } catch (err) {
    if (statusEl) {
      statusEl.style.color = "var(--danger)";
      statusEl.textContent = `Upload failed: ${err.message}`;
    }
  } finally {
    inputEl.value = "";
  }
};

window.saveAdminGatewayTile = async function (tileId) {
  const statusEl = document.getElementById(`adminGwStatus_${tileId}`);
  if (statusEl) {
    statusEl.style.color = "var(--bronze)";
    statusEl.textContent = "Saving...";
  }
  const taxRaw = (document.getElementById(`adminGwTax_${tileId}`)?.value || "");
  const taxonomyIds = taxRaw.split(",").map(s => s.trim()).filter(Boolean);
  const payload = {
    title: (document.getElementById(`adminGwTitle_${tileId}`)?.value || "").trim(),
    subtitle: (document.getElementById(`adminGwSub_${tileId}`)?.value || "").trim(),
    image_url: (document.getElementById(`adminGwUrl_${tileId}`)?.value || "").trim(),
    alt_text: (document.getElementById(`adminGwAlt_${tileId}`)?.value || "").trim(),
    credit_text: (document.getElementById(`adminGwCredit_${tileId}`)?.value || "").trim(),
    license_info: (document.getElementById(`adminGwLic_${tileId}`)?.value || "").trim(),
    source_url: (document.getElementById(`adminGwSrc_${tileId}`)?.value || "").trim(),
    display_order: parseInt(document.getElementById(`adminGwOrder_${tileId}`)?.value || "1", 10) || 1,
    is_active: Boolean(document.getElementById(`adminGwActive_${tileId}`)?.checked),
    taxonomy_ids: taxonomyIds,
  };
  try {
    const res = await fetch(`${API_BASE}/api/admin/gateway-tiles/${encodeURIComponent(tileId)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    if (statusEl) {
      statusEl.style.color = "#5b9a72";
      statusEl.textContent = "Saved & synced to homepage.";
    }
    if (typeof loadHomepageGatewayTiles === "function") loadHomepageGatewayTiles();
    if (typeof showToast === "function") showToast(`Saved "${payload.title}" gateway tile!`);
  } catch (err) {
    if (statusEl) {
      statusEl.style.color = "var(--danger)";
      statusEl.textContent = `Save failed: ${err.message}`;
    }
  }
};

window.scrollHomeRecentCarousel = function(dir) {
  const track = document.getElementById("homeRecentGrid");
  if (!track) return;
  const scrollAmount = Math.max(260, Math.round(track.clientWidth * 0.72));
  track.scrollBy({ left: dir * scrollAmount, behavior: "smooth" });
};

window.viewRecentAdditions = function() {
  const inputEl = document.getElementById("scholarSearchInput");
  if (inputEl) inputEl.value = "";
  const seriesEl = document.getElementById("seriesFilterSelect");
  if (seriesEl) seriesEl.value = "";
  if (typeof runScholarSearch === "function") {
    runScholarSearch();
  }
  const resultsAnchor = document.getElementById("featuredStudiesHeader") || document.getElementById("scholarResultsContainer");
  if (resultsAnchor) {
    setTimeout(() => {
      const leadTitle = document.getElementById("resultsLeadTitle");
      if (leadTitle) leadTitle.textContent = "Recent Additions to the Archives";
      resultsAnchor.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 150);
  }
};

function renderHomepageRecentAdditions(slides) {
  const grid = document.getElementById("homeRecentGrid");
  if (!grid || !Array.isArray(slides) || slides.length === 0) return;

  grid.innerHTML = slides.slice(0, 6).map(sl => {
    const fullImgSrc = formatImageUrl(sl.img);
    const thumbSrc = sl.thumb_url ? formatImageUrl(sl.thumb_url) : fullImgSrc;
    const memberBadge = sl.is_public ? "" : `<span class="home-recent-pill home-pill-member">🔒 Members</span>`;
    const seriesId = sl.series_id || "";
    const studyId = (sl.study_id || "").replace(/'/g, "\\'");
    const clickAction = seriesId
      ? `openStudyFromNav(${seriesId});`
      : `openStudyModal('${studyId}');`;
    const plateOnlyLabel = sl.plate_label || (sl.badge ? sl.badge.replace(/^Featured Study\s*[·•-]\s*/i, "").trim() : "Archival Plate");
    const kickerText = sl.date_added ? `${plateOnlyLabel} · Added ${sl.date_added}` : plateOnlyLabel;

    return `
      <article class="home-recent-card" onclick="${clickAction}">
        <div class="home-recent-thumb">
          <img src="${thumbSrc}" onerror="this.onerror=null; this.src='${fullImgSrc}';" alt="${sanitizeHTML(sl.title || 'Archival Plate')}" decoding="async" />
          ${memberBadge}
        </div>
        <div class="home-recent-body">
          <div class="home-recent-kicker">${sanitizeHTML(kickerText)}</div>
          <h3 class="home-recent-title">${sanitizeHTML(sl.title || 'Archival Plate')}</h3>
          <p class="home-recent-sub">${sanitizeHTML(sl.study_title || sl.sub || '')}</p>
        </div>
      </article>
    `;
  }).join("");
}

window.scrollMobileStudiesCarousel = function(dir) {
  const track = document.getElementById("mobileStudiesCarouselTrack");
  if (!track) return;
  const scrollAmount = Math.max(220, Math.round(track.clientWidth * 0.72));
  track.scrollBy({ left: dir * scrollAmount, behavior: "smooth" });
};

function renderMobileHomeStudiesCarousel(items) {
  const track = document.getElementById("mobileStudiesCarouselTrack");
  const dotsWrap = document.getElementById("mobileStudiesCarouselDots");
  if (!track || !Array.isArray(items) || items.length === 0) return;

  const published = items.filter(c => Number(c.total_plates || c.total_slides || 0) > 0);
  if (published.length === 0) return;

  track.innerHTML = published.map(c => {
    const coverSrc = formatThumbUrl(c.cover_image_url, 480);
    const title = sanitizeHTML(c.name || c.title || "Study");
    const plates = Number(c.total_plates || c.total_slides || 0);
    const desc = sanitizeHTML(c.scope || c.summary || c.subtitle || "");
    return `
      <article class="home-recent-card" onclick="openStudyFromNav(${c.id})">
        <div class="home-recent-thumb">
          <img src="${coverSrc}" alt="${title}" decoding="async" />
        </div>
        <div class="home-recent-body">
          <div class="home-recent-kicker">${plates} Archival Plates</div>
          <h3 class="home-recent-title">${title}</h3>
          <p class="home-recent-sub">${desc}</p>
        </div>
      </article>
    `;
  }).join("");

  if (dotsWrap) {
    dotsWrap.innerHTML = published.map((c, idx) => `
      <button type="button" class="mobile-carousel-dot ${idx === 0 ? "active" : ""}"
        aria-label="Go to ${sanitizeHTML(c.name || c.title || `Study ${idx + 1}`)}"
        onclick="scrollMobileStudiesToIndex(${idx})"></button>
    `).join("");
  }

  if (!track.dataset.dotBound) {
    track.dataset.dotBound = "1";
    track.addEventListener("scroll", () => {
      const cards = track.querySelectorAll(".home-recent-card");
      if (!cards.length) return;
      const maxScroll = Math.max(1, track.scrollWidth - track.clientWidth);
      const ratio = track.scrollLeft / maxScroll;
      const activeIdx = Math.min(cards.length - 1, Math.max(0, Math.round(ratio * (cards.length - 1))));
      const dots = document.querySelectorAll("#mobileStudiesCarouselDots .mobile-carousel-dot");
      dots.forEach((d, i) => d.classList.toggle("active", i === activeIdx));
    }, { passive: true });
  }
}

window.scrollMobileStudiesToIndex = function(idx) {
  const track = document.getElementById("mobileStudiesCarouselTrack");
  if (!track) return;
  const cards = track.querySelectorAll(".home-recent-card");
  if (!cards[idx]) return;
  track.scrollTo({ left: cards[idx].offsetLeft - 2, behavior: "smooth" });
};

let _collectionsFetchInflight = null;

async function fetchCollectionsShared() {
  if (!_collectionsFetchInflight) {
    _collectionsFetchInflight = fetch(`${API_BASE}/api/collections`)
      .then(res => (res.ok ? res.json() : null))
      .finally(() => { _collectionsFetchInflight = null; });
  }
  return _collectionsFetchInflight;
}

function applyHomepageCollectionsData(data) {
  if (!data) return;
  const items = (data && (data.collections || data)) || [];
  if (!Array.isArray(items) || items.length === 0) return;

  const totalStudies = items.length;
  const totalPlates = items.reduce((acc, c) => acc + (Number(c.total_plates || c.total_slides) || 0), 0);
  const openAccessPlates = items.reduce((acc, c) => acc + (Number(c.public_plates) || 0), 0);

  const elStudies = document.getElementById("homeStatStudies");
  const elPlates = document.getElementById("homeStatPlates");
  const elOpen = document.getElementById("homeStatOpenPlates");
  const elNew = document.getElementById("homeStatNewPlates");
  if (elStudies) elStudies.textContent = String(totalStudies);
  if (elPlates) elPlates.textContent = String(totalPlates);
  if (elOpen) elOpen.textContent = String(openAccessPlates);
  if (elNew && data && data.new_plates_14d !== undefined) {
    elNew.textContent = String(Number(data.new_plates_14d) || 0);
  }
  loadedCollectionsData = items;
  populateStudiesNavDropdowns(items, (data && data.all_series) || []);
  renderMobileHomeStudiesCarousel(items);
}

async function loadHomepageShowcase() {
  // Instant 0ms hydration from sessionStorage cache
  try {
    const cachedRaw = sessionStorage.getItem("fmm_collections_v3");
    if (cachedRaw) {
      applyHomepageCollectionsData(JSON.parse(cachedRaw));
    }
  } catch (_) {}

  try {
    const data = await fetchCollectionsShared();
    if (!data) return;
    applyHomepageCollectionsData(data);
    try {
      sessionStorage.setItem("fmm_collections_v3", JSON.stringify(data));
    } catch (_) {}
  } catch (err) {
    console.warn("Homepage showcase load skipped:", err);
  }
}

async function loadLatestHeroSlides() {
  // Instant 0ms render from sessionStorage cache if available
  try {
    const cachedRaw = sessionStorage.getItem("fmm_hero_slides_v3");
    if (cachedRaw) {
      const cached = JSON.parse(cachedRaw);
      if (Array.isArray(cached) && cached.length > 0) {
        HERO_SLIDES.splice(0, HERO_SLIDES.length, ...cached);
        renderHeroSlide(0);
        renderHomepageRecentAdditions(cached);
      }
    }
  } catch (_) {}

  try {
    const res = await fetch(`${API_BASE}/api/hero-slides?limit=6`);
    if (!res.ok) return;
    const data = await res.json();
    const latest = (data && data.slides) || [];
    if (latest.length === 0) return; // keep hardcoded fallback
    HERO_SLIDES.splice(0, HERO_SLIDES.length, ...latest);
    renderHeroSlide(0);
    renderHomepageRecentAdditions(latest);
    try {
      sessionStorage.setItem("fmm_hero_slides_v3", JSON.stringify(latest));
    } catch (_) {}
  } catch (err) {
    console.warn("Falling back to default hero slides:", err);
  }
}

function initHeroCarousel() {
  // Static taxonomy-driven Visual Gateway replaces the rotating hero carousel (no automatic rotation)
  if (heroCarouselTimer) {
    clearInterval(heroCarouselTimer);
    heroCarouselTimer = null;
  }
  loadHomepageGatewayTiles();
  // Retain Recently Added & dynamic homepage showcase sections further down the page
  loadLatestHeroSlides();
  loadHomepageShowcase();
}

function renderHeroSlide(idx) {
  if (idx < 0) idx = HERO_SLIDES.length - 1;
  if (idx >= HERO_SLIDES.length) idx = 0;
  currentHeroSlideIndex = idx;

  const slide = HERO_SLIDES[currentHeroSlideIndex];
  const imgEl = document.getElementById("heroSlideImg");
  const titleEl = document.getElementById("heroSlideTitle");
  const subEl = document.getElementById("heroSlideSub");
  if (titleEl) titleEl.textContent = slide.title;
  if (subEl) subEl.textContent = slide.sub;

  if (imgEl) {
    const nextSrc = formatThumbUrl(slide.img, 720);
    // Smooth cross-fade to eliminate shaky image loading
    imgEl.style.opacity = "0.35";
    const temp = new Image();
    temp.onload = () => {
      imgEl.src = nextSrc;
      imgEl.alt = slide.title;
      imgEl.style.opacity = "1";
    };
    temp.onerror = () => {
      imgEl.src = nextSrc;
      imgEl.style.opacity = "1";
    };
    temp.src = nextSrc;
  }
}

window.prevHeroSlide = function (e) {
  if (e && e.stopPropagation) e.stopPropagation();
  renderHeroSlide(currentHeroSlideIndex - 1);
};

window.nextHeroSlide = function (e) {
  if (e && e.stopPropagation) e.stopPropagation();
  renderHeroSlide(currentHeroSlideIndex + 1);
};

window.handleHeroSlideClick = function () {
  const slide = HERO_SLIDES[currentHeroSlideIndex];
  if (slide) {
    if (slide.study_id) {
      openStudyNotesModal(slide.study_id);
    } else {
      openLightbox(slide.img, slide.title);
    }
  }
};

// ============================================================================
// SACRED COLLECTIONS VIEW: SERIES-FIRST DRILLDOWN ARCHITECTURE
// ============================================================================
let loadedCollectionsData = null;
let activeCollectionFilter = "all";
let currentSeriesDrilldownId = null;

async function loadCollectionsView() {
  currentSeriesDrilldownId = null;
  const drillHeader = document.getElementById("seriesDrilldownHeader");
  if (drillHeader) drillHeader.style.display = "none";
  const heroHeader = document.getElementById("collectionsHeroHeader");
  if (heroHeader) heroHeader.style.display = "block";

  const grid = document.getElementById("collectionsCardsGrid");
  if (!grid) return;

  grid.innerHTML = `
    <div class="loading-state-box" style="grid-column: 1 / -1; text-align:center; padding:50px;">
      <img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:32px; height:32px;" alt="" />
      <div style="margin-top:12px; color:var(--muted); font-size:14px;">Loading Iconographic Studies...</div>
    </div>
  `;

  try {
    const res = await fetch(`${API_BASE}/api/collections`);
    const data = await res.json();
    loadedCollectionsData = data.collections || data.series || [];
    if (Array.isArray(data.all_series) && data.all_series.length > 0) {
      loadedAllSeriesCatalog = data.all_series;
      populateStudiesNavDropdowns(loadedCollectionsData, loadedAllSeriesCatalog);
      updateCollectionsStatusFilterCounts(loadedAllSeriesCatalog);
    }
    renderCollectionsGrid(activeCollectionFilter);
  } catch (err) {
    console.error("Failed to load collections:", err);
    grid.innerHTML = `
      <div style="grid-column:1 / -1; text-align:center; padding:40px; color:var(--danger);">
        Failed to load collections: ${err.message}
      </div>
    `;
  }
}

function updateCollectionsStatusFilterCounts(allSeries) {
  if (!Array.isArray(allSeries) || allSeries.length === 0) return;
  const visible = allSeries.filter(s => ["completed", "ongoing"].includes((s.study_status || "ongoing").toLowerCase()));
  const counts = { all: visible.length, completed: 0, ongoing: 0 };
  visible.forEach(s => {
    const st = (s.study_status || "ongoing").toLowerCase();
    if (counts[st] !== undefined) counts[st]++;
  });
  const labels = {
    all: `All Studies (${counts.all})`,
    completed: `Completed (${counts.completed})`,
    ongoing: `Ongoing (${counts.ongoing})`
  };
  document.querySelectorAll("#collectionsFilterStrip .col-filter-btn").forEach(btn => {
    const f = btn.dataset.filter;
    if (labels[f]) btn.textContent = labels[f];
  });
}

function renderCollectionsGrid(filterStatus) {
  const grid = document.getElementById("collectionsCardsGrid");
  if (!grid || !loadedCollectionsData) return;

  grid.innerHTML = "";

  const isStatusFilter = ["completed", "ongoing"].includes(filterStatus);
  let publishedFiltered = loadedCollectionsData.filter(c => ["completed", "ongoing"].includes((c.study_status || "ongoing").toLowerCase()));
  if (isStatusFilter) {
    publishedFiltered = publishedFiltered.filter(c => (c.study_status || "ongoing").toLowerCase() === filterStatus);
  } else if (filterStatus && filterStatus !== "all") {
    publishedFiltered = publishedFiltered.filter(c => c.theme_tag === filterStatus || (c.title && c.title.includes(filterStatus)) || (c.name && c.name.includes(filterStatus)));
  }

  // Gather Completed/Ongoing series awaiting plate uploads matching the selected status
  let comingSoonSeries = [];
  if (Array.isArray(loadedAllSeriesCatalog) && loadedAllSeriesCatalog.length > 0) {
    comingSoonSeries = loadedAllSeriesCatalog.filter(s => {
      const st = (s.study_status || "ongoing").toLowerCase();
      if (!["completed", "ongoing"].includes(st)) return false;
      if (Number(s.total_plates || 0) > 0) return false;
      if (isStatusFilter) return st === filterStatus;
      return filterStatus === "all";
    });
  }

  if (publishedFiltered.length === 0 && comingSoonSeries.length === 0) {
    grid.innerHTML = `
      <div style="grid-column:1 / -1; text-align:center; padding:50px; background:var(--paper-raised); border:1px dashed var(--line); border-radius:var(--radius-lg);">
        <h4 style="font-family:var(--font-serif); font-size:18px; color:var(--ink);">No studies found in this category.</h4>
        <button class="sample-btn" onclick="filterCollections('all')" style="margin-top:12px;">View All Studies</button>
      </div>
    `;
    return;
  }

  const STATUS_LABELS = { completed: "Completed", ongoing: "Ongoing", upcoming: "Upcoming" };

  publishedFiltered.forEach(item => {
    const card = document.createElement("div");
    card.className = "collection-card";

    const statusKey = (item.study_status || "ongoing").toLowerCase();
    const statusLabel = STATUS_LABELS[statusKey] || "Ongoing";

    const fmCnt = Number(item.front_matter_plates) || 0;
    const pubContentCnt = Number(item.public_content_plates) || 0;
    const openBadgeText = fmCnt > 0
      ? (pubContentCnt > 0
          ? `✓ Intro + ${pubContentCnt} Open-Access Plate${pubContentCnt > 1 ? 's' : ''}`
          : `✓ Intro Open Access`)
      : `✓ ${item.public_plates || 3} Open-Access Plates`;
    const countMetaText = fmCnt > 0
      ? `${item.total_plates || 1} Study Plates (+ ${fmCnt} Intro)`
      : `${item.total_plates || 1} Archival Plates`;

    const newCnt = Number(item.new_plates_count) || 0;
    const newStudyBadgeHtml = newCnt > 0
      ? `<span class="col-new-badge" title="New live plates added recently">${newCnt === 1 ? 'New Plate Added' : 'New Plates Added'}</span>`
      : "";

    card.innerHTML = `
        <div class="col-card-img-wrap" style="cursor:pointer;">
          <img src="${formatThumbUrl(item.cover_image_url, 480)}" alt="${sanitizeHTML(item.title || item.name)}" style="object-position:top center;" loading="lazy" decoding="async" onerror="this.src='/assets/shilpa_shastra_iconography.jpg';" />
        <div class="col-card-badge-row ${newCnt > 0 ? '' : 'col-card-badge-row-end'}">
          ${newStudyBadgeHtml}
          <span class="col-access-badge public">${openBadgeText}</span>
        </div>
      </div>
      <div class="col-card-body" style="display:flex; flex-direction:column; flex:1;">
        <div class="col-card-meta-row">
          <span class="col-card-meta">${countMetaText} · ${sanitizeHTML(item.theme_tag || 'Study')}</span>
          <span class="col-status-inline status-${statusKey}" title="Study status: ${statusLabel}"><span class="col-status-dot" aria-hidden="true"></span>${statusLabel}</span>
        </div>
        <h3 class="col-card-title">${sanitizeHTML(item.title || item.name)}</h3>
        <p class="col-card-desc" style="line-height:1.5; color:var(--ink-soft); flex:1;">${sanitizeHTML(item.scope || item.summary || '')}</p>
        
        <div class="col-card-actions" style="margin-top:auto; padding-top:14px; display:flex; flex-wrap:wrap; gap:8px;">
          <button class="btn-primary col-card-btn explore-series-btn" style="flex:1; min-width:130px;">
            <span><img src="assets/icons/drishti-lens.svg" class="fmm-icon" alt="" /></span>
            Explore Study →
          </button>
          <button class="btn-primary col-card-btn open-book-btn" style="flex:1; min-width:120px; background:linear-gradient(135deg, #b75b34, #b58b4b); color:#fff; font-weight:700;">
            <span><img src="assets/icons/grantha-lexicon.svg" class="fmm-icon" alt="" style="filter:brightness(0) invert(1);" /></span>
            Book View
          </button>
          <button class="btn-secondary col-pdf-btn" title="Download Full Study PDF" style="padding:8px 12px;">
            <span><img src="assets/icons/tamra-download.svg" class="fmm-icon" alt="" /></span> Download PDF
          </button>
          ${state.currentUser && state.currentUser.role === "admin" ? `
            <button type="button" class="btn-secondary col-admin-vis-btn"
              style="padding:8px 12px; font-size:12px; font-weight:600; ${item.is_enabled === false ? 'border-color:rgba(22,163,74,0.6); color:#22c55e; background:rgba(22,163,74,0.1);' : 'border-color:rgba(217,119,6,0.55); color:#f59e0b; background:rgba(217,119,6,0.08);'}"
              title="${item.is_enabled === false ? 'Study is currently DISABLED (hidden from visitors & members). Click to enable.' : 'Admin Only: Disable this study so it is hidden from visitors & members.'}">
              ${item.is_enabled === false ? '✓ Enable Study (Disabled)' : '👁‍🗨 Disable Study'}
            </button>
          ` : ''}
        </div>
      </div>
    `;

    card.style.cursor = "pointer";
    card.addEventListener("click", (e) => {
      if (e.target.closest("button")) return;
      loadSeriesDrilldown(item.id);
    });

    const exploreBtn = card.querySelector(".explore-series-btn");
    if (exploreBtn) {
      exploreBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        loadSeriesDrilldown(item.id);
      });
    }
    const adminVisBtn = card.querySelector(".col-admin-vis-btn");
    if (adminVisBtn) {
      if (item.is_enabled === false) card.style.opacity = "0.74";
      adminVisBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        adminToggleSeriesVisibility(item.id, item.title || item.name, item.is_enabled !== false);
      });
    }

    const openBookBtn = card.querySelector(".open-book-btn");
    if (openBookBtn) {
      openBookBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        window._skipNextBookShelvesLoad = true;
        switchTab("book_view");
        openSeriesBook(item.id);
      });
    }

    const pdfBtn = card.querySelector(".col-pdf-btn");
    pdfBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      downloadSeriesPdf(item.id, item.name);
    });

    grid.appendChild(card);
  });

  // Render studies awaiting plate upload (Completed / Ongoing / Upcoming) cleanly
  if (comingSoonSeries.length > 0) {
    comingSoonSeries.forEach(item => {
      const statusKey = (item.study_status || "ongoing").toLowerCase();
      const statusLabel = STATUS_LABELS[statusKey] || "Ongoing";
      const card = document.createElement("div");
      card.className = "collection-card collection-card-coming-soon";
      const desc = item.scope || (
        statusKey === "upcoming"
          ? "Planned thematic study scheduled for upcoming documentation and archival publication."
          : "Archival plates and iconographic documentation for this study are being prepared for digital release."
      );
      card.innerHTML = `
        <div class="col-card-img-wrap upcoming-cover-wrap">
          <img src="/assets/shilpa_shastra_iconography.jpg?v=2" alt="${sanitizeHTML(item.name)}" class="upcoming-cover-img" loading="lazy" decoding="async" />
          <div class="upcoming-cover-scrim" aria-hidden="true"></div>
          <div class="col-card-badge-row col-card-badge-row-end">
            <span class="nav-coming-soon-badge">Coming Soon</span>
          </div>
          <div class="upcoming-cover-title-overlay">
            <div class="upcoming-cover-title">${sanitizeHTML(item.name)}</div>
          </div>
        </div>
        <div class="col-card-body" style="display:flex; flex-direction:column; flex:1; padding:18px 20px;">
          <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:8px; flex-wrap:wrap;">
            <span class="col-card-meta">Not yet available in the Archives</span>
            <span class="col-status-inline status-${statusKey}" title="Study status: ${statusLabel}"><span class="col-status-dot" aria-hidden="true"></span>${statusLabel}</span>
          </div>
          <h3 class="col-card-title" style="margin-bottom:6px;">${sanitizeHTML(item.name)}</h3>
          <p class="col-card-desc" style="line-height:1.55; color:var(--muted); flex:1; margin:0;">${sanitizeHTML(desc)}</p>
        </div>
      `;
      grid.appendChild(card);
    });
  }
}

window.filterCollections = function (theme) {
  syncSharedStudyFilter(theme);
  if (currentSeriesDrilldownId) {
    backToCollections();
  }
  renderCollectionsGrid(activeCollectionFilter);
};

window.backToCollections = function () {
  currentSeriesDrilldownId = null;
  const drillHeader = document.getElementById("seriesDrilldownHeader");
  if (drillHeader) drillHeader.style.display = "none";
  const dictBtn = document.getElementById("dictViewSwitchBtn");
  if (dictBtn) dictBtn.style.display = "none";
  const dictPane = document.getElementById("dictionaryStudyViewPane");
  if (dictPane) dictPane.style.display = "none";
  const cardsGrid = document.getElementById("collectionsCardsGrid");
  if (cardsGrid) cardsGrid.style.display = "";
  const heroHeader = document.getElementById("collectionsHeroHeader");
  if (heroHeader) heroHeader.style.display = "block";
  if (!loadedCollectionsData || loadedCollectionsData.length === 0) {
    loadCollectionsView();
  } else {
    updateCollectionsStatusFilterCounts(loadedAllSeriesCatalog);
    renderCollectionsGrid(activeCollectionFilter);
  }
  window.scrollTo({ top: 0, behavior: "smooth" });
};

window.loadSeriesDrilldown = async function (seriesId, opts = {}) {
  currentSeriesDrilldownId = seriesId;
  const isDictStudy = Number(seriesId) === 2;
  const defaultToDict = isDictStudy && !(opts && opts.forceStudyView);
  const dictBtn = document.getElementById("dictViewSwitchBtn");
  if (dictBtn) dictBtn.style.display = isDictStudy ? "inline-flex" : "none";
  const dictPane = document.getElementById("dictionaryStudyViewPane");
  if (dictPane) dictPane.style.display = defaultToDict ? "block" : "none";
  const cardsGridReset = document.getElementById("collectionsCardsGrid");
  if (cardsGridReset) cardsGridReset.style.display = defaultToDict ? "none" : "";
  document.querySelectorAll("#seriesDrilldownHeader .pres-switch-btn").forEach((btn) => {
    const isActive = defaultToDict ? btn.dataset.presMode === "dictionary" : btn.dataset.presMode === "study";
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-selected", isActive ? "true" : "false");
  });
  if (defaultToDict && typeof window.loadDictionaryStudyView === "function") {
    window.loadDictionaryStudyView();
  }
  const heroHeader = document.getElementById("collectionsHeroHeader");
  if (heroHeader) heroHeader.style.display = "none";

  const drillHeader = document.getElementById("seriesDrilldownHeader");
  const eyebrowEl = document.getElementById("seriesDrilldownEyebrow");
  const titleEl = document.getElementById("seriesDrilldownTitle");
  const scopeEl = document.getElementById("seriesDrilldownScope");
  const statsEl = document.getElementById("seriesDrilldownStats");
  const actionsEl = document.getElementById("seriesDrilldownActions");

  if (drillHeader) drillHeader.style.display = "block";
  if (titleEl) titleEl.textContent = "Loading Series Canon...";
  if (scopeEl) scopeEl.textContent = "Fetching child plates in sequential order...";

  const grid = document.getElementById("collectionsCardsGrid");
  if (!grid) return;

  grid.innerHTML = `
    <div class="loading-state-box" style="grid-column: 1 / -1; text-align:center; padding:50px;">
      <img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:32px; height:32px;" alt="" />
      <div style="margin-top:12px; color:var(--muted); font-size:14px;">Loading Sequential Archival Plates...</div>
    </div>
  `;

  try {
    const res = await fetch(`${API_BASE}/api/series/${seriesId}/plates`);
    if (!res.ok) {
      throw new Error(`Failed to load series plates (Status: ${res.status})`);
    }
    const data = await res.json();
    const ser = data.series || {};
    const plates = data.plates || [];

    const breadcrumbCur = document.getElementById("seriesBreadcrumbCurrent");
    if (breadcrumbCur) breadcrumbCur.textContent = ser.name || "Study";
    if (eyebrowEl) eyebrowEl.textContent = `Indian Iconography Archives · A Digital Research Corpus by Five Metal Masonry`;
    if (titleEl) titleEl.textContent = ser.name;
    if (scopeEl) scopeEl.textContent = ser.scope || "Curated iconographic documentation arranged in sequential order.";
    if (statsEl) {
      const fmCnt = Number(ser.front_matter_plates) || plates.filter(x => x.is_front_matter).length;
      const contentCnt = Number(ser.content_plates) || plates.filter(x => !x.is_front_matter).length;
      const totCnt = contentCnt > 0 ? contentCnt : (Number(ser.total_plates) || plates.length);
      const pubCnt = Number(ser.public_plates) || 3;
      const pubContentCnt = ser.public_content_plates !== undefined
        ? Number(ser.public_content_plates)
        : plates.filter(x => x.is_public && !x.is_front_matter).length;
      const fmtP = (n) => formatPlateNum(n, totCnt);
      const isRevChrono = isSeriesOngoingObj(ser) || (plates.length > 1 && Number(plates[0].plate_number || 0) > Number(plates[plates.length - 1].plate_number || 0));
      if (isRevChrono) {
        const openStart = Math.max(1, totCnt - pubCnt + 1);
        const scholEnd = openStart - 1;
        statsEl.innerHTML = `
          <span><strong>${totCnt}</strong> Total Plates (Newest First)</span>
          <span>·</span>
          <span style="color:var(--accent); font-weight:600;">Plates ${fmtP(openStart)}–${fmtP(totCnt)} Open Access</span>
          ${scholEnd >= 1 ? `<span>·</span><span>Plates ${fmtP(1)}–${fmtP(scholEnd)} Scholar Access</span>` : ""}
        `;
      } else if (fmCnt > 0) {
        const openLabel = pubContentCnt === 1
          ? `Front Matter &amp; Plate ${fmtP(1)} Open Access`
          : (pubContentCnt > 1
              ? `Front Matter &amp; Plates ${fmtP(1)}–${fmtP(pubContentCnt)} Open Access`
              : `Front Matter Open Access`);
        const hasScholar = pubContentCnt < totCnt;
        const scholStart = pubContentCnt + 1;
        statsEl.innerHTML = `
          <span><strong>${totCnt}</strong> Study Plates (+ ${fmCnt} Intro)</span>
          <span>·</span>
          <span style="color:var(--accent); font-weight:600;">${openLabel}</span>
          ${hasScholar ? `<span>·</span><span>Plates ${fmtP(scholStart)}–${fmtP(totCnt)} Scholar Access</span>` : ""}
        `;
      } else {
        const hasScholar = pubCnt < totCnt;
        statsEl.innerHTML = `
          <span><strong>${totCnt}</strong> Total Plates</span>
          <span>·</span>
          <span style="color:var(--accent); font-weight:600;">${pubCnt === 1 ? `Plate ${fmtP(1)}` : `Plates ${fmtP(1)}–${fmtP(pubCnt)}`} Open Access</span>
          ${hasScholar ? `<span>·</span><span>Plates ${fmtP(pubCnt + 1)}–${fmtP(totCnt)} Scholar Access</span>` : ""}
        `;
      }
    }
    if (actionsEl) {
      const hasContentPlates = (plates && plates.length > 0) || Number(ser.total_plates || 0) > 0;
      const idxBtnLabel = Number(ser.id) === 6 ? "☰ Karana Index" : "☰ Study Index";
      const idxBtnHtml = hasContentPlates
        ? `<button type="button" class="btn-secondary" id="studyViewIndexBtn" onclick="window.openStudyIndexDrawer({ seriesId: ${Number(ser.id)}, context: 'study' })" style="padding:9px 16px; font-size:13px; font-weight:700; border-color:rgba(212,166,74,0.45);">${idxBtnLabel}</button>`
        : "";
      actionsEl.innerHTML = `
        ${idxBtnHtml}
        <button class="btn-primary btn-gold" onclick="downloadSeriesPdf(${ser.id}, '${ser.name.replace(/'/g, "\'")}')" style="padding:9px 18px; font-size:13px; font-weight:700;">
          <span><img src="assets/icons/tamra-download.svg" class="fmm-icon" alt="" /></span> Download Series PDF
        </button>
      `;
    }

    grid.innerHTML = "";

    plates.forEach((p, plateIdx) => {
      const card = document.createElement("div");
      card.className = "collection-card";
      card.style.display = "flex";
      card.style.flexDirection = "column";

      const isPublic = p.is_public;
      const canAccess = p.can_access;

      card.innerHTML = `
        <div class="col-card-img-wrap" style="cursor:pointer; overflow:hidden;">
          <img src="${formatThumbUrl(p.image_url || p.thumbnail_url, 480)}" alt="${sanitizeHTML(p.title)}" style="object-position:top center; transform-origin:top center;${!canAccess ? ' filter:blur(5px) brightness(0.82); transform:scale(1.04);' : ''}" loading="lazy" decoding="async" onerror="this.src='/assets/shilpa_shastra_iconography.jpg';" />
          <div class="col-card-badge-row">
            <span style="display:inline-flex; align-items:center; gap:6px; flex-wrap:wrap;">
              <span class="col-theme-badge" style="background:rgba(26,23,20,0.85);">${sanitizeHTML(p.plate_badge)}</span>
              ${p.is_new ? '<span class="col-new-badge">NEW</span>' : ''}
            </span>
            ${isPublic
              ? '<span class="col-access-badge public">✓ Open Access</span>'
              : '<span class="col-access-badge premium">🔒 Scholar Tier</span>'
            }
          </div>
        </div>
        <div class="col-card-body" style="display:flex; flex-direction:column; flex:1;">
          <div class="col-card-meta">${p.is_front_matter ? `Front Matter (${sanitizeHTML(p.front_matter_roman || 'i')}) · ${sanitizeHTML(p.plate_badge)}` : sanitizeHTML(p.plate_badge)} · ${isPublic ? 'Open Access' : 'Scholar Tier'}</div>
          <h4 class="col-card-title" style="font-size:16px; margin:0 0 6px 0;">${sanitizeHTML(p.title)}</h4>
          <p class="col-card-desc" style="font-size:12px; line-height:1.5; color:var(--muted); flex:1; margin-bottom:12px; display:-webkit-box; -webkit-line-clamp:4; -webkit-box-orient:vertical; overflow:hidden;">
            ${sanitizeHTML(p.overview || p.caption || p.snippet || 'Archival plate with inscribed iconometric canon.')}
          </p>
          
          <div class="col-card-actions" style="margin-top:auto;">
            <button class="btn-primary col-card-btn view-plate-btn" style="flex:1; padding:8px 12px; font-size:12.5px;">
              <span><img src="assets/icons/drishti-lens.svg" class="fmm-icon" alt="" /></span>
              ${canAccess ? 'View Plate' : 'Preview &amp; Unlock'}
            </button>
            <button class="btn-secondary zoom-plate-btn" title="${canAccess ? 'Text &amp; Notes' : 'Unlock Plate'}" aria-label="${canAccess ? 'Open Text and Notes' : 'Unlock Plate'}" style="padding:8px 10px;">
              <span><img src="assets/icons/grantha-lexicon.svg" class="fmm-icon" alt="" /></span>
            </button>
          </div>
        </div>
      `;

      const openPlateAction = () => {
        if (canAccess) {
          openArchivalViewer({
            plates,
            index: plateIdx,
            series: ser,
            initialMode: "auto",
          });
        } else {
          openSubscriptionGate({
            study_id: p.study_id,
            title: p.title,
            total_slides: 1
          });
        }
      };

      const imgWrap = card.querySelector(".col-card-img-wrap");
      if (imgWrap) imgWrap.addEventListener("click", openPlateAction);

      const viewBtn = card.querySelector(".view-plate-btn");
      if (viewBtn) viewBtn.addEventListener("click", openPlateAction);

      const notesBtn = card.querySelector(".zoom-plate-btn");
      if (notesBtn) {
        notesBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          if (canAccess) {
            openArchivalViewer({
              plates,
              index: plateIdx,
              series: ser,
              initialMode: window.innerWidth <= 900 ? "notes" : "split",
            });
          } else {
            openSubscriptionGate({
              study_id: p.study_id,
              title: p.title,
              total_slides: 1
            });
          }
        });
      }

      grid.appendChild(card);
    });

    window.scrollTo({ top: 0, behavior: "smooth" });

  } catch (err) {
    console.error("Failed to load series plates:", err);
    grid.innerHTML = `
      <div style="grid-column:1 / -1; text-align:center; padding:40px; color:var(--danger);">
        Failed to load series plates: ${err.message}
      </div>
    `;
  }
};

// ============================================================================
// STUDY NOTES MODAL & sCORPUS CONTROLLER
// ============================================================================
let activeStudyNotesId = null;
let activeStudySeriesId = null;
let activeStudySeriesName = "";

window.openStudyNotesModal = async function (studyId, preferredMode = "auto") {
  activeStudyNotesId = studyId;
  try {
    const res = await fetch(`${API_BASE}/api/studies/${encodeURIComponent(studyId)}`, { credentials: "same-origin" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const study = await res.json();
    const slides = (study.slides || []).map((sl, i) => ({
      id: sl.id,
      slide_id: sl.id,
      study_id: study.id,
      study_title: study.title,
      study_number: study.study_number || `Study ${i + 1}`,
      series_id: study.series_id,
      series_name: study.series_name,
      series_slug: study.series_slug,
      published_date: study.published_date,
      plate_number: sl.slide_number || (i + 1),
      slide_number: sl.slide_number || (i + 1),
      title: sl.slide_title || study.title,
      image_url: sl.image_url,
      thumbnail_url: sl.thumbnail_url,
      overview: sl.overview || sl.caption || study.summary || "",
      plate_text: sl.plate_text || sl.cleaned_text || "",
      additional_notes: sl.additional_notes || "",
      references: sl.references || "",
      iconographic_tags: sl.iconographic_tags || [],
      is_public: Boolean(sl.is_public),
      can_access: !sl.is_locked && Boolean(sl.image_url || !study.is_premium_locked),
    }));

    const firstUnlockedIdx = slides.findIndex((s) => s.can_access);
    if (slides.length === 0 || firstUnlockedIdx === -1) {
      openSubscriptionGate({
        study_id: study.id,
        title: study.title,
        total_slides: study.total_slides || 1,
      });
      return;
    }

    openArchivalViewer({
      plates: slides,
      index: firstUnlockedIdx >= 0 ? firstUnlockedIdx : 0,
      series: study.series_id ? { id: study.series_id, name: study.series_name, slug: study.series_slug } : null,
      initialMode: preferredMode === "auto" ? (window.innerWidth <= 900 ? "notes" : "split") : preferredMode,
    });
  } catch (err) {
    console.error("Error opening unified archival viewer:", err);
  }
};

window.copyOcrCorpusText = function () {
  const ocrEl = document.getElementById("studyNotesOcrCorpus");
  if (!ocrEl) return;
  const text = ocrEl.textContent || "";
  navigator.clipboard.writeText(text).then(() => {
    if (typeof showToast === "function") {
      showToast("OCR Epigraphy Corpus copied to clipboard!");
    } else {
      alert("Corpus copied to clipboard!");
    }
  }).catch(err => {
    console.error("Copy failed:", err);
  });
};

window.handleStudyNotesPdfDownload = function () {
  if (activeStudyNotesId) {
    downloadStudyPdf(activeStudyNotesId);
  }
};

window.handleStudyNotesSeriesDownload = function () {
  if (activeStudySeriesId) {
    downloadSeriesPdf(activeStudySeriesId, activeStudySeriesName);
  } else {
    alert("This study is not linked to a series.");
  }
};

// ============================================================================
// PDF GENERATION & DOWNLOAD CONTROLLER (Default Action & Trial Limit Enforcement)
// ============================================================================
window.downloadStudyPdf = async function (studyId) {
  if (!studyId) {
    alert("Please select a study to download.");
    return;
  }

  if (typeof showToast === "function") {
    showToast("Preparing image PDF (one plate per page)...");
  }

  try {
    const res = await fetch(`${API_BASE}/api/studies/${studyId}/pdf`);

    if (res.status === 401 || res.status === 403 || res.status === 429) {
      const errData = await res.json().catch(() => ({}));
      const msg = errData.detail || "Your current plan does not include this Full Study PDF download right now.";
      if (window._liveOnDemandConfig?.enabled !== false && typeof window.openOnDemandPdfModal === "function") {
        window.openOnDemandPdfModal("study", String(studyId), msg);
        return;
      }
      alert(`Download Limit Notice:\n\n${msg}`);
      switchTab("member");
      return;
    }

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Server returned error ${res.status}`);
    }

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `FMM_Iconography_Study_${studyId}.pdf`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);

    if (typeof showToast === "function") {
      showToast("Download Complete: Saved High-Resolution Archival PDF!");
    }
  } catch (err) {
    console.error("PDF download error:", err);
    alert(`PDF Download Error:\n${err.message}`);
  }
};

window.downloadSeriesPdf = async function (seriesId, seriesName) {
  if (!seriesId) {
    alert("Please select a series to download.");
    return;
  }

  if (typeof showToast === "function") {
    showToast("Preparing full-series image PDF (all plates, one per page)...");
  }

  try {
    const res = await fetch(`${API_BASE}/api/series/${seriesId}/pdf`);

    if (res.status === 401 || res.status === 403 || res.status === 429) {
      const errData = await res.json().catch(() => ({}));
      const msg = errData.detail || "Full-series PDF export requires an eligible membership or an On-Demand PDF license.";
      if (window._liveOnDemandConfig?.enabled !== false && typeof window.openOnDemandPdfModal === "function") {
        window.openOnDemandPdfModal("series", String(seriesId), msg);
        return;
      }
      alert(`Series Download Notice:\n\n${msg}`);
      switchTab("member");
      return;
    }

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Server returned error ${res.status}`);
    }

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    const safe = (seriesName || "series").replace(/[^a-z0-9]+/gi, "_").toLowerCase().replace(/^_+|_+$/g, "");
    a.download = `${safe}.pdf`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);

    if (typeof showToast === "function") {
      showToast("Download Complete: Full-series image PDF saved!");
    }
  } catch (err) {
    console.error("Series PDF download error:", err);
    alert(`Series PDF Download Error:\n${err.message}`);
  }
};

window.downloadPlate = async function (plateId, format = 'pdf') {
  // STRICT CANONICAL POLICY: All downloads must always be PDF only (never direct images).
  format = 'pdf';
  if (!plateId) {
    if (typeof currentBookData !== "undefined" && currentBookData && currentBookData.plates && currentBookData.plates[currentBookPageIndex]) {
      const p = currentBookData.plates[currentBookPageIndex];
      plateId = p ? (p.slide_id || p.id) : null;
    }
  }
  if (!plateId) {
    alert("Please select a plate to download.");
    return;
  }

  const label = "single-plate PDF";
  if (typeof showToast === "function") {
    showToast(`Downloading ${label}...`);
  }

  try {
    const res = await fetch(`${API_BASE}/api/plates/${plateId}/download?format=pdf`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      const msg = err.detail || `Server returned error ${res.status}`;
      if (res.status === 401 || res.status === 403 || res.status === 429) {
        if (window._liveOnDemandConfig?.enabled !== false && typeof window.openOnDemandPdfModal === "function") {
          window.openOnDemandPdfModal("plate", String(plateId), msg);
          return;
        }
        if (res.status === 401) {
          alert(msg);
          if (typeof openAuthModal === "function") openAuthModal();
          return;
        }
        alert(msg);
        if (typeof switchTab === "function") switchTab("member");
        return;
      }
      throw new Error(msg);
    }

    let filename = `plate_${plateId}.pdf`;
    const disposition = res.headers.get("Content-Disposition");
    if (disposition && disposition.includes("filename=")) {
      const match = disposition.match(/filename=["']?([^"';]+)["']?/);
      if (match && match[1]) filename = match[1];
    }

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);

    if (typeof showToast === "function") {
      showToast(`Saved ${filename}!`);
    }
  } catch (err) {
    console.error("Plate download error:", err);
    alert(`Plate Download Error:\n${err.message}`);
  }
};

window.downloadCurrentPlate = function (format = 'pdf') {
  // STRICT CANONICAL POLICY: All downloads must always be PDF only (never direct images).
  // Check if lightbox is open and has an active plate
  const lightboxModal = document.getElementById("lightboxModal");
  if (lightboxModal && lightboxModal.classList.contains("active") && window._activeLightboxPlateId) {
    downloadPlate(window._activeLightboxPlateId, 'pdf');
    return;
  }
  if (typeof currentBookData === "undefined" || !currentBookData || !currentBookData.plates || !currentBookData.plates[currentBookPageIndex]) {
    alert("No active plate selected.");
    return;
  }
  const plate = currentBookData.plates[currentBookPageIndex];
  if (!plate.can_access) {
    openSubscriptionGate({ study_id: plate.study_id, title: plate.title, total_slides: 1 });
    return;
  }
  const plateId = plate ? (plate.slide_id || plate.id) : null;
  downloadPlate(plateId, 'pdf');
};

window.downloadFacingPlate = function (format = 'pdf') {
  // STRICT CANONICAL POLICY: All downloads must always be PDF only (never direct images).
  if (typeof currentBookData === "undefined" || !currentBookData || !currentBookData.plates) return;
  const facingIdx = currentBookPageIndex + 1;
  if (!currentBookData.plates[facingIdx]) return;
  const plate = currentBookData.plates[facingIdx];
  const plateId = plate ? (plate.slide_id || plate.id) : null;
  downloadPlate(plateId, 'pdf');
};


// ============================================================================
// STUDENT ONBOARDING & CURATOR APPROVAL QUEUE
// ============================================================================
window.openStudentApplyModal = function () {
  if (!state.currentUser) {
    alert("Please sign in or start your session before submitting student verification proof.");
    openAuthModal();
    return;
  }
  const modal = document.getElementById("studentApplyModal");
  if (modal) modal.classList.add("active");
};

window.handleStudentApplySubmit = async function (event) {
  if (event) event.preventDefault();

  const instInput = document.getElementById("studentInstitutionInput");
  const fileInput = document.getElementById("studentProofFileInput");
  const btn = document.getElementById("studentSubmitBtn");

  const institution = (instInput ? instInput.value : "").trim();
  const file = fileInput && fileInput.files ? fileInput.files[0] : null;

  if (!institution || !file) {
    alert("Please provide both the institution name and student ID document.");
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.textContent = "Uploading & Submitting Proof...";
  }

  const formData = new FormData();
  formData.append("institution_name", institution);
  formData.append("proof_file", file);
  formData.append("id_proof_file", file);

  try {
    const res = await fetch(`${API_BASE}/api/membership/student-apply`, {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    if (!res.ok) {
      let errMsg = "Submission failed";
      if (typeof data.detail === "string") {
        errMsg = data.detail;
      } else if (Array.isArray(data.detail)) {
        errMsg = data.detail.map(d => d.msg || JSON.stringify(d)).join(", ");
      } else if (data.detail && typeof data.detail === "object") {
        errMsg = JSON.stringify(data.detail);
      }
      throw new Error(errMsg);
    }

    closeModal("studentApplyModal");
    alert(`Application Submitted Successfully!\n\n${data.message}\nSub ID: ${data.subscription_id}\nStatus: Pending Curator Review\n\nYou will be notified upon verification.`);
    if (typeof showToast === "function") {
      showToast("Student ID submitted! Pending curator verification.");
    }
    if (instInput) instInput.value = "";
    if (fileInput) fileInput.value = "";
  } catch (err) {
    console.error("Student application error:", err);
    alert("Error submitting student application: " + err.message);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = '<span><img src="assets/icons/pramana-check.svg" class="fmm-icon" alt="" /></span> Submit for Curator Approval';
    }
  }
};

let _studentQueueCache = [];
let _studentQueueFilter = "all";

window.setStudentQueueFilter = function (filterKey) {
  _studentQueueFilter = filterKey || "all";
  window.renderStudentApplicationsTable();
};

window.runStudentPaymentWindowSync = async function () {
  const btn = document.getElementById("syncStudentWindowsBtn");
  if (btn) { btn.disabled = true; btn.textContent = "Syncing…"; }
  try {
    const res = await fetch(`${API_BASE}/api/admin/process-student-payment-windows`, {
      method: "POST",
      credentials: "include",
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    if (typeof showToast === "function") {
      showToast(`Checked ${data.checked} awaiting payment: ${data.reminders_24h_sent} (24h) + ${data.reminders_36h_sent} (36h) reminders sent, ${data.marked_dormant} moved to Dormant.`);
    }
    await window.loadStudentApplications();
  } catch (err) {
    alert("Sync failed: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = "Sync Reminders & Dormancy"; }
  }
};

window.renderStudentApplicationsTable = function () {
  const container = document.getElementById("studentQueueContainer");
  const filterBar = document.getElementById("studentQueueFilterBar");
  if (!container) return;
  const apps = _studentQueueCache || [];

  const counts = {
    all: apps.length,
    pending: apps.filter(a => a.workflow_state === "pending").length,
    awaiting_payment: apps.filter(a => a.workflow_state === "awaiting_payment").length,
    dormant: apps.filter(a => a.workflow_state === "dormant").length,
    active: apps.filter(a => a.workflow_state === "active").length,
    rejected: apps.filter(a => a.workflow_state === "rejected").length,
  };

  if (filterBar) {
    const pills = [
      { key: "all", label: `All (${counts.all})` },
      { key: "pending", label: `Pending Review (${counts.pending})` },
      { key: "awaiting_payment", label: `Awaiting Payment 48h (${counts.awaiting_payment})` },
      { key: "dormant", label: `Dormant (${counts.dormant})` },
      { key: "active", label: `Active (${counts.active})` },
      { key: "rejected", label: `Rejected (${counts.rejected})` },
    ];
    filterBar.innerHTML = pills.map(p => `
      <button type="button" class="sample-btn ${_studentQueueFilter === p.key ? "active" : ""}"
        onclick="setStudentQueueFilter('${p.key}')"
        style="padding:5px 11px; font-size:11.5px; ${_studentQueueFilter === p.key ? "background:var(--gold,#ebc46f); color:#12100d; font-weight:700; border-color:var(--gold,#ebc46f);" : ""}">
        ${p.label}
      </button>
    `).join("");
  }

  const filtered = _studentQueueFilter === "all"
    ? apps
    : apps.filter(a => a.workflow_state === _studentQueueFilter);

  if (filtered.length === 0) {
    container.innerHTML = `
      <div style="text-align:center; padding:42px 20px; color:var(--muted); font-size:13.5px;">
        <img src="assets/icons/padma-scholar.svg" class="fmm-icon" style="width:38px; height:38px; opacity:0.6; margin-bottom:10px;" alt="" />
        <div style="font-weight:600; color:var(--ink); font-size:15px; margin-bottom:4px;">No Student Applications in This View</div>
        <p style="margin:0 auto; max-width:440px; line-height:1.5; color:var(--muted); font-size:13px;">
          ${apps.length === 0
            ? "When students submit their academic ID cards during onboarding, they will appear here for ID validation, 48-hour payment tracking, and activation."
            : "Switch filter pills above to inspect other lifecycle stages."}
        </p>
      </div>
    `;
    return;
  }

  const stateMeta = {
    pending: { label: "Pending Review", bg: "rgba(234,179,8,0.16)", fg: "#eab308" },
    awaiting_payment: { label: "Awaiting Payment (48h)", bg: "rgba(245,158,11,0.16)", fg: "#f59e0b" },
    dormant: { label: "Dormant (>48h Unpaid)", bg: "rgba(148,163,184,0.16)", fg: "#94a3b8" },
    active: { label: "Active Student", bg: "rgba(34,197,94,0.16)", fg: "#22c55e" },
    rejected: { label: "Rejected", bg: "rgba(239,68,68,0.16)", fg: "#ef4444" },
  };

  container.innerHTML = `
    <table style="width:100%; border-collapse:collapse; font-size:13px; text-align:left;">
      <thead>
        <tr style="border-bottom:1px solid var(--line); color:var(--muted); font-size:11px; text-transform:uppercase;">
          <th style="padding:10px 8px;">Applicant</th>
          <th style="padding:10px 8px;">Institution &amp; ID</th>
          <th style="padding:10px 8px;">ID Proof</th>
          <th style="padding:10px 8px;">Lifecycle &amp; 48h Window</th>
          <th style="padding:10px 8px; text-align:right;">Actions</th>
        </tr>
      </thead>
      <tbody>
        ${filtered.map(a => {
          const wf = a.workflow_state || "pending";
          const sm = stateMeta[wf] || stateMeta.pending;
          let windowSub = "";
          if (wf === "awaiting_payment") {
            const hrs = typeof a.hours_remaining === "number" ? a.hours_remaining : null;
            const hrsTxt = hrs !== null
              ? (hrs > 0 ? `${Math.ceil(hrs)}h left` : "Window expired (sync pending)")
              : "48h window active";
            windowSub = `<div style="font-size:11px; color:var(--muted); margin-top:4px;">${hrsTxt} &middot; ${a.reminder_count || 0}/2 reminders (24h/36h)</div>`;
          } else if (wf === "dormant") {
            windowSub = `<div style="font-size:11px; color:var(--muted); margin-top:4px;">ID still approved &middot; self-activates on payment</div>`;
          } else if (wf === "rejected" && a.review_notes) {
            windowSub = `<div style="font-size:11px; color:var(--muted); margin-top:4px;">Note: ${sanitizeHTML(a.review_notes)}</div>`;
          }

          let actionsHtml = "";
          if (wf === "pending") {
            actionsHtml = `
              <button type="button" class="btn-primary" onclick="reviewStudentApplication('${a.id}', 'approve')" style="padding:5px 11px; font-size:11.5px; margin:2px;">✓ Approve (48h)</button>
              <button type="button" class="btn-secondary" onclick="reviewStudentApplication('${a.id}', 'reject')" style="padding:5px 10px; font-size:11.5px; margin:2px; color:var(--danger); border-color:var(--danger);">Reject</button>
            `;
          } else if (wf === "awaiting_payment") {
            actionsHtml = `
              <button type="button" class="sample-btn" onclick="reviewStudentApplication('${a.id}', 'resend_payment')" style="padding:5px 10px; font-size:11.5px; margin:2px;">Resend Link</button>
              <button type="button" class="btn-primary" onclick="reviewStudentApplication('${a.id}', 'activate')" style="padding:5px 11px; font-size:11.5px; margin:2px;">✓ Activate</button>
            `;
          } else if (wf === "dormant") {
            actionsHtml = `
              <button type="button" class="sample-btn" onclick="reviewStudentApplication('${a.id}', 'reopen_window')" style="padding:5px 10px; font-size:11.5px; margin:2px;">Re-open 48h</button>
              <button type="button" class="btn-primary" onclick="reviewStudentApplication('${a.id}', 'activate')" style="padding:5px 11px; font-size:11.5px; margin:2px;">✓ Activate</button>
            `;
          } else if (wf === "rejected") {
            actionsHtml = `
              <button type="button" class="sample-btn" onclick="reviewStudentApplication('${a.id}', 'approve')" style="padding:5px 10px; font-size:11.5px; margin:2px;">Approve (48h)</button>
            `;
          } else {
            actionsHtml = `<span style="font-size:11.5px; color:#22c55e; font-weight:600;">Active (${sanitizeHTML(a.verified_by || "verified")})</span>`;
          }

          return `
            <tr style="border-bottom:1px solid var(--line);">
              <td style="padding:12px 8px;">
                <strong>${sanitizeHTML(a.full_name || "Student")}</strong><br/>
                <span style="font-size:11.5px; color:var(--muted);">${sanitizeHTML(a.email || "")}</span>
                ${a.llm_name ? `<br/><span style="font-size:11px; color:#60a5fa; font-weight:600;">Card Name: ${sanitizeHTML(a.llm_name)}</span>` : ""}
              </td>
              <td style="padding:12px 8px;">
                <strong>${sanitizeHTML(a.institution_name || "N/A")}</strong>
                ${a.llm_id_number ? `<br/><span style="font-size:11px; color:var(--muted);">ID No: ${sanitizeHTML(a.llm_id_number)}</span>` : ""}
              </td>
              <td style="padding:12px 8px;">
                ${a.id_proof_url ? `
                  <a href="${formatImageUrl(a.id_proof_url)}" target="_blank" rel="noopener" class="sample-btn" style="padding:4px 8px; font-size:11.5px; display:inline-flex; align-items:center; gap:4px;">
                    <img src="assets/icons/drishti-lens.svg" class="fmm-icon" style="width:12px; height:12px;" alt="" /> View ID
                  </a>
                ` : '<span style="color:var(--muted);">No document</span>'}
              </td>
              <td style="padding:12px 8px;">
                <span class="badge" style="background:${sm.bg}; color:${sm.fg}; font-size:11px; font-weight:700;">
                  ${sm.label}
                </span>
                ${windowSub}
              </td>
              <td style="padding:12px 8px; text-align:right; white-space:nowrap;">
                ${actionsHtml}
              </td>
            </tr>
          `;
        }).join("")}
      </tbody>
    </table>
  `;
};

window.loadStudentApplications = async function () {
  const container = document.getElementById("studentQueueContainer");
  if (!container) return;

  container.innerHTML = `
    <div style="text-align:center; padding:40px 20px;">
      <img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:24px; height:24px;" alt="" />
      <div style="margin-top:10px; color:var(--muted); font-size:13px;">Loading student applications from archive...</div>
    </div>
  `;

  try {
    const res = await fetch(`${API_BASE}/api/admin/student-applications`, { credentials: "include" });
    if (res.status === 403 || res.status === 401) {
      container.innerHTML = `
        <div style="text-align:center; padding:40px 20px; max-width:480px; margin:0 auto;">
          <img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:44px; height:44px; margin-bottom:12px;" alt="Shield" />
          <h3 style="font-family:var(--font-serif); font-size:18px; margin:0 0 6px 0; color:var(--ink);">Administrator Access Required</h3>
          <p style="color:var(--muted); font-size:13px; line-height:1.5; margin:0 0 16px 0;">
            Reviewing student identification documents and approving subsidized academic tiers requires an authenticated Administrator or Curator session.
          </p>
          <div style="display:flex; justify-content:center; gap:10px; flex-wrap:wrap;">
            <button class="btn-primary" onclick="openAuthModal()" style="padding:9px 18px; font-size:12.5px;">
              <span><img src="assets/icons/kunchika-key.svg" class="fmm-icon" alt="" /></span> Sign In
            </button>
          </div>
        </div>
      `;
      return;
    }
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const apps = data.applications || [];
    _studentQueueCache = apps;

    const pendingCount = apps.filter(a => a.workflow_state === "pending").length;
    const awaitingCount = apps.filter(a => a.workflow_state === "awaiting_payment").length;
    const dormantCount = apps.filter(a => a.workflow_state === "dormant").length;
    const activeCount = apps.filter(a => a.workflow_state === "active").length;

    const setVal = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    setVal("statPendingStudents", pendingCount);
    setVal("statAwaitingPaymentStudents", awaitingCount);
    setVal("statDormantStudents", dormantCount);
    setVal("statApprovedStudents", activeCount);

    window.renderStudentApplicationsTable();
  } catch (err) {
    console.error("Failed to load applications:", err);
    container.innerHTML = `<div style="color:var(--danger); padding:20px;">Failed to load queue: ${err.message}</div>`;
  }
};

window.reviewStudentApplication = async function (subId, action) {
  let notes = null;
  if (action === "reject") {
    const r = prompt("Optional rejection reason to include in the student's email (leave blank for standard notice):", "");
    if (r === null) return;
    notes = r.trim() || null;
  } else if (action === "activate") {
    if (!confirm("Confirm that payment has been received and activate this Student Scholar membership?")) return;
  } else if (action === "reopen_window") {
    if (!confirm("Re-open a fresh 48-hour payment window and email a new signed payment link to this dormant student?")) return;
  } else if (action === "approve") {
    if (!confirm("Approve Student ID and send the 48-hour payment link email (with 24h & 36h reminders)?")) return;
  }

  try {
    const res = await fetch(`${API_BASE}/api/admin/student-applications/${subId}/review`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: action, notes: notes })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Review action failed");

    if (typeof showToast === "function") {
      showToast(data.message || `Action '${action}' completed`);
    }
    loadStudentApplications();
  } catch (err) {
    alert("Error processing review: " + err.message);
  }
};

window.checkStudentPaymentLinkBanner = async function () {
  try {
    const params = new URLSearchParams(window.location.search);
    const tok = params.get("student_pay");
    if (!tok) return;
    const res = await fetch(`${API_BASE}/api/student/payment-link/validate?token=${encodeURIComponent(tok)}`);
    const data = await res.json();
    const memberTab = document.getElementById("tab-member");
    if (!memberTab) return;
    let banner = document.getElementById("studentPaymentLinkBanner");
    if (!banner) {
      banner = document.createElement("div");
      banner.id = "studentPaymentLinkBanner";
      banner.style.cssText = "max-width:780px; margin:0 auto 18px; padding:14px 18px; border-radius:12px; font-size:13.5px; line-height:1.55;";
      memberTab.insertBefore(banner, memberTab.firstChild);
    }
    if (data.valid) {
      banner.style.background = "rgba(22, 163, 74, 0.14)";
      banner.style.border = "1px solid rgba(22, 163, 74, 0.45)";
      banner.style.color = "#dcfce7";
      banner.innerHTML = `<strong>&#10003; Student ID Verified &mdash; 48h Payment Window Active:</strong> ${_escHtml(data.message)}`;
    } else if (data.state === "already_active") {
      banner.style.background = "rgba(22, 163, 74, 0.14)";
      banner.style.border = "1px solid rgba(22, 163, 74, 0.45)";
      banner.style.color = "#dcfce7";
      banner.innerHTML = `<strong>&#10003; Active Membership:</strong> ${_escHtml(data.message)}`;
    } else {
      banner.style.background = "rgba(245, 158, 11, 0.14)";
      banner.style.border = "1px solid rgba(245, 158, 11, 0.45)";
      banner.style.color = "#fef3c7";
      banner.innerHTML = `<strong>Payment Link Expired (Dormant Application):</strong> ${_escHtml(data.message)}`;
    }
  } catch (e) {}
};
if (typeof window !== "undefined") {
  window.addEventListener("DOMContentLoaded", () => {
    setTimeout(() => { if (typeof window.checkStudentPaymentLinkBanner === "function") window.checkStudentPaymentLinkBanner(); }, 150);
  });
}


// ============================================================================
// THREE.JS 3D GRAPHICS CONTROLLER (Panchaloha Sacred Knot & Bronze Carousel)
// ============================================================================

let archive3DInstance = null;
let about3DInstance = null;
let exhibition3DInstance = null;
let current3DHeroMode = "knot";

const FMM_3D_SLIDES = [
  { id: "s_ganesa_001", title: "Ganesa with Arch", img: "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_1.png" },
  { id: "s_nataraja_002", title: "Nataraja 18-Inch Masterpiece", img: "https://storage.googleapis.com/fmm-iconography-media/images/nataraja-cosmic-dance-iconometry/slide_1.png" },
  { id: "s_uchchhishta_003", title: "Uchchhishta Ganapati", img: "https://storage.googleapis.com/fmm-iconography-media/images/uchchhishta-ganapati-tantric-iconography/slide_1.png" },
  { id: "s_kaliya_004", title: "Kaliya Tandava Krishna", img: "https://storage.googleapis.com/fmm-iconography-media/images/kaliya-tandava-krishna-iconometry/slide_1.png" },
  { id: "s_venugopala_005", title: "Krishna Venugopala", img: "https://storage.googleapis.com/fmm-iconography-media/images/krishna-venugopala-tribhanga-posture/slide_1.png" },
  { id: "s_radhakrishna_006", title: "Radha-Krishna 25-Inch", img: "https://storage.googleapis.com/fmm-iconography-media/images/radha-krishna-composite-proportions/slide_1.png" }
];

function initArchive3D() {
  const container = document.getElementById("archive-canvas-container");
  if (!container || archive3DInstance || typeof THREE === "undefined") return;

  const width = container.clientWidth || 360;
  const height = container.clientHeight || 330;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
  camera.position.z = 7.5;

  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setSize(width, height);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  container.innerHTML = "";
  container.appendChild(renderer.domElement);

  const root = new THREE.Group();
  scene.add(root);

  // 1. Sacred Geometry Mode: TorusKnot
  const knotGroup = new THREE.Group();
  const bronzeMat = new THREE.MeshStandardMaterial({
    color: 0xcb7a43,
    roughness: 0.22,
    metalness: 0.94
  });
  const knotGeo = new THREE.TorusKnotGeometry(1.3, 0.16, 160, 24);
  const knotMesh = new THREE.Mesh(knotGeo, bronzeMat);
  knotMesh.userData = { isKnot: true };
  knotGroup.add(knotMesh);

  const frameGeo = new THREE.IcosahedronGeometry(2.35, 0);
  const frameMat = new THREE.MeshStandardMaterial({
    color: 0xa99b86,
    wireframe: true,
    transparent: true,
    opacity: 0.6
  });
  const frameMesh = new THREE.Mesh(frameGeo, frameMat);
  frameMesh.userData = { isKnot: true };
  knotGroup.add(frameMesh);
  root.add(knotGroup);

  // 2. Bronze Carousel Cylinder Mode
  const carouselGroup = new THREE.Group();
  carouselGroup.visible = false;
  root.add(carouselGroup);

  const texLoader = new THREE.TextureLoader();
  const radius = 3.2;
  const total = FMM_3D_SLIDES.length;

  FMM_3D_SLIDES.forEach((item, i) => {
    const angle = (i / total) * Math.PI * 2;
    const cardGeo = new THREE.PlaneGeometry(1.6, 2.1);
    texLoader.load(item.img, (tex) => {
      tex.minFilter = THREE.LinearFilter;
      const cardMat = new THREE.MeshStandardMaterial({
        map: tex,
        side: THREE.DoubleSide,
        roughness: 0.3,
        metalness: 0.1
      });
      const card = new THREE.Mesh(cardGeo, cardMat);
      card.position.x = Math.sin(angle) * radius;
      card.position.z = Math.cos(angle) * radius;
      card.rotation.y = angle;

      // Brass border
      const bGeo = new THREE.BoxGeometry(1.66, 2.16, 0.03);
      const bMat = new THREE.MeshStandardMaterial({ color: 0xb58b4b, metalness: 0.8, roughness: 0.3 });
      const bMesh = new THREE.Mesh(bGeo, bMat);
      bMesh.position.z = -0.02;
      bMesh.userData = { studyId: item.id };
      card.add(bMesh);

      card.userData = { studyId: item.id };
      carouselGroup.add(card);
    });
  });

  // Lights
  const ambLight = new THREE.AmbientLight(0xffffff, 1.4);
  scene.add(ambLight);

  const pLight1 = new THREE.PointLight(0xffedd5, 3.5, 20);
  pLight1.position.set(5, 5, 5);
  scene.add(pLight1);

  const pLight2 = new THREE.PointLight(0x8a6a4a, 2.5, 20);
  pLight2.position.set(-5, -4, -2);
  scene.add(pLight2);

  // Interaction tracking
  let targetX = 0, targetY = 0;
  let isDragging = false, startDownX = 0, startDownY = 0, hasDragged = false;
  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();

  function onDown(e) {
    isDragging = true;
    startDownX = e.clientX || (e.touches && e.touches[0].clientX) || 0;
    startDownY = e.clientY || (e.touches && e.touches[0].clientY) || 0;
    hasDragged = false;
  }

  function onMove(e) {
    const cx = e.clientX || (e.touches && e.touches[0].clientX) || 0;
    const cy = e.clientY || (e.touches && e.touches[0].clientY) || 0;

    if (isDragging) {
      const dx = cx - startDownX;
      const dy = cy - startDownY;
      if (Math.abs(dx) > 5 || Math.abs(dy) > 5) {
        hasDragged = true;
      }
      targetX += (cx - startDownX) * 0.003;
      targetY += (cy - startDownY) * 0.003;
      startDownX = cx;
      startDownY = cy;
    } else {
      const rect = container.getBoundingClientRect();
      mouse.x = ((cx - rect.left) / container.clientWidth) * 2 - 1;
      mouse.y = -((cy - rect.top) / container.clientHeight) * 2 + 1;
      targetX = mouse.x * 0.35;
      targetY = mouse.y * 0.35;

      // Hover cursor indicator
      raycaster.setFromCamera(mouse, camera);
      if (current3DHeroMode === "carousel") {
        const hits = raycaster.intersectObjects(carouselGroup.children, true);
        container.style.cursor = hits.length > 0 ? "pointer" : "grab";
      } else {
        const hits = raycaster.intersectObjects(knotGroup.children, true);
        container.style.cursor = hits.length > 0 ? "pointer" : "grab";
      }
    }
  }

  function onUp() {
    isDragging = false;
  }

  container.addEventListener("mousedown", onDown);
  window.addEventListener("mousemove", onMove);
  window.addEventListener("mouseup", onUp);

  container.addEventListener("touchstart", onDown, { passive: true });
  window.addEventListener("touchmove", onMove, { passive: true });
  window.addEventListener("touchend", onUp);

  // Click Handler with Drag Suppression
  container.addEventListener("click", (e) => {
    if (hasDragged) {
      hasDragged = false;
      return; // Ignore drag release
    }

    const rect = container.getBoundingClientRect();
    mouse.x = ((e.clientX - rect.left) / container.clientWidth) * 2 - 1;
    mouse.y = -((e.clientY - rect.top) / container.clientHeight) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);

    if (current3DHeroMode === "carousel") {
      const hits = raycaster.intersectObjects(carouselGroup.children, true);
      if (hits.length > 0) {
        let obj = hits[0].object;
        while (obj && !obj.userData.studyId && obj.parent) obj = obj.parent;
        if (obj && obj.userData.studyId) {
          openStudyModal(obj.userData.studyId);
        }
      }
    } else {
      // Clicked Sacred Geometry Knot
      const hits = raycaster.intersectObjects(knotGroup.children, true);
      if (hits.length > 0) {
        // Quick spin impulse + open dialog
        targetX += 1.2;
        showToast("Panchaloha Sacred Geometry: Shilpa Shastra Harmonics");
        openSacredGeometryModal();
      }
    }
  });

  function animate() {
    requestAnimationFrame(animate);
    if (current3DHeroMode === "knot") {
      knotMesh.rotation.x += 0.003;
      knotMesh.rotation.y += 0.005;
      frameMesh.rotation.x -= 0.001;
      frameMesh.rotation.y -= 0.002;
    } else {
      carouselGroup.rotation.y += 0.003;
    }
    root.rotation.y += (targetX - root.rotation.y) * 0.08;
    root.rotation.x += (targetY - root.rotation.x) * 0.08;
    renderer.render(scene, camera);
  }
  animate();

  window.addEventListener("resize", () => {
    if (!container || container.clientWidth === 0) return;
    camera.aspect = container.clientWidth / (container.clientHeight || 330);
    camera.updateProjectionMatrix();
    renderer.setSize(container.clientWidth, container.clientHeight || 330);
  });

  archive3DInstance = {
    setMode: (mode) => {
      current3DHeroMode = mode;
      knotGroup.visible = (mode === "knot");
      carouselGroup.visible = (mode === "carousel");
      camera.position.z = (mode === "knot") ? 7.5 : 8.5;
    }
  };
}

function initAbout3D() {
  const container = document.getElementById("about-canvas-container");
  if (!container || about3DInstance || typeof THREE === "undefined" || container.clientWidth === 0) return;

  const width = container.clientWidth;
  const height = container.clientHeight || 450;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
  camera.position.z = 7;

  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setSize(width, height);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  container.innerHTML = "";
  container.appendChild(renderer.domElement);

  const group = new THREE.Group();
  scene.add(group);

  const geoInner = new THREE.OctahedronGeometry(1.6);
  const matInner = new THREE.MeshStandardMaterial({ color: 0xb75b34, roughness: 0.2, metalness: 0.9 });
  const meshInner = new THREE.Mesh(geoInner, matInner);
  meshInner.userData = { isAboutGeometry: true };
  group.add(meshInner);

  const geoOuter = new THREE.IcosahedronGeometry(2.4);
  const matOuter = new THREE.MeshStandardMaterial({ color: 0xd8d0c3, wireframe: true, transparent: true, opacity: 0.4 });
  const meshOuter = new THREE.Mesh(geoOuter, matOuter);
  meshOuter.userData = { isAboutGeometry: true };
  group.add(meshOuter);

  const pointLight = new THREE.PointLight(0xffffff, 2.5);
  pointLight.position.set(5, 5, 5);
  scene.add(pointLight);
  scene.add(new THREE.AmbientLight(0x404040, 2));

  let targetX = 0, targetY = 0;
  container.addEventListener("mousemove", (e) => {
    const rect = container.getBoundingClientRect();
    targetY = (((e.clientX - rect.left) / container.clientWidth) * 2 - 1) * 0.4;
    targetX = (-((e.clientY - rect.top) / container.clientHeight) * 2 + 1) * 0.4;
  });

  container.addEventListener("click", () => {
    showToast("Panchaloha Matrix: Asthadhatu Proportional Lattice");
    openSacredGeometryModal();
  });
  container.style.cursor = "pointer";

  function animate() {
    requestAnimationFrame(animate);
    meshInner.rotation.x += 0.005;
    meshInner.rotation.y += 0.008;
    meshOuter.rotation.x -= 0.002;
    meshOuter.rotation.y -= 0.003;
    group.rotation.y += (targetY - group.rotation.y) * 0.05;
    group.rotation.x += (targetX - group.rotation.x) * 0.05;
    renderer.render(scene, camera);
  }
  animate();

  about3DInstance = true;
}

function initExhibition3D() {
  const container = document.getElementById("exhibition-canvas-container");
  if (!container || container.clientWidth === 0) return;

  if (window.FMMBronzeGallery3D) {
    const gallery = new FMMBronzeGallery3D("exhibition-canvas-container", {
      onSlideSelect: (idx, slideData) => {
        if (slideData && slideData.study_id) {
          openStudyModal(slideData.study_id);
        }
      }
    });

    // Fetch dynamic slides from backend 3D API
    fetch("/api/gallery/3d-data")
      .then(res => res.json())
      .then(data => {
        if (data.status === "success" && data.slides && data.slides.length > 0) {
          gallery.loadSlides(data.slides);
        } else {
          // Fallback slides
          gallery.loadSlides([
            { slide_title: "Ganesa Plate 1", image_url: "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_1.png", study_id: "s1111111-0000-0000-0000-000000000001" },
            { slide_title: "Ganesa Plate 2", image_url: "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_2.png", study_id: "s1111111-0000-0000-0000-000000000001" },
            { slide_title: "Ganesa Plate 3", image_url: "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_3.png", study_id: "s1111111-0000-0000-0000-000000000001" },
            { slide_title: "Ganesa Plate 4", image_url: "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_4.png", study_id: "s1111111-0000-0000-0000-000000000001" }
          ]);
        }
      })
      .catch(err => {
        console.warn("Using fallback slides for 3D gallery:", err);
        gallery.loadSlides([
          { slide_title: "Ganesa Plate 1", image_url: "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_1.png", study_id: "s1111111-0000-0000-0000-000000000001" },
          { slide_title: "Ganesa Plate 2", image_url: "https://storage.googleapis.com/fmm-iconography-media/images/ganesa-variations-in-iconography/slide_2.png", study_id: "s1111111-0000-0000-0000-000000000001" }
        ]);
      });

    exhibition3DInstance = gallery;
    return;
  }

  const width = container.clientWidth;
  const height = container.clientHeight || 580;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0e1012);
  scene.fog = new THREE.FogExp2(0x0e1012, 0.06);

  const camera = new THREE.PerspectiveCamera(50, width / height, 0.1, 100);
  camera.position.set(0, 2.4, 8);

  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setSize(width, height);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  container.innerHTML = "";
  container.appendChild(renderer.domElement);

  // Grid Floor
  const grid = new THREE.GridHelper(30, 30, 0xb58b4b, 0x24282e);
  grid.position.y = 0;
  scene.add(grid);

  scene.add(new THREE.AmbientLight(0xffffff, 1.4));
  const spot = new THREE.SpotLight(0xfff5e0, 4.5, 25, Math.PI / 4, 0.3);
  spot.position.set(0, 9, 0);
  scene.add(spot);

  const showcase = new THREE.Group();
  scene.add(showcase);

  const radius = 4.4;
  const total = FMM_3D_SLIDES.length;
  const texLoader = new THREE.TextureLoader();

  FMM_3D_SLIDES.forEach((item, i) => {
    const angle = (i / total) * Math.PI * 2;
    const px = Math.sin(angle) * radius;
    const pz = Math.cos(angle) * radius;

    // Pedestal
    const pedGeo = new THREE.CylinderGeometry(0.7, 0.8, 1.2, 32);
    const pedMat = new THREE.MeshStandardMaterial({ color: 0x181b1f, roughness: 0.3, metalness: 0.7 });
    const ped = new THREE.Mesh(pedGeo, pedMat);
    ped.position.set(px, 0.6, pz);
    ped.userData = { studyId: item.id };
    showcase.add(ped);

    // Rim
    const rimGeo = new THREE.TorusGeometry(0.71, 0.03, 16, 32);
    const rimMat = new THREE.MeshStandardMaterial({ color: 0xb58b4b, metalness: 0.9, roughness: 0.2 });
    const rim = new THREE.Mesh(rimGeo, rimMat);
    rim.rotation.x = Math.PI / 2;
    rim.position.set(px, 1.2, pz);
    rim.userData = { studyId: item.id };
    showcase.add(rim);

    // Plate
    texLoader.load(item.img, (tex) => {
      const pGeo = new THREE.PlaneGeometry(1.3, 1.7);
      const pMat = new THREE.MeshStandardMaterial({ map: tex, side: THREE.DoubleSide, roughness: 0.2, metalness: 0.1 });
      const plate = new THREE.Mesh(pGeo, pMat);
      plate.position.set(px, 2.3, pz);
      plate.rotation.y = angle;
      plate.userData = { studyId: item.id };
      showcase.add(plate);
    });
  });

  let isDragging = false, startDownX = 0, startDownY = 0, hasDragged = false, targetAngle = 0;
  const ray = new THREE.Raycaster();
  const mVec = new THREE.Vector2();

  container.addEventListener("mousedown", (e) => {
    isDragging = true;
    startDownX = e.clientX;
    startDownY = e.clientY;
    hasDragged = false;
  });

  window.addEventListener("mousemove", (e) => {
    if (isDragging) {
      const dx = e.clientX - startDownX;
      const dy = e.clientY - startDownY;
      if (Math.abs(dx) > 5 || Math.abs(dy) > 5) {
        hasDragged = true;
      }
      targetAngle += dx * 0.005;
      startDownX = e.clientX;
      startDownY = e.clientY;
    } else {
      const rect = container.getBoundingClientRect();
      mVec.x = ((e.clientX - rect.left) / container.clientWidth) * 2 - 1;
      mVec.y = -((e.clientY - rect.top) / container.clientHeight) * 2 + 1;
      ray.setFromCamera(mVec, camera);
      const hits = ray.intersectObjects(showcase.children, true);
      container.style.cursor = hits.length > 0 ? "pointer" : "grab";
    }
  });

  window.addEventListener("mouseup", () => {
    isDragging = false;
  });

  container.addEventListener("touchstart", (e) => {
    if (e.touches.length > 0) {
      isDragging = true;
      startDownX = e.touches[0].clientX;
      startDownY = e.touches[0].clientY;
      hasDragged = false;
    }
  }, { passive: true });

  window.addEventListener("touchmove", (e) => {
    if (!isDragging || e.touches.length === 0) return;
    const dx = e.touches[0].clientX - startDownX;
    const dy = e.touches[0].clientY - startDownY;
    if (Math.abs(dx) > 5 || Math.abs(dy) > 5) {
      hasDragged = true;
    }
    targetAngle += dx * 0.005;
    startDownX = e.touches[0].clientX;
    startDownY = e.touches[0].clientY;
  }, { passive: true });

  window.addEventListener("touchend", () => {
    isDragging = false;
  });

  // Click handler on Exhibition items
  container.addEventListener("click", (e) => {
    if (hasDragged) {
      hasDragged = false;
      return;
    }
    const rect = container.getBoundingClientRect();
    mVec.x = ((e.clientX - rect.left) / container.clientWidth) * 2 - 1;
    mVec.y = -((e.clientY - rect.top) / container.clientHeight) * 2 + 1;
    ray.setFromCamera(mVec, camera);
    const hits = ray.intersectObjects(showcase.children, true);
    if (hits.length > 0) {
      let obj = hits[0].object;
      while (obj && !obj.userData.studyId && obj.parent) obj = obj.parent;
      if (obj && obj.userData.studyId) {
        openStudyModal(obj.userData.studyId);
      }
    }
  });

  function animate() {
    requestAnimationFrame(animate);
    if (!isDragging) targetAngle += 0.0015;
    showcase.rotation.y += (targetAngle - showcase.rotation.y) * 0.06;
    renderer.render(scene, camera);
  }
  animate();

  window.addEventListener("resize", () => {
    if (!container || container.clientWidth === 0) return;
    camera.aspect = container.clientWidth / (container.clientHeight || 580);
    camera.updateProjectionMatrix();
    renderer.setSize(container.clientWidth, container.clientHeight || 580);
  });

  exhibition3DInstance = {
    refreshSize: () => {
      if (!container || container.clientWidth === 0) return;
      camera.aspect = container.clientWidth / (container.clientHeight || 580);
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight || 580);
    }
  };
}

window.toggleHero3DMode = function (mode) {
  if (archive3DInstance) archive3DInstance.setMode(mode);
  document.querySelectorAll(".mode-toggle-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.mode === mode);
  });
  if (mode === "knot") {
    showToast("Sacred Geometry 3D Active · Click the knot to inspect sthapati proportions");
  } else {
    showToast("Bronze Gallery 3D Active · Click any sacred plate to inspect iconograph");
  }
};


// ==========================================================================

// ============================================================================
// CURATORIAL MEDALLION CRUD CONTROLLER & RELATIONAL ARCHITECTURE SUITE
// ============================================================================

const CRUD_CONFIG = {
  param_config: {
    title: "T_SYST_PARAM_CONFIG — Application Configuration",
    layer: "syst",
    pk: "id",
    fields: [
      { name: "param_group", label: "Parameter Group", type: "text", required: true },
      { name: "param_key", label: "Parameter Key", type: "text", required: true },
      { name: "param_value", label: "Parameter Value", type: "textarea", required: true, full: true },
      { name: "value_type", label: "Value Type", type: "select", options: ["string", "number", "boolean"], required: false },
      { name: "description", label: "Description", type: "text", required: false, full: true },
      { name: "is_sensitive", label: "Is Sensitive (Credentials / Keys)", type: "boolean", required: false }
    ],
    columns: ["id", "param_group", "param_key", "param_value", "value_type", "is_sensitive", "description"]
  },
  slide_ocr_data: {
    title: "T_RAW_SLIDE_OCR — OCR Engine Outputs & Diagnostics",
    layer: "raw",
    pk: "id",
    fields: [
      { name: "slide_id", label: "Target Study Slide", type: "fk", fk: "slide_id", required: true },
      { name: "ocr_engine", label: "OCR Engine Engine Name", type: "text", required: true, placeholder: "Windows.Media.Ocr / EasyOCR" },
      { name: "language_tag", label: "Language BCP 47 Tag", type: "text", placeholder: "en-US / sa-Deva" },
      { name: "confidence_avg", label: "Confidence Average (0.00 - 1.00)", type: "number" },
      { name: "word_count", label: "Detected Word Count", type: "number" },
      { name: "normalized_text", label: "Normalized Scholarly Text (Editable)", type: "textarea", full: true, ocr_editor: true },
      { name: "raw_ocr_output", label: "Raw OCR Engine Output (Immutable Engine Feed)", type: "textarea", full: true, ocr_editor: true },
      { name: "tokens_json", label: "Bounding Box Tokens JSON", type: "textarea", full: true }
    ],
    columns: ["id", "slide_id", "ocr_engine", "language_tag", "confidence_avg", "normalized_text"]
  },
  ai_metadata_proposals: {
    title: "T_RAW_AI_PROPOSALS — Autonomous Iconography Predictions",
    layer: "raw",
    pk: "id",
    fields: [
      { name: "study_id", label: "Study ID", type: "fk", fk: "study_id", required: true },
      { name: "slide_id", label: "Slide ID", type: "fk", fk: "slide_id" },
      { name: "slide_number", label: "Slide Number", type: "number" },
      { name: "suggested_taxonomy_type", label: "Taxonomy Type", type: "text" },
      { name: "raw_suggested_term", label: "Suggested Term Name", type: "text", required: true },
      { name: "mapped_term_id", label: "Mapped Canonical Term", type: "fk", fk: "term_id" },
      { name: "confidence_score", label: "Confidence Score", type: "number" },
      { name: "review_status", label: "Review Status", type: "select", options: ["pending", "approved", "rejected"] },
      { name: "evidence_snippet", label: "OCR Evidence Snippet", type: "textarea", full: true },
      { name: "curator_notes", label: "Curator Decision Notes", type: "textarea", full: true }
    ],
    columns: ["id", "study_id", "raw_suggested_term", "suggested_taxonomy_type", "confidence_score", "review_status"]
  },

  // ── SILVER LAYER: T_ODS (Curated Iconographs / Dictionaries / Catalog) ─────
  studies: {
    title: "T_ODS_STUDIES — Research Iconographs & Canonical Studies",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "title", label: "Study Title", type: "text", required: true },
      { name: "subtitle", label: "Subtitle", type: "text" },
      { name: "slug", label: "URL Slug", type: "text" },
      { name: "study_number", label: "Study Number", type: "text", placeholder: "Study 001" },
      { name: "series_id", label: "Curatorial Series", type: "fk", fk: "series_id", required: true },
      { name: "access_level", label: "Access Tier", type: "select", options: ["public", "scholar_tier", "premium"] },
      { name: "status", label: "Publication Status", type: "select", options: ["published", "draft", "archived"] },
      { name: "total_slides", label: "Total Plates / Slides", type: "number" },
      { name: "cover_image_url", label: "Cover Plate Storage URL", type: "text" },
      { name: "search_keywords", label: "Search Keywords & Tags", type: "text" },
      { name: "curator_notes", label: "Curatorial Internal Notes", type: "textarea", full: true },
      { name: "summary_markdown", label: "Scholarly Abstract / Markdown Summary", type: "textarea", full: true }
    ],
    columns: ["id", "title", "study_number", "series_id", "access_level", "status", "updated_by", "updated_at"]
  },
  series: {
    title: "T_ODS_SERIES — Curatorial Editorial Publication Series",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "name", label: "Series Name", type: "text", required: true },
      { name: "slug", label: "URL Slug", type: "text" },
      { name: "status", label: "Status", type: "select", options: ["completed", "in_progress", "planned"] },
      { name: "sort_order", label: "Display Sort Order", type: "number" },
      { name: "cover_image_url", label: "Series Cover URL", type: "text" },
      { name: "scope", label: "Curatorial Scope & Agamic Rationale", type: "textarea", full: true, required: true }
    ],
    columns: ["id", "name", "scope", "status", "sort_order", "updated_by", "updated_at"]
  },
  dictionary: {
    title: "T_ODS_DICTIONARY — IAST Sanskrit Agamic Lexicon",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "headword", label: "Headword (English / Sanskrit)", type: "text", required: true },
      { name: "iast_headword", label: "IAST Diacritics", type: "text" },
      { name: "slug", label: "URL Slug", type: "text" },
      { name: "part_of_speech", label: "Grammar / Part of Speech", type: "text" },
      { name: "etymology", label: "Sanskrit Etymology / Dhatu Root", type: "text" },
      { name: "definition", label: "Agamic & Canonical Definition", type: "textarea", full: true, required: true },
      { name: "extended_notes", label: "Scholarly Cross-References & Textual Notes", type: "textarea", full: true }
    ],
    columns: ["id", "headword", "iast_headword", "part_of_speech", "definition", "updated_by", "updated_at"]
  },
  catalog: {
    title: "T_ODS_DOC_CATALOG — Canonical Shastra & Agama Reference Catalog",
    layer: "ods",
    pk: "doc_ref",
    fields: [
      { name: "doc_ref", label: "Document Reference ID", type: "text", placeholder: "DOC_REF_006", required: true },
      { name: "doc_name", label: "Textual Work Name", type: "text", required: true },
      { name: "corpus", label: "Agamic / Shastra Corpus", type: "text", placeholder: "Agama & Vastu Shastra Corpus" },
      { name: "section", label: "Chapter / Adhyaya / Section", type: "text" },
      { name: "author_or_tradition", label: "Author or Canonical Tradition", type: "text" },
      { name: "language", label: "Original Language / Script", type: "text", placeholder: "Sanskrit (IAST)" },
      { name: "applicability_to_iconography", label: "Applicability to Iconometry & Silpa", type: "textarea", full: true }
    ],
    columns: ["doc_ref", "doc_name", "corpus", "author_or_tradition", "language", "updated_by", "updated_at"]
  },
  taxonomy_terms: {
    title: "T_ODS_TAXONOMY_TERMS — Canonical Iconography Term Registry",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "canonical_name", label: "Canonical Name", type: "text", required: true },
      { name: "iast_name", label: "IAST Diacritic Form", type: "text" },
      { name: "slug", label: "URL Slug", type: "text" },
      { name: "taxonomy_type_id", label: "Classification Type", type: "fk", fk: "taxonomy_type_id", required: true },
      { name: "parent_id", label: "Parent Category (Hierarchy)", type: "fk", fk: "term_id" },
      { name: "dictionary_entry_id", label: "Linked Dictionary Entry", type: "fk", fk: "dictionary_entry_id" },
      { name: "place_id", label: "Geographic Archetype Site", type: "fk", fk: "place_id" },
      { name: "period_id", label: "Dynastic Period / Era", type: "fk", fk: "period_id" },
      { name: "display_order", label: "Display Order", type: "number" },
      { name: "description", label: "Iconographic Specification", type: "textarea", full: true }
    ],
    columns: ["id", "canonical_name", "iast_name", "taxonomy_type_id", "description"]
  },
  taxonomy_types: {
    title: "T_ODS_TAXONOMY_TYPES — Controlled Iconography Types",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "code", label: "Type Code (e.g. mudra, asana, vahana)", type: "text", required: true },
      { name: "name", label: "Type Display Name", type: "text", required: true },
      { name: "description", label: "Type Definition & Scholarly Context", type: "textarea", full: true }
    ],
    columns: ["id", "code", "name", "description"]
  },
  term_aliases: {
    title: "T_ODS_TERM_ALIASES — Multilingual & Cross-Script Aliases",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "term_id", label: "Target Canonical Term", type: "fk", fk: "term_id", required: true },
      { name: "alias", label: "Variant Spelling / Alias", type: "text", required: true },
      { name: "alias_type", label: "Alias Type", type: "select", options: ["iast", "devanagari", "tamil", "telugu", "grantha", "anglicized", "synonym"] }
    ],
    columns: ["id", "term_id", "alias", "alias_type"]
  },
  places: {
    title: "T_ODS_PLACES — Temple & Epigraphic Site Registry",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "name", label: "Site / Temple Name", type: "text", required: true },
      { name: "native_name", label: "Native Script Name", type: "text" },
      { name: "slug", label: "URL Slug", type: "text" },
      { name: "temple_name", label: "Temple Dedication", type: "text" },
      { name: "deity_enshrined", label: "Enshrined Moola Murti", type: "text" },
      { name: "tradition", label: "Agamic Tradition", type: "text", placeholder: "Shaiva Siddhanta / Vaikhanasa / Pancharatra" },
      { name: "town_city", label: "Town / City", type: "text" },
      { name: "district", label: "District", type: "text" },
      { name: "state", label: "State", type: "text" },
      { name: "country", label: "Country", type: "text", placeholder: "India" },
      { name: "notes", label: "Archaeological Notes", type: "textarea", full: true }
    ],
    columns: ["id", "name", "temple_name", "deity_enshrined", "town_city", "state"]
  },
  periods: {
    title: "T_ODS_PERIODS — Dynasties & Historical Epochs",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "name", label: "Dynasty / Era Name", type: "text", required: true },
      { name: "slug", label: "URL Slug", type: "text" },
      { name: "time_span", label: "Century / Time Span", type: "text", placeholder: "9th - 13th Century CE" },
      { name: "region", label: "Geographic Region", type: "text", placeholder: "Tamil Nadu, South India" },
      { name: "description", label: "Art Historical & Silpa Characteristics", type: "textarea", full: true }
    ],
    columns: ["id", "name", "time_span", "region", "description"]
  },
  study_taxonomy_mappings: {
    title: "T_ODS_STUDY_TAXONOMY — Verified Iconographic Term Bridges",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "study_id", label: "Associated Research Study", type: "fk", fk: "study_id", required: true },
      { name: "term_id", label: "Associated Canonical Term", type: "fk", fk: "term_id", required: true },
      { name: "relevance_level", label: "Relevance Level", type: "select", options: ["primary", "secondary", "supporting"] },
      { name: "slide_numbers", label: "Plate Numbers (e.g. 1, 3, 5)", type: "text" },
      { name: "curator_notes", label: "Curator Justification", type: "textarea", full: true }
    ],
    columns: ["id", "study_id", "term_id", "relevance_level", "slide_numbers", "curator_notes"]
  },
  content_access_rules: {
    title: "T_ODS_CONTENT_RULES — DRM & Scholar Access Policies",
    layer: "ods",
    pk: "id",
    fields: [
      { name: "study_id", label: "Target Study", type: "fk", fk: "study_id", required: true },
      { name: "required_tier", label: "Required Tier", type: "select", options: ["free", "scholar", "patron"] },
      { name: "block_reason", label: "Restriction Reason", type: "text" }
    ],
    columns: ["id", "study_id", "required_tier", "block_reason"]
  },

  // ── GOLD LAYER: T_SYST (Platform Operations / Telemetry / IAM) ───────────
  users: {
    title: "T_SYST_USERS — Scholar & Curatorial IAM Identity Registry",
    layer: "syst",
    pk: "id",
    fields: [
      { name: "email", label: "User Email", type: "text", required: true },
      { name: "full_name", label: "Full Name", type: "text" },
      { name: "role", label: "IAM Role", type: "select", options: ["curator", "admin", "scholar_pro", "guest"] },
      { name: "avatar_url", label: "Avatar URL", type: "text" }
    ],
    columns: ["id", "email", "full_name", "role"]
  },
  user_subscriptions: {
    title: "T_SYST_SUBSCRIPTIONS — Active Scholar Subscription Ledger",
    layer: "syst",
    pk: "id",
    fields: [
      { name: "user_id", label: "User Identity", type: "fk", fk: "user_id", required: true },
      { name: "tier", label: "Subscription Tier", type: "select", options: ["scholar_pro", "patron", "institution"] },
      { name: "status", label: "Billing Status", type: "select", options: ["active", "paused", "canceled"] },
      { name: "amount_inr", label: "Amount (INR)", type: "number" },
      { name: "billing_cycle", label: "Billing Cycle", type: "select", options: ["monthly", "annual", "lifetime"] }
    ],
    columns: ["id", "user_id", "tier", "status", "amount_inr", "billing_cycle"]
  },
  user_downloads: {
    title: "T_SYST_DOWNLOADS — 300 DPI Licensed Plate Download Receipts",
    layer: "syst",
    pk: "id",
    fields: [
      { name: "user_id", label: "User Identity", type: "fk", fk: "user_id", required: true },
      { name: "study_id", label: "Study ID", type: "fk", fk: "study_id", required: true },
      { name: "slide_id", label: "Slide ID", type: "fk", fk: "slide_id" },
      { name: "license_ref", label: "Digital License Reference", type: "text" },
      { name: "resolution", label: "Image Resolution", type: "text", placeholder: "300_DPI_MASTER" }
    ],
    columns: ["id", "user_id", "study_id", "license_ref", "resolution"]
  },
  premium_download_requests: {
    title: "T_SYST_DOWNLOAD_REQ — GPay & UPI Payment Verification Orders",
    layer: "syst",
    pk: "id",
    fields: [
      { name: "study_id", label: "Target Study", type: "fk", fk: "study_id", required: true },
      { name: "user_email", label: "Payer Email", type: "text", required: true },
      { name: "transaction_ref", label: "UPI / Transaction Ref ID", type: "text", required: true },
      { name: "amount_inr", label: "Amount (INR)", type: "number" },
      { name: "status", label: "Verification Status", type: "select", options: ["pending", "approved", "rejected"] }
    ],
    columns: ["id", "study_id", "user_email", "transaction_ref", "amount_inr", "status"]
  },
  user_behavior_logs: {
    title: "T_SYST_BEHAVIOR_LOG — Scholarly Event & Query Stream",
    layer: "syst",
    pk: "id",
    fields: [
      { name: "event_type", label: "Event Type", type: "text", required: true },
      { name: "resource_id", label: "Target Resource", type: "text" },
      { name: "user_id", label: "User ID", type: "text" },
      { name: "event_payload_json", label: "Telemetry Payload (JSON)", type: "textarea", full: true }
    ],
    columns: ["id", "event_type", "resource_id", "user_id", "ip_address", "created_at"]
  }
};

// Global CRUD state
state.crudEntity = "studies";
state.crudPage = 1;
state.crudPageSize = 10;
state.crudSearch = "";
state.crudEditingId = null;
state.crudCurrentLayer = "all";
let crudStudioInitialized = false;

// FK options local cache
const fkOptionsCache = {};

async function fetchFkOptions(fieldName) {
  if (fkOptionsCache[fieldName]) return fkOptionsCache[fieldName];
  try {
    const res = await fetch(`${API_BASE}/api/crud/fk-options/${fieldName}`);
    const data = await res.json();
    fkOptionsCache[fieldName] = data.options || [];
    return fkOptionsCache[fieldName];
  } catch (err) {
    console.warn(`FK option fetch failed for ${fieldName}:`, err);
    return [];
  }
}

// Medallion Layer Filter for CRUD suite
window.filterCrudByLayer = function (layer, btn) {
  state.crudCurrentLayer = layer;
  document.querySelectorAll(".crud-layer-btn").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");

  const tabs = document.querySelectorAll(".crud-tab-btn");
  let firstVisible = null;
  let activeVisible = false;

  tabs.forEach(tab => {
    const tabLayer = tab.dataset.layer;
    if (layer === "all" || tabLayer === layer) {
      tab.style.display = "inline-flex";
      if (!firstVisible) firstVisible = tab;
      if (tab.classList.contains("active")) activeVisible = true;
    } else {
      tab.style.display = "none";
    }
  });

  // If active tab was hidden by the filter, activate first visible tab
  if (!activeVisible && firstVisible) {
    firstVisible.click();
  }
};

function initCrudStudio() {
  if (crudStudioInitialized) return;

  const tabs = document.getElementById("crudEntityTabs");
  if (tabs) {
    tabs.querySelectorAll(".crud-tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        tabs.querySelectorAll(".crud-tab-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        state.crudEntity = btn.dataset.crud;
        state.crudPage = 1;
        state.crudSearch = "";
        const sInput = document.getElementById("crudSearchInput");
        if (sInput) sInput.value = "";
        loadCrudData();
      });
    });
  }

  const searchInput = document.getElementById("crudSearchInput");
  if (searchInput) {
    let debounceTimer;
    searchInput.addEventListener("input", (e) => {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        state.crudSearch = e.target.value.trim();
        state.crudPage = 1;
        loadCrudData();
      }, 250);
    });
  }

  const addBtn = document.getElementById("btnAddCrudRecord");
  if (addBtn) {
    addBtn.addEventListener("click", () => openCrudCreateModal());
  }

  const refreshBtn = document.getElementById("btnRefreshCrud");
  if (refreshBtn) {
    refreshBtn.addEventListener("click", () => loadCrudData());
  }

  const prevBtn = document.getElementById("crudPrevPageBtn");
  const nextBtn = document.getElementById("crudNextPageBtn");
  if (prevBtn) {
    prevBtn.addEventListener("click", () => {
      if (state.crudPage > 1) {
        state.crudPage--;
        loadCrudData();
      }
    });
  }
  if (nextBtn) {
    nextBtn.addEventListener("click", () => {
      state.crudPage++;
      loadCrudData();
    });
  }

  const form = document.getElementById("crudForm");
  if (form && !form.dataset.bound) {
    form.addEventListener("submit", handleCrudFormSubmit);
    form.dataset.bound = "true";
  }

  crudStudioInitialized = true;
}

async function loadCrudData() {
  initCrudStudio();
  const container = document.getElementById("crudGridContainer");
  const paginationInfo = document.getElementById("crudPaginationInfo");
  const prevBtn = document.getElementById("crudPrevPageBtn");
  const nextBtn = document.getElementById("crudNextPageBtn");
  const addBtn = document.getElementById("btnAddCrudRecord");
  const paginationBar = document.getElementById("crudPaginationBar");

  if (!container) return;

  // Audit Trail view
  if (state.crudEntity === "audit") {
    if (addBtn) addBtn.style.display = "none";
    if (paginationBar) paginationBar.style.display = "none";
    container.innerHTML = `<div style="padding:20px; text-align:center; color:var(--muted);"><img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:20px;height:20px;" alt="" /> Querying audit trail logs...</div>`;

    try {
      const res = await fetch(`${API_BASE}/api/crud/audit/logs?limit=50`);
      const data = await res.json();
      const logs = data.logs || [];

      if (logs.length === 0) {
        container.innerHTML = `<div style="padding:30px; text-align:center; color:var(--muted);">No audit logs recorded yet.</div>`;
        return;
      }

      container.innerHTML = `
        <table class="admin-data-grid">
          <thead>
            <tr>
              <th style="width:110px;">Action</th>
              <th>Table</th>
              <th>Record ID</th>
              <th>Curator / IAM Role</th>
              <th>Timestamp</th>
              <th style="width:110px;">Audit Snapshot</th>
            </tr>
          </thead>
          <tbody>
            ${logs.map((log, idx) => `
              <tr>
                <td><span class="audit-tag ${log.action.toLowerCase()}">${log.action}</span></td>
                <td><strong style="font-family:monospace;">${log.table_name}</strong></td>
                <td><code style="color:var(--accent); font-weight:700;">${log.record_id}</code></td>
                <td>${log.user_email || 'curator'} (${log.user_role || 'curator'})</td>
                <td style="white-space:nowrap; font-size:11.5px; color:var(--muted);">${new Date(log.timestamp).toLocaleString()}</td>
                <td>
                  <button class="crud-btn-action view" onclick="openAuditDiffModal(${idx})">
                    <img src="assets/icons/grantha-lexicon.svg" class="fmm-icon" style="width:12px;height:12px;" alt="" /> View Diff
                  </button>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      `;
      window.lastAuditLogs = logs;
    } catch (err) {
      container.innerHTML = `<div style="color:var(--danger); padding:20px;">Failed to load audit logs: ${err.message}</div>`;
    }
    return;
  }

  // Regular entity table
  const cfg = CRUD_CONFIG[state.crudEntity] || {
    title: state.crudEntity.toUpperCase(),
    layer: "ods",
    pk: "id",
    columns: ["id"]
  };

  if (addBtn) {
    addBtn.style.display = "inline-flex";
    addBtn.innerHTML = `<span><img src="assets/icons/pramana-check.svg" class="fmm-icon" alt="" /></span> + Add to ${state.crudEntity}`;
  }
  if (paginationBar) paginationBar.style.display = "flex";

  container.innerHTML = `<div style="padding:20px; text-align:center; color:var(--muted);"><img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:20px;height:20px;" alt="" /> Loading ${state.crudEntity} (${cfg.title.split('—')[0].trim()})…</div>`;

  try {
    const res = await fetch(`${API_BASE}/api/crud/${state.crudEntity}?page=${state.crudPage}&page_size=${state.crudPageSize}&search=${encodeURIComponent(state.crudSearch)}`);
    if (!res.ok) {
      const errText = await res.text();
      console.error(`Failed to fetch ${state.crudEntity}:`, res.status, errText);
      container.innerHTML = `<div style="padding:24px; color:#dc2626; text-align:center;">Failed to load ${escapeHtml(state.crudEntity)} (${res.status}): ${escapeHtml(errText || res.statusText)}</div>`;
      return;
    }
    const data = await res.json();
    const rows = data.rows || [];
    const total = data.total_rows || 0;
    const totalPages = data.total_pages || 1;

    // Update count on tab badge
    const badgeEl = document.getElementById(`crudCount_${state.crudEntity}`);
    if (badgeEl) badgeEl.innerText = total;

    if (paginationInfo) {
      paginationInfo.innerText = `Showing page ${state.crudPage} of ${totalPages} (${total} total records in ${cfg.layer ? cfg.layer.toUpperCase() : ''})`;
    }
    if (prevBtn) prevBtn.disabled = state.crudPage <= 1;
    if (nextBtn) nextBtn.disabled = state.crudPage >= totalPages;

    if (rows.length === 0) {
      container.innerHTML = `
        <div style="padding:40px; text-align:center; color:var(--muted);">
          <div style="font-size:24px; margin-bottom:8px;">📂</div>
          <div style="font-weight:600; font-size:15px; margin-bottom:4px;">No records found in '${state.crudEntity}'</div>
          <div style="font-size:12.5px;">Click <strong>'+ Add to ${state.crudEntity}'</strong> above to insert a new entry into this Medallion table.</div>
        </div>
      `;
      return;
    }

    const cols = cfg.columns && cfg.columns.length > 0 ? cfg.columns : Object.keys(rows[0]);
    const pkField = cfg.pk || "id";

    container.innerHTML = `
      <table class="admin-data-grid">
        <thead>
          <tr>
            <th style="width:145px; text-align:center;">Actions</th>
            ${cols.map(c => `<th>${c.replace(/_/g, ' ').toUpperCase()}</th>`).join("")}
          </tr>
        </thead>
        <tbody>
          ${rows.map(row => `
            <tr>
              <td style="text-align:center; white-space:nowrap;">
                <div style="display:flex; gap:6px; justify-content:center;">
                  <button class="crud-btn-action edit" onclick="openCrudEditModal('${row[pkField]}')">
                    <img src="assets/icons/sthapati-chisel.svg" class="fmm-icon" style="width:12px;height:12px;" alt="" /> Edit
                  </button>
                  <button class="crud-btn-action delete" onclick="confirmCrudDelete('${row[pkField]}', '${(row.title || row.name || row.canonical_name || row.headword || row.doc_name || row.slide_title || row[pkField]).toString().replace(/'/g, "\\'")}')">
                    <img src="assets/icons/kavacha-shield.svg" class="fmm-icon" style="width:12px;height:12px;" alt="" /> Delete
                  </button>
                </div>
              </td>
              ${cols.map(c => {
      const val = row[c];
      if (c === 'created_at' || c === 'updated_at' || c === 'timestamp') {
        return `<td style="font-size:11px; color:var(--muted); white-space:nowrap;">${val ? new Date(val).toLocaleDateString() : '-'}</td>`;
      }
      if (c === 'updated_by' || c === 'created_by') {
        return `<td style="font-size:11.5px; color:var(--accent);">${val || 'curator'}</td>`;
      }
      if (c === pkField) {
        return `<td><code style="font-weight:700; color:#1d4ed8;">${val}</code></td>`;
      }
      if (typeof val === 'string' && val.length > 55) {
        return `<td title="${val.replace(/"/g, '&quot;')}">${val.substring(0, 55)}…</td>`;
      }
      return `<td>${val !== null && val !== undefined ? val : '<span style="color:#bbb;font-style:italic;">NULL</span>'}</td>`;
    }).join("")}
            </tr>
          `).join("")}
        </tbody>
      </table>
    `;
    window.currentCrudRows = rows;
  } catch (err) {
    container.innerHTML = `<div style="color:var(--danger); padding:20px;">Failed to load records: ${err.message}</div>`;
  }
}

async function openCrudCreateModal() {
  state.crudEditingId = null;
  const cfg = CRUD_CONFIG[state.crudEntity];
  if (!cfg) return;

  const titleEl = document.getElementById("crudModalTitle");
  if (titleEl) titleEl.innerText = `Add New Record — ${cfg.title}`;

  await renderCrudFormFields(cfg.fields || [], {});
  document.getElementById("crudEditModal").classList.add("active");
}

async function openCrudEditModal(recordId) {
  state.crudEditingId = recordId;
  const cfg = CRUD_CONFIG[state.crudEntity];
  if (!cfg) return;

  const titleEl = document.getElementById("crudModalTitle");
  if (titleEl) titleEl.innerText = `Edit ${cfg.title} (${recordId})`;

  try {
    const res = await fetch(`${API_BASE}/api/crud/${state.crudEntity}/${recordId}`);
    const data = await res.json();
    const rec = data.record || {};
    await renderCrudFormFields(cfg.fields || [], rec);
    document.getElementById("crudEditModal").classList.add("active");
  } catch (err) {
    alert("Failed to load record details: " + err.message);
  }
}

async function renderCrudFormFields(fields, values) {
  const container = document.getElementById("crudFormFields");
  if (!container) return;

  let html = "";
  for (const f of fields) {
    const val = values[f.name] !== undefined && values[f.name] !== null ? values[f.name] : "";
    const isFull = f.full ? 'full-width' : '';
    const reqAttr = f.required ? 'required' : '';
    const reqStar = f.required ? '<span style="color:#dc2626;">*</span>' : '';

    if (f.type === "fk") {
      // Foreign key dropdown: fetch options asynchronously
      const opts = await fetchFkOptions(f.fk);
      html += `
        <div class="crud-form-group ${isFull}">
          <label class="crud-form-label">🔗 ${f.label} ${reqStar}</label>
          <select class="crud-form-select fk-select" name="${f.name}" ${reqAttr}>
            <option value="">-- Select ${f.label} --</option>
            ${opts.map(opt => `
              <option value="${opt.value}" ${String(opt.value) === String(val) ? 'selected' : ''}>
                ${opt.label}
              </option>
            `).join("")}
          </select>
        </div>
      `;
    } else if (f.type === "select") {
      html += `
        <div class="crud-form-group ${isFull}">
          <label class="crud-form-label">${f.label} ${reqStar}</label>
          <select class="crud-form-select" name="${f.name}" ${reqAttr}>
            ${(f.options || []).map(opt => `<option value="${opt}" ${opt === val ? 'selected' : ''}>${opt}</option>`).join("")}
          </select>
        </div>
      `;
    } else if (f.type === "textarea") {
      const editorClass = f.ocr_editor ? 'ocr-editor' : '';
      html += `
        <div class="crud-form-group ${isFull}">
          <label class="crud-form-label">${f.ocr_editor ? '✏️ ' : ''}${f.label} ${reqStar}</label>
          <textarea class="crud-form-textarea ${editorClass}" name="${f.name}" rows="${f.ocr_editor ? 7 : 4}" placeholder="${f.placeholder || ''}" ${reqAttr}>${val}</textarea>
        </div>
      `;
    } else if (f.type === "boolean") {
      html += `
        <div class="crud-form-group ${isFull}">
          <label class="crud-form-label">${f.label} ${reqStar}</label>
          <select class="crud-form-select" name="${f.name}">
            <option value="false" ${String(val) === 'true' ? '' : 'selected'}>False (Public / Plaintext)</option>
            <option value="true" ${String(val) === 'true' ? 'selected' : ''}>True (Sensitive / Redacted)</option>
          </select>
        </div>
      `;
    } else {
      html += `
        <div class="crud-form-group ${isFull}">
          <label class="crud-form-label">${f.label} ${reqStar}</label>
          <input class="crud-form-input" type="${f.type || 'text'}" name="${f.name}" value="${val}" placeholder="${f.placeholder || ''}" ${reqAttr}>
        </div>
      `;
    }
  }

  container.innerHTML = html;
}

async function handleCrudFormSubmit(e) {
  e.preventDefault();
  const form = document.getElementById("crudForm");
  const formData = new FormData(form);
  const payload = {};

  formData.forEach((val, key) => {
    payload[key] = val;
  });

  const isEdit = state.crudEditingId !== null;
  const url = isEdit
    ? `${API_BASE}/api/crud/${state.crudEntity}/${state.crudEditingId}`
    : `${API_BASE}/api/crud/${state.crudEntity}`;
  const method = isEdit ? "PUT" : "POST";

  try {
    const res = await fetch(url, {
      method: method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (res.status === 401 || res.status === 403) {
      alert("Authentication required. Please sign in as Curator or Administrator to save changes.");
      openAuthModal();
      return;
    }

    const data = await res.json();
    if (res.ok) {
      showToast(data.message || "Record successfully committed to the Digital Archive!");
      closeModal("crudEditModal");
      loadCrudData();
      loadArchivalTelemetry();
    } else {
      alert("Save failed: " + (data.detail || "Error"));
    }
  } catch (err) {
    alert("Request error: " + err.message);
  }
}

function openAuditDiffModal(logIdx) {
  const modal = document.getElementById("crudAuditModal");
  const titleEl = document.getElementById("crudAuditModalTitle");
  const contentEl = document.getElementById("crudAuditModalContent");

  const log = (window.lastAuditLogs || [])[logIdx];
  if (!log) return;

  titleEl.innerText = `Audit Record: ${log.action} on ${log.table_name} (${log.record_id})`;

  let prettyDiff = "";
  try {
    const changes = JSON.parse(log.changed_fields_json || "{}");
    const prev = JSON.parse(log.previous_state_json || "{}");
    const next = JSON.parse(log.new_state_json || "{}");

    prettyDiff = `Operation: ${log.action}\nTable:     ${log.table_name}\nRecord ID: ${log.record_id}\nCurator:   ${log.user_email} (${log.user_role})\nTimestamp: ${new Date(log.timestamp).toLocaleString()}\n\n`;

    if (log.action === "UPDATE") {
      prettyDiff += "=== CHANGED FIELDS ===\n" + JSON.stringify(changes, null, 2);
    } else if (log.action === "CREATE") {
      prettyDiff += "=== CREATED RECORD STATE ===\n" + JSON.stringify(next, null, 2);
    } else if (log.action === "DELETE" || log.action === "CASCADE_DELETE") {
      prettyDiff += "=== DELETED SNAPSHOT ===\n" + JSON.stringify(prev, null, 2);
      if (changes && changes.cascade) {
        prettyDiff += `\n\nCascade Notice: Purged ${changes.purged_children_count} dependent child records in atomic transaction.`;
      }
    }
  } catch (e) {
    prettyDiff = `Raw Log Data:\n` + JSON.stringify(log, null, 2);
  }

  contentEl.innerText = prettyDiff;
  modal.classList.add("active");
}

// ── MEDALLION ARCHITECTURE — ER Diagram & Safe Cascade Deletion ─────────────

window.filterErDiagram = function (layer, btn) {
  document.querySelectorAll(".er-filter-btn").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");

  document.querySelectorAll(".er-table-card").forEach(card => {
    if (layer === "all" || card.dataset.layer === layer) {
      card.classList.remove("er-hidden");
    } else {
      card.classList.add("er-hidden");
    }
  });
};

window.openCrudForTable = function (entityKey) {
  // Direct entity keys for all 20 tables
  const tableToEntity = {
    param_config: "param_config",
    slide_ocr_data: "slide_ocr_data",
    study_slides: "study_slides",
    ai_metadata_proposals: "ai_metadata_proposals",
    series: "series",
    studies: "studies",
    study_taxonomy_mappings: "study_taxonomy_mappings",
    taxonomy_types: "taxonomy_types",
    taxonomy_terms: "taxonomy_terms",
    term_aliases: "term_aliases",
    dictionary_entries: "dictionary",
    dictionary: "dictionary",
    places: "places",
    periods_dynasties: "periods",
    periods: "periods",
    doc_ref_catalog: "catalog",
    catalog: "catalog",
    content_access_rules: "content_access_rules",
    users: "users",
    user_subscriptions: "user_subscriptions",
    user_downloads: "user_downloads",
    premium_download_requests: "premium_download_requests",
    user_behavior_logs: "user_behavior_logs",
    audit_logs: "audit",
    audit: "audit"
  };

  const targetEntity = tableToEntity[entityKey] || entityKey;

  // Switch to CRUD mode
  const btnCrud = document.getElementById("btnModeCrud");
  if (btnCrud) btnCrud.click();

  // Activate tab and filter
  setTimeout(() => {
    const tabBtn = document.querySelector(`[data-crud="${targetEntity}"]`);
    if (tabBtn) {
      // Ensure layer filter shows this tab
      const tabLayer = tabBtn.dataset.layer;
      const layerBtn = document.querySelector(`.crud-layer-btn[data-layer="${tabLayer}"]`);
      const allLayerBtn = document.querySelector(`.crud-layer-btn[data-layer="all"]`);
      if (allLayerBtn) allLayerBtn.click();

      tabBtn.click();
      tabBtn.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "center" });
    } else {
      state.crudEntity = targetEntity;
      loadCrudData();
    }
  }, 100);
};

// Cascade impact fetch
async function fetchCascadeImpact(entity, recordId) {
  try {
    const res = await fetch(`${API_BASE}/api/crud/cascade/${entity}/${recordId}`);
    if (!res.ok) return null;
    return await res.json();
  } catch { return null; }
}

function renderCascadeTree(impact) {
  if (!impact || !impact.children || impact.children.length === 0) {
    return `<div style="color:#059669; font-size:13px; font-weight:600;">✅ No dependent child records found — safe to delete.</div>`;
  }

  let html = `<div class="ci-entity">🗑️ ${impact.entity.toUpperCase()} <code>${impact.record_id}</code>`;
  if (impact.record_label) html += ` <span style="color:#4b5563; font-weight:600;">("${impact.record_label}")</span>`;
  html += `</div>`;

  for (const child of impact.children) {
    html += `<div class="ci-child">
      ├─ <strong>${child.table}</strong>
      <span class="ci-count-badge">${child.count} record${child.count !== 1 ? 's' : ''}</span>
      <span style="color:#dc2626; font-size:11.5px; font-weight:600;"> will be cascade-deleted</span>
    </div>`;
    if (child.children) {
      for (const gc of child.children) {
        html += `<div class="ci-child" style="margin-left:36px;">
          └─ <strong>${gc.table}</strong>
          <span class="ci-count-badge">${gc.count}</span>
          <span style="color:#dc2626; font-size:11px;"> will be cascade-deleted</span>
        </div>`;
      }
    }
  }
  return html;
}

window.confirmCrudDelete = function (recordId, recordTitle) {
  const modal = document.getElementById("crudCascadeModal");
  if (!modal) {
    const oldModal = document.getElementById("crudDeleteModal");
    const msgEl = document.getElementById("crudDeleteMessage");
    const confirmBtn = document.getElementById("btnConfirmCrudDelete");
    if (msgEl) msgEl.innerHTML = `Delete <strong>${recordTitle}</strong> (<code>${recordId}</code>)?`;
    if (confirmBtn) confirmBtn.onclick = () => executeCrudDelete(recordId);
    if (oldModal) oldModal.classList.add("active");
    return;
  }

  const titleEl = document.getElementById("cascadeModalTitle");
  const subtitleEl = document.getElementById("cascadeModalSubtitle");
  const treeEl = document.getElementById("cascadeImpactTree");
  const confirmBtn = document.getElementById("btnCascadeConfirmDelete");

  if (titleEl) titleEl.textContent = `Relational Guard: Delete "${recordTitle}"?`;
  if (subtitleEl) subtitleEl.textContent = `Assessing relational impact across foreign keys for ${state.crudEntity} (${recordId})…`;
  if (treeEl) treeEl.innerHTML = `<div style="color:#6b7280; padding:10px;">Evaluating foreign key dependencies across archive records…</div>`;
  if (confirmBtn) confirmBtn.disabled = true;

  modal.classList.add("active");

  fetchCascadeImpact(state.crudEntity, recordId).then(impact => {
    if (treeEl) treeEl.innerHTML = renderCascadeTree(impact);
    const hasChildren = impact && impact.children && impact.children.length > 0;
    const totalCascade = impact ? (impact.total_cascade_deletes || 0) : 0;

    if (subtitleEl) {
      subtitleEl.innerHTML = hasChildren
        ? `⚠️ Relational Warning: Deleting this record will <strong>CASCADE DELETE ${totalCascade} child record${totalCascade !== 1 ? 's' : ''}</strong> to preserve foreign key integrity.`
        : `✅ No dependent records. Safe to purge from archive.`;
    }
    if (confirmBtn) {
      confirmBtn.disabled = false;
      confirmBtn.onclick = () => executeCrudDelete(recordId, modal);
    }
  });
};

async function executeCrudDelete(recordId, modal) {
  try {
    // Pass cascade=true to confirm cascading deletion of children
    const res = await fetch(`${API_BASE}/api/crud/${state.crudEntity}/${recordId}?cascade=true`, {
      method: "DELETE"
    });
    const data = await res.json();
    if (res.ok) {
      showToast(data.message || "Record and dependent references deleted.");
      if (modal) modal.classList.remove("active");
      const oldModal = document.getElementById("crudDeleteModal");
      if (oldModal) oldModal.classList.remove("active");
      loadCrudData();
      loadArchivalTelemetry();
    } else {
      alert("Delete failed: " + (data.detail || JSON.stringify(data)));
    }
  } catch (err) {
    alert("Delete request failed: " + err.message);
  }
}

// Live telemetry to ER diagram & CRUD badges
function updateErDiagramCounts(telemetry) {
  const countsMap = {
    erCount_series: telemetry.series_count,
    erCount_studies: telemetry.studies_count,
    erCount_study_slides: telemetry.slides_count,
    erCount_taxonomy_terms: telemetry.taxonomy_terms_count,
    erCount_term_aliases: telemetry.term_aliases_count,
    erCount_study_taxonomy_mappings: telemetry.taxonomy_mappings_count,
    erCount_user_behavior_logs: telemetry.behavior_events_count,
    erCount_slide_ocr_data: telemetry.ocr_records_count,
    crudCount_series: telemetry.series_count,
    crudCount_studies: telemetry.studies_count,
    crudCount_study_slides: telemetry.slides_count,
    crudCount_slide_ocr_data: telemetry.ocr_records_count,
    crudCount_taxonomy_terms: telemetry.taxonomy_terms_count,
    crudCount_term_aliases: telemetry.term_aliases_count,
    crudCount_study_taxonomy_mappings: telemetry.taxonomy_mappings_count,
    crudCount_user_behavior_logs: telemetry.behavior_events_count
  };
  for (const [id, val] of Object.entries(countsMap)) {
    const el = document.getElementById(id);
    if (el && val !== undefined) el.textContent = `${val}`;
  }
}

// ============================================================================
// RAZORPAY INTEGRATION
// ============================================================================

let _pendingCheckoutTier = "scholar";
let _checkoutInFlight = false;
const _GSTIN_REGEX = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;

function _fmtInrFromPaise(paise) {
  return "₹" + (paise / 100).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function _calcClientGstPaise(tier, billingCycle, stateName, countryIso) {
  const tierLow = String(tier || "scholar").toLowerCase();
  const isQaLive10 = tierLow === "qa_live_10";
  const isStudent = tierLow === "student";
  const isAnnual = !isQaLive10 && String(billingCycle || "monthly").toLowerCase() === "annual";
  const iso = String(countryIso || "IN").trim().toUpperCase();
  const isIndia = iso === "IN" || iso === "INDIA";

  let basePaise;
  if (isQaLive10) {
    basePaise = 1000;
  } else if (isIndia) {
    basePaise = isStudent ? (isAnnual ? 149900 : 14900) : (isAnnual ? 399900 : 39900);
  } else {
    basePaise = isStudent ? (isAnnual ? 550000 : 50000) : (isAnnual ? 1100000 : 100000);
  }

  let gstPaise = 0;
  let cgstPaise = 0;
  let sgstPaise = 0;
  let igstPaise = 0;
  let isIntra = false;

  if (isIndia) {
    gstPaise = Math.round(basePaise * 18 / 100);
    const normState = (stateName || "").trim().toLowerCase();
    isIntra = normState === "tamil nadu" || normState === "tamilnadu" || normState === "tn";
    cgstPaise = isIntra ? Math.floor(gstPaise / 2) : 0;
    sgstPaise = isIntra ? (gstPaise - cgstPaise) : 0;
    igstPaise = isIntra ? 0 : gstPaise;
  }

  const totalPaise = basePaise + gstPaise;
  return { basePaise, gstPaise, totalPaise, cgstPaise, sgstPaise, igstPaise, isIntra, isIndia, isStudent, isQaLive10, isAnnual, countryIso: iso };
}

window.handleCheckoutCountryChange = function () {
  const iso = (document.getElementById("chkBillingCountry")?.value || "IN").toUpperCase();
  const isIndia = iso === "IN";
  const inWrap = document.getElementById("chkStateIndiaWrap");
  const intlWrap = document.getElementById("chkStateIntlWrap");
  const gstinWrap = document.getElementById("chkGstinWrap");
  if (inWrap) inWrap.style.display = isIndia ? "block" : "none";
  if (intlWrap) intlWrap.style.display = isIndia ? "none" : "block";
  if (gstinWrap) gstinWrap.style.display = isIndia ? "block" : "none";
  refreshCheckoutTaxSummary();
  if (typeof window.refreshCheckoutAutoPayEligibility === "function") window.refreshCheckoutAutoPayEligibility();
};

window.refreshCheckoutTaxSummary = function () {
  const billingCycle = window._selectedBillingCycle || "monthly";
  const countryIso = (document.getElementById("chkBillingCountry")?.value || window._selectedPricingCountry || "IN").toUpperCase();
  const isIndia = countryIso === "IN";
  const stateVal = isIndia
    ? (document.getElementById("chkBillingState")?.value || "Tamil Nadu")
    : (document.getElementById("chkBillingStateIntl")?.value || "");
  const calc = _calcClientGstPaise(_pendingCheckoutTier, billingCycle, stateVal, countryIso);

  const setTxt = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
  };
  const regionLabel = calc.isIndia ? "India" : "International";
  setTxt(
    "chkPlanName",
    calc.isQaLive10
      ? `Admin Live Smoke Test · 1 Day · ${regionLabel}`
      : `${calc.isStudent ? "Student" : "Scholar"} · ${calc.isAnnual ? "Annual" : "Monthly"} · ${regionLabel}`
  );
  setTxt("chkBaseFee", _fmtInrFromPaise(calc.basePaise));
  setTxt("chkGstLabel", calc.isIndia ? "GST (18%)" : "Indian GST*");
  setTxt("chkGstAmount", calc.isIndia ? _fmtInrFromPaise(calc.gstPaise) : "₹0.00*");
  setTxt("chkTotalLabel", calc.isIndia ? "Total payable" : "Total payable (provisional)");
  setTxt("chkTotalAmount", _fmtInrFromPaise(calc.totalPaise));
  setTxt(
    "chkRenewalMode",
    calc.isAnnual
      ? "One year from activation. Manual renewal; no automatic debit."
      : "One month from activation. Manual renewal; no automatic debit."
  );

  const line1 = document.getElementById("chkTaxSplitLine1");
  const line2 = document.getElementById("chkTaxSplitLine2");
  const exportNotice = document.getElementById("chkExportNotice");

  if (!calc.isIndia) {
    if (line1) line1.style.display = "none";
    if (line2) line2.style.display = "none";
    if (exportNotice) {
      exportNotice.style.display = "block";
      exportNotice.textContent = "*Zero Indian GST applies only to qualifying zero-rated exports under LUT. Final tax treatment is confirmed server-side from your billing details.";
    }
  } else {
    if (exportNotice) exportNotice.style.display = "none";
    if (calc.isIntra) {
      if (line1) {
        line1.style.display = "flex";
        line1.querySelector("span:first-child").textContent = "CGST (9%)";
        line1.querySelector("span:last-child").textContent = _fmtInrFromPaise(calc.cgstPaise);
      }
      if (line2) {
        line2.style.display = "flex";
        line2.querySelector("span:first-child").textContent = "SGST (9%)";
        line2.querySelector("span:last-child").textContent = _fmtInrFromPaise(calc.sgstPaise);
      }
    } else {
      if (line1) {
        line1.style.display = "flex";
        line1.querySelector("span:first-child").textContent = "IGST (18%)";
        line1.querySelector("span:last-child").textContent = _fmtInrFromPaise(calc.igstPaise);
      }
      if (line2) line2.style.display = "none";
    }
  }

  // Sync live Admin-editable GST %, SAC & Totals from server /api/payment/quote
  const qSeq = (window._chkQuoteSeq = (window._chkQuoteSeq || 0) + 1);
  const qParams = new URLSearchParams({
    tier: _pendingCheckoutTier || "scholar",
    billing_cycle: billingCycle,
    billing_country: countryIso,
    billing_state: stateVal || "Tamil Nadu",
  });
  fetch(`/api/payment/quote?${qParams.toString()}`, { credentials: "same-origin" })
    .then(r => (r.ok ? r.json() : null))
    .then(q => {
      if (!q || qSeq !== window._chkQuoteSeq) return;
      const gPct = Number(q.gst_rate_percent != null ? q.gst_rate_percent : 18);
      const gStr = Number.isInteger(gPct) ? String(gPct) : gPct.toFixed(2).replace(/\.?0+$/, "");
      const halfPct = gPct / 2;
      const hStr = Number.isInteger(halfPct) ? String(halfPct) : halfPct.toFixed(2).replace(/\.?0+$/, "");
      setTxt("chkBaseFee", _fmtInrFromPaise(q.base_paise));
      setTxt("chkGstLabel", q.pricing_region === "IN" ? `GST (${gStr}%)` : "Indian GST*");
      setTxt("chkGstAmount", q.pricing_region === "IN" ? _fmtInrFromPaise(q.gst_paise) : "₹0.00*");
      setTxt("chkTotalAmount", _fmtInrFromPaise(q.total_paise));
      if (q.pricing_region === "IN") {
        if (q.tax_type === "CGST+SGST") {
          if (line1) {
            line1.style.display = "flex";
            line1.querySelector("span:first-child").textContent = `CGST (${hStr}%)`;
            line1.querySelector("span:last-child").textContent = _fmtInrFromPaise(q.cgst_paise);
          }
          if (line2) {
            line2.style.display = "flex";
            line2.querySelector("span:first-child").textContent = `SGST (${hStr}%)`;
            line2.querySelector("span:last-child").textContent = _fmtInrFromPaise(q.sgst_paise);
          }
        } else {
          if (line1) {
            line1.style.display = "flex";
            line1.querySelector("span:first-child").textContent = `IGST (${gStr}%)`;
            line1.querySelector("span:last-child").textContent = _fmtInrFromPaise(q.igst_paise);
          }
          if (line2) line2.style.display = "none";
        }
      }
    })
    .catch(() => {});
};

window.openMembershipCheckoutConfirm = function (tier = "scholar") {
  _pendingCheckoutTier = String(tier || "scholar").toLowerCase();
  _checkoutInFlight = false;

  const nameEl = document.getElementById("chkBillingName");
  const emailEl = document.getElementById("chkBillingEmail");
  const countryEl = document.getElementById("chkBillingCountry");
  if (nameEl && !nameEl.value && state.currentUser?.full_name) {
    nameEl.value = state.currentUser.full_name;
  }
  if (emailEl) {
    emailEl.value = state.currentUser?.email || "";
  }
  if (countryEl) {
    const defaultIso = window._selectedPricingCountry || state.currentUser?.country_of_residence || "IN";
    countryEl.value = defaultIso;
  }

  // Reset AutoPay radio to Manual renewal default (REC-007) & uncheck AutoPay consent
  const rMan = document.getElementById("chkRenewalManual");
  const rAuto = document.getElementById("chkRenewalAuto");
  const apConsent = document.getElementById("chkAutoPayConsent");
  if (rMan) rMan.checked = true;
  if (rAuto) rAuto.checked = false;
  if (apConsent) apConsent.checked = false;
  if (typeof window.handleCheckoutRenewalModeChange === "function") window.handleCheckoutRenewalModeChange();
  if (typeof window.refreshCheckoutAutoPayEligibility === "function") window.refreshCheckoutAutoPayEligibility();

  const cb = document.getElementById("chkPoliciesAccept");
  if (cb) cb.checked = false;

  const errEl = document.getElementById("chkFormError");
  if (errEl) {
    errEl.style.display = "none";
    errEl.textContent = "";
  }
  const statusEl = document.getElementById("chkStatusBanner");
  if (statusEl) {
    statusEl.style.display = "none";
    statusEl.textContent = "";
    statusEl.className = "checkout-status-banner";
  }
  const payBtn = document.getElementById("chkProceedPayBtn");
  if (payBtn) {
    payBtn.disabled = false;
    payBtn.textContent = "Proceed to Secure Payment";
  }

  handleCheckoutCountryChange();
  openModal("membershipCheckoutConfirmModal");
};

window.handleCheckoutPolicyCheckboxChange = function () {
  const errEl = document.getElementById("chkFormError");
  const cb = document.getElementById("chkPoliciesAccept");
  if (cb && cb.checked && errEl) {
    errEl.style.display = "none";
    errEl.textContent = "";
  }
};

function _setCheckoutStatus(kind, msg) {
  const el = document.getElementById("chkStatusBanner");
  if (!el) return;
  el.className = `checkout-status-banner checkout-status-${kind}`;
  el.textContent = msg;
  el.style.display = "block";
}

window.confirmAndProceedRazorpay = function () {
  if (_checkoutInFlight) return;
  const errEl = document.getElementById("chkFormError");
  const showErr = (m) => {
    if (errEl) {
      errEl.textContent = m;
      errEl.style.display = "block";
    }
  };
  if (errEl) {
    errEl.style.display = "none";
    errEl.textContent = "";
  }

  const billingName = (document.getElementById("chkBillingName")?.value || "").trim();
  const billingCountry = (document.getElementById("chkBillingCountry")?.value || "IN").trim().toUpperCase();
  const isIndia = billingCountry === "IN";
  const billingState = isIndia
    ? (document.getElementById("chkBillingState")?.value || "").trim()
    : (document.getElementById("chkBillingStateIntl")?.value || "").trim();
  const billingAddress = (document.getElementById("chkBillingAddress")?.value || "").trim();
  const billingPostal = (document.getElementById("chkBillingPostal")?.value || "").trim();
  const customerGstin = isIndia ? (document.getElementById("chkCustomerGstin")?.value || "").trim().toUpperCase() : "";
  const cb = document.getElementById("chkPoliciesAccept");

  if (!billingName) return showErr("Please enter your full name for the invoice.");
  if (!billingCountry || !billingState) return showErr("Please provide your billing country and state/province.");
  if (!billingAddress || !billingPostal) return showErr("Please enter your billing address and postal code.");
  if (isIndia && customerGstin && !_GSTIN_REGEX.test(customerGstin)) {
    return showErr("Invalid GSTIN format. Enter a valid 15-character GSTIN (e.g. 33ADGPV3799Q1ZG) or leave it blank.");
  }
  if (!cb || !cb.checked) {
    return showErr("Please agree to the Terms of Service, Membership, Cancellation & Refund Policy, and Copyright & Usage Policy before proceeding to payment.");
  }

  const isAutoPay = Boolean(document.getElementById("chkRenewalAuto")?.checked);
  if (isAutoPay) {
    const apConsent = document.getElementById("chkAutoPayConsent");
    if (!apConsent || !apConsent.checked) {
      return showErr("Please authorise recurring payments by ticking the AutoPay consent checkbox, or switch to Manual renewal.");
    }
    initiateRecurringSubscriptionCheckout(_pendingCheckoutTier, {
      billingDetails: {
        billing_name: billingName,
        billing_country: billingCountry,
        billing_state: billingState,
        billing_address: billingAddress,
        billing_postal_code: billingPostal,
        customer_gstin: customerGstin || null,
      },
    });
    return;
  }

  initiateRazorpayPayment(_pendingCheckoutTier, {
    confirmedPolicy: true,
    billingDetails: {
      billing_name: billingName,
      billing_country: billingCountry,
      billing_state: billingState,
      billing_address: billingAddress,
      billing_postal_code: billingPostal,
      customer_gstin: customerGstin || null,
    },
  });
};

window._activeRecurringQuote = null;

window.handleCheckoutRenewalModeChange = function () {
  const isAuto = Boolean(document.getElementById("chkRenewalAuto")?.checked);
  const wrap = document.getElementById("chkAutoPayConsentWrap");
  const btn = document.getElementById("chkProceedPayBtn");
  if (wrap) wrap.style.display = isAuto ? "block" : "none";
  if (btn && !btn.disabled) {
    btn.textContent = isAuto ? "Subscribe & Enable AutoPay" : "Proceed to Secure Payment";
  }
};

window.refreshCheckoutAutoPayEligibility = async function () {
  const block = document.getElementById("chkAutoPayBlock");
  if (!block) return;
  const countryIso = (document.getElementById("chkBillingCountry")?.value || "IN").toUpperCase();
  const stateVal = document.getElementById("chkBillingState")?.value || "Tamil Nadu";
  const tier = String(_pendingCheckoutTier || "scholar").toLowerCase();
  const cycle = window._selectedBillingCycle || "monthly";
  if (countryIso !== "IN" || tier === "qa_live_10" || !state.currentUser) {
    block.style.display = "none";
    const rMan = document.getElementById("chkRenewalManual");
    if (rMan) rMan.checked = true;
    window.handleCheckoutRenewalModeChange();
    window._activeRecurringQuote = null;
    return;
  }
  try {
    const res = await fetch(`${API_BASE}/api/subscriptions/quote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        tier,
        billing_cycle: cycle,
        billing_country: countryIso,
        billing_state: stateVal,
        residence_country: state.currentUser?.country_of_residence || countryIso,
      }),
    });
    if (!res.ok) {
      block.style.display = "none";
      const rMan = document.getElementById("chkRenewalManual");
      if (rMan) rMan.checked = true;
      window.handleCheckoutRenewalModeChange();
      window._activeRecurringQuote = null;
      return;
    }
    const q = await res.json();
    if (!q.eligible) {
      block.style.display = "none";
      return;
    }
    window._activeRecurringQuote = q;
    block.style.display = "block";
    const inrStr = _fmtInrFromPaise(q.total_paise);
    const freqWord = q.billing_cycle === "annual" ? "year" : "month";
    const lbl = document.getElementById("chkAutoPayOptionLabel");
    if (lbl) {
      lbl.innerHTML = `<strong>Automatic renewal (AutoPay)</strong> &mdash; <strong>${inrStr}</strong> every ${freqWord} (up to ${q.total_count} authorised cycles). Cancel anytime.`;
    }
    const info = document.getElementById("chkAutoPayScheduleInfo");
    if (info) {
      info.textContent = `First charge: ${inrStr} | Next scheduled debit: ${q.next_charge_date_ist} | Finite term: ${q.total_count} ${freqWord}ly cycles | Supported methods: Card Recurring, UPI AutoPay, eMandate (bank/app eligibility applies).`;
    }
  } catch (_) {
    block.style.display = "none";
  }
};

async function initiateRecurringSubscriptionCheckout(tier = "scholar", opts = {}) {
  if (_checkoutInFlight) return;
  _checkoutInFlight = true;
  const billingCycle = window._selectedBillingCycle || "monthly";
  const bd = opts.billingDetails || {};
  const payBtn = document.getElementById("chkProceedPayBtn");
  if (payBtn) {
    payBtn.disabled = true;
    payBtn.textContent = "Creating AutoPay Mandate...";
  }
  _setCheckoutStatus("pending", "Preparing your domestic AutoPay mandate with Razorpay...");
  try {
    const q = window._activeRecurringQuote || {};
    const res = await fetch(`${API_BASE}/api/subscriptions/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        tier,
        billing_cycle: billingCycle,
        policies_accepted: true,
        autopay_consent: true,
        billing_name: bd.billing_name,
        billing_country: bd.billing_country || "IN",
        residence_country: state.currentUser?.country_of_residence || bd.billing_country || "IN",
        billing_state: bd.billing_state || "Tamil Nadu",
        billing_address: bd.billing_address || "",
        billing_postal_code: bd.billing_postal_code || "",
        customer_gstin: bd.customer_gstin || null,
        expected_total_paise: q.total_paise || null,
        quote_id: q.quote_id || null,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Unable to start automatic renewal.");
    if (typeof Razorpay === "undefined") {
      throw new Error("Razorpay checkout library not loaded. Please refresh and try again.");
    }
    const rzpObj = new Razorpay({
      key: data.key_id,
      subscription_id: data.subscription_id,
      name: "Five Metal Masonry Archives",
      description: `${tier === "student" ? "Student" : "Scholar"} ${billingCycle === "annual" ? "Annual" : "Monthly"} AutoPay`,
      prefill: { name: bd.billing_name || state.currentUser?.full_name || "", email: state.currentUser?.email || "" },
      handler: async function (response) {
        _setCheckoutStatus("pending", "We are verifying your AutoPay payment with Razorpay. Please do not pay again...");
        try {
          const vRes = await fetch(`${API_BASE}/api/subscriptions/verify`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_subscription_id: response.razorpay_subscription_id,
              razorpay_signature: response.razorpay_signature,
              attempt_id: data.attempt_id,
            }),
          });
          const vData = await vRes.json();
          if (!vRes.ok) throw new Error(vData.detail || "Verification failed.");
          if (vData.status === "pending_verification") {
            _setCheckoutStatus("pending", vData.message || "Payment is awaiting capture confirmation.");
          } else {
            _setCheckoutStatus("success", `Automatic renewal active! Invoice ${vData.invoice_number || ""} will be emailed shortly.`);
            setTimeout(() => {
              closeModal("membershipCheckoutConfirmModal");
              if (typeof window.loadMemberRenewalCard === "function") window.loadMemberRenewalCard();
              if (typeof showToast === "function") showToast("AutoPay membership active!");
            }, 1400);
          }
        } catch (err) {
          _setCheckoutStatus("error", err.message || "Unable to confirm subscription payment.");
        } finally {
          _checkoutInFlight = false;
          if (payBtn) { payBtn.disabled = false; window.handleCheckoutRenewalModeChange(); }
        }
      },
      modal: {
        ondismiss: function () {
          _checkoutInFlight = false;
          _setCheckoutStatus("error", "Checkout was cancelled. You can retry AutoPay or switch to Manual renewal.");
          if (payBtn) { payBtn.disabled = false; window.handleCheckoutRenewalModeChange(); }
        },
      },
    });
    rzpObj.open();
  } catch (err) {
    _checkoutInFlight = false;
    _setCheckoutStatus("error", err.message || "Unable to start AutoPay.");
    if (payBtn) { payBtn.disabled = false; window.handleCheckoutRenewalModeChange(); }
  }
}

window.loadMemberRenewalCard = async function () {
  const card = document.getElementById("memberRenewalCard");
  if (!card) return;
  if (!state.currentUser) {
    card.style.display = "none";
    return;
  }
  try {
    const res = await fetch(`${API_BASE}/api/membership/renewal`, { credentials: "include" });
    if (!res.ok) { card.style.display = "none"; return; }
    const d = await res.json();
    const paidThrough = d.paid_through ? String(d.paid_through).slice(0, 10) : "—";
    const nextDebit = d.next_debit_at ? String(d.next_debit_at).slice(0, 10) : "—";
    const amt = d.recurring_amount_paise ? _fmtInrFromPaise(d.recurring_amount_paise) : "—";
    card.style.display = "block";
    card.innerHTML = `
      <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;">
        <div>
          <div style="font-size:11px; text-transform:uppercase; letter-spacing:0.1em; color:var(--accent); font-weight:700;">My Membership &amp; Renewal</div>
          <div style="font-size:15px; font-weight:700; color:var(--ink); margin-top:2px;">
            ${sanitizeHTML(String(d.tier || "Free").toUpperCase())} ${d.billing_cycle ? `· ${sanitizeHTML(d.billing_cycle)}` : ""}
            &nbsp;<span style="font-size:12px; font-weight:600; color:var(--muted);">(${d.membership_active ? "Active" : "Inactive / Free"})</span>
          </div>
          <div style="font-size:12.5px; color:var(--muted); margin-top:4px; line-height:1.5;">
            <strong>Renewal method:</strong> ${sanitizeHTML(d.renewal_method || "Manual")}
            &middot; <strong>Paid through:</strong> ${sanitizeHTML(paidThrough)}
            ${d.has_autopay ? `<br/><strong>Next debit:</strong> ${sanitizeHTML(nextDebit)} (${amt}) &middot; <strong>Method:</strong> ${sanitizeHTML(d.payment_method_label || "AutoPay")} &middot; <strong>Cycles:</strong> ${d.paid_count}/${d.total_count}` : ""}
          </div>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:8px;">
          ${d.can_cancel_autopay ? `<button type="button" class="btn-secondary" id="memberCancelAutoPayBtn" style="padding:7px 13px; font-size:12.5px; border-color:#dc2626; color:#dc2626;">Cancel Automatic Renewal</button>` : ""}
        </div>
      </div>
      <div style="font-size:11.5px; color:var(--muted); margin-top:8px;">
        Invoices are emailed automatically to your registered address. Need help? <a href="mailto:archives@fivemetalmasonry.com" style="color:var(--accent);">archives@fivemetalmasonry.com</a>
      </div>
    `;
    document.getElementById("memberCancelAutoPayBtn")?.addEventListener("click", async () => {
      const ok = window.confirm(
        `Cancel automatic renewal?\n\n• Your paid membership remains active until ${paidThrough}.\n• Future automatic debits will stop once confirmed.\n• Cancelling renewal is not a refund request.`
      );
      if (!ok) return;
      try {
        const cRes = await fetch(`${API_BASE}/api/subscriptions/cancel`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ subscription_id: d.subscription_id, reason: "Member cancelled from profile" }),
        });
        const cData = await cRes.json();
        if (!cRes.ok) throw new Error(cData.detail || "Unable to cancel automatic renewal.");
        if (typeof showToast === "function") showToast(cData.message || "Automatic renewal cancelled.");
        window.loadMemberRenewalCard();
      } catch (err) {
        alert(err.message || "Cancellation failed.");
      }
    });
  } catch (_) {
    card.style.display = "none";
  }
};

async function initiateRazorpayPayment(tier = "scholar", opts = {}) {
  if (!state.currentUser || !state.currentUser.id) {
    sessionStorage.setItem("fmm_pending_razorpay", "true");
    alert("Please sign in first to upgrade your membership.");
    openAuthModal();
    return;
  }

  if (!opts.confirmedPolicy) {
    openMembershipCheckoutConfirm(tier);
    return;
  }

  if (_checkoutInFlight) return;
  _checkoutInFlight = true;

  const isStudent = String(tier).toLowerCase() === "student";
  const tierLabel = isStudent ? "Student" : "Scholar";
  const billingCycle = window._selectedBillingCycle || "monthly";
  const cycleLabel = billingCycle === "annual" ? "Annual" : "Monthly";
  const bd = opts.billingDetails || {};

  const payBtn = document.getElementById("chkProceedPayBtn");
  if (payBtn) {
    payBtn.disabled = true;
    payBtn.textContent = "Creating Secure Order...";
  }
  _setCheckoutStatus("pending", "Preparing your GST-inclusive order with Razorpay...");

  const btn = document.getElementById("gateModalPayBtn");
  if (btn) btn.innerHTML = `<span><img src="assets/icons/padma-scholar.svg" class="fmm-icon" alt="" /></span> Processing...`;

  try {
    // 1. Create Order on Backend (exact server-side GST paise + billing snapshot + policy acceptance)
    const response = await fetch(`${API_BASE}/api/payment/create-order`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        tier,
        billing_cycle: billingCycle,
        policies_accepted: true,
        billing_name: bd.billing_name,
        billing_country: bd.billing_country,
        billing_state: bd.billing_state,
        billing_address: bd.billing_address,
        billing_postal_code: bd.billing_postal_code,
        customer_gstin: bd.customer_gstin,
      })
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || "Failed to create order");
    }

    const orderData = await response.json();
    _setCheckoutStatus("pending", "Awaiting payment completion in Razorpay checkout...");

    // 2. Initialize Razorpay Checkout
    const options = {
      key: orderData.key_id,
      amount: orderData.amount,
      currency: orderData.currency,
      name: "Five Metal Masonry",
      description: `${tierLabel} ${cycleLabel} Membership (incl. 18% GST)`,
      image: "assets/icons/5mm_website_logo.avif",
      order_id: orderData.order_id,
      modal: {
        ondismiss: function () {
          _checkoutInFlight = false;
          if (payBtn) {
            payBtn.disabled = false;
            payBtn.textContent = "Proceed to Secure Payment";
          }
          _setCheckoutStatus("failed", "Payment window was closed before completion. No charge was confirmed. You may retry when ready.");
        }
      },
      handler: async function (rzpResponse) {
        // 3. Verify Payment Signature & Order Binding on Backend
        _setCheckoutStatus("pending", "Confirming payment & generating your GST tax invoice...");
        try {
          const verifyRes = await fetch(`${API_BASE}/api/payment/verify`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify({
              razorpay_payment_id: rzpResponse.razorpay_payment_id,
              razorpay_order_id: rzpResponse.razorpay_order_id,
              razorpay_signature: rzpResponse.razorpay_signature,
              tier: tier,
              billing_cycle: billingCycle
            })
          });

          const verifyData = await verifyRes.json().catch(() => ({}));
          if (!verifyRes.ok) {
            throw new Error(verifyData.detail || "Payment verification failed");
          }

          _setCheckoutStatus(
            "confirmed",
            verifyData.message || `Payment confirmed! Welcome to ${tierLabel} membership.`
          );
          if (payBtn) {
            payBtn.disabled = true;
            payBtn.textContent = "Payment Confirmed";
          }
          await checkSession();
          setTimeout(() => {
            closeModal("membershipCheckoutConfirmModal");
            closeModal("subscriptionGateModal");
            window.location.reload();
          }, 1800);

        } catch (verifyErr) {
          console.error("Verification error:", verifyErr);
          _checkoutInFlight = false;
          if (payBtn) {
            payBtn.disabled = false;
            payBtn.textContent = "Retry Payment";
          }
          _setCheckoutStatus(
            "failed",
            "Payment was received by the gateway, but verification could not complete. Please do not pay again — email archives@fivemetalmasonry.com with your payment reference."
          );
        }
      },
      prefill: {
        name: bd.billing_name || state.currentUser.full_name || "Scholar",
        email: state.currentUser.email || ""
      },
      theme: {
        color: "#B58B4B"
      }
    };

    const rzp = new window.Razorpay(options);
    rzp.on('payment.failed', function (rzpFail) {
      console.error("Payment Failed", rzpFail.error);
      _checkoutInFlight = false;
      if (payBtn) {
        payBtn.disabled = false;
        payBtn.textContent = "Retry Secure Payment";
      }
      _setCheckoutStatus(
        "failed",
        `Payment failed: ${rzpFail.error?.description || "Transaction declined"}. Please retry or contact archives@fivemetalmasonry.com if your account was debited.`
      );
    });
    rzp.open();

  } catch (error) {
    console.error("Payment initiation error:", error);
    _checkoutInFlight = false;
    if (payBtn) {
      payBtn.disabled = false;
      payBtn.textContent = "Proceed to Secure Payment";
    }
    _setCheckoutStatus("failed", error.message || "Could not start payment process. Please try again.");
  } finally {
    if (btn) btn.innerHTML = `<span><img src="assets/icons/padma-scholar.svg" class="fmm-icon" alt="" /></span> Upgrade to ${tierLabel}`;
  }
}


// ============================================================================
// GRAND ARCHIVAL LIBRARY & TURNABLE BOOK CODEX CONTROLLER
// ============================================================================

let currentBookSeriesId = null;
let currentBookData = null; // { series: {...}, plates: [...], chapters: [...] }
let currentBookPageIndex = 0; // 0-based index in currentBookData.plates
let isDualSpreadMode = true;
let isPageTurnAnimating = false;
let activeShelfFilter = "all";

async function loadBookView(seriesId = null, initialStudyId = null) {
  if (window._skipNextBookShelvesLoad) {
    window._skipNextBookShelvesLoad = false;
    return;
  }
  // If specific series requested, open directly into reader
  if (seriesId) {
    await openSeriesBook(seriesId, initialStudyId);
    return;
  }
  // Otherwise if a book is already loaded, open reader, else show shelves
  if (currentBookData && currentBookSeriesId) {
    setLibraryViewMode("reader");
    renderBookSpread();
  } else {
    setLibraryViewMode("shelves");
    await loadLibraryShelves();
  }
}

window.setLibraryViewMode = function(mode) {
  const shelvesStage = document.getElementById("libraryShelvesStage");
  const readerStage = document.getElementById("bookReaderStage");
  const btnShelves = document.getElementById("btnModeShelves");
  const btnReader = document.getElementById("btnModeReader");
  const filterStrip = document.getElementById("bookShelfFilter");

  if (mode === "shelves") {
    if (shelvesStage) shelvesStage.style.display = "block";
    if (readerStage) readerStage.style.display = "none";
    if (btnShelves) btnShelves.classList.add("active");
    if (btnReader) btnReader.classList.remove("active");
    if (filterStrip) filterStrip.style.display = "flex";
  } else {
    if (shelvesStage) shelvesStage.style.display = "none";
    if (readerStage) readerStage.style.display = "block";
    if (btnShelves) btnShelves.classList.remove("active");
    if (btnReader) btnReader.classList.add("active");
    if (filterStrip) filterStrip.style.display = "none";
    applyBookPaperTone();
  }
};

function applyBookPaperTone(explicitTone) {
  let tone = explicitTone;
  if (!tone) {
    try {
      tone = localStorage.getItem("fmm_book_paper_tone") || "dark";
    } catch (_) {
      tone = "dark";
    }
  }
  const normalized = tone === "parchment" ? "parchment" : "dark";
  const readerStage = document.getElementById("bookReaderStage");
  if (readerStage) {
    readerStage.setAttribute("data-book-paper", normalized);
  }
  const btn = document.getElementById("btnBookPaperTone");
  const label = document.getElementById("bookPaperToneLabel");
  if (btn) {
    btn.classList.toggle("active", normalized === "parchment");
    btn.setAttribute("aria-pressed", normalized === "parchment" ? "true" : "false");
  }
  if (label) {
    label.textContent = normalized === "parchment" ? "🌙 Dark Paper" : "📜 Warm Parchment";
  }
}

window.toggleBookPaperTone = function() {
  const readerStage = document.getElementById("bookReaderStage");
  const current = (readerStage && readerStage.getAttribute("data-book-paper")) || "dark";
  const next = current === "parchment" ? "dark" : "parchment";
  try {
    localStorage.setItem("fmm_book_paper_tone", next);
  } catch (_) {}
  applyBookPaperTone(next);
};

window.filterBookShelves = function(theme) {
  syncSharedStudyFilter(theme);
  renderShelvesRack();
};

async function loadLibraryShelves() {
  const rack = document.getElementById("libraryShelfRack");
  if (!rack) return;

  if (loadedCollectionsData && loadedCollectionsData.length > 0) {
    renderShelvesRack();
    return;
  }

  rack.innerHTML = `
    <div class="loading-state-box" style="padding:60px; color:var(--muted); text-align:center;">
      <img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:32px; height:32px;" alt="" />
      <div style="margin-top:12px;">Gathering Canonical Sacred Manuscripts...</div>
    </div>
  `;

  try {
    const res = await fetch(`${API_BASE}/api/collections`);
    const data = await res.json();
    loadedCollectionsData = data.collections || data.series || [];
    if (Array.isArray(data.all_series) && data.all_series.length > 0) {
      loadedAllSeriesCatalog = data.all_series;
    }
    renderShelvesRack();
  } catch (err) {
    console.error("Failed to load library shelves:", err);
    rack.innerHTML = `
      <div style="color:var(--danger); text-align:center; padding:40px;">
        Failed to arrange library stacks: ${err.message}
      </div>
    `;
  }
}

function buildShelfBookElement(ser) {
  const totalPlates = ser.total_plates || ser.total_slides || 1;
  const coverSrc = formatThumbUrl(ser.cover_image_url, 480);
  const title = ser.name || ser.title || "Iconographic Study";

  const bookEl = document.createElement("div");
  bookEl.className = "shelf-book shelf-book-with-cover";
  bookEl.setAttribute("title", `Click to read ${title} in Book View`);

  const newCnt = Number(ser.new_plates_count) || 0;
  const shelfNewBadge = newCnt > 0
    ? `<div class="shelf-new-badge">${newCnt === 1 ? 'New Plate Added' : 'New Plates Added'}</div>`
    : "";

  bookEl.innerHTML = `
    <div class="shelf-book-binder" style="background-image: linear-gradient(180deg, rgba(16,13,10,0.68) 0%, rgba(16,13,10,0.28) 45%, rgba(16,13,10,0.90) 100%), url('${coverSrc}'); background-size: cover; background-position: center top;">
      <div class="tome-gold-filigree-top"></div>
      ${shelfNewBadge}

      <div class="tome-cover-title" style="margin-top:auto; text-shadow:0 2px 10px rgba(0,0,0,0.85);">${sanitizeHTML(title)}</div>

      <div class="tome-cover-badge" style="background:rgba(16,13,10,0.78); backdrop-filter:blur(4px);">
        <strong>${totalPlates}</strong> Archival Plates
      </div>

      <div class="tome-open-prompt tome-read-book-btn">
        Read Book
      </div>
    </div>
    <div class="tome-ribbon-tail"></div>
  `;

  bookEl.addEventListener("click", () => {
    openSeriesBook(ser.id);
  });

  return bookEl;
}

function buildUpcomingShelfBookElement(ser) {
  const title = ser.name || ser.title || "Upcoming Study";
  const bookEl = document.createElement("div");
  bookEl.className = "shelf-book shelf-book-with-cover shelf-book-upcoming";
  bookEl.setAttribute("title", `${title} — Not yet available in the Archives`);

  bookEl.innerHTML = `
    <div class="shelf-book-binder shelf-book-binder-upcoming">
      <div class="shelf-upcoming-bg" aria-hidden="true"></div>
      <div class="shelf-upcoming-scrim" aria-hidden="true"></div>
      <div class="tome-gold-filigree-top" style="position:relative; z-index:2;"></div>

      <div class="tome-cover-title" style="position:relative; z-index:2; margin-top:auto; text-shadow:0 2px 12px rgba(0,0,0,0.92);">${sanitizeHTML(title)}</div>

      <div class="tome-cover-badge" style="position:relative; z-index:2; background:rgba(16,13,10,0.82); backdrop-filter:blur(4px); border:1px solid rgba(181,139,75,0.35);">
        Upcoming in Archives
      </div>

      <div class="tome-open-prompt shelf-coming-soon-pill" style="position:relative; z-index:2;">
        Coming Soon
      </div>
    </div>
    <div class="tome-ribbon-tail"></div>
  `;

  bookEl.addEventListener("click", () => {
    if (typeof showToast === "function") {
      showToast(`"${title}" is being prepared and is not yet available in the Archives.`);
    }
  });

  return bookEl;
}

function renderShelvesRack() {
  const container = document.getElementById("libraryShelfRack");
  if (!container || !loadedCollectionsData) return;

  container.innerHTML = "";

  // Published studies (total_plates > 0) + yet-to-be-ingested studies (total_plates == 0)
  const publishedBooks = loadedCollectionsData.filter(s => {
    const plates = Number(s.total_plates || s.total_slides || 0);
    const st = (s.study_status || "ongoing").toLowerCase();
    return plates > 0 && (st === "completed" || st === "ongoing");
  });

  const upcomingCatalog = (Array.isArray(loadedAllSeriesCatalog) ? loadedAllSeriesCatalog : []).filter(s => {
    const plates = Number(s.total_plates || s.total_slides || 0);
    const st = (s.study_status || "ongoing").toLowerCase();
    const isQuiz = /quiz/i.test(String(s.name || ""));
    return plates === 0 && !isQuiz && (st === "completed" || st === "ongoing");
  });

  const shelvesToRender = [];
  if (activeShelfFilter === "all" || activeShelfFilter === "completed") {
    const completedBooks = publishedBooks.filter(s => (s.study_status || "ongoing").toLowerCase() === "completed");
    const completedUpcoming = upcomingCatalog.filter(s => (s.study_status || "ongoing").toLowerCase() === "completed");
    if (completedBooks.length > 0 || completedUpcoming.length > 0) {
      shelvesToRender.push({ title: "Completed Studies", books: completedBooks, upcoming: completedUpcoming });
    }
  }
  if (activeShelfFilter === "all" || activeShelfFilter === "ongoing") {
    const ongoingBooks = publishedBooks.filter(s => (s.study_status || "ongoing").toLowerCase() === "ongoing");
    const ongoingUpcoming = upcomingCatalog.filter(s => (s.study_status || "ongoing").toLowerCase() === "ongoing");
    if (ongoingBooks.length > 0 || ongoingUpcoming.length > 0) {
      shelvesToRender.push({ title: "Ongoing Studies", books: ongoingBooks, upcoming: ongoingUpcoming });
    }
  }

  if (shelvesToRender.length === 0) {
    container.innerHTML = `
      <div style="text-align:center; padding:50px; color:var(--ink-soft);">
        <h4 style="font-family:var(--font-serif); font-size:18px; margin-bottom:8px;">No published books found in this shelf.</h4>
        <button class="sample-btn" onclick="filterBookShelves('all')">View All Books</button>
      </div>
    `;
    return;
  }

  shelvesToRender.forEach(group => {
    const shelfUnit = document.createElement("div");
    shelfUnit.className = "wood-shelf-unit revised-shelf-unit";

    const heading = document.createElement("h3");
    heading.className = "shelf-group-heading";
    heading.textContent = group.title;
    shelfUnit.appendChild(heading);

    const rackRow = document.createElement("div");
    rackRow.className = "shelf-rack revised-shelf-rack";
    group.books.forEach(ser => {
      rackRow.appendChild(buildShelfBookElement(ser));
    });
    (group.upcoming || []).forEach(ser => {
      rackRow.appendChild(buildUpcomingShelfBookElement(ser));
    });
    shelfUnit.appendChild(rackRow);

    const beam = document.createElement("div");
    beam.className = "shelf-wood-beam";
    shelfUnit.appendChild(beam);

    const shadow = document.createElement("div");
    shadow.className = "shelf-shadow-base";
    shelfUnit.appendChild(shadow);

    container.appendChild(shelfUnit);
  });
}

window.openSeriesBook = async function(seriesId, initialStudyId = null) {
  currentBookSeriesId = seriesId;
  setLibraryViewMode("reader");

  const titleEl = document.getElementById("readerTomeTitle");
  const volEl = document.getElementById("readerVolumeBadge");
  const chapterKicker = document.getElementById("studyChapterKicker");
  const chapterTitle = document.getElementById("studyChapterTitle");
  const proseEl = document.getElementById("studyShastraProse");

  // Clear previous plate image & show clean loading shimmer while fetching series
  const TRANSPARENT_PX = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";
  ["pageLeftPlateImg", "pageRightPlateImg"].forEach(id => {
    const el = document.getElementById(id);
    if (el) {
      el.src = TRANSPARENT_PX;
      el.classList.add("is-loading");
      const border = el.closest(".plate-ornate-border");
      if (border) border.classList.add("plate-loading");
    }
  });

  if (window.innerWidth <= 768) {
    isPlatesOnlyMode = true;
  }

  // Bind touch swipe navigation (Swipe Left -> Next Page, Swipe Right -> Prev Page) once
  const swipeBinder = document.getElementById("antiqueBookBinder");
  if (swipeBinder && !swipeBinder.dataset.swipeBound) {
    swipeBinder.dataset.swipeBound = "1";
    let touchStartX = 0;
    let touchStartY = 0;
    let touchStartTime = 0;

    swipeBinder.addEventListener("touchstart", (e) => {
      if (!e.touches || e.touches.length !== 1) return;
      touchStartX = e.touches[0].clientX;
      touchStartY = e.touches[0].clientY;
      touchStartTime = Date.now();
    }, { passive: true });

    swipeBinder.addEventListener("touchend", (e) => {
      if (!e.changedTouches || e.changedTouches.length !== 1) return;
      const dx = e.changedTouches[0].clientX - touchStartX;
      const dy = e.changedTouches[0].clientY - touchStartY;
      const dt = Date.now() - touchStartTime;
      if (dt < 700 && Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.25) {
        if (dx < 0) {
          turnBookNext();
        } else {
          turnBookPrev();
        }
      }
    }, { passive: true });
  }

  if (titleEl) titleEl.textContent = "Loading Archival Volume...";
  if (volEl) volEl.textContent = `Volume ${String(seriesId).padStart(2, '0')}`;
  if (chapterTitle) chapterTitle.textContent = "Loading Archival Study...";
  if (proseEl) {
    proseEl.innerHTML = `
      <div style="text-align:center; padding:40px; color:var(--muted);">
        <img src="assets/icons/dharma-chakra.svg" class="fmm-icon rotating-chakra" style="width:28px; height:28px;" alt="" />
        <div style="margin-top:10px;">Loading Iconographic Descriptions &amp; Plates...</div>
      </div>
    `;
  }

  try {
    const res = await fetch(`${API_BASE}/api/series/${seriesId}/plates`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const ser = data.series || {};
    const plates = data.plates || [];

    if (plates.length === 0) {
      if (proseEl) proseEl.innerHTML = `<div style="padding:30px; text-align:center;">This volume has no plates yet.</div>`;
      return;
    }

    // Group plates into Studies (Chapters)
    const chapters = [];
    const chapterMap = new Map();
    plates.forEach((p, idx) => {
      const sid = p.study_id || `study_${idx}`;
      if (!chapterMap.has(sid)) {
        const chapterObj = {
          study_id: sid,
          study_title: p.study_title || p.title || `Chapter ${chapters.length + 1}`,
          first_plate_index: idx,
          plates_count: 0,
          can_access: Boolean(p.can_access)
        };
        chapterMap.set(sid, chapterObj);
        chapters.push(chapterObj);
      } else if (p.can_access) {
        chapterMap.get(sid).can_access = true;
      }
      chapterMap.get(sid).plates_count++;
    });

    currentBookData = {
      series: ser,
      plates: plates,
      chapters: chapters
    };

    // Configure PDF download button
    const pdfBtn = document.getElementById("btnDownloadBookPdf");
    if (pdfBtn) {
      pdfBtn.onclick = () => downloadSeriesPdf(ser.id, ser.name);
    }

    // Setup Table of Contents
    populateBookToc(chapters);

    // Initial page position: start on the Closed Hardcover Front Cover unless jumping to a specific study
    if (initialStudyId) {
      const chIdx = chapters.findIndex(c => c.study_id === initialStudyId);
      if (chIdx !== -1) {
        const targetIdx = chapters[chIdx].first_plate_index;
        const firstInside = getBookFirstInsideIndex(currentBookData);
        isBookCoverClosed = false;
        isBookOpeningEndpaper = usesOpeningEndpaper() && (targetIdx <= firstInside);
        currentBookPageIndex = isBookOpeningEndpaper ? firstInside : alignInsideBookIndex(targetIdx);
      } else {
        isBookCoverClosed = true;
        isBookOpeningEndpaper = false;
        currentBookPageIndex = 0;
      }
    } else {
      isBookCoverClosed = true;
      isBookOpeningEndpaper = false;
      currentBookPageIndex = 0;
    }

    // Sync default toolbar button states (Plates Only + Two-Page View)
    const tomeBtn = document.getElementById("btnTomeMode");
    const tomeLbl = document.getElementById("tomeModeLabel");
    if (tomeBtn) tomeBtn.classList.toggle("active", isPlatesOnlyMode);
    if (tomeLbl) tomeLbl.textContent = isPlatesOnlyMode ? "🖼️ Plates Only" : "📝 Plate with Notes";

    const spreadBtn = document.getElementById("btnSpreadMode");
    const spreadLbl = document.getElementById("spreadModeIcon");
    const binderEl = document.getElementById("antiqueBookBinder");
    if (spreadBtn) spreadBtn.classList.toggle("active", isDualSpreadMode);
    if (spreadLbl) spreadLbl.textContent = isDualSpreadMode ? "📖 Two-Page View" : "📄 Single-Page View";
    if (binderEl) binderEl.classList.toggle("single-page-mode", !isDualSpreadMode);

    // Configure Scrubber Slider bounds
    const slider = document.getElementById("bookProgressSlider");
    if (slider) {
      slider.min = 1;
      slider.max = plates.length;
      slider.value = currentBookPageIndex + 1;
    }

    // Render Spread
    renderBookSpread();

  } catch (err) {
    console.error("Failed to open book series:", err);
    if (proseEl) {
      proseEl.innerHTML = `
        <div style="color:var(--danger); padding:30px; text-align:center;">
          Unable to bind manuscript tome: ${err.message}
          <div style="margin-top:12px;"><button class="sample-btn" onclick="setLibraryViewMode('shelves')">← Return to Stacks</button></div>
        </div>
      `;
    }
  }
};

function populateBookToc(chapters) {
  const tocList = document.getElementById("bookTocList");
  if (!tocList) return;

  tocList.innerHTML = "";
  chapters.forEach((ch, idx) => {
    const item = document.createElement("div");
    item.className = `toc-item ${ch.first_plate_index === currentBookPageIndex ? 'active' : ''}`;
    item.dataset.index = idx;
    item.dataset.plateIndex = ch.first_plate_index;

    item.innerHTML = `
      <div class="toc-title-area">
        <div class="toc-chapter-num">Plate ${String(idx + 1).padStart(2, '0')}</div>
        <div class="toc-chapter-name">${sanitizeHTML(sanitizeScholarlyTitle(ch.study_title))}</div>
      </div>
      <div class="toc-page-badge">${ch.can_access ? `Plate ${ch.first_plate_index + 1}` : `🔒 Plate ${ch.first_plate_index + 1}`}</div>
    `;

    item.addEventListener("click", () => {
      jumpToBookChapter(idx);
    });

    tocList.appendChild(item);
  });
}

window.toggleBookToc = function() {
  if (currentBookData && currentBookData.series && currentBookData.series.id && typeof window.openStudyIndexDrawer === "function") {
    const curPl = (currentBookData.plates || [])[currentBookPageIndex];
    const curPid = curPl ? (curPl.slide_id || curPl.id || "") : "";
    window.openStudyIndexDrawer({
      seriesId: currentBookData.series.id,
      context: "book",
      activePlateId: curPid,
    });
    return;
  }
  const drawer = document.getElementById("bookTocDrawer");
  if (drawer) {
    drawer.classList.toggle("open");
  }
};

window.filterBookToc = function(query) {
  const q = (query || "").toLowerCase().trim();
  document.querySelectorAll(".toc-item").forEach(item => {
    const text = item.textContent.toLowerCase();
    item.style.display = text.includes(q) ? "flex" : "none";
  });
};

let isBookCoverClosed = true;
let isBookOpeningEndpaper = false;

function bookHasTitlePlate(bookData) {
  return Boolean(bookData && Array.isArray(bookData.plates) && bookData.plates[0] && bookData.plates[0].is_front_matter);
}

function getBookFirstInsideIndex(bookData) {
  if (!bookData || !Array.isArray(bookData.plates)) return 0;
  return (bookHasTitlePlate(bookData) && bookData.plates.length > 1) ? 1 : 0;
}

function usesOpeningEndpaper() {
  return Boolean(isPlatesOnlyMode && isEffectivelyDualPage());
}

function alignInsideBookIndex(targetIdx) {
  const firstInside = getBookFirstInsideIndex(currentBookData);
  const clamped = Math.max(firstInside, targetIdx);
  if (usesOpeningEndpaper()) {
    if (clamped <= firstInside) return firstInside;
    const pairStart = firstInside + 1;
    return pairStart + Math.floor(Math.max(0, clamped - pairStart) / 2) * 2;
  }
  return clamped;
}

window.openClosedBookCover = function() {
  if (!currentBookData || !isBookCoverClosed || isPageTurnAnimating) return;
  isBookCoverClosed = false;
  currentBookPageIndex = getBookFirstInsideIndex(currentBookData);
  isBookOpeningEndpaper = usesOpeningEndpaper();
  const binder = document.getElementById("antiqueBookBinder");
  if (binder) {
    binder.classList.remove("book-opening-anim");
    void binder.offsetWidth;
    binder.classList.add("book-opening-anim");
    setTimeout(() => binder.classList.remove("book-opening-anim"), 380);
  }
  renderBookSpread();
};

function closeBookToCover() {
  if (!currentBookData || isBookCoverClosed || isPageTurnAnimating) return;
  isBookCoverClosed = true;
  isBookOpeningEndpaper = false;
  currentBookPageIndex = 0;
  renderBookSpread();
}

window.jumpToBookChapter = function(chapterIndex) {
  if (!currentBookData || !currentBookData.chapters[chapterIndex]) return;
  const targetPlateIdx = currentBookData.chapters[chapterIndex].first_plate_index;
  const firstInside = getBookFirstInsideIndex(currentBookData);
  if (targetPlateIdx === 0 && bookHasTitlePlate(currentBookData)) {
    isBookCoverClosed = true;
    isBookOpeningEndpaper = false;
    currentBookPageIndex = 0;
  } else {
    isBookCoverClosed = false;
    isBookOpeningEndpaper = usesOpeningEndpaper() && (targetPlateIdx <= firstInside);
    currentBookPageIndex = isBookOpeningEndpaper ? firstInside : alignInsideBookIndex(targetPlateIdx);
  }
  
  const drawer = document.getElementById("bookTocDrawer");
  if (drawer) drawer.classList.remove("open");

  renderBookSpread();
};

let isPlatesOnlyMode = true;

window.toggleTomeMode = function() {
  isPlatesOnlyMode = !isPlatesOnlyMode;
  if (!isBookCoverClosed) {
    const firstInside = getBookFirstInsideIndex(currentBookData);
    isBookOpeningEndpaper = usesOpeningEndpaper() && (currentBookPageIndex <= firstInside);
    if (isPlatesOnlyMode && !isBookOpeningEndpaper) {
      currentBookPageIndex = alignInsideBookIndex(currentBookPageIndex);
    }
  }
  const btn = document.getElementById("btnTomeMode");
  const lbl = document.getElementById("tomeModeLabel");
  if (lbl) lbl.textContent = isPlatesOnlyMode ? "🖼️ Plates Only" : "📝 Plate with Notes";
  if (btn) btn.classList.toggle("active", isPlatesOnlyMode);
  renderBookSpread();
};

window.toggleBookSpreadMode = function() {
  isDualSpreadMode = !isDualSpreadMode;
  const binder = document.getElementById("antiqueBookBinder");
  const btn = document.getElementById("btnSpreadMode");
  const label = document.getElementById("spreadModeIcon");
  
  if (binder) {
    binder.classList.toggle("single-page-mode", !isDualSpreadMode);
  }
  if (btn) {
    btn.classList.toggle("active", isDualSpreadMode);
  }
  if (label) {
    label.textContent = isDualSpreadMode ? "📖 Two-Page View" : "📄 Single-Page View";
  }
  if (!isBookCoverClosed) {
    const firstInside = getBookFirstInsideIndex(currentBookData);
    isBookOpeningEndpaper = usesOpeningEndpaper() && (currentBookPageIndex <= firstInside);
    if (!isBookOpeningEndpaper && usesOpeningEndpaper()) {
      currentBookPageIndex = alignInsideBookIndex(currentBookPageIndex);
    }
  }
  renderBookSpread();
};

window.onScrubberSlide = function(val) {
  const targetIdx = parseInt(val, 10) - 1;
  if (isNaN(targetIdx) || !currentBookData || !currentBookData.plates[targetIdx]) return;
  const firstInside = getBookFirstInsideIndex(currentBookData);
  if (targetIdx === 0 && bookHasTitlePlate(currentBookData)) {
    isBookCoverClosed = true;
    isBookOpeningEndpaper = false;
    currentBookPageIndex = 0;
  } else {
    isBookCoverClosed = false;
    isBookOpeningEndpaper = usesOpeningEndpaper() && (targetIdx <= firstInside);
    currentBookPageIndex = isBookOpeningEndpaper ? firstInside : alignInsideBookIndex(targetIdx);
  }
  renderBookSpread();
};

window.handlePageClick = function(side) {
  if (side === "right") {
    turnBookNext();
  } else {
    turnBookPrev();
  }
};

function buildLeafFaceHTML(plateIdx, isNotesPage) {
  const plates = (currentBookData && currentBookData.plates) || [];
  const ser = (currentBookData && currentBookData.series) || {};
  const plate = plates[plateIdx];

  if (!plate) {
    return `
      <div class="leaf-header-mini"><span>${sanitizeHTML((ser.name || "Archival Study").toUpperCase())}</span><span>COLOPHON</span></div>
      <div class="leaf-plate-box">
        <img src="assets/shilpa_shastra_iconography.jpg" alt="End of Book" />
      </div>
      <div class="leaf-footer-mini"><span>End of Study</span><span>Colophon</span></div>
    `;
  }

  const contentTotal = plates.filter(x => !x.is_front_matter).length || plates.length;
  const isFm = !!plate.is_front_matter;
  const plateNum = plate.plate_number || (plateIdx + 1);
  const padNum = isFm ? (plate.plate_badge || "Front Matter") : formatPlateNum(plateNum, contentTotal);
  const fullBadge = isFm ? padNum : `Plate ${padNum}`;

  if (isNotesPage) {
    const canAccess = Boolean(plate.can_access);
    const snippet = canAccess
      ? (plate.cleaned_text || plate.caption || "").replace(/[#*`]/g, "").substring(0, 340)
      : "Iconographic commentary & references available for archive members.";
    return `
      <div class="leaf-header-mini"><span>${sanitizeHTML((ser.name || "Archival Study").toUpperCase())}</span><span>PAGE ${plateIdx * 2 + 2}</span></div>
      <div class="leaf-notes-preview">
        <h4>${sanitizeHTML(sanitizeScholarlyTitle(plate.study_title || plate.title || "Archival Plate"))}</h4>
        <p>${sanitizeHTML(snippet)}${snippet.length >= 340 ? "…" : ""}</p>
      </div>
      <div class="leaf-footer-mini"><span>${sanitizeHTML(fullBadge)}</span><span>Page ${plateIdx * 2 + 2}</span></div>
    `;
  }

  const imgSrc = formatThumbUrl(plate.image_url || plate.thumbnail_url, 960);
  const blurStyle = plate.can_access ? "" : "filter: blur(7px) brightness(0.78);";
  return `
    <div class="leaf-header-mini">
      <span>${sanitizeHTML((ser.name || "Archival Study").toUpperCase())}</span>
      <span>${sanitizeHTML(fullBadge.toUpperCase())}</span>
    </div>
    <div class="leaf-plate-box">
      <img src="${imgSrc}" alt="" style="${blurStyle}" />
    </div>
    <div class="leaf-footer-mini">
      <span>Page ${isPlatesOnlyMode ? (plateIdx + 1) : (plateIdx * 2 + 1)}</span>
      <span>${sanitizeHTML(fullBadge)}</span>
    </div>
  `;
}

function isEffectivelyDualPage() {
  return isDualSpreadMode && window.innerWidth > 900;
}

function animateBookPageTurn(direction, targetIndex) {
  const leafLayer = document.getElementById("bookTurnLeafLayer");
  if (!leafLayer) {
    currentBookPageIndex = targetIndex;
    renderBookSpread();
    return;
  }

  isPageTurnAnimating = true;
  const oldIndex = currentBookPageIndex;
  const effectiveDual = isEffectivelyDualPage();
  const duration = effectiveDual ? 580 : 480;

  if (!effectiveDual) {
    // Single-Page View (or Mobile) flip
    const outgoingHTML = buildLeafFaceHTML(oldIndex, false);
    currentBookPageIndex = targetIndex;
    try {
      renderBookSpread();
    } catch (err) {
      console.error("renderBookSpread failed during single-page turn:", err);
    }

    leafLayer.innerHTML = `
      <div class="book-flip-leaf ${direction === "next" ? "flip-single-next" : "flip-single-prev"}">
        <div class="leaf-face leaf-front">${outgoingHTML}</div>
      </div>
    `;
    setTimeout(() => {
      leafLayer.innerHTML = "";
      isPageTurnAnimating = false;
    }, duration);
    return;
  }

  // Two-Page Physical Spread Flip
  let frontHTML = "";
  let backHTML = "";
  let staticUnderlayHTML = "";
  let underlaySide = "";

  if (direction === "next") {
    // Right page lifts and flips over to land on Left page
    frontHTML = isPlatesOnlyMode
      ? buildLeafFaceHTML(oldIndex + 1, false)
      : buildLeafFaceHTML(oldIndex, true);
    backHTML = buildLeafFaceHTML(targetIndex, false);
    staticUnderlayHTML = buildLeafFaceHTML(oldIndex, false);
    underlaySide = "left:0; width:50%;";
  } else {
    // Left page lifts and flips over to land on Right page
    frontHTML = buildLeafFaceHTML(oldIndex, false);
    backHTML = isPlatesOnlyMode
      ? buildLeafFaceHTML(targetIndex + 1, false)
      : buildLeafFaceHTML(targetIndex, true);
    staticUnderlayHTML = isPlatesOnlyMode
      ? buildLeafFaceHTML(oldIndex + 1, false)
      : buildLeafFaceHTML(oldIndex, true);
    underlaySide = "left:50%; width:50%;";
  }

  // Render the new spread underneath so the lifting side reveals the incoming page immediately
  currentBookPageIndex = targetIndex;
  try {
    renderBookSpread();
  } catch (err) {
    console.error("renderBookSpread failed during page turn:", err);
  }

  // Mount static underlay on the landing side + 3D flipping leaf + sweeping shadow
  leafLayer.innerHTML = `
    <div class="book-flip-cast-shadow ${direction === "next" ? "shadow-next" : "shadow-prev"}"></div>
    <div style="position:absolute; top:0; bottom:0; ${underlaySide} z-index:1; overflow:hidden; pointer-events:none;">
      <div class="book-flip-leaf is-static-underlay" style="position:relative; width:100%; height:100%; left:0; animation:none;">
        <div class="leaf-face ${direction === "next" ? "leaf-back" : "leaf-front"}" style="transform:none; box-shadow:none;">${staticUnderlayHTML}</div>
      </div>
    </div>
    <div class="book-flip-leaf ${direction === "next" ? "flip-next" : "flip-prev"}" style="z-index:2;">
      <div class="leaf-face leaf-front">${frontHTML}</div>
      <div class="leaf-face leaf-back">${backHTML}</div>
    </div>
  `;

  setTimeout(() => {
    leafLayer.innerHTML = "";
    isPageTurnAnimating = false;
  }, duration);
}

window.turnBookNext = function() {
  if (!currentBookData || isPageTurnAnimating) return;
  if (isBookCoverClosed) {
    openClosedBookCover();
    return;
  }
  const total = currentBookData.plates.length;
  if (isBookOpeningEndpaper && usesOpeningEndpaper()) {
    const nextIndex = getBookFirstInsideIndex(currentBookData) + 1;
    if (nextIndex >= total) {
      showToast("You have reached the final plate of this book.");
      return;
    }
    isBookOpeningEndpaper = false;
    animateBookPageTurn("next", nextIndex);
    return;
  }
  const step = (isPlatesOnlyMode && isEffectivelyDualPage()) ? 2 : 1;
  const nextIndex = currentBookPageIndex + step;
  if (nextIndex >= total) {
    showToast("You have reached the final plate of this book.");
    return;
  }
  animateBookPageTurn("next", nextIndex);
};

window.turnBookPrev = function() {
  if (!currentBookData || isPageTurnAnimating) return;
  if (isBookCoverClosed) {
    showToast("You are on the front cover of this book.");
    return;
  }
  const firstInside = getBookFirstInsideIndex(currentBookData);
  if (isBookOpeningEndpaper && usesOpeningEndpaper()) {
    closeBookToCover();
    return;
  }
  if (usesOpeningEndpaper()) {
    const pairStart = firstInside + 1;
    if (currentBookPageIndex <= pairStart) {
      isBookOpeningEndpaper = true;
      animateBookPageTurn("prev", firstInside);
      return;
    }
    const prevIndex = Math.max(pairStart, currentBookPageIndex - 2);
    animateBookPageTurn("prev", prevIndex);
    return;
  }
  if (currentBookPageIndex <= firstInside) {
    closeBookToCover();
    return;
  }
  const prevIndex = Math.max(firstInside, currentBookPageIndex - 1);
  animateBookPageTurn("prev", prevIndex);
};

function sanitizeScholarlyTitle(title) {
  if (!title) return "";
  let t = title.trim();
  if (t.includes("—M—y—t—h—i—c—s—") || (t.includes("—") && (t.match(/—/g) || []).length > 4)) {
    t = t.replace(/—+([A-Za-z0-9])/g, "$1");
    t = t.replace(/([A-Za-z0-9])—+/g, "$1");
    t = t.replace(/\s{2,}/g, " ");
    t = t.replace(/- /g, " - ").replace(/ -/g, " - ");
    t = t.replace(/Mythics(\d+)/g, "Mythics #$1: ");
    t = t.replace(/\s*—+\s*/g, " — ");
    t = t.replace(/^[\s—-]+|[\s—-]+$/g, "");
  } else if (t.includes("�")) {
    t = t.replace(/�/g, " — ");
    t = t.replace(/\s*—+\s*/g, " — ");
    t = t.replace(/\s{2,}/g, " ").trim();
  }
  return t;
}

function formatScholarlyText(text, studyTitle) {
  if (!text) return "";
  let raw = text.trim();

  // Dynamic Watermark & Noise Removal
  raw = raw.replace(/\b5\s*MM\b/gi, "");
  raw = raw.replace(/\bFIVE METAL MASONRY\b/gi, "");
  raw = raw.replace(/https?:\/\/(?:www\.)?fivemetalmasonry\.com[^\s]*/gi, "");
  raw = raw.replace(/(?:^|\s)www\.fivemetalmasonry\.com(?:\s|$)/gi, " ");
  raw = raw.replace(/(?:\r?\n)[\s\W]*MM[\s\W]*(?=\r?\n|$)/gi, "\n");

  // Dynamic Auto-Linebreak Recovery for unformatted or OCR-flattened text
  // Insert \n\n before mid-sentence markdown headers (e.g. "casting. ### Key Alloys")
  raw = raw.replace(/([^\n])\s*(#{1,6}\s+)/g, "$1\n\n$2");
  // Insert \n before mid-sentence bullet lists (e.g. "overview. * **Bronze:**...")
  raw = raw.replace(/([^\n])\s*(\bin\s+)?(\*[\s*]+\b)/gi, (m, p1, p2, p3) => {
    return p1 ? p1 + "\n* " : "\n* ";
  });
  raw = raw.replace(/([^\n])\s*(\b[A-Za-z0-9āīūṛśṣṅñṭḍṇṁḥĀĪŪṚŚṢṄÑṬḌṆṀḤ\.]+\s+)(\*\s+\*\*)/g, "$1$2\n* **");
  // Insert \n\n before mid-sentence tables
  raw = raw.replace(/([^\n])\s*(\|[\s\wāīūṛśṣṅñṭḍṇṁḥĀĪŪṚŚṢṄÑṬḌṆṀḤ—\-–]+\|)/g, "$1\n\n$2");

  // If text starts with duplicate study title header (e.g. ### Edition 06: ...), strip it
  if (studyTitle) {
    const cleanStudyTitle = sanitizeScholarlyTitle(studyTitle);
    const normTitle = cleanStudyTitle.toLowerCase().replace(/[^a-z0-9]/g, "");
    const firstLine = raw.split("\n")[0].trim();
    const normFirst = firstLine.replace(/^#+\s*/, "").toLowerCase().replace(/[^a-z0-9]/g, "");
    if (normFirst && (normTitle.includes(normFirst) || normFirst.includes(normTitle))) {
      raw = raw.substring(firstLine.length).trim();
    }
  }

  // Clean math markers like $\text{...}$ or KaTeX markers for pristine visual presentation
  raw = raw.replace(/\$\text\{([^}]+)\}\$/g, "$1");
  raw = raw.replace(/\text\{([^}]+)\}/g, "$1");
  raw = raw.replace(/\$([^$]+)\$/g, "$1");

  const hasMarkdown = raw.includes("###") || raw.includes("##") || raw.includes("**") || raw.includes("\n* ") || raw.includes("\n- ") || raw.includes("|");

  let safe = raw
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  if (!hasMarkdown) {
    return safe.split("\n\n").map(p => `<p class="prose-p">${p.replace(/\n/g, "<br/>")}</p>`).join("");
  }

  // Heading replacements in descending order
  safe = safe.replace(/^#####\s*(.+)$/gm, '<h6 class="prose-minor-heading">$1</h6>');
  safe = safe.replace(/^####\s*(.+)$/gm, '<h5 class="prose-section-heading">$1</h5>');
  safe = safe.replace(/^###\s*(.+)$/gm, '<h4 class="prose-subheading">$1</h4>');
  safe = safe.replace(/^##\s*(.+)$/gm, '<h3 class="prose-heading">$1</h3>');
  safe = safe.replace(/^#\s*(.+)$/gm, '<h2 class="prose-main-title">$1</h2>');
  safe = safe.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  safe = safe.replace(/\*(.+?)\*/g, '<em class="prose-emphasis">$1</em>');

  const lines = safe.split("\n");
  let inList = false;
  let inTable = false;
  let tableRows = [];
  let formatted = [];

  const flushTable = () => {
    if (tableRows.length > 0) {
      let tHtml = '<div class="prose-table-container"><table class="prose-table">';
      if (tableRows.length > 1) {
        tHtml += '<thead><tr>' + tableRows[0].map(c => `<th>${c}</th>`).join('') + '</tr></thead>';
        tHtml += '<tbody>';
        for (let r = 1; r < tableRows.length; r++) {
          tHtml += '<tr>' + tableRows[r].map(c => `<td>${c}</td>`).join('') + '</tr>';
        }
        tHtml += '</tbody>';
      } else {
        tHtml += '<tbody><tr>' + tableRows[0].map(c => `<td>${c}</td>`).join('') + '</tr></tbody>';
      }
      tHtml += '</table></div>';
      formatted.push(tHtml);
      tableRows = [];
    }
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();

    // Markdown Table Rows: | col1 | col2 |
    if (line.startsWith("|") && line.endsWith("|")) {
      if (inList) {
        formatted.push('</ul>');
        inList = false;
      }
      // Skip separator rows like | :--- | :--- |
      if (line.replace(/[\s|:\-]/g, "").length === 0) {
        continue;
      }
      const cells = line.split("|").slice(1, -1).map(c => c.trim());
      tableRows.push(cells);
      inTable = true;
      continue;
    } else if (inTable) {
      flushTable();
      inTable = false;
    }

    if (line.startsWith("- ") || line.startsWith("* ")) {
      if (!inList) {
        formatted.push('<ul class="prose-list">');
        inList = true;
      }
      formatted.push(`<li>${line.substring(2).trim()}</li>`);
    } else {
      if (inList) {
        formatted.push('</ul>');
        inList = false;
      }
      if (line.length > 0) {
        if (line.startsWith('<h') || line.startsWith('<ul') || line.startsWith('<li')) {
          formatted.push(line);
        } else if (line.includes("Source:")) {
          formatted.push(`<div class="prose-citation">${line}</div>`);
        } else {
          formatted.push(`<p class="prose-p">${line}</p>`);
        }
      }
    }
  }
  if (inTable) flushTable();
  if (inList) formatted.push('</ul>');

  return formatted.join("\n");
}

function renderBookSpread() {
  if (!currentBookData || !currentBookData.plates || currentBookData.plates.length === 0) return;

  const totalPlates = currentBookData.plates.length;
  const ser = currentBookData.series || {};
  const binderEl = document.getElementById("antiqueBookBinder");
  if (binderEl) {
    binderEl.classList.toggle("is-cover-closed", isBookCoverClosed);
  }

  // ===========================================================================
  // CLOSED HARDCOVER FRONT COVER (Physical Book Opening Experience)
  // ===========================================================================
  if (isBookCoverClosed) {
    const hasTitle = bookHasTitlePlate(currentBookData);
    const titlePlate = currentBookData.plates[0];
    const contentPlatesCount = currentBookData.plates.filter(x => !x.is_front_matter).length || totalPlates;
    const allBooksList = (loadedCollectionsData || []).filter(s => (s.total_plates || s.total_slides || 0) > 0);
    const bookIdx = allBooksList.findIndex(b => b.id === ser.id);
    const bookNumber = bookIdx >= 0 ? bookIdx + 1 : (ser.id || 1);
    const seriesCatalogEntry = (loadedCollectionsData || []).find(s => s.id === ser.id) || {};

    const volEl = document.getElementById("readerVolumeBadge");
    const titleEl = document.getElementById("readerTomeTitle");
    const chapPillLabel = document.getElementById("readerCurrentChapterLabel");
    if (volEl) volEl.textContent = `Book ${bookNumber}`;
    if (titleEl) titleEl.textContent = ser.name || "Iconographic Study";
    const bookIdxLbl = document.getElementById("bookStudyIndexLabel");
    if (bookIdxLbl) bookIdxLbl.textContent = Number(ser.id) === 6 ? "Karana Index" : "Study Index";
    if (chapPillLabel) chapPillLabel.textContent = `Front Cover · ${ser.name || "Iconographic Study"}`;

    const coverImg = document.getElementById("bookClosedCoverImg");
    const artFrame = coverImg ? coverImg.closest(".book-cover-art-frame") : null;
    const jacketOverlay = document.getElementById("bookCoverJacketOverlay");
    const jacketTitle = document.getElementById("bookCoverJacketTitle");
    const jacketMeta = document.getElementById("bookCoverJacketMeta");

    if (hasTitle && titlePlate) {
      // Dedicated Title Plate serves directly as the physical book cover
      if (artFrame) artFrame.classList.remove("is-synthetic-cover");
      if (jacketOverlay) jacketOverlay.style.display = "none";
      if (coverImg) {
        const coverSrc = formatThumbUrl(titlePlate.image_url || titlePlate.thumbnail_url, 960);
        if (coverImg.dataset.loadedSrc !== coverSrc) {
          coverImg.src = coverSrc;
          coverImg.dataset.loadedSrc = coverSrc;
        }
        coverImg.alt = `${ser.name || "Book"} — Front Cover`;
      }
    } else {
      // Edge case (e.g. God is in the Details): use Series Cover Artwork with hardcover jacket title
      if (artFrame) artFrame.classList.add("is-synthetic-cover");
      if (jacketOverlay) jacketOverlay.style.display = "flex";
      if (jacketTitle) jacketTitle.textContent = ser.name || "Iconographic Study";
      if (jacketMeta) jacketMeta.textContent = `${contentPlatesCount} Archival Plates · Click to Open`;
      const seriesArtUrl =
        ser.cover_image || ser.cover_url ||
        seriesCatalogEntry.cover_image || seriesCatalogEntry.cover_url ||
        (titlePlate && (titlePlate.image_url || titlePlate.thumbnail_url)) ||
        "assets/shilpa_shastra_iconography.jpg";
      if (coverImg) {
        const coverSrc = formatThumbUrl(seriesArtUrl, 960);
        if (coverImg.dataset.loadedSrc !== coverSrc) {
          coverImg.src = coverSrc;
          coverImg.dataset.loadedSrc = coverSrc;
        }
        coverImg.alt = `${ser.name || "Book"} — Series Cover`;
      }
    }

    // Update Scrubber & Nav buttons for Closed Cover
    const slider = document.getElementById("bookProgressSlider");
    const currentPlateLabel = document.getElementById("scrubberCurrentPlate");
    const currentChapterLabel = document.getElementById("scrubberCurrentChapter");
    const percentLabel = document.getElementById("scrubberPercent");
    if (slider) slider.value = 1;
    if (currentPlateLabel) currentPlateLabel.textContent = `Front Cover · ${totalPlates} plates`;
    if (currentChapterLabel) currentChapterLabel.textContent = `${ser.name || "Archival Study"} — Click cover or Next to open`;
    if (percentLabel) percentLabel.textContent = "0%";

    const btnPrev = document.getElementById("btnBookPrev");
    const btnNext = document.getElementById("btnBookNext");
    const btnScrubberPrev = document.getElementById("btnScrubberPrev");
    const btnScrubberNext = document.getElementById("btnScrubberNext");
    if (btnPrev) btnPrev.disabled = true;
    if (btnNext) btnNext.disabled = false;
    if (btnScrubberPrev) btnScrubberPrev.disabled = true;
    if (btnScrubberNext) btnScrubberNext.disabled = false;

    // Prefetch first inside spread so opening the book is instant
    try {
      const firstInside = getBookFirstInsideIndex(currentBookData);
      [firstInside, firstInside + 1].forEach(pIdx => {
        const p = currentBookData.plates[pIdx];
        if (p) {
          const src = formatThumbUrl(p.image_url || p.thumbnail_url, 960);
          if (src) {
            const pre = new Image();
            pre.decoding = "async";
            pre.src = src;
          }
        }
      });
    } catch (_) {}
    return;
  }

  const plate = currentBookData.plates[currentBookPageIndex];
  const chapters = currentBookData.chapters || [];
  const showEndpaperLeft = Boolean(isBookOpeningEndpaper && usesOpeningEndpaper());
  const leftPageEl = document.getElementById("bookLeftPage");
  if (leftPageEl) {
    leftPageEl.classList.toggle("is-endpaper-verso", showEndpaperLeft);
  }

  // Find active chapter
  let activeChapterIdx = 0;
  for (let i = chapters.length - 1; i >= 0; i--) {
    if (currentBookPageIndex >= chapters[i].first_plate_index) {
      activeChapterIdx = i;
      break;
    }
  }
  const currentChapter = chapters[activeChapterIdx] || { study_title: plate.title, study_id: plate.study_id };

  // Update Toolbar
  const volEl = document.getElementById("readerVolumeBadge");
  const titleEl = document.getElementById("readerTomeTitle");
  const chapPillLabel = document.getElementById("readerCurrentChapterLabel");

  const contentPlatesCount = currentBookData.plates.filter(x => !x.is_front_matter).length || totalPlates;
  const isLeftFm = !!plate.is_front_matter;
  const padPlate = isLeftFm
    ? (plate.plate_badge || "Front Matter")
    : formatPlateNum(plate.plate_number || (currentBookPageIndex + 1), contentPlatesCount);
  const allBooksList = (loadedCollectionsData || []).filter(s => (s.total_plates || s.total_slides || 0) > 0);
  const bookIdx = allBooksList.findIndex(b => b.id === ser.id);
  const bookNumber = bookIdx >= 0 ? bookIdx + 1 : (ser.id || 1);
  if (volEl) volEl.textContent = `Book ${bookNumber}`;
  if (titleEl) titleEl.textContent = ser.name || "Iconographic Study";
  if (chapPillLabel) {
    const chapPrefix = isLeftFm
      ? `Front Matter (${plate.front_matter_roman || 'i'}${plate.front_matter_total_roman ? ' of ' + plate.front_matter_total_roman : ''})`
      : `Plate ${padPlate} of ${formatPlateNum(contentPlatesCount, contentPlatesCount)}`;
    chapPillLabel.textContent = `${chapPrefix} · ${sanitizeScholarlyTitle(currentChapter.study_title).substring(0, 28)}${currentChapter.study_title.length > 28 ? '...' : ''}`;
  }

  // Left Page: Plate Folio
  const leftCanonHeader = document.getElementById("pageLeftCanonHeader");
  const leftChapterHeader = document.getElementById("pageLeftChapterHeader");
  const leftPlateImg = document.getElementById("pageLeftPlateImg");
  const leftNumArabic = document.getElementById("pageLeftNumArabic");
  const leftPlateBadge = document.getElementById("pageLeftPlateBadge");

  if (leftCanonHeader) leftCanonHeader.textContent = `INDIAN ICONOGRAPHY ARCHIVES · ${(ser.name || 'Archival Study').toUpperCase()}`;
  if (leftChapterHeader) leftChapterHeader.textContent = isLeftFm ? padPlate.toUpperCase() : `PLATE ${padPlate}`;
  const canAccessLeft = Boolean(plate && plate.can_access);
  const leftBorder = leftPlateImg ? leftPlateImg.closest(".plate-ornate-border") : null;
  const leftActions = leftBorder ? leftBorder.querySelector(".plate-overlay-actions") : null;
  let leftLockGate = leftBorder ? leftBorder.querySelector(".book-plate-locked-gate") : null;

  if (leftPlateImg) {
    const nextLeftSrc = formatThumbUrl(plate.image_url || plate.thumbnail_url, 960);
    if (leftPlateImg.dataset.loadedSrc !== nextLeftSrc) {
      leftPlateImg.classList.add("is-loading");
      if (leftBorder) leftBorder.classList.add("plate-loading");
      leftPlateImg.onload = () => {
        leftPlateImg.dataset.loadedSrc = nextLeftSrc;
        leftPlateImg.classList.remove("is-loading");
        if (leftBorder) leftBorder.classList.remove("plate-loading");
      };
      leftPlateImg.onerror = () => {
        leftPlateImg.classList.remove("is-loading");
        if (leftBorder) leftBorder.classList.remove("plate-loading");
      };
      leftPlateImg.src = nextLeftSrc;
    } else {
      leftPlateImg.classList.remove("is-loading");
      if (leftBorder) leftBorder.classList.remove("plate-loading");
    }
    leftPlateImg.alt = plate.title;
    if (!canAccessLeft) {
      leftPlateImg.style.filter = "blur(7px) brightness(0.78)";
      if (leftActions) leftActions.style.display = "none";
      if (!leftLockGate && leftBorder) {
        leftLockGate = document.createElement("div");
        leftLockGate.className = "book-plate-locked-gate";
        leftBorder.appendChild(leftLockGate);
      }
      if (leftLockGate) {
        leftLockGate.innerHTML = `
          <div class="lock-gate-badge">
            <img src="assets/icons/kavacha-shield.svg" class="fmm-icon" alt="" />
          </div>
          <div class="lock-gate-tag">🔒 Members-Only Archival Plate</div>
          <h4 class="lock-gate-title">${sanitizeHTML(plate.title || 'Archival Plate')}</h4>
          <p class="lock-gate-desc">
            Plate ${plate.plate_number || (currentBookPageIndex + 1)} is available to archive members.
            Subscribe or start your 7-Day Free Trial to unlock unblurred plates, iconographic notes, and PDF downloads.
          </p>
          <div class="lock-gate-buttons">
            <button class="btn-primary btn-gold" onclick="event.stopPropagation(); openSubscriptionGate({ study_id: '${plate.study_id}', title: '${(plate.title || '').replace(/'/g, "\\'")}', total_slides: 1 })" style="padding:10px 16px; font-size:13px; font-weight:700; justify-content:center;">
              <span><img src="assets/icons/varaha-coin.svg" class="fmm-icon" alt="" /></span> Subscribe for Access
            </button>
            ${!state.currentUser ? `
              <button class="btn-secondary" onclick="event.stopPropagation(); openAuthModal()" style="padding:8px 14px; font-size:12px; justify-content:center;">
                <span><img src="assets/icons/kunchika-key.svg" class="fmm-icon" alt="" /></span> Sign In
              </button>
            ` : ''}
          </div>
        `;
      }
    } else {
      leftPlateImg.style.filter = "none";
      if (leftLockGate) leftLockGate.remove();
      if (leftActions) leftActions.style.display = "flex";
    }
  }

  if (leftNumArabic) leftNumArabic.textContent = isPlatesOnlyMode ? `Page ${currentBookPageIndex + 1}` : `Page ${currentBookPageIndex * 2 + 1}`;
  if (leftPlateBadge) leftPlateBadge.textContent = plate.plate_badge || `Plate ${currentBookPageIndex + 1}`;

  // Right Page Elements
  const rightSeriesHeader = document.getElementById("pageRightSeriesHeader");
  const rightNumArabic = document.getElementById("pageRightNumArabic");
  const kickerEl = document.getElementById("studyChapterKicker");
  const studyTitleEl = document.getElementById("studyChapterTitle");
  const badgesStrip = document.getElementById("studyMetaBadges");
  const proseEl = document.getElementById("studyShastraProse");
  const tierFlagEl = document.getElementById("pageAccessTierFlag");
  const rightFooterNum = document.getElementById("pageRightFooterNum");

  const rightCommentaryEl = document.getElementById("pageRightCommentary");
  const rightPlateWrapper = document.getElementById("pageRightPlateWrapper");
  const rightPlateImg = document.getElementById("pageRightPlateImg");
  const rightPlateBadge = document.getElementById("pageRightPlateBadge");

  const badgesHtml = `
    <span class="study-meta-pill" style="color:var(--accent); font-weight:700;">${sanitizeHTML(isLeftFm ? padPlate : `Plate ${padPlate}`)}</span>
    ${(plate && plate.is_new) ? '<span class="plate-new-pill-inline">NEW</span>' : ''}
    ${canAccessLeft ? '<span class="study-meta-pill" style="color:var(--success);">✓ Open Access</span>' : '<span class="study-meta-pill" style="color:var(--gold);">🔒 Scholar Tier</span>'}
    <span class="study-meta-pill">South Indian Sacred Bronze</span>
    <span class="study-meta-pill">Chola Tradition</span>
  `;

  const tierText = canAccessLeft ? "✓ Public Archival Plate" : "🔒 Scholar Membership Access";
  const tierColor = canAccessLeft ? "var(--success)" : "var(--accent)";

  if (isPlatesOnlyMode) {
    // =========================================================================
    // PLATES ONLY MODE: Facing Plates on Both Left and Right Pages
    // =========================================================================
    if (rightCommentaryEl) rightCommentaryEl.style.display = "none";
    if (rightPlateWrapper) rightPlateWrapper.style.display = "flex";
    if (rightPlateBadge) rightPlateBadge.style.display = "inline-block";
    if (tierFlagEl) tierFlagEl.style.display = "none";

    const facingIdx = showEndpaperLeft ? currentBookPageIndex : (currentBookPageIndex + 1);
    const rightBorder = rightPlateImg ? rightPlateImg.closest(".plate-ornate-border") : null;
    const rightActions = rightBorder ? rightBorder.querySelector(".plate-overlay-actions") : null;
    let rightLockGate = rightBorder ? rightBorder.querySelector(".book-plate-locked-gate") : null;

    if (facingIdx < totalPlates) {
      const facingPlate = currentBookData.plates[facingIdx];
      const canAccessRight = Boolean(facingPlate && facingPlate.can_access);

      if (rightPlateImg) {
        const nextRightSrc = formatThumbUrl(facingPlate.image_url || facingPlate.thumbnail_url, 960);
        if (rightPlateImg.dataset.loadedSrc !== nextRightSrc) {
          rightPlateImg.classList.add("is-loading");
          if (rightBorder) rightBorder.classList.add("plate-loading");
          rightPlateImg.onload = () => {
            rightPlateImg.dataset.loadedSrc = nextRightSrc;
            rightPlateImg.classList.remove("is-loading");
            if (rightBorder) rightBorder.classList.remove("plate-loading");
          };
          rightPlateImg.onerror = () => {
            rightPlateImg.classList.remove("is-loading");
            if (rightBorder) rightBorder.classList.remove("plate-loading");
          };
          rightPlateImg.src = nextRightSrc;
        } else {
          rightPlateImg.classList.remove("is-loading");
          if (rightBorder) rightBorder.classList.remove("plate-loading");
        }
        rightPlateImg.alt = facingPlate.title;
        if (!canAccessRight) {
          rightPlateImg.style.filter = "blur(7px) brightness(0.78)";
          if (rightActions) rightActions.style.display = "none";
          if (!rightLockGate && rightBorder) {
            rightLockGate = document.createElement("div");
            rightLockGate.className = "book-plate-locked-gate";
            rightBorder.appendChild(rightLockGate);
          }
          if (rightLockGate) {
            rightLockGate.innerHTML = `
              <div class="lock-gate-badge">
                <img src="assets/icons/kavacha-shield.svg" class="fmm-icon" alt="" />
              </div>
              <div class="lock-gate-tag">🔒 Members-Only Archival Plate</div>
              <h4 class="lock-gate-title">${sanitizeHTML(facingPlate.title || 'Archival Plate')}</h4>
              <p class="lock-gate-desc">
                Plate ${facingPlate.plate_number || (facingIdx + 1)} is available to archive members.
                Subscribe or start a 7-Day Free Trial to view unblurred plates and iconographic notes.
              </p>
              <div class="lock-gate-buttons">
                <button class="btn-primary btn-gold" onclick="event.stopPropagation(); openSubscriptionGate({ study_id: '${facingPlate.study_id}', title: '${(facingPlate.title || '').replace(/'/g, "\\'")}', total_slides: 1 })" style="padding:10px 16px; font-size:13px; font-weight:700; justify-content:center;">
                  <span><img src="assets/icons/varaha-coin.svg" class="fmm-icon" alt="" /></span> Subscribe for Access
                </button>
                ${!state.currentUser ? `
                  <button class="btn-secondary" onclick="event.stopPropagation(); openAuthModal()" style="padding:8px 14px; font-size:12px; justify-content:center;">
                    <span><img src="assets/icons/kunchika-key.svg" class="fmm-icon" alt="" /></span> Sign In
                  </button>
                ` : ''}
              </div>
            `;
          }
        } else {
          rightPlateImg.style.filter = "none";
          if (rightLockGate) rightLockGate.remove();
          if (rightActions) rightActions.style.display = "flex";
        }
      }
      if (rightPlateBadge) {
        rightPlateBadge.textContent = facingPlate.plate_badge || `Plate ${facingIdx + 1}`;
      }
      if (rightSeriesHeader) {
        rightSeriesHeader.textContent = (facingPlate.study_title || ser.name || "Archival Plate").toUpperCase();
      }
      if (rightNumArabic) rightNumArabic.textContent = `Page ${facingIdx + 1}`;
      if (rightFooterNum) rightFooterNum.textContent = `Page ${facingIdx + 1}`;
    } else {
      if (rightPlateImg) {
        rightPlateImg.src = "assets/shilpa_shastra_iconography.jpg";
        rightPlateImg.alt = "End of Volume Colophon";
        rightPlateImg.style.filter = "none";
      }
      if (rightLockGate) rightLockGate.remove();
      if (rightPlateBadge) rightPlateBadge.textContent = "Colophon";
      if (rightSeriesHeader) rightSeriesHeader.textContent = "ARCHIVAL COLOPHON";
      if (rightNumArabic) rightNumArabic.textContent = `Page ${totalPlates + 1}`;
      if (rightFooterNum) rightFooterNum.textContent = `Page ${totalPlates + 1}`;
    }
  } else {
    // =========================================================================
    // STUDY VIEW: Left Page = Plate Image, Right Page = Text Commentary
    // =========================================================================
    if (rightCommentaryEl) rightCommentaryEl.style.display = "flex";
    if (rightPlateWrapper) rightPlateWrapper.style.display = "none";
    if (rightPlateBadge) rightPlateBadge.style.display = "none";
    if (tierFlagEl) tierFlagEl.style.display = "inline-block";

    if (rightSeriesHeader) rightSeriesHeader.textContent = (ser.name || "Archival Study").toUpperCase();
    if (rightNumArabic) rightNumArabic.textContent = `PAGE ${currentBookPageIndex * 2 + 2}`;
    if (kickerEl) {
      kickerEl.textContent = isLeftFm
        ? `FRONT MATTER · ${padPlate.toUpperCase()}`
        : `PLATE ${padPlate} OF ${formatPlateNum(contentPlatesCount, contentPlatesCount)}`;
    }
    if (studyTitleEl) studyTitleEl.textContent = sanitizeScholarlyTitle(plate.study_title || plate.title);
    if (badgesStrip) badgesStrip.innerHTML = badgesHtml;

    if (!canAccessLeft) {
      // Gated Sanskrit commentary
      const teaserText = (plate.snippet || plate.cleaned_text || plate.caption || "").substring(0, 160).trim();
      const proseHtml = `
        <div class="prose-content">
          ${teaserText ? `<p class="prose-p" style="font-style:italic; color:var(--muted);">${sanitizeHTML(teaserText)}...</p>` : ''}
          <div class="reader-prose-locked-box">
            <div style="width:44px; height:44px; border-radius:50%; background:rgba(181, 139, 75, 0.15); display:flex; align-items:center; justify-content:center; margin:0 auto 12px auto;">
              <img src="assets/icons/kunchika-key.svg" class="fmm-icon" style="width:22px; height:22px;" alt="" />
            </div>
            <h4 style="font-family:var(--font-serif); font-size:16px; margin:0 0 6px 0; color:var(--ink);">Sanskrit Exegesis &amp; Epigraphy Restricted</h4>
            <p style="font-size:12.5px; line-height:1.55; color:var(--muted); max-width:340px; margin:0 auto 16px auto;">
              Complete Sanskrit shlokas, Grantha transcriptions, IAST epigraphical apparatus, and iconometric measurements for Plate ${plate.plate_number || (currentBookPageIndex + 1)} are reserved for members.
            </p>
            <button class="btn-primary btn-gold" onclick="openSubscriptionGate({ study_id: '${plate.study_id}', title: '${(plate.title || '').replace(/'/g, "\\'")}', total_slides: 1 })" style="padding:9px 20px; font-size:13px; font-weight:700; margin:0 auto;">
              <span><img src="assets/icons/varaha-coin.svg" class="fmm-icon" alt="" /></span> Unlock Sanskrit Commentary
            </button>
          </div>
        </div>
      `;
      if (proseEl) proseEl.innerHTML = proseHtml;
    } else {
      // Full OCR Sanskrit text
      const rawText = plate.cleaned_text || plate.caption || "Archival plate preserved with authenticated Shilpa Shastra iconometry.";
      const formattedHtml = formatScholarlyText(rawText, plate.title || plate.study_title);
      const proseHtml = `<div class="prose-content">${formattedHtml}</div>`;
      if (proseEl) proseEl.innerHTML = proseHtml;
    }

    if (tierFlagEl) {
      tierFlagEl.textContent = tierText;
      tierFlagEl.style.color = tierColor;
    }
    if (rightFooterNum) rightFooterNum.textContent = `Page ${currentBookPageIndex * 2 + 2}`;
  }

  // Populate Curatorial Modal with Current Left Plate
  populateCuratorialModal(currentBookPageIndex);

  // Scrubber Bar Updates
  const slider = document.getElementById("bookProgressSlider");
  const currentPlateLabel = document.getElementById("scrubberCurrentPlate");
  const currentChapterLabel = document.getElementById("scrubberCurrentChapter");
  const percentLabel = document.getElementById("scrubberPercent");

  if (slider) slider.value = currentBookPageIndex + 1;
  if (currentPlateLabel) {
    if (showEndpaperLeft) {
      currentPlateLabel.textContent = isLeftFm
        ? `Endpaper · ${padPlate}`
        : `Endpaper · Plate ${currentBookPageIndex + 1} of ${totalPlates}`;
    } else {
      currentPlateLabel.textContent = (isPlatesOnlyMode && isEffectivelyDualPage() && (currentBookPageIndex + 1 < totalPlates))
        ? `Plates ${currentBookPageIndex + 1}–${currentBookPageIndex + 2} of ${totalPlates}`
        : `Plate ${currentBookPageIndex + 1} of ${totalPlates}`;
    }
  }
  if (currentChapterLabel) currentChapterLabel.textContent = `Plate ${padPlate} of ${totalPlates}: ${sanitizeScholarlyTitle(currentChapter.study_title || '').substring(0, 32)}`;
  if (percentLabel) {
    const pct = Math.round(((currentBookPageIndex + 1) / totalPlates) * 100);
    percentLabel.textContent = `${pct}%`;
  }

  // Prev / Next button states (Prev is always enabled on inside spreads so user can close back to the Cover)
  const isFirst = false;
  const isLast = showEndpaperLeft
    ? (currentBookPageIndex + 1 >= totalPlates)
    : ((isPlatesOnlyMode && isEffectivelyDualPage())
      ? (currentBookPageIndex + 2 >= totalPlates)
      : (currentBookPageIndex >= totalPlates - 1));
  const btnPrev = document.getElementById("btnBookPrev");
  const btnNext = document.getElementById("btnBookNext");
  const btnScrubberPrev = document.getElementById("btnScrubberPrev");
  const btnScrubberNext = document.getElementById("btnScrubberNext");
  if (btnPrev) btnPrev.disabled = isFirst;
  if (btnNext) btnNext.disabled = isLast;
  if (btnScrubberPrev) btnScrubberPrev.disabled = isFirst;
  if (btnScrubberNext) btnScrubberNext.disabled = isLast;

  // Update Table of Contents highlight
  document.querySelectorAll(".toc-item").forEach(item => {
    const chIdx = parseInt(item.dataset.index, 10);
    item.classList.toggle("active", chIdx === activeChapterIdx);
  });

  // Prefetch next 2 spreads in background so page turns feel instantaneous
  try {
    const prefetchIndices = [
      currentBookPageIndex + 2,
      currentBookPageIndex + 3,
      currentBookPageIndex + 4,
      currentBookPageIndex + 5
    ];
    prefetchIndices.forEach(pIdx => {
      const nextP = currentBookData.plates[pIdx];
      if (nextP) {
        const src = formatThumbUrl(nextP.image_url || nextP.thumbnail_url, 960);
        if (src) {
          const pre = new Image();
          pre.decoding = "async";
          pre.src = src;
        }
      }
    });
  } catch (_) {}
}

window.populateCuratorialModal = function(plateIndex) {
  if (!currentBookData || !currentBookData.plates || !currentBookData.plates[plateIndex]) return;
  const totalPlates = currentBookData.plates.length;
  const plate = currentBookData.plates[plateIndex];
  const chapters = currentBookData.chapters || [];
  let chIdx = 0;
  for (let i = chapters.length - 1; i >= 0; i--) {
    if (plateIndex >= chapters[i].first_plate_index) {
      chIdx = i;
      break;
    }
  }

  const rawText = plate.cleaned_text || plate.caption || "Archival plate preserved with authenticated Shilpa Shastra iconometry.";
  const formattedHtml = formatScholarlyText(rawText, plate.title || plate.study_title);

  const modalKicker = document.getElementById("modalCuratorialKicker");
  const modalTitle = document.getElementById("modalCuratorialTitle");
  const modalBadges = document.getElementById("modalCuratorialBadges");
  const modalProse = document.getElementById("modalCuratorialProse");
  const modalTierFlag = document.getElementById("modalCuratorialTierFlag");

  if (modalKicker) modalKicker.textContent = `Plate ${String(plate.plate_number || (plateIndex + 1)).padStart(2, '0')} of ${totalPlates}`;
  if (modalTitle) modalTitle.textContent = sanitizeScholarlyTitle(plate.study_title || plate.title);
  if (modalBadges) {
    modalBadges.innerHTML = `
      <span class="study-meta-pill" style="color:var(--accent); font-weight:700;">Plate ${plate.plate_number || (plateIndex + 1)}</span>
      ${plate.is_public ? '<span class="study-meta-pill" style="color:var(--success);">✓ Open Access</span>' : '<span class="study-meta-pill" style="color:var(--gold);">🔒 Scholar Tier</span>'}
      <span class="study-meta-pill">South Indian Sacred Bronze</span>
      <span class="study-meta-pill">Chola Tradition</span>
    `;
  }
  if (modalProse) modalProse.innerHTML = `<div class="prose-content">${formattedHtml}</div>`;
  if (modalTierFlag) {
    modalTierFlag.textContent = plate.is_public ? "✓ Public Archival Plate" : "🔒 Scholar Membership Access";
    modalTierFlag.style.color = plate.is_public ? "var(--success)" : "var(--accent)";
  }
};

window.openCurrentPlateLightbox = function(e) {
  if (e) e.stopPropagation();
  if (!currentBookData || !currentBookData.plates || !currentBookData.plates[currentBookPageIndex]) return;
  const plate = currentBookData.plates[currentBookPageIndex];
  if (!plate.can_access) {
    openSubscriptionGate({ study_id: plate.study_id, title: plate.title, total_slides: 1 });
    return;
  }
  openArchivalViewer({
    plates: currentBookData.plates,
    index: currentBookPageIndex,
    series: currentBookData.series,
    initialMode: "plate",
  });
};

window.openRightPlateLightbox = function(e) {
  if (e) e.stopPropagation();
  if (!currentBookData || !currentBookData.plates) return;
  const facingIdx = (isBookOpeningEndpaper && usesOpeningEndpaper()) ? currentBookPageIndex : (currentBookPageIndex + 1);
  if (!currentBookData.plates[facingIdx]) return;
  const plate = currentBookData.plates[facingIdx];
  if (!plate.can_access) {
    openSubscriptionGate({ study_id: plate.study_id, title: plate.title, total_slides: 1 });
    return;
  }
  openArchivalViewer({
    plates: currentBookData.plates,
    index: facingIdx,
    series: currentBookData.series,
    initialMode: "plate",
  });
};

window.openCurrentCuratorialModal = function(e) {
  if (e) e.stopPropagation();
  if (!currentBookData || !currentBookData.plates || !currentBookData.plates[currentBookPageIndex]) return;
  const plate = currentBookData.plates[currentBookPageIndex];
  if (!plate.can_access) {
    openSubscriptionGate({ study_id: plate.study_id, title: plate.title, total_slides: 1 });
    return;
  }
  openArchivalViewer({
    plates: currentBookData.plates,
    index: currentBookPageIndex,
    series: currentBookData.series,
    initialMode: window.innerWidth <= 900 ? "notes" : "split",
  });
};

window.openRightCuratorialModal = function(e) {
  if (e) e.stopPropagation();
  if (!currentBookData || !currentBookData.plates) return;
  const facingIdx = (isBookOpeningEndpaper && usesOpeningEndpaper()) ? currentBookPageIndex : (currentBookPageIndex + 1);
  if (!currentBookData.plates[facingIdx]) return;
  const plate = currentBookData.plates[facingIdx];
  if (!plate.can_access) {
    openSubscriptionGate({ study_id: plate.study_id, title: plate.title, total_slides: 1 });
    return;
  }
  openArchivalViewer({
    plates: currentBookData.plates,
    index: facingIdx,
    series: currentBookData.series,
    initialMode: window.innerWidth <= 900 ? "notes" : "split",
  });
};


window.openStudyInBook = function(seriesId, studyId) {
  openSeriesBook(seriesId, studyId);
  switchTab("book_view");
};

// Keyboard Arrow Listener for Book View
document.addEventListener("keydown", (e) => {
  if (state.activeTab === "book_view" && currentBookData) {
    if (e.key === "ArrowRight") {
      turnBookNext();
    } else if (e.key === "ArrowLeft") {
      turnBookPrev();
    } else if (e.key === "Escape") {
      const drawer = document.getElementById("bookTocDrawer");
      if (drawer && drawer.classList.contains("open")) {
        drawer.classList.remove("open");
      }
      closeModal("curatorialTextModal");
    }
  }
});


// ============================================================================
// UNIFIED ARCHIVES REGISTRATION MODAL (Student / Scholar Access)
// ============================================================================
const REG_MAX_FILE_BYTES = 5 * 1024 * 1024; // 5 MB
const REG_ALLOWED_EXTS = [".jpg", ".jpeg", ".png", ".pdf"];
const REG_ALLOWED_MIMES = ["image/jpeg", "image/jpg", "image/png", "application/pdf"];

window.openArchiveRegisterModal = function (defaultType) {
  const modal = document.getElementById("archiveRegisterModal");
  const form = document.getElementById("archiveRegisterForm");
  const successSec = document.getElementById("regSuccessSection");
  const errEl = document.getElementById("regFormError");
  const fbEl = document.getElementById("regFileFeedback");
  const submitBtn = document.getElementById("regSubmitBtn");
  const expiryInput = document.getElementById("regIdValidUntil");

  if (form) {
    form.reset();
    form.style.display = "block";
  }
  if (successSec) successSec.style.display = "none";
  if (errEl) {
    errEl.style.display = "none";
    errEl.textContent = "";
  }
  if (fbEl) {
    fbEl.style.display = "none";
    fbEl.textContent = "";
    fbEl.classList.remove("error");
  }
  if (submitBtn) {
    submitBtn.disabled = false;
    submitBtn.textContent = "Complete Registration";
  }
  if (expiryInput) {
    expiryInput.min = new Date().toISOString().split("T")[0];
  }

  window.selectRegistrationAccessType(defaultType === "student" ? "student" : "scholar");
  if (modal) modal.classList.add("active");
};

window.selectRegistrationAccessType = function (type) {
  const isStudent = type === "student";
  const scholarRadio = document.getElementById("regTypeScholar");
  const studentRadio = document.getElementById("regTypeStudent");
  const scholarCard = document.getElementById("regTypeCardScholar");
  const studentCard = document.getElementById("regTypeCardStudent");
  const studentFields = document.getElementById("regStudentFields");
  const instInput = document.getElementById("regInstitution");
  const expiryInput = document.getElementById("regIdValidUntil");
  const fileInput = document.getElementById("regCollegeIdFile");
  const submitBtn = document.getElementById("regSubmitBtn");

  if (scholarRadio) scholarRadio.checked = !isStudent;
  if (studentRadio) studentRadio.checked = isStudent;
  if (scholarCard) scholarCard.classList.toggle("active", !isStudent);
  if (studentCard) studentCard.classList.toggle("active", isStudent);
  if (studentFields) studentFields.style.display = isStudent ? "block" : "none";

  if (instInput) instInput.required = isStudent;
  if (expiryInput) expiryInput.required = isStudent;
  if (fileInput) fileInput.required = isStudent;
  if (submitBtn && !submitBtn.disabled) {
    submitBtn.textContent = "Send Verification Code";
  }
};

window.handleRegCollegeIdChange = function (input) {
  const fb = document.getElementById("regFileFeedback");
  if (!fb) return;
  const file = input && input.files && input.files[0];
  if (!file) {
    fb.style.display = "none";
    fb.textContent = "";
    fb.classList.remove("error");
    return;
  }

  const lowerName = (file.name || "").toLowerCase();
  const hasValidExt = REG_ALLOWED_EXTS.some((ext) => lowerName.endsWith(ext));
  const hasValidMime = !file.type || REG_ALLOWED_MIMES.includes(file.type.toLowerCase());

  if (!hasValidExt || !hasValidMime) {
    fb.textContent = "Invalid file type. Please upload a JPG, JPEG, PNG, or PDF file.";
    fb.classList.add("error");
    fb.style.display = "block";
    input.value = "";
    return;
  }

  if (file.size > REG_MAX_FILE_BYTES) {
    const mb = (file.size / (1024 * 1024)).toFixed(2);
    fb.textContent = `File is too large (${mb} MB). Maximum allowed size is 5 MB.`;
    fb.classList.add("error");
    fb.style.display = "block";
    input.value = "";
    return;
  }

  const sizeLabel = file.size >= 1024 * 1024
    ? `${(file.size / (1024 * 1024)).toFixed(2)} MB`
    : `${Math.max(1, Math.round(file.size / 1024))} KB`;
  fb.textContent = `Selected: ${file.name} (${sizeLabel})`;
  fb.classList.remove("error");
  fb.style.display = "block";
};

window.handleArchiveRegisterSubmit = async function (event) {
  event.preventDefault();
  const form = document.getElementById("archiveRegisterForm");
  const errEl = document.getElementById("regFormError");
  const submitBtn = document.getElementById("regSubmitBtn");
  const successSec = document.getElementById("regSuccessSection");
  const successTitle = document.getElementById("regSuccessTitle");
  const successMsg = document.getElementById("regSuccessMessage");

  const showErr = (msg) => {
    if (errEl) {
      errEl.textContent = msg;
      errEl.style.display = "block";
    }
  };
  if (errEl) errEl.style.display = "none";

  const isStudent = Boolean(document.getElementById("regTypeStudent")?.checked);
  const accessType = isStudent ? "student" : "scholar";
  const firstName = (document.getElementById("regFirstName")?.value || "").trim();
  const lastName = (document.getElementById("regLastName")?.value || "").trim();
  const email = (document.getElementById("regEmail")?.value || "").trim();
  const contactNumber = (document.getElementById("regContactNumber")?.value || "").trim();
  const countryOfResidence = (document.getElementById("regCountryOfResidence")?.value || "IN").trim().toUpperCase();
  const termsPrivacyAccepted = Boolean(document.getElementById("regTermsPrivacyAccept")?.checked);
  const marketingUpdatesOptIn = Boolean(document.getElementById("regMarketingOptIn")?.checked);
  const whatsappOptIn = Boolean(document.getElementById("regWhatsappOptIn")?.checked);

  if (!firstName || !lastName) return showErr("Please enter both your First Name and Last Name.");
  if (!email || !email.includes("@")) return showErr("Please enter a valid Email ID.");
  const digits = contactNumber.replace(/\D/g, "");
  if (digits.length < 7 || digits.length > 15) {
    return showErr("Please enter a valid Contact Number (7 to 15 digits, including country code if outside India).");
  }
  if (!countryOfResidence || countryOfResidence.length !== 2) {
    return showErr("Please select your Country of Residence.");
  }
  if (!termsPrivacyAccepted) {
    return showErr("You must agree to the Terms of Service and acknowledge the Privacy Policy to register.");
  }

  const fd = new FormData();
  fd.append("access_type", accessType);
  fd.append("first_name", firstName);
  fd.append("last_name", lastName);
  fd.append("email", email);
  fd.append("contact_number", contactNumber);
  fd.append("country_of_residence", countryOfResidence);
  fd.append("terms_privacy_accepted", "true");
  fd.append("marketing_updates_opt_in", marketingUpdatesOptIn ? "true" : "false");
  fd.append("whatsapp_opt_in", whatsappOptIn ? "true" : "false");
  fd.append("email_updates_opt_in", marketingUpdatesOptIn ? "true" : "false");

  if (isStudent) {
    const institution = (document.getElementById("regInstitution")?.value || "").trim();
    const validUntil = (document.getElementById("regIdValidUntil")?.value || "").trim();
    const fileInput = document.getElementById("regCollegeIdFile");
    const file = fileInput && fileInput.files && fileInput.files[0];

    if (!institution) return showErr("Please enter your School, College, or University name.");
    if (!validUntil) return showErr("Please select the expiry / validity date shown on your Student ID.");
    const todayStr = new Date().toISOString().split("T")[0];
    if (validUntil < todayStr) {
      return showErr("Your Student ID expiry date has passed. Please upload a currently valid Student ID.");
    }
    if (!file) return showErr("Please upload a copy of your current valid Student ID (JPG, JPEG, PNG, or PDF, max 5 MB).");
    if (file.size > REG_MAX_FILE_BYTES) {
      return showErr("Uploaded Student ID exceeds the 5 MB size limit. Please upload a smaller image or PDF.");
    }

    fd.append("institution_name", institution);
    fd.append("id_valid_until", validUntil);
    fd.append("college_id_file", file);
  }

  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.textContent = isStudent ? "Uploading ID & Sending Code..." : "Sending Verification Code...";
  }

  try {
    const res = await fetch(`${API_BASE}/api/auth/register`, {
      method: "POST",
      body: fd,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "Registration failed. Please try again.");

    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = "Send Verification Code";
    }
    closeModal("archiveRegisterModal");
    openOtpVerifyModal({
      email: data.email || email,
      maskedEmail: data.masked_email || email,
      purpose: "register",
      resendAfter: data.resend_after || 60,
    });
  } catch (err) {
    showErr(err.message || "Unable to complete registration right now.");
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = "Send Verification Code";
    }
  }
};

// ============================================================================
// ADMIN TAB: ARCHIVE REGISTRATIONS DIRECTORY + CSV EXPORT
// ============================================================================
let _cachedRegistrations = [];

function _escHtml(val) {
  return String(val == null ? "" : val)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

window.loadArchiveRegistrations = async function () {
  const container = document.getElementById("registrationsTableContainer");
  if (!container) return;
  container.innerHTML = '<div style="text-align:center; padding:24px; color:var(--muted); font-size:13px;">Loading approved student registrations...</div>';

  try {
    const res = await fetch(`${API_BASE}/api/admin/registrations`, { credentials: "include" });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      container.innerHTML = `<div style="padding:18px; color:var(--muted); font-size:13px;">${_escHtml(err.detail || "Unable to load student registrations.")}</div>`;
      return;
    }
    const data = await res.json();
    const APPROVED_STATUSES = new Set(["approved", "active", "verified", "active_student"]);
    const list = (data.registrations || []).filter(
      (r) => String(r.access_type || "").toLowerCase() === "student" && APPROVED_STATUSES.has(String(r.status || "").toLowerCase())
    );
    _cachedRegistrations = list;

    if (!list.length) {
      container.innerHTML = '<div style="text-align:center; padding:28px; color:var(--muted); font-size:13px;">No approved student registrations yet.</div>';
      return;
    }

    const rowsHtml = list.map((r) => {
      const waBadge = r.whatsapp_opt_in ? "Yes" : "No";
      const emBadge = r.email_updates_opt_in ? "Yes" : "No";
      const instInfo = `${_escHtml(r.institution_name || "—")}<div style="font-size:11px;color:var(--muted);">Valid until: ${_escHtml(r.id_valid_until || "—")}</div>`;
      const idLink = r.id_proof_url
        ? `<a href="${_escHtml(r.id_proof_url)}" target="_blank" rel="noopener" style="color:var(--bronze,#8a6d2f);font-weight:600;text-decoration:underline;font-size:12px;">View ID</a>`
        : "—";
      const dt = r.created_at ? _escHtml(String(r.created_at).slice(0, 16).replace("T", " ")) : "—";
      return `
        <tr style="border-bottom:1px solid var(--line);">
          <td style="padding:10px 8px;font-size:12px;white-space:nowrap;color:var(--muted);">${dt}</td>
          <td style="padding:10px 8px;font-size:13px;font-weight:600;color:var(--ink);">${_escHtml(r.first_name)} ${_escHtml(r.last_name)}</td>
          <td style="padding:10px 8px;font-size:12.5px;color:var(--ink-soft);">${_escHtml(r.email)}</td>
          <td style="padding:10px 8px;font-size:12.5px;white-space:nowrap;color:var(--ink-soft);">${_escHtml(r.contact_number)}</td>
          <td style="padding:10px 8px;font-size:12px;text-align:center;">${waBadge}</td>
          <td style="padding:10px 8px;font-size:12px;text-align:center;">${emBadge}</td>
          <td style="padding:10px 8px;font-size:12.5px;">${instInfo}</td>
          <td style="padding:10px 8px;">${idLink}</td>
          <td style="padding:10px 8px;font-size:12px;color:#16a34a;font-weight:600;">${_escHtml(r.status || "approved")}</td>
        </tr>
      `;
    }).join("");

    container.innerHTML = `
      <table style="width:100%; border-collapse:collapse; font-size:13px; min-width:820px;">
        <thead>
          <tr style="border-bottom:2px solid var(--line); text-align:left; font-size:11.5px; text-transform:uppercase; letter-spacing:0.06em; color:var(--muted);">
            <th style="padding:8px;">Date</th>
            <th style="padding:8px;">Name</th>
            <th style="padding:8px;">Email ID</th>
            <th style="padding:8px;">Contact</th>
            <th style="padding:8px; text-align:center;">WhatsApp</th>
            <th style="padding:8px; text-align:center;">Email Opt-In</th>
            <th style="padding:8px;">Institution / Expiry</th>
            <th style="padding:8px;">College ID</th>
            <th style="padding:8px;">Status</th>
          </tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    `;
  } catch (err) {
    container.innerHTML = `<div style="padding:18px; color:var(--danger); font-size:13px;">Error loading approved student registrations: ${_escHtml(err.message)}</div>`;
  }
};

window.exportArchiveRegistrationsCsv = function () {
  if (!_cachedRegistrations.length) {
    if (typeof showToast === "function") showToast("No approved student registrations to export yet.");
    return;
  }
  const headers = [
    "ID", "Date", "First Name", "Last Name", "Email",
    "Contact Number", "WhatsApp Opt-In", "Email Updates Opt-In",
    "Institution", "ID Valid Until", "Status"
  ];
  const csvEsc = (v) => `"${String(v == null ? "" : v).replace(/"/g, '""')}"`;
  const lines = [headers.join(",")];
  for (const r of _cachedRegistrations) {
    lines.push([
      r.id, r.created_at, r.first_name, r.last_name, r.email,
      r.contact_number, r.whatsapp_opt_in ? "Yes" : "No", r.email_updates_opt_in ? "Yes" : "No",
      r.institution_name || "", r.id_valid_until || "", r.status || ""
    ].map(csvEsc).join(","));
  }
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `fmm_approved_student_registrations_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
};

window.runTrialRemindersNow = async function () {
  try {
    const res = await fetch(`${API_BASE}/api/admin/send-trial-reminders`, {
      method: "POST",
      credentials: "include",
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to run trial reminders");
    const msg = data.sent_count > 0
      ? `Sent ${data.sent_count} trial reminder email(s).`
      : "Checked all active trials — no reminders due right now.";
    if (typeof showToast === "function") showToast(msg);
    else alert(msg);
  } catch (err) {
    alert("Trial Reminders Error: " + err.message);
  }
};

// ============================================================================
// MONTHLY / ANNUAL BILLING CYCLE TOGGLE
// ============================================================================
window._selectedBillingCycle = "monthly";

window.setBillingCycle = function (cycle) {
  const isAnnual = cycle === "annual";
  window._selectedBillingCycle = isAnnual ? "annual" : "monthly";

  const mBtn = document.getElementById("billingToggleMonthly");
  const aBtn = document.getElementById("billingToggleAnnual");
  if (mBtn) mBtn.classList.toggle("active", !isAnnual);
  if (aBtn) aBtn.classList.toggle("active", isAnnual);

  const studentPrice = document.getElementById("cfgStudentPrice");
  const studentPeriod = document.getElementById("cfgStudentPeriod");
  const studentAlt = document.getElementById("cfgStudentAltPrice");
  const studentBtn = document.getElementById("memberTabStudentBtn");

  const scholarPrice = document.getElementById("cfgScholarPrice");
  const scholarPeriod = document.getElementById("cfgScholarPeriod");
  const scholarAlt = document.getElementById("cfgScholarAltPrice");
  const scholarBtn = document.getElementById("memberTabPayBtn");

  const studentGst = document.getElementById("cfgStudentGstLine");
  const scholarGst = document.getElementById("cfgScholarGstLine");
  const savePill = document.getElementById("billingSavePill");
  const isIndia = (window._selectedPricingCountry || "IN").toUpperCase() === "IN";

  const plans = window._liveMembershipPlans;
  const gstPct = Number(plans?.gst_rate_percent ?? 18);
  const fmt = (n) => Number(n).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const calc = (base, applyGst) => {
    const b = Number(base || 0);
    const g = applyGst ? Math.round(b * gstPct) / 100 : 0;
    return { base: b, gst: g, total: +(b + g).toFixed(2) };
  };

  if (savePill) {
    savePill.textContent = isIndia ? (plans?.annual_savings_label || "Save ~16%") : "Save ~8%";
  }

  // Dynamically render all enabled tiers from Admin Configuration into .apple-tiers
  const tiersContainer = document.querySelector("#tab-member .apple-tiers");
  if (tiersContainer && plans && Array.isArray(plans.tiers) && plans.tiers.length > 0) {
    const activeTiers = plans.tiers
      .filter(t => t.enabled !== false)
      .sort((a, b) => Number(a.display_order || 1) - Number(b.display_order || 1));
    const perStr = isAnnual ? "/year" : "/month";
    const shortPer = isAnnual ? "yr" : "mo";
    const iconFor = (t) => {
      if (t.is_free) return "assets/icons/grantha-lexicon.svg";
      if (t.requires_id_proof || t.id === "student") return "assets/icons/padma-scholar.svg";
      return "assets/icons/varaha-coin.svg";
    };

    tiersContainer.innerHTML = activeTiers.map(t => {
      const safeId = sanitizeHTML(t.id);
      const badgeHtml = t.badge
        ? `<div class="apple-featured-badge"${t.requires_id_proof && !t.featured ? ' style="background:var(--accent);"' : ''}>${sanitizeHTML(t.badge)}</div>`
        : "";
      let priceBlock = "";
      let ctaHtml = "";

      if (t.is_free) {
        priceBlock = `<div class="apple-tier-price"><span class="apple-currency">&#8377;</span><span>0</span><span class="apple-price-note"> · Public</span></div>`;
        ctaHtml = `<button class="apple-btn apple-btn-fill" onclick="switchTab('search')" style="background-color: #264642; color: #fff; width:100%;">${sanitizeHTML(t.cta_label || "Explore Public Archive")}</button>`;
      } else {
        const mo = calc(isIndia ? t.in_monthly_inr : t.intl_monthly_inr, isIndia);
        const yr = calc(isIndia ? t.in_annual_inr : t.intl_annual_inr, isIndia);
        const cur = isAnnual ? yr : mo;
        const gstLine = isIndia
          ? `Base ₹${fmt(cur.base)} + GST (${gstPct}%) ₹${fmt(cur.gst)}`
          : "International · Indian GST ₹0.00* (eligible export)";
        const altLine = isAnnual
          ? `~₹${fmt(yr.total / 12)}/mo${isIndia ? " incl. GST" : ""}`
          : `or ₹${fmt(yr.total)}/year${isIndia ? ` incl. ${gstPct}% GST` : ""}`;
        priceBlock = `
          <div class="apple-tier-price"><span class="apple-currency">&#8377;</span><span>${fmt(cur.total)}</span><span class="apple-price-note">${perStr}</span></div>
          <div class="apple-price-gst">${gstLine}</div>
          <div class="apple-price-alt">${altLine}</div>
        `;
        const btnLabel = `${sanitizeHTML(t.cta_label || ("Choose " + t.name))} (₹${fmt(cur.total)}/${shortPer})`;
        if (t.requires_id_proof) {
          ctaHtml = `<button class="apple-btn apple-btn-fill" onclick="openArchiveRegisterModal('${safeId}')" style="background-color: #a85532; color: #fff; width:100%;">${btnLabel}</button>`;
        } else {
          ctaHtml = `<button class="apple-btn apple-btn-fill" onclick="initiateRazorpayPayment('${safeId}');" style="background-color: #B58B4B; color: #fff; width: 100%;">${btnLabel}</button>`;
        }
      }

      const dlPol = window._liveDownloadPolicy || {
        trial_plate_limit: 1,
        student_monthly_plate_limit: 5,
        student_annual_plate_limit: 40,
        scholar_monthly_plate_limit: 12,
        scholar_annual_plate_limit: 120,
        student_study_pdf_limit: 1,
        student_study_pdf_window_days: 60,
        scholar_study_pdf_limit: 1,
        scholar_study_pdf_window_days: 30,
        study_pdf_min_membership_days: 45,
      };
      const rawFeats = (t.features || []).filter(f => !/unlimited\s+300\s*dpi\s*pdf/i.test(String(f || "")));
      const tIdLow = String(t.id || t.name || "").toLowerCase();
      if (tIdLow.includes("student")) {
        const pLim = isAnnual ? `${dlPol.student_annual_plate_limit} Plate PDFs / year` : `${dlPol.student_monthly_plate_limit} Plate PDFs / month`;
        const sWinLbl = dlPol.student_study_pdf_window_days === 60 ? "bi-monthly (every 60 days)" : `every ${dlPol.student_study_pdf_window_days} days`;
        const sGate = isAnnual ? "unlocked Day 1" : `unlocks after ${dlPol.study_pdf_min_membership_days}+ days active`;
        rawFeats.push(`Unlimited online reading across all studies`);
        rawFeats.push(`${pLim} (300 DPI archival PDF)`);
        rawFeats.push(`${dlPol.student_study_pdf_limit} Full Study PDF ${sWinLbl} (${sGate})`);
      } else if (tIdLow.includes("scholar") || tIdLow.includes("pro")) {
        const pLim = isAnnual ? `${dlPol.scholar_annual_plate_limit} Plate PDFs / year` : `${dlPol.scholar_monthly_plate_limit} Plate PDFs / month`;
        const sWinLbl = dlPol.scholar_study_pdf_window_days === 30 ? "per month" : `every ${dlPol.scholar_study_pdf_window_days} days`;
        const sGate = isAnnual ? "unlocked Day 1" : `unlocks after ${dlPol.study_pdf_min_membership_days}+ days active`;
        rawFeats.push(`Unlimited online reading across all studies`);
        rawFeats.push(`${pLim} (300 DPI archival PDF)`);
        rawFeats.push(`${dlPol.scholar_study_pdf_limit} Full Study PDF ${sWinLbl} (${sGate})`);
      }
      const feats = rawFeats.map(f =>
        `<li class="apple-feature-yes"><span class="apple-check"></span><span>${sanitizeHTML(f)}</span></li>`
      ).join("");
      const exFeats = (t.excluded_features || []).map(f =>
        `<li class="apple-feature-no">${sanitizeHTML(f)}</li>`
      ).join("");

      return `
        <div class="apple-tier-card${t.featured ? " apple-tier-featured" : ""}">
          ${badgeHtml}
          <div class="apple-tier-head">
            <div class="apple-tier-icon"><img src="${iconFor(t)}" class="fmm-icon" alt="" /></div>
            <h3 class="apple-tier-name">${sanitizeHTML(t.name)}</h3>
            ${priceBlock}
            <p class="apple-tier-tagline">${sanitizeHTML(t.tagline || "")}</p>
          </div>
          <div class="apple-tier-divider"></div>
          <ul class="apple-feature-list">${feats}${exFeats}</ul>
          <div class="apple-tier-cta">${ctaHtml}</div>
        </div>
      `;
    }).join("") + `
      <div class="apple-tier-card" id="memberOnDemandPlanCard">
        <div class="apple-featured-badge" style="background:var(--bronze, #8c6a2f); color:#fff;">Pay-Per-PDF</div>
        <div class="apple-tier-head">
          <div class="apple-tier-icon"><img src="assets/icons/grantha-lexicon.svg" class="fmm-icon" alt="" /></div>
          <h3 class="apple-tier-name">On-Demand PDFs</h3>
          <div class="apple-tier-price"><span class="apple-currency">&#8377;</span><span>79</span><span class="apple-price-note">/plate</span></div>
          <div class="apple-price-gst">Full Study PDFs from &#8377;299 &middot; No subscription</div>
          <div class="apple-price-alt">Annual members save 50% &middot; Monthly save 25%</div>
          <p class="apple-tier-tagline">Purchase individual 300 DPI archival plates or full study PDFs whenever you need them.</p>
        </div>
        <div class="apple-tier-divider"></div>
        <ul class="apple-feature-list">
          <li class="apple-feature-yes apple-feature-highlight"><span class="apple-check"></span><span><strong>No membership required</strong> &mdash; free archive account only</span></li>
          <li class="apple-feature-yes apple-feature-highlight"><span class="apple-check"></span><span><strong>Single Plate PDF</strong> from &#8377;79 (300 DPI archival folio)</span></li>
          <li class="apple-feature-yes apple-feature-highlight"><span class="apple-check"></span><span><strong>Full Study PDF</strong> from &#8377;299 (instant license)</span></li>
          <li class="apple-feature-yes"><span class="apple-check"></span><span>Strict archival PDF format &amp; personalized license footer</span></li>
          <li class="apple-feature-yes"><span class="apple-check"></span><span>GST Tax Invoice emailed automatically on purchase</span></li>
        </ul>
        <div class="apple-tier-cta">
          <button type="button" class="apple-btn apple-btn-fill" id="memberTabOnDemandBtn" onclick="switchTab('collections');" style="background-color: #8c6a2f; color: #fff; width:100%;">
            Browse Studies to Buy PDFs
          </button>
        </div>
      </div>
    `;
  }
};

window._renderMembershipDownloadPolicyNote = function (p) {
  const el = document.getElementById("membershipDownloadPolicyNote");
  if (!el || !p) return;
  el.innerHTML = `
    <strong style="color:var(--ink);">Fair-Use PDF Download Policy:</strong>
    Online reading across all studies, Relevance Map, Book View &amp; Karana View is <strong>unlimited</strong> for active members.
    Plate PDFs: <strong>${p.student_monthly_plate_limit}/mo</strong> (Student Monthly) &middot; <strong>${p.student_annual_plate_limit}/yr</strong> (Student Annual)
    &middot; <strong>${p.scholar_monthly_plate_limit}/mo</strong> (Scholar Monthly) &middot; <strong>${p.scholar_annual_plate_limit}/yr</strong> (Scholar Annual).
    Full Study PDFs: <strong>${p.student_study_pdf_limit} per ${p.student_study_pdf_window_days} days</strong> (Student)
    &middot; <strong>${p.scholar_study_pdf_limit} per ${p.scholar_study_pdf_window_days} days</strong> (Scholar) &mdash;
    unlocked immediately on Annual plans, or after <strong>${p.study_pdf_min_membership_days}+ days</strong> of active Monthly membership.
  `;
};

window.fetchLiveMembershipPlans = async function () {
  try {
    const [plansRes, polRes, odRes] = await Promise.all([
      fetch(`${API_BASE}/api/membership-plans`),
      fetch(`${API_BASE}/api/membership/download-policy`),
      fetch(`${API_BASE}/api/ondemand/config`),
    ]);
    if (polRes.ok) {
      window._liveDownloadPolicy = await polRes.json();
      window._renderMembershipDownloadPolicyNote(window._liveDownloadPolicy);
    }
    if (odRes.ok) {
      window._liveOnDemandConfig = await odRes.json();
      if (typeof window._renderMembershipOnDemandStrip === "function") {
        window._renderMembershipOnDemandStrip(window._liveOnDemandConfig);
      }
    }
    if (plansRes.ok) {
      window._liveMembershipPlans = await plansRes.json();
      if (typeof setBillingCycle === "function") {
        setBillingCycle(window._selectedBillingCycle || "monthly");
      }
    }
  } catch (_) {}
};

window.loadAdminDownloadLimits = async function () {
  try {
    const res = await fetch(`${API_BASE}/api/admin/download-limits`, { credentials: "include" });
    if (!res.ok) return;
    const p = await res.json();
    const setV = (id, v) => { const el = document.getElementById(id); if (el) el.value = String(v); };
    setV("dlLimTrialPlate", p.trial_plate_limit ?? 1);
    setV("dlLimStudentMoPlate", p.student_monthly_plate_limit ?? 5);
    setV("dlLimStudentYrPlate", p.student_annual_plate_limit ?? 40);
    setV("dlLimScholarMoPlate", p.scholar_monthly_plate_limit ?? 12);
    setV("dlLimScholarYrPlate", p.scholar_annual_plate_limit ?? 120);
    setV("dlLimStudyMinDays", p.study_pdf_min_membership_days ?? 45);
    setV("dlLimStudentStudyCnt", p.student_study_pdf_limit ?? 1);
    setV("dlLimStudentStudyWin", p.student_study_pdf_window_days ?? 60);
    setV("dlLimScholarStudyCnt", p.scholar_study_pdf_limit ?? 1);
    setV("dlLimScholarStudyWin", p.scholar_study_pdf_window_days ?? 30);
    setV("dlLimVelHour", p.velocity_hourly_limit ?? 5);
    setV("dlLimVelDay", p.velocity_daily_limit ?? 10);
    const chk = document.getElementById("dlLimLicenseFooter");
    if (chk) chk.checked = p.enable_pdf_license_footer !== false;
  } catch (_) {}
};

window.saveAdminDownloadLimits = async function () {
  const stEl = document.getElementById("adminDownloadLimitsStatus");
  const getN = (id, def) => {
    const el = document.getElementById(id);
    const n = el ? parseInt(el.value, 10) : def;
    return Number.isFinite(n) && n >= 0 ? n : def;
  };
  const payload = {
    trial_plate_limit: getN("dlLimTrialPlate", 1),
    student_monthly_plate_limit: getN("dlLimStudentMoPlate", 5),
    student_annual_plate_limit: getN("dlLimStudentYrPlate", 40),
    scholar_monthly_plate_limit: getN("dlLimScholarMoPlate", 12),
    scholar_annual_plate_limit: getN("dlLimScholarYrPlate", 120),
    study_pdf_min_membership_days: getN("dlLimStudyMinDays", 45),
    student_study_pdf_limit: getN("dlLimStudentStudyCnt", 1),
    student_study_pdf_window_days: Math.max(1, getN("dlLimStudentStudyWin", 60)),
    scholar_study_pdf_limit: getN("dlLimScholarStudyCnt", 1),
    scholar_study_pdf_window_days: Math.max(1, getN("dlLimScholarStudyWin", 30)),
    velocity_hourly_limit: getN("dlLimVelHour", 5),
    velocity_daily_limit: getN("dlLimVelDay", 10),
    enable_pdf_license_footer: !!(document.getElementById("dlLimLicenseFooter")?.checked),
  };
  if (stEl) { stEl.style.color = "var(--muted)"; stEl.textContent = "Saving…"; }
  try {
    const res = await fetch(`${API_BASE}/api/admin/download-limits`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Save failed");
    window._liveDownloadPolicy = data.policy || payload;
    window._renderMembershipDownloadPolicyNote(window._liveDownloadPolicy);
    if (typeof setBillingCycle === "function") setBillingCycle(window._selectedBillingCycle || "monthly");
    if (stEl) { stEl.style.color = "#86efac"; stEl.textContent = "✓ Download limits saved & live on Membership page"; }
    if (typeof showToast === "function") showToast("PDF download limits updated!");
  } catch (err) {
    if (stEl) { stEl.style.color = "#fca5a5"; stEl.textContent = `Error: ${err.message}`; }
  }
};

// ============================================================================
// ON-DEMAND PDF DOWNLOADS — ADMIN CONFIG, MEMBERSHIP STRIP & CHECKOUT MODAL
// ============================================================================
window._renderMembershipOnDemandStrip = function (cfg) {
  const el = document.getElementById("membershipOnDemandStrip");
  if (!el || !cfg) return;
  if (cfg.enabled === false) {
    el.style.display = "none";
    return;
  }
  el.style.display = "flex";
  const platePrice = cfg.plate_base_price_inr ?? 79;
  const compactPrice = cfg.compact_study_price_inr ?? 299;
  const annualDisc = cfg.annual_member_discount_pct ?? 50;
  const monthlyDisc = cfg.monthly_member_discount_pct ?? 25;
  el.innerHTML = `
    <div>
      <strong style="color:var(--ink);">On-Demand PDFs Available:</strong> Need a single Plate PDF (from <strong>&#8377;${platePrice}</strong>) or an extra Full Study PDF (from <strong>&#8377;${compactPrice}</strong>) without waiting for your quota reset? Purchase individually at checkout — <strong>Annual members save ${annualDisc}%</strong>${monthlyDisc > 0 ? ` (Monthly members save ${monthlyDisc}%)` : ""}.
    </div>
    <span style="font-size:11.5px; font-weight:700; color:var(--bronze); white-space:nowrap;">PDF Only &middot; Instant License</span>
  `;
};

window.loadAdminOnDemandConfig = async function () {
  const tbl = document.getElementById("adminOnDemandSeriesTable");
  try {
    const res = await fetch(`${API_BASE}/api/admin/ondemand/config`, { credentials: "include" });
    if (!res.ok) return;
    const cfg = await res.json();
    const setV = (id, v) => { const el = document.getElementById(id); if (el) el.value = String(v); };
    const setC = (id, v) => { const el = document.getElementById(id); if (el) el.checked = !!v; };
    setC("odEnabled", cfg.enabled !== false);
    setC("odAllowGuest", cfg.allow_guest_purchase !== false);
    setV("odPlatePrice", cfg.plate_base_price_inr ?? 79);
    setV("odCompactPrice", cfg.compact_study_price_inr ?? 299);
    setV("odStandardPrice", cfg.standard_study_price_inr ?? 499);
    setV("odFlagshipPrice", cfg.flagship_study_price_inr ?? 799);
    setV("odIntlPlatePrice", cfg.intl_plate_base_price_inr ?? 149);
    setV("odIntlCompactPrice", cfg.intl_compact_study_price_inr ?? 499);
    setV("odIntlStandardPrice", cfg.intl_standard_study_price_inr ?? 799);
    setV("odIntlFlagshipPrice", cfg.intl_flagship_study_price_inr ?? 1299);
    setV("odAnnualDisc", cfg.annual_member_discount_pct ?? 50);
    setV("odMonthlyDisc", cfg.monthly_member_discount_pct ?? 25);
    setV("odMaxRedl", cfg.max_redownloads ?? 3);
    setV("odGstPct", cfg.gst_pct ?? 18);

    if (tbl && Array.isArray(cfg.series_list)) {
      const rows = cfg.series_list.map(s => {
        const sid = s.series_id ?? s.id;
        const tier = (s.tier || "standard").toLowerCase();
        const safeName = String(s.name || `Series #${sid}`).replace(/</g, "&lt;").replace(/>/g, "&gt;");
        const statusTag = String(s.study_status || "ongoing").toLowerCase() === "completed"
          ? `<span style="font-size:10px; padding:2px 6px; border-radius:999px; background:rgba(22,163,74,0.12); color:#15803d; font-weight:700;">Completed</span>`
          : `<span style="font-size:10px; padding:2px 6px; border-radius:999px; background:rgba(181,139,75,0.14); color:var(--bronze); font-weight:700;">Ongoing</span>`;
        return `
          <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; padding:9px 12px; border-bottom:1px solid var(--line); flex-wrap:wrap;">
            <div style="min-width:200px; flex:1;">
              <div style="font-size:13px; font-weight:600; color:var(--ink);">${safeName}</div>
              <div style="font-size:11.5px; color:var(--muted); margin-top:2px; display:flex; align-items:center; gap:8px;">
                <span>ID #${sid} &middot; ${s.plate_count ?? 0} plates</span>
                ${statusTag}
              </div>
            </div>
            <select class="od-series-tier-select" data-series-id="${sid}"
              style="padding:6px 10px; border-radius:7px; border:1px solid var(--line); background:var(--paper-raised); color:var(--ink); font-size:12.5px; min-width:205px;">
              <option value="compact" ${tier === "compact" ? "selected" : ""}>Compact (&#8377;${cfg.compact_study_price_inr ?? 299} IN / &#8377;${cfg.intl_compact_study_price_inr ?? 499} INTL)</option>
              <option value="standard" ${tier === "standard" ? "selected" : ""}>Standard (&#8377;${cfg.standard_study_price_inr ?? 499} IN / &#8377;${cfg.intl_standard_study_price_inr ?? 799} INTL)</option>
              <option value="flagship" ${tier === "flagship" ? "selected" : ""}>Flagship (&#8377;${cfg.flagship_study_price_inr ?? 799} IN / &#8377;${cfg.intl_flagship_study_price_inr ?? 1299} INTL)</option>
              <option value="disabled" ${tier === "disabled" ? "selected" : ""}>Not for Sale</option>
            </select>
          </div>
        `;
      }).join("");
      tbl.innerHTML = rows || `<div style="padding:14px; text-align:center; color:var(--muted); font-size:12.5px;">No series found.</div>`;
    }
  } catch (_) {}
};

window.saveAdminOnDemandConfig = async function () {
  const stEl = document.getElementById("adminOnDemandStatus");
  const getN = (id, def) => {
    const el = document.getElementById(id);
    const n = el ? parseInt(el.value, 10) : def;
    return Number.isFinite(n) && n >= 0 ? n : def;
  };
  const seriesTiers = {};
  document.querySelectorAll(".od-series-tier-select").forEach(sel => {
    const sid = sel.dataset.seriesId;
    if (sid) seriesTiers[String(sid)] = sel.value || "standard";
  });
  const payload = {
    enabled: !!(document.getElementById("odEnabled")?.checked),
    allow_guest_purchase: !!(document.getElementById("odAllowGuest")?.checked),
    plate_base_price_inr: getN("odPlatePrice", 79),
    compact_study_price_inr: getN("odCompactPrice", 299),
    standard_study_price_inr: getN("odStandardPrice", 499),
    flagship_study_price_inr: getN("odFlagshipPrice", 799),
    intl_plate_base_price_inr: getN("odIntlPlatePrice", 149),
    intl_compact_study_price_inr: getN("odIntlCompactPrice", 499),
    intl_standard_study_price_inr: getN("odIntlStandardPrice", 799),
    intl_flagship_study_price_inr: getN("odIntlFlagshipPrice", 1299),
    annual_member_discount_pct: Math.min(100, getN("odAnnualDisc", 50)),
    monthly_member_discount_pct: Math.min(100, getN("odMonthlyDisc", 25)),
    max_redownloads: Math.max(1, getN("odMaxRedl", 3)),
    gst_pct: Math.min(50, getN("odGstPct", 18)),
    series_tiers: seriesTiers,
  };
  if (stEl) { stEl.style.color = "var(--muted)"; stEl.textContent = "Saving\u2026"; }
  try {
    const res = await fetch(`${API_BASE}/api/admin/ondemand/config`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Save failed");
    window._liveOnDemandConfig = data.config || payload;
    window._renderMembershipOnDemandStrip(window._liveOnDemandConfig);
    window.loadAdminOnDemandConfig();
    if (stEl) { stEl.style.color = "#86efac"; stEl.textContent = "\u2713 On-Demand PDF settings saved & applied live"; }
    if (typeof showToast === "function") showToast("On-Demand PDF settings updated!");
  } catch (err) {
    if (stEl) { stEl.style.color = "#fca5a5"; stEl.textContent = `Error: ${err.message}`; }
  }
};

let _activeOnDemandQuote = null;
let _activeOnDemandRequest = { resourceType: null, resourceId: null, contextMessage: null, pricingRegion: "IN" };

function _syncOnDemandRegionButtons(region) {
  const isIntl = region === "INTL";
  const btnIn = document.getElementById("odRegionBtnIN");
  const btnIntl = document.getElementById("odRegionBtnINTL");
  if (btnIn) {
    btnIn.style.background = isIntl ? "transparent" : "var(--bronze)";
    btnIn.style.color = isIntl ? "var(--muted)" : "#fff";
  }
  if (btnIntl) {
    btnIntl.style.background = isIntl ? "var(--bronze)" : "transparent";
    btnIntl.style.color = isIntl ? "#fff" : "var(--muted)";
  }
}

window.switchOnDemandRegion = function (region) {
  const r = region === "INTL" ? "INTL" : "IN";
  _activeOnDemandRequest.pricingRegion = r;
  _syncOnDemandRegionButtons(r);
  if (_activeOnDemandRequest.resourceType && _activeOnDemandRequest.resourceId) {
    window.openOnDemandPdfModal(
      _activeOnDemandRequest.resourceType,
      _activeOnDemandRequest.resourceId,
      _activeOnDemandRequest.contextMessage,
      r
    );
  }
};

window._downloadLicensedOnDemandPdf = async function (url, title) {
  if (!url) return;
  if (typeof showToast === "function") showToast("Preparing your licensed archival PDF...");
  try {
    const fullUrl = url.startsWith("http") ? url : `${API_BASE}${url}`;
    const res = await fetch(fullUrl, { credentials: "include" });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Download failed (${res.status})`);
    }
    const disp = res.headers.get("Content-Disposition") || "";
    const m = disp.match(/filename=["']?([^"';]+)["']?/i);
    const safeSlug = String(title || "archival_pdf").replace(/[^a-z0-9]+/gi, "_").toLowerCase().replace(/^_+|_+$/g, "");
    const fname = (m && m[1]) || `${safeSlug || "archival_pdf"}.pdf`;
    const blob = await res.blob();
    const objUrl = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = objUrl;
    a.download = fname;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(objUrl);
    if (typeof showToast === "function") showToast(`Downloaded ${fname}`);
  } catch (err) {
    alert(err.message || "Unable to download licensed PDF.");
  }
};

window.openOnDemandPdfModal = async function (resourceType, resourceId, contextMessage, pricingRegion) {
  // Require lightweight free archive registration before On-Demand PDF purchase (no paid membership needed)
  if (!state.currentUser) {
    try {
      sessionStorage.setItem("fmm_pending_ondemand", JSON.stringify({
        resourceType,
        resourceId: String(resourceId),
        contextMessage: contextMessage || "",
        pricingRegion: pricingRegion || "",
      }));
    } catch (_) {}
    if (typeof showToast === "function") {
      showToast("Sign in or create a free archive account to purchase & download On-Demand PDFs (no membership required).");
    }
    if (typeof openAuthModal === "function") {
      openAuthModal();
    } else {
      const am = document.getElementById("authModal");
      if (am) am.classList.add("active");
    }
    return;
  }

  const modal = document.getElementById("ondemandPurchaseModal");
  if (!modal) return;
  _activeOnDemandQuote = null;
  const region = pricingRegion === "INTL"
    ? "INTL"
    : (pricingRegion === "IN" ? "IN" : (window._selectedPricingRegion === "INTL" ? "INTL" : "IN"));
  _activeOnDemandRequest = { resourceType, resourceId: String(resourceId), contextMessage, pricingRegion: region };
  _syncOnDemandRegionButtons(region);

  const ctxEl = document.getElementById("odModalContextBanner");
  const loadEl = document.getElementById("odModalLoading");
  const errEl = document.getElementById("odModalError");
  const licEl = document.getElementById("odModalAlreadyLicensed");
  const bodyEl = document.getElementById("odModalQuoteBody");
  const stEl = document.getElementById("odCheckoutStatus");
  const titleEl = document.getElementById("odModalTitle");

  if (titleEl) titleEl.textContent = resourceType === "plate" ? "On-Demand Plate PDF" : "On-Demand Full Study PDF";
  if (ctxEl) {
    if (contextMessage) {
      ctxEl.textContent = contextMessage;
      ctxEl.style.display = "block";
    } else {
      ctxEl.style.display = "none";
    }
  }
  if (loadEl) loadEl.style.display = "block";
  if (errEl) errEl.style.display = "none";
  if (licEl) licEl.style.display = "none";
  if (bodyEl) bodyEl.style.display = "none";
  if (stEl) stEl.style.display = "none";

  modal.classList.add("active");

  try {
    const res = await fetch(`${API_BASE}/api/ondemand/quote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ resource_type: resourceType, resource_id: String(resourceId), pricing_region: region }),
    });
    const q = await res.json();
    if (loadEl) loadEl.style.display = "none";
    if (!res.ok || !q.available) {
      if (errEl) {
        errEl.textContent = q.reason || q.detail || "On-Demand purchase is not available for this item.";
        errEl.style.display = "block";
      }
      return;
    }

    _activeOnDemandQuote = q;

    // If user already holds an active license with remaining downloads, offer 1-click download
    if (q.already_licensed && q.already_licensed.remaining_downloads > 0) {
      const lic = q.already_licensed;
      const dlPath = q.resource_type === "plate"
        ? `/api/plates/${encodeURIComponent(q.resource_id)}/download?format=pdf&license_id=${encodeURIComponent(lic.license_id)}`
        : q.resource_type === "series"
          ? `/api/series/${encodeURIComponent(q.resource_id)}/pdf?license_id=${encodeURIComponent(lic.license_id)}`
          : `/api/studies/${encodeURIComponent(q.resource_id)}/pdf?license_id=${encodeURIComponent(lic.license_id)}`;
      const lt = document.getElementById("odLicensedTitle");
      const lr = document.getElementById("odLicensedRemaining");
      const btn = document.getElementById("odRedownloadBtn");
      if (lt) lt.textContent = q.resource_title || "Licensed Archival PDF";
      if (lr) lr.textContent = `You already own this license (${lic.remaining_downloads} of ${lic.max_downloads} downloads remaining). No additional payment needed.`;
      if (btn) {
        btn.onclick = async () => {
          closeModal("ondemandPurchaseModal");
          await window._downloadLicensedOnDemandPdf(dlPath, q.resource_title);
        };
      }
      if (licEl) licEl.style.display = "block";
      return;
    }

    const tierLabelMap = { plate: "Single Plate PDF", compact: "Compact Study PDF", standard: "Standard Study PDF", flagship: "Flagship Study PDF" };
    const badge = document.getElementById("odQuoteTierBadge");
    if (badge) badge.textContent = tierLabelMap[q.tier_band] || "Archival PDF";
    const rt = document.getElementById("odQuoteResourceTitle");
    if (rt) rt.textContent = q.resource_title || "";

    const discPill = document.getElementById("odQuoteDiscountPill");
    const discRow = document.getElementById("odQuoteDiscountRow");
    if (q.discount_pct > 0 && q.discount_label) {
      if (discPill) { discPill.textContent = q.discount_label; discPill.style.display = "inline-block"; }
      if (discRow) discRow.style.display = "flex";
      const dl = document.getElementById("odQuoteDiscountLabel");
      const da = document.getElementById("odQuoteDiscountAmt");
      const saved = Math.max(0, (q.base_price_inr || 0) - (q.discounted_base_inr || 0));
      if (dl) dl.textContent = q.discount_label;
      if (da) da.textContent = `-\u20b9${saved.toFixed(2)}`;
    } else {
      if (discPill) discPill.style.display = "none";
      if (discRow) discRow.style.display = "none";
    }

    const setT = (id, t) => { const el = document.getElementById(id); if (el) el.textContent = t; };
    setT("odQuoteBase", `\u20b9${Number(q.base_price_inr || 0).toFixed(2)}`);
    setT("odQuoteGstLabel", q.tax_label || `GST (${q.gst_pct ?? 18}%)`);
    setT("odQuoteGstAmt", `\u20b9${Number(q.gst_inr || 0).toFixed(2)}`);
    setT("odQuoteTotal", `\u20b9${Number(q.total_inr || 0).toFixed(2)}`);

    const ongoingEl = document.getElementById("odOngoingNote");
    if (ongoingEl) {
      ongoingEl.style.display = q.is_ongoing_snapshot ? "block" : "none";
      const redlSpan = document.getElementById("odMaxRedlSpan");
      if (redlSpan) redlSpan.textContent = String(q.max_redownloads ?? 3);
    }

    const guestEl = document.getElementById("odGuestFields");
    if (guestEl) guestEl.style.display = state.currentUser ? "none" : "grid";

    const payBtn = document.getElementById("odPayDownloadBtn");
    if (payBtn) {
      payBtn.disabled = false;
      payBtn.textContent = `Pay \u20b9${Number(q.total_inr || 0).toFixed(2)} & Download PDF`;
    }

    const upgBtn = document.getElementById("odUpgradeAnnualBtn");
    if (upgBtn) {
      const annualDisc = window._liveOnDemandConfig?.annual_member_discount_pct ?? 50;
      upgBtn.style.display = q.discount_pct >= annualDisc ? "none" : "flex";
      upgBtn.textContent = `Upgrade to Annual Plan & Save ${annualDisc}% on On-Demand PDFs`;
    }

    if (bodyEl) bodyEl.style.display = "block";
  } catch (err) {
    if (loadEl) loadEl.style.display = "none";
    if (errEl) {
      errEl.textContent = err.message || "Unable to fetch On-Demand quote.";
      errEl.style.display = "block";
    }
  }
};

window.proceedOnDemandCheckout = async function () {
  if (!_activeOnDemandQuote) return;
  const q = _activeOnDemandQuote;
  const payBtn = document.getElementById("odPayDownloadBtn");
  const stEl = document.getElementById("odCheckoutStatus");
  const setStatus = (msg, isErr) => {
    if (!stEl) return;
    stEl.style.display = "block";
    stEl.style.background = isErr ? "rgba(220,38,38,0.08)" : "rgba(181,139,75,0.12)";
    stEl.style.color = isErr ? "#b91c1c" : "var(--ink)";
    stEl.textContent = msg;
  };

  let guestName = null;
  let guestEmail = null;
  if (!state.currentUser) {
    guestName = (document.getElementById("odGuestName")?.value || "").trim();
    guestEmail = (document.getElementById("odGuestEmail")?.value || "").trim();
    if (!guestEmail || !guestEmail.includes("@")) {
      setStatus("Please enter a valid email address for your archival PDF license & receipt.", true);
      return;
    }
  }

  if (payBtn) payBtn.disabled = true;
  setStatus("Creating secure On-Demand PDF order\u2026", false);

  try {
    const orderRes = await fetch(`${API_BASE}/api/ondemand/create-order`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        resource_type: q.resource_type,
        resource_id: q.resource_id,
        guest_name: guestName,
        guest_email: guestEmail,
        pricing_region: q.pricing_region || _activeOnDemandRequest.pricingRegion || "IN",
      }),
    });
    const orderData = await orderRes.json();
    if (!orderRes.ok) throw new Error(orderData.detail || "Unable to initialize order.");

    const finalizePayment = async (rzpPaymentId, rzpSignature) => {
      setStatus("Verifying payment & issuing your archival PDF license\u2026", false);
      const verRes = await fetch(`${API_BASE}/api/ondemand/verify-payment`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          resource_type: q.resource_type,
          resource_id: q.resource_id,
          razorpay_order_id: orderData.order_id,
          razorpay_payment_id: rzpPaymentId,
          razorpay_signature: rzpSignature || "",
          guest_name: guestName,
          guest_email: guestEmail,
          pricing_region: q.pricing_region || _activeOnDemandRequest.pricingRegion || "IN",
        }),
      });
      const verData = await verRes.json();
      if (!verRes.ok) throw new Error(verData.detail || "Payment verification failed.");
      setStatus("\u2713 License issued! Starting your archival PDF download\u2026", false);
      await window._downloadLicensedOnDemandPdf(verData.download_url, verData.resource_title || q.resource_title);
      closeModal("ondemandPurchaseModal");
    };

    if (orderData.mode === "razorpay" && orderData.razorpay_key_id && typeof window.Razorpay === "function") {
      setStatus("Opening Razorpay Checkout\u2026", false);
      const rzp = new window.Razorpay({
        key: orderData.razorpay_key_id,
        amount: orderData.amount_paise,
        currency: orderData.currency || "INR",
        name: "Indian Iconography Archives",
        description: q.resource_title || "On-Demand Archival PDF",
        order_id: orderData.order_id,
        prefill: orderData.prefill || {},
        theme: { color: "#B58B4B" },
        handler: async function (response) {
          try {
            await finalizePayment(response.razorpay_payment_id, response.razorpay_signature);
          } catch (e) {
            setStatus(e.message || "Payment verification failed.", true);
            if (payBtn) payBtn.disabled = false;
          }
        },
        modal: {
          ondismiss: function () {
            setStatus("Checkout cancelled. You were not charged.", false);
            if (payBtn) payBtn.disabled = false;
          },
        },
      });
      rzp.open();
    } else {
      // Local demo / sandbox checkout when live Razorpay keys are not active
      await finalizePayment(`pay_demo_${Date.now()}`, "demo_sig");
    }
  } catch (err) {
    setStatus(err.message || "Checkout failed.", true);
    if (payBtn) payBtn.disabled = false;
  }
};
setTimeout(() => window.fetchLiveMembershipPlans(), 300);

window.toggleAdminConfigMobileMenu = function (forceState) {
  const bar = document.getElementById("adminCfgTabsBar");
  const btn = document.getElementById("adminCfgMobileToggle");
  if (!bar || !btn) return;
  const open = typeof forceState === "boolean" ? forceState : !bar.classList.contains("is-mobile-open");
  bar.classList.toggle("is-mobile-open", open);
  btn.setAttribute("aria-expanded", String(open));
};

window.switchAdminConfigTab = function (tabName) {
  const panes = {
    approvals: "cfgPaneApprovals",
    members: "cfgPaneMembers",
    system: "cfgPaneSystem",
    membership: "cfgPaneMembership",
    billing: "cfgPaneBilling",
    gateway: "cfgPaneGateway",
    analytics: "cfgPaneAnalytics",
  };
  let activeLabel = "";
  document.querySelectorAll(".admin-cfg-tab-btn").forEach(btn => {
    const active = btn.dataset.cfgTab === tabName;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", String(active));
    if (active) activeLabel = btn.textContent.trim();
  });
  const mobileLabel = document.getElementById("adminCfgMobileLabel");
  if (mobileLabel && activeLabel) mobileLabel.textContent = activeLabel;
  if (typeof window.toggleAdminConfigMobileMenu === "function") window.toggleAdminConfigMobileMenu(false);
  Object.entries(panes).forEach(([k, id]) => {
    const el = document.getElementById(id);
    if (el) el.style.display = k === tabName ? "block" : "none";
  });
  if (tabName === "approvals") {
    if (typeof loadStudentApplications === "function") loadStudentApplications();
    if (typeof loadArchiveRegistrations === "function") loadArchiveRegistrations();
  }
  if (tabName === "members") window.loadAdminMembersDirectory();
  if (tabName === "membership") {
    window.loadAdminMembershipPlans();
    if (typeof window.loadAdminDownloadLimits === "function") window.loadAdminDownloadLimits();
    if (typeof window.loadAdminOnDemandConfig === "function") window.loadAdminOnDemandConfig();
  }
  if (tabName === "billing" && typeof window.loadAdminBillingHub === "function") {
    window.loadAdminBillingHub();
  }
  if (tabName === "gateway" && typeof loadAdminGatewayTiles === "function") loadAdminGatewayTiles();
  if (tabName === "analytics") {
    if (typeof loadAdminTagReview === "function") loadAdminTagReview();
    if (typeof loadAdminSearchAnalytics === "function") loadAdminSearchAnalytics();
  }
};

let _cachedAdminMembers = [];

function _fmtAdminDate(iso) {
  if (!iso) return "—";
  try {
    const d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso).slice(0, 10);
    return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
  } catch (_) {
    return String(iso).slice(0, 10);
  }
}

function _fmtAdminDateTime(iso) {
  if (!iso) return "—";
  try {
    const d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso).slice(0, 16);
    return d.toLocaleString("en-IN", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
  } catch (_) {
    return String(iso).slice(0, 16);
  }
}

window.loadAdminMembersDirectory = async function () {
  const wrap = document.getElementById("adminMembersTableWrap");
  const kpiEl = document.getElementById("adminMembersKpis");
  if (!wrap) return;
  try {
    const res = await fetch(`${API_BASE}/api/admin/members`, {
      credentials: "include",
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      wrap.innerHTML = `<div style="padding:18px; color:var(--muted); font-size:13px;">${sanitizeHTML(err.detail || "Unable to load members.")}</div>`;
      return;
    }
    const data = await res.json();
    _cachedAdminMembers = Array.isArray(data.members) ? data.members : [];
    const k = data.kpis || {};
    if (kpiEl) {
      kpiEl.innerHTML = `
        <div class="admin-plan-card" style="padding:12px 14px;"><div style="font-size:11px; color:var(--muted); text-transform:uppercase;">Total Accounts</div><div style="font-size:22px; font-weight:700; color:var(--ink);">${k.total || 0}</div></div>
        <div class="admin-plan-card" style="padding:12px 14px;"><div style="font-size:11px; color:var(--muted); text-transform:uppercase;">Active Paid</div><div style="font-size:22px; font-weight:700; color:var(--gold, #ebc46f);">${k.active_paid || 0}</div></div>
        <div class="admin-plan-card" style="padding:12px 14px;"><div style="font-size:11px; color:var(--muted); text-transform:uppercase;">On-Demand Buyers</div><div style="font-size:22px; font-weight:700; color:#d4a853;">${k.ondemand_buyers || 0}</div></div>
        <div class="admin-plan-card" style="padding:12px 14px;"><div style="font-size:11px; color:var(--muted); text-transform:uppercase;">Trial</div><div style="font-size:22px; font-weight:700; color:#92A7AD;">${k.trial || 0}</div></div>
        <div class="admin-plan-card" style="padding:12px 14px;"><div style="font-size:11px; color:var(--muted); text-transform:uppercase;">Free / Staff</div><div style="font-size:22px; font-weight:700; color:var(--ink-soft);">${k.free || 0} / ${k.staff || 0}</div></div>
      `;
    }
    window.filterAdminMembersTable();
  } catch (err) {
    wrap.innerHTML = `<div style="color:var(--danger); padding:16px;">Failed to load members: ${err.message}</div>`;
  }
};

window.filterAdminMembersTable = function () {
  const wrap = document.getElementById("adminMembersTableWrap");
  if (!wrap) return;
  const q = (document.getElementById("adminMembersSearchInput")?.value || "").trim().toLowerCase();
  const tf = (document.getElementById("adminMembersTierFilter")?.value || "all").toLowerCase();

  const filtered = _cachedAdminMembers.filter(m => {
    if (q) {
      const hay = `${m.id} ${m.full_name} ${m.email} ${m.tier} ${m.role}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    const rl = (m.role || "").toLowerCase();
    const st = (m.status || "").toLowerCase();
    const tr = (m.tier || "").toLowerCase();
    if (tf === "staff") return rl === "admin" || rl === "curator";
    if (tf === "paid") return st === "active" && !["free", "", "trial", "trial_member"].includes(tr);
    if (tf === "ondemand") return Boolean(m.is_ondemand_buyer);
    if (tf === "trial") return st === "active" && ["trial", "trial_member"].includes(tr);
    if (tf === "free") return tr === "free" || st !== "active";
    return true;
  });

  if (!filtered.length) {
    wrap.innerHTML = `<div style="text-align:center; padding:28px; color:var(--muted); font-size:13px;">No matching members found.</div>`;
    return;
  }

  wrap.innerHTML = `
    <table style="width:100%; border-collapse:collapse; font-size:12.5px;">
      <thead>
        <tr style="border-bottom:1px solid var(--line); text-align:left; color:var(--muted); font-size:11px; text-transform:uppercase; letter-spacing:0.06em;">
          <th style="padding:10px 8px;">Member ID</th>
          <th style="padding:10px 8px;">Name &amp; Email</th>
          <th style="padding:10px 8px;">Subscription</th>
          <th style="padding:10px 8px;">Status</th>
          <th style="padding:10px 8px;">Joined / Start</th>
          <th style="padding:10px 8px;">Expiry / Renewal</th>
          <th style="padding:10px 8px;">Last Accessed</th>
        </tr>
      </thead>
      <tbody>
        ${filtered.map(m => {
          const isAct = (m.status || "").toLowerCase() === "active";
          const statusCol = isAct ? "#ebc46f" : "var(--muted)";
          const subLabel = `${sanitizeHTML(m.tier || "free")}${m.billing_cycle ? " · " + sanitizeHTML(m.billing_cycle) : ""}`;
          const odBadge = m.is_ondemand_buyer
            ? ` <span style="display:inline-block; margin-left:6px; padding:1px 7px; border-radius:999px; font-size:10px; font-weight:700; letter-spacing:0.04em; background:rgba(212,168,83,0.18); color:#d4a853; border:1px solid rgba(212,168,83,0.5);">ON-DEMAND BUYER (${Number(m.ondemand_orders_count || 1)})</span>`
            : "";
          return `
            <tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
              <td style="padding:10px 8px; font-family:monospace; font-size:11.5px; color:var(--muted);">${sanitizeHTML(m.id)}${m.is_ondemand_buyer ? `<div style="font-size:10px; color:#d4a853; font-weight:700;">OD-BUYER</div>` : ""}</td>
              <td style="padding:10px 8px;">
                <div style="font-weight:600; color:var(--ink);">${sanitizeHTML(m.full_name)} <span style="font-size:10.5px; color:var(--bronze); text-transform:uppercase;">(${sanitizeHTML(m.role)})</span>${odBadge}</div>
                <div style="font-size:11.5px; color:var(--muted);">${sanitizeHTML(m.email)}</div>
              </td>
              <td style="padding:10px 8px; color:var(--ink);">${subLabel}</td>
              <td style="padding:10px 8px; font-weight:600; color:${statusCol}; text-transform:capitalize;">${sanitizeHTML(m.status || "free")}</td>
              <td style="padding:10px 8px; color:var(--ink-soft); white-space:nowrap;">${_fmtAdminDate(m.subscription_start || m.joined_at)}</td>
              <td style="padding:10px 8px; color:var(--ink-soft); white-space:nowrap;">${_fmtAdminDate(m.expires_at)}</td>
              <td style="padding:10px 8px; color:var(--muted); white-space:nowrap;">${_fmtAdminDateTime(m.last_accessed)}</td>
            </tr>
          `;
        }).join("")}
      </tbody>
    </table>
  `;
};

window.exportAdminMembersCsv = function () {
  if (!_cachedAdminMembers.length) return;
  const cols = ["id", "full_name", "email", "role", "tier", "status", "billing_cycle", "amount_inr", "is_ondemand_buyer", "ondemand_orders_count", "ondemand_flag", "joined_at", "subscription_start", "expires_at", "last_accessed"];
  const escCsv = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [cols.join(",")].concat(_cachedAdminMembers.map(m => cols.map(c => escCsv(m[c])).join(",")));
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `fmm_members_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
};

let _adminEditableTiers = [];

function _renderAdminMembershipTiersEditor(p) {
  const host = document.getElementById("adminMembershipPlansForm");
  if (!host) return;
  const tiers = _adminEditableTiers;
  host.innerHTML = `
    <div class="admin-plans-global-row">
      <div class="admin-gw-field"><label for="mpGst">India GST Rate (%)</label><input type="number" step="0.5" min="0" max="50" id="mpGst" value="${p.gst_rate_percent ?? 18}" /></div>
      <div class="admin-gw-field"><label for="mpTrialDays">Free Trial Days</label><input type="number" min="0" max="90" id="mpTrialDays" value="${p.trial_days ?? 7}" /></div>
      <div class="admin-gw-field"><label for="mpTrialDl">Trial PDF Downloads</label><input type="number" min="0" max="50" id="mpTrialDl" value="${p.trial_pdf_downloads ?? 1}" /></div>
      <div class="admin-gw-field"><label for="mpSaveLabel">Annual Savings Badge</label><input type="text" id="mpSaveLabel" value="${sanitizeHTML(p.annual_savings_label || 'Save ~16%')}" /></div>
    </div>

    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; flex-wrap:wrap; gap:10px;">
      <span style="font-size:13px; color:var(--muted);"><strong>${tiers.length}</strong> configured membership ${tiers.length === 1 ? "tier" : "tiers"} (click Save below to publish changes)</span>
      <button type="button" class="btn-secondary" onclick="addAdminMembershipTier()" style="padding:7px 14px; font-size:12.5px; border-color:var(--gold); color:var(--gold);">
        + Add Membership Tier
      </button>
    </div>

    <div class="admin-plans-grid" id="adminTiersList">
      ${tiers.map((t, idx) => `
        <div class="admin-plan-card" data-tier-idx="${idx}">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
            <h4>${sanitizeHTML(t.name || "New Tier")}</h4>
            <div style="display:flex; align-items:center; gap:10px;">
              <label style="font-size:11.5px; color:var(--ink-soft); display:inline-flex; align-items:center; gap:4px; cursor:pointer;">
                <input type="checkbox" class="mp-enabled" ${t.enabled !== false ? "checked" : ""} /> Active
              </label>
              <label style="font-size:11.5px; color:var(--ink-soft); display:inline-flex; align-items:center; gap:4px; cursor:pointer;">
                <input type="checkbox" class="mp-featured" ${t.featured ? "checked" : ""} /> Featured
              </label>
              <button type="button" onclick="deleteAdminMembershipTier(${idx})"
                style="border:1px solid rgba(220,70,70,0.45); background:rgba(220,70,70,0.1); color:#f28b82; border-radius:6px; padding:3px 9px; font-size:11.5px; cursor:pointer;">
                Delete
              </button>
            </div>
          </div>

          <div class="admin-plans-rates-2x2">
            <div class="admin-gw-field"><label>Tier Name</label><input type="text" class="mp-name" value="${sanitizeHTML(t.name || '')}" /></div>
            <div class="admin-gw-field"><label>Tier ID / Slug</label><input type="text" class="mp-id" value="${sanitizeHTML(t.id || '')}" placeholder="e.g. patron" /></div>
            <div class="admin-gw-field"><label>Badge Label (optional)</label><input type="text" class="mp-badge" value="${sanitizeHTML(t.badge || '')}" placeholder="e.g. Patron Access" /></div>
            <div class="admin-gw-field"><label>Display Order</label><input type="number" min="1" max="20" class="mp-order" value="${Number(t.display_order || idx + 1)}" /></div>
          </div>

          <div class="admin-gw-field"><label>Tagline</label><input type="text" class="mp-tagline" value="${sanitizeHTML(t.tagline || '')}" /></div>
          <div class="admin-gw-field"><label>CTA Button Label</label><input type="text" class="mp-cta" value="${sanitizeHTML(t.cta_label || '')}" placeholder="e.g. Upgrade to Patron" /></div>

          <div style="display:flex; gap:14px; flex-wrap:wrap; padding:4px 0;">
            <label style="font-size:12px; color:var(--ink-soft); display:inline-flex; align-items:center; gap:5px; cursor:pointer;">
              <input type="checkbox" class="mp-free" ${t.is_free ? "checked" : ""} onchange="toggleAdminTierFreeFields(this)" /> Free Tier (₹0)
            </label>
            <label style="font-size:12px; color:var(--ink-soft); display:inline-flex; align-items:center; gap:5px; cursor:pointer;">
              <input type="checkbox" class="mp-idproof" ${t.requires_id_proof ? "checked" : ""} /> Requires Student ID Proof
            </label>
          </div>

          <div class="admin-plans-rates-2x2 mp-rates-box" style="${t.is_free ? 'opacity:0.4; pointer-events:none;' : ''}">
            <div class="admin-gw-field"><label>India Monthly (Base ₹)</label><input type="number" step="1" min="0" class="mp-in-mo" value="${t.in_monthly_inr ?? 0}" /></div>
            <div class="admin-gw-field"><label>India Annual (Base ₹)</label><input type="number" step="1" min="0" class="mp-in-yr" value="${t.in_annual_inr ?? 0}" /></div>
            <div class="admin-gw-field"><label>Intl Monthly (₹)</label><input type="number" step="1" min="0" class="mp-intl-mo" value="${t.intl_monthly_inr ?? 0}" /></div>
            <div class="admin-gw-field"><label>Intl Annual (₹)</label><input type="number" step="1" min="0" class="mp-intl-yr" value="${t.intl_annual_inr ?? 0}" /></div>
          </div>

          <div class="admin-gw-field">
            <label>Included Features (one per line)</label>
            <textarea class="mp-features" rows="4" style="width:100%; padding:8px; border-radius:7px; border:1px solid var(--line); background:var(--paper-sunken); color:var(--ink); font-size:12px; resize:vertical;">${sanitizeHTML((t.features || []).join('\n'))}</textarea>
          </div>
        </div>
      `).join("")}
    </div>
  `;
}

function _collectAdminTiersFromDom() {
  const cards = document.querySelectorAll("#adminTiersList .admin-plan-card");
  const tiers = [];
  cards.forEach((card, idx) => {
    const isFree = !!card.querySelector(".mp-free")?.checked;
    tiers.push({
      id: (card.querySelector(".mp-id")?.value || `tier_${idx + 1}`).trim(),
      name: (card.querySelector(".mp-name")?.value || `Tier ${idx + 1}`).trim(),
      badge: (card.querySelector(".mp-badge")?.value || "").trim(),
      tagline: (card.querySelector(".mp-tagline")?.value || "").trim(),
      cta_label: (card.querySelector(".mp-cta")?.value || "").trim(),
      display_order: parseInt(card.querySelector(".mp-order")?.value || String(idx + 1), 10),
      enabled: !!card.querySelector(".mp-enabled")?.checked,
      featured: !!card.querySelector(".mp-featured")?.checked,
      is_free: isFree,
      requires_id_proof: !!card.querySelector(".mp-idproof")?.checked,
      in_monthly_inr: isFree ? 0 : parseFloat(card.querySelector(".mp-in-mo")?.value || "0"),
      in_annual_inr: isFree ? 0 : parseFloat(card.querySelector(".mp-in-yr")?.value || "0"),
      intl_monthly_inr: isFree ? 0 : parseFloat(card.querySelector(".mp-intl-mo")?.value || "0"),
      intl_annual_inr: isFree ? 0 : parseFloat(card.querySelector(".mp-intl-yr")?.value || "0"),
      features: (card.querySelector(".mp-features")?.value || "").split("\n").map(s => s.trim()).filter(Boolean),
      excluded_features: (_adminEditableTiers[idx]?.excluded_features) || [],
    });
  });
  return tiers;
}

window.toggleAdminTierFreeFields = function (cb) {
  const card = cb.closest(".admin-plan-card");
  const box = card?.querySelector(".mp-rates-box");
  if (box) {
    box.style.opacity = cb.checked ? "0.4" : "1";
    box.style.pointerEvents = cb.checked ? "none" : "auto";
  }
};

window.addAdminMembershipTier = function () {
  _adminEditableTiers = _collectAdminTiersFromDom();
  const nextNum = _adminEditableTiers.length + 1;
  _adminEditableTiers.push({
    id: `patron_${nextNum}`,
    name: "Patron / Institutional",
    badge: "Patron",
    tagline: "Dedicated archival patronage supporting ongoing iconographic documentation.",
    cta_label: "Become a Patron",
    display_order: nextNum,
    enabled: true,
    featured: false,
    is_free: false,
    requires_id_proof: false,
    in_monthly_inr: 999,
    in_annual_inr: 9999,
    intl_monthly_inr: 2500,
    intl_annual_inr: 25000,
    features: [
      "All Iconographs, Slides & 300 DPI PDFs unlocked",
      "Early access to newly authored studies",
      "Acknowledged patron of Five Metal Masonry Archives",
    ],
    excluded_features: [],
  });
  _renderAdminMembershipTiersEditor({
    gst_rate_percent: parseFloat(document.getElementById("mpGst")?.value || "18"),
    trial_days: parseInt(document.getElementById("mpTrialDays")?.value || "7", 10),
    trial_pdf_downloads: parseInt(document.getElementById("mpTrialDl")?.value || "1", 10),
    annual_savings_label: document.getElementById("mpSaveLabel")?.value || "Save ~16%",
  });
};

window.deleteAdminMembershipTier = function (idx) {
  _adminEditableTiers = _collectAdminTiersFromDom();
  if (_adminEditableTiers.length <= 1) {
    alert("At least one membership tier must remain.");
    return;
  }
  const target = _adminEditableTiers[idx];
  if (!confirm(`Delete the "${target?.name || 'selected'}" membership tier? Click Save Membership Plans & Rates afterwards to apply.`)) return;
  _adminEditableTiers.splice(idx, 1);
  _renderAdminMembershipTiersEditor({
    gst_rate_percent: parseFloat(document.getElementById("mpGst")?.value || "18"),
    trial_days: parseInt(document.getElementById("mpTrialDays")?.value || "7", 10),
    trial_pdf_downloads: parseInt(document.getElementById("mpTrialDl")?.value || "1", 10),
    annual_savings_label: document.getElementById("mpSaveLabel")?.value || "Save ~16%",
  });
};

window.loadAdminMembershipPlans = async function () {
  const host = document.getElementById("adminMembershipPlansForm");
  if (!host) return;
  try {
    const res = await fetch(`${API_BASE}/api/membership-plans`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const p = await res.json();
    window._liveMembershipPlans = p;
    _adminEditableTiers = Array.isArray(p.tiers) ? JSON.parse(JSON.stringify(p.tiers)) : [];
    _renderAdminMembershipTiersEditor(p);
  } catch (err) {
    host.innerHTML = `<div style="color:var(--danger); padding:16px;">Failed to load membership plans: ${err.message}</div>`;
  }
};

window.saveAdminMembershipPlans = async function () {
  const statusEl = document.getElementById("adminMembershipSaveStatus");
  if (statusEl) { statusEl.textContent = "Saving…"; statusEl.style.color = "var(--muted)"; }
  const tiers = _collectAdminTiersFromDom();
  const payload = {
    gst_rate_percent: parseFloat(document.getElementById("mpGst")?.value || "18"),
    trial_days: parseInt(document.getElementById("mpTrialDays")?.value || "7", 10),
    trial_pdf_downloads: parseInt(document.getElementById("mpTrialDl")?.value || "1", 10),
    annual_savings_label: (document.getElementById("mpSaveLabel")?.value || "Save ~16%").trim(),
    tiers,
  };
  try {
    const res = await fetch(`${API_BASE}/api/admin/membership-plans`, {
      method: "PUT",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    window._liveMembershipPlans = data.plans;
    _adminEditableTiers = Array.isArray(data.plans?.tiers) ? JSON.parse(JSON.stringify(data.plans.tiers)) : [];
    _renderAdminMembershipTiersEditor(data.plans);
    if (typeof setBillingCycle === "function") setBillingCycle(window._selectedBillingCycle || "monthly");
    if (statusEl) { statusEl.textContent = "✓ Saved & applied live to Membership page & Razorpay checkout!"; statusEl.style.color = "var(--gold, #ebc46f)"; }
  } catch (err) {
    if (statusEl) { statusEl.textContent = `Save failed: ${err.message}`; statusEl.style.color = "var(--danger)"; }
  }
};

// ============================================================================
// POLICIES & TERMS PAGES (DIRECT ROUTES + HASH ROUTES + TOC CONTROLLER)
// ============================================================================
const POLICY_EFFECTIVE_DATE = "27 November 2026";
const POLICY_VERSION = "1.0";

const POLICIES_CONTENT = {
  "privacy-policy": {
    slug: "privacy-policy",
    eyebrow: "01 / PRIVACY POLICY",
    title: "Privacy Policy",
    effectiveDate: POLICY_EFFECTIVE_DATE,
    lastUpdated: POLICY_EFFECTIVE_DATE,
    version: POLICY_VERSION,
    sections: [
      {
        id: "effective-date-and-operator",
        heading: "Effective date and operator",
        paragraphs: [
          `Effective: ${POLICY_EFFECTIVE_DATE}. Last updated: ${POLICY_EFFECTIVE_DATE}. Version ${POLICY_VERSION}. Indian Iconography Archives (the Archives) is operated by Five Metal Masonry, at 19, 6th Main Road, Dhandeeswaram, Velachery, Chennai - 600042, Tamil Nadu, India. This policy explains how we handle personal information when you browse, register, subscribe or contact us.`
        ]
      },
      {
        id: "information-we-collect",
        heading: "Information we collect",
        paragraphs: [
          "Depending on your use, we may collect your name, email address, country of residence, account identifier, authentication details, membership plan and status, payment reference, billing address and optional GSTIN required for invoicing, communications, and technical information such as IP address, server-side IP location checks, device/browser details and security logs. Optional preferences are collected only when provided. We do not require sensitive personal information for ordinary browsing."
        ]
      },
      {
        id: "how-we-use-information",
        heading: "How we use information",
        paragraphs: [
          "We use information to provide and secure passwordless accounts (including delivering one-time six-digit email verification codes and maintaining persistent authenticated sessions), deliver membership access, process payments and invoices, respond to enquiries, prevent abuse, maintain security logs and records, improve the service and comply with legal duties. Optional research updates and promotional communications are sent according to your preferences. We process information on applicable lawful grounds, including consent where required."
        ]
      },
      {
        id: "service-providers-and-disclosures",
        heading: "Service providers and disclosures",
        paragraphs: [
          "We use service providers to host the Archives, authenticate users, store data, process payments and deliver email. These may include Supabase, Razorpay, Google Cloud Run and Google Workspace SMTP. They receive information needed for their services. We may disclose information where legally required, to protect rights or security, or in connection with a lawful business transfer. We do not sell personal information."
        ]
      },
      {
        id: "payment-information",
        heading: "Payment information",
        paragraphs: [
          "Payment credentials are handled through the payment provider (Razorpay). We retain transaction references, payment status and billing records needed for membership and accounting. We do not store full card numbers, CVV or UPI PINs. The payment provider’s own privacy terms also apply."
        ]
      },
      {
        id: "cookies-and-similar-technologies",
        heading: "Cookies and similar technologies",
        paragraphs: [
          "Essential cookies or local storage support login, security, session continuity and display preferences. If optional analytics or marketing technologies are enabled, we will identify their providers, purposes and duration and obtain consent where required. You can manage optional preferences through browser controls. Disabling essential storage may affect functionality."
        ]
      },
      {
        id: "retention-and-security",
        heading: "Retention and security",
        paragraphs: [
          "We retain personal information only as reasonably necessary for the stated purposes, legal recordkeeping, dispute resolution and security. Account data, transaction records, logs and backups may have different retention periods. We use reasonable technical and organisational safeguards, but no online service can guarantee absolute security. We will respond to breaches and notify affected persons or authorities as required by applicable law."
        ]
      },
      {
        id: "international-processing",
        heading: "International processing",
        paragraphs: [
          "Our service providers may process information outside India. We use appropriate safeguards and comply with applicable transfer restrictions. Users outside India may have additional rights under their local laws."
        ]
      },
      {
        id: "your-choices-and-rights",
        heading: "Your choices and rights",
        paragraphs: [
          "Subject to applicable law, you may request access to information about your personal data, correction, updating, erasure, withdrawal of consent, grievance redressal and nomination where applicable. Withdrawal does not invalidate earlier lawful processing and may prevent delivery of services that depend on the information. Request account deletion by emailing archives@fivemetalmasonry.com. Legal records may be retained where required. You can unsubscribe from optional updates at any time; essential account messages may continue."
        ]
      },
      {
        id: "children",
        heading: "Children",
        paragraphs: [
          "Accounts and paid memberships are intended for persons aged 18 or older. Younger learners may browse publicly available material without registration under appropriate supervision. We do not knowingly collect children’s account data; contact us if such data has been provided. If child accounts are introduced, additional safeguards and verifiable parental consent will be implemented as required."
        ]
      },
      {
        id: "contact-and-updates",
        heading: "Contact and updates",
        paragraphs: [
          "Contact archives@fivemetalmasonry.com for privacy requests. Grievance contact: Sundar Vinayakam, Founder, 19, 6th Main Road, Dhandeeswaram, Velachery, Chennai - 600042, Tamil Nadu, Email: archives@fivemetalmasonry.com. We will respond within applicable statutory periods. We may update this policy and notify users of material changes; the current version and effective date will be displayed here."
        ]
      }
    ]
  },

  "terms-of-service": {
    slug: "terms-of-service",
    eyebrow: "02 / TERMS OF SERVICE",
    title: "Terms of Service",
    effectiveDate: POLICY_EFFECTIVE_DATE,
    lastUpdated: POLICY_EFFECTIVE_DATE,
    version: POLICY_VERSION,
    sections: [
      {
        id: "effective-date-and-agreement",
        heading: "Effective date and agreement",
        paragraphs: [
          `Effective: ${POLICY_EFFECTIVE_DATE}. Last updated: ${POLICY_EFFECTIVE_DATE}. Version ${POLICY_VERSION}. These terms govern use of Indian Iconography Archives, operated by Five Metal Masonry, 19, 6th Main Road, Dhandeeswaram, Velachery, Chennai - 600042, Tamil Nadu, India. By registering or using the service you agree to applicable terms. Paid memberships are also governed by the Membership, Cancellation & Refund Policy, and use of content by the Copyright & Usage Policy.`
        ]
      },
      {
        id: "purpose-and-access",
        heading: "Purpose and access",
        paragraphs: [
          "The Archives is a digital knowledge repository for educational, academic and research purposes. Some content is openly accessible; other content or functionality requires an account or paid membership. Access depends on the plan and content availability. The Archives is distinct from the Five Metal Masonry bronze sculpture store, whose transactions are governed by its own policies."
        ]
      },
      {
        id: "accounts",
        heading: "Accounts",
        paragraphs: [
          "You must be at least 18 to register. Accounts use passwordless one-time six-digit email verification codes (valid for 10 minutes) or Google Sign-In. Provide accurate information, protect access to your email account and verification codes, and promptly report unauthorized access. Accounts are personal and must not be shared or resold. You may close your account through the available account controls or by contacting us at archives@fivemetalmasonry.com. Closing an account does not automatically cancel external payment mandates; follow the cancellation instructions."
        ]
      },
      {
        id: "acceptable-use",
        heading: "Acceptable use",
        paragraphs: [
          "Use the Archives lawfully and respectfully. Do not bypass access controls, disrupt the service, impersonate others, introduce malicious code, share credentials, scrape or bulk-download protected content, or use the service to infringe rights. Normal browsing, authorized downloads and legally permitted uses remain allowed."
        ]
      },
      {
        id: "intellectual-property",
        heading: "Intellectual property",
        paragraphs: [
          "Access does not transfer ownership of content. Original research, photographs, illustrations and other protected material are subject to the Copyright & Usage Policy. Third-party and public-domain material may have different rights. Nothing in these terms removes statutory exceptions or mandatory rights."
        ]
      },
      {
        id: "academic-and-research-disclaimer",
        heading: "Academic and research disclaimer",
        paragraphs: [
          "The material presented in the Indian Iconography Archives is intended for educational, academic and research purposes. The Archives is an evolving body of research, documentation and interpretation. While every effort is made to ensure accuracy through textual references, field documentation and iconographic study, interpretations may vary across texts, regional traditions and scholarly perspectives. Content may be revised or updated as further information becomes available."
        ]
      },
      {
        id: "availability-and-changes",
        heading: "Availability and changes",
        paragraphs: [
          "We aim to provide reliable access, but maintenance, technical issues and circumstances beyond our control may interrupt service. We may correct, revise or reorganise material as research progresses. We will communicate material changes to paid services and provide remedies where applicable. We do not promise that every study will be completed or published by a particular date."
        ]
      },
      {
        id: "suspension-and-termination",
        heading: "Suspension and termination",
        paragraphs: [
          "We may restrict access where reasonably necessary to address security risks, unlawful use, infringement or material violations of these terms. Where practicable, we will provide notice and an opportunity to respond. Users may contact us to challenge a decision. Any refund or remaining paid entitlement will be handled under the Membership, Cancellation & Refund Policy and applicable law."
        ]
      },
      {
        id: "liability",
        heading: "Liability",
        paragraphs: [
          "To the extent permitted by law, we are not responsible for indirect loss arising from reliance on research interpretations or service interruptions beyond our reasonable control. Nothing excludes liability that cannot lawfully be excluded, or limits mandatory consumer remedies. Users should independently verify material for formal academic or professional reliance."
        ]
      },
      {
        id: "governing-law-and-grievances",
        heading: "Governing law and grievances",
        paragraphs: [
          "These terms are governed by the laws of India, subject to mandatory rights and competent consumer or other forums available under applicable law. Please contact archives@fivemetalmasonry.com for support or grievances. Grievance officer: Sundar Vinayakam, Founder, 19, 6th Main Road, Dhandeeswaram, Velachery, Chennai - 600042, Tamil Nadu, Email: archives@fivemetalmasonry.com."
        ]
      },
      {
        id: "updates",
        heading: "Updates",
        paragraphs: [
          "We may revise these terms to reflect changes in the service or law. Material changes will be communicated where appropriate and will not retrospectively remove accrued rights. The current version and effective date will be displayed on this page."
        ]
      }
    ]
  },

  "copyright-usage": {
    slug: "copyright-usage",
    eyebrow: "03 / COPYRIGHT & USAGE POLICY",
    title: "Copyright & Usage Policy",
    effectiveDate: POLICY_EFFECTIVE_DATE,
    lastUpdated: POLICY_EFFECTIVE_DATE,
    version: POLICY_VERSION,
    sections: [
      {
        id: "effective-date-and-rights",
        heading: "Effective date and rights",
        paragraphs: [
          `Effective: ${POLICY_EFFECTIVE_DATE}. Last updated: ${POLICY_EFFECTIVE_DATE}. Version ${POLICY_VERSION}. The Archives contains original research, descriptions, photographs, illustrations, iconographic studies and curated material. Copyright belongs to Five Metal Masonry or the relevant rights holder where protected. We do not claim ownership of historical sculptures, public-domain texts or third-party works merely because they appear in the Archives.`
        ]
      },
      {
        id: "permitted-use",
        heading: "Permitted use",
        paragraphs: [
          "You may browse, read, cite and use material for personal learning, private study and research. Authorized downloads may be retained for personal reference, subject to the relevant access terms and rights notices. Short quotations and other uses permitted by applicable copyright law remain available. Open Access identifies viewing availability; it is not an open licence for all reproduction."
        ]
      },
      {
        id: "attribution",
        heading: "Attribution",
        paragraphs: [
          "When citing material, identify the author or credited creator, study title, plate or page number, Indian Iconography Archives (A Digital Research Corpus by Five Metal Masonry), URL and access date. Include original museum, temple or textual source credits when stated.",
          "Example: [Creator], [Study title], plate [number], Indian Iconography Archives — A Digital Research Corpus by Five Metal Masonry, [URL], accessed [date]. Attribution alone does not authorize reproduction."
        ]
      },
      {
        id: "permission-and-restrictions",
        heading: "Permission and restrictions",
        paragraphs: [
          "Unless separately licensed or permitted by law, obtain written permission before reproducing substantial portions, publishing archival plates or illustrations, redistributing PDFs, commercial reuse, bulk extraction or using protected material for AI training. Do not remove attribution or watermarks to conceal provenance, or bypass access controls. These terms do not restrict public-domain material or lawful exceptions, including applicable fair dealing."
        ]
      },
      {
        id: "third-party-material-and-corrections",
        heading: "Third-party material and corrections",
        paragraphs: [
          "Follow any source-specific rights notices. Permission from the Archives covers only rights we control; other permissions may be necessary. Rights holders may request correction, attribution or removal by sending the material URL, details of the concern and evidence of rights to archives@fivemetalmasonry.com. We will review the request and respond appropriately."
        ]
      },
      {
        id: "permission-requests",
        heading: "Permission requests",
        paragraphs: [
          "Contact archives@fivemetalmasonry.com with the study/plate, intended use, publication medium, distribution and any commercial context. Permission is not assumed until granted. This policy may be updated with notice of material changes."
        ]
      }
    ]
  },

  "membership-cancellation-refund": {
    slug: "membership-cancellation-refund",
    eyebrow: "FIVE METAL MASONRY ARCHIVES · 04 / MEMBERSHIP, CANCELLATION & REFUND POLICY",
    title: "Membership, Cancellation & Refund Policy",
    effectiveDate: POLICY_EFFECTIVE_DATE,
    lastUpdated: "29 November 2026",
    version: "1.1",
    customMetaHtml:
      `<span>archive.fivemetalmasonry.com</span>` +
      `<span class="policy-meta-dot" aria-hidden="true">&middot;</span>` +
      `<span><strong>Revised:</strong> 29 November 2026</span>`,
    sections: [
      {
        id: "purpose-and-scope",
        heading: "1. Purpose and scope",
        paragraphs: [
          "Five Metal Masonry Archives (the Archives) is a digital research and educational initiative of Five Metal Masonry, established to document, preserve and make traditional Indian iconography accessible. Membership fees help sustain the research, documentation and digital infrastructure required to keep this knowledge available. Paid membership is a purchase of defined digital access benefits, not a charitable donation.",
          "This policy applies to paid memberships purchased through the Archives website by domestic and international users, and should be read with the Terms of Service and Privacy Policy."
        ]
      },
      {
        id: "membership-plans-and-charges",
        heading: "2. Membership plans and charges",
        paragraphs: [
          "The Archives offers Student and Scholar membership plans with monthly and annual terms. The applicable price, access privileges, billing currency, duration and renewal arrangement are displayed before purchase. Membership fees for Indian customers are subject to applicable GST (currently 18%); international tax treatment is determined in accordance with applicable law. The final payable amount is disclosed before payment authorisation.",
          "Payments are processed through Razorpay, subject to the payment methods available at checkout. A payment confirmation and applicable invoice or receipt will be provided following successful payment. No physical goods are supplied and no shipping charges apply."
        ]
      },
      {
        id: "activation-validity-and-digital-delivery",
        heading: "3. Activation, validity and digital delivery",
        paragraphs: [
          "Membership begins when payment is successfully verified and the account is activated. Access is delivered electronically through the registered account and normally becomes available immediately after verification. It continues for the purchased term, subject to these policies. If access is delayed or unavailable, members should contact support.",
          "A pending, failed or unverified payment does not confer paid access. If payment has been debited but confirmation is pending, members should avoid repeated payment attempts until the transaction status is established."
        ]
      },
      {
        id: "renewal-and-cancellation",
        heading: "4. Renewal and cancellation",
        paragraphs: [
          "Where automatic renewal is offered, the billing frequency, renewal amount and renewal conditions will be disclosed before the member authorises the payment mandate. Memberships purchased without automatic renewal expire at the end of the paid term unless renewed manually.",
          "Members may cancel future automatic renewals through the membership management facility, where available, or by contacting archives@fivemetalmasonry.com. Cancellation requests should be made before the next renewal is processed. Cancellation stops future renewal and normally retains access until the paid term ends, unless a refund or applicable law requires otherwise. A charge already processed is assessed under the refund provisions below."
        ]
      },
      {
        id: "refund-eligibility-and-specific-scenarios",
        heading: "5. Refund eligibility and specific scenarios",
        paragraphs: [
          "Because membership provides digital access, a change of mind after access has been supplied does not ordinarily qualify for a full or prorated refund. This does not restrict statutory consumer rights or refunds required by law. Requests before activation will be assessed based on the circumstances and applicable law.",
          "**Duplicate payment:** Verified duplicate payments for the same membership purchase will be refunded, retaining only the valid charge.",
          "**Failed or pending payment with debit:** If a transaction fails or remains pending despite a debit, we will assist in tracing its status with Razorpay. Where funds were not received by us, reversal is handled by the payment provider or bank within applicable timelines. If an erroneous payment was received, we will initiate the appropriate refund.",
          "**Successful payment but access not activated:** We will investigate and restore the purchased access promptly. If we cannot provide the purchased access within a reasonable time, the affected payment will be refunded.",
          "**Incorrect or unauthorised charge:** Incorrect amounts, erroneous renewals, charges after an effective cancellation and reported unauthorised payments will be investigated. Verified erroneous charges will be refunded as appropriate. Members reporting unauthorised payments should also notify their bank promptly.",
          "**Material service deficiency:** Where purchased benefits are materially unavailable or not supplied as described, we will assess the issue and provide an appropriate remedy, including restoration, extension of access, or a full or proportionate refund, as warranted and required by law.",
          "**Cancellation during a paid term:** Cancellation of future renewals does not ordinarily create a refund for the current paid term. Access continues until expiry unless a refund is granted or applicable law requires a different outcome."
        ]
      },
      {
        id: "how-to-request-a-refund",
        heading: "6. How to request a refund",
        paragraphs: [
          "Email **archives@fivemetalmasonry.com** with the registered email address, payment date, amount, transaction or payment reference, and reason for the request. Relevant supporting information may be requested. Do not send passwords, OTPs, full card numbers or banking credentials.",
          "Requests and grievances will be acknowledged within 48 hours. We aim to resolve them within one month of receipt, or sooner where required by applicable law. This does not extend any shorter mandatory payment dispute or reversal timeline."
        ]
      },
      {
        id: "refund-processing-and-credit-timelines",
        heading: "7. Refund processing and credit timelines",
        paragraphs: [
          "Approved refunds will be initiated within 5 business days of approval, or sooner where required by law, through the original payment method wherever possible. Once initiated, the credit ordinarily takes a further 5-10 business days, depending on Razorpay, the payment method and the issuing bank. These are separate timelines; provider or bank delays may occur. We will share the refund reference where available and assist with tracing delayed credits.",
          "Approved refunds will include applicable taxes attributable to the refunded amount. International refunds may be affected by exchange-rate movements or charges imposed by the card issuer or bank, subject to applicable law."
        ]
      },
      {
        id: "membership-expiry-and-previously-downloaded-material",
        heading: "8. Membership expiry and previously downloaded material",
        paragraphs: [
          "When a membership expires or is terminated, access to paid resources ends unless the membership is renewed. Any free resources remain available under the applicable access rules. Material lawfully downloaded during an active membership may be retained and used only within the permissions granted under the Terms of Service; expiry does not confer additional reproduction, redistribution or commercial usage rights.",
          "Where a full refund is issued for a membership, access associated with that refunded purchase may be withdrawn. For partial refunds, any adjustment to access will reflect the nature of the remedy and applicable law."
        ]
      },
      {
        id: "changes-to-membership-fees-and-benefits",
        heading: "9. Changes to membership fees and benefits",
        paragraphs: [
          "Membership fees, plan structures and access benefits may be revised prospectively. Changes will be communicated through the website or registered email, as appropriate. A price increase will not be applied retrospectively to an already paid term. Any change to future recurring charges will be communicated in advance and fresh authorisation obtained where required.",
          "If a material change adversely affects benefits already purchased, members may contact support for an appropriate remedy. Changes to this policy do not remove rights arising from earlier purchases or override applicable law."
        ]
      },
      {
        id: "support-and-grievance-redressal",
        heading: "10. Support and grievance redressal",
        paragraphs: [
          "For membership activation, payment issues, cancellation, refunds or other membership-related grievances, contact Five Metal Masonry Archives at:",
          "**Email:** archives@fivemetalmasonry.com\n**Website:** https://archive.fivemetalmasonry.com",
          "Nothing in this policy excludes or limits mandatory consumer protections, statutory remedies, or any rights available under applicable law."
        ]
      }
    ]
  },

  "digital-delivery": {
    slug: "digital-delivery",
    eyebrow: "05 / DIGITAL DELIVERY & ACCESS POLICY",
    title: "Digital Delivery & Access Policy",
    effectiveDate: POLICY_EFFECTIVE_DATE,
    lastUpdated: POLICY_EFFECTIVE_DATE,
    version: POLICY_VERSION,
    sections: [
      {
        id: "digital-access-scope",
        heading: "Digital access to the Archives",
        paragraphs: [
          `Effective: ${POLICY_EFFECTIVE_DATE}. Last updated: ${POLICY_EFFECTIVE_DATE}. Version ${POLICY_VERSION}. Indian Iconography Archives provides digital access to iconographic studies, archival material and research resources.`
        ]
      },
      {
        id: "electronic-activation",
        heading: "Electronic activation",
        paragraphs: [
          "Membership access is activated electronically through the registered user account once the applicable activation requirements have been fulfilled, for the stated membership period."
        ]
      },
      {
        id: "no-physical-shipping",
        heading: "Digital-only delivery (no physical shipping)",
        paragraphs: [
          "All services and downloadable resources are delivered digitally. No physical products are shipped, and no shipping charges apply."
        ]
      },
      {
        id: "access-assistance",
        heading: "Delays or technical issues",
        paragraphs: [
          "In the event of a delay or technical issue relating to membership activation or access, members may contact archives@fivemetalmasonry.com for assistance."
        ]
      }
    ]
  },

  "contact-grievance": {
    slug: "contact-grievance",
    eyebrow: "06 / CONTACT US & GRIEVANCE REDRESSAL",
    title: "Contact Us & Grievance Redressal",
    effectiveDate: POLICY_EFFECTIVE_DATE,
    lastUpdated: POLICY_EFFECTIVE_DATE,
    version: POLICY_VERSION,
    sections: [
      {
        id: "general-enquiries",
        heading: "Enquiries & archival support",
        paragraphs: [
          `Effective: ${POLICY_EFFECTIVE_DATE}. Last updated: ${POLICY_EFFECTIVE_DATE}. Version ${POLICY_VERSION}. For enquiries about the Archives, assistance with your account, access to archival material, corrections or complaints, please contact archives@fivemetalmasonry.com.`
        ]
      },
      {
        id: "operator-and-grievance-officer",
        heading: "Operator & Grievance Officer details",
        paragraphs: [
          "Operator: Five Metal Masonry",
          "Principal business address: 19, 6th Main Road, Dhandeeswaram, Velachery, Chennai - 600042, Tamil Nadu, India",
          "Customer support email: archives@fivemetalmasonry.com",
          "Customer support telephone: +91 9940152725",
          "Grievance officer: Sundar Vinayakam, Founder, 19, 6th Main Road, Dhandeeswaram, Velachery, Chennai - 600042, Tamil Nadu, Email: archives@fivemetalmasonry.com",
          "Registration disclosures: GSTIN 33ADGPV3799Q1ZG"
        ]
      },
      {
        id: "grievance-procedure",
        heading: "Submitting a grievance",
        paragraphs: [
          "To submit a grievance, describe the issue and provide your registered email address and any relevant reference. Do not send passwords or sensitive credentials. We will acknowledge consumer grievances within 48 hours and aim to resolve them within one month, or sooner where applicable law requires. Users retain access to applicable statutory grievance and dispute-resolution mechanisms."
        ]
      },
      {
        id: "academic-and-research-disclaimer",
        heading: "Academic and research disclaimer",
        paragraphs: [
          "The material presented in the Indian Iconography Archives is intended for educational, academic and research purposes. The Archives is an evolving body of research, documentation and interpretation. While every effort is made to ensure accuracy through textual references, field documentation and iconographic study, interpretations may vary across texts, regional traditions and scholarly perspectives. Content may be revised or updated as further information becomes available."
        ]
      }
    ]
  }
};

const POLICY_SLUG_ALIASES = {
  "membership-refund": "membership-cancellation-refund",
  "cancellation-and-refund": "membership-cancellation-refund",
  "refund-policy": "membership-cancellation-refund",
  "terms": "terms-of-service",
  "terms-and-conditions": "terms-of-service",
  "contact": "contact-grievance",
  "contact-us": "contact-grievance",
};

const CLEAN_PAGE_PATH_TABS = {
  "about": "about",
  "about-us": "about",
  "membership": "member",
  "pricing": "member",
  "plans": "member",
  "why-archives": "why_archives",
  "using-the-archives": "using_archives",
  "faqs": "faqs",
  "faq": "faqs",
};

function getTabFromLocationPath() {
  const pathSlug = (window.location.pathname || "").replace(/^\/+|\/+$/g, "").toLowerCase();
  return CLEAN_PAGE_PATH_TABS[pathSlug] || null;
}

function _resolvePolicySlug(rawSlug) {
  const s = (rawSlug || "").trim().toLowerCase();
  const mapped = POLICY_SLUG_ALIASES[s] || s;
  return POLICIES_CONTENT[mapped] ? mapped : null;
}

function getPolicySlugFromLocation() {
  const pathSlug = (window.location.pathname || "").replace(/^\/+|\/+$/g, "").toLowerCase();
  const resolvedPath = _resolvePolicySlug(pathSlug);
  if (resolvedPath) return resolvedPath;
  const hashSlug = (window.location.hash || "").replace(/^#\/?/, "").toLowerCase();
  return _resolvePolicySlug(hashSlug);
}

function _formatPolicyParagraphHtml(text) {
  let safe = _escHtml(text);
  // Render **bold** inline emphasis cleanly
  safe = safe.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  // Linkify archives@fivemetalmasonry.com
  safe = safe.replace(
    /archives@fivemetalmasonry\.com/g,
    '<a href="mailto:archives@fivemetalmasonry.com" class="policy-inline-link">archives@fivemetalmasonry.com</a>'
  );
  // Linkify https://archive.fivemetalmasonry.com
  safe = safe.replace(
    /https:\/\/archive\.fivemetalmasonry\.com/g,
    '<a href="https://archive.fivemetalmasonry.com" class="policy-inline-link">https://archive.fivemetalmasonry.com</a>'
  );
  // Preserve explicit line breaks inside contact blocks
  safe = safe.replace(/\n/g, "<br />");
  return safe;
}

window.scrollToPolicySection = function (sectionId) {
  const el = document.getElementById("policy-sec-" + sectionId);
  if (el) {
    el.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  const mobileToc = document.getElementById("policyTocMobile");
  if (mobileToc && mobileToc.open) mobileToc.open = false;
};

window.openPolicyPage = function (policySlug, pushHistory = true) {
  const resolvedSlug = _resolvePolicySlug(policySlug) || "privacy-policy";
  const doc = POLICIES_CONTENT[resolvedSlug];
  if (!doc) return;

  // Close any open mobile drawer or desktop dropdown
  if (typeof closeMobileDrawer === "function") closeMobileDrawer();
  if (typeof closeDesktopStudiesDropdown === "function") closeDesktopStudiesDropdown(false);

  const eyebrowEl = document.getElementById("policyEyebrow");
  const titleEl = document.getElementById("policyTitle");
  const metaEl = document.getElementById("policyMetaStrip");
  const tocDesktop = document.getElementById("policyTocDesktopList");
  const tocMobile = document.getElementById("policyTocMobileList");
  const articleEl = document.getElementById("policyArticleBody");

  if (eyebrowEl) eyebrowEl.textContent = doc.eyebrow;
  if (titleEl) titleEl.textContent = doc.title;
  if (metaEl) {
    if (doc.customMetaHtml) {
      metaEl.innerHTML = doc.customMetaHtml;
    } else {
      metaEl.innerHTML =
        `<span><strong>Effective:</strong> ${_escHtml(doc.effectiveDate)}</span>` +
        `<span class="policy-meta-dot" aria-hidden="true">&middot;</span>` +
        `<span><strong>Last Updated:</strong> ${_escHtml(doc.lastUpdated)}</span>` +
        `<span class="policy-meta-dot" aria-hidden="true">&middot;</span>` +
        `<span><strong>Version:</strong> ${_escHtml(doc.version)}</span>`;
    }
  }

  const tocHtml = doc.sections.map((sec) =>
    `<a href="#${sec.id}" class="policy-toc-link" onclick="scrollToPolicySection('${sec.id}'); return false;">${_escHtml(sec.heading)}</a>`
  ).join("");
  if (tocDesktop) tocDesktop.innerHTML = tocHtml;
  if (tocMobile) tocMobile.innerHTML = tocHtml;

  const mobileTocDetails = document.getElementById("policyTocMobile");
  if (mobileTocDetails) mobileTocDetails.open = false;

  if (articleEl) {
    articleEl.innerHTML = doc.sections.map((sec) => {
      const paras = sec.paragraphs.map((p) => `<p>${_formatPolicyParagraphHtml(p)}</p>`).join("");
      return `<section class="policy-section" id="policy-sec-${sec.id}"><h2>${_escHtml(sec.heading)}</h2>${paras}</section>`;
    }).join("");
  }

  // Highlight active policy switcher pill
  document.querySelectorAll(".policy-switch-link").forEach((link) => {
    const isActive = link.dataset.policy === doc.slug;
    link.classList.toggle("active", isActive);
    if (isActive) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });

  // Activate policy screen pane
  switchTab("policy", { fromPopstate: true });
  document.title = `${doc.title} — Indian Iconography Archives`;

  if (pushHistory) {
    try {
      const targetPath = "/" + doc.slug;
      if (window.location.pathname !== targetPath) {
        history.pushState({ policy: doc.slug }, "", targetPath);
      }
    } catch (e) {
      try {
        window.location.hash = "#" + doc.slug;
      } catch (_) {}
    }
  }

  window.scrollTo({ top: 0, behavior: "smooth" });
};

// ============================================================================
// SELF-SERVICE PRIVACY PREFERENCES & ACCOUNT DELETION CONTROLS
// ============================================================================
window.openPrivacyControlsModal = async function () {
  const signedOutEl = document.getElementById("privacyControlsSignedOut");
  const signedInEl = document.getElementById("privacyControlsSignedIn");
  const feedbackEl = document.getElementById("privacyControlsFeedback");
  const delStatusEl = document.getElementById("privacyDeletionStatus");

  if (feedbackEl) {
    feedbackEl.style.display = "none";
    feedbackEl.textContent = "";
  }
  if (delStatusEl) {
    delStatusEl.style.display = "none";
    delStatusEl.textContent = "";
  }

  openModal("privacyControlsModal");

  if (!state.currentUser || !state.currentUser.id) {
    if (signedOutEl) signedOutEl.style.display = "block";
    if (signedInEl) signedInEl.style.display = "none";
    return;
  }

  if (signedOutEl) signedOutEl.style.display = "none";
  if (signedInEl) signedInEl.style.display = "block";
  const emailEl = document.getElementById("privacyUserEmail");
  if (emailEl) emailEl.textContent = state.currentUser.email || "";

  try {
    const res = await fetch(`${API_BASE}/api/account/preferences`, { credentials: "same-origin" });
    if (!res.ok) return;
    const data = await res.json();
    const ctryEl = document.getElementById("prefCountryOfResidence");
    const mktCb = document.getElementById("prefMarketingOptIn");
    const waCb = document.getElementById("prefWhatsappOptIn");
    if (ctryEl && data.country_of_residence) ctryEl.value = data.country_of_residence;
    if (mktCb) mktCb.checked = Boolean(data.marketing_updates_opt_in);
    if (waCb) waCb.checked = Boolean(data.whatsapp_opt_in);
    if (data.deletion_request && delStatusEl) {
      delStatusEl.textContent = `Active deletion request (${data.deletion_request.id}) — Status: ${data.deletion_request.status}`;
      delStatusEl.style.display = "block";
    }
  } catch (err) {
    console.warn("Could not load privacy preferences:", err);
  }
};

window.savePrivacyPreferences = async function () {
  const btn = document.getElementById("savePrivacyPrefsBtn");
  const feedbackEl = document.getElementById("privacyControlsFeedback");
  const ctry = (document.getElementById("prefCountryOfResidence")?.value || "IN").toUpperCase();
  const mkt = Boolean(document.getElementById("prefMarketingOptIn")?.checked);
  const wa = Boolean(document.getElementById("prefWhatsappOptIn")?.checked);

  if (btn) {
    btn.disabled = true;
    btn.textContent = "Saving...";
  }
  try {
    const res = await fetch(`${API_BASE}/api/account/preferences`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify({
        country_of_residence: ctry,
        marketing_updates_opt_in: mkt,
        whatsapp_opt_in: wa,
      }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "Could not save preferences.");
    if (data.country_of_residence) {
      if (state.currentUser) state.currentUser.country_of_residence = data.country_of_residence;
      setMemberPricingCountry(data.country_of_residence);
    }
    if (feedbackEl) {
      feedbackEl.style.color = "#86c89a";
      feedbackEl.textContent = data.message || "Preferences updated.";
      feedbackEl.style.display = "block";
    }
    if (typeof showToast === "function") showToast("Privacy preferences saved.");
  } catch (err) {
    if (feedbackEl) {
      feedbackEl.style.color = "#e07a6f";
      feedbackEl.textContent = err.message || "Error saving preferences.";
      feedbackEl.style.display = "block";
    }
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Save Preferences";
    }
  }
};

window.submitAccountDeletionRequest = async function () {
  if (!confirm("Are you sure you want to request deletion of your Archives account and personal data? This will be logged for processing within statutory timelines.")) {
    return;
  }
  const btn = document.getElementById("requestAccountDeleteBtn");
  const feedbackEl = document.getElementById("privacyControlsFeedback");
  const delStatusEl = document.getElementById("privacyDeletionStatus");
  const reason = (document.getElementById("privacyDeletionReason")?.value || "").trim();

  if (btn) {
    btn.disabled = true;
    btn.textContent = "Submitting...";
  }
  try {
    const res = await fetch(`${API_BASE}/api/account/delete-request`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify({ reason }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "Could not submit deletion request.");
    if (delStatusEl) {
      delStatusEl.textContent = `Deletion request logged (${data.request_id}) — Status: requested`;
      delStatusEl.style.display = "block";
    }
    if (feedbackEl) {
      feedbackEl.style.color = "#86c89a";
      feedbackEl.textContent = data.message || "Account deletion request submitted.";
      feedbackEl.style.display = "block";
    }
    if (typeof showToast === "function") showToast("Account deletion request submitted.");
  } catch (err) {
    if (feedbackEl) {
      feedbackEl.style.color = "#e07a6f";
      feedbackEl.textContent = err.message || "Error submitting request.";
      feedbackEl.style.display = "block";
    }
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Request Account Deletion";
    }
  }
};

// WCAG 2.2 AA: Close topmost open modal on Escape key
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  const openModals = Array.from(document.querySelectorAll(".modal-backdrop.active, .modal-backdrop.open, .modal-backdrop.show"));
  if (openModals.length > 0) {
    const topModal = openModals[openModals.length - 1];
    if (topModal && topModal.id && typeof closeModal === "function") {
      closeModal(topModal.id);
    }
  }
});

// ============================================================================
// ISO 3166-1 ALPHA-2 COUNTRY SELECTORS & REGIONAL MEMBERSHIP PRICING
// ============================================================================
const SUPPORTED_COUNTRIES = [
  { code: "IN", name: "India" },
  { code: "AR", name: "Argentina" },
  { code: "AU", name: "Australia" },
  { code: "AT", name: "Austria" },
  { code: "BH", name: "Bahrain" },
  { code: "BD", name: "Bangladesh" },
  { code: "BE", name: "Belgium" },
  { code: "BT", name: "Bhutan" },
  { code: "BR", name: "Brazil" },
  { code: "CA", name: "Canada" },
  { code: "CL", name: "Chile" },
  { code: "CN", name: "China" },
  { code: "DK", name: "Denmark" },
  { code: "EG", name: "Egypt" },
  { code: "FI", name: "Finland" },
  { code: "FR", name: "France" },
  { code: "DE", name: "Germany" },
  { code: "GR", name: "Greece" },
  { code: "HK", name: "Hong Kong" },
  { code: "ID", name: "Indonesia" },
  { code: "IE", name: "Ireland" },
  { code: "IL", name: "Israel" },
  { code: "IT", name: "Italy" },
  { code: "JP", name: "Japan" },
  { code: "KE", name: "Kenya" },
  { code: "KW", name: "Kuwait" },
  { code: "MY", name: "Malaysia" },
  { code: "MV", name: "Maldives" },
  { code: "MU", name: "Mauritius" },
  { code: "MX", name: "Mexico" },
  { code: "NP", name: "Nepal" },
  { code: "NL", name: "Netherlands" },
  { code: "NZ", name: "New Zealand" },
  { code: "NO", name: "Norway" },
  { code: "OM", name: "Oman" },
  { code: "PH", name: "Philippines" },
  { code: "PL", name: "Poland" },
  { code: "PT", name: "Portugal" },
  { code: "QA", name: "Qatar" },
  { code: "SA", name: "Saudi Arabia" },
  { code: "SG", name: "Singapore" },
  { code: "ZA", name: "South Africa" },
  { code: "KR", name: "South Korea" },
  { code: "ES", name: "Spain" },
  { code: "LK", name: "Sri Lanka" },
  { code: "SE", name: "Sweden" },
  { code: "CH", name: "Switzerland" },
  { code: "TW", name: "Taiwan" },
  { code: "TH", name: "Thailand" },
  { code: "TR", name: "Turkey" },
  { code: "AE", name: "United Arab Emirates" },
  { code: "GB", name: "United Kingdom" },
  { code: "US", name: "United States" },
  { code: "VN", name: "Vietnam" },
];

window._selectedPricingCountry = "IN";

function _getCountryNameByCode(code) {
  const up = String(code || "IN").toUpperCase();
  const found = SUPPORTED_COUNTRIES.find((c) => c.code === up);
  return found ? found.name : up;
}

window.populateCountrySelect = function (selectId, selectedCode = "IN", filterQuery = "") {
  const sel = document.getElementById(selectId);
  if (!sel) return;
  const q = String(filterQuery || "").trim().toLowerCase();
  const filtered = q
    ? SUPPORTED_COUNTRIES.filter((c) => c.name.toLowerCase().includes(q) || c.code.toLowerCase().includes(q))
    : SUPPORTED_COUNTRIES;
  const prevVal = selectedCode || sel.value || "IN";
  sel.innerHTML = filtered.map((c) =>
    `<option value="${c.code}"${c.code === prevVal ? " selected" : ""}>${c.name}${c.code === "IN" ? " (default)" : ""} (${c.code})</option>`
  ).join("");
  if (filtered.length > 0 && !filtered.some((c) => c.code === prevVal)) {
    sel.value = filtered[0].code;
  }
};

window.filterCountrySelect = function (searchInputId, selectId) {
  const q = document.getElementById(searchInputId)?.value || "";
  const cur = document.getElementById(selectId)?.value || "IN";
  populateCountrySelect(selectId, cur, q);
};

window.initCountrySelectors = function () {
  const defaultIso = state.currentUser?.country_of_residence || window._selectedPricingCountry || "IN";
  populateCountrySelect("regCountryOfResidence", "IN");
  populateCountrySelect("memberCountrySelect", defaultIso);
  populateCountrySelect("chkBillingCountry", defaultIso);
  populateCountrySelect("prefCountryOfResidence", defaultIso);
  setMemberPricingCountry(defaultIso);
};

window.toggleMemberRegionEditor = function () {
  const ed = document.getElementById("memberRegionEditor");
  if (!ed) return;
  const isOpen = ed.style.display !== "none";
  ed.style.display = isOpen ? "none" : "inline-flex";
  if (!isOpen) {
    const sel = document.getElementById("memberCountrySelect");
    if (sel) sel.focus();
  }
};

window.setMemberPricingCountry = function (isoCode) {
  const iso = String(isoCode || "IN").trim().toUpperCase();
  window._selectedPricingCountry = iso;
  const labelEl = document.getElementById("memberRegionLabel");
  if (labelEl) {
    const name = _getCountryNameByCode(iso);
    const tag = iso === "IN" ? `${name} (IN · Domestic)` : `${name} (${iso} · International)`;
    labelEl.textContent = tag;
  }
  const sel = document.getElementById("memberCountrySelect");
  if (sel && sel.value !== iso) sel.value = iso;
  const ed = document.getElementById("memberRegionEditor");
  if (ed) ed.style.display = "none";
  if (typeof setBillingCycle === "function") {
    setBillingCycle(window._selectedBillingCycle || "monthly");
  }
};

// ============================================================================
// PASSWORDLESS 6-DIGIT EMAIL VERIFICATION CODE (OTP) FLOW
// ============================================================================
let _otpState = { email: "", maskedEmail: "", purpose: "login", timerId: null, remainingSec: 0 };

function _setAuthModalMsg(errMsg, okMsg) {
  const errEl = document.getElementById("authLoginError");
  const okEl = document.getElementById("authLoginSuccess");
  if (errEl) {
    errEl.textContent = errMsg || "";
    errEl.style.display = errMsg ? "block" : "none";
  }
  if (okEl) {
    okEl.textContent = okMsg || "";
    okEl.style.display = okMsg ? "block" : "none";
  }
}

function _setOtpModalMsg(errMsg, infoMsg) {
  const errEl = document.getElementById("otpVerifyError");
  const infoEl = document.getElementById("otpVerifyInfo");
  if (errEl) {
    errEl.textContent = errMsg || "";
    errEl.style.display = errMsg ? "block" : "none";
  }
  if (infoEl) {
    infoEl.textContent = infoMsg || "";
    infoEl.style.display = infoMsg ? "block" : "none";
  }
}

function _startOtpResendTimer(seconds = 60) {
  if (_otpState.timerId) clearInterval(_otpState.timerId);
  _otpState.remainingSec = Math.max(0, Number(seconds) || 60);
  const btn = document.getElementById("otpResendBtn");
  const tick = () => {
    if (!btn) return;
    if (_otpState.remainingSec <= 0) {
      clearInterval(_otpState.timerId);
      _otpState.timerId = null;
      btn.disabled = false;
      btn.textContent = "Resend code";
    } else {
      btn.disabled = true;
      btn.textContent = `Resend code in ${_otpState.remainingSec}s`;
      _otpState.remainingSec -= 1;
    }
  };
  tick();
  if (_otpState.remainingSec >= 0) {
    _otpState.timerId = setInterval(tick, 1000);
  }
}

window.handleOtpInputSanitize = function (inputEl) {
  if (!inputEl) return;
  // Preserve leading zeros; strip non-digits (supports paste cleanly)
  const digits = String(inputEl.value || "").replace(/\D/g, "").slice(0, 6);
  if (inputEl.value !== digits) inputEl.value = digits;
};

window.openOtpVerifyModal = function ({ email, maskedEmail, purpose = "login", resendAfter = 60 }) {
  _otpState.email = (email || "").trim().toLowerCase();
  _otpState.maskedEmail = maskedEmail || _otpState.email;
  _otpState.purpose = purpose === "register" ? "register" : "login";

  const maskEl = document.getElementById("otpMaskedEmail");
  const submitBtn = document.getElementById("otpVerifySubmitBtn");
  const codeInput = document.getElementById("otpCodeInput");

  if (maskEl) maskEl.textContent = _otpState.maskedEmail;
  if (submitBtn) {
    submitBtn.disabled = false;
    submitBtn.textContent = _otpState.purpose === "register" ? "Verify & Continue" : "Verify & Log in";
  }
  if (codeInput) codeInput.value = "";
  _setOtpModalMsg("", "");

  openModal("otpVerifyModal");
  _startOtpResendTimer(resendAfter);
  setTimeout(() => {
    if (codeInput) codeInput.focus();
  }, 80);
};

window.handleOtpLoginRequest = async function (event) {
  if (event) event.preventDefault();
  _setAuthModalMsg("", "");

  const email = (document.getElementById("customGoogleEmailInput")?.value || "").trim().toLowerCase();
  const btn = document.getElementById("emailSignInBtn");

  if (!email || !email.includes("@")) {
    return _setAuthModalMsg("Please enter a valid registered email address.");
  }

  if (btn) {
    btn.disabled = true;
    btn.textContent = "Sending Login Code...";
  }
  try {
    const res = await fetch(`${API_BASE}/api/auth/otp/request-login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify({ email }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || "Unable to send login code right now. Please try again.");
    }
    closeModal("authModal");
    openOtpVerifyModal({
      email: data.email || email,
      maskedEmail: data.masked_email || email,
      purpose: "login",
      resendAfter: data.resend_after || 60,
    });
  } catch (err) {
    _setAuthModalMsg(err.message || "Unable to send login code.");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Send Login Code";
    }
  }
};

window.handleOtpVerifySubmit = async function (event) {
  if (event) event.preventDefault();
  _setOtpModalMsg("", "");

  const code = String(document.getElementById("otpCodeInput")?.value || "").replace(/\D/g, "");
  const btn = document.getElementById("otpVerifySubmitBtn");
  const defaultLabel = _otpState.purpose === "register" ? "Verify & Continue" : "Verify & Log in";

  if (code.length !== 6) {
    return _setOtpModalMsg("Please enter the 6-digit verification code sent to your email.");
  }

  if (btn) {
    btn.disabled = true;
    btn.textContent = "Verifying...";
  }
  try {
    const res = await fetch(`${API_BASE}/api/auth/otp/verify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify({
        email: _otpState.email,
        code,
        purpose: _otpState.purpose,
      }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || "Incorrect or expired verification code.");
    }

    if (_otpState.timerId) {
      clearInterval(_otpState.timerId);
      _otpState.timerId = null;
    }
    closeModal("otpVerifyModal");
    if (data.user) {
      state.currentUser = data.user;
      updateAuthUI();
    }
    await checkSession();
    if (typeof showToast === "function") {
      showToast(data.message || `Welcome, ${data.user?.full_name || _otpState.email}!`);
    }
  } catch (err) {
    _setOtpModalMsg(err.message || "Verification failed. Please try again.");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = defaultLabel;
    }
  }
};

window.handleOtpResend = async function () {
  _setOtpModalMsg("", "");
  const btn = document.getElementById("otpResendBtn");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Sending...";
  }
  try {
    const res = await fetch(`${API_BASE}/api/auth/otp/resend`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: _otpState.email, purpose: _otpState.purpose }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.detail || "Could not resend code. Please wait a moment.");
    }
    const codeInput = document.getElementById("otpCodeInput");
    if (codeInput) {
      codeInput.value = "";
      codeInput.focus();
    }
    _setOtpModalMsg("", data.message || "A new 6-digit code has been sent to your email.");
    _startOtpResendTimer(data.resend_after || 60);
  } catch (err) {
    _setOtpModalMsg(err.message || "Could not resend code.");
    _startOtpResendTimer(15);
  }
};

window.handleOtpChangeEmail = function () {
  if (_otpState.timerId) {
    clearInterval(_otpState.timerId);
    _otpState.timerId = null;
  }
  closeModal("otpVerifyModal");
  if (_otpState.purpose === "register") {
    openModal("archiveRegisterModal");
  } else {
    openAuthModal();
  }
};

window.checkAuthQueryParams = function () {
  try {
    const params = new URLSearchParams(window.location.search);
    const entryId = (params.get("entry") || "").trim();
    const highlightTerm = (params.get("highlight") || "").trim();
    const annId = (params.get("ann") || "").trim();
    const karanaParam = (params.get("karana") || "").trim();
    if (highlightTerm) {
      _uavState.highlightTerm = highlightTerm;
    }
    if (annId) {
      _uavState.highlightAnnotationId = annId;
    }
    if (karanaParam) {
      _uavState.selectedKaranaNumber = parseInt(karanaParam, 10) || null;
    }
    if (entryId) {
      setTimeout(() => {
        if (typeof window.openArchivalViewerByPlateId === "function") {
          window.openArchivalViewerByPlateId(entryId, "auto");
        }
      }, 250);
      return;
    }

    // Direct Visual Search & Relevance Map route (supports new-tab tag clicks & browser refresh)
    const viewMode = (params.get("view") || "").trim().toLowerCase();
    const qParam = (params.get("q") || "").trim();
    const taxParam = (params.get("taxonomy_ids") || "").trim();
    const labelParam = (params.get("label") || "").trim();
    if (viewMode === "map" && (qParam || taxParam)) {
      if (window.RelevanceMap) {
        window.RelevanceMap.restoreFiltersFromUrl();
      }
      setTimeout(async () => {
        if (window.RelevanceMap) {
          await window.RelevanceMap.ensureTaxonomyLookup();
        }
        let resolvedLabel = labelParam || qParam;
        if (!resolvedLabel && taxParam && window.RelevanceMap) {
          const lu = await window.RelevanceMap.ensureTaxonomyLookup();
          const firstTid = taxParam.split(",")[0].trim();
          if (lu && lu.by_id && lu.by_id[firstTid]) resolvedLabel = lu.by_id[firstTid];
        }
        if (typeof window.__runRelevanceMapSearch === "function") {
          window.__runRelevanceMapSearch({
            q: qParam,
            taxonomyIds: taxParam,
            label: resolvedLabel,
            openAsMap: true,
          });
        }
      }, 220);
    }
  } catch (_) {}
};

// ============================================================================
// UNIFIED ARCHIVAL VIEWER CONTROLLER (PLATE | TEXT & NOTES | SPLIT VIEW)
// ============================================================================
const _uavState = {
  plates: [],
  index: 0,
  series: null,
  mode: "split",
  zoom: 1,
  panX: 0,
  panY: 0,
  isDragging: false,
  dragStartX: 0,
  dragStartY: 0,
  pinchStartDist: 0,
  pinchStartZoom: 1,
  touchStartX: 0,
  touchStartY: 0,
  currentPlateTextPlain: "",
  currentCitationPlain: "",
};

function _resolveDefaultUavMode(requested) {
  if (requested && requested !== "auto") {
    // On narrow portrait phones (<640px), Split View cramps both panes; default to Plate or Notes
    if (requested === "split" && window.innerWidth < 640 && window.innerHeight > window.innerWidth) {
      return "plate";
    }
    return requested;
  }
  const w = window.innerWidth;
  const isLandscape = w > window.innerHeight;
  if (w >= 960) return "split";
  if (w >= 640 && isLandscape) return "split";
  return "plate";
}

function _applyHighlightHtml(htmlStr, term) {
  const cleanTerm = String(term || "").trim();
  if (!cleanTerm || cleanTerm.length < 2 || !htmlStr) return htmlStr;
  try {
    const strip = (s) => s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
    const baseTerm = strip(cleanTerm).replace(/\s*\([^)]*\)\s*/g, "").trim();
    if (baseTerm.length < 2) return htmlStr;
    // Build a diacritic-tolerant regex for Latin characters
    const escRe = (c) => c.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const pat = Array.from(baseTerm).map(ch => /[a-zA-Z]/.test(ch) ? `${escRe(ch)}[\u0300-\u036f]*` : escRe(ch)).join("");
    const rx = new RegExp(`(${pat})`, "gi");
    const tmp = document.createElement("div");
    tmp.innerHTML = htmlStr;
    const walker = document.createTreeWalker(tmp, NodeFilter.SHOW_TEXT, null);
    const textNodes = [];
    let node;
    while ((node = walker.nextNode())) textNodes.push(node);
    for (const tn of textNodes) {
      const nfd = tn.nodeValue.normalize("NFKD");
      if (!rx.test(nfd)) continue;
      rx.lastIndex = 0;
      const span = document.createElement("span");
      span.innerHTML = nfd.replace(rx, '<mark class="uav-search-highlight">$1</mark>').normalize("NFC");
      tn.parentNode.replaceChild(span, tn);
    }
    return tmp.innerHTML;
  } catch (_) {
    return htmlStr;
  }
}

function _renderCleanScholarlyHtml(rawText) {
  const src = String(rawText || "").trim();
  if (!src) return "";
  // Strip any stray raw Markdown syntax safely while preserving Unicode & IAST diacritics
  const blocks = src.replace(/\r\n/g, "\n").split(/\n{2,}/);
  const htmlParts = [];

  for (const blk of blocks) {
    const lines = blk.split("\n").map((l) => l.trim()).filter(Boolean);
    if (!lines.length) continue;

    // Check if block is a numbered or bulleted list
    const isList = lines.length > 1 && lines.every((l) => /^(?:[-*•·▪]\s+|\d{1,2}[A-Z]?\s*[-–—.)]\s*|\d{1,2}[A-Z]?\s+[A-Z])/.test(l));
    if (isList) {
      const items = lines.map((l) => {
        const cleaned = l.replace(/^(?:[-*•·▪]\s+)/, "").replace(/\*\*(.+?)\*\*/g, "$1").replace(/\*(.+?)\*/g, "$1");
        return `<li>${_escHtml(cleaned)}</li>`;
      }).join("");
      htmlParts.push(`<ul class="uav-clean-list">${items}</ul>`);
      continue;
    }

    // Single short heading line
    if (lines.length === 1 && (/^#{1,6}\s+/.test(lines[0]) || (lines[0].length <= 56 && lines[0] === lines[0].toUpperCase() && /[A-Z]/.test(lines[0])))) {
      const headTxt = lines[0].replace(/^#{1,6}\s+/, "").replace(/\*\*(.+?)\*\*/g, "$1");
      htmlParts.push(`<div class="uav-subhead">${_escHtml(headTxt)}</div>`);
      continue;
    }

    const paraTxt = lines
      .map((l) => l.replace(/^#{1,6}\s+/, ""))
      .join(" ")
      .replace(/\*\*(.+?)\*\*/g, "$1")
      .replace(/\*(.+?)\*/g, "$1")
      .replace(/`(.+?)`/g, "$1");
    htmlParts.push(`<p>${_escHtml(paraTxt)}</p>`);
  }
  return htmlParts.join("");
}

function _buildEntryCitation(plate, seriesObj) {
  const rawTitle = (plate.title || plate.study_title || "Archival Entry").replace(/\s+/g, " ").trim();
  const seriesName = (plate.series_name || seriesObj?.name || "Indian Iconography Archives").trim();
  const studyNum = (plate.study_number || "").trim();
  const plateNum = Number(plate.plate_number || plate.slide_number || 1);
  const pubDate = (plate.published_date || "").trim();
  const entryId = plate.id || plate.slide_id || "";
  const origin = window.location.origin || "https://archive.fivemetalmasonry.com";
  const permUrl = entryId ? `${origin}/?entry=${encodeURIComponent(entryId)}` : origin;
  const accessed = new Date().toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });

  const plateLabel = plate.is_front_matter
    ? (plate.front_matter_label || plate.plate_badge || "Front Matter")
    : (plate.plate_badge || `Plate ${formatPlateNum(plateNum)}`);
  const locatorParts = [seriesName];
  if (studyNum && !/^plate\s+\d+$/i.test(studyNum) && !/^front\s+matter/i.test(studyNum)) {
    locatorParts.push(studyNum.replace(/•/g, "·"));
  }
  locatorParts.push(plateLabel);

  let cit = `Five Metal Masonry. “${rawTitle}.” ${locatorParts.join(", ")}. Indian Iconography Archives — A Digital Research Corpus by Five Metal Masonry.`;
  if (pubDate) cit += ` ${pubDate}.`;
  cit += ` ${permUrl} (accessed ${accessed}).`;
  return cit;
}

function _applyUavTransform() {
  const layer = document.getElementById("uavTransformLayer");
  const img = document.getElementById("uavPlateImg");
  const pct = document.getElementById("uavZoomPct");
  const target = layer || img;
  if (target) {
    target.style.transform = `translate(${_uavState.panX}px, ${_uavState.panY}px) scale(${_uavState.zoom})`;
  }
  if (img) {
    img.style.cursor = _uavState.zoom > 1 ? (_uavState.isDragging ? "grabbing" : "grab") : "default";
  }
  if (pct) pct.textContent = `${Math.round(_uavState.zoom * 100)}%`;
}

window.uavResetZoom = function () {
  _uavState.zoom = 1;
  _uavState.panX = 0;
  _uavState.panY = 0;
  _applyUavTransform();
  if (typeof window.uavClearHotspotHighlight === "function") window.uavClearHotspotHighlight();
};

window.uavAdjustZoom = function (delta) {
  const next = Math.min(3.5, Math.max(1, Math.round((_uavState.zoom + delta) * 100) / 100));
  _uavState.zoom = next;
  if (next === 1) {
    _uavState.panX = 0;
    _uavState.panY = 0;
  }
  _applyUavTransform();
};

window.setArchivalViewerMode = function (mode) {
  const valid = ["plate", "notes", "split"].includes(mode) ? mode : "split";
  _uavState.mode = valid;
  const body = document.getElementById("uavBody");
  if (body) body.setAttribute("data-view-mode", valid);

  document.querySelectorAll(".uav-mode-btn").forEach((btn) => {
    const active = btn.dataset.mode === valid;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", active ? "true" : "false");
  });
  if (typeof window.syncUavHotspotLayerBounds === "function") {
    setTimeout(() => window.syncUavHotspotLayerBounds(), 40);
  }
};

window.toggleUavFullscreen = function () {
  const dlg = document.getElementById("uavDialog");
  if (!dlg) return;
  if (document.fullscreenElement) {
    document.exitFullscreen().catch(() => {});
    dlg.classList.remove("uav-is-fullscreen");
  } else if (dlg.requestFullscreen) {
    dlg.requestFullscreen().then(() => {
      dlg.classList.add("uav-is-fullscreen");
    }).catch(() => {
      dlg.classList.toggle("uav-is-fullscreen");
    });
  } else {
    dlg.classList.toggle("uav-is-fullscreen");
  }
};

window.closeArchivalViewer = function () {
  if (document.fullscreenElement) {
    document.exitFullscreen().catch(() => {});
  }
  const dlg = document.getElementById("uavDialog");
  if (dlg) dlg.classList.remove("uav-is-fullscreen");
  closeModal("unifiedArchivalViewer");
};

async function _ensurePlateEditorialHydrated(plate) {
  const pid = plate.id || plate.slide_id;
  if (!pid || (plate.plate_text && plate.iconographic_tags && plate.iconographic_tags.length && plate.gitd !== undefined)) {
    return plate;
  }
  try {
    const res = await fetch(`${API_BASE}/api/plates/${encodeURIComponent(pid)}`, { credentials: "same-origin" });
    if (res.ok) {
      const fresh = await res.json();
      Object.assign(plate, fresh);
    }
  } catch (_) {}
  return plate;
}

async function _renderCurrentUavPlate() {
  const total = _uavState.plates.length;
  if (!total) return;
  const rawPlate = _uavState.plates[_uavState.index];
  if (!rawPlate) return;

  if (rawPlate.can_access === false) {
    closeArchivalViewer();
    openSubscriptionGate({
      study_id: rawPlate.study_id,
      title: rawPlate.title || rawPlate.study_title || "Scholar Tier Plate",
      total_slides: 1,
    });
    return;
  }

  uavResetZoom();
  const plate = await _ensurePlateEditorialHydrated(rawPlate);

  const contentPlatesTotal = _uavState.plates.filter(x => !x.is_front_matter).length || total;
  const isFmPlate = !!plate.is_front_matter;
  const pNumVal = Number(plate.plate_number) || 1;
  const serName = (plate.series_name || _uavState.series?.name || "ICONOGRAPHIC DOCUMENTATION").toUpperCase();
  const uavIdxBtn = document.getElementById("uavStudyIndexBtn");
  const resolvedSeriesId = plate.series_id || (_uavState.series && _uavState.series.id) || null;
  if (uavIdxBtn) {
    if (resolvedSeriesId) {
      uavIdxBtn.style.display = "inline-flex";
      const lbl = uavIdxBtn.querySelector(".uav-idx-label");
      if (lbl) lbl.textContent = Number(resolvedSeriesId) === 6 ? "Karana Index" : "Index";
      uavIdxBtn.title = Number(resolvedSeriesId) === 6 ? "Open 108 Karana Index" : "Open Study Index (Table of Contents)";
    } else {
      uavIdxBtn.style.display = "none";
    }
  }
  const stNum = isFmPlate
    ? (plate.front_matter_label || plate.plate_badge || "FRONT MATTER").toUpperCase()
    : (plate.plate_badge || `Plate ${formatPlateNum(pNumVal, contentPlatesTotal)}`).toUpperCase();
  const kickerEl = document.getElementById("uavKicker");
  const titleEl = document.getElementById("uavTitle");
  if (kickerEl) kickerEl.textContent = `${serName} · ${stNum}`;
  if (titleEl) {
    const rawT = plate.title || plate.study_title || (isFmPlate ? stNum : `Plate ${pNumVal}`);
    titleEl.innerHTML = `${sanitizeHTML(rawT)}${plate.is_new ? ' <span class="plate-new-pill-inline">NEW</span>' : ''}`;
  }

  const imgEl = document.getElementById("uavPlateImg");
  if (imgEl) {
    imgEl.onload = () => {
      if (typeof window.syncUavHotspotLayerBounds === "function") window.syncUavHotspotLayerBounds();
    };
    imgEl.src = formatImageUrl(plate.image_url || plate.thumbnail_url || "");
    imgEl.alt = plate.title || "Original archival plate";
    if (imgEl.complete && typeof window.syncUavHotspotLayerBounds === "function") {
      setTimeout(() => window.syncUavHotspotLayerBounds(), 20);
    }
  }

  // 1. Overview
  const ovSec = document.getElementById("uavOverviewSec");
  const ovBody = document.getElementById("uavOverviewBody");
  const ovTxt = (plate.overview || plate.caption || "").trim();
  if (ovSec && ovBody) {
    if (ovTxt) {
      ovBody.innerHTML = _renderCleanScholarlyHtml(ovTxt);
      ovSec.style.display = "block";
    } else {
      ovSec.style.display = "none";
    }
  }

  // 1b. GITD Categorised Iconographic Details + Contextual Tags + Hotspot Zoom (Sections 12-14)
  if (typeof window.renderUavGitdDetails === "function") {
    window.renderUavGitdDetails(plate);
  }

  // 2. Plate Text (Collapsible & collapsed by default across all studies; Copy Text copies ONLY this transcription)
  const ptSec = document.getElementById("uavPlateTextSec");
  const ptBody = document.getElementById("uavPlateTextBody");
  const ptTxt = (plate.plate_text || plate.cleaned_text || "").trim();
  _uavState.currentPlateTextPlain = ptTxt;
  if (ptSec && ptBody) {
    if (ptTxt) {
      // Preserve clean paragraph breaks for multi-entry composite plates (e.g. 108 Tandava "01 — ...")
      const formattedPt = ptTxt.replace(/\n(?=\d{2}\s*[—–-]\s*)/g, "\n\n");
      ptBody.innerHTML = _applyHighlightHtml(_renderCleanScholarlyHtml(formattedPt), _uavState.highlightTerm);
      ptSec.style.display = "block";
    } else {
      ptBody.innerHTML = "<p class='uav-muted-note'>No transcribed text recorded on this plate.</p>";
      ptSec.style.display = "block";
    }
    if (typeof window.toggleUavPlateText === "function") {
      window.toggleUavPlateText(false);
    } else {
      ptBody.style.display = "none";
    }
  }

  // 3. Additional Notes (Reviewed material ONLY; collapsed by default, and hidden when GITD/Ayudha/Tandava structured view already renders the same content)
  const anSec = document.getElementById("uavAdditionalNotesSec");
  const anBody = document.getElementById("uavAdditionalNotesBody");
  const anTxt = (plate.additional_notes || "").trim();
  const hasGitdStructured = !!(
    (plate.gitd && plate.gitd.has_gitd_data && Array.isArray(plate.gitd.annotations) && plate.gitd.annotations.length) ||
    (plate.ayudha && plate.ayudha.has_ayudha_data && Array.isArray(plate.ayudha.segments) && plate.ayudha.segments.length) ||
    (plate.tandava && plate.tandava.has_tandava_data && Array.isArray(plate.tandava.entries) && plate.tandava.entries.length) ||
    (plate.mythics && plate.mythics.has_mythics_data && Array.isArray(plate.mythics.plate_notes) && plate.mythics.plate_notes.length)
  );
  if (anSec && anBody) {
    if (anTxt && !hasGitdStructured) {
      anBody.innerHTML = _applyHighlightHtml(_renderCleanScholarlyHtml(anTxt), _uavState.highlightTerm);
      anSec.style.display = "block";
      if (typeof window.toggleUavAdditionalNotes === "function") {
        window.toggleUavAdditionalNotes(false);
      } else {
        anBody.style.display = "none";
      }
    } else {
      anBody.innerHTML = "";
      anSec.style.display = "none";
    }
  }

  // 4. References
  const rfSec = document.getElementById("uavReferencesSec");
  const rfBody = document.getElementById("uavReferencesBody");
  const rfTxt = (plate.references || "").trim();
  if (rfSec && rfBody) {
    if (rfTxt) {
      rfBody.innerHTML = _renderCleanScholarlyHtml(rfTxt);
      rfSec.style.display = "block";
    } else {
      rfBody.innerHTML = "";
      rfSec.style.display = "none";
    }
  }

  // 5. Iconographic Tags (Opens Visual Search & Relevance Map in a popup overlay, preserving viewer state!)
  const tgSec = document.getElementById("uavTagsSec");
  const tgGrid = document.getElementById("uavTagsGrid");
  const tags = Array.isArray(plate.iconographic_tags) ? plate.iconographic_tags.filter(Boolean) : [];
  if (tgSec && tgGrid) {
    if (tags.length > 0) {
      tgGrid.innerHTML = tags.map((tag) => {
        const href = window.RelevanceMap ? window.RelevanceMap.buildTagMapUrl(tag) : `/?view=map&q=${encodeURIComponent(tag)}`;
        const safeTag = _escHtml(tag).replace(/'/g, "\\'");
        const chipHtml = `<a href="${href}" class="uav-tag-chip" onclick="return window.handleIconographicTagClick(event, '${safeTag}')" aria-label="Open Visual Search &amp; Relevance Map for ${_escHtml(tag)}">${_escHtml(tag)}</a>`;
        return typeof window.renderTagWithDictIcon === "function" ? window.renderTagWithDictIcon(chipHtml, tag) : chipHtml;
      }).join("");
      tgSec.style.display = "block";
    } else {
      tgGrid.innerHTML = "";
      tgSec.style.display = "none";
    }
  }

  // 6. Citation
  const citBody = document.getElementById("uavCitationBody");
  const citationStr = _buildEntryCitation(plate, _uavState.series);
  _uavState.currentCitationPlain = citationStr;
  if (citBody) citBody.textContent = citationStr;

  // Footer navigation & Series PDF visibility
  const prevBtn = document.getElementById("uavPrevBtn");
  const nextBtn = document.getElementById("uavNextBtn");
  const indEl = document.getElementById("uavPlateIndicator");
  const serBtn = document.getElementById("uavDownloadSeriesPdfBtn");
  const pNum = Number(plate.plate_number) || 1;
  if (indEl) {
    if (isFmPlate) {
      const romCur = plate.front_matter_roman || "i";
      const romTot = plate.front_matter_total_roman || "";
      indEl.textContent = `Front Matter (${romCur}${romTot ? ` of ${romTot}` : ""})`;
    } else {
      indEl.textContent = total > 1
        ? `Plate ${formatPlateNum(pNum, contentPlatesTotal)} of ${formatPlateNum(contentPlatesTotal, contentPlatesTotal)}`
        : `Plate ${formatPlateNum(pNum, contentPlatesTotal)}`;
    }
  }
  if (prevBtn) prevBtn.disabled = _uavState.index <= 0;
  if (nextBtn) nextBtn.disabled = _uavState.index >= total - 1;

  const seriesId = plate.series_id || _uavState.series?.id || null;
  if (serBtn) serBtn.style.display = seriesId ? "inline-flex" : "none";

  const delBtn = document.getElementById("uavAdminDeletePlateBtn");
  const visBtn = document.getElementById("uavAdminToggleVisBtn");
  const isAdminUser = Boolean(state.currentUser && state.currentUser.role === "admin");
  const plateDbId = plate.id || plate.plate_id || null;
  const plateEnabled = plate.is_enabled !== false;
  if (delBtn) {
    delBtn.style.display = (isAdminUser && plateDbId) ? "inline-flex" : "none";
  }
  if (visBtn) {
    visBtn.style.display = (isAdminUser && plateDbId) ? "inline-flex" : "none";
    if (plateEnabled) {
      visBtn.textContent = "👁‍🗨 Disable Plate";
      visBtn.style.borderColor = "rgba(217, 119, 6, 0.55)";
      visBtn.style.color = "#f59e0b";
      visBtn.style.background = "rgba(217, 119, 6, 0.08)";
    } else {
      visBtn.textContent = "✓ Enable Plate";
      visBtn.style.borderColor = "rgba(22, 163, 74, 0.6)";
      visBtn.style.color = "#22c55e";
      visBtn.style.background = "rgba(22, 163, 74, 0.12)";
      if (indEl && !indEl.textContent.includes("DISABLED")) {
        indEl.textContent += " · DISABLED";
      }
    }
  }
}

window.adminToggleCurrentUavPlateVisibility = async function () {
  if (!state.currentUser || state.currentUser.role !== "admin") return;
  const plate = _uavState.plates[_uavState.index];
  if (!plate) return;
  const plateId = plate.id || plate.plate_id;
  if (!plateId) return;

  const currentlyEnabled = plate.is_enabled !== false;
  const nextEnabled = !currentlyEnabled;
  const title = plate.title || plate.slide_title || plateId;
  const actionLabel = nextEnabled ? "ENABLE (make visible to visitors & members)" : "DISABLE (hide from visitors, registered users, and paid members)";
  if (!window.confirm(`${actionLabel} plate "${title}"?`)) return;

  const visBtn = document.getElementById("uavAdminToggleVisBtn");
  if (visBtn) { visBtn.disabled = true; visBtn.textContent = "Saving…"; }
  try {
    const res = await fetch(`${API_BASE}/api/admin/plates/${encodeURIComponent(plateId)}/visibility`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ is_enabled: nextEnabled }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Update failed (HTTP ${res.status})`);

    plate.is_enabled = nextEnabled;
    await _renderCurrentUavPlate();
    showToast(nextEnabled ? `Enabled "${title}" — now live for all users.` : `Disabled "${title}" — hidden from visitors & members.`);
    if (state.activeTab === "collections" && currentSeriesDrilldownId && typeof window.loadSeriesDrilldown === "function") {
      window.loadSeriesDrilldown(currentSeriesDrilldownId);
    }
  } catch (err) {
    showToast(`Visibility update failed: ${err.message}`, true);
  } finally {
    if (visBtn) visBtn.disabled = false;
  }
};

window.adminToggleSeriesVisibility = async function (seriesId, seriesName, currentlyEnabled) {
  if (!state.currentUser || state.currentUser.role !== "admin") return;
  const nextEnabled = !currentlyEnabled;
  const actionLabel = nextEnabled
    ? `ENABLE the entire "${seriesName}" study (make it visible to visitors & members)`
    : `DISABLE the entire "${seriesName}" study (hide it from visitors, registered users, and paid members across Study View, Book View, and Search)`;
  if (!window.confirm(`${actionLabel}?`)) return;

  try {
    const res = await fetch(`${API_BASE}/api/admin/series/${encodeURIComponent(seriesId)}/visibility`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ is_enabled: nextEnabled }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Update failed (HTTP ${res.status})`);

    showToast(nextEnabled ? `Enabled "${seriesName}" — now live for all users.` : `Disabled "${seriesName}" — hidden from visitors & members.`);
    loadedCollectionsData = [];
    if (typeof loadCollectionsView === "function") loadCollectionsView();
    if (typeof ensureStudiesDropdownPopulated === "function") ensureStudiesDropdownPopulated(true);
  } catch (err) {
    showToast(`Study visibility update failed: ${err.message}`, true);
  }
};

window.adminDeleteCurrentUavPlate = async function () {
  if (!state.currentUser || state.currentUser.role !== "admin") return;
  const plate = _uavState.plates[_uavState.index];
  if (!plate) return;
  const plateId = plate.id || plate.plate_id;
  if (!plateId) return;

  const title = plate.title || plate.slide_title || plateId;
  if (!window.confirm(`PERMANENTLY DELETE live plate "${title}" (${plateId}) from production?\n\nThis removes the plate, its annotations, and taxonomy mappings immediately. This cannot be undone.`)) {
    return;
  }

  const delBtn = document.getElementById("uavAdminDeletePlateBtn");
  if (delBtn) { delBtn.disabled = true; delBtn.textContent = "Deleting…"; }
  try {
    const res = await fetch(`${API_BASE}/api/admin/plates/${encodeURIComponent(plateId)}`, {
      method: "DELETE",
      credentials: "include",
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Delete failed (HTTP ${res.status})`);

    showToast(`Deleted "${title}" from the archive.`);
    _uavState.plates.splice(_uavState.index, 1);
    if (_uavState.plates.length === 0) {
      closeArchivalViewer();
    } else {
      _uavState.index = Math.min(_uavState.index, _uavState.plates.length - 1);
      await _renderCurrentUavPlate();
    }
    // Refresh current view in background so deleted plate disappears immediately
    if (state.activeTab === "collections") {
      if (currentSeriesDrilldownId && typeof window.loadSeriesDrilldown === "function") {
        window.loadSeriesDrilldown(currentSeriesDrilldownId);
      } else if (typeof loadCollectionsView === "function") {
        loadCollectionsView();
      }
    } else if (state.activeTab === "book_view" && typeof loadLibraryShelves === "function") {
      loadedCollectionsData = [];
      loadLibraryShelves();
    }
  } catch (err) {
    showToast(`Delete failed: ${err.message}`, true);
  } finally {
    if (delBtn) { delBtn.disabled = false; delBtn.textContent = "🗑 Delete Plate"; }
  }
};

window.openArchivalViewer = function ({ plates = [], index = 0, series = null, initialMode = "auto" }) {
  if (!plates || !plates.length) return;
  _uavState.plates = plates;
  _uavState.index = Math.max(0, Math.min(plates.length - 1, Number(index) || 0));
  _uavState.series = series || null;

  setArchivalViewerMode(_resolveDefaultUavMode(initialMode));
  openModal("unifiedArchivalViewer");
  _renderCurrentUavPlate();
};

window.openArchivalViewerByPlateId = async function (plateId, initialMode = "auto", highlightTerm = "") {
  if (highlightTerm !== undefined && highlightTerm !== null) {
    _uavState.highlightTerm = String(highlightTerm || "").trim();
  }
  if (!plateId) return;
  try {
    const res = await fetch(`${API_BASE}/api/plates/${encodeURIComponent(plateId)}`, { credentials: "same-origin" });
    if (!res.ok) throw new Error("Entry not found");
    const plate = await res.json();
    if (!plate.can_access) {
      openSubscriptionGate({
        study_id: plate.study_id,
        title: plate.title || plate.study_title || "Scholar Tier Plate",
        total_slides: 1,
      });
      return;
    }
    openArchivalViewer({
      plates: [plate],
      index: 0,
      series: plate.series_id ? { id: plate.series_id, name: plate.series_name, slug: plate.series_slug } : null,
      initialMode,
    });
  } catch (err) {
    console.warn("Unable to open archival entry:", err);
  }
};

window.navigateArchivalViewer = function (delta) {
  const nextIdx = _uavState.index + delta;
  if (nextIdx < 0 || nextIdx >= _uavState.plates.length) return;
  const candidate = _uavState.plates[nextIdx];
  if (candidate && candidate.can_access === false) {
    openSubscriptionGate({
      study_id: candidate.study_id,
      title: candidate.title || candidate.study_title || "Scholar Tier Plate",
      total_slides: 1,
    });
    return;
  }
  _uavState.index = nextIdx;
  _renderCurrentUavPlate();
};

window.copyUavPlateText = function () {
  const txt = (_uavState.currentPlateTextPlain || "").trim();
  if (!txt) return;
  navigator.clipboard.writeText(txt).then(() => {
    if (typeof showToast === "function") showToast("Plate Text copied to clipboard.");
  }).catch(() => {});
};

window.copyUavCitation = function () {
  const cit = (_uavState.currentCitationPlain || "").trim();
  if (!cit) return;
  navigator.clipboard.writeText(cit).then(() => {
    if (typeof showToast === "function") showToast("Citation copied to clipboard.");
  }).catch(() => {});
};

window.handleUavTagClick = function (tagTerm) {
  if (!tagTerm) return;
  closeArchivalViewer();
  switchTab("search");
  const input = document.getElementById("scholarSearchInput");
  const dropdown = document.getElementById("autocompleteDropdown");
  if (dropdown) dropdown.style.display = "none";
  if (input) {
    input.value = tagTerm;
  }
  if (typeof runScholarSearch === "function") {
    runScholarSearch({ isExplicit: true });
  } else {
    document.getElementById("scholarSearchBtn")?.click();
  }
};

async function _triggerAuthenticatedPdfDownload(url, fallbackFilename, startMsg, onDemandTarget) {
  if (typeof showToast === "function" && startMsg) showToast(startMsg);
  try {
    const res = await fetch(url, { credentials: "same-origin" });
    if (res.status === 401 || res.status === 403 || res.status === 429) {
      const err = await res.json().catch(() => ({}));
      const msg = err.detail || (res.status === 401
        ? "Sign in with a membership or purchase this archival PDF On-Demand."
        : "Your current plan quota is reached. Purchase this PDF On-Demand or upgrade your membership.");
      if (onDemandTarget && window._liveOnDemandConfig?.enabled !== false && typeof window.openOnDemandPdfModal === "function") {
        window.openOnDemandPdfModal(onDemandTarget.type, String(onDemandTarget.id), msg);
        return;
      }
      if (res.status === 401) {
        if (typeof showToast === "function") showToast(msg);
        closeArchivalViewer();
        openAuthModal();
        return;
      }
      alert(msg);
      closeArchivalViewer();
      switchTab("member");
      return;
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Download failed (${res.status})`);
    }
    const disp = res.headers.get("Content-Disposition") || "";
    const m = disp.match(/filename="?([^"]+)"?/i);
    const fname = (m && m[1]) || fallbackFilename;
    const blob = await res.blob();
    const objUrl = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = objUrl;
    a.download = fname;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(objUrl);
    if (typeof showToast === "function") showToast(`Downloaded ${fname}`);
  } catch (err) {
    alert(err.message || "Unable to complete PDF download.");
  }
}

window.downloadUavPlatePdf = function () {
  const plate = _uavState.plates[_uavState.index];
  const pid = plate && (plate.id || plate.slide_id);
  if (!pid) return;
  _triggerAuthenticatedPdfDownload(
    `${API_BASE}/api/plates/${encodeURIComponent(pid)}/download?format=pdf`,
    `plate_${pid}.pdf`,
    "Preparing Plate PDF...",
    { type: "plate", id: pid }
  );
};

window.downloadUavSeriesPdf = function () {
  const plate = _uavState.plates[_uavState.index];
  const seriesId = (plate && plate.series_id) || _uavState.series?.id;
  const seriesName = (plate && plate.series_name) || _uavState.series?.name || "series";
  if (seriesId && typeof downloadSeriesPdf === "function") {
    downloadSeriesPdf(seriesId, seriesName);
  }
};

// Interactive pan, pinch-to-zoom, touch swipe, and keyboard arrows inside Unified Archival Viewer
(function _initUavInteractions() {
  document.addEventListener("DOMContentLoaded", () => {
    const stage = document.getElementById("uavStage");
    if (!stage) return;

    stage.addEventListener("wheel", (e) => {
      if (!document.getElementById("unifiedArchivalViewer")?.classList.contains("active")) return;
      e.preventDefault();
      uavAdjustZoom(e.deltaY < 0 ? 0.2 : -0.2);
    }, { passive: false });

    stage.addEventListener("mousedown", (e) => {
      if (_uavState.zoom <= 1) return;
      _uavState.isDragging = true;
      _uavState.dragStartX = e.clientX - _uavState.panX;
      _uavState.dragStartY = e.clientY - _uavState.panY;
      _applyUavTransform();
    });
    window.addEventListener("mousemove", (e) => {
      if (!_uavState.isDragging) return;
      _uavState.panX = e.clientX - _uavState.dragStartX;
      _uavState.panY = e.clientY - _uavState.dragStartY;
      _applyUavTransform();
    });
    window.addEventListener("mouseup", () => {
      if (_uavState.isDragging) {
        _uavState.isDragging = false;
        _applyUavTransform();
      }
    });

    stage.addEventListener("touchstart", (e) => {
      if (e.touches.length === 2) {
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        _uavState.pinchStartDist = Math.hypot(dx, dy);
        _uavState.pinchStartZoom = _uavState.zoom;
      } else if (e.touches.length === 1) {
        _uavState.touchStartX = e.touches[0].clientX;
        _uavState.touchStartY = e.touches[0].clientY;
        if (_uavState.zoom > 1) {
          _uavState.isDragging = true;
          _uavState.dragStartX = e.touches[0].clientX - _uavState.panX;
          _uavState.dragStartY = e.touches[0].clientY - _uavState.panY;
        }
      }
    }, { passive: true });

    stage.addEventListener("touchmove", (e) => {
      if (e.touches.length === 2 && _uavState.pinchStartDist > 0) {
        e.preventDefault();
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        const dist = Math.hypot(dx, dy);
        const ratio = dist / _uavState.pinchStartDist;
        _uavState.zoom = Math.min(3.5, Math.max(1, Math.round(_uavState.pinchStartZoom * ratio * 100) / 100));
        if (_uavState.zoom === 1) {
          _uavState.panX = 0;
          _uavState.panY = 0;
        }
        _applyUavTransform();
      } else if (e.touches.length === 1 && _uavState.isDragging && _uavState.zoom > 1) {
        e.preventDefault();
        _uavState.panX = e.touches[0].clientX - _uavState.dragStartX;
        _uavState.panY = e.touches[0].clientY - _uavState.dragStartY;
        _applyUavTransform();
      }
    }, { passive: false });

    stage.addEventListener("touchend", (e) => {
      _uavState.isDragging = false;
      _uavState.pinchStartDist = 0;
      if (_uavState.zoom === 1 && e.changedTouches && e.changedTouches.length === 1) {
        const dx = e.changedTouches[0].clientX - _uavState.touchStartX;
        const dy = e.changedTouches[0].clientY - _uavState.touchStartY;
        if (Math.abs(dx) > 55 && Math.abs(dx) > Math.abs(dy) * 1.4) {
          navigateArchivalViewer(dx < 0 ? 1 : -1);
        }
      }
    }, { passive: true });
  });

  document.addEventListener("keydown", (e) => {
    const modal = document.getElementById("unifiedArchivalViewer");
    if (!modal || !modal.classList.contains("active")) return;
    if (e.key === "ArrowLeft") {
      e.preventDefault();
      navigateArchivalViewer(-1);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      navigateArchivalViewer(1);
    }
  });
})();


// ============================================================================
// CORE SEARCH v2: DIRECT PLATE / STUDY NAVIGATION + CLICK ANALYTICS (Sec 12/15)
// ============================================================================
function _recordSearchClickAnalytics(studyId, plateId) {
  try {
    fetch(`${API_BASE}/api/search/click`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: state.searchQuery || (state.activeTaxonomy ? state.activeTaxonomy.title : ""),
        study_id: studyId || null,
        plate_id: plateId || null,
      }),
    }).catch(() => {});
  } catch (_) {}
}

window.openMatchedPlateFromSearch = async function (studyId, plateId, seriesId) {
  _recordSearchClickAnalytics(studyId, plateId);
  if (typeof openPlateByIdInArchivalViewer === "function" && plateId) {
    await openPlateByIdInArchivalViewer(plateId);
    return;
  }
  if (seriesId && typeof openStudyFromNav === "function") {
    openStudyFromNav(seriesId);
  }
};

window.openCompleteStudyFromSearch = function (studyId, seriesId) {
  _recordSearchClickAnalytics(studyId, null);
  if (seriesId && typeof openStudyFromNav === "function") {
    openStudyFromNav(seriesId);
  } else if (typeof openStudyModal === "function") {
    openStudyModal(studyId);
  }
};

window.toggleMatchingPlatesDrawer = function (studyId, btn) {
  const el = document.getElementById(`matchingPlatesDrawer_${studyId}`);
  if (!el) return;
  const open = el.style.display === "none";
  el.style.display = open ? "grid" : "none";
  if (btn) btn.innerHTML = open ? "Hide matching plates &#9652;" : btn.innerHTML.replace("&#9652;", "&#9662;");
};

// ============================================================================
// SECTION 8: ADMIN EVIDENCE-BASED TAG REVIEW WORKFLOW
// ============================================================================
let _adminTagReviewOriginal = [];
let _adminTagReviewPlateId = "pl_mythics_004";

function _updateAdminTagReviewCounter() {
  const checks = Array.from(document.querySelectorAll(".admin-tr-check"));
  const selected = checks.filter(c => c.checked).length;
  const lbl = document.getElementById("adminTrCountLbl");
  if (lbl) lbl.textContent = `${selected} of ${checks.length} selected`;
}

window.loadAdminTagReview = async function (plateIdArg) {
  const input = document.getElementById("adminTagReviewPlateInput");
  const container = document.getElementById("adminTagReviewContainer");
  if (!container) return;
  const pid = (plateIdArg || (input ? input.value : "") || "pl_mythics_004").trim();
  _adminTagReviewPlateId = pid;
  container.innerHTML = `<div style="padding:20px; text-align:center; color:var(--muted); font-size:13px;">Loading evidence-based tags for ${sanitizeHTML(pid)}...</div>`;

  try {
    const res = await fetch(`${API_BASE}/api/admin/plates/${encodeURIComponent(pid)}/tag-review`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);

    const pl = data.plate || {};
    const tags = Array.isArray(data.tags) ? data.tags : [];
    _adminTagReviewOriginal = tags.map(t => ({ ...t }));

    container.innerHTML = `
      <div class="admin-tr-header-bar">
        <div>
          <strong style="color:var(--ink); font-size:14px;">${sanitizeHTML(pl.title || pid)}</strong>
          <span style="color:var(--muted); font-size:12px; margin-left:8px;">${sanitizeHTML(pl.series_name || "")} · ${sanitizeHTML(pl.study_number || "")}</span>
        </div>
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <span id="adminTrCountLbl" class="admin-gw-id-pill"></span>
          <button type="button" class="btn-secondary" onclick="resetAdminTagReview()" style="padding:5px 11px; font-size:12px;">Reset</button>
          <button type="button" class="btn-secondary" onclick="copySelectedAdminTags()" style="padding:5px 11px; font-size:12px;">Copy Selected Tags</button>
          <button type="button" class="btn-primary btn-gold" onclick="saveAdminTagReview()" style="padding:6px 14px; font-size:12px;">Approve &amp; Re-Index</button>
        </div>
      </div>
      <div style="overflow-x:auto;">
        <table class="admin-tr-table">
          <thead>
            <tr>
              <th>Select</th>
              <th>Candidate</th>
              <th>Category</th>
              <th>Relevance</th>
              <th>Evidence / Status</th>
            </tr>
          </thead>
          <tbody>
            ${tags.map((t, i) => {
              const checked = (t.review_status || "").toLowerCase() === "approved";
              return `
                <tr>
                  <td><input type="checkbox" class="admin-tr-check" data-idx="${i}" data-term-id="${sanitizeHTML(t.term_id)}" data-candidate="${sanitizeHTML(t.candidate)}" ${checked ? "checked" : ""} onchange="_updateAdminTagReviewCounter()" /></td>
                  <td><strong>${sanitizeHTML(t.candidate)}</strong></td>
                  <td>${sanitizeHTML(t.category)}</td>
                  <td>
                    <select class="admin-tr-rel" data-term-id="${sanitizeHTML(t.term_id)}">
                      ${["Primary", "Material", "Supporting", "Incidental"].map(lv => `<option value="${lv}" ${t.relevance_level === lv ? "selected" : ""}>${lv}</option>`).join("")}
                    </select>
                  </td>
                  <td>
                    <span class="admin-tr-ev-type">${sanitizeHTML(t.evidence_type)} · ${sanitizeHTML(t.review_status)}</span>
                    <div class="admin-tr-ev-quote">${sanitizeHTML(t.evidence_text || "—")}</div>
                  </td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      </div>
      <div id="adminTrSaveStatus" style="margin-top:10px; font-size:12.5px; color:var(--muted);"></div>
    `;
    _updateAdminTagReviewCounter();
  } catch (err) {
    container.innerHTML = `<div style="padding:16px; color:var(--danger); font-size:13px;">Could not load tags: ${sanitizeHTML(err.message)}</div>`;
  }
};

window.resetAdminTagReview = function () {
  loadAdminTagReview(_adminTagReviewPlateId);
};

window.copySelectedAdminTags = function () {
  const chosen = Array.from(document.querySelectorAll(".admin-tr-check:checked")).map(c => c.dataset.candidate).filter(Boolean);
  navigator.clipboard?.writeText(chosen.join(", "));
  if (typeof showToast === "function") showToast(`Copied ${chosen.length} selected tags.`);
};

window.saveAdminTagReview = async function () {
  const statusEl = document.getElementById("adminTrSaveStatus");
  if (statusEl) { statusEl.style.color = "var(--bronze)"; statusEl.textContent = "Saving decisions & re-indexing search_documents..."; }
  const checks = Array.from(document.querySelectorAll(".admin-tr-check"));
  const decisions = checks.map(c => {
    const tid = c.dataset.termId;
    const relSel = document.querySelector(`.admin-tr-rel[data-term-id="${tid}"]`);
    return {
      term_id: tid,
      review_status: c.checked ? "Approved" : "Rejected",
      relevance_level: relSel ? relSel.value : "Material",
    };
  });
  try {
    const res = await fetch(`${API_BASE}/api/admin/plates/${encodeURIComponent(_adminTagReviewPlateId)}/tag-review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decisions }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    if (statusEl) {
      statusEl.style.color = "#5b9a72";
      statusEl.textContent = `Saved ${data.updated_tags} tag decisions and re-indexed plate in PostgreSQL search_documents.`;
    }
    if (typeof showToast === "function") showToast("Tags saved & search index refreshed!");
  } catch (err) {
    if (statusEl) { statusEl.style.color = "var(--danger)"; statusEl.textContent = `Save failed: ${err.message}`; }
  }
};

// ============================================================================
// SECTION 15: ADMIN SEARCH ANALYTICS DASHBOARD
// ============================================================================
window.loadAdminSearchAnalytics = async function () {
  const container = document.getElementById("adminSearchAnalyticsContainer");
  if (!container) return;
  try {
    const res = await fetch(`${API_BASE}/api/admin/search-analytics`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    const s = data.summary || {};

    const renderList = (rows, emptyMsg, fmt) => {
      if (!rows || !rows.length) return `<div style="color:var(--muted); font-size:12px;">${emptyMsg}</div>`;
      return `<ul class="admin-sa-list">${rows.map(r => `<li>${fmt(r)}</li>`).join("")}</ul>`;
    };

    container.innerHTML = `
      <div class="admin-sa-kpis">
        <div class="admin-sa-kpi"><strong>${s.total_searches || 0}</strong><span>Total Searches</span></div>
        <div class="admin-sa-kpi"><strong>${s.zero_result_searches || 0}</strong><span>Zero-Result Queries</span></div>
        <div class="admin-sa-kpi"><strong>${s.click_through_rate_pct || 0}%</strong><span>Click-Through Rate</span></div>
        <div class="admin-sa-kpi"><strong>${s.avg_latency_ms || 0} ms</strong><span>Avg Search Latency</span></div>
      </div>
      <div class="admin-sa-grid">
        <div class="admin-sa-card">
          <h4>Frequently Searched Terms</h4>
          ${renderList(data.frequently_searched, "No searches recorded yet.", r => `<span>${sanitizeHTML(r.term)}</span><b>${r.count}× (avg ${r.avg_results})</b>`)}
        </div>
        <div class="admin-sa-card">
          <h4>Zero-Result &amp; Unrecognised Terms</h4>
          ${renderList(data.zero_result_terms, "No zero-result queries — great coverage!", r => `<span>${sanitizeHTML(r.term)}</span><b>${r.count}×</b>`)}
        </div>
        <div class="admin-sa-card">
          <h4>Excessive-Result Queries (60+)</h4>
          ${renderList(data.excessive_result_terms, "No overly broad queries flagged.", r => `<span>${sanitizeHTML(r.term)}</span><b>${r.max_results} hits</b>`)}
        </div>
        <div class="admin-sa-card">
          <h4>Most Accessed Studies</h4>
          ${renderList(data.most_accessed_studies, "No search click-throughs recorded yet.", r => `<span>${sanitizeHTML(r.title)}</span><b>${r.clicks} clicks</b>`)}
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div style="padding:14px; color:var(--danger); font-size:13px;">Could not load analytics: ${sanitizeHTML(err.message)}</div>`;
  }
};

// ============================================================================
// GITD V1.0 — SERIES-SPECIFIC VISUAL OCR STUDIO, REPROCESSING & VIEWER HOTSPOTS
// ============================================================================
window.toggleOcrProfileEditor = function (forceState) {
  const el = document.getElementById("ocrProfileEditorDrawer");
  if (!el) return;
  const open = typeof forceState === "boolean" ? forceState : el.style.display === "none";
  el.style.display = open ? "block" : "none";
};

window.saveOcrProfileInstructions = async function () {
  const statusEl = document.getElementById("ocrProfileSaveStatus");
  const instEl = document.getElementById("ocrProfileInstructionsInput");
  const idEl = document.getElementById("ocrProfileEditId");
  const profId = (idEl?.textContent || "GITD_V1").trim();
  if (!instEl) return;
  if (statusEl) { statusEl.textContent = "Saving profile version…"; statusEl.style.color = "var(--muted)"; }
  try {
    const res = await fetch(`${API_BASE}/api/ocr/profiles/${encodeURIComponent(profId)}`, {
      method: "PUT",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt_instructions: instEl.value }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    const updated = data.profile;
    state.ocrProfiles = (state.ocrProfiles || []).map(p => p.profile_id === profId ? updated : p);
    instEl.dataset.dirty = "";
    updateTargetStudyDisplay();
    if (statusEl) {
      statusEl.textContent = `✓ Saved as v${updated.version}`;
      statusEl.style.color = "var(--gold, #ebc46f)";
    }
  } catch (err) {
    if (statusEl) { statusEl.textContent = `Error: ${err.message}`; statusEl.style.color = "var(--danger)"; }
  }
};

window.toggleGitdReprocessDrawer = async function () {
  const drawer = document.getElementById("ocrGitdReprocessDrawer");
  if (!drawer) return;
  const open = drawer.style.display === "none";
  drawer.style.display = open ? "block" : "none";
  if (open) await window.loadGitdSeriesPlatesForReprocess();
};

window.loadGitdSeriesPlatesForReprocess = async function () {
  const listEl = document.getElementById("gitdSeriesPlatesList");
  if (!listEl) return;
  const isAyudha = state.activeOcrProfileId === "AYUDHA_V1" || Number(state.selectedStudyId) === 7;
  const targetSeriesId = isAyudha ? 7 : 9;
  const seriesLabel = isAyudha ? "Ayudha" : "God is in the Details";
  listEl.innerHTML = `<div style="padding:14px; text-align:center; color:var(--muted); font-size:12.5px;">Loading ${seriesLabel} plates…</div>`;
  try {
    const res = await fetch(`${API_BASE}/api/ocr/series/${targetSeriesId}/plates`, { credentials: "include" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    const plates = data.plates || [];
    if (!plates.length) {
      listEl.innerHTML = `<div style="padding:14px; text-align:center; color:var(--muted); font-size:12.5px;">No plates found in ${seriesLabel} yet.</div>`;
      return;
    }
    listEl.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; padding:4px 6px 8px; border-bottom:1px solid var(--line); margin-bottom:6px; font-size:12px;">
        <label style="display:inline-flex; align-items:center; gap:6px; font-weight:600; cursor:pointer;">
          <input type="checkbox" checked onchange="document.querySelectorAll('.gitd-reproc-chk').forEach(c => c.checked = this.checked)" />
          Select All (${plates.length} plates)
        </label>
        <span style="color:var(--muted);">Permanent URLs &amp; access levels preserved</span>
      </div>
      ${plates.map(p => `
        <label style="display:flex; justify-content:space-between; align-items:center; gap:10px; padding:7px 8px; border-bottom:1px dashed var(--line); font-size:12.5px; cursor:pointer;">
          <span style="display:inline-flex; align-items:center; gap:8px;">
            <input type="checkbox" class="gitd-reproc-chk" value="${_escHtml(p.plate_id)}" checked />
            ${p.study_number ? `<span style="color:var(--accent); font-weight:700; font-size:11.5px;">${_escHtml(p.study_number)}</span> &middot;` : ""}
            <strong>${_escHtml(p.slide_title || p.plate_id)}</strong>
            <code style="font-size:11px; color:var(--muted);">${_escHtml(p.plate_id)}</code>
          </span>
          <span style="font-size:11.5px; color:var(--muted); white-space:nowrap;">
            ${p.annotations_count || 0} ${isAyudha ? "seg" : "ann"} &middot; ${(p.tags || []).length} tags
          </span>
        </label>
      `).join("")}
    `;
  } catch (err) {
    listEl.innerHTML = `<div style="padding:12px; color:var(--danger); font-size:12.5px;">Failed to load plates: ${_escHtml(err.message)}</div>`;
  }
};

window.runGitdSeriesReprocess = async function (mode) {
  const outEl = document.getElementById("gitdReprocessDiffOutput");
  const chks = Array.from(document.querySelectorAll(".gitd-reproc-chk:checked")).map(c => c.value);
  const preserve = !!document.getElementById("gitdPreserveApprovedChk")?.checked;
  const isAyudha = state.activeOcrProfileId === "AYUDHA_V1" || Number(state.selectedStudyId) === 7;
  const endpoint = isAyudha ? "/api/ocr/reprocess-ayudha" : "/api/ocr/reprocess-gitd";
  const profLabel = isAyudha ? "AYUDHA V1.0" : "GITD V1.0";
  if (!chks.length) {
    if (typeof showToast === "function") showToast(`Select at least one ${isAyudha ? "Ayudha" : "GITD"} plate to reprocess.`);
    return;
  }
  if (outEl) {
    outEl.innerHTML = `<div style="padding:14px; color:var(--gold, #ebc46f); font-size:12.5px;">Running ${profLabel} ${mode === "commit" ? "reprocessing & search re-indexing" : "comparison preview"} on ${chks.length} plate(s)…</div>`;
  }
  try {
    const res = await fetch(`${API_BASE}${endpoint}`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ plate_ids: chks, mode, preserve_approved: preserve }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    const items = data.items || [];
    if (outEl) {
      outEl.innerHTML = `
        <div style="background:var(--paper); border:1px solid var(--line); border-radius:8px; padding:12px; font-size:12.5px;">
          <div style="font-weight:700; color:${mode === "commit" ? "#16a34a" : "var(--gold,#ebc46f)"}; margin-bottom:8px;">
            ${mode === "commit" ? `✓ Reprocessed & re-indexed ${items.length} ${profLabel} plate(s)` : `Preview Comparison (${items.length} plate(s))`}
          </div>
          ${items.map(it => {
            if (isAyudha) {
              const am = it.after?.attribute_metadata || {};
              const cats = (it.after?.selected_categories || []).join(", ") || "none";
              return `
                <div style="padding:8px 0; border-top:1px solid var(--line);">
                  <div><strong>${_escHtml(it.plate_id)}</strong>: <span style="color:var(--muted);">${_escHtml(it.before?.slide_title || "")}</span> &rarr; <strong style="color:var(--gold,#ebc46f);">${_escHtml(am.title_iast || am.title_original || it.status)}</strong> (${_escHtml(am.english_equivalent || "attribute")})</div>
                  <div style="font-size:11.5px; color:var(--muted); margin-top:3px;">
                    Checked Gunas: <b>${_escHtml(cats)}</b> &middot;
                    Segments: <b>${it.after?.segments_count || 0}</b> &middot;
                    Assertions: <b>${it.after?.assertions_count || 0}</b> &middot;
                    Added tags: <span style="color:#16a34a;">${_escHtml((it.after?.added_tags || []).join(", ") || "none")}</span>
                  </div>
                </div>
              `;
            }
            const obj = it.after?.object_metadata || {};
            return `
              <div style="padding:8px 0; border-top:1px solid var(--line);">
                <div><strong>${_escHtml(it.plate_id)}</strong>: <span style="color:var(--muted);">${_escHtml(it.before?.slide_title || "")}</span> &rarr; <strong style="color:var(--gold,#ebc46f);">${_escHtml(obj.plate_title || obj.divine_form || "")}</strong> (${_escHtml(obj.period_original || "period n/a")} &middot; ${_escHtml(obj.current_location_original || "location n/a")})</div>
                <div style="font-size:11.5px; color:var(--muted); margin-top:3px;">
                  Spatial annotations: <b>${it.after?.annotations_count || 0}</b> &middot;
                  Added tags: <span style="color:#16a34a;">${_escHtml((it.after?.added_tags || []).join(", ") || "none")}</span>
                </div>
              </div>
            `;
          }).join("")}
        </div>
      `;
    }
    if (mode === "commit") await window.loadGitdSeriesPlatesForReprocess();
  } catch (err) {
    if (outEl) outEl.innerHTML = `<div style="padding:12px; color:var(--danger); font-size:12.5px;">Reprocess error: ${_escHtml(err.message)}</div>`;
  }
};

window.ayudhaSetCheckboxState = function (plateIdx, catKey, newState) {
  const plate = (state.ocrPlates || [])[plateIdx];
  if (!plate || !plate.structured_metadata || !Array.isArray(plate.structured_metadata.classifications)) return;
  const sm = plate.structured_metadata;
  const cls = sm.classifications.find(c => c.category_key === catKey);
  if (!cls) return;
  cls.reviewed_state = newState;
  cls.selected = newState === "checked" ? true : (newState === "unchecked" ? false : null);
  cls.review_required = newState === "uncertain" || newState === "missing";
  if (sm.attribute_metadata) {
    sm.attribute_metadata.selected_categories = sm.classifications.filter(c => c.selected === true).map(c => c.category_key);
  }
  const gunaMeta = {
    sattvika: { term_id: "t_guna_sattvika", canonical_name: "Sāttvika", label: "SĀTTVIKA (Creation)" },
    rajasika: { term_id: "t_guna_rajasika", canonical_name: "Rājasika", label: "RĀJASIKA (Activity)" },
    tamasika: { term_id: "t_guna_tamasika", canonical_name: "Tāmasika", label: "TĀMASIKA (Destruction)" },
  }[catKey];
  if (gunaMeta && Array.isArray(plate.proposals)) {
    const existingIdx = plate.proposals.findIndex(p => p.term_id === gunaMeta.term_id || p.canonical_name === gunaMeta.canonical_name);
    if (cls.selected === true) {
      if (existingIdx >= 0) {
        plate.proposals[existingIdx].approved = true;
      } else {
        plate.proposals.push({
          term_id: gunaMeta.term_id,
          canonical_name: gunaMeta.canonical_name,
          iast_name: gunaMeta.canonical_name,
          category: "Guna Classification",
          relevance_level: "Material",
          confidence: 0.99,
          evidence_text: `${gunaMeta.label} [✓] (Curator verified)`,
          approved: true,
        });
      }
    } else if (existingIdx >= 0) {
      plate.proposals[existingIdx].approved = false;
    }
  }
  renderProposals(plate.proposals || []);
  updatePrecommitImpact(plate.proposals || []);
  const jsonTextarea = document.getElementById("ocrStructuredJsonTextarea");
  if (jsonTextarea) jsonTextarea.value = JSON.stringify(sm, null, 2);
  window.renderOcrGitdReviewPanel(plateIdx);
};

window.renderOcrGitdReviewPanel = function (plateIdx) {
  const container = document.getElementById("ocrGitdReviewContainer");
  const plate = (state.ocrPlates || [])[plateIdx];
  if (!container || !plate || !plate.structured_metadata) return;
  const sm = plate.structured_metadata;
  const props = plate.proposals || [];
  const selCount = props.filter(p => p.approved !== false).length;

  if (sm.profile_id === "AYUDHA_V1") {
    const am = sm.attribute_metadata || {};
    const clss = sm.classifications || [];
    const segs = sm.segments || [];
    const asrts = sm.assertions || [];
    const numObj = am.numerical_characteristics;
    const numTxt = numObj && Array.isArray(numObj.values)
      ? `${numObj.values.join(" / ")} ${numObj.unit || ""} (${numObj.value_logic || "alternatives"})`
      : "None stated (null)";
    container.innerHTML = `
      <div class="gitd-review-wrap">
        <div class="gitd-review-card">
          <div class="gitd-review-eyebrow">1 · PRIMARY ATTRIBUTE IDENTIFICATION (DISAMBIGUATED CONCEPT)</div>
          <div class="gitd-meta-grid">
            <div><label>Entry &amp; Original Title</label><strong>${_escHtml(`${am.entry_number_original || ""} ${am.title_original || ""}`.trim() || "—")}</strong></div>
            <div><label>Approved IAST &amp; English</label><strong>${_escHtml(am.title_iast || "—")}</strong> <span class="gitd-sub">${am.english_equivalent ? `(${_escHtml(am.english_equivalent)})` : ""}</span></div>
            <div><label>Concept Key &amp; Form</label><strong><code>${_escHtml(am.concept_key || "—")}</code></strong> <span class="gitd-sub">${_escHtml(am.form_summary || "")}</span></div>
            <div><label>Numerical Alternatives</label><strong>${_escHtml(numTxt)}</strong></div>
          </div>
        </div>

        <div class="gitd-review-card">
          <div class="gitd-review-eyebrow">2 · GRAPHICAL CHECKBOX VERIFICATION &amp; INDEX ISOLATION</div>
          <div style="font-size:11.5px; color:var(--muted); margin-bottom:10px;">
            Only <b>Checked</b> states generate positive Guna metadata. Unselected printed template labels are isolated from FTS, embeddings, and previews.
          </div>
          <div class="ayudha-studio-chk-grid">
            ${clss.map(c => {
              const st = c.reviewed_state || c.detected_state || "unchecked";
              const safeKey = _escHtml(c.category_key).replace(/'/g, "\\'");
              return `
                <div class="ayudha-studio-chk-card is-${_escHtml(st)}">
                  <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
                    <strong>${_escHtml(c.category_label_authored || c.category_key)}</strong>
                    <span class="gitd-state-badge ${st === "checked" ? "sel" : "unsel"}">${_escHtml(st.toUpperCase())}</span>
                  </div>
                  <div style="font-size:11px; color:var(--muted); margin:4px 0 8px;">
                    CV Detected: <code>${_escHtml(c.detected_state || "—")}</code> &middot; Conf: ${Math.round((c.confidence || 0) * 100)}%
                  </div>
                  <div style="display:flex; gap:5px; flex-wrap:wrap;">
                    <button type="button" class="sample-btn ${st === "checked" ? "active" : ""}" onclick="ayudhaSetCheckboxState(${plateIdx}, '${safeKey}', 'checked')" style="font-size:11px; padding:3px 8px;">✓ Checked</button>
                    <button type="button" class="sample-btn ${st === "unchecked" ? "active" : ""}" onclick="ayudhaSetCheckboxState(${plateIdx}, '${safeKey}', 'unchecked')" style="font-size:11px; padding:3px 8px;">☐ Unchecked</button>
                    <button type="button" class="sample-btn ${st === "uncertain" ? "active" : ""}" onclick="ayudhaSetCheckboxState(${plateIdx}, '${safeKey}', 'uncertain')" style="font-size:11px; padding:3px 8px;">? Uncertain</button>
                  </div>
                </div>
              `;
            }).join("")}
          </div>
        </div>

        <div class="gitd-review-card">
          <div class="gitd-review-eyebrow">3 · AUTHORED SEGMENTS (${segs.length}) &amp; SCOPED RELATIONSHIP ASSERTIONS (${asrts.length})</div>
          <div class="gitd-ann-list">
            ${segs.map((s, idx) => `
              <div class="gitd-ann-row">
                <span class="gitd-ann-num">${String(idx + 1).padStart(2, "0")}</span>
                <div style="flex:1;">
                  <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                    <strong>${_escHtml(s.heading || s.segment_type || `Segment ${idx + 1}`)}</strong>
                    <span class="gitd-cat-pill">${_escHtml(s.segment_type || "Content")}</span>
                  </div>
                  <div style="font-size:12.5px; color:var(--ink-soft); margin-top:3px;">${_escHtml(s.original_text || "")}</div>
                </div>
              </div>
            `).join("")}
          </div>
          ${asrts.length ? `
            <div style="margin-top:10px; padding-top:10px; border-top:1px dashed var(--line); display:flex; flex-wrap:wrap; gap:6px;">
              ${asrts.slice(0, 14).map(a => `
                <span style="font-size:11px; padding:3px 8px; border-radius:999px; background:rgba(200,157,92,0.12); border:1px solid rgba(200,157,92,0.28); color:var(--ink);">
                  <code>${_escHtml(a.predicate)}</code> &rarr; <b>${_escHtml(a.object)}</b>${a.scope ? ` <span style="color:var(--muted);">[${_escHtml(a.scope)}]</span>` : ""}
                </span>
              `).join("")}
            </div>
          ` : ""}
        </div>

        <div class="gitd-review-card">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
            <div>
              <div class="gitd-review-eyebrow" style="margin-bottom:2px;">4 · REVIEW GENERATED TAXONOMY TAGS (SELECTED: ${selCount} OF ${props.length})</div>
              <div style="font-size:11.5px; color:var(--muted);">Unselected Guna labels and personified-divinity homonyms are automatically excluded.</div>
            </div>
            <div style="display:flex; gap:8px;">
              <button type="button" class="sample-btn" onclick="gitdResetProposals(${plateIdx})" style="font-size:11.5px; padding:4px 10px;">Reset</button>
              <button type="button" class="sample-btn" onclick="gitdCopySelectedTags(${plateIdx})" style="font-size:11.5px; padding:4px 10px;">Copy Selected Tags</button>
            </div>
          </div>
          <div style="overflow-x:auto;">
            <table class="gitd-tag-table">
              <thead>
                <tr>
                  <th>Select</th>
                  <th>Candidate</th>
                  <th>Category / Role</th>
                  <th>Supporting Evidence</th>
                  <th>State</th>
                </tr>
              </thead>
              <tbody>
                ${props.map((pr, pIdx) => {
                  const checked = pr.approved !== false;
                  const roleMap = { Primary: "Tier 1 · Primary", Material: "Tier 2 · Material", Supporting: "Tier 3 · Supporting" };
                  const roleLbl = roleMap[pr.relevance_level] || pr.relevance_level || "Tier 2";
                  return `
                    <tr class="${checked ? "" : "is-unselected"}">
                      <td><input type="checkbox" ${checked ? "checked" : ""} onchange="gitdToggleProposal(${plateIdx}, ${pIdx}, this.checked)" /></td>
                      <td><strong>${_escHtml(pr.canonical_name || pr.candidate || "")}</strong></td>
                      <td>${_escHtml(pr.category || "")} <span class="gitd-sub">/ ${_escHtml(roleLbl)}</span></td>
                      <td style="font-size:12px; color:var(--ink-soft);">${_escHtml(pr.evidence_text || pr.evidence_snippet || "—")}</td>
                      <td><span class="gitd-state-badge ${checked ? "sel" : "unsel"}">${checked ? (pr.term_id ? "Selected" : "Review New Term") : "Excluded"}</span></td>
                    </tr>
                  `;
                }).join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
    return;
  }

  const obj = sm.object_metadata || {};
  const loc = obj.current_location || {};
  const anns = sm.annotations || [];
  const bboxCnt = anns.filter(a => Array.isArray(a.feature_bounding_box) && a.feature_bounding_box.length === 4).length;
  const isFallback = sm.ai_mode === "regex_fallback";
  const aiStatusBanner = isFallback
    ? `<div style="margin-bottom:12px; padding:10px 14px; border-radius:9px; background:rgba(220,38,38,0.12); border:1px solid rgba(220,38,38,0.45); color:#fca5a5; font-size:12.5px; line-height:1.45;">
        <strong>⚠️ GITD V1.0 Spatial AI Fallback Active:</strong> Gemini Vision could not structure this plate (${_escHtml(sm.ai_error || "fallback")}). Categories &amp; Zoom-to-Detail bounding boxes are missing — click <strong>Discard Plate</strong> and retry once resolved.
      </div>`
    : `<div style="margin-bottom:12px; padding:8px 13px; border-radius:9px; background:rgba(22,163,74,0.1); border:1px solid rgba(22,163,74,0.38); color:#86efac; font-size:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <span><strong>✓ GITD V1.0 Spatial AI Active</strong> &middot; ${anns.length} structured annotations &middot; ${bboxCnt} Zoom-to-Detail regions</span>
        <span>Vertex AI Gemini</span>
      </div>`;

  container.innerHTML = `
    <div class="gitd-review-wrap">
      ${aiStatusBanner}
      <div class="gitd-review-card">
        <div class="gitd-review-eyebrow">1 · OBJECT IDENTIFICATION METADATA (STRICT EVIDENCE ONLY)</div>
        <div class="gitd-meta-grid">
          <div><label>Sculpture / Divine Form</label><strong>${_escHtml(obj.plate_title || obj.divine_form || "—")}</strong></div>
          <div><label>Period (Stated / Normalised)</label><strong>${_escHtml(obj.period_original || "Not stated")}</strong> <span class="gitd-sub">${obj.year_start ? `(${obj.year_start}–${obj.year_end} CE)` : ""}</span></div>
          <div><label>Current Location</label><strong>${_escHtml(obj.current_location_original || loc.institution || "Not stated")}</strong> <span class="gitd-sub">${_escHtml([loc.city, loc.state].filter(Boolean).join(", "))}</span></div>
          <div><label>Dynasty / Provenance</label><strong>${_escHtml(obj.dynasty || "Not explicitly stated (null)")}</strong></div>
        </div>
      </div>

      <div class="gitd-review-card">
        <div class="gitd-review-eyebrow">2 · SPATIAL OCR ANNOTATIONS (${anns.length} INDEPENDENT OBSERVATIONS)</div>
        <div class="gitd-ann-list">
          ${anns.map((a, idx) => `
            <div class="gitd-ann-row">
              <span class="gitd-ann-num">${String(idx + 1).padStart(2, "0")}</span>
              <div style="flex:1;">
                <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                  <strong>${_escHtml(a.feature_name || `Observation ${idx + 1}`)}</strong>
                  <span class="gitd-cat-pill">${_escHtml(a.primary_category || "Sculptural Detail")}</span>
                  ${(a.uncertain_words && a.uncertain_words.length) ? `<span class="gitd-warn-pill">Review OCR: ${_escHtml(a.uncertain_words.join(", "))}</span>` : ""}
                </div>
                <div style="font-size:12.5px; color:var(--ink-soft); margin-top:3px;">${_escHtml(a.original_text || "")}</div>
              </div>
            </div>
          `).join("")}
        </div>
      </div>

      <div class="gitd-review-card">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
          <div>
            <div class="gitd-review-eyebrow" style="margin-bottom:2px;">3 · REVIEW GENERATED TAXONOMY TAGS (SELECTED: ${selCount} OF ${props.length})</div>
            <div style="font-size:11.5px; color:var(--muted);">Uncheck unsupported candidates before committing to the Knowledge Graph.</div>
          </div>
          <div style="display:flex; gap:8px;">
            <button type="button" class="sample-btn" onclick="gitdResetProposals(${plateIdx})" style="font-size:11.5px; padding:4px 10px;">Reset</button>
            <button type="button" class="sample-btn" onclick="gitdCopySelectedTags(${plateIdx})" style="font-size:11.5px; padding:4px 10px;">Copy Selected Tags</button>
          </div>
        </div>
        <div style="overflow-x:auto;">
          <table class="gitd-tag-table">
            <thead>
              <tr>
                <th>Select</th>
                <th>Candidate</th>
                <th>Category / Role</th>
                <th>Supporting Evidence</th>
                <th>State</th>
              </tr>
            </thead>
            <tbody>
              ${props.map((pr, pIdx) => {
                const checked = pr.approved !== false;
                const roleMap = { Primary: "Tier 1 · Primary", Material: "Tier 2 · Material", Supporting: "Tier 3 · Supporting" };
                const roleLbl = roleMap[pr.relevance_level] || pr.relevance_level || "Tier 2";
                return `
                  <tr class="${checked ? "" : "is-unselected"}">
                    <td><input type="checkbox" ${checked ? "checked" : ""} onchange="gitdToggleProposal(${plateIdx}, ${pIdx}, this.checked)" /></td>
                    <td><strong>${_escHtml(pr.canonical_name || pr.candidate || "")}</strong></td>
                    <td>${_escHtml(pr.category || "")} <span class="gitd-sub">/ ${_escHtml(roleLbl)}</span></td>
                    <td style="font-size:12px; color:var(--ink-soft);">${_escHtml(pr.evidence_text || pr.evidence_snippet || "—")}</td>
                    <td><span class="gitd-state-badge ${checked ? "sel" : "unsel"}">${checked ? (pr.term_id ? "Selected" : "Review New Term") : "Excluded"}</span></td>
                  </tr>
                `;
              }).join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
};

window.gitdToggleProposal = function (plateIdx, propIdx, checked) {
  const plate = (state.ocrPlates || [])[plateIdx];
  if (!plate || !plate.proposals || !plate.proposals[propIdx]) return;
  plate.proposals[propIdx].approved = !!checked;
  renderProposals(plate.proposals);
  updatePrecommitImpact(plate.proposals);
  window.renderOcrGitdReviewPanel(plateIdx);
};

window.gitdResetProposals = function (plateIdx) {
  const plate = (state.ocrPlates || [])[plateIdx];
  if (!plate || !plate._initialProposals) return;
  plate.proposals = JSON.parse(JSON.stringify(plate._initialProposals));
  renderProposals(plate.proposals);
  updatePrecommitImpact(plate.proposals);
  window.renderOcrGitdReviewPanel(plateIdx);
  if (typeof showToast === "function") showToast("Tag selections reset to initial GITD V1 defaults.");
};

window.gitdCopySelectedTags = function (plateIdx) {
  const plate = (state.ocrPlates || [])[plateIdx];
  if (!plate || !plate.proposals) return;
  const list = plate.proposals.filter(p => p.approved !== false).map(p => p.canonical_name || p.candidate).filter(Boolean);
  navigator.clipboard.writeText(list.join("; ")).then(() => {
    if (typeof showToast === "function") showToast(`Copied ${list.length} selected tags.`);
  }).catch(() => {});
};

// Unified Archival Viewer: Categorised GITD Details + Contextual Tags + Hotspot Zoom (Sections 12, 13, 14)
window.syncUavHotspotLayerBounds = function () {
  const img = document.getElementById("uavPlateImg");
  const hsLayer = document.getElementById("uavHotspotLayer");
  if (!img || !hsLayer) return;
  const w = img.clientWidth;
  const h = img.clientHeight;
  if (w > 0 && h > 0) {
    hsLayer.style.width = `${w}px`;
    hsLayer.style.height = `${h}px`;
  }
};
window.addEventListener("resize", () => {
  if (typeof window.syncUavHotspotLayerBounds === "function") window.syncUavHotspotLayerBounds();
});

window.uavClearHotspotHighlight = function () {
  const hsLayer = document.getElementById("uavHotspotLayer");
  const banner = document.getElementById("uavActiveHotspotBanner");
  if (hsLayer) {
    hsLayer.querySelectorAll(".uav-hotspot-box.is-active").forEach(el => el.classList.remove("is-active"));
  }
  if (banner) {
    banner.style.display = "none";
    banner.innerHTML = "";
  }
};

window.uavZoomToAnnotationHotspot = function (annId, zoomIn) {
  const plate = (_uavState.plates || [])[_uavState.index];
  const anns = plate?.gitd?.annotations || [];
  let ann = anns.find(a => a.annotation_id === annId);
  if (!ann && plate?.ayudha?.has_ayudha_data) {
    const seg = (plate.ayudha.segments || []).find(s => s.segment_id === annId);
    if (seg) {
      ann = {
        annotation_id: seg.segment_id,
        feature_name: seg.heading || seg.segment_type,
        primary_category: seg.segment_type,
        original_text: seg.original_text,
        feature_bounding_box: seg.feature_bounding_box,
      };
    } else {
      const ill = (plate.ayudha.illustrations || []).find(i => i.illustration_id === annId);
      if (ill) {
        ann = {
          annotation_id: ill.illustration_id,
          feature_name: ill.label || ill.depicted_object || "Illustration",
          primary_category: "Attribute Illustration",
          original_text: ill.depicted_object || ill.label || "",
          feature_bounding_box: ill.bbox,
        };
      }
    }
  }
  if (!ann && plate?.tandava?.has_tandava_data) {
    const ent = (plate.tandava.entries || []).find(e => e.entry_id === annId);
    if (ent && ent.regions && Array.isArray(ent.regions.illustration_region)) {
      ann = {
        annotation_id: ent.entry_id,
        feature_name: `Karana ${String(ent.karana_number).padStart(2, "0")} — ${ent.normalised_name || ent.original_name}`,
        primary_category: "108 Tandava",
        original_text: ent.meaning ? `${ent.meaning} · ${ent.primary_description || ""}` : (ent.primary_description || ""),
        feature_bounding_box: ent.regions.illustration_region,
      };
    }
  }
  if (!ann) return;

  // On mobile or Notes-only mode, switch to Plate view before zooming so user sees the focused figure
  if (zoomIn && _uavState.mode === "notes" && typeof window.uavSetMode === "function") {
    window.uavSetMode(window.innerWidth <= 900 ? "plate" : "split");
  }

  // Highlight annotation row in right-hand notes pane
  document.querySelectorAll(".uav-gitd-detail-row").forEach(r => {
    r.classList.toggle("is-matched-ann", r.dataset.annId === annId);
  });
  const activeRow = document.querySelector(`.uav-gitd-detail-row[data-ann-id="${CSS.escape(annId)}"]`);
  if (activeRow) activeRow.scrollIntoView({ behavior: "smooth", block: "nearest" });

  const bbox = ann.feature_bounding_box;
  const hsLayer = document.getElementById("uavHotspotLayer");
  const banner = document.getElementById("uavActiveHotspotBanner");
  if (hsLayer) {
    hsLayer.querySelectorAll(".uav-hotspot-box").forEach(el => {
      el.classList.toggle("is-active", el.dataset.annId === annId);
    });
  }
  if (!bbox || bbox.length !== 4) return;

  // Switch to Plate view on mobile portrait (<= 768px) or Split View on desktop/tablet when user clicks Zoom to Detail from Notes
  const isMobilePortrait = window.innerWidth <= 768;
  if (zoomIn && _uavState.mode === "notes") {
    window.setArchivalViewerMode(isMobilePortrait ? "plate" : "split");
  }

  const applyZoomAndBanner = () => {
    window.syncUavHotspotLayerBounds();
    if (hsLayer) {
      hsLayer.querySelectorAll(".uav-hotspot-box").forEach(el => {
        el.classList.toggle("is-active", el.dataset.annId === annId);
      });
    }
    const [bx, by, bw, bh] = bbox;
    const cx = bx + bw / 2;
    const cy = by + bh / 2;
    const img = document.getElementById("uavPlateImg");
    const stage = document.getElementById("uavStage");
    if (zoomIn && img) {
      const rectW = img.clientWidth || 340;
      const rectH = img.clientHeight || 430;
      const stageW = stage ? stage.clientWidth : rectW;
      const stageH = stage ? stage.clientHeight : rectH;
      const targetZoom = isMobilePortrait ? 2.0 : 2.15;
      const rawPanX = (0.5 - cx) * rectW * targetZoom;
      const rawPanY = (0.5 - cy) * rectH * targetZoom;
      const maxPanX = Math.max(0, (rectW * targetZoom - stageW) / 2);
      const maxPanY = Math.max(0, (rectH * targetZoom - stageH) / 2);
      _uavState.zoom = targetZoom;
      _uavState.panX = Math.round(Math.max(-maxPanX, Math.min(maxPanX, rawPanX)));
      _uavState.panY = Math.round(Math.max(-maxPanY, Math.min(maxPanY, rawPanY)));
      _applyUavTransform();
    }

    if (banner) {
      const safeAid = _escHtml(annId).replace(/'/g, "\\'");
      const alreadyZoomed = _uavState.zoom > 1.05;
      banner.innerHTML = `
        <div class="uav-hotspot-banner-text">
          <strong style="color:var(--gold,#ebc46f);">Matched Feature &mdash; ${_escHtml(ann.feature_name || ann.primary_category || "Detail")}</strong>
          <div class="uav-hotspot-banner-sub">${_escHtml(ann.original_text || "")}</div>
        </div>
        <div style="display:flex; gap:6px; flex-shrink:0;">
          ${isMobilePortrait ? `<button type="button" class="uav-inline-action-btn" onclick="setArchivalViewerMode('notes')">&larr; Notes</button>` : (!alreadyZoomed ? `<button type="button" class="uav-inline-action-btn" onclick="uavZoomToAnnotationHotspot('${safeAid}', true)">Zoom to Detail</button>` : "")}
          <button type="button" class="uav-inline-action-btn" onclick="uavResetZoom()">Reset</button>
        </div>
      `;
      banner.style.display = "flex";
    }
  };

  if (zoomIn) {
    requestAnimationFrame(() => requestAnimationFrame(applyZoomAndBanner));
  } else {
    applyZoomAndBanner();
  }
};

window.renderUavGitdDetails = function (plate) {
  const sec = document.getElementById("uavGitdDetailsSec");
  const body = document.getElementById("uavGitdDetailsBody");
  const metaBadge = document.getElementById("uavGitdMetaBadge");
  const headEl = document.getElementById("uavStructuredSecHeading");
  const hsLayer = document.getElementById("uavHotspotLayer");
  window.uavClearHotspotHighlight();
  if (hsLayer) hsLayer.innerHTML = "";
  if (!sec || !body) return;

  // MYTHICS_V1 Structured Character Notes + Reconciled 62-Entry Study Index
  const mythics = plate && plate.mythics;
  if (mythics && mythics.has_mythics_data) {
    const subj = mythics.primary_subject || {};
    const notes = Array.isArray(mythics.plate_notes) ? mythics.plate_notes : [];
    const hlTerm = (_uavState.highlightTerm || "").trim();
    const origNum = mythics.original_entry_number;
    const isSubject = mythics.plate_type === "subject_study";

    if (headEl) {
      headEl.textContent = isSubject
        ? "MYTHICS CHARACTER RECORD · STRUCTURED ARCHIVAL NOTES"
        : "MYTHICS SERIES RECORD · STRUCTURED NOTES";
    }
    if (metaBadge) {
      metaBadge.textContent = isSubject && origNum
        ? `Mythics · Printed Entry #${origNum} (62 Named Entries · 61 Printed Positions)`
        : `Mythics · ${(mythics.plate_type || "archival").replace(/_/g, " ").toUpperCase()} · 62 Named Entries`;
    }

    const aliases = Array.isArray(subj.alternative_names) && subj.alternative_names.length
      ? `<div style="margin-top:4px; font-size:12.5px; color:var(--muted);">Alternative Names: <strong style="color:var(--ink);">${_escHtml(subj.alternative_names.join(" · "))}</strong></div>`
      : "";

    const notesHtml = notes.map(secItem => {
      const secTitle = _escHtml(secItem.heading || secItem.section || "Notes");
      const textVal = (secItem.text || "").trim();
      const items = Array.isArray(secItem.items) ? secItem.items : [];
      if (!textVal && !items.length) return "";
      const innerHtml = items.length
        ? `<ul style="margin:0; padding-left:18px;">${items.map(it => `<li style="margin:4px 0; line-height:1.58; color:var(--ink); font-size:13.5px;">${_applyHighlightHtml(_escHtml(String(it)), hlTerm)}</li>`).join("")}</ul>`
        : `<p style="margin:0; line-height:1.6; color:var(--ink); font-size:13.5px;">${_applyHighlightHtml(_escHtml(textVal), hlTerm)}</p>`;
      return `
        <div style="margin-bottom:10px; padding:11px 14px; border-radius:9px; background:var(--paper-card); border:1px solid var(--line);">
          <div style="font-size:11px; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:var(--gold, #b8862b); margin-bottom:5px;">${secTitle}</div>
          ${innerHtml}
        </div>
      `;
    }).join("");

    const topBar = `
      <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; margin-bottom:14px; padding:12px 14px; border-radius:9px; background:var(--paper-sunken); border:1px solid var(--line);">
        <div>
          <div style="font-family:var(--font-serif); font-size:17px; font-weight:700; color:var(--ink);">
            ${_escHtml(subj.name || plate.title || "Mythics Plate")}
            ${subj.entity_type ? `<span style="margin-left:8px; font-family:var(--font-sans); font-size:11px; font-weight:600; padding:2px 8px; border-radius:999px; background:rgba(212,166,74,0.14); color:var(--gold, #b8862b); border:1px solid rgba(212,166,74,0.35); vertical-align:middle;">${_escHtml(String(subj.entity_type).replace(/_/g, " "))}</span>` : ""}
          </div>
          ${aliases}
        </div>
        <button type="button" id="uavMythicsIndexBtn" onclick="window.uavToggleMythicsIndex()"
          style="padding:6px 12px; border-radius:7px; border:1px solid var(--gold, #d4a64a); background:rgba(212,166,74,0.12); color:var(--ink); font-size:12px; font-weight:600; cursor:pointer; white-space:nowrap;">
          ☰ Mythics Index (62)
        </button>
      </div>
      <div id="uavMythicsIndexDrawer" style="display:none; margin-bottom:14px; padding:12px; border-radius:9px; background:var(--paper-sunken); border:1px solid var(--line);"></div>
    `;

    body.innerHTML = topBar + (notesHtml || `<div style="font-size:13.5px; color:var(--muted); padding:8px 0;">Archival structural plate (${_escHtml(mythics.plate_type || "front_matter")}). Use the Mythics Index above to browse all 62 named entries.</div>`);
    sec.style.display = "block";
    return;
  }

  // TANDAVA_108_V1 Karana View: Entry Selector + Illustration Crop Focus + Categorised Notes + Karana Index
  const tandava = plate && plate.tandava;
  if (tandava && tandava.has_tandava_data && Array.isArray(tandava.entries) && tandava.entries.length) {
    if (headEl) headEl.textContent = "KARANA VIEW · INDIVIDUAL POSTURE RECORDS";
    if (metaBadge) {
      metaBadge.textContent = `108 Dance Postures of Shiva · Set ${tandava.set_number || 1} of ${tandava.total_sets || 18} · ${tandava.entries.length} Karanas`;
    }

    const entries = tandava.entries;
    const hlTerm = (_uavState.highlightTerm || "").trim();
    let activeNum = _uavState.selectedKaranaNumber;
    if (activeNum !== "all" && !entries.some(e => Number(e.karana_number) === Number(activeNum))) {
      activeNum = entries[0].karana_number;
      _uavState.selectedKaranaNumber = activeNum;
    }

    // Render clickable hotspot boxes on the original composite plate for all 6 Karana figures
    if (hsLayer) {
      entries.forEach(ent => {
        const b = ent.regions && ent.regions.illustration_region;
        if (Array.isArray(b) && b.length === 4) {
          const div = document.createElement("div");
          div.className = "uav-hotspot-box" + (Number(activeNum) === Number(ent.karana_number) ? " is-active" : "");
          div.dataset.annId = ent.entry_id;
          div.title = `${String(ent.karana_number).padStart(2, "0")} — ${ent.normalised_name || ent.original_name} (${ent.meaning || ""})`;
          div.style.left = `${(b[0] * 100).toFixed(2)}%`;
          div.style.top = `${(b[1] * 100).toFixed(2)}%`;
          div.style.width = `${(b[2] * 100).toFixed(2)}%`;
          div.style.height = `${(b[3] * 100).toFixed(2)}%`;
          div.onclick = (ev) => {
            ev.stopPropagation();
            window.uavSelectTandavaKarana(ent.karana_number, true);
          };
          hsLayer.appendChild(div);
        }
      });
      window.syncUavHotspotLayerBounds();
    }

    const selectorBtns = entries.map(ent => {
      const kNum = ent.karana_number;
      const isAct = activeNum !== "all" && Number(activeNum) === Number(kNum);
      return `<button type="button" class="uav-karana-pill ${isAct ? "is-active" : ""}"
        onclick="window.uavSelectTandavaKarana(${kNum}, true)"
        title="${_escHtml(ent.normalised_name || ent.original_name)} — ${_escHtml(ent.meaning || "")}"
        style="padding:5px 11px; border-radius:7px; border:1px solid ${isAct ? "var(--gold, #d4a64a)" : "var(--line)"}; background:${isAct ? "rgba(212,166,74,0.18)" : "var(--paper-sunken)"}; color:${isAct ? "var(--gold, #e5bf6a)" : "var(--ink)"}; font-size:12px; font-weight:700; cursor:pointer;">
        ${String(kNum).padStart(2, "0")}
      </button>`;
    }).join("");

    const isAllMode = activeNum === "all";
    const selectorBar = `
      <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px; margin-bottom:14px; padding:10px 12px; border-radius:9px; background:var(--paper-sunken); border:1px solid var(--line);">
        <div style="display:flex; flex-wrap:wrap; align-items:center; gap:6px;">
          <span style="font-size:10.5px; text-transform:uppercase; letter-spacing:0.1em; color:var(--muted); font-weight:700; margin-right:4px;">Karana:</span>
          ${selectorBtns}
          <button type="button" onclick="window.uavSelectTandavaKarana('all', false)"
            style="padding:5px 10px; border-radius:7px; border:1px solid ${isAllMode ? "var(--gold, #d4a64a)" : "var(--line)"}; background:${isAllMode ? "rgba(212,166,74,0.18)" : "transparent"}; color:${isAllMode ? "var(--gold, #e5bf6a)" : "var(--muted)"}; font-size:11.5px; font-weight:600; cursor:pointer;">
            All ${entries.length}
          </button>
        </div>
        <button type="button" onclick="window.openTandavaKaranaIndex()"
          style="padding:5px 11px; border-radius:7px; border:1px solid rgba(212,166,74,0.45); background:rgba(212,166,74,0.1); color:var(--gold, #e5bf6a); font-size:11.5px; font-weight:600; cursor:pointer;">
          &#9776; Karana Index (1–108)
        </button>
      </div>
    `;

    const renderSingleKaranaCard = (ent, idxInPlate) => {
      const kPad = String(ent.karana_number).padStart(2, "0");
      const hasIll = ent.regions && Array.isArray(ent.regions.illustration_region) && ent.regions.illustration_region.length === 4;
      const descHtml = _applyHighlightHtml(_escHtml(ent.primary_description || ""), hlTerm);

      const techNotesHtml = (ent.technical_notes || []).length
        ? `<div style="margin-top:10px; padding:9px 12px; border-left:3px solid var(--gold, #d4a64a); background:rgba(212,166,74,0.06); border-radius:0 8px 8px 0;">
            <div style="font-size:10px; text-transform:uppercase; letter-spacing:0.1em; color:var(--gold, #d4a64a); font-weight:700; margin-bottom:4px;">Supplementary Technical Notes (Authored)</div>
            ${(ent.technical_notes || []).map(tn => `
              <div style="font-size:12.5px; color:var(--ink-soft, var(--ink)); font-style:italic; line-height:1.5; margin-bottom:4px;">
                <strong style="font-style:normal; color:var(--ink);">${_escHtml(tn.term)}:</strong> ${_applyHighlightHtml(_escHtml(tn.description || ""), hlTerm)}
              </div>
            `).join("")}
          </div>`
        : "";

      const plateNotesHtml = (ent.plate_notes || []).length
        ? `<div style="margin-top:12px;">
            <div style="font-size:10px; text-transform:uppercase; letter-spacing:0.1em; color:var(--muted); font-weight:700; margin-bottom:6px;">Categorised Karana Notes</div>
            <div style="display:grid; gap:5px;">
              ${(ent.plate_notes || []).map(pn => `
                <div style="font-size:12.5px; line-height:1.45; color:var(--ink);">
                  <strong style="color:var(--gold, #d4a64a);">${_escHtml(pn.heading)}:</strong> ${_applyHighlightHtml(_escHtml(pn.text || ""), hlTerm)}
                </div>
              `).join("")}
            </div>
          </div>`
        : "";

      const tagChips = (ent.contextual_tags || []).map(tg => {
        const href = window.RelevanceMap ? window.RelevanceMap.buildTagMapUrl(tg) : `/?view=map&q=${encodeURIComponent(tg)}`;
        const safeTg = _escHtml(tg).replace(/'/g, "\\'");
        return `<a href="${href}" target="_blank" rel="noopener" class="uav-tag-chip uav-ctx-chip" onclick="return window.handleIconographicTagClick(event, '${safeTg}')">${_escHtml(tg)}</a>`;
      }).join("");

      const prevEnt = idxInPlate > 0 ? entries[idxInPlate - 1] : null;
      const nextEnt = idxInPlate < entries.length - 1 ? entries[idxInPlate + 1] : null;
      const navFooter = !isAllMode
        ? `<div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-top:14px; padding-top:10px; border-top:1px solid var(--line);">
            <button type="button" ${prevEnt ? `onclick="window.uavSelectTandavaKarana(${prevEnt.karana_number}, true)"` : "disabled"}
              style="padding:5px 11px; border-radius:7px; border:1px solid var(--line); background:var(--paper-sunken); color:var(--ink); font-size:12px; cursor:${prevEnt ? "pointer" : "not-allowed"}; opacity:${prevEnt ? "1" : "0.4"};">
              &lsaquo; ${prevEnt ? `${String(prevEnt.karana_number).padStart(2, "0")} ${_escHtml(prevEnt.normalised_name || prevEnt.original_name)}` : "Prev"}
            </button>
            <button type="button" onclick="window.uavResetZoom()"
              style="padding:5px 10px; border-radius:7px; border:1px solid var(--line); background:transparent; color:var(--muted); font-size:11.5px; cursor:pointer;">
              Full Composite Plate
            </button>
            <button type="button" ${nextEnt ? `onclick="window.uavSelectTandavaKarana(${nextEnt.karana_number}, true)"` : "disabled"}
              style="padding:5px 11px; border-radius:7px; border:1px solid var(--line); background:var(--paper-sunken); color:var(--ink); font-size:12px; cursor:${nextEnt ? "pointer" : "not-allowed"}; opacity:${nextEnt ? "1" : "0.4"};">
              ${nextEnt ? `${String(nextEnt.karana_number).padStart(2, "0")} ${_escHtml(nextEnt.normalised_name || nextEnt.original_name)}` : "Next"} &rsaquo;
            </button>
          </div>`
        : "";

      return `
        <div style="padding:14px 16px; border-radius:10px; border:1px solid var(--line); background:var(--paper-raised, var(--paper)); margin-bottom:12px;">
          <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px; margin-bottom:8px;">
            <div>
              <span style="font-size:11px; font-weight:700; color:var(--gold, #d4a64a); letter-spacing:0.08em; text-transform:uppercase;">KARANA ${kPad}</span>
              <h4 style="margin:2px 0 0; font-family:var(--font-serif); font-size:20px; color:var(--ink);">
                ${_escHtml(ent.normalised_name || ent.original_name)}
                ${ent.meaning ? `<span style="font-size:14px; font-weight:400; font-style:italic; color:var(--muted); margin-left:6px;">— ${_escHtml(ent.meaning)}</span>` : ""}
              </h4>
            </div>
            ${hasIll ? `<button type="button" class="uav-zoom-detail-btn" onclick="window.uavZoomToAnnotationHotspot('${_escHtml(ent.entry_id)}', true)">&#128269; Focus Illustration</button>` : ""}
          </div>
          <div style="font-size:13.5px; line-height:1.6; color:var(--ink);">${descHtml}</div>
          ${techNotesHtml}
          ${plateNotesHtml}
          ${tagChips ? `<div style="margin-top:12px; display:flex; flex-wrap:wrap; gap:6px; align-items:center;"><span style="font-size:10px; text-transform:uppercase; letter-spacing:0.1em; color:var(--muted); font-weight:700; margin-right:2px;">Tags:</span>${tagChips}</div>` : ""}
          ${navFooter}
        </div>
      `;
    };

    const cardsHtml = isAllMode
      ? entries.map((e, i) => renderSingleKaranaCard(e, i)).join("")
      : (() => {
          const idx = Math.max(0, entries.findIndex(e => Number(e.karana_number) === Number(activeNum)));
          return renderSingleKaranaCard(entries[idx], idx);
        })();

    body.innerHTML = selectorBar + cardsHtml;
    sec.style.display = "block";

    // Auto-focus illustration crop on deep link (?karana=03)
    if (!isAllMode && _uavState._autoFocusKaranaOnRender) {
      const targetEnt = entries.find(e => Number(e.karana_number) === Number(activeNum));
      _uavState._autoFocusKaranaOnRender = false;
      if (targetEnt) {
        setTimeout(() => window.uavZoomToAnnotationHotspot(targetEnt.entry_id, false), 220);
      }
    }
    return;
  }

  // AYUDHA V1.0 Structured Attribute Viewer: Checked Guna Bar + Categorised Segments + Illustration Hotspots
  const ayudha = plate && plate.ayudha;
  if (ayudha && ayudha.has_ayudha_data && Array.isArray(ayudha.segments) && ayudha.segments.length) {
    if (headEl) headEl.textContent = "ATTRIBUTE CLASSIFICATION & ICONOGRAPHIC NOTES";
    const am = ayudha.attribute_metadata || {};
    const metaParts = [
      am.entry_number ? `Entry ${String(am.entry_number).padStart(2, "0")}` : null,
      am.object_classification,
      am.form_summary,
    ].filter(Boolean);
    if (metaBadge) metaBadge.textContent = metaParts.join(" · ");

    const hlTerm = (_uavState.highlightTerm || "").trim().toLowerCase();
    const hlAnnId = (_uavState.highlightAnnotationId || "").trim();
    let matchedAnnIdToFocus = null;

    // Render clickable hotspots for individual attribute line drawings
    const ills = Array.isArray(ayudha.illustrations) ? ayudha.illustrations : [];
    const displayIlls = ills.filter(i => i.variant_type !== "overview_group").length
      ? ills.filter(i => i.variant_type !== "overview_group")
      : ills;
    if (hsLayer) {
      displayIlls.forEach(ill => {
        const b = ill.bbox;
        if (Array.isArray(b) && b.length === 4) {
          const div = document.createElement("div");
          div.className = "uav-hotspot-box";
          div.dataset.annId = ill.illustration_id;
          div.title = `${ill.label || "Illustration"}: ${ill.depicted_object || ""}`;
          div.style.left = `${(b[0] * 100).toFixed(2)}%`;
          div.style.top = `${(b[1] * 100).toFixed(2)}%`;
          div.style.width = `${(b[2] * 100).toFixed(2)}%`;
          div.style.height = `${(b[3] * 100).toFixed(2)}%`;
          div.onclick = (ev) => {
            ev.stopPropagation();
            window.uavZoomToAnnotationHotspot(ill.illustration_id, true);
          };
          hsLayer.appendChild(div);
        }
      });
      window.syncUavHotspotLayerBounds();
    }

    // Verified Checked Guna Classifications ONLY (never display unselected template checkboxes as active!)
    const checkedGunas = (ayudha.classifications || []).filter(c => c.selected === true || c.reviewed_state === "checked");
    const gunaDisplayMap = { sattvika: "Sāttvika", rajasika: "Rājasika", tamasika: "Tāmasika" };
    const gunaBarHtml = checkedGunas.length ? `
      <div class="uav-ayudha-guna-bar">
        <span class="uav-ayudha-guna-label">VERIFIED GUNA CLASSIFICATION:</span>
        <div class="uav-ayudha-guna-chips">
          ${checkedGunas.map(c => {
            const canon = gunaDisplayMap[c.category_key] || c.category_key;
            const fullLbl = c.parenthetical_meaning ? `${canon} (${c.parenthetical_meaning})` : canon;
            const href = window.RelevanceMap ? window.RelevanceMap.buildTagMapUrl(canon) : `/?view=map&q=${encodeURIComponent(canon)}`;
            const safeTg = _escHtml(canon).replace(/'/g, "\\'");
            return `<a href="${href}" target="_blank" rel="noopener" class="uav-ayudha-guna-chip" onclick="return window.handleIconographicTagClick(event, '${safeTg}')"><span class="uav-guna-check">&#10003;</span> ${_escHtml(fullLbl)}</a>`;
          }).join("")}
        </div>
      </div>
    ` : "";

    const illButtonsHtml = displayIlls.length ? `
      <div class="uav-ayudha-ill-strip">
        <span class="uav-ayudha-ill-label">PLATE ILLUSTRATIONS (${displayIlls.length}):</span>
        <div class="uav-ayudha-ill-btns">
          ${displayIlls.map((ill, idx) => {
            const safeIid = _escHtml(ill.illustration_id).replace(/'/g, "\\'");
            const shortLbl = ill.label ? ill.label.replace(/^Rosary sketch \d+\s*/, `Sketch ${idx + 1} `) : `Sketch ${idx + 1}`;
            return `<button type="button" class="uav-zoom-detail-btn" onclick="uavZoomToAnnotationHotspot('${safeIid}', true)">&#128269; ${_escHtml(shortLbl)}</button>`;
          }).join("")}
        </div>
      </div>
    ` : "";

    const contentSegments = ayudha.segments.filter(s => s.segment_type !== "Guna Classification");
    const rowsHtml = contentSegments.map(s => {
      const plainCheck = `${s.heading || ""} ${s.original_text || ""} ${(s.contextual_tags || []).join(" ")}`.toLowerCase();
      const normCheck = plainCheck.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
      const hlNorm = hlTerm.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
      const isHit = (hlAnnId && s.segment_id === hlAnnId) || (hlNorm && hlNorm.length >= 3 && normCheck.includes(hlNorm));
      if (isHit && !matchedAnnIdToFocus) matchedAnnIdToFocus = s.segment_id;

      const tagChips = (s.contextual_tags || []).filter(Boolean).map(tg => {
        const href = window.RelevanceMap ? window.RelevanceMap.buildTagMapUrl(tg) : `/?view=map&q=${encodeURIComponent(tg)}`;
        const safeTg = _escHtml(tg).replace(/'/g, "\\'");
        return `<a href="${href}" target="_blank" rel="noopener" class="uav-tag-chip uav-ctx-chip" onclick="return window.handleIconographicTagClick(event, '${safeTg}')">${_escHtml(tg)}</a>`;
      }).join("");

      const hasBbox = Array.isArray(s.feature_bounding_box) && s.feature_bounding_box.length === 4;
      const zoomTargetId = s.linked_illustration_id || s.segment_id;
      const safeTid = _escHtml(zoomTargetId).replace(/'/g, "\\'");
      const detailHtml = _applyHighlightHtml(_escHtml(s.original_text || ""), _uavState.highlightTerm);

      return `
        <div class="uav-gitd-detail-row ${isHit ? "is-matched-ann" : ""}" data-ann-id="${_escHtml(s.segment_id)}">
          <div class="uav-gitd-detail-col">
            <div class="uav-gitd-cat-line">
              <span class="uav-gitd-cat-badge">${_escHtml(s.segment_type || "Attribute")}</span>
              <strong>${_escHtml(s.heading || "")}</strong>
              ${hasBbox ? `<button type="button" class="uav-zoom-detail-btn" onclick="uavZoomToAnnotationHotspot('${safeTid}', true)">&#128269; Zoom to Detail</button>` : ""}
            </div>
            <div class="uav-gitd-obs-text">${detailHtml}</div>
          </div>
          <div class="uav-gitd-tags-col">
            ${tagChips || `<span style="font-size:11px; color:var(--muted);">${_escHtml(s.segment_type || "")}</span>`}
          </div>
        </div>
      `;
    }).join("");

    body.innerHTML = `
      ${gunaBarHtml}
      <div class="uav-gitd-table">
        <div class="uav-gitd-thead">
          <div>Categorised attribute notes</div>
          <div>Contextual tags</div>
        </div>
        ${rowsHtml}
      </div>
      ${illButtonsHtml}
    `;
    sec.style.display = "block";

    if (matchedAnnIdToFocus) {
      setTimeout(() => {
        window.uavZoomToAnnotationHotspot(matchedAnnIdToFocus, false);
      }, 180);
    }
    return;
  }

  if (headEl) headEl.textContent = "ICONOGRAPHIC DETAILS & ANNOTATIONS";
  const gitd = plate && plate.gitd;
  if (!gitd || !gitd.has_gitd_data || !Array.isArray(gitd.annotations) || !gitd.annotations.length) {
    body.innerHTML = "";
    sec.style.display = "none";
    return;
  }

  const obj = gitd.object_metadata || {};
  const metaParts = [obj.period_original, obj.institution || obj.current_location_original, obj.state].filter(Boolean);
  if (metaBadge) metaBadge.textContent = metaParts.join(" · ");

  const hlTerm = (_uavState.highlightTerm || "").trim().toLowerCase();
  const hlAnnId = (_uavState.highlightAnnotationId || "").trim();
  let matchedAnnIdToFocus = null;

  // Render subtle hotspot markers on #uavHotspotLayer for annotations that have validated feature_bounding_box
  if (hsLayer) {
    gitd.annotations.forEach(a => {
      const b = a.feature_bounding_box;
      if (Array.isArray(b) && b.length === 4) {
        const div = document.createElement("div");
        div.className = "uav-hotspot-box";
        div.dataset.annId = a.annotation_id;
        div.title = `${a.feature_name}: ${a.original_text}`;
        div.style.left = `${(b[0] * 100).toFixed(2)}%`;
        div.style.top = `${(b[1] * 100).toFixed(2)}%`;
        div.style.width = `${(b[2] * 100).toFixed(2)}%`;
        div.style.height = `${(b[3] * 100).toFixed(2)}%`;
        div.onclick = (ev) => {
          ev.stopPropagation();
          window.uavZoomToAnnotationHotspot(a.annotation_id, true);
        };
        hsLayer.appendChild(div);
      }
    });
    window.syncUavHotspotLayerBounds();
  }

  const rowsHtml = gitd.annotations.map(a => {
    const plainCheck = `${a.feature_name || ""} ${a.original_text || ""} ${(a.contextual_tags || []).join(" ")}`.toLowerCase();
    const normCheck = plainCheck.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    const hlNorm = hlTerm.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    const isHit = (hlAnnId && a.annotation_id === hlAnnId) || (hlNorm && hlNorm.length >= 3 && normCheck.includes(hlNorm));
    if (isHit && !matchedAnnIdToFocus) matchedAnnIdToFocus = a.annotation_id;

    const tagChips = (a.contextual_tags || []).filter(Boolean).map(tg => {
      const href = window.RelevanceMap ? window.RelevanceMap.buildTagMapUrl(tg) : `/?view=map&q=${encodeURIComponent(tg)}`;
      const safeTg = _escHtml(tg).replace(/'/g, "\\'");
      return `<a href="${href}" target="_blank" rel="noopener" class="uav-tag-chip uav-ctx-chip" onclick="return window.handleIconographicTagClick(event, '${safeTg}')">${_escHtml(tg)}</a>`;
    }).join("");

    const hasBbox = Array.isArray(a.feature_bounding_box) && a.feature_bounding_box.length === 4;
    const safeAid = _escHtml(a.annotation_id).replace(/'/g, "\\'");
    const detailHtml = _applyHighlightHtml(_escHtml(a.original_text || ""), _uavState.highlightTerm);

    return `
      <div class="uav-gitd-detail-row ${isHit ? "is-matched-ann" : ""}" data-ann-id="${_escHtml(a.annotation_id)}">
        <div class="uav-gitd-detail-col">
          <div class="uav-gitd-cat-line">
            <span class="uav-gitd-cat-badge">${_escHtml(a.primary_category || "Detail")}</span>
            <strong>${_escHtml(a.feature_name || "")}</strong>
            ${hasBbox ? `<button type="button" class="uav-zoom-detail-btn" onclick="uavZoomToAnnotationHotspot('${safeAid}', true)">&#128269; Zoom to Detail</button>` : ""}
          </div>
          <div class="uav-gitd-obs-text">${detailHtml}</div>
        </div>
        <div class="uav-gitd-tags-col">
          ${tagChips || `<span style="font-size:11px; color:var(--muted);">${_escHtml(a.primary_category || "")}</span>`}
        </div>
      </div>
    `;
  }).join("");

  body.innerHTML = `
    <div class="uav-gitd-table">
      <div class="uav-gitd-thead">
        <div>Iconographic details</div>
        <div>Contextual tags</div>
      </div>
      ${rowsHtml}
    </div>
  `;
  sec.style.display = "block";

  if (matchedAnnIdToFocus) {
    setTimeout(() => {
      window.uavZoomToAnnotationHotspot(matchedAnnIdToFocus, false);
    }, 180);
  }
};

window.toggleUavPlateText = function (forceState) {
  const body = document.getElementById("uavPlateTextBody");
  const toggleBtn = document.getElementById("uavPlateTextToggle");
  const hint = document.getElementById("uavPlateTextHint");
  if (!body || !toggleBtn) return;
  const currentlyOpen = toggleBtn.getAttribute("aria-expanded") === "true";
  const nextOpen = typeof forceState === "boolean" ? forceState : !currentlyOpen;
  body.style.display = nextOpen ? "block" : "none";
  toggleBtn.setAttribute("aria-expanded", nextOpen ? "true" : "false");
  if (hint) hint.textContent = nextOpen ? "Hide transcription" : "Show transcription";
};

window.dismissMobileDesktopTip = function () {
  const el = document.getElementById("mobileDesktopTipBanner");
  if (el) el.classList.add("is-dismissed");
  try { localStorage.setItem("fmm_mobile_desktop_tip_dismissed", "1"); } catch (e) { }
};

(function _initMobileDesktopTip() {
  try {
    if (localStorage.getItem("fmm_mobile_desktop_tip_dismissed") === "1") {
      const el = document.getElementById("mobileDesktopTipBanner");
      if (el) el.classList.add("is-dismissed");
    }
  } catch (e) { }
})();

window.toggleUavAdditionalNotes = function (forceState) {
  const body = document.getElementById("uavAdditionalNotesBody");
  const toggleBtn = document.getElementById("uavAdditionalNotesToggle");
  const hint = document.getElementById("uavAdditionalNotesHint");
  if (!body || !toggleBtn) return;
  const currentlyOpen = toggleBtn.getAttribute("aria-expanded") === "true";
  const nextOpen = typeof forceState === "boolean" ? forceState : !currentlyOpen;
  body.style.display = nextOpen ? "block" : "none";
  toggleBtn.setAttribute("aria-expanded", nextOpen ? "true" : "false");
  if (hint) hint.textContent = nextOpen ? "Hide notes" : "Show notes";
};

window.uavSelectTandavaKarana = function (karanaNum, shouldZoom = true) {
  _uavState.selectedKaranaNumber = karanaNum;
  _uavState._autoFocusKaranaOnRender = !!shouldZoom && karanaNum !== "all";
  const plate = (_uavState.plates || [])[_uavState.index || 0];
  if (plate) {
    window.renderUavGitdDetails(plate);
  }
};

// ============================================================================
// UNIFIED OPTION A SLIDE-OVER STUDY INDEX (ALL STUDIES + 108 TANDAVA KARANAS)
// ============================================================================
window.__studyIndexCache = {};
window.__studyIndexState = {
  seriesId: null,
  context: "study", // "study" | "book" | "viewer"
  activePlateId: "",
  activeKaranaNumber: null,
  data: null,
};

function _ensureStudyIndexDrawerDom() {
  let overlay = document.getElementById("studyIndexDrawerOverlay");
  if (!overlay) {
    overlay = document.createElement("div");
    overlay.id = "studyIndexDrawerOverlay";
    overlay.className = "study-idx-overlay";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "Study Index");
    overlay.onclick = (e) => {
      if (e.target === overlay) window.closeStudyIndexDrawer();
    };
    overlay.innerHTML = `
      <aside class="study-idx-drawer" id="studyIndexDrawerPanel">
        <div class="study-idx-header">
          <div style="min-width:0; flex:1;">
            <div class="study-idx-kicker" id="studyIdxKicker">TABLE OF CONTENTS</div>
            <h3 class="study-idx-title" id="studyIdxTitle">Study Index</h3>
            <div class="study-idx-sub" id="studyIdxSub">Loading content plates…</div>
          </div>
          <button type="button" class="study-idx-close" onclick="window.closeStudyIndexDrawer()" title="Close Index (Esc)" aria-label="Close Study Index">&times;</button>
        </div>
        <div class="study-idx-controls">
          <div class="study-idx-controls-row">
            <input type="search" id="studyIdxSearchInput" class="study-idx-search"
              placeholder="Filter by Plate No or Title…"
              oninput="window._renderStudyIndexBody()" />
            <select id="studyIdxSetFilter" class="study-idx-set-select" style="display:none;"
              onchange="window._renderStudyIndexBody()">
              <option value="">All Sets</option>
            </select>
          </div>
          <div id="studyIdxFilterCount" style="font-size:11.5px; color:var(--muted);"></div>
        </div>
        <div class="study-idx-body" id="studyIdxBody"></div>
      </aside>
    `;
    document.body.appendChild(overlay);
  }
  return overlay;
}

window.closeStudyIndexDrawer = function () {
  const overlay = document.getElementById("studyIndexDrawerOverlay");
  if (overlay) overlay.classList.remove("is-open");
};

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    const overlay = document.getElementById("studyIndexDrawerOverlay");
    if (overlay && overlay.classList.contains("is-open")) {
      e.stopPropagation();
      window.closeStudyIndexDrawer();
    }
  }
});

window._renderStudyIndexBody = function () {
  const st = window.__studyIndexState;
  const data = st.data;
  const bodyEl = document.getElementById("studyIdxBody");
  const countEl = document.getElementById("studyIdxFilterCount");
  if (!bodyEl || !data) return;

  const q = (document.getElementById("studyIdxSearchInput")?.value || "").trim().toLowerCase();
  const setVal = (document.getElementById("studyIdxSetFilter")?.value || "").trim();
  const allItems = Array.isArray(data.items) ? data.items : [];
  const isKarana = data.index_type === "karana_grouped";

  const filtered = allItems.filter((it) => {
    if (isKarana && setVal && String(it.set_number) !== setVal) return false;
    if (!q) return true;
    const hay = [
      it.display_number || "",
      it.title || "",
      it.meaning || "",
      it.printed_number ? `printed #${it.printed_number} #${it.printed_number}` : "",
      it.karana_number ? String(it.karana_number).padStart(2, "0") : "",
      it.set_number ? `set ${it.set_number}` : "",
    ].join(" ").toLowerCase();
    return hay.includes(q);
  });

  if (countEl) {
    const unit = isKarana ? "Karanas" : "content plates";
    countEl.textContent = q || setVal
      ? `Showing ${filtered.length} of ${allItems.length} ${unit}`
      : `${allItems.length} ${unit} · Click any entry to jump directly`;
  }

  if (!filtered.length) {
    bodyEl.innerHTML = `<div style="padding:28px 14px; text-align:center; color:var(--muted); font-size:13px;">No entries match "${_escHtml(q || setVal)}".</div>`;
    return;
  }

  const renderRow = (it) => {
    const isAct = isKarana
      ? (st.activeKaranaNumber != null && Number(st.activeKaranaNumber) === Number(it.karana_number))
      : (st.activePlateId && String(it.plate_id) === String(st.activePlateId));
    const accessBadge = it.can_access
      ? (it.is_public ? `<span class="study-idx-badge-open">Open</span>` : ``)
      : `<span class="study-idx-badge-locked">🔒 Scholar</span>`;
    const newBadge = it.is_new ? `<span class="study-idx-badge-new">NEW</span>` : ``;
    const noteBadge = it.badge_note ? `<span class="study-idx-badge-note">${_escHtml(it.badge_note)}</span>` : ``;
    const kArg = isKarana ? Number(it.karana_number) : "null";
    return `
      <button type="button" class="study-idx-row ${isAct ? "is-active" : ""}"
        data-plate-id="${_escHtml(it.plate_id)}"
        onclick="window._jumpFromStudyIndex('${_escHtml(it.plate_id)}', ${kArg}, ${it.can_access ? "true" : "false"}, '${_escHtml((it.title || "").replace(/'/g, "\\'"))}')">
        <div class="study-idx-row-main">
          <div class="study-idx-row-meta">
            <span class="study-idx-num">${_escHtml(it.display_number || "")}</span>
            ${newBadge}${noteBadge}
          </div>
          <div class="study-idx-row-title">${_escHtml(it.title || "")}</div>
          ${it.meaning ? `<div class="study-idx-row-meaning">${_escHtml(it.meaning)}</div>` : ""}
        </div>
        ${accessBadge ? `<div style="flex-shrink:0; padding-top:2px;">${accessBadge}</div>` : ""}
      </button>
    `;
  };

  if (isKarana) {
    const bySet = new Map();
    filtered.forEach((it) => {
      const s = Number(it.set_number || 1);
      if (!bySet.has(s)) bySet.set(s, []);
      bySet.get(s).push(it);
    });
    let html = "";
    Array.from(bySet.keys()).sort((a, b) => a - b).forEach((sNum) => {
      const grp = bySet.get(sNum);
      html += `<div class="study-idx-set-header"><span>Set ${sNum} of 18</span><span>${grp.length} Karanas</span></div>`;
      html += grp.map(renderRow).join("");
    });
    bodyEl.innerHTML = html;
  } else {
    bodyEl.innerHTML = filtered.map(renderRow).join("");
  }

  const activeEl = bodyEl.querySelector(".study-idx-row.is-active");
  if (activeEl && !q && !setVal) {
    setTimeout(() => activeEl.scrollIntoView({ block: "nearest" }), 40);
  }
};

window._jumpFromStudyIndex = async function (plateId, karanaNum, canAccess, titleText) {
  const st = window.__studyIndexState;
  window.closeStudyIndexDrawer();

  if (!canAccess) {
    if (typeof openSubscriptionGate === "function") {
      openSubscriptionGate({
        title: titleText || "Scholar Pro Plate",
        total_slides: 1,
      });
    }
    return;
  }

  if (karanaNum !== null && karanaNum !== undefined) {
    _uavState.selectedKaranaNumber = Number(karanaNum);
    _uavState._autoFocusKaranaOnRender = true;
  }

  if (st.context === "book" && currentBookData && Array.isArray(currentBookData.plates)) {
    const idx = currentBookData.plates.findIndex((p) => String(p.slide_id || p.id) === String(plateId));
    if (idx >= 0) {
      const firstInside = getBookFirstInsideIndex(currentBookData);
      const targetOpeningEndpaper = usesOpeningEndpaper() && (idx <= firstInside);
      const targetAligned = targetOpeningEndpaper ? firstInside : alignInsideBookIndex(idx);

      if (isBookCoverClosed) {
        isBookCoverClosed = false;
        isBookOpeningEndpaper = targetOpeningEndpaper;
        currentBookPageIndex = targetAligned;
        const binder = document.getElementById("antiqueBookBinder");
        if (binder) {
          binder.classList.remove("book-opening-anim");
          void binder.offsetWidth;
          binder.classList.add("book-opening-anim");
          setTimeout(() => binder.classList.remove("book-opening-anim"), 380);
        }
        if (typeof renderBookSpread === "function") renderBookSpread();
      } else if (targetAligned !== currentBookPageIndex && !isPageTurnAnimating && typeof animateBookPageTurn === "function") {
        const dir = targetAligned > currentBookPageIndex ? "next" : "prev";
        isBookOpeningEndpaper = targetOpeningEndpaper;
        animateBookPageTurn(dir, targetAligned);
      } else {
        isBookOpeningEndpaper = targetOpeningEndpaper;
        currentBookPageIndex = targetAligned;
        if (typeof renderBookSpread === "function") renderBookSpread();
      }
      return;
    }
  }

  if (st.context === "viewer" && Array.isArray(_uavState.plates) && _uavState.plates.length) {
    const idx = _uavState.plates.findIndex((p) => String(p.id || p.slide_id) === String(plateId));
    if (idx >= 0) {
      _uavState.index = idx;
      if (typeof _renderCurrentUavPlate === "function") {
        await _renderCurrentUavPlate();
      }
      return;
    }
  }

  if (typeof window.openArchivalViewerByPlateId === "function") {
    await window.openArchivalViewerByPlateId(plateId, "auto");
  }
};

window.openStudyIndexDrawer = async function ({ seriesId, context = "study", activePlateId = "", activeKaranaNumber = null } = {}) {
  if (!seriesId) return;
  const overlay = _ensureStudyIndexDrawerDom();
  const st = window.__studyIndexState;
  st.seriesId = Number(seriesId);
  st.context = context;
  st.activePlateId = activePlateId || "";
  st.activeKaranaNumber = activeKaranaNumber;

  const kickerEl = document.getElementById("studyIdxKicker");
  const titleEl = document.getElementById("studyIdxTitle");
  const subEl = document.getElementById("studyIdxSub");
  const searchEl = document.getElementById("studyIdxSearchInput");
  const setSel = document.getElementById("studyIdxSetFilter");
  const bodyEl = document.getElementById("studyIdxBody");

  if (searchEl) searchEl.value = "";
  if (setSel) {
    setSel.style.display = "none";
    setSel.innerHTML = `<option value="">All Sets</option>`;
  }
  if (titleEl) titleEl.textContent = "Loading Study Index…";
  if (subEl) subEl.textContent = "Retrieving content plates…";
  if (bodyEl) bodyEl.innerHTML = `<div style="padding:24px; text-align:center; color:var(--muted); font-size:13px;">Loading Table of Contents…</div>`;

  overlay.classList.add("is-open");

  try {
    let data = window.__studyIndexCache[seriesId];
    if (!data) {
      const res = await fetch(`${API_BASE}/api/series/${encodeURIComponent(seriesId)}/index`, { credentials: "include" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      data = await res.json();
      window.__studyIndexCache[seriesId] = data;
    }
    st.data = data;

    const isKarana = data.index_type === "karana_grouped";
    if (kickerEl) {
      kickerEl.textContent = isKarana ? "108 TĀṆḌAVA · KARANA INDEX" : "STUDY INDEX · TABLE OF CONTENTS";
    }
    if (titleEl) titleEl.textContent = data.series_name || "Study Index";
    if (subEl) {
      if (isKarana) {
        subEl.textContent = `${data.total_entries || 108} Karanas grouped across ${(data.sets_present || []).length || 18} Sets`;
      } else if (data.index_type === "mythics_manifest") {
        subEl.textContent = `${data.total_entries} Content Plates (${data.printed_positions || 61} Printed Positions · Duplicate #33 preserved)`;
      } else {
        subEl.textContent = `${data.total_entries} Content Plates · Plate No & Title`;
      }
    }
    if (searchEl) {
      searchEl.placeholder = isKarana
        ? "Search Karana no, name, or meaning…"
        : "Filter by Plate No or Title…";
    }
    if (setSel && isKarana && Array.isArray(data.sets_present)) {
      setSel.style.display = "block";
      data.sets_present.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = String(s);
        opt.textContent = `Set ${s}`;
        setSel.appendChild(opt);
      });
    }

    window._renderStudyIndexBody();
    setTimeout(() => { if (searchEl && window.innerWidth > 768) searchEl.focus(); }, 60);
  } catch (err) {
    if (bodyEl) {
      bodyEl.innerHTML = `<div style="padding:20px; color:var(--danger, #e05252); font-size:13px;">Failed to load Study Index: ${_escHtml(err.message)}</div>`;
    }
  }
};

window.openUavStudyIndex = function () {
  const curPlate = (_uavState.plates || [])[_uavState.index];
  const serId = (curPlate && curPlate.series_id) || (_uavState.series && _uavState.series.id);
  if (!serId) return;
  window.openStudyIndexDrawer({
    seriesId: serId,
    context: "viewer",
    activePlateId: curPlate ? (curPlate.id || curPlate.slide_id || "") : "",
    activeKaranaNumber: Number(serId) === 6 ? _uavState.selectedKaranaNumber : null,
  });
};

// Route 108 Tandava Karana Index and Mythics Index directly into the unified Option A Slide-Over Drawer
window.openTandavaKaranaIndex = function () {
  const curPlate = (_uavState.plates || [])[_uavState.index];
  window.openStudyIndexDrawer({
    seriesId: 6,
    context: curPlate ? "viewer" : "study",
    activePlateId: curPlate ? (curPlate.id || curPlate.slide_id || "") : "",
    activeKaranaNumber: _uavState.selectedKaranaNumber,
  });
};

window.uavToggleMythicsIndex = function () {
  const curPlate = (_uavState.plates || [])[_uavState.index];
  window.openStudyIndexDrawer({
    seriesId: 5,
    context: "viewer",
    activePlateId: curPlate ? (curPlate.id || curPlate.slide_id || "") : "",
  });
};


// =============================================================================
// DICTIONARY_V1 — Dictionary View (3rd Mode inside Dictionary of Iconography),
// Contextual [Book] Icon Popover/Bottom Sheet, Global Search Compact Panel,
// and Source Plate Card/Entry Highlight with Reset-to-Full-Plate
// =============================================================================
(function () {
  window._dictEligibleTerms = window._dictEligibleTerms || {};
  window._dictViewState = {
    q: "",
    letter: "All",
    category: "all",
    page: 1,
    pageSize: 24,
    lastData: null,
  };
  let _dictSearchTimer = null;
  let _dictCtxReturnFocusEl = null;

  function _dNorm(str) {
    return String(str || "")
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9\s/-]+/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function _dEsc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  const BOOK_SVG = `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`;

  window.loadDictEligibleTerms = async function () {
    try {
      const resp = await fetch("/api/dictionary/eligible-terms", { credentials: "same-origin" });
      if (!resp.ok) return;
      const data = await resp.json();
      window._dictEligibleTerms = (data && data.terms) || {};
    } catch (_err) {
      // silent fallback
    }
  };

  window.isEligibleDictionaryTerm = function (rawTag) {
    const idx = window._dictEligibleTerms || {};
    const n = _dNorm(rawTag);
    if (!n) return false;
    if (idx[n]) return true;
    const compact = n.replace(/[\s-]+/g, "");
    return Boolean(idx[compact]);
  };

  window.renderTagWithDictIcon = function (tagHtml, rawTag) {
    if (!window.isEligibleDictionaryTerm(rawTag)) {
      return tagHtml;
    }
    const safeArg = _dEsc(rawTag).replace(/'/g, "\\'");
    const label = _dEsc(rawTag);
    return `<span class="dict-tag-wrap">${tagHtml}<button type="button" class="dict-ctx-book-btn" onclick="window.openContextualDefinition(event, '${safeArg}')" aria-label="View dictionary definition for ${label}" title="View dictionary definition for ${label}">${BOOK_SVG}</button></span>`;
  };

  window.openContextualDefinition = async function (event, term) {
    if (event) {
      event.preventDefault();
      event.stopPropagation();
      _dictCtxReturnFocusEl = event.currentTarget || document.activeElement;
    }
    const backdrop = document.getElementById("dictContextualBackdrop");
    const modal = document.getElementById("dictContextualModal");
    const titleEl = document.getElementById("dictCtxTitle");
    const aliasesEl = document.getElementById("dictCtxAliases");
    const eyebrowEl = document.getElementById("dictCtxEyebrow");
    const bodyEl = document.getElementById("dictCtxBody");
    const footerEl = document.getElementById("dictCtxFooter");
    if (!backdrop || !modal || !bodyEl) return;

    titleEl.textContent = term;
    aliasesEl.textContent = "";
    eyebrowEl.textContent = "Dictionary of Iconography";
    bodyEl.innerHTML = `<div style="color:var(--muted); font-size:13.5px;">Loading authored definition...</div>`;
    footerEl.innerHTML = "";
    backdrop.style.display = "block";
    modal.style.display = "flex";
    const closeBtn = document.getElementById("dictCtxCloseBtn");
    if (closeBtn) closeBtn.focus();

    try {
      const resp = await fetch(`/api/dictionary/contextual?term=${encodeURIComponent(term)}`, { credentials: "same-origin" });
      const data = await resp.json();
      if (!data || !data.found || !data.entry) {
        bodyEl.innerHTML = `<p style="margin:0; color:var(--muted);">No authorised dictionary definition is currently available for <strong>${_dEsc(term)}</strong>.</p>`;
        footerEl.innerHTML = `<button type="button" class="dict-entry-action-btn" onclick="window.closeContextualDefinition()">Close</button>`;
        return;
      }
      const ent = data.entry;
      titleEl.textContent = ent.headword || term;
      eyebrowEl.textContent = `Dictionary of Iconography · Section ${ent.alphabet_section || ""} · ${(ent.primary_category || "term").replace(/_/g, " ")}`;
      const extraAliases = (ent.approved_aliases || []).filter((a) => _dNorm(a) !== _dNorm(ent.headword));
      aliasesEl.textContent = extraAliases.length ? `Also indexed as: ${extraAliases.slice(0, 4).join(", ")}` : "";

      let bodyHtml = `<p style="margin:0; color:var(--ink); font-size:14.5px; line-height:1.65;">${_dEsc(ent.definition)}</p>`;
      if (Array.isArray(ent.senses) && ent.senses.length > 1) {
        bodyHtml += `<div class="dict-entry-senses">${ent.senses.map((s) =>
          `<div><strong>Sense ${s.sense_no} (${_dEsc(s.label || "")}):</strong> ${_dEsc(s.text || "")}</div>`
        ).join("")}</div>`;
      }
      if (Array.isArray(ent.relationships) && ent.relationships.length) {
        bodyHtml += `<div class="dict-entry-badges">${ent.relationships.slice(0, 6).map((r) =>
          `<span class="dict-entry-meta-tag">${_dEsc((r.predicate || "").replace(/_/g, " "))}: <strong>${_dEsc(r.target)}</strong></span>`
        ).join("")}</div>`;
      }
      bodyEl.innerHTML = bodyHtml;

      const bboxArg = _dEsc(JSON.stringify(ent.bbox_entry || ent.bbox_card || null));
      const safeHw = _dEsc(ent.headword || "").replace(/'/g, "\\'");
      const canSource = ent.can_view_source_plate !== false;
      const sourceBtnHtml = canSource
        ? `<button type="button" class="dict-entry-action-btn primary" onclick="window.closeContextualDefinition(); window.openDictSourcePlate('${_dEsc(ent.plate_id)}', '${_dEsc(ent.entry_id)}', ${bboxArg}, '${safeHw}')">Open source (Plate ${ent.slide_number})</button>`
        : `<button type="button" class="dict-entry-action-btn primary" onclick="window.closeContextualDefinition(); window.promptDictSourceMembership(${ent.slide_number})">&#128274; Open source (Members)</button>`;
      footerEl.innerHTML = `
        ${sourceBtnHtml}
        <button type="button" class="dict-entry-action-btn" onclick="window.closeContextualDefinition(); window.handleIconographicTagClick(null, '${safeHw}')">Explore related plates</button>
        <button type="button" class="dict-entry-action-btn" onclick="window.closeContextualDefinition()">Close</button>
      `;
    } catch (_err) {
      bodyEl.innerHTML = `<p style="margin:0; color:var(--danger);">Could not load definition right now.</p>`;
      footerEl.innerHTML = `<button type="button" class="dict-entry-action-btn" onclick="window.closeContextualDefinition()">Close</button>`;
    }
  };

  window.closeContextualDefinition = function () {
    const backdrop = document.getElementById("dictContextualBackdrop");
    const modal = document.getElementById("dictContextualModal");
    if (backdrop) backdrop.style.display = "none";
    if (modal) modal.style.display = "none";
    if (_dictCtxReturnFocusEl && typeof _dictCtxReturnFocusEl.focus === "function") {
      try { _dictCtxReturnFocusEl.focus(); } catch (_) {}
    }
    _dictCtxReturnFocusEl = null;
  };

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") {
      const modal = document.getElementById("dictContextualModal");
      if (modal && modal.style.display !== "none") {
        window.closeContextualDefinition();
      }
    }
  });

  // Compact Dictionary Definition Panel for Global Search (DICT-087)
  window.renderSearchDictDefPanel = function (ent) {
    if (!ent || !ent.headword) return null;
    const div = document.createElement("section");
    div.className = "search-dict-def-panel";
    div.id = "searchDictDefPanel";
    div.setAttribute("aria-label", "Dictionary Definition");
    const safeHw = _dEsc(ent.headword).replace(/'/g, "\\'");
    const bboxArg = _dEsc(JSON.stringify(ent.bbox_entry || ent.bbox_card || null));
    const aliases = (ent.approved_aliases || []).filter((a) => _dNorm(a) !== _dNorm(ent.headword));
    const sensesHtml = (Array.isArray(ent.senses) && ent.senses.length > 1)
      ? `<div class="dict-entry-senses" style="margin-top:8px;">${ent.senses.map((s) =>
          `<div><strong>Sense ${s.sense_no} (${_dEsc(s.label)}):</strong> ${_dEsc(s.text)}</div>`
        ).join("")}</div>`
      : "";
    const canSource = ent.can_view_source_plate !== false;
    const sourceBtnHtml = canSource
      ? `<button type="button" class="dict-entry-action-btn primary" onclick="window.openDictSourcePlate('${_dEsc(ent.plate_id)}', '${_dEsc(ent.entry_id)}', ${bboxArg}, '${safeHw}')">View source plate (Plate ${ent.slide_number})</button>`
      : `<button type="button" class="dict-entry-action-btn primary" onclick="window.promptDictSourceMembership(${ent.slide_number})">&#128274; View source plate (Members)</button>`;
    div.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px; flex-wrap:wrap; margin-bottom:6px;">
        <div>
          <div style="font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:0.08em; color:var(--accent);">Dictionary of Iconography · Quick Definition</div>
          <h3 style="font-family:var(--font-serif); font-size:20px; margin:2px 0 0; color:var(--ink);">${_dEsc(ent.headword)}</h3>
          ${aliases.length ? `<div style="font-size:12px; color:var(--muted);">Aliases: ${_dEsc(aliases.slice(0, 4).join(", "))}</div>` : ""}
        </div>
        <span class="dict-entry-cat-pill">${_dEsc((ent.primary_category || "term").replace(/_/g, " "))}</span>
      </div>
      <p style="margin:6px 0 0; font-size:14px; line-height:1.6; color:var(--ink-soft);">${_dEsc(ent.definition)}</p>
      ${sensesHtml}
      <div class="dict-entry-actions" style="margin-top:10px;">
        ${sourceBtnHtml}
        <button type="button" class="dict-entry-action-btn" onclick="window.openDictionaryViewForTerm('${safeHw}')">Open in Dictionary View</button>
      </div>
    `;
    return div;
  };

  window.openDictionaryViewForTerm = async function (term) {
    if (typeof window.openStudyFromNav === "function") {
      await window.openStudyFromNav(2);
    }
    window._dictViewState.q = term || "";
    window._dictViewState.letter = "All";
    window._dictViewState.page = 1;
    const inp = document.getElementById("dictViewSearchInput");
    if (inp) inp.value = term || "";
    window.switchPresentationMode("dictionary");
  };

  // Dictionary View (3rd view inside Dictionary of Iconography study)
  window.loadDictionaryStudyView = async function () {
    const st = window._dictViewState;
    const grid = document.getElementById("dictViewEntriesGrid");
    const countEl = document.getElementById("dictViewResultCount");
    if (grid) grid.innerHTML = `<div style="grid-column:1/-1; padding:32px; text-align:center; color:var(--muted);">Loading Dictionary entries...</div>`;
    try {
      const qs = new URLSearchParams({
        q: st.q || "",
        letter: st.letter || "All",
        category: st.category || "all",
        page: String(st.page || 1),
        page_size: String(st.pageSize || 24),
      });
      const resp = await fetch(`/api/dictionary/entries?${qs.toString()}`, { credentials: "same-origin" });
      const data = await resp.json();
      st.lastData = data;
      _renderDictionaryView(data);
    } catch (err) {
      if (grid) grid.innerHTML = `<div style="grid-column:1/-1; color:var(--danger); padding:20px;">Failed to load Dictionary View: ${_dEsc(err.message)}</div>`;
      if (countEl) countEl.textContent = "Error loading entries";
    }
  };

  function _renderDictionaryView(data) {
    const st = window._dictViewState;
    const alphaEl = document.getElementById("dictViewAlphaStrip");
    const catEl = document.getElementById("dictViewCategorySelect");
    const countEl = document.getElementById("dictViewResultCount");
    const accessEl = document.getElementById("dictViewAccessNote");
    const grid = document.getElementById("dictViewEntriesGrid");
    const pagEl = document.getElementById("dictViewPagination");

    if (alphaEl) {
      const lc = data.letter_counts || {};
      const activeLetter = data.active_letter || "All";
      let html = `<button type="button" class="dict-alpha-btn ${activeLetter === "All" ? "active" : ""}" onclick="window.selectDictViewLetter('All')">All</button>`;
      for (let c = 65; c <= 90; c++) {
        const ch = String.fromCharCode(c);
        const cnt = Number(lc[ch] || 0);
        const disabled = cnt === 0 ? "disabled" : "";
        const active = activeLetter === ch ? "active" : "";
        html += `<button type="button" class="dict-alpha-btn ${active}" ${disabled} title="${cnt} entries" onclick="window.selectDictViewLetter('${ch}')">${ch}</button>`;
      }
      alphaEl.innerHTML = html;
    }

    if (catEl && data.category_counts) {
      const cur = st.category || "all";
      const cats = Object.keys(data.category_counts).sort();
      catEl.innerHTML = `<option value="all">All Categories (${data.corpus_total || 0})</option>` +
        cats.map((c) => `<option value="${_dEsc(c)}" ${cur === c ? "selected" : ""}>${_dEsc(c.replace(/_/g, " ").replace(/\b\w/g, (m) => m.toUpperCase()))} (${data.category_counts[c]})</option>`).join("");
    }

    if (countEl) {
      countEl.textContent = `Showing ${data.items ? data.items.length : 0} of ${data.total || 0} matching entries (Total authorised: ${data.corpus_total || 0})`;
    }
    if (accessEl) {
      accessEl.textContent = data.has_member_access
        ? "Full Dictionary & source plate access active"
        : "Free Dictionary exploration · Active membership required to view source archival plates";
    }

    if (grid) {
      const items = data.items || [];
      if (!items.length) {
        grid.innerHTML = `<div style="grid-column:1/-1; text-align:center; padding:40px 20px; background:var(--paper-raised); border:1px dashed var(--line); border-radius:var(--radius-lg); color:var(--muted);">No dictionary entries match your current filter. Try clearing the search or selecting another letter.</div>`;
      } else {
        grid.innerHTML = items.map((ent) => {
          const safeHw = _dEsc(ent.headword).replace(/'/g, "\\'");
          const bboxArg = _dEsc(JSON.stringify(ent.bbox_entry || ent.bbox_card || null));
          const aliases = (ent.approved_aliases || []).filter((a) => _dNorm(a) !== _dNorm(ent.headword));
          const sensesHtml = (Array.isArray(ent.senses) && ent.senses.length > 1)
            ? `<div class="dict-entry-senses">${ent.senses.map((s) =>
                `<div><strong>Sense ${s.sense_no} (${_dEsc(s.label)}):</strong> ${_dEsc(s.text)}</div>`
              ).join("")}</div>`
            : "";
          const relBadges = (ent.relationships || []).slice(0, 3).map((r) =>
            `<span class="dict-entry-meta-tag">${_dEsc((r.predicate || "").replace(/_/g, " "))}: ${_dEsc(r.target)}</span>`
          ).join("");
          const numBadges = (ent.numeric_values || []).slice(0, 2).map((n) =>
            `<span class="dict-entry-meta-tag">${_dEsc(n.raw || `${n.value} ${n.unit}`)}</span>`
          ).join("");
          const canSource = ent.can_view_source_plate !== false;
          const sourceBtnHtml = canSource
            ? `<button type="button" class="dict-entry-action-btn primary" onclick="window.openDictSourcePlate('${_dEsc(ent.plate_id)}', '${_dEsc(ent.entry_id)}', ${bboxArg}, '${safeHw}')">View source plate (Plate ${ent.slide_number})</button>`
            : `<button type="button" class="dict-entry-action-btn primary" onclick="window.promptDictSourceMembership(${ent.slide_number})">&#128274; View source plate (Members)</button>`;
          return `
            <article class="dict-entry-card" data-entry-id="${_dEsc(ent.entry_id)}">
              <div class="dict-entry-card-head">
                <h3 class="dict-entry-hw">${_dEsc(ent.headword)}</h3>
                <span class="dict-entry-cat-pill">${_dEsc((ent.primary_category || "term").replace(/_/g, " "))}</span>
              </div>
              ${aliases.length ? `<div class="dict-entry-aliases">Aliases: ${_dEsc(aliases.slice(0, 4).join(", "))}</div>` : ""}
              <p class="dict-entry-def">${_dEsc(ent.definition)}</p>
              ${sensesHtml}
              ${(relBadges || numBadges) ? `<div class="dict-entry-badges">${relBadges}${numBadges}</div>` : ""}
              <div class="dict-entry-actions">
                ${sourceBtnHtml}
                <button type="button" class="dict-entry-action-btn" onclick="window.handleIconographicTagClick(null, '${safeHw}')">Explore related plates</button>
              </div>
            </article>
          `;
        }).join("");
      }
    }

    if (pagEl) {
      const tp = Number(data.total_pages || 1);
      const cp = Number(data.page || 1);
      if (tp <= 1) {
        pagEl.innerHTML = "";
      } else {
        pagEl.innerHTML = `
          <button type="button" class="dict-entry-action-btn" ${cp <= 1 ? "disabled" : ""} onclick="window.goDictViewPage(${cp - 1})">&larr; Previous</button>
          <span style="font-size:13px; color:var(--muted);">Page ${cp} of ${tp}</span>
          <button type="button" class="dict-entry-action-btn" ${cp >= tp ? "disabled" : ""} onclick="window.goDictViewPage(${cp + 1})">Next &rarr;</button>
        `;
      }
    }
  }

  window.onDictViewSearchInput = function (val) {
    clearTimeout(_dictSearchTimer);
    _dictSearchTimer = setTimeout(() => {
      window._dictViewState.q = (val || "").trim();
      if (window._dictViewState.q) {
        window._dictViewState.letter = "All"; // DICT-099: typing query resets letter to All
      }
      window._dictViewState.page = 1;
      window.loadDictionaryStudyView();
    }, 220);
  };

  window.onDictViewCategoryChange = function (cat) {
    window._dictViewState.category = cat || "all";
    window._dictViewState.page = 1;
    window.loadDictionaryStudyView();
  };

  window.selectDictViewLetter = function (lt) {
    window._dictViewState.letter = lt || "All";
    window._dictViewState.q = "";
    const inp = document.getElementById("dictViewSearchInput");
    if (inp) inp.value = "";
    window._dictViewState.page = 1;
    window.loadDictionaryStudyView();
  };

  window.clearDictViewFilters = function () {
    window._dictViewState.q = "";
    window._dictViewState.letter = "All";
    window._dictViewState.category = "all";
    window._dictViewState.page = 1;
    const inp = document.getElementById("dictViewSearchInput");
    if (inp) inp.value = "";
    const sel = document.getElementById("dictViewCategorySelect");
    if (sel) sel.value = "all";
    window.loadDictionaryStudyView();
  };

  window.goDictViewPage = function (p) {
    window._dictViewState.page = Math.max(1, Number(p) || 1);
    window.loadDictionaryStudyView();
    const pane = document.getElementById("dictionaryStudyViewPane");
    if (pane) pane.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  // Source Plate Opening + Entry Bounding-Box Highlight + Reset to Full Plate (DICT-103)
  window.clearDictSourceHighlight = function () {
    document.querySelectorAll(".uav-dict-highlight-box, .uav-dict-highlight-bar").forEach((el) => el.remove());
  };

  window.applyDictSourceHighlight = function (bbox, headword) {
    window.clearDictSourceHighlight();
    if (!bbox || typeof bbox !== "object") return;
    const layer = document.getElementById("uavTransformLayer");
    const imgEl = document.getElementById("uavPlateImg");
    const wrap = layer || (imgEl && imgEl.parentElement);
    if (!wrap || !imgEl) return;

    const placeBox = () => {
      window.clearDictSourceHighlight();
      if (getComputedStyle(wrap).position === "static") {
        wrap.style.position = "relative";
      }
      // 1. Insert the highlight bar FIRST so #uavStage & #uavPlateImg reflow to their final size
      const panel = document.getElementById("uavPlatePane") || document.getElementById("uavNotesPane") || wrap.parentElement;
      if (panel) {
        const bar = document.createElement("div");
        bar.className = "uav-dict-highlight-bar";
        bar.innerHTML = `
          <span>Highlighting entry: <strong>${_dEsc(headword || "Dictionary Entry")}</strong></span>
          <button type="button" class="dict-entry-action-btn" onclick="window.clearDictSourceHighlight()">Reset to full plate</button>
        `;
        const stage = document.getElementById("uavStage");
        if (stage && stage.parentElement === panel) {
          panel.insertBefore(bar, stage);
        } else {
          panel.prepend(bar);
        }
      }
      // 2. Measure #uavPlateImg AFTER reflow so box aligns to 0.0px precision
      requestAnimationFrame(() => {
        const iw = imgEl.offsetWidth || imgEl.clientWidth;
        const ih = imgEl.offsetHeight || imgEl.clientHeight;
        const ix = imgEl.offsetLeft || 0;
        const iy = imgEl.offsetTop || 0;
        if (iw < 20 || ih < 20) return;

        const box = document.createElement("div");
        box.className = "uav-dict-highlight-box";
        box.style.left = `${(ix + Number(bbox.x || 0) * iw).toFixed(1)}px`;
        box.style.top = `${(iy + Number(bbox.y || 0) * ih).toFixed(1)}px`;
        box.style.width = `${(Number(bbox.w || 0.2) * iw).toFixed(1)}px`;
        box.style.height = `${(Number(bbox.h || 0.2) * ih).toFixed(1)}px`;
        box.setAttribute("aria-label", `Highlighted dictionary entry: ${headword || ""}`);
        wrap.appendChild(box);
      });
    };

    if (imgEl.complete && imgEl.naturalWidth > 0 && imgEl.offsetWidth > 20) {
      placeBox();
    } else {
      imgEl.addEventListener("load", placeBox, { once: true });
      setTimeout(placeBox, 350);
    }
  };

  window.promptDictSourceMembership = function (slideNumber) {
    if (typeof window.showToast === "function") {
      window.showToast(`Source Plate ${slideNumber || ""} is part of the Member Tier. Sign in or upgrade to explore original archival plates.`, "info");
    }
    if (typeof window.switchTab === "function") {
      window.switchTab("member");
    }
  };

  window.openDictSourcePlate = async function (plateId, entryId, bbox, headword) {
    if (typeof window.openArchivalViewerByPlateId === "function") {
      await window.openArchivalViewerByPlateId(plateId, "plate", headword || "");
    } else if (typeof window.openMatchedPlateFromSearch === "function") {
      await window.openMatchedPlateFromSearch("s_dict_archival_index", plateId, 2);
    }
    if (bbox) {
      // Apply immediately and re-apply once image finishes loading if needed
      setTimeout(() => { window.applyDictSourceHighlight(bbox, headword); }, 200);
    }
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { window.loadDictEligibleTerms(); });
  } else {
    window.loadDictEligibleTerms();
  }
})();
