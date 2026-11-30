/**
 * Indian Iconography Archives — Visual Search & Relevance Map
 * Full implementation of the 29 Nov 2026 Specification (Sections 1–14).
 * Presentation layer over the existing Core Search & Retrieval Engine (/api/search).
 */
(function () {
    'use strict';

    const SVG_NS = 'http://www.w3.org/2000/svg';
    const TIER_META = {
        1: { label: 'Primary', full: 'Tier 1 · Primary match', range: '90–100%', darkColor: '#EBC46F', lightColor: '#7A4E08', stroke: '#F7D98C' },
        2: { label: 'Material', full: 'Tier 2 · Material concept', range: '70–89%', darkColor: '#BDA16D', lightColor: '#7D6035', stroke: '#D6BE8E' },
        3: { label: 'Supporting', full: 'Tier 3 · Supporting mention', range: '40–69%', darkColor: '#9A9184', lightColor: '#6D6457', stroke: '#B8B0A4' },
        4: { label: 'Indirect', full: 'Tier 4 · Indirect / contextual', range: '1–39%', darkColor: '#7A756E', lightColor: '#8A8276', stroke: '#9E9890' }
    };

    const MATCH_TYPE_LABELS = {
        primary_subject: 'Primary subject or exact conceptual match',
        material_concept: 'Materially discussed iconographic concept',
        supporting_mention: 'Supporting mention or direct textual reference',
        indirect_reference: 'Eligible indirect, contextual or textual reference'
    };

    const state = {
        active: false,
        allNodes: [],
        centerLabel: '',
        query: '',
        taxonomyIds: '',
        seriesId: '',
        subjectGroup: '',
        textualSource: '',
        tierFilter: 'all',      // 'all' | '1' | '2' | '3' | '4'
        minScore: 0,            // 0..100
        groupBy: 'auto',        // 'auto' | 'plates' | 'studies' | 'series'
        displayLimit: 30,
        expandedClusters: new Set(),
        selectedKey: null,
        // Camera (viewBox transform)
        zoom: 1,
        panX: 0,
        panY: 0,
        isDragging: false,
        dragMoved: false,
        dragStartX: 0,
        dragStartY: 0,
        panStartX: 0,
        panStartY: 0,
        pinchDist: 0,
        isFullscreen: false,
        isPopupModal: false,
        popupOnTop: false,
        openedAsTagPopup: false,
        savedInlineState: null,
        // Discovery History (Section 10)
        history: [],            // [{ label, query, taxonomyIds, seriesId }]
        historyIndex: -1,
        // Touch detection
        isTouchDevice: ('ontouchstart' in window) || (navigator.maxTouchPoints > 0),
        // Rendered item lookup
        renderedItems: [],
        // Taxonomy lookup cache for tag-click resolution
        taxonomyLookup: null
    };

    function esc(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    function isLightTheme() {
        return document.documentElement.getAttribute('data-theme') === 'light' ||
               document.body.classList.contains('light-theme');
    }

    function tierColor(tier) {
        const m = TIER_META[tier] || TIER_META[4];
        return isLightTheme() ? m.lightColor : m.darkColor;
    }

    function svgEl(tag, attrs = {}) {
        const el = document.createElementNS(SVG_NS, tag);
        for (const [k, v] of Object.entries(attrs)) {
            if (v !== undefined && v !== null) el.setAttribute(k, String(v));
        }
        return el;
    }

    function cleanShortTitle(text) {
        if (!text) return '';
        let t = String(text).trim();
        // Strip verbose series prefixes for clean constellation labels (full title always shown in Node Inspector)
        t = t.replace(/^(?:Mythics\s*#?\d*\s*[:—-]\s*|Panchaloha\s+Primer\s*#?\d*\s*[:—-]\s*|Dictionary\s+of\s+Iconography\s*#?\d*\s*[:—-]\s*|Edition\s+\d+\s*[:—-]\s*|Tala\s*[—:-]\s*|God\s+is\s+in\s+the\s+Details\s*#?\d*\s*[:—-]\s*)/i, '');
        // Drop overly long parenthetical subtitles (>18 chars inside parens) on canvas labels to prevent crowding
        t = t.replace(/\s*\([^)]{16,}\)\s*$/g, '').trim();
        return t;
    }

    function wrapSvgLines(text, maxCharsPerLine, maxLines) {
        const clean = String(text || '').trim();
        if (!clean) return [''];
        const words = clean.split(/\s+/);
        const lines = [];
        let cur = '';
        for (const w of words) {
            const candidate = cur ? `${cur} ${w}` : w;
            if (candidate.length <= maxCharsPerLine) {
                cur = candidate;
            } else {
                if (cur) lines.push(cur);
                cur = w.length > maxCharsPerLine ? (w.slice(0, maxCharsPerLine - 1) + '…') : w;
                if (lines.length >= maxLines - 1) break;
            }
        }
        if (cur && lines.length < maxLines) lines.push(cur);
        // Append ellipsis if text was truncated before the end
        const consumed = lines.join(' ').replace(/…$/, '');
        if (consumed.length + 2 < clean.length && lines.length === maxLines) {
            let last = lines[maxLines - 1];
            if (!last.endsWith('…')) {
                lines[maxLines - 1] = (last.length >= maxCharsPerLine ? last.slice(0, maxCharsPerLine - 1) : last).trim() + '…';
            }
        }
        return lines;
    }

    function truncateLabel(text, maxLen) {
        const t = cleanShortTitle(text);
        if (t.length <= maxLen) return t;
        return t.slice(0, maxLen - 1).trim() + '…';
    }

    // =========================================================================
    // TAXONOMY LOOKUP & TAG URL BUILDER (Section 1: real link in new tab)
    // =========================================================================
    async function ensureTaxonomyLookup() {
        if (state.taxonomyLookup) return state.taxonomyLookup;
        try {
            const res = await fetch('/api/taxonomy/lookup');
            if (res.ok) {
                state.taxonomyLookup = await res.json();
                return state.taxonomyLookup;
            }
        } catch (_) {}
        state.taxonomyLookup = { by_name: {}, by_id: {} };
        return state.taxonomyLookup;
    }

    function stripDiacriticsJS(s) {
        return String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
    }

    function resolveTagTermId(tagName) {
        if (!tagName || !state.taxonomyLookup || !state.taxonomyLookup.by_name) return null;
        const map = state.taxonomyLookup.by_name;
        const k1 = String(tagName).trim().toLowerCase();
        if (map[k1]) return map[k1].term_id;
        const k2 = stripDiacriticsJS(tagName).trim().toLowerCase();
        if (map[k2]) return map[k2].term_id;
        return null;
    }

    function buildTagMapUrl(tagName, explicitTermId) {
        const tid = explicitTermId || resolveTagTermId(tagName);
        const params = new URLSearchParams();
        params.set('view', 'map');
        if (tid) {
            params.set('taxonomy_ids', tid);
            if (tagName) params.set('label', tagName);
        } else if (tagName) {
            params.set('q', tagName);
        }
        return `/?${params.toString()}`;
    }

    // =========================================================================
    // FILTERING & GROUPING (Sections 6, 7, 8)
    // =========================================================================
    function getFilteredNodes() {
        return state.allNodes.filter(n => {
            if (state.tierFilter !== 'all' && String(n.relevance_tier) !== String(state.tierFilter)) return false;
            if (n.relevance_score < state.minScore) return false;
            if (state.seriesId && String(n.series_id) !== String(state.seriesId)) return false;
            return true;
        });
    }

    function effectiveGroupMode(filteredCount) {
        if (state.groupBy !== 'auto') return state.groupBy;
        if (filteredCount > 100) return 'studies';
        return 'plates';
    }

    function buildDisplayItems(filteredNodes) {
        const mode = effectiveGroupMode(filteredNodes.length);

        if (mode === 'series') {
            const bySeries = new Map();
            for (const n of filteredNodes) {
                const key = `series_${n.series_id || n.series}`;
                if (!bySeries.has(key)) {
                    bySeries.set(key, {
                        kind: 'cluster',
                        clusterType: 'series',
                        key,
                        title: n.series || 'Archive Series',
                        subtitle: 'Study Series',
                        series: n.series || '',
                        relevance_score: n.relevance_score,
                        relevance_tier: n.relevance_tier,
                        children: []
                    });
                }
                const cl = bySeries.get(key);
                cl.children.push(n);
                if (n.relevance_score > cl.relevance_score) {
                    cl.relevance_score = n.relevance_score;
                    cl.relevance_tier = n.relevance_tier;
                }
            }
            const clusters = Array.from(bySeries.values()).sort((a, b) => b.relevance_score - a.relevance_score || a.title.localeCompare(b.title));
            return { mode, items: clusters, totalEligible: filteredNodes.length, shownCount: filteredNodes.length, truncated: false };
        }

        if (mode === 'studies') {
            const byStudy = new Map();
            for (const n of filteredNodes) {
                const key = `study_${n.study_id}`;
                if (!byStudy.has(key)) {
                    byStudy.set(key, {
                        kind: 'cluster',
                        clusterType: 'study',
                        key,
                        study_id: n.study_id,
                        title: n.study_title || n.plate_title,
                        subtitle: `${n.series}${n.study_number ? ' · ' + n.study_number : ''}`,
                        series: n.series || '',
                        relevance_score: n.relevance_score,
                        relevance_tier: n.relevance_tier,
                        children: []
                    });
                }
                const cl = byStudy.get(key);
                cl.children.push(n);
                // Cluster score = MAXIMUM matching plate score (Section 6)
                if (n.relevance_score > cl.relevance_score) {
                    cl.relevance_score = n.relevance_score;
                    cl.relevance_tier = n.relevance_tier;
                }
            }
            const items = [];
            for (const cl of byStudy.values()) {
                if (cl.children.length === 1) {
                    const p = cl.children[0];
                    items.push({ kind: 'plate', key: `plate_${p.plate_id}`, ...p });
                } else {
                    items.push(cl);
                }
            }
            items.sort((a, b) => b.relevance_score - a.relevance_score || (a.title || a.plate_title || '').localeCompare(b.title || b.plate_title || ''));
            const limited = items.slice(0, state.displayLimit);
            return {
                mode,
                items: limited,
                totalEligible: filteredNodes.length,
                shownCount: limited.reduce((acc, it) => acc + (it.kind === 'cluster' ? it.children.length : 1), 0),
                truncated: items.length > state.displayLimit,
                totalItems: items.length
            };
        }

        // Individual plates mode (auto-collapse multi-plate studies when >30 total matches? Keep plates up to displayLimit)
        const limited = filteredNodes.slice(0, state.displayLimit).map(p => ({
            kind: 'plate',
            key: `plate_${p.plate_id}`,
            ...p
        }));
        return {
            mode: 'plates',
            items: limited,
            totalEligible: filteredNodes.length,
            shownCount: limited.length,
            truncated: filteredNodes.length > state.displayLimit,
            totalItems: filteredNodes.length
        };
    }

    // =========================================================================
    // DETERMINISTIC SCORE-TO-RADIUS & COLLISION-FREE ANGULAR LAYOUT (Sec 8, 12)
    // =========================================================================
    function computeLayout(items) {
        const CX = 500;
        const CY = 360;
        const INNER_R = 132;
        const OUTER_R = 278;
        const SPAN = OUTER_R - INNER_R;
        const GOLDEN = 2.399963229728653; // ~137.508 deg for organic constellation distribution

        const placed = [];

        items.forEach((item, idx) => {
            const score = Math.max(1, Math.min(100, Number(item.relevance_score || 50)));
            // Deterministic score-to-radius mapping (Section 12)
            const r = INNER_R + (1 - score / 100) * SPAN;
            const nodeR = item.kind === 'cluster' ? 28 : Math.round(17 + (score / 100) * 8);
            // Organic deterministic angle (start near -25deg so Tier 1 sits prominently right/left)
            let angle = -0.35 + idx * GOLDEN;

            placed.push({
                item,
                r,
                angle,
                nodeR,
                x: CX + r * Math.cos(angle),
                y: CY + r * Math.sin(angle),
                expandedChildren: []
            });
        });

        // Deterministic angular collision-avoidance pass (preserves radial distance r!)
        const minGap = 84;
        for (let iter = 0; iter < 24; iter++) {
            for (let i = 0; i < placed.length; i++) {
                for (let j = i + 1; j < placed.length; j++) {
                    const a = placed[i];
                    const b = placed[j];
                    const dx = b.x - a.x;
                    const dy = b.y - a.y;
                    const dist = Math.hypot(dx, dy);
                    const needed = a.nodeR + b.nodeR + minGap * 0.58;
                    if (dist < needed && dist > 0.001) {
                        // Push apart strictly by angle to preserve radial relevance encoding!
                        const push = ((needed - dist) / Math.max(a.r, b.r)) * 0.55;
                        a.angle -= push;
                        b.angle += push;
                        a.x = CX + a.r * Math.cos(a.angle);
                        a.y = CY + a.r * Math.sin(a.angle);
                        b.x = CX + b.r * Math.cos(b.angle);
                        b.y = CY + b.r * Math.sin(b.angle);
                    }
                }
            }
        }

        // Compute expanded cluster sub-nodes radially around any expanded cluster (Section 6)
        for (const p of placed) {
            if (p.item.kind === 'cluster' && state.expandedClusters.has(p.item.key)) {
                const kids = p.item.children.slice(0, 12);
                const subR = Math.max(58, Math.min(82, 42 + kids.length * 4));
                kids.forEach((child, ci) => {
                    const ca = (ci / kids.length) * Math.PI * 2 - Math.PI / 2;
                    p.expandedChildren.push({
                        child,
                        index: ci + 1,
                        x: p.x + subR * Math.cos(ca),
                        y: p.y + subR * Math.sin(ca),
                        nodeR: 15
                    });
                });
            }
        }

        return { CX, CY, INNER_R, OUTER_R, SPAN, placed };
    }

    // =========================================================================
    // RENDERING: CONTAINER, TOOLBAR, DISCOVERY HISTORY, SVG & INSPECTOR
    // =========================================================================
    function ensureModalBackdrop(show) {
        let bd = document.getElementById('rmapModalBackdrop');
        if (show) {
            if (!bd) {
                bd = document.createElement('div');
                bd.id = 'rmapModalBackdrop';
                bd.className = 'rmap-modal-backdrop';
                bd.addEventListener('click', () => closePopupModal());
                document.body.appendChild(bd);
            }
            bd.classList.toggle('rmap-backdrop-behind', !state.popupOnTop);
            bd.style.display = 'block';
        } else if (bd) {
            bd.remove();
        }
    }

    function closePopupModal() {
        const wasTagPopup = state.openedAsTagPopup;
        const saved = state.savedInlineState;
        state.isPopupModal = false;
        state.popupOnTop = false;
        state.isFullscreen = false;
        state.openedAsTagPopup = false;
        state.savedInlineState = null;
        document.body.classList.remove('rmap-body-lock');
        ensureModalBackdrop(false);

        if (wasTagPopup) {
            state.active = !!(saved && saved.active);
            state.allNodes = saved ? saved.allNodes : [];
            state.query = saved ? saved.query : '';
            state.taxonomyIds = saved ? saved.taxonomyIds : '';
            state.centerLabel = saved ? saved.centerLabel : '';
            state.seriesId = saved ? saved.seriesId : '';
            state.tierFilter = saved ? saved.tierFilter : 'all';
            state.minScore = saved ? saved.minScore : 0;
            state.groupBy = saved ? saved.groupBy : 'auto';
            state.displayLimit = saved ? saved.displayLimit : 30;
            state.history = saved ? saved.history : [];
            state.historyIndex = saved ? saved.historyIndex : -1;
            state.selectedKey = saved ? saved.selectedKey : null;
            state.expandedClusters.clear();
            state.zoom = 1;
            state.panX = 0;
            state.panY = 0;
        }

        const host = document.getElementById('relevanceMapWorkspace');
        syncHostPlacement(host);
        if (host) {
            if (state.active && state.allNodes.length > 0) {
                renderWorkspace();
            } else {
                host.className = 'rmap-workspace hidden';
                host.innerHTML = '';
                const listGrid = document.getElementById('scholarResultsContainer');
                if (listGrid) {
                    listGrid.classList.remove('hidden');
                    listGrid.style.display = '';
                }
            }
        }
    }

    function syncHostPlacement(host) {
        if (!host) return;
        if (state.isFullscreen || state.isPopupModal) {
            if (host.parentNode !== document.body) {
                document.body.appendChild(host);
            }
            ensureModalBackdrop(state.isPopupModal && !state.isFullscreen);
        } else {
            ensureModalBackdrop(false);
            const resultsContainer = document.getElementById('scholarResultsContainer');
            if (resultsContainer && resultsContainer.parentNode && host.parentNode !== resultsContainer.parentNode) {
                resultsContainer.parentNode.insertBefore(host, resultsContainer);
            }
        }
    }

    function ensureMapContainer() {
        let host = document.getElementById('relevanceMapWorkspace');
        if (host) {
            syncHostPlacement(host);
            return host;
        }

        const resultsContainer = document.getElementById('scholarResultsContainer');
        host = document.createElement('div');
        host.id = 'relevanceMapWorkspace';
        host.className = 'rmap-workspace hidden';
        host.setAttribute('role', 'region');
        host.setAttribute('aria-label', 'Visual Search and Relevance Map');

        if (state.isFullscreen || state.popupOnTop) {
            document.body.appendChild(host);
        } else if (resultsContainer && resultsContainer.parentNode) {
            resultsContainer.parentNode.insertBefore(host, resultsContainer);
        } else {
            document.body.appendChild(host);
        }
        return host;
    }

    function renderWorkspace() {
        const host = ensureMapContainer();
        if (!host) return;

        const filtered = getFilteredNodes();
        const { mode, items, totalEligible, shownCount, truncated } = buildDisplayItems(filtered);
        const layout = computeLayout(items);
        state.renderedItems = items;

        // Ensure selectedKey still exists or pick top node on desktop if none
        if (state.selectedKey) {
            const exists = items.some(it => it.key === state.selectedKey) ||
                items.some(it => it.kind === 'cluster' && it.children.some(c => `plate_${c.plate_id}` === state.selectedKey));
            if (!exists) state.selectedKey = null;
        }

        // Populate series options from allNodes
        const seriesMap = new Map();
        for (const n of state.allNodes) {
            if (n.series_id && n.series) seriesMap.set(String(n.series_id), n.series);
        }
        const seriesOptsHtml = [`<option value="">All Series</option>`]
            .concat(Array.from(seriesMap.entries()).sort((a, b) => a[1].localeCompare(b[1])).map(([id, name]) =>
                `<option value="${esc(id)}" ${String(state.seriesId) === id ? 'selected' : ''}>${esc(name)}</option>`
            )).join('');

        // Accessible inspect-result selector options (Section 2 & 9)
        const inspectOptions = [`<option value="">Inspect a result (${filtered.length})…</option>`]
            .concat(filtered.slice(0, 80).map(n => {
                const k = `plate_${n.plate_id}`;
                return `<option value="${esc(k)}" ${state.selectedKey === k ? 'selected' : ''}>${n.relevance_score}% · ${esc(truncateLabel(n.plate_title, 44))} (${esc(n.series)})</option>`;
            })).join('');

        // Discovery History breadcrumb bar (Section 10)
        const historyBarHtml = state.history.length > 0 ? `
            <div class="rmap-history-bar" aria-label="Discovery history">
                <div class="rmap-history-nav">
                    <button type="button" class="rmap-icon-btn" id="rmapHistBack" ${state.historyIndex <= 0 ? 'disabled' : ''} title="Previous concept" aria-label="Previous concept">←</button>
                    <button type="button" class="rmap-icon-btn" id="rmapHistFwd" ${state.historyIndex >= state.history.length - 1 ? 'disabled' : ''} title="Next concept" aria-label="Next concept">→</button>
                </div>
                <div class="rmap-breadcrumbs" role="navigation" aria-label="Concept discovery trail">
                    ${state.history.map((h, i) => `
                        ${i > 0 ? '<span class="rmap-crumb-sep" aria-hidden="true">→</span>' : ''}
                        <button type="button" class="rmap-crumb ${i === state.historyIndex ? 'active' : ''}" data-hist-idx="${i}">${esc(h.label)}</button>
                    `).join('')}
                </div>
                ${state.history.length > 1 ? `<button type="button" class="rmap-text-btn" id="rmapHistReset">Reset Trail</button>` : ''}
            </div>
        ` : '';

        const tierLabel = state.tierFilter === 'all' ? 'All tiers' : `Tier ${state.tierFilter}`;
        const countBanner = truncated
            ? `Displaying <strong>${shownCount}</strong> of <strong>${totalEligible}</strong> matching plates`
            : `<strong>${totalEligible}</strong> matching ${totalEligible === 1 ? 'plate' : 'plates'}`;

        host.className = `rmap-workspace${state.isPopupModal ? ' rmap-popup-modal' : ''}${state.isFullscreen ? ' rmap-fullscreen' : ''}${state.popupOnTop ? ' rmap-popup-top' : ''}`;
        host.innerHTML = `
            <div class="rmap-header">
                <div class="rmap-title-block">
                    <div class="rmap-eyebrow">VISUAL SEARCH &amp; RELEVANCE MAP</div>
                    <div class="rmap-subtitle">
                        <span class="rmap-term-chip">${esc(state.centerLabel || state.query || 'Archive')}</span>
                        <span class="rmap-dot">·</span>
                        <span>${countBanner}</span>
                        <span class="rmap-dot">·</span>
                        <span>${esc(tierLabel)}</span>
                    </div>
                </div>
                <div class="rmap-header-actions">
                    ${state.openedAsTagPopup ? '' : '<button type="button" class="rmap-btn" id="rmapSwitchListBtn" title="Switch to List View">☰ List View</button>'}
                    <button type="button" class="rmap-btn" id="rmapFullscreenBtn" title="Toggle Full Screen" aria-pressed="${state.isFullscreen}">${state.isFullscreen ? '⤢ Exit Full Screen' : '⛶ Full Screen'}</button>
                    ${state.isPopupModal ? `<button type="button" class="rmap-btn rmap-btn-accent" id="rmapCloseModalBtn" title="Close Map Popup" aria-label="Close Visual Search &amp; Relevance Map">✕ Close</button>` : ''}
                </div>
            </div>

            ${historyBarHtml}

            <div class="rmap-toolbar" role="toolbar" aria-label="Relevance Map controls">
                <div class="rmap-tool-group rmap-tier-pills" role="group" aria-label="Relevance tier filter">
                    ${['all', '1', '2', '3', '4'].map(t => `
                        <button type="button" class="rmap-tier-pill ${state.tierFilter === t ? 'active' : ''}" data-tier="${t}">
                            ${t === 'all' ? 'All' : `Tier ${t}`}
                        </button>
                    `).join('')}
                </div>

                <div class="rmap-tool-group rmap-slider-wrap">
                    <label for="rmapMinScore" class="rmap-tool-label">Min: <strong id="rmapMinScoreVal">${state.minScore}%</strong></label>
                    <input type="range" id="rmapMinScore" min="0" max="95" step="5" value="${state.minScore}" aria-label="Minimum relevance percentage">
                </div>

                <div class="rmap-tool-group">
                    <select id="rmapSeriesSelect" class="rmap-select" aria-label="Filter by study series">${seriesOptsHtml}</select>
                    <select id="rmapGroupSelect" class="rmap-select" aria-label="Group results by">
                        <option value="auto" ${state.groupBy === 'auto' ? 'selected' : ''}>Group: Auto (${mode})</option>
                        <option value="plates" ${state.groupBy === 'plates' ? 'selected' : ''}>Group: Individual Plates</option>
                        <option value="studies" ${state.groupBy === 'studies' ? 'selected' : ''}>Group: Studies</option>
                        <option value="series" ${state.groupBy === 'series' ? 'selected' : ''}>Group: Study Series</option>
                    </select>
                </div>

                <div class="rmap-tool-group rmap-camera-controls">
                    <button type="button" class="rmap-icon-btn" id="rmapZoomIn" title="Zoom in" aria-label="Zoom in">+</button>
                    <button type="button" class="rmap-icon-btn" id="rmapZoomOut" title="Zoom out" aria-label="Zoom out">−</button>
                    <button type="button" class="rmap-btn-sm" id="rmapFitBtn" title="Fit visible nodes">Fit</button>
                    <button type="button" class="rmap-btn-sm" id="rmapResetCamBtn" title="Reset camera">Reset View</button>
                    ${(state.tierFilter !== 'all' || state.minScore > 0 || state.seriesId || state.groupBy !== 'auto')
                        ? `<button type="button" class="rmap-btn-sm rmap-btn-accent" id="rmapResetFiltersBtn">Reset Filters</button>` : ''}
                </div>

                <div class="rmap-tool-group rmap-a11y-select-wrap">
                    <select id="rmapInspectSelect" class="rmap-select" aria-label="Inspect search result (keyboard accessible)">${inspectOptions}</select>
                </div>
            </div>

            <div class="rmap-body">
                <div class="rmap-canvas-pane" id="rmapCanvasPane">
                    ${filtered.length === 0 ? renderEmptyStateHtml() : '<div id="rmapSvgMount" class="rmap-svg-mount"></div>'}
                    ${truncated ? `
                        <div class="rmap-large-banner">
                            <span>Displaying <strong>${shownCount}</strong> of <strong>${totalEligible}</strong> matching plates.</span>
                            <div class="rmap-large-actions">
                                <button type="button" class="rmap-btn-sm" id="rmapShowMoreBtn">Show More Results</button>
                                ${mode === 'plates' ? `<button type="button" class="rmap-btn-sm" id="rmapQuickGroupBtn">Group by Study</button>` : ''}
                            </div>
                        </div>
                    ` : ''}
                    <div class="rmap-legend" aria-label="Relevance tier legend">
                        ${[1, 2, 3, 4].map(t => `
                            <span class="rmap-legend-item">
                                <span class="rmap-legend-dot" style="background:${tierColor(t)}"></span>
                                <span><strong>T${t}</strong> ${TIER_META[t].label} (${TIER_META[t].range})</span>
                            </span>
                        `).join('')}
                        <span class="rmap-legend-hint">${state.isTouchDevice ? 'Pinch to zoom · Tap node to inspect' : 'Pinch or Ctrl/⌘ + scroll to zoom · Drag to pan · Click node to open plate'}</span>
                    </div>
                </div>

                <aside class="rmap-inspector" id="rmapInspector" aria-live="polite" aria-label="Selected result details">
                    ${renderInspectorHtml()}
                </aside>
            </div>
        `;

        if (filtered.length > 0) {
            renderSvgConstellation(layout);
        }
        bindWorkspaceEvents(host);
    }

    function renderEmptyStateHtml() {
        const hasFilters = state.tierFilter !== 'all' || state.minScore > 0 || state.seriesId;
        return `
            <div class="rmap-empty-state">
                <div class="rmap-empty-icon">✦</div>
                <h3>No archival plates match the current Relevance Map filters</h3>
                <p>${hasFilters
                    ? 'Try lowering the minimum relevance threshold, switching to All Tiers, or clearing the series filter.'
                    : 'Try searching for a Sanskrit or English iconographic concept such as Nataraja, Vīṇā, Aruṇa, Sūrya, or Makara-kuṇḍala.'}</p>
                <div class="rmap-empty-actions">
                    ${hasFilters ? '<button type="button" class="rmap-btn rmap-btn-accent" id="rmapEmptyResetFilters">Reset Filters</button>' : ''}
                    <button type="button" class="rmap-btn" id="rmapEmptyListBtn">Return to List View</button>
                </div>
            </div>
        `;
    }

    function findSelectedObject() {
        if (!state.selectedKey) return null;
        for (const it of state.renderedItems) {
            if (it.key === state.selectedKey) return it;
            if (it.kind === 'cluster') {
                const c = it.children.find(ch => `plate_${ch.plate_id}` === state.selectedKey);
                if (c) return { kind: 'plate', key: `plate_${c.plate_id}`, ...c };
            }
        }
        // Fallback: search allNodes
        const pid = state.selectedKey.replace(/^plate_/, '');
        const found = state.allNodes.find(n => n.plate_id === pid);
        return found ? { kind: 'plate', key: `plate_${found.plate_id}`, ...found } : null;
    }

    function openPlateInPopup(plateId, fallbackUrl) {
        if (plateId && typeof window.openArchivalViewerByPlateId === 'function') {
            // Lower map below the Unified Archival Viewer modal (99999) so the plate popup appears cleanly on top;
            // closing the plate viewer reveals this exact Relevance Map underneath!
            if (state.popupOnTop) {
                state.popupOnTop = false;
                const host = document.getElementById('relevanceMapWorkspace');
                if (host) host.classList.remove('rmap-popup-top');
                ensureModalBackdrop(state.isPopupModal && !state.isFullscreen);
            }
            window.openArchivalViewerByPlateId(plateId, 'auto', state.centerLabel || state.query || '');
            return;
        }
        if (fallbackUrl) {
            window.open(fallbackUrl, '_blank', 'noopener,noreferrer');
        }
    }

    function renderInspectorHtml() {
        const sel = findSelectedObject();
        if (!sel) {
            return `
                <div class="rmap-inspector-placeholder">
                    <div class="rmap-eyebrow">NODE INSPECTOR</div>
                    <h4>Select or hover any node</h4>
                    <p>Inspect its study series, calibrated relevance score, match evidence, and approved related terms. Click any plate node to open the complete study at the exact matching plate in a new tab.</p>
                </div>
            `;
        }

        const tMeta = TIER_META[sel.relevance_tier] || TIER_META[4];
        const tCol = tierColor(sel.relevance_tier);

        if (sel.kind === 'cluster') {
            const isExp = state.expandedClusters.has(sel.key);
            return `
                <div class="rmap-inspector-card">
                    <div class="rmap-inspector-eyebrow">${esc(sel.subtitle || sel.series)}</div>
                    <h4 class="rmap-inspector-title">${esc(sel.title)}</h4>
                    <div class="rmap-score-row">
                        <span class="rmap-score-badge" style="border-color:${tCol};color:${tCol}">${sel.relevance_score}%</span>
                        <span class="rmap-tier-tag">${esc(tMeta.full)}</span>
                    </div>
                    <p class="rmap-cluster-meta"><strong>${sel.children.length} matching plates</strong> · Cluster score reflects the highest-scoring plate.</p>
                    <button type="button" class="rmap-btn rmap-btn-accent rmap-full-btn" data-toggle-cluster="${esc(sel.key)}">
                        ${isExp ? 'Collapse Cluster' : 'Expand Matching Plates'}
                    </button>
                    <div class="rmap-cluster-list">
                        ${sel.children.slice(0, 12).map(ch => `
                            <a href="${esc(ch.study_url)}" data-open-plate-id="${esc(ch.plate_id)}" class="rmap-cluster-row">
                                <span class="rmap-cluster-row-score" style="color:${tierColor(ch.relevance_tier)}">${ch.relevance_score}%</span>
                                <span class="rmap-cluster-row-title">${esc(truncateLabel(ch.plate_title, 48))}</span>
                                <span class="rmap-ext-icon" aria-hidden="true">↗</span>
                            </a>
                        `).join('')}
                    </div>
                </div>
            `;
        }

        // Plate node inspector (Section 5 & 10)
        const matchReason = (sel.matched_in && sel.matched_in.length)
            ? `Matched in: ${sel.matched_in.join(' · ')}`
            : (MATCH_TYPE_LABELS[sel.match_type] || 'Archival match');

        const thumbHtml = sel.can_access && sel.thumbnail_url
            ? `<div class="rmap-thumb-wrap"><img src="${esc(sel.thumbnail_url)}" alt="${esc(sel.plate_title)}" loading="lazy"></div>`
            : `<div class="rmap-thumb-locked"><span>🔒 Member-Only Archival Plate</span></div>`;

        const excerptHtml = sel.can_access && sel.matched_excerpt
            ? `<blockquote class="rmap-excerpt">“${esc(sel.matched_excerpt)}”</blockquote>`
            : (!sel.can_access ? `<p class="rmap-locked-note">Sign in with Scholar membership to inspect full plate text and excerpts.</p>` : '');

        const relatedHtml = (sel.related_terms && sel.related_terms.length) ? `
            <div class="rmap-related-block">
                <div class="rmap-related-label">Explore Related Concepts (Re-center Map)</div>
                <div class="rmap-related-chips">
                    ${sel.related_terms.map(rt => `
                        <button type="button" class="rmap-related-chip" data-recenter-tid="${esc(rt.term_id)}" data-recenter-name="${esc(rt.name)}">
                            ${esc(rt.name)}
                        </button>
                    `).join('')}
                </div>
            </div>
        ` : '';

        return `
            <div class="rmap-inspector-card">
                <div class="rmap-inspector-eyebrow">${esc(sel.series)}${sel.study_number ? ' · ' + esc(sel.study_number) : ''}</div>
                <h4 class="rmap-inspector-title">${esc(sel.plate_title)}</h4>
                ${thumbHtml}
                <div class="rmap-score-row">
                    <span class="rmap-score-badge" style="border-color:${tCol};color:${tCol}">${sel.relevance_score}%</span>
                    <span class="rmap-tier-tag">${esc(tMeta.full)}</span>
                </div>
                <div class="rmap-evidence-box">
                    <div class="rmap-evidence-reason">${esc(matchReason)}</div>
                    ${excerptHtml}
                </div>
                <a href="${esc(sel.study_url)}" data-open-plate-id="${esc(sel.plate_id)}" class="rmap-open-study-btn">
                    Open Plate &amp; Study
                </a>
                ${relatedHtml}
            </div>
        `;
    }

    function renderSvgConstellation(layout) {
        const mount = document.getElementById('rmapSvgMount');
        if (!mount) return;
        mount.innerHTML = '';

        const { CX, CY, INNER_R, OUTER_R, SPAN, placed } = layout;
        const svg = svgEl('svg', {
            id: 'rmapSvg',
            class: 'rmap-svg',
            viewBox: '0 0 1000 720',
            role: 'img',
            'aria-label': `Radial relevance constellation centered on ${state.centerLabel || state.query}`
        });

        const viewportG = svgEl('g', {
            id: 'rmapViewportG',
            transform: `translate(${state.panX} ${state.panY}) translate(${CX} ${CY}) scale(${state.zoom}) translate(${-CX} ${-CY})`
        });

        // 1. Subtle concentric relevance zone rings (Tier 1..4)
        const ringThresholds = [
            { r: INNER_R + 0.10 * SPAN, label: 'T1' },
            { r: INNER_R + 0.30 * SPAN, label: 'T2' },
            { r: INNER_R + 0.60 * SPAN, label: 'T3' },
            { r: OUTER_R, label: 'T4' }
        ];
        const ringsG = svgEl('g', { class: 'rmap-rings' });
        const labelAngle = -Math.PI / 4; // Upper-right 45° diagonal (keeps clear of 12 o'clock nodes)
        for (const rt of ringThresholds) {
            ringsG.appendChild(svgEl('circle', {
                cx: CX, cy: CY, r: rt.r.toFixed(1),
                class: 'rmap-ring-circle'
            }));
            const lx = CX + (rt.r + 10) * Math.cos(labelAngle);
            const ly = CY + (rt.r + 10) * Math.sin(labelAngle);
            const lbl = svgEl('text', {
                x: lx.toFixed(1), y: ly.toFixed(1),
                class: 'rmap-ring-label',
                'text-anchor': 'start'
            });
            lbl.textContent = rt.label;
            ringsG.appendChild(lbl);
        }
        viewportG.appendChild(ringsG);

        // 2. Subtle dotted radial spokes from center to each placed node
        const spokesG = svgEl('g', { class: 'rmap-spokes' });
        for (const p of placed) {
            const isSel = state.selectedKey === p.item.key;
            spokesG.appendChild(svgEl('line', {
                x1: CX, y1: CY,
                x2: p.x.toFixed(1), y2: p.y.toFixed(1),
                class: `rmap-spoke${isSel ? ' active' : ''}`,
                stroke: tierColor(p.item.relevance_tier)
            }));
            // Sub-spokes for expanded cluster children
            for (const ec of p.expandedChildren) {
                spokesG.appendChild(svgEl('line', {
                    x1: p.x.toFixed(1), y1: p.y.toFixed(1),
                    x2: ec.x.toFixed(1), y2: ec.y.toFixed(1),
                    class: 'rmap-spoke rmap-sub-spoke',
                    stroke: tierColor(ec.child.relevance_tier)
                }));
            }
        }
        viewportG.appendChild(spokesG);

        // 3. Result nodes (plates and expandable clusters)
        const nodesG = svgEl('g', { class: 'rmap-nodes' });
        for (const p of placed) {
            const it = p.item;
            const col = tierColor(it.relevance_tier);
            const isSel = state.selectedKey === it.key;

            const g = svgEl('g', {
                class: `rmap-node${it.kind === 'cluster' ? ' rmap-cluster-node' : ''}${isSel ? ' selected' : ''}`,
                transform: `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})`,
                tabindex: '0',
                role: 'button',
                'aria-label': `${it.title || it.plate_title}, ${it.relevance_score}% relevance, ${TIER_META[it.relevance_tier].label}${it.kind === 'cluster' ? `, ${it.children.length} matching plates` : ''}`,
                'data-node-key': it.key,
                'data-tier': String(it.relevance_tier || 1)
            });

            // Selection halo
            g.appendChild(svgEl('circle', {
                r: p.nodeR + 6,
                class: 'rmap-node-halo',
                stroke: col
            }));

            // Main node circle
            g.appendChild(svgEl('circle', {
                r: p.nodeR,
                class: 'rmap-node-circle',
                stroke: col
            }));

            // Relevance percentage inside node
            const pctText = svgEl('text', {
                y: it.kind === 'cluster' ? '-1' : '4',
                class: 'rmap-node-pct',
                'text-anchor': 'middle',
                fill: col
            });
            pctText.textContent = `${it.relevance_score}%`;
            g.appendChild(pctText);

            if (it.kind === 'cluster') {
                const cntText = svgEl('text', {
                    y: '12',
                    class: 'rmap-cluster-count',
                    'text-anchor': 'middle'
                });
                cntText.textContent = `${it.children.length} pl.`;
                g.appendChild(cntText);
            }

            // Multi-line wrapped node label positioned outward from center so labels stay crisp & collision-free
            const maxCharsLine = state.zoom < 0.85 ? 12 : 16;
            const nodeLines = wrapSvgLines(cleanShortTitle(it.title || it.plate_title), maxCharsLine, 2);
            const isUpper = p.y < CY - 18;
            const lineH = 13;
            const startY = isUpper
                ? -(p.nodeR + 8 + (nodeLines.length - 1) * lineH)
                : (p.nodeR + 15);
            const lbl = svgEl('text', {
                y: startY,
                class: 'rmap-node-label',
                'text-anchor': 'middle'
            });
            nodeLines.forEach((ln, li) => {
                const ts = svgEl('tspan', { x: '0', dy: li === 0 ? '0' : String(lineH) });
                ts.textContent = ln;
                lbl.appendChild(ts);
            });
            g.appendChild(lbl);

            // Interactions
            g.addEventListener('mouseenter', () => {
                if (!state.isTouchDevice) selectNode(it.key, false);
            });
            g.addEventListener('focus', () => selectNode(it.key, false));
            g.addEventListener('click', (e) => {
                e.stopPropagation();
                if (state.dragMoved) return;
                if (it.kind === 'cluster') {
                    if (state.expandedClusters.has(it.key)) {
                        state.expandedClusters.delete(it.key);
                    } else {
                        state.expandedClusters.add(it.key);
                    }
                    state.selectedKey = it.key;
                    renderWorkspace();
                    return;
                }
                if (state.isTouchDevice && state.selectedKey !== it.key) {
                    // Mobile first tap selects & previews (Section 5)
                    selectNode(it.key, true);
                    return;
                }
                // Desktop click opens plate in the Unified Archival Viewer modal popup (closing returns to exact map state)
                selectNode(it.key, false);
                if (e.metaKey || e.ctrlKey) {
                    window.open(it.study_url, '_blank', 'noopener,noreferrer');
                } else {
                    openPlateInPopup(it.plate_id, it.study_url);
                }
            });
            g.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    g.dispatchEvent(new MouseEvent('click', { bubbles: true }));
                }
            });

            nodesG.appendChild(g);

            // Expanded cluster child plate nodes (Section 6)
            for (const ec of p.expandedChildren) {
                const ch = ec.child;
                const cKey = `plate_${ch.plate_id}`;
                const cCol = tierColor(ch.relevance_tier);
                const cg = svgEl('g', {
                    class: `rmap-node rmap-child-node${state.selectedKey === cKey ? ' selected' : ''}`,
                    transform: `translate(${ec.x.toFixed(1)} ${ec.y.toFixed(1)})`,
                    tabindex: '0',
                    role: 'button',
                    'aria-label': `Plate ${ec.index}: ${ch.plate_title}, ${ch.relevance_score}% relevance`,
                    'data-node-key': cKey
                });
                cg.appendChild(svgEl('circle', { r: ec.nodeR + 4, class: 'rmap-node-halo', stroke: cCol }));
                cg.appendChild(svgEl('circle', { r: ec.nodeR, class: 'rmap-node-circle', stroke: cCol }));
                const ct = svgEl('text', { y: '4', class: 'rmap-child-num', 'text-anchor': 'middle', fill: cCol });
                ct.textContent = String(ec.index);
                cg.appendChild(ct);

                cg.addEventListener('mouseenter', () => {
                    if (!state.isTouchDevice) selectNode(cKey, false);
                });
                cg.addEventListener('focus', () => selectNode(cKey, false));
                cg.addEventListener('click', (e) => {
                    e.stopPropagation();
                    if (state.isTouchDevice && state.selectedKey !== cKey) {
                        selectNode(cKey, true);
                        return;
                    }
                    if (e.metaKey || e.ctrlKey) {
                        window.open(ch.study_url, '_blank', 'noopener,noreferrer');
                    } else {
                        openPlateInPopup(ch.plate_id, ch.study_url);
                    }
                });
                nodesG.appendChild(cg);
            }
        }
        viewportG.appendChild(nodesG);

        // 4. Center Hub Node (Searched Term / Concept — wrapped cleanly inside the gold circle!)
        const centerG = svgEl('g', { class: 'rmap-center-hub', transform: `translate(${CX} ${CY})` });
        centerG.appendChild(svgEl('circle', { r: 62, class: 'rmap-center-glow' }));
        centerG.appendChild(svgEl('circle', { r: 56, class: 'rmap-center-circle' }));

        const centerText = String(state.centerLabel || state.query || 'Archive').trim();
        const centerLines = wrapSvgLines(centerText, 12, 3);
        const cFontSize = centerLines.length === 1 ? 14.5 : (centerLines.length === 2 ? 12.5 : 11);
        const cLineH = centerLines.length === 3 ? 13 : 15;
        const eyebrowY = centerLines.length === 1 ? -14 : (centerLines.length === 2 ? -20 : -24);

        const cEyebrow = svgEl('text', { y: eyebrowY, class: 'rmap-center-eyebrow', 'text-anchor': 'middle' });
        cEyebrow.textContent = 'SEARCH TERM';
        centerG.appendChild(cEyebrow);

        const firstLineY = centerLines.length === 1 ? 8 : (centerLines.length === 2 ? 2 : -5);
        const cLabel = svgEl('text', {
            y: firstLineY,
            class: 'rmap-center-label',
            'text-anchor': 'middle',
            style: `font-size:${cFontSize}px`
        });
        centerLines.forEach((ln, li) => {
            const ts = svgEl('tspan', { x: '0', dy: li === 0 ? '0' : String(cLineH) });
            ts.textContent = ln;
            cLabel.appendChild(ts);
        });
        centerG.appendChild(cLabel);
        viewportG.appendChild(centerG);

        svg.appendChild(viewportG);
        mount.appendChild(svg);

        bindSvgPanZoom(svg, viewportG, CX, CY);
    }

    function selectNode(key, scrollInspector) {
        state.selectedKey = key;
        const svg = document.getElementById('rmapSvg');
        if (svg) {
            svg.querySelectorAll('.rmap-node').forEach(el => {
                el.classList.toggle('selected', el.getAttribute('data-node-key') === key);
            });
        }
        const inspector = document.getElementById('rmapInspector');
        if (inspector) {
            inspector.innerHTML = renderInspectorHtml();
            bindInspectorEvents(inspector);
            if (scrollInspector && window.innerWidth <= 960) {
                inspector.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            }
        }
        const selEl = document.getElementById('rmapInspectSelect');
        if (selEl && selEl.value !== key) selEl.value = key;
    }

    function applyCameraTransform() {
        const g = document.getElementById('rmapViewportG');
        if (g) {
            g.setAttribute('transform', `translate(${state.panX} ${state.panY}) translate(500 360) scale(${state.zoom}) translate(-500 -360)`);
        }
    }

    function bindSvgPanZoom(svg, viewportG, CX, CY) {
        // Only zoom on pinch-to-zoom (ctrlKey on macOS trackpad) or Ctrl/Cmd + scroll;
        // normal two-finger scroll scrolls the page naturally without hijacking!
        svg.addEventListener('wheel', (e) => {
            if (!e.ctrlKey && !e.metaKey) return;
            e.preventDefault();
            const rawFactor = Math.exp(-e.deltaY * 0.004);
            const damped = Math.max(0.94, Math.min(1.06, rawFactor));
            state.zoom = Math.max(0.45, Math.min(3.0, +(state.zoom * damped).toFixed(3)));
            applyCameraTransform();
        }, { passive: false });

        svg.addEventListener('mousedown', (e) => {
            if (e.button !== 0) return;
            state.isDragging = true;
            state.dragMoved = false;
            state.dragStartX = e.clientX;
            state.dragStartY = e.clientY;
            state.panStartX = state.panX;
            state.panStartY = state.panY;
            svg.classList.add('grabbing');
        });

        window.addEventListener('mousemove', (e) => {
            if (!state.isDragging) return;
            const dx = e.clientX - state.dragStartX;
            const dy = e.clientY - state.dragStartY;
            if (Math.hypot(dx, dy) > 4) state.dragMoved = true;
            const rect = svg.getBoundingClientRect();
            const scaleX = 1000 / Math.max(rect.width, 1);
            const scaleY = 720 / Math.max(rect.height, 1);
            state.panX = state.panStartX + dx * scaleX;
            state.panY = state.panStartY + dy * scaleY;
            applyCameraTransform();
        });

        window.addEventListener('mouseup', () => {
            if (state.isDragging) {
                state.isDragging = false;
                svg.classList.remove('grabbing');
                setTimeout(() => { state.dragMoved = false; }, 30);
            }
        });

        // Touch pan + pinch-to-zoom (Section 9)
        svg.addEventListener('touchstart', (e) => {
            if (e.touches.length === 1) {
                state.isDragging = true;
                state.dragMoved = false;
                state.dragStartX = e.touches[0].clientX;
                state.dragStartY = e.touches[0].clientY;
                state.panStartX = state.panX;
                state.panStartY = state.panY;
            } else if (e.touches.length === 2) {
                state.isDragging = false;
                state.pinchDist = Math.hypot(
                    e.touches[0].clientX - e.touches[1].clientX,
                    e.touches[0].clientY - e.touches[1].clientY
                );
            }
        }, { passive: true });

        svg.addEventListener('touchmove', (e) => {
            if (e.touches.length === 1 && state.isDragging) {
                const dx = e.touches[0].clientX - state.dragStartX;
                const dy = e.touches[0].clientY - state.dragStartY;
                if (Math.hypot(dx, dy) > 5) state.dragMoved = true;
                const rect = svg.getBoundingClientRect();
                state.panX = state.panStartX + dx * (1000 / Math.max(rect.width, 1));
                state.panY = state.panStartY + dy * (720 / Math.max(rect.height, 1));
                applyCameraTransform();
            } else if (e.touches.length === 2 && state.pinchDist > 0) {
                e.preventDefault();
                const d = Math.hypot(
                    e.touches[0].clientX - e.touches[1].clientX,
                    e.touches[0].clientY - e.touches[1].clientY
                );
                const ratio = d / state.pinchDist;
                state.zoom = Math.max(0.45, Math.min(3.0, +(state.zoom * ratio).toFixed(3)));
                state.pinchDist = d;
                applyCameraTransform();
            }
        }, { passive: false });

        svg.addEventListener('touchend', () => {
            state.isDragging = false;
            state.pinchDist = 0;
        });
    }

    function bindInspectorEvents(inspector) {
        inspector.querySelectorAll('[data-open-plate-id]').forEach(link => {
            link.addEventListener('click', (e) => {
                if (e.metaKey || e.ctrlKey || e.shiftKey) return; // allow Cmd/Ctrl+click for new tab
                e.preventDefault();
                openPlateInPopup(link.getAttribute('data-open-plate-id'), link.getAttribute('href'));
            });
        });

        inspector.querySelectorAll('[data-toggle-cluster]').forEach(btn => {
            btn.addEventListener('click', () => {
                const k = btn.getAttribute('data-toggle-cluster');
                if (state.expandedClusters.has(k)) state.expandedClusters.delete(k);
                else state.expandedClusters.add(k);
                renderWorkspace();
            });
        });

        inspector.querySelectorAll('[data-recenter-tid]').forEach(btn => {
            btn.addEventListener('click', () => {
                const tid = btn.getAttribute('data-recenter-tid');
                const name = btn.getAttribute('data-recenter-name');
                recenterOnConcept(name, tid);
            });
        });
    }

    function bindWorkspaceEvents(host) {
        const switchList = host.querySelector('#rmapSwitchListBtn');
        if (switchList) switchList.addEventListener('click', () => setViewMode('list'));

        const emptyList = host.querySelector('#rmapEmptyListBtn');
        if (emptyList) emptyList.addEventListener('click', () => setViewMode('list'));

        const closeModalBtn = host.querySelector('#rmapCloseModalBtn');
        if (closeModalBtn) closeModalBtn.addEventListener('click', () => closePopupModal());

        const fsBtn = host.querySelector('#rmapFullscreenBtn');
        if (fsBtn) fsBtn.addEventListener('click', () => {
            state.isFullscreen = !state.isFullscreen;
            document.body.classList.toggle('rmap-body-lock', state.isFullscreen || state.isPopupModal);
            syncHostPlacement(host);
            renderWorkspace();
        });

        host.querySelectorAll('.rmap-tier-pill').forEach(btn => {
            btn.addEventListener('click', () => {
                state.tierFilter = btn.getAttribute('data-tier') || 'all';
                syncUrlState();
                renderWorkspace();
            });
        });

        const slider = host.querySelector('#rmapMinScore');
        if (slider) {
            slider.addEventListener('input', () => {
                state.minScore = parseInt(slider.value, 10) || 0;
                const valEl = host.querySelector('#rmapMinScoreVal');
                if (valEl) valEl.textContent = `${state.minScore}%`;
            });
            slider.addEventListener('change', () => {
                state.minScore = parseInt(slider.value, 10) || 0;
                syncUrlState();
                renderWorkspace();
            });
        }

        const serSel = host.querySelector('#rmapSeriesSelect');
        if (serSel) serSel.addEventListener('change', () => {
            state.seriesId = serSel.value;
            syncUrlState();
            renderWorkspace();
        });

        const grpSel = host.querySelector('#rmapGroupSelect');
        if (grpSel) grpSel.addEventListener('change', () => {
            state.groupBy = grpSel.value;
            state.expandedClusters.clear();
            syncUrlState();
            renderWorkspace();
        });

        const zIn = host.querySelector('#rmapZoomIn');
        if (zIn) zIn.addEventListener('click', () => {
            state.zoom = Math.min(3.0, +(state.zoom * 1.2).toFixed(3));
            applyCameraTransform();
        });
        const zOut = host.querySelector('#rmapZoomOut');
        if (zOut) zOut.addEventListener('click', () => {
            state.zoom = Math.max(0.45, +(state.zoom / 1.2).toFixed(3));
            applyCameraTransform();
        });
        const fitBtn = host.querySelector('#rmapFitBtn');
        if (fitBtn) fitBtn.addEventListener('click', () => {
            state.zoom = 0.94;
            state.panX = 0;
            state.panY = 0;
            applyCameraTransform();
        });
        const resetCam = host.querySelector('#rmapResetCamBtn');
        if (resetCam) resetCam.addEventListener('click', () => {
            state.zoom = 1;
            state.panX = 0;
            state.panY = 0;
            applyCameraTransform();
        });

        const resetFilters = () => {
            state.tierFilter = 'all';
            state.minScore = 0;
            state.seriesId = '';
            state.groupBy = 'auto';
            state.displayLimit = 30;
            syncUrlState();
            renderWorkspace();
        };
        const rfBtn = host.querySelector('#rmapResetFiltersBtn');
        if (rfBtn) rfBtn.addEventListener('click', resetFilters);
        const erfBtn = host.querySelector('#rmapEmptyResetFilters');
        if (erfBtn) erfBtn.addEventListener('click', resetFilters);

        const showMore = host.querySelector('#rmapShowMoreBtn');
        if (showMore) showMore.addEventListener('click', () => {
            state.displayLimit += 30;
            renderWorkspace();
        });
        const quickGrp = host.querySelector('#rmapQuickGroupBtn');
        if (quickGrp) quickGrp.addEventListener('click', () => {
            state.groupBy = 'studies';
            renderWorkspace();
        });

        const inspectSel = host.querySelector('#rmapInspectSelect');
        if (inspectSel) inspectSel.addEventListener('change', () => {
            if (inspectSel.value) selectNode(inspectSel.value, true);
        });

        // Discovery History navigation (Section 10)
        const hBack = host.querySelector('#rmapHistBack');
        if (hBack) hBack.addEventListener('click', () => navigateHistory(state.historyIndex - 1));
        const hFwd = host.querySelector('#rmapHistFwd');
        if (hFwd) hFwd.addEventListener('click', () => navigateHistory(state.historyIndex + 1));
        const hReset = host.querySelector('#rmapHistReset');
        if (hReset) hReset.addEventListener('click', () => {
            if (state.history.length > 0) {
                state.history = [state.history[0]];
                state.historyIndex = 0;
                navigateHistory(0);
            }
        });
        host.querySelectorAll('[data-hist-idx]').forEach(btn => {
            btn.addEventListener('click', () => {
                const idx = parseInt(btn.getAttribute('data-hist-idx'), 10);
                if (!isNaN(idx)) navigateHistory(idx);
            });
        });

        const inspector = host.querySelector('#rmapInspector');
        if (inspector) bindInspectorEvents(inspector);
    }

    // =========================================================================
    // CONCEPT DISCOVERY & VIEW SWITCHING INTEGRATION WITH app.js
    // =========================================================================
    function pushHistory(entry) {
        const cur = state.history[state.historyIndex];
        if (cur && cur.query === entry.query && cur.taxonomyIds === entry.taxonomyIds) return;
        state.history = state.history.slice(0, state.historyIndex + 1);
        state.history.push(entry);
        state.historyIndex = state.history.length - 1;
    }

    async function fetchPopupSearch({ q = '', taxonomyIds = '', label = '', seriesId = '', skipHistoryPush = false } = {}) {
        const params = new URLSearchParams();
        if (q) params.set('q', q);
        if (taxonomyIds) params.set('taxonomy_ids', taxonomyIds);
        if (seriesId) params.set('series_id', String(seriesId));
        try {
            const res = await fetch(`/api/search?${params.toString()}`, { credentials: 'include' });
            if (!res.ok) throw new Error(`Search HTTP ${res.status}`);
            const data = await res.json();
            if (!state.openedAsTagPopup) return; // User closed the popup before fetch completed
            state.allNodes = Array.isArray(data.map_nodes) ? data.map_nodes : [];
            state.query = q || '';
            state.taxonomyIds = taxonomyIds || '';
            state.centerLabel = label || data.center_label || q || 'Archive';
            state.seriesId = seriesId ? String(seriesId) : '';
            state.selectedKey = null;
            state.expandedClusters.clear();
            state.displayLimit = 30;
            state.zoom = 1;
            state.panX = 0;
            state.panY = 0;
            if (!skipHistoryPush && state.centerLabel) {
                pushHistory({
                    label: state.centerLabel,
                    query: state.query,
                    taxonomyIds: state.taxonomyIds,
                    seriesId: state.seriesId
                });
            }
            renderWorkspace();
        } catch (err) {
            if (!state.openedAsTagPopup) return;
            state.allNodes = [];
            renderWorkspace();
        }
    }

    async function recenterOnConcept(label, termId) {
        state.query = termId ? '' : (label || '');
        state.taxonomyIds = termId || '';
        state.centerLabel = label || '';
        state.selectedKey = null;
        state.expandedClusters.clear();
        state.zoom = 1;
        state.panX = 0;
        state.panY = 0;
        pushHistory({ label: label || termId, query: state.query, taxonomyIds: state.taxonomyIds, seriesId: state.seriesId });
        if (state.openedAsTagPopup) {
            await fetchPopupSearch({
                q: state.query,
                taxonomyIds: state.taxonomyIds,
                label: state.centerLabel,
                skipHistoryPush: true
            });
            return;
        }
        syncUrlState();
        if (typeof window.__runRelevanceMapSearch === 'function') {
            await window.__runRelevanceMapSearch({
                q: state.query,
                taxonomyIds: state.taxonomyIds,
                label: state.centerLabel,
                openAsMap: true
            });
        }
    }

    async function navigateHistory(idx) {
        if (idx < 0 || idx >= state.history.length) return;
        state.historyIndex = idx;
        const h = state.history[idx];
        state.query = h.query || '';
        state.taxonomyIds = h.taxonomyIds || '';
        state.centerLabel = h.label || '';
        state.selectedKey = null;
        state.expandedClusters.clear();
        if (state.openedAsTagPopup) {
            await fetchPopupSearch({
                q: state.query,
                taxonomyIds: state.taxonomyIds,
                label: state.centerLabel,
                seriesId: h.seriesId || '',
                skipHistoryPush: true
            });
            return;
        }
        syncUrlState();
        if (typeof window.__runRelevanceMapSearch === 'function') {
            await window.__runRelevanceMapSearch({
                q: state.query,
                taxonomyIds: state.taxonomyIds,
                label: state.centerLabel,
                openAsMap: true,
                skipHistoryPush: true
            });
        }
    }

    function syncUrlState() {
        if (state.openedAsTagPopup) return;
        try {
            const url = new URL(window.location.href);
            if (state.active) {
                url.searchParams.set('view', 'map');
                if (state.query) url.searchParams.set('q', state.query); else url.searchParams.delete('q');
                if (state.taxonomyIds) url.searchParams.set('taxonomy_ids', state.taxonomyIds); else url.searchParams.delete('taxonomy_ids');
                if (state.centerLabel && state.taxonomyIds) url.searchParams.set('label', state.centerLabel); else url.searchParams.delete('label');
                if (state.tierFilter !== 'all') url.searchParams.set('tier', state.tierFilter); else url.searchParams.delete('tier');
                if (state.minScore > 0) url.searchParams.set('min_score', String(state.minScore)); else url.searchParams.delete('min_score');
                if (state.groupBy !== 'auto') url.searchParams.set('group_by', state.groupBy); else url.searchParams.delete('group_by');
            } else {
                url.searchParams.delete('view');
                url.searchParams.delete('tier');
                url.searchParams.delete('min_score');
                url.searchParams.delete('group_by');
            }
            window.history.replaceState({}, '', url.toString());
        } catch (_) {}
    }

    function setViewMode(mode) {
        const isMap = mode === 'map';
        state.active = isMap;
        const host = ensureMapContainer();
        const listGrid = document.getElementById('scholarResultsContainer');

        // Sync ALL view-switcher buttons (both beside "Search the Archives" and in Search Results header)
        document.querySelectorAll('[data-view-mode="list"]').forEach(btn => {
            btn.classList.toggle('active', !isMap);
            btn.setAttribute('aria-pressed', String(!isMap));
        });
        document.querySelectorAll('[data-view-mode="map"]').forEach(btn => {
            btn.classList.toggle('active', isMap);
            btn.setAttribute('aria-pressed', String(isMap));
        });

        const hasLoadedSearch = state.allNodes.length > 0 || Boolean(state.query || state.taxonomyIds);
        if (listGrid) {
            listGrid.classList.toggle('hidden', isMap && hasLoadedSearch);
            listGrid.style.display = (isMap && hasLoadedSearch) ? 'none' : '';
        }
        if (host) host.classList.toggle('hidden', !(isMap && hasLoadedSearch));

        if (!isMap && (state.isFullscreen || state.isPopupModal || state.popupOnTop)) {
            state.isFullscreen = false;
            state.isPopupModal = false;
            state.popupOnTop = false;
            document.body.classList.remove('rmap-body-lock');
            ensureModalBackdrop(false);
            syncHostPlacement(host);
            if (typeof window.closeArchivalViewer === 'function') window.closeArchivalViewer();
        }
        if (hasLoadedSearch) syncUrlState();
        if (isMap) {
            const ac = document.getElementById('autocompleteDropdown') || document.getElementById('searchAutocompleteDropdown');
            if (ac) ac.style.display = 'none';
            if (hasLoadedSearch) {
                renderWorkspace();
            } else {
                // If user already typed a query in the box before toggling to Relevance Map, execute it right away
                const input = document.getElementById('scholarSearchInput');
                if (input && input.value.trim() && typeof window.__runRelevanceMapSearch === 'function') {
                    window.__runRelevanceMapSearch({ q: input.value.trim(), openAsMap: true });
                }
            }
        }
    }

    function updateFromSearchResponse(data, opts = {}) {
        state.allNodes = Array.isArray(data.map_nodes) ? data.map_nodes : [];
        state.query = opts.query !== undefined ? opts.query : (data.query || '');
        state.taxonomyIds = opts.taxonomyIds !== undefined ? opts.taxonomyIds : '';
        state.centerLabel = opts.label || data.center_label || state.query || 'Archive';
        state.seriesId = opts.seriesId !== undefined ? String(opts.seriesId || '') : '';
        state.selectedKey = null;
        state.expandedClusters.clear();
        state.displayLimit = 30;
        state.zoom = 1;
        state.panX = 0;
        state.panY = 0;

        if (!opts.skipHistoryPush && state.centerLabel) {
            pushHistory({
                label: state.centerLabel,
                query: state.query,
                taxonomyIds: state.taxonomyIds,
                seriesId: state.seriesId
            });
        }

        if (opts.openAsMap || state.active) {
            setViewMode('map');
        }
    }

    function restoreFiltersFromUrl() {
        const p = new URLSearchParams(window.location.search);
        if (p.get('tier')) state.tierFilter = p.get('tier');
        if (p.get('min_score')) state.minScore = parseInt(p.get('min_score'), 10) || 0;
        if (p.get('group_by')) state.groupBy = p.get('group_by');
    }

    async function openTagInPopup(tagName, explicitTermId) {
        await ensureTaxonomyLookup();
        const tid = explicitTermId || resolveTagTermId(tagName);
        if (!state.openedAsTagPopup) {
            state.savedInlineState = {
                active: state.active,
                allNodes: state.allNodes.slice(),
                query: state.query,
                taxonomyIds: state.taxonomyIds,
                centerLabel: state.centerLabel,
                seriesId: state.seriesId,
                tierFilter: state.tierFilter,
                minScore: state.minScore,
                groupBy: state.groupBy,
                displayLimit: state.displayLimit,
                history: state.history.slice(),
                historyIndex: state.historyIndex,
                selectedKey: state.selectedKey
            };
        }
        state.openedAsTagPopup = true;
        state.active = true;
        state.isPopupModal = true;
        state.isFullscreen = false;
        state.popupOnTop = true;
        state.history = [];
        state.historyIndex = -1;
        state.tierFilter = 'all';
        state.minScore = 0;
        state.groupBy = 'auto';
        state.seriesId = '';
        document.body.classList.add('rmap-body-lock');
        const host = ensureMapContainer();
        if (host) {
            host.className = 'rmap-workspace rmap-popup-modal rmap-popup-top';
            host.innerHTML = `
                <div class="rmap-header">
                    <div class="rmap-title-block">
                        <div class="rmap-eyebrow">VISUAL SEARCH &amp; RELEVANCE MAP</div>
                        <div class="rmap-subtitle"><span class="rmap-term-chip">${esc(tagName || tid || 'Loading…')}</span></div>
                    </div>
                    <div class="rmap-header-actions">
                        <button type="button" class="rmap-btn rmap-btn-accent" id="rmapLoadingCloseBtn">✕ Close</button>
                    </div>
                </div>
                <div class="rmap-empty-state">
                    <div class="rmap-empty-icon">✦</div>
                    <h3>Mapping Archival Constellation…</h3>
                    <p>Retrieving cross-series iconographic matches for <strong>${esc(tagName || tid)}</strong>.</p>
                </div>
            `;
            const closeBtn = host.querySelector('#rmapLoadingCloseBtn');
            if (closeBtn) closeBtn.addEventListener('click', () => closePopupModal());
        }
        await fetchPopupSearch({
            q: tid ? '' : (tagName || ''),
            taxonomyIds: tid || '',
            label: tagName || tid || ''
        });
    }

    // Keyboard Escape exits fullscreen / framed popup modal
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && (state.isFullscreen || state.isPopupModal || state.popupOnTop)) {
            closePopupModal();
        }
    });

    // Expose clean public API for app.js
    window.RelevanceMap = {
        ensureTaxonomyLookup,
        resolveTagTermId,
        buildTagMapUrl,
        setViewMode,
        updateFromSearchResponse,
        restoreFiltersFromUrl,
        recenterOnConcept,
        openTagInPopup,
        isActive: () => state.active
    };

    // Preload taxonomy lookup in background
    ensureTaxonomyLookup();
})();
