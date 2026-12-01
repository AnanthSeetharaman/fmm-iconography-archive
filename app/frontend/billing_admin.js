/**
 * FMM Archives — Admin-Only Billing, Invoicing & Financial Management UI
 * 8 Sub-Tabs: Overview | Orders | Invoices | Payments | Refunds & Credit Notes | Settlements | Reports | Settings
 * Supplier GSTIN, SAC Code, and GST % are directly editable in Settings with live preview and audit trail.
 */
(function () {
  "use strict";

  const BILLING_TABS = [
    { id: "overview", label: "Overview" },
    { id: "orders", label: "Orders" },
    { id: "subscriptions", label: "Subscriptions" },
    { id: "invoices", label: "Invoices" },
    { id: "payments", label: "Payments" },
    { id: "refunds", label: "Refunds & Credit Notes" },
    { id: "settlements", label: "Settlements" },
    { id: "reports", label: "Reports" },
    { id: "settings", label: "Settings" },
  ];

  const MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
  ];

  function getCurrentIstMonthYear() {
    try {
      const parts = new Intl.DateTimeFormat("en-CA", {
        timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit"
      }).formatToParts(new Date());
      const y = Number(parts.find(p => p.type === "year")?.value || new Date().getFullYear());
      const m = Number(parts.find(p => p.type === "month")?.value || (new Date().getMonth() + 1));
      return { month: m, year: y };
    } catch (_) {
      const d = new Date();
      return { month: d.getMonth() + 1, year: d.getFullYear() };
    }
  }

  const _nowIst = getCurrentIstMonthYear();

  const bState = {
    activeSubTab: "overview",
    renderSeq: 0,
    abortCtrl: null,
    includeTest: false,
    fy: "",
    ovMonth: String(_nowIst.month), // "1".."12" or "all"
    ovYear: String(_nowIst.year),
    fromDate: "",
    toDate: "",
    ordersPage: 1,
    ordersQuery: "",
    ordersStatus: "all",
    ordersRegion: "ALL",
    invoicesType: "ALL",
    invoicesMonth: "all", // "all" or "1".."12"
    invoicesYear: String(_nowIst.year), // "all" or "2026"
    invoicesQuery: "",
    selectedDocIds: new Set(),
    settingsData: null,
  };

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function fmtInr(paise) {
    const val = (Number(paise || 0) / 100);
    return "₹" + val.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function fmtDate(s) {
    if (!s) return "—";
    return String(s).replace("T", " ").slice(0, 16);
  }

  function fmtDateIstParts(s) {
    if (!s) return { date: "—", time: "" };
    try {
      const raw = String(s).trim();
      const iso = raw.includes("T") ? raw : raw.replace(" ", "T");
      const dt = new Date(/(Z|[+-]\d\d:?\d\d)$/.test(iso) ? iso : iso + "Z");
      if (isNaN(dt.getTime())) return { date: raw.slice(0, 10), time: raw.slice(11, 16) };
      const dateStr = new Intl.DateTimeFormat("en-IN", {
        timeZone: "Asia/Kolkata", day: "2-digit", month: "short", year: "numeric"
      }).format(dt);
      const timeStr = new Intl.DateTimeFormat("en-IN", {
        timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: true
      }).format(dt) + " IST";
      return { date: dateStr, time: timeStr };
    } catch (_) {
      return { date: String(s).slice(0, 10), time: "" };
    }
  }

  async function bFetch(url, opts) {
    const o = Object.assign({ credentials: "same-origin" }, opts || {});
    if (!o.signal && bState.abortCtrl && (!o.method || o.method.toUpperCase() === "GET")) {
      o.signal = bState.abortCtrl.signal;
    }
    const res = await fetch(url, o);
    if (!res.ok) {
      let msg = `HTTP ${res.status}`;
      try {
        const j = await res.json();
        if (j && j.detail) msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
      } catch (_) {}
      throw new Error(msg);
    }
    const ct = (res.headers.get("content-type") || "").toLowerCase();
    if (ct.includes("application/json")) return res.json();
    return res;
  }

  function toast(msg, isErr) {
    const box = document.getElementById("billingAdminToast");
    if (!box) return;
    box.textContent = msg;
    box.className = "billing-toast " + (isErr ? "is-error" : "is-ok");
    box.style.display = "block";
    clearTimeout(box._t);
    box._t = setTimeout(() => { box.style.display = "none"; }, 5000);
  }

  function renderShell() {
    const root = document.getElementById("cfgPaneBilling");
    if (!root || root.dataset.initialized === "1") return;
    root.dataset.initialized = "1";
    root.innerHTML = `
      <div class="billing-hub-wrap">
        <div class="billing-hub-header">
          <div>
            <div class="billing-kicker">Admin-Only Financial Operations</div>
            <h2 class="billing-title">Billing, Invoicing &amp; Financial Management</h2>
          </div>
          <div class="billing-global-controls">
            <label class="billing-toggle-pill" title="Include synthetic/QA test orders in registers and totals">
              <input type="checkbox" id="billingIncludeTestChk" />
              <span>Include Test Orders</span>
            </label>
            <button type="button" class="btn-secondary billing-btn-sm" id="billingRefreshBtn">Refresh</button>
          </div>
        </div>

        <div id="billingAdminToast" class="billing-toast" style="display:none;" role="status" aria-live="polite"></div>

        <nav class="billing-subtabs" role="tablist" aria-label="Billing & Invoicing sections">
          ${BILLING_TABS.map(t => `
            <button type="button" class="billing-subtab-btn ${t.id === bState.activeSubTab ? "active" : ""}"
              role="tab" aria-selected="${t.id === bState.activeSubTab ? "true" : "false"}"
              data-billing-tab="${t.id}">${esc(t.label)}</button>
          `).join("")}
        </nav>

        <div id="billingSubTabContent" class="billing-subtab-content">
          <div class="billing-loading">Loading Billing &amp; Invoicing workspace…</div>
        </div>
      </div>

      <div id="billingOrderDetailModal" class="billing-modal-backdrop" style="display:none;" role="dialog" aria-modal="true" aria-label="Order Details">
        <div class="billing-modal-card">
          <div class="billing-modal-head">
            <h3 id="billingOrderModalTitle">Order Details</h3>
            <button type="button" class="btn-secondary billing-btn-sm" id="billingOrderModalClose">Close</button>
          </div>
          <div id="billingOrderModalBody" class="billing-modal-body"></div>
        </div>
      </div>

      <div id="billingPdfPreviewModal" class="billing-modal-backdrop" style="display:none;" role="dialog" aria-modal="true" aria-label="Invoice PDF Preview">
        <div class="billing-modal-card billing-pdf-modal-card">
          <div class="billing-modal-head">
            <h3 id="billingPdfModalTitle">Invoice Preview</h3>
            <div style="display:flex; gap:8px; align-items:center;">
              <a class="btn-primary billing-btn-sm" id="billingPdfModalDownload" href="#" download>Download PDF</a>
              <button type="button" class="btn-secondary billing-btn-sm" id="billingPdfModalClose">Close</button>
            </div>
          </div>
          <div class="billing-pdf-frame-wrap">
            <iframe id="billingPdfModalFrame" title="Invoice PDF Preview" class="billing-pdf-frame" src="about:blank"></iframe>
          </div>
        </div>
      </div>
    `;

    root.querySelectorAll(".billing-subtab-btn").forEach(btn => {
      btn.addEventListener("click", () => switchBillingSubTab(btn.dataset.billingTab));
    });
    const chk = document.getElementById("billingIncludeTestChk");
    if (chk) {
      chk.checked = bState.includeTest;
      chk.addEventListener("change", () => {
        bState.includeTest = chk.checked;
        loadActiveSubTab();
      });
    }
    const refBtn = document.getElementById("billingRefreshBtn");
    if (refBtn) refBtn.addEventListener("click", () => loadActiveSubTab());

    const modalClose = document.getElementById("billingOrderModalClose");
    const modalBg = document.getElementById("billingOrderDetailModal");
    if (modalClose && modalBg) {
      modalClose.addEventListener("click", () => { modalBg.style.display = "none"; });
      modalBg.addEventListener("click", (e) => { if (e.target === modalBg) modalBg.style.display = "none"; });
    }

    const pdfClose = document.getElementById("billingPdfModalClose");
    const pdfBg = document.getElementById("billingPdfPreviewModal");
    const closePdfModal = () => {
      if (pdfBg) pdfBg.style.display = "none";
      const fr = document.getElementById("billingPdfModalFrame");
      if (fr) fr.src = "about:blank";
    };
    if (pdfClose && pdfBg) {
      pdfClose.addEventListener("click", closePdfModal);
      pdfBg.addEventListener("click", (e) => { if (e.target === pdfBg) closePdfModal(); });
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && pdfBg.style.display === "flex") closePdfModal();
      });
    }
  }

  function openInvoicePdfPreview(docId, docNumber) {
    const bg = document.getElementById("billingPdfPreviewModal");
    const title = document.getElementById("billingPdfModalTitle");
    const dl = document.getElementById("billingPdfModalDownload");
    const frame = document.getElementById("billingPdfModalFrame");
    if (!bg || !frame) return;
    if (title) title.textContent = docNumber ? `Invoice Preview — ${docNumber}` : "Invoice PDF Preview";
    if (dl) dl.href = `/api/admin/billing/documents/${encodeURIComponent(docId)}/pdf`;
    frame.src = `/api/admin/billing/documents/${encodeURIComponent(docId)}/pdf?inline=1`;
    bg.style.display = "flex";
  }

  function switchBillingSubTab(tabId) {
    bState.activeSubTab = tabId;
    document.querySelectorAll(".billing-subtab-btn").forEach(b => {
      const act = b.dataset.billingTab === tabId;
      b.classList.toggle("active", act);
      b.setAttribute("aria-selected", String(act));
    });
    loadActiveSubTab();
  }

  async function loadActiveSubTab() {
    const container = document.getElementById("billingSubTabContent");
    if (!container) return;
    if (bState.abortCtrl) {
      try { bState.abortCtrl.abort(); } catch (_) {}
    }
    bState.abortCtrl = new AbortController();
    const seq = ++bState.renderSeq;
    const tab = bState.activeSubTab;
    container.innerHTML = `<div class="billing-loading">Loading ${esc(tab)}…</div>`;
    try {
      if (tab === "overview") await renderOverview(container);
      else if (tab === "orders") await renderOrders(container);
      else if (tab === "subscriptions") await renderSubscriptions(container);
      else if (tab === "invoices") await renderInvoices(container);
      else if (tab === "payments") await renderPayments(container);
      else if (tab === "refunds") await renderRefunds(container);
      else if (tab === "settlements") await renderSettlements(container);
      else if (tab === "reports") await renderReports(container);
      else if (tab === "settings") await renderSettings(container);
    } catch (err) {
      if (err && err.name === "AbortError") return;
      if (seq !== bState.renderSeq) return;
      container.innerHTML = `<div class="billing-error-box">Unable to load ${esc(tab)}: ${esc(err.message)}</div>`;
    }
  }

  // =========================================================================
  // 1. OVERVIEW (Month/Year selector + Conditional Exceptions + Full-Width Recent Orders w/ Date)
  // =========================================================================
  async function renderOverview(el) {
    const qs = new URLSearchParams();
    if (bState.includeTest) qs.set("include_test", "true");
    if (bState.ovYear && bState.ovYear !== "all") {
      qs.set("year", bState.ovYear);
      if (bState.ovMonth && bState.ovMonth !== "all") {
        qs.set("month", bState.ovMonth);
      }
    } else if (bState.fy) {
      qs.set("fy", bState.fy);
    }
    const data = await bFetch(`/api/admin/billing/overview?${qs.toString()}`);
    const m = data.metrics || {};
    const gw = data.gateway_health || {};
    const exList = data.open_exceptions || [];
    const recent = data.recent_orders || [];
    const curY = _nowIst.year;
    const years = [curY, curY - 1, curY - 2];
    const periodLabel = (bState.ovYear && bState.ovYear !== "all")
      ? (bState.ovMonth && bState.ovMonth !== "all"
          ? `${MONTH_NAMES[Number(bState.ovMonth) - 1]} ${bState.ovYear}`
          : `Full Year ${bState.ovYear}`)
      : `FY ${data.financial_year || ""}`;

    el.innerHTML = `
      <div class="billing-status-strip">
        <div class="billing-health-pill ${gw.mode === "live" ? "is-live" : "is-warn"}">
          <strong>Razorpay:</strong> ${esc((gw.mode || "unconfigured").toUpperCase())}
          ${gw.key_prefix ? `(${esc(gw.key_prefix)})` : ""}
          &middot; Webhook: <strong>${gw.webhook_configured ? "Configured" : "Missing"}</strong>
          ${exList.length === 0 ? `&middot; <span class="billing-badge is-paid" style="margin-left:4px;">Exceptions: 0 open</span>` : `&middot; <span class="billing-badge is-high" style="margin-left:4px;">${exList.length} Exception${exList.length > 1 ? "s" : ""}</span>`}
        </div>
        <div class="billing-health-actions">
          <select id="billingOvMonthSel" class="billing-select" aria-label="Overview Month">
            <option value="all" ${bState.ovMonth === "all" ? "selected" : ""}>All Months (Full Year)</option>
            ${MONTH_NAMES.map((mn, idx) => `<option value="${idx + 1}" ${String(bState.ovMonth) === String(idx + 1) ? "selected" : ""}>${mn}</option>`).join("")}
          </select>
          <select id="billingOvYearSel" class="billing-select" aria-label="Overview Year">
            ${years.map(y => `<option value="${y}" ${String(bState.ovYear) === String(y) ? "selected" : ""}>${y}</option>`).join("")}
          </select>
          <button type="button" class="btn-secondary billing-btn-sm" id="billingInitBtn">Run One-Time Initialisation</button>
          <button type="button" class="btn-primary billing-btn-sm" id="billingGoSettingsBtn">Edit GSTIN / SAC / GST %</button>
        </div>
      </div>

      <div class="billing-kpi-grid">
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">Gross Collections · ${esc(periodLabel)}</div>
          <div class="billing-kpi-val">${fmtInr(m.gross_collections_paise)}</div>
          <div class="billing-kpi-sub">${Number(m.paid_orders_count || 0)} paid orders</div>
        </div>
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">Net Revenue (Taxable)</div>
          <div class="billing-kpi-val">${fmtInr(m.net_revenue_paise)}</div>
          <div class="billing-kpi-sub">Excl. GST &amp; refunds</div>
        </div>
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">GST Liability</div>
          <div class="billing-kpi-val">${fmtInr(m.gst_liability_paise)}</div>
          <div class="billing-kpi-sub">Net of credit notes</div>
        </div>
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">Refunds &amp; Credit Notes</div>
          <div class="billing-kpi-val">${fmtInr(m.refunds_total_paise)}</div>
          <div class="billing-kpi-sub">${Number(m.refunds_count || 0)} processed</div>
        </div>
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">Pending / Failed Orders</div>
          <div class="billing-kpi-val">${Number(m.pending_or_failed_count || 0)}</div>
          <div class="billing-kpi-sub">Requires attention if stuck</div>
        </div>
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">Pending Settlement</div>
          <div class="billing-kpi-val">${fmtInr(m.pending_settlement_paise)}</div>
          <div class="billing-kpi-sub">Unreconciled bank credits</div>
        </div>
      </div>

      ${exList.length > 0 ? `
        <div class="billing-panel" style="margin-bottom:16px; border-color:#dc2626;">
          <div class="billing-panel-head">
            <h3>Requires Attention — Open Exceptions (${exList.length})</h3>
          </div>
          <div class="billing-ex-list">
            ${exList.map(ex => `
              <div class="billing-ex-item">
                <div>
                  <span class="billing-badge is-${esc(ex.severity || "medium")}">${esc(ex.exception_type)}</span>
                  <strong>${esc(ex.summary)}</strong>
                  <div class="billing-muted">Order: ${esc(ex.order_id || "—")} &middot; ${fmtDate(ex.created_at_utc)}</div>
                </div>
                <button type="button" class="btn-secondary billing-btn-sm billing-resolve-ex-btn" data-ex-id="${esc(ex.id)}">Resolve</button>
              </div>
            `).join("")}
          </div>
        </div>
      ` : ""}

      <div class="billing-panel">
        <div class="billing-panel-head">
          <h3>Recent Orders · ${esc(periodLabel)}</h3>
          <button type="button" class="btn-secondary billing-btn-sm" id="billingViewAllOrdersBtn">All Orders →</button>
        </div>
        ${recent.length === 0 ? `<div class="billing-empty">No orders recorded for ${esc(periodLabel)}.</div>` : `
          <div class="billing-table-wrap">
            <table class="billing-table">
              <thead>
                <tr><th>Order / Invoice</th><th>Date (IST)</th><th>Customer</th><th>Plan</th><th>Total</th><th>Status</th></tr>
              </thead>
              <tbody>
                ${recent.map(r => {
                  const dtParts = fmtDateIstParts(r.created_at_utc);
                  return `
                    <tr>
                      <td>
                        <button type="button" class="billing-link-btn billing-open-order" data-order-id="${esc(r.order_id)}">${esc(r.order_id)}</button>
                        <div class="billing-muted">${esc(r.invoice_number || "—")}</div>
                      </td>
                      <td style="white-space:nowrap;">
                        <div>${esc(dtParts.date)}</div>
                        <div class="billing-muted">${esc(dtParts.time)}</div>
                      </td>
                      <td>
                        <div>${esc(r.billing_name || "—")}</div>
                        <div class="billing-muted">${esc(r.email || "")}</div>
                      </td>
                      <td>${esc(r.tier || "—")} <span class="billing-muted">(${esc(r.billing_cycle || "")})</span></td>
                      <td><strong>${fmtInr(r.total_paise)}</strong></td>
                      <td><span class="billing-badge is-${esc(r.status)}">${esc(r.status)}</span></td>
                    </tr>
                  `;
                }).join("")}
              </tbody>
            </table>
          </div>
        `}
      </div>
    `;

    document.getElementById("billingOvMonthSel")?.addEventListener("change", (e) => {
      bState.ovMonth = e.target.value;
      loadActiveSubTab();
    });
    document.getElementById("billingOvYearSel")?.addEventListener("change", (e) => {
      bState.ovYear = e.target.value;
      loadActiveSubTab();
    });
    document.getElementById("billingGoSettingsBtn")?.addEventListener("click", () => switchBillingSubTab("settings"));
    document.getElementById("billingViewAllOrdersBtn")?.addEventListener("click", () => switchBillingSubTab("orders"));
    document.getElementById("billingInitBtn")?.addEventListener("click", async () => {
      try {
        const rep = await bFetch("/api/admin/billing/initialise", { method: "POST" });
        toast(`Initialisation complete: ${rep.live_orders_count || 0} live orders verified, next invoice ${rep.next_invoice_number || ""}.`);
        loadActiveSubTab();
      } catch (e) { toast(e.message, true); }
    });
    el.querySelectorAll(".billing-resolve-ex-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        const note = window.prompt("Enter resolution note for audit trail:", "Reviewed and resolved by Admin");
        if (!note) return;
        try {
          await bFetch(`/api/admin/billing/exceptions/${encodeURIComponent(btn.dataset.exId)}/resolve`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ resolution_note: note, status: "resolved" }),
          });
          toast("Exception marked resolved.");
          loadActiveSubTab();
        } catch (e) { toast(e.message, true); }
      });
    });
    el.querySelectorAll(".billing-open-order").forEach(btn => {
      btn.addEventListener("click", () => openOrderDetail(btn.dataset.orderId));
    });
  }

  // =========================================================================
  // 2. ORDERS
  // =========================================================================
  async function renderOrders(el) {
    const qs = new URLSearchParams({
      page: String(bState.ordersPage),
      page_size: "25",
    });
    if (bState.includeTest) qs.set("include_test", "true");
    if (bState.ordersQuery) qs.set("q", bState.ordersQuery);
    if (bState.ordersStatus && bState.ordersStatus !== "all") qs.set("status", bState.ordersStatus);
    if (bState.ordersRegion && bState.ordersRegion !== "ALL") qs.set("region", bState.ordersRegion);

    const data = await bFetch(`/api/admin/billing/orders?${qs.toString()}`);
    const items = data.items || [];

    el.innerHTML = `
      <div class="billing-filter-bar">
        <input type="text" id="billingOrderSearch" class="billing-input" placeholder="Search order ID, invoice, email, GSTIN…" value="${esc(bState.ordersQuery)}" />
        <select id="billingOrderStatusSel" class="billing-select">
          <option value="all" ${bState.ordersStatus === "all" ? "selected" : ""}>All Statuses</option>
          <option value="paid" ${bState.ordersStatus === "paid" ? "selected" : ""}>Paid</option>
          <option value="created" ${bState.ordersStatus === "created" ? "selected" : ""}>Created / Pending</option>
          <option value="failed" ${bState.ordersStatus === "failed" ? "selected" : ""}>Failed</option>
          <option value="refunded" ${bState.ordersStatus === "refunded" ? "selected" : ""}>Refunded</option>
        </select>
        <select id="billingOrderRegionSel" class="billing-select">
          <option value="ALL" ${bState.ordersRegion === "ALL" ? "selected" : ""}>All Regions</option>
          <option value="IN" ${bState.ordersRegion === "IN" ? "selected" : ""}>India (Domestic)</option>
          <option value="INTL" ${bState.ordersRegion === "INTL" ? "selected" : ""}>International (Export)</option>
        </select>
        <button type="button" class="btn-primary billing-btn-sm" id="billingOrderFilterBtn">Apply</button>
        <a class="btn-secondary billing-btn-sm" href="/api/admin/billing/orders/export?${qs.toString()}" download>Export CSV (${data.total || 0})</a>
      </div>

      <div class="billing-table-wrap">
        <table class="billing-table">
          <thead>
            <tr>
              <th>Order ID / Date</th>
              <th>Customer</th>
              <th>Plan</th>
              <th>Taxable</th>
              <th>GST</th>
              <th>Total</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${items.length === 0 ? `<tr><td colspan="8" class="billing-empty">No matching orders found.</td></tr>` : items.map(o => `
              <tr>
                <td>
                  <button type="button" class="billing-link-btn billing-open-order" data-order-id="${esc(o.order_id)}">${esc(o.order_id)}</button>
                  <div class="billing-muted">${fmtDate(o.created_at_utc)}</div>
                </td>
                <td>
                  <div>${esc(o.billing_name || "—")}</div>
                  <div class="billing-muted">${esc(o.email || "")} ${o.customer_gstin ? `· ${esc(o.customer_gstin)}` : ""}</div>
                </td>
                <td>${esc(o.tier)} <span class="billing-muted">(${esc(o.billing_cycle)})</span></td>
                <td>${fmtInr(o.base_paise)}</td>
                <td>${fmtInr(o.gst_paise)} <div class="billing-muted">${esc(o.tax_type || "")}</div></td>
                <td><strong>${fmtInr(o.total_paise)}</strong></td>
                <td><span class="billing-badge is-${esc(o.status)}">${esc(o.status)}</span></td>
                <td>
                  <button type="button" class="btn-secondary billing-btn-xs billing-open-order" data-order-id="${esc(o.order_id)}">Inspect</button>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>

      <div class="billing-pager">
        <span>Showing page ${data.page} of ${data.total_pages} (${data.total} orders)</span>
        <div>
          <button type="button" class="btn-secondary billing-btn-xs" id="billingOrdPrev" ${data.page <= 1 ? "disabled" : ""}>Prev</button>
          <button type="button" class="btn-secondary billing-btn-xs" id="billingOrdNext" ${data.page >= data.total_pages ? "disabled" : ""}>Next</button>
        </div>
      </div>
    `;

    const applyFilters = () => {
      bState.ordersQuery = document.getElementById("billingOrderSearch")?.value.trim() || "";
      bState.ordersStatus = document.getElementById("billingOrderStatusSel")?.value || "all";
      bState.ordersRegion = document.getElementById("billingOrderRegionSel")?.value || "ALL";
      bState.ordersPage = 1;
      loadActiveSubTab();
    };
    document.getElementById("billingOrderFilterBtn")?.addEventListener("click", applyFilters);
    document.getElementById("billingOrderSearch")?.addEventListener("keydown", (e) => { if (e.key === "Enter") applyFilters(); });
    document.getElementById("billingOrdPrev")?.addEventListener("click", () => { bState.ordersPage = Math.max(1, bState.ordersPage - 1); loadActiveSubTab(); });
    document.getElementById("billingOrdNext")?.addEventListener("click", () => { bState.ordersPage += 1; loadActiveSubTab(); });
    el.querySelectorAll(".billing-open-order").forEach(btn => {
      btn.addEventListener("click", () => openOrderDetail(btn.dataset.orderId));
    });
  }

  async function openOrderDetail(orderId) {
    const modal = document.getElementById("billingOrderDetailModal");
    const body = document.getElementById("billingOrderModalBody");
    const title = document.getElementById("billingOrderModalTitle");
    if (!modal || !body) return;
    title.textContent = `Order ${orderId}`;
    body.innerHTML = `<div class="billing-loading">Loading order details…</div>`;
    modal.style.display = "flex";
    try {
      const d = await bFetch(`/api/admin/billing/orders/${encodeURIComponent(orderId)}`);
      const o = d.order;
      const refBal = d.refundable || {};
      body.innerHTML = `
        <div class="billing-detail-grid">
          <div><strong>Status:</strong> <span class="billing-badge is-${esc(o.status)}">${esc(o.status)}</span></div>
          <div><strong>Invoice No:</strong> ${esc(o.invoice_number || "Not issued")}</div>
          <div><strong>Customer:</strong> ${esc(o.billing_name || "—")} (${esc(o.email || "—")})</div>
          <div><strong>Place of Supply:</strong> ${esc(o.billing_state || "—")}, ${esc(o.billing_country || "—")}</div>
          <div><strong>Customer GSTIN:</strong> ${esc(o.customer_gstin || "B2C / None")}</div>
          <div><strong>SAC / Tax:</strong> ${esc(o.sac_code || "998439")} · ${esc(o.tax_treatment || o.tax_type || "")}</div>
          <div><strong>Base / CGST / SGST / IGST:</strong> ${fmtInr(o.base_paise)} / ${fmtInr(o.cgst_paise)} / ${fmtInr(o.sgst_paise)} / ${fmtInr(o.igst_paise)}</div>
          <div><strong>Total Paid / Refundable:</strong> <strong>${fmtInr(o.total_paise)}</strong> / ${fmtInr(refBal.refundable_paise || 0)}</div>
          <div><strong>Razorpay Payment ID:</strong> ${esc(o.razorpay_payment_id || "—")}</div>
          <div><strong>Validation:</strong> ${esc(o.validation_status || "verified")} ${o.review_reason ? `(${esc(o.review_reason)})` : ""}</div>
        </div>
        <div class="billing-detail-actions">
          <button type="button" class="btn-primary billing-btn-sm" id="billingVerifyRzpBtn">Verify with Razorpay &amp; Ensure Invoice</button>
          ${o.primary_doc_id ? `<a class="btn-secondary billing-btn-sm" href="/api/admin/billing/documents/${encodeURIComponent(o.primary_doc_id)}/pdf" target="_blank" rel="noopener">Download Invoice PDF</a>` : ""}
        </div>
        <h4 style="margin:14px 0 6px;">Linked Documents (${(o.documents || []).length})</h4>
        ${(o.documents || []).length === 0 ? `<div class="billing-muted">No immutable billing documents yet.</div>` : `
          <ul class="billing-simple-list">
            ${o.documents.map(doc => `
              <li><strong>${esc(doc.document_number)}</strong> (${esc(doc.doc_type)}) — PDF: ${esc(doc.pdf_status)} · Email: ${esc(doc.email_status)}
                <a class="billing-link-btn" href="/api/admin/billing/documents/${encodeURIComponent(doc.id)}/pdf" target="_blank" rel="noopener">[PDF]</a>
              </li>
            `).join("")}
          </ul>
        `}
        <h4 style="margin:14px 0 6px;">Refunds (${(d.refunds || []).length})</h4>
        ${(d.refunds || []).length === 0 ? `<div class="billing-muted">No refunds issued for this order.</div>` : `
          <ul class="billing-simple-list">
            ${d.refunds.map(r => `<li>${esc(r.refund_type)} — <strong>${fmtInr(r.refund_amount_paise)}</strong> (${esc(r.status)}) ${r.credit_note_number ? `· CN: ${esc(r.credit_note_number)}` : ""} — ${esc(r.reason)}</li>`).join("")}
          </ul>
        `}
      `;
      document.getElementById("billingVerifyRzpBtn")?.addEventListener("click", async () => {
        try {
          const res = await bFetch(`/api/admin/billing/orders/${encodeURIComponent(orderId)}/verify-razorpay`, { method: "POST" });
          toast(`Verified: status=${res.local_status}${res.document ? `, invoice=${res.document.document_number}` : ""}`);
          openOrderDetail(orderId);
        } catch (e) { toast(e.message, true); }
      });
    } catch (e) {
      body.innerHTML = `<div class="billing-error-box">${esc(e.message)}</div>`;
    }
  }

  // =========================================================================
  // 2B. SUBSCRIPTIONS & RECURRING PAYMENTS (ADMIN ONLY — MRR/ARR, SYNC, CANCEL, SETTINGS)
  // =========================================================================
  async function renderSubscriptions(el) {
    const [subData, cfgData] = await Promise.all([
      bFetch("/api/admin/subscriptions?page=1&page_size=50"),
      bFetch("/api/admin/subscription-settings"),
    ]);
    const m = subData.metrics || {};
    const items = subData.items || [];
    const scfg = cfgData.settings || {};
    const activePlans = cfgData.active_plans || [];

    el.innerHTML = `
      <div class="billing-status-strip">
        <div class="billing-health-pill">
          <strong>Domestic AutoPay:</strong> <span class="billing-badge ${scfg.domestic_autopay_enabled ? "is-paid" : "is-failed"}">${scfg.domestic_autopay_enabled ? "ON" : "OFF"}</span>
          &middot; <strong>International Recurring:</strong> <span class="billing-badge">OFF (Locked v1.0)</span>
          &middot; <strong>Env:</strong> ${esc((cfgData.environment || "test").toUpperCase())}
        </div>
        <div class="billing-health-actions">
          <button type="button" class="btn-secondary billing-btn-sm" id="subProvisionPlansBtn">Provision / Validate 4 Plans</button>
          <button type="button" class="btn-secondary billing-btn-sm" id="subReconcileAllBtn">Reconcile Pending</button>
          <a class="btn-secondary billing-btn-sm" href="/api/admin/subscriptions/export" download>Export CSV (${subData.total || 0})</a>
        </div>
      </div>

      <div class="billing-kpi-grid">
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">Active Mandates</div>
          <div class="billing-kpi-val">${Number(m.active_mandates || 0)}</div>
          <div class="billing-kpi-sub">Paid active memberships: ${Number(m.paid_active_memberships || 0)}</div>
        </div>
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">Pending / Halted</div>
          <div class="billing-kpi-val">${Number(m.pending || 0)} / ${Number(m.halted || 0)}</div>
          <div class="billing-kpi-sub">Cancel pending: ${Number(m.cancellation_pending || 0)}</div>
        </div>
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">Renewals Due (7d)</div>
          <div class="billing-kpi-val">${Number(m.due_in_7_days || 0)}</div>
          <div class="billing-kpi-sub">Scheduled in next 7 days</div>
        </div>
        <div class="billing-kpi-card">
          <div class="billing-kpi-label">MRR (excl. GST)</div>
          <div class="billing-kpi-val">${fmtInr(m.mrr_excl_gst_paise)}</div>
          <div class="billing-kpi-sub">ARR Run Rate: ${fmtInr(m.arr_excl_gst_paise)}</div>
        </div>
      </div>
      <div class="billing-muted" style="margin:-8px 0 14px;">${esc(m.mrr_basis || "")}</div>

      <div class="billing-panel" style="margin-bottom:16px;">
        <div class="billing-panel-head"><h3>Subscriptions Register (${items.length})</h3></div>
        <div class="billing-table-wrap">
          <table class="billing-table">
            <thead>
              <tr><th>Subscription ID</th><th>Member</th><th>Plan</th><th>Amount</th><th>Cycles</th><th>Paid Through / Next</th><th>Status</th><th>Actions</th></tr>
            </thead>
            <tbody>
              ${items.length === 0 ? `<tr><td colspan="8" class="billing-empty">No recurring subscriptions recorded yet.</td></tr>` : items.map(s => `
                <tr>
                  <td><strong>${esc(s.subscription_id)}</strong><div class="billing-muted">${esc(s.provider_subscription_id)}</div></td>
                  <td>${esc(s.email || s.user_id)}</td>
                  <td>${esc(s.tier)} <span class="billing-muted">(${esc(s.billing_cycle)})</span></td>
                  <td><strong>${fmtInr(s.amount_paise)}</strong></td>
                  <td>${s.paid_count} / ${s.total_count}</td>
                  <td>${esc((s.current_period_end || "—").slice(0, 10))}<div class="billing-muted">Next: ${esc((s.next_charge_at || "—").slice(0, 10))}</div></td>
                  <td><span class="billing-badge is-${esc(s.status)}">${esc(s.status)}</span></td>
                  <td class="billing-actions-cell">
                    <button type="button" class="btn-secondary billing-btn-xs sub-sync-btn" data-sid="${esc(s.subscription_id)}">Sync</button>
                    ${["active", "authenticated", "pending"].includes(s.status) ? `<button type="button" class="btn-secondary billing-btn-xs sub-cancel-btn" data-sid="${esc(s.subscription_id)}">Cancel</button>` : ""}
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="billing-two-col">
        <div class="billing-panel">
          <div class="billing-panel-head"><h3>Recurring Payment Settings</h3></div>
          <form id="subSettingsForm" class="billing-form-grid">
            <label class="billing-check-row billing-field-wide">
              <input type="checkbox" id="subDomEnabledChk" ${scfg.domestic_autopay_enabled ? "checked" : ""} />
              <span>Enable Domestic INR AutoPay for New Checkouts (uncheck to roll back to manual-only)</span>
            </label>
            <label class="billing-field">
              <span>Monthly Authorised Term (cycles)</span>
              <input type="number" min="1" max="120" id="subMonthlyCountInp" class="billing-input" value="${Number(scfg.monthly_total_count || 12)}" />
            </label>
            <label class="billing-field">
              <span>Annual Authorised Term (cycles)</span>
              <input type="number" min="1" max="30" id="subAnnualCountInp" class="billing-input" value="${Number(scfg.annual_total_count || 5)}" />
            </label>
            <label class="billing-field billing-field-wide">
              <span>Audit Change Reason *</span>
              <input type="text" id="subCfgReasonInp" class="billing-input" placeholder="e.g. Updated domestic AutoPay term / feature flag" required />
            </label>
            <div class="billing-form-actions">
              <button type="submit" class="btn-primary billing-btn-sm">Save Recurring Settings</button>
            </div>
          </form>
        </div>

        <div class="billing-panel">
          <div class="billing-panel-head"><h3>Active Domestic Razorpay Plan Mappings (${activePlans.length}/4)</h3></div>
          <div class="billing-table-wrap">
            <table class="billing-table">
              <thead><tr><th>Tier / Cycle</th><th>Gross INR</th><th>Provider Plan ID</th><th>Ver / Env</th></tr></thead>
              <tbody>
                ${activePlans.length === 0 ? `<tr><td colspan="4" class="billing-empty">No plan mappings provisioned yet. Click "Provision / Validate 4 Plans".</td></tr>` : activePlans.map(p => `
                  <tr>
                    <td>${esc(p.tier)} · ${esc(p.billing_cycle)}</td>
                    <td><strong>${fmtInr(p.amount_paise)}</strong> <span class="billing-muted">(${p.gst_rate_pct}% GST)</span></td>
                    <td><code>${esc(p.provider_plan_id)}</code></td>
                    <td>v${p.version_number} · ${esc(p.environment)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;

    document.getElementById("subProvisionPlansBtn")?.addEventListener("click", async () => {
      try {
        const r = await bFetch("/api/admin/subscriptions/provision-plans", { method: "POST" });
        toast(`Provisioned/validated ${(r.plans || []).length} domestic Razorpay plans.`);
        loadActiveSubTab();
      } catch (e) { toast(e.message, true); }
    });
    document.getElementById("subReconcileAllBtn")?.addEventListener("click", async () => {
      try {
        const r = await bFetch("/api/admin/subscriptions/reconcile", { method: "POST" });
        toast(`Reconciled ${r.synced || 0} of ${r.checked || 0} pending subscriptions.`);
        loadActiveSubTab();
      } catch (e) { toast(e.message, true); }
    });
    el.querySelectorAll(".sub-sync-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        try {
          const r = await bFetch(`/api/admin/subscriptions/${encodeURIComponent(btn.dataset.sid)}/sync`, { method: "POST" });
          toast(`Sync status: ${r.status}${r.provider_status ? ` (${r.provider_status})` : ""}`);
          loadActiveSubTab();
        } catch (e) { toast(e.message, true); }
      });
    });
    el.querySelectorAll(".sub-cancel-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        const reason = window.prompt("Mandatory cancellation reason for audit trail:", "Admin cancelled AutoPay at member request");
        if (!reason) return;
        try {
          const r = await bFetch(`/api/admin/subscriptions/${encodeURIComponent(btn.dataset.sid)}/cancel`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ reason }),
          });
          toast(`Subscription ${btn.dataset.sid}: ${r.status}`);
          loadActiveSubTab();
        } catch (e) { toast(e.message, true); }
      });
    });
    document.getElementById("subSettingsForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await bFetch("/api/admin/subscription-settings", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            domestic_autopay_enabled: document.getElementById("subDomEnabledChk").checked,
            monthly_total_count: parseInt(document.getElementById("subMonthlyCountInp").value, 10) || 12,
            annual_total_count: parseInt(document.getElementById("subAnnualCountInp").value, 10) || 5,
            reason: document.getElementById("subCfgReasonInp").value.trim() || "Updated via Admin Hub",
          }),
        });
        toast("Recurring payment settings saved & audited.");
        loadActiveSubTab();
      } catch (err) { toast(err.message, true); }
    });
  }

  // =========================================================================
  // 3. INVOICES & CREDIT NOTES (Month/Year Filter + Multi-Select + Select All + Bulk PDF Download)
  // =========================================================================
  async function renderInvoices(el) {
    const qs = new URLSearchParams();
    if (bState.includeTest) qs.set("include_test", "true");
    if (bState.invoicesType && bState.invoicesType !== "ALL") qs.set("doc_type", bState.invoicesType);
    if (bState.invoicesYear && bState.invoicesYear !== "all") {
      qs.set("year", bState.invoicesYear);
      if (bState.invoicesMonth && bState.invoicesMonth !== "all") {
        qs.set("month", bState.invoicesMonth);
      }
    }
    if (bState.invoicesQuery) qs.set("q", bState.invoicesQuery);
    const data = await bFetch(`/api/admin/billing/invoices?${qs.toString()}`);
    const items = data.items || [];
    const availYears = Array.isArray(data.available_years) && data.available_years.length
      ? data.available_years
      : [_nowIst.year, _nowIst.year - 1];
    const visibleIds = new Set(items.map(d => d.id));
    // Prune any previously selected IDs not in current filtered view
    bState.selectedDocIds = new Set([...bState.selectedDocIds].filter(id => visibleIds.has(id)));

    const selCount = bState.selectedDocIds.size;
    const allChecked = items.length > 0 && selCount === items.length;

    el.innerHTML = `
      <div class="billing-filter-bar">
        <input type="text" id="billingInvSearch" class="billing-input" placeholder="Search document no, order ID, customer…" value="${esc(bState.invoicesQuery)}" />
        <select id="billingInvMonthSel" class="billing-select" aria-label="Invoice Month">
          <option value="all" ${bState.invoicesMonth === "all" ? "selected" : ""}>All Months</option>
          ${MONTH_NAMES.map((mn, idx) => `<option value="${idx + 1}" ${String(bState.invoicesMonth) === String(idx + 1) ? "selected" : ""}>${mn}</option>`).join("")}
        </select>
        <select id="billingInvYearSel" class="billing-select" aria-label="Invoice Year">
          <option value="all" ${bState.invoicesYear === "all" ? "selected" : ""}>All Years</option>
          ${availYears.map(y => `<option value="${y}" ${String(bState.invoicesYear) === String(y) ? "selected" : ""}>${y}</option>`).join("")}
        </select>
        <select id="billingInvTypeSel" class="billing-select" aria-label="Document Type">
          <option value="ALL" ${bState.invoicesType === "ALL" ? "selected" : ""}>All Document Types</option>
          <option value="TAX_INVOICE" ${bState.invoicesType === "TAX_INVOICE" ? "selected" : ""}>Tax Invoices</option>
          <option value="EXPORT_INVOICE" ${bState.invoicesType === "EXPORT_INVOICE" ? "selected" : ""}>Export Invoices</option>
          <option value="CREDIT_NOTE" ${bState.invoicesType === "CREDIT_NOTE" ? "selected" : ""}>Credit Notes</option>
        </select>
        <button type="button" class="btn-primary billing-btn-sm" id="billingInvFilterBtn">Apply</button>
      </div>

      <div class="billing-status-strip" style="margin-bottom:12px;">
        <div class="billing-health-pill" id="billingInvSelSummary">
          ${selCount > 0
            ? `<strong>${selCount}</strong> of ${items.length} invoice${items.length === 1 ? "" : "s"} selected`
            : `Showing <strong>${items.length}</strong> invoice${items.length === 1 ? "" : "s"} — tick checkboxes or Select All to download`}
        </div>
        <div class="billing-health-actions">
          <button type="button" class="btn-secondary billing-btn-xs" id="billingClearSelBtn" style="display:${selCount > 0 ? "inline-flex" : "none"};">Clear Selection</button>
          <button type="button" class="btn-primary billing-btn-sm" id="billingDownloadSelectedBtn" ${selCount === 0 ? "disabled" : ""}>
            Download Selected (${selCount})
          </button>
          <button type="button" class="btn-secondary billing-btn-sm" id="billingBulkZipBtn" ${items.length === 0 ? "disabled" : ""}>
            Download All for Period (${items.length})
          </button>
        </div>
      </div>

      <div class="billing-table-wrap">
        <table class="billing-table">
          <thead>
            <tr>
              <th style="width:36px;">
                <input type="checkbox" id="billingInvSelectAll" aria-label="Select all invoices" ${allChecked ? "checked" : ""} ${items.length === 0 ? "disabled" : ""} />
              </th>
              <th>Document No.</th>
              <th>Type / FY</th>
              <th>Issued (IST)</th>
              <th>Customer</th>
              <th>SAC / GST %</th>
              <th>Total</th>
              <th>PDF / Email</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${items.length === 0 ? `<tr><td colspan="9" class="billing-empty">No invoices or credit notes match the selected Month/Year and filters.</td></tr>` : items.map(doc => `
              <tr>
                <td>
                  <input type="checkbox" class="billing-inv-chk" data-doc-id="${esc(doc.id)}" aria-label="Select ${esc(doc.document_number)}" ${bState.selectedDocIds.has(doc.id) ? "checked" : ""} />
                </td>
                <td>
                  <button type="button" class="billing-link-btn billing-preview-pdf-btn" data-doc-id="${esc(doc.id)}" data-doc-num="${esc(doc.document_number)}" title="Click to view PDF in popup">${esc(doc.document_number)}</button>
                  <div class="billing-muted">${esc(doc.order_id)}</div>
                </td>
                <td><span class="billing-badge">${esc(doc.doc_type)}</span><div class="billing-muted">FY ${esc(doc.fy_code)}</div></td>
                <td style="white-space:nowrap;">${esc(doc.issued_at_ist || "—")}</td>
                <td>${esc(doc.customer_name || "—")}<div class="billing-muted">${esc(doc.customer_email || "")}</div></td>
                <td>${esc(doc.sac_code)} · ${esc(doc.gst_rate_pct)}%</td>
                <td><strong>${fmtInr(doc.total_paise)}</strong></td>
                <td>PDF: ${esc(doc.pdf_status)}<div class="billing-muted">Email: ${esc(doc.email_status)}</div></td>
                <td class="billing-actions-cell">
                  <a class="btn-secondary billing-btn-xs" href="/api/admin/billing/documents/${encodeURIComponent(doc.id)}/pdf" target="_blank" rel="noopener">PDF</a>
                  <button type="button" class="btn-secondary billing-btn-xs billing-regen-btn" data-doc-id="${esc(doc.id)}">Regen</button>
                  <button type="button" class="btn-secondary billing-btn-xs billing-resend-btn" data-doc-id="${esc(doc.id)}">Resend</button>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;

    const syncSelectionUi = () => {
      const n = bState.selectedDocIds.size;
      const sa = document.getElementById("billingInvSelectAll");
      if (sa) {
        sa.checked = items.length > 0 && n === items.length;
        sa.indeterminate = n > 0 && n < items.length;
      }
      const dlSelBtn = document.getElementById("billingDownloadSelectedBtn");
      if (dlSelBtn) {
        dlSelBtn.disabled = n === 0;
        dlSelBtn.textContent = `Download Selected (${n})`;
      }
      const clrBtn = document.getElementById("billingClearSelBtn");
      if (clrBtn) {
        clrBtn.style.display = n > 0 ? "inline-flex" : "none";
      }
      const sumEl = document.getElementById("billingInvSelSummary");
      if (sumEl) {
        sumEl.innerHTML = n > 0
          ? `<strong>${n}</strong> of ${items.length} invoice${items.length === 1 ? "" : "s"} selected`
          : `Showing <strong>${items.length}</strong> invoice${items.length === 1 ? "" : "s"} — tick checkboxes or Select All to download`;
      }
    };
    syncSelectionUi();

    const applyInvFilters = () => {
      bState.invoicesQuery = document.getElementById("billingInvSearch")?.value.trim() || "";
      bState.invoicesMonth = document.getElementById("billingInvMonthSel")?.value || "all";
      bState.invoicesYear = document.getElementById("billingInvYearSel")?.value || "all";
      bState.invoicesType = document.getElementById("billingInvTypeSel")?.value || "ALL";
      bState.selectedDocIds.clear();
      loadActiveSubTab();
    };
    document.getElementById("billingInvFilterBtn")?.addEventListener("click", applyInvFilters);
    document.getElementById("billingInvMonthSel")?.addEventListener("change", applyInvFilters);
    document.getElementById("billingInvYearSel")?.addEventListener("change", applyInvFilters);
    document.getElementById("billingInvTypeSel")?.addEventListener("change", applyInvFilters);
    document.getElementById("billingInvSearch")?.addEventListener("keydown", (e) => { if (e.key === "Enter") applyInvFilters(); });

    document.getElementById("billingInvSelectAll")?.addEventListener("change", (e) => {
      const checked = e.target.checked;
      el.querySelectorAll(".billing-inv-chk").forEach(cb => {
        cb.checked = checked;
        if (checked) bState.selectedDocIds.add(cb.dataset.docId);
        else bState.selectedDocIds.delete(cb.dataset.docId);
      });
      syncSelectionUi();
    });

    el.querySelectorAll(".billing-inv-chk").forEach(cb => {
      cb.addEventListener("change", () => {
        if (cb.checked) bState.selectedDocIds.add(cb.dataset.docId);
        else bState.selectedDocIds.delete(cb.dataset.docId);
        syncSelectionUi();
      });
    });

    document.getElementById("billingClearSelBtn")?.addEventListener("click", () => {
      bState.selectedDocIds.clear();
      el.querySelectorAll(".billing-inv-chk").forEach(cb => { cb.checked = false; });
      syncSelectionUi();
    });

    const triggerBulkZip = async (payload, label) => {
      try {
        const res = await bFetch("/api/admin/billing/invoices/bulk-zip", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const blob = await res.blob();
        const cd = res.headers.get("Content-Disposition") || "";
        const mFn = cd.match(/filename="([^"]+)"/);
        const dlName = (mFn && mFn[1]) ? mFn[1] : "fmm_invoices_bundle.zip";
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = dlName;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        toast(`${label} downloaded (${dlName}).`);
      } catch (e) { toast(e.message, true); }
    };

    document.getElementById("billingDownloadSelectedBtn")?.addEventListener("click", async () => {
      const ids = [...bState.selectedDocIds];
      if (!ids.length) return;
      if (ids.length === 1) {
        const a = document.createElement("a");
        a.href = `/api/admin/billing/documents/${encodeURIComponent(ids[0])}/pdf`;
        a.target = "_blank";
        a.rel = "noopener";
        document.body.appendChild(a);
        a.click();
        a.remove();
        toast("Downloading selected invoice PDF.");
        return;
      }
      const p = { doc_ids: ids };
      if (bState.invoicesYear !== "all") p.year = Number(bState.invoicesYear);
      if (bState.invoicesMonth !== "all") p.month = Number(bState.invoicesMonth);
      await triggerBulkZip(p, `${ids.length} selected invoices ZIP`);
    });

    document.getElementById("billingBulkZipBtn")?.addEventListener("click", async () => {
      const p = { doc_type: bState.invoicesType };
      if (bState.invoicesYear !== "all") p.year = Number(bState.invoicesYear);
      if (bState.invoicesMonth !== "all") p.month = Number(bState.invoicesMonth);
      await triggerBulkZip(p, "Period invoices ZIP");
    });
    el.querySelectorAll(".billing-preview-pdf-btn").forEach(btn => {
      btn.addEventListener("click", () => openInvoicePdfPreview(btn.dataset.docId, btn.dataset.docNum));
    });
    el.querySelectorAll(".billing-regen-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        try {
          const r = await bFetch(`/api/admin/billing/documents/${encodeURIComponent(btn.dataset.docId)}/regenerate-pdf`, { method: "POST" });
          toast(`PDF regenerated from immutable snapshot (SHA-256: ${String(r.pdf_sha256 || "").slice(0, 12)}…).`);
          loadActiveSubTab();
        } catch (e) { toast(e.message, true); }
      });
    });
    el.querySelectorAll(".billing-resend-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        try {
          const r = await bFetch(`/api/admin/billing/documents/${encodeURIComponent(btn.dataset.docId)}/resend-email`, { method: "POST" });
          toast(`Email resend status: ${r.status} (${r.recipient})`);
          loadActiveSubTab();
        } catch (e) { toast(e.message, true); }
      });
    });
  }

  // =========================================================================
  // 4. PAYMENTS & WEBHOOKS
  // =========================================================================
  async function renderPayments(el) {
    const data = await bFetch("/api/admin/billing/payments");
    const attempts = data.attempts || [];
    const webhooks = data.webhooks || [];

    el.innerHTML = `
      <div class="billing-panel" style="margin-bottom:16px;">
        <div class="billing-panel-head"><h3>Razorpay Webhook Delivery Log (${webhooks.length})</h3></div>
        <div class="billing-table-wrap">
          <table class="billing-table">
            <thead><tr><th>Event ID</th><th>Event Type</th><th>Order / Payment</th><th>Sig</th><th>Status</th><th>Received</th><th>Action</th></tr></thead>
            <tbody>
              ${webhooks.length === 0 ? `<tr><td colspan="7" class="billing-empty">No webhook events logged yet.</td></tr>` : webhooks.map(w => `
                <tr>
                  <td><code>${esc(w.event_id)}</code></td>
                  <td>${esc(w.event_type)}</td>
                  <td>${esc(w.order_id || "—")}<div class="billing-muted">${esc(w.razorpay_payment_id || "")}</div></td>
                  <td>${w.signature_valid ? "Valid" : "Invalid"}</td>
                  <td><span class="billing-badge">${esc(w.process_status)}</span></td>
                  <td>${fmtDate(w.received_at_utc)}</td>
                  <td><button type="button" class="btn-secondary billing-btn-xs billing-retry-wh-btn" data-ev="${esc(w.event_id)}">Retry</button></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="billing-panel">
        <div class="billing-panel-head"><h3>Payment Attempts (${attempts.length})</h3></div>
        <div class="billing-table-wrap">
          <table class="billing-table">
            <thead><tr><th>Payment ID</th><th>Order ID</th><th>Method</th><th>Amount</th><th>Status</th><th>Failure Detail</th><th>Time</th></tr></thead>
            <tbody>
              ${attempts.length === 0 ? `<tr><td colspan="7" class="billing-empty">No payment attempts logged yet.</td></tr>` : attempts.map(a => `
                <tr>
                  <td><code>${esc(a.razorpay_payment_id || "—")}</code></td>
                  <td>${esc(a.order_id)}</td>
                  <td>${esc(a.method || "—")}</td>
                  <td>${fmtInr(a.amount_paise)}</td>
                  <td><span class="billing-badge">${esc(a.status)}</span></td>
                  <td>${esc(a.failure_description || a.failure_code || "—")}</td>
                  <td>${fmtDate(a.created_at_utc)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    el.querySelectorAll(".billing-retry-wh-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        try {
          const r = await bFetch(`/api/admin/billing/webhooks/${encodeURIComponent(btn.dataset.ev)}/retry`, { method: "POST" });
          toast(`Webhook ${r.event_id} reprocessed.`);
          loadActiveSubTab();
        } catch (e) { toast(e.message, true); }
      });
    });
  }

  // =========================================================================
  // 5. REFUNDS & CREDIT NOTES
  // =========================================================================
  async function renderRefunds(el) {
    const data = await bFetch("/api/admin/billing/refunds");
    const items = data.items || [];

    el.innerHTML = `
      <div class="billing-panel" style="margin-bottom:16px;">
        <div class="billing-panel-head"><h3>Initiate Refund / Issue Credit Note</h3></div>
        <form id="billingRefundForm" class="billing-form-grid">
          <label class="billing-field">
            <span>Order ID *</span>
            <div style="display:flex; gap:6px;">
              <input type="text" id="refOrderId" class="billing-input" placeholder="order_..." required />
              <button type="button" class="btn-secondary billing-btn-sm" id="refCheckBalBtn">Check Balance</button>
            </div>
            <small id="refBalHint" class="billing-muted"></small>
          </label>
          <label class="billing-field">
            <span>Refund Amount (INR) *</span>
            <input type="number" step="0.01" min="0.01" id="refAmountInr" class="billing-input" placeholder="e.g. 11.80" required />
          </label>
          <label class="billing-field">
            <span>Accounting Classification *</span>
            <select id="refTypeSel" class="billing-select">
              <option value="credit_note">GST Tax Credit Note (ACN/...) — reverses tax proportionally</option>
              <option value="commercial_adjustment">Commercial Adjustment (Financial-only — no GST Credit Note)</option>
            </select>
          </label>
          <label class="billing-field">
            <span>Mandatory Reason *</span>
            <input type="text" id="refReason" class="billing-input" placeholder="Duplicate charge / erroneous payment / approved cancellation" required />
          </label>
          <div class="billing-form-actions">
            <button type="submit" class="btn-primary billing-btn-sm">Record Refund &amp; Issue Document</button>
          </div>
        </form>
      </div>

      <div class="billing-panel">
        <div class="billing-panel-head"><h3>Refunds &amp; Credit Notes Ledger (${items.length})</h3></div>
        <div class="billing-table-wrap">
          <table class="billing-table">
            <thead><tr><th>Credit Note / Type</th><th>Order ID</th><th>Refund Amount</th><th>Tax Reversal</th><th>Reason</th><th>Status</th><th>PDF</th></tr></thead>
            <tbody>
              ${items.length === 0 ? `<tr><td colspan="7" class="billing-empty">No refunds or credit notes recorded.</td></tr>` : items.map(r => `
                <tr>
                  <td><strong>${esc(r.credit_note_number || "Financial Adjustment")}</strong><div class="billing-muted">${esc(r.refund_type)}</div></td>
                  <td>${esc(r.order_id)}</td>
                  <td><strong>${fmtInr(r.refund_amount_paise)}</strong></td>
                  <td>${fmtInr((r.cgst_reversal_paise || 0) + (r.sgst_reversal_paise || 0) + (r.igst_reversal_paise || 0))}</td>
                  <td>${esc(r.reason)}</td>
                  <td><span class="billing-badge">${esc(r.status)}</span></td>
                  <td>${r.credit_note_id ? `<a class="btn-secondary billing-btn-xs" href="/api/admin/billing/documents/${encodeURIComponent(r.credit_note_id)}/pdf" target="_blank" rel="noopener">CN PDF</a>` : "—"}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    document.getElementById("refCheckBalBtn")?.addEventListener("click", async () => {
      const oid = document.getElementById("refOrderId")?.value.trim();
      const hint = document.getElementById("refBalHint");
      if (!oid || !hint) return;
      try {
        const b = await bFetch(`/api/admin/billing/orders/${encodeURIComponent(oid)}/refundable`);
        hint.textContent = `Paid: ${fmtInr(b.total_paise)} · Already refunded/pending: ${fmtInr(b.refunded_or_pending_paise)} · Remaining refundable: ${fmtInr(b.refundable_paise)}`;
      } catch (e) { hint.textContent = e.message; }
    });

    document.getElementById("billingRefundForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const oid = document.getElementById("refOrderId").value.trim();
      const inr = parseFloat(document.getElementById("refAmountInr").value);
      const rtype = document.getElementById("refTypeSel").value;
      const reason = document.getElementById("refReason").value.trim();
      if (!oid || !Number.isFinite(inr) || inr <= 0 || !reason) {
        toast("Please fill Order ID, positive INR amount, and mandatory reason.", true);
        return;
      }
      try {
        const res = await bFetch("/api/admin/billing/refunds", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            order_id: oid,
            refund_amount_paise: Math.round(inr * 100),
            refund_type: rtype,
            reason,
          }),
        });
        toast(`Refund recorded${res.credit_note_number ? ` — Credit Note ${res.credit_note_number} issued` : ""}.`);
        loadActiveSubTab();
      } catch (err) { toast(err.message, true); }
    });
  }

  // =========================================================================
  // 6. SETTLEMENTS
  // =========================================================================
  async function renderSettlements(el) {
    const data = await bFetch("/api/admin/billing/settlements");
    const items = data.items || [];

    el.innerHTML = `
      <div class="billing-panel" style="margin-bottom:16px;">
        <div class="billing-panel-head"><h3>Record / Import Gateway Settlement</h3></div>
        <form id="billingSetlForm" class="billing-form-grid">
          <label class="billing-field"><span>Settlement UTR</span><input type="text" id="setlUtr" class="billing-input" placeholder="UTR / Bank Reference" /></label>
          <label class="billing-field"><span>Settlement Date</span><input type="date" id="setlDate" class="billing-input" value="${new Date().toISOString().slice(0, 10)}" /></label>
          <label class="billing-field"><span>Gross Settled (INR)</span><input type="number" step="0.01" id="setlGross" class="billing-input" required /></label>
          <label class="billing-field"><span>Razorpay Gateway Fee (INR)</span><input type="number" step="0.01" id="setlFee" class="billing-input" value="0" /></label>
          <label class="billing-field"><span>GST on Gateway Fee (INR)</span><input type="number" step="0.01" id="setlFeeTax" class="billing-input" value="0" /></label>
          <label class="billing-field"><span>Refund Deductions (INR)</span><input type="number" step="0.01" id="setlRefDed" class="billing-input" value="0" /></label>
          <div class="billing-form-actions">
            <button type="submit" class="btn-primary billing-btn-sm">Save Settlement</button>
          </div>
        </form>
      </div>

      <div class="billing-panel">
        <div class="billing-panel-head"><h3>Settlements &amp; Bank Reconciliation (${items.length})</h3></div>
        <div class="billing-table-wrap">
          <table class="billing-table">
            <thead><tr><th>Settlement ID / UTR</th><th>Date</th><th>Gross</th><th>Gateway Fee</th><th>Tax on Fee</th><th>Net Credit</th><th>Bank Status</th><th>Action</th></tr></thead>
            <tbody>
              ${items.length === 0 ? `<tr><td colspan="8" class="billing-empty">No settlements recorded yet.</td></tr>` : items.map(s => `
                <tr>
                  <td><strong>${esc(s.id)}</strong><div class="billing-muted">UTR: ${esc(s.utr || "—")}</div></td>
                  <td>${esc(s.settlement_date || "—")}</td>
                  <td>${fmtInr(s.gross_paise)}</td>
                  <td>${fmtInr(s.gateway_fee_paise)}</td>
                  <td>${fmtInr(s.gateway_fee_tax_paise)}</td>
                  <td><strong>${fmtInr(s.net_settled_paise)}</strong></td>
                  <td><span class="billing-badge is-${esc(s.bank_status)}">${esc(s.bank_status)}</span></td>
                  <td>
                    ${s.bank_status !== "reconciled" ? `<button type="button" class="btn-secondary billing-btn-xs billing-recon-btn" data-sid="${esc(s.id)}">Confirm Bank Credit</button>` : `<span class="billing-muted">${esc(s.reconciled_by || "Reconciled")}</span>`}
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    document.getElementById("billingSetlForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await bFetch("/api/admin/billing/settlements", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            utr: document.getElementById("setlUtr").value.trim() || null,
            settlement_date: document.getElementById("setlDate").value,
            gross_paise: Math.round((parseFloat(document.getElementById("setlGross").value) || 0) * 100),
            gateway_fee_paise: Math.round((parseFloat(document.getElementById("setlFee").value) || 0) * 100),
            gateway_fee_tax_paise: Math.round((parseFloat(document.getElementById("setlFeeTax").value) || 0) * 100),
            refund_deductions_paise: Math.round((parseFloat(document.getElementById("setlRefDed").value) || 0) * 100),
          }),
        });
        toast("Settlement recorded with separated gateway fee and fee GST.");
        loadActiveSubTab();
      } catch (err) { toast(err.message, true); }
    });

    el.querySelectorAll(".billing-recon-btn").forEach(btn => {
      btn.addEventListener("click", async () => {
        const utr = window.prompt("Confirm UTR / Bank Reference (optional):", "");
        if (utr === null) return;
        try {
          await bFetch(`/api/admin/billing/settlements/${encodeURIComponent(btn.dataset.sid)}/reconcile`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ utr: utr.trim() || null, bank_status: "reconciled", notes: "Confirmed via Admin Hub" }),
          });
          toast("Settlement marked reconciled.");
          loadActiveSubTab();
        } catch (err) { toast(err.message, true); }
      });
    });
  }

  // =========================================================================
  // 7. REPORTS & MONTHLY ACCOUNTS EXPORT PACK
  // =========================================================================
  async function renderReports(el) {
    const qs = new URLSearchParams();
    if (bState.includeTest) qs.set("include_test", "true");
    const data = await bFetch(`/api/admin/billing/reports?${qs.toString()}`);
    const gst = data.gst_summary || {};
    const states = data.state_wise || [];
    const plans = data.by_membership_cycle || [];
    const setl = data.settlements_summary || {};
    const defaultMonth = new Date().toISOString().slice(0, 7);

    el.innerHTML = `
      <div class="billing-panel" style="margin-bottom:16px;">
        <div class="billing-panel-head">
          <h3>Monthly Accounts Export Pack (CA / GST Filing Bundle)</h3>
        </div>
        <div class="billing-filter-bar" style="margin-bottom:0;">
          <input type="month" id="billingExportMonth" class="billing-input" value="${defaultMonth}" style="max-width:190px;" />
          <button type="button" class="btn-primary billing-btn-sm" id="billingGenMonthlyZipBtn">Generate Monthly Accounts ZIP</button>
          <span id="billingExportResult" class="billing-muted"></span>
        </div>
      </div>

      <div class="billing-kpi-grid" style="margin-bottom:16px;">
        <div class="billing-kpi-card"><div class="billing-kpi-label">Taxable Value</div><div class="billing-kpi-val">${fmtInr(gst.taxable_paise)}</div></div>
        <div class="billing-kpi-card"><div class="billing-kpi-label">CGST</div><div class="billing-kpi-val">${fmtInr(gst.cgst_paise)}</div></div>
        <div class="billing-kpi-card"><div class="billing-kpi-label">SGST</div><div class="billing-kpi-val">${fmtInr(gst.sgst_paise)}</div></div>
        <div class="billing-kpi-card"><div class="billing-kpi-label">IGST</div><div class="billing-kpi-val">${fmtInr(gst.igst_paise)}</div></div>
        <div class="billing-kpi-card"><div class="billing-kpi-label">Total GST</div><div class="billing-kpi-val">${fmtInr(gst.total_gst_paise)}</div></div>
        <div class="billing-kpi-card"><div class="billing-kpi-label">Gateway Fee + Tax</div><div class="billing-kpi-val">${fmtInr((setl.gateway_fee_paise || 0) + (setl.gateway_fee_tax_paise || 0))}</div></div>
      </div>

      <div class="billing-two-col">
        <div class="billing-panel">
          <div class="billing-panel-head"><h3>State-Wise GST Register (B2B / B2C)</h3></div>
          <div class="billing-table-wrap">
            <table class="billing-table">
              <thead><tr><th>State / Country</th><th>Seg</th><th>Orders</th><th>Taxable</th><th>CGST+SGST</th><th>IGST</th></tr></thead>
              <tbody>
                ${states.length === 0 ? `<tr><td colspan="6" class="billing-empty">No paid orders in period.</td></tr>` : states.map(s => `
                  <tr>
                    <td>${esc(s.state)} (${esc(s.country)})</td>
                    <td><span class="billing-badge">${esc(s.segment)}</span></td>
                    <td>${s.orders}</td>
                    <td>${fmtInr(s.base_paise)}</td>
                    <td>${fmtInr((s.cgst_paise || 0) + (s.sgst_paise || 0))}</td>
                    <td>${fmtInr(s.igst_paise)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="billing-panel">
          <div class="billing-panel-head"><h3>Revenue by Membership &amp; Cycle</h3></div>
          <div class="billing-table-wrap">
            <table class="billing-table">
              <thead><tr><th>Plan Tier</th><th>Cycle</th><th>Orders</th><th>Taxable</th><th>Gross</th></tr></thead>
              <tbody>
                ${plans.length === 0 ? `<tr><td colspan="5" class="billing-empty">No paid orders in period.</td></tr>` : plans.map(p => `
                  <tr>
                    <td>${esc(p.tier)}</td>
                    <td>${esc(p.billing_cycle)}</td>
                    <td>${p.orders}</td>
                    <td>${fmtInr(p.base_paise)}</td>
                    <td><strong>${fmtInr(p.total_paise)}</strong></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;

    document.getElementById("billingGenMonthlyZipBtn")?.addEventListener("click", async () => {
      const m = document.getElementById("billingExportMonth")?.value || defaultMonth;
      const out = document.getElementById("billingExportResult");
      try {
        const res = await bFetch("/api/admin/billing/exports/monthly", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ month: m, include_test: bState.includeTest }),
        });
        if (out) {
          out.innerHTML = `<a class="btn-secondary billing-btn-sm" href="${esc(res.download_url)}" download>Download ZIP (${res.manifest.documents_count} docs, expires in 30m)</a>`;
        }
        toast("Monthly Accounts Export ZIP ready.");
      } catch (err) { toast(err.message, true); }
    });
  }

  // =========================================================================
  // 8. SETTINGS — ADMIN-EDITABLE GSTIN, SAC CODE, GST %, NUMBERING, LUT, CA
  // =========================================================================
  async function renderSettings(el) {
    const data = await bFetch("/api/admin/billing/settings");
    const s = data.settings || {};
    bState.settingsData = s;
    const hist = data.history || [];

    el.innerHTML = `
      <div class="billing-highlight-banner">
        <strong>Live Tax &amp; Compliance Configuration:</strong> Updating <strong>Supplier GSTIN</strong>, <strong>SAC Code</strong>, or <strong>GST Percentage (%)</strong> below takes effect immediately across live membership checkout quotes, newly issued GST Tax Invoices, and Credit Notes — with zero code or database changes. Previously issued invoices remain immutable.
      </div>

      <form id="billingSettingsForm">
        <div class="billing-panel" style="margin-bottom:16px;">
          <div class="billing-panel-head">
            <h3>1. Tax Registration &amp; GST Parameters (Live Editable)</h3>
            <span class="billing-badge">Version ${Number(s.version_no || 1)} · FY ${esc(data.current_fy || "")}</span>
          </div>
          <div class="billing-form-grid">
            <label class="billing-field">
              <span>Supplier GSTIN (15-character) *</span>
              <input type="text" id="cfgSupplierGstin" class="billing-input" maxlength="15" value="${esc(s.supplier_gstin || "")}" required />
            </label>
            <label class="billing-field">
              <span>SAC Code (6-digit Service Code) *</span>
              <input type="text" id="cfgSacCode" class="billing-input" maxlength="6" value="${esc(s.sac_code || "998439")}" required />
            </label>
            <label class="billing-field">
              <span>GST Percentage (%) *</span>
              <input type="number" step="0.01" min="0" max="28" id="cfgGstRatePct" class="billing-input" value="${esc(s.gst_rate_pct != null ? s.gst_rate_pct : 18)}" required />
              <small class="billing-muted">Auto-splits 50/50 into CGST+SGST for intra-state supply, or full IGST for inter-state supply.</small>
            </label>
            <label class="billing-field">
              <span>Effective From Date (IST) *</span>
              <input type="date" id="cfgEffectiveDate" class="billing-input" value="${esc(s.effective_from_date || new Date().toISOString().slice(0, 10))}" required />
            </label>
            <label class="billing-field">
              <span>Supplier Legal Name *</span>
              <input type="text" id="cfgLegalName" class="billing-input" value="${esc(s.legal_name || "")}" required />
            </label>
            <label class="billing-field">
              <span>Trade / Brand Name</span>
              <input type="text" id="cfgTradeName" class="billing-input" value="${esc(s.trade_name || "")}" />
            </label>
            <label class="billing-field">
              <span>Registered State (Intra-State Basis) *</span>
              <input type="text" id="cfgRegState" class="billing-input" value="${esc(s.registered_state || "Tamil Nadu")}" required />
            </label>
            <label class="billing-field">
              <span>State Code (2-digit GST) *</span>
              <input type="text" id="cfgRegStateCode" class="billing-input" maxlength="2" value="${esc(s.registered_state_code || "33")}" required />
            </label>
            <label class="billing-field billing-field-wide">
              <span>Registered Address *</span>
              <input type="text" id="cfgRegAddress" class="billing-input" value="${esc(s.registered_address || "")}" required />
            </label>
          </div>
        </div>

        <div class="billing-panel" style="margin-bottom:16px;">
          <div class="billing-panel-head">
            <h3>2. Invoice &amp; Credit Note Numbering (Max 16 Chars · FY Rollover)</h3>
            <button type="button" class="btn-secondary billing-btn-sm" id="cfgPreviewNumBtn">Preview Next Numbers</button>
          </div>
          <div class="billing-form-grid">
            <label class="billing-field">
              <span>Invoice Prefix (e.g. ARC)</span>
              <input type="text" id="cfgInvPrefix" class="billing-input" maxlength="6" value="${esc(s.invoice_prefix || "ARC")}" required />
            </label>
            <label class="billing-field">
              <span>Credit Note Prefix (e.g. ACN)</span>
              <input type="text" id="cfgCnPrefix" class="billing-input" maxlength="6" value="${esc(s.credit_note_prefix || "ACN")}" required />
            </label>
            <label class="billing-field">
              <span>Sequence Padding (4–7 digits)</span>
              <input type="number" min="4" max="7" id="cfgSeqPad" class="billing-input" value="${esc(s.sequence_padding || 6)}" required />
            </label>
            <div class="billing-field">
              <span>Live Next Number Preview</span>
              <div id="cfgNumPreviewBox" class="billing-preview-box">
                Invoice: <strong>${esc(data.preview_next_invoice?.preview_number || "—")}</strong>
                &nbsp;|&nbsp;
                Credit Note: <strong>${esc(data.preview_next_credit_note?.preview_number || "—")}</strong>
              </div>
            </div>
          </div>
        </div>

        <div class="billing-panel" style="margin-bottom:16px;">
          <div class="billing-panel-head"><h3>3. Export LUT, CA Approval &amp; Invoice Branding</h3></div>
          <div class="billing-form-grid">
            <label class="billing-check-row">
              <input type="checkbox" id="cfgLutApproved" ${s.export_lut_approved ? "checked" : ""} />
              <span>Export Zero-Rated Supply under LUT Approved</span>
            </label>
            <label class="billing-field">
              <span>LUT ARN / Reference</span>
              <input type="text" id="cfgLutRef" class="billing-input" value="${esc(s.export_lut_reference || "")}" placeholder="e.g. AD330426000001X" />
            </label>
            <label class="billing-check-row">
              <input type="checkbox" id="cfgCaApproved" ${s.ca_approved_for_issuance ? "checked" : ""} />
              <span>CA Approved for Production Invoice Issuance</span>
            </label>
            <label class="billing-field">
              <span>Billing Support Email</span>
              <input type="email" id="cfgSupportEmail" class="billing-input" value="${esc(s.billing_support_email || "archives@fivemetalmasonry.com")}" />
            </label>
            <label class="billing-field billing-field-wide">
              <span>Invoice Footer Note</span>
              <input type="text" id="cfgFooterNote" class="billing-input" value="${esc(s.invoice_footer_note || "")}" />
            </label>
            <label class="billing-field billing-field-wide">
              <span>Audit Change Reason *</span>
              <input type="text" id="cfgChangeReason" class="billing-input" placeholder="e.g. Updated GST rate / SAC code / Supplier GSTIN per CA guidance" required />
            </label>
          </div>
          <div class="billing-form-actions" style="margin-top:12px;">
            <button type="submit" class="btn-primary" id="cfgSaveSettingsBtn">Save Billing &amp; Tax Settings</button>
          </div>
        </div>
      </form>

      <div class="billing-panel">
        <div class="billing-panel-head"><h3>Settings Version History (${hist.length})</h3></div>
        <div class="billing-table-wrap">
          <table class="billing-table">
            <thead><tr><th>Ver</th><th>Effective</th><th>Supplier GSTIN</th><th>SAC</th><th>GST %</th><th>Prefixes</th><th>Updated By</th><th>Reason</th></tr></thead>
            <tbody>
              ${hist.map(h => `
                <tr>
                  <td>v${h.version_no}</td>
                  <td>${esc(h.effective_from_date)}</td>
                  <td><code>${esc(h.supplier_gstin)}</code></td>
                  <td>${esc(h.sac_code)}</td>
                  <td><strong>${esc(h.gst_rate_pct)}%</strong></td>
                  <td>${esc(h.invoice_prefix)} / ${esc(h.credit_note_prefix)}</td>
                  <td>${esc(h.updated_by || "—")}</td>
                  <td>${esc(h.change_reason || "—")}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    document.getElementById("cfgPreviewNumBtn")?.addEventListener("click", async () => {
      try {
        const invP = await bFetch("/api/admin/billing/settings/preview-numbering", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            doc_type: "TAX_INVOICE",
            invoice_prefix: document.getElementById("cfgInvPrefix").value.trim(),
            sequence_padding: parseInt(document.getElementById("cfgSeqPad").value, 10) || 6,
          }),
        });
        const cnP = await bFetch("/api/admin/billing/settings/preview-numbering", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            doc_type: "CREDIT_NOTE",
            credit_note_prefix: document.getElementById("cfgCnPrefix").value.trim(),
            sequence_padding: parseInt(document.getElementById("cfgSeqPad").value, 10) || 6,
          }),
        });
        const box = document.getElementById("cfgNumPreviewBox");
        if (box) {
          box.innerHTML = `Invoice: <strong>${esc(invP.preview_number)}</strong> (${invP.length} chars) &nbsp;|&nbsp; Credit Note: <strong>${esc(cnP.preview_number)}</strong> (${cnP.length} chars)`;
        }
        toast("Preview updated (sequence counter not incremented).");
      } catch (err) { toast(err.message, true); }
    });

    document.getElementById("billingSettingsForm")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const payload = {
          supplier_gstin: document.getElementById("cfgSupplierGstin").value.trim().toUpperCase(),
          sac_code: document.getElementById("cfgSacCode").value.trim(),
          gst_rate_pct: parseFloat(document.getElementById("cfgGstRatePct").value),
          effective_from_date: document.getElementById("cfgEffectiveDate").value,
          legal_name: document.getElementById("cfgLegalName").value.trim(),
          trade_name: document.getElementById("cfgTradeName").value.trim(),
          registered_state: document.getElementById("cfgRegState").value.trim(),
          registered_state_code: document.getElementById("cfgRegStateCode").value.trim(),
          registered_address: document.getElementById("cfgRegAddress").value.trim(),
          invoice_prefix: document.getElementById("cfgInvPrefix").value.trim().toUpperCase(),
          credit_note_prefix: document.getElementById("cfgCnPrefix").value.trim().toUpperCase(),
          sequence_padding: parseInt(document.getElementById("cfgSeqPad").value, 10) || 6,
          export_lut_approved: document.getElementById("cfgLutApproved").checked,
          export_lut_reference: document.getElementById("cfgLutRef").value.trim(),
          ca_approved_for_issuance: document.getElementById("cfgCaApproved").checked,
          billing_support_email: document.getElementById("cfgSupportEmail").value.trim(),
          invoice_footer_note: document.getElementById("cfgFooterNote").value.trim(),
          reason: document.getElementById("cfgChangeReason").value.trim() || "Updated in Admin Hub Billing Settings",
        };
        const res = await bFetch("/api/admin/billing/settings", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        toast(`Saved v${res.settings.version_no}: GSTIN=${res.settings.supplier_gstin}, SAC=${res.settings.sac_code}, GST=${res.settings.gst_rate_pct}%. Live checkout & invoices updated!`);
        loadActiveSubTab();
      } catch (err) { toast(err.message, true); }
    });
  }

  window.loadAdminBillingHub = function (initialSubTab) {
    renderShell();
    if (initialSubTab) bState.activeSubTab = initialSubTab;
    loadActiveSubTab();
  };
  window.switchBillingSubTab = switchBillingSubTab;
})();
