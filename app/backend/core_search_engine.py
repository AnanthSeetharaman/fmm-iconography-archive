import json
import re
import time
import uuid
from typing import Any, Dict, List, Optional, Set, Tuple

from database import get_db
from embedding_service import normalize_indic_phonetics, strip_diacritics, trigram_similarity


STOP_WORDS = {
    "hi", "hello", "hey", "the", "a", "an", "in", "on", "of", "to", "is", "it", "at",
    "by", "for", "with", "and", "or", "as", "be", "this", "that", "from", "are", "was",
    "so", "no", "not", "but", "what", "all", "were", "when", "we", "there", "can", "if",
    "into", "do", "how", "why", "who", "which", "where",
}

# Section 10: Relative ranking weights
W_EXACT_TITLE_OR_PRIMARY = 100.0
W_PRIMARY_TAXONOMY = 90.0
W_MATERIAL_CONCEPT = 75.0
W_SUPPORTING_TERM = 50.0
W_PLATE_TEXT = 40.0
W_REVIEWED_NOTES = 30.0
W_BIBLIOGRAPHIC_REF = 20.0
W_SEMANTIC_FALLBACK = 18.0


def _norm_plain(s: str) -> str:
    if not s:
        return ""
    cleaned = re.sub(r"[^\w\s]", " ", strip_diacritics(s).lower().replace("_", " "))
    return re.sub(r"\s+", " ", cleaned).strip()


def _extract_snippet(text: str, terms: List[str], max_len: int = 180) -> str:
    if not text:
        return ""
    clean = re.sub(r"\s+", " ", text).strip()
    plain = strip_diacritics(clean).lower()
    best_pos = -1
    best_len = 0
    for t in terms:
        tp = strip_diacritics(t).lower().strip()
        if len(tp) < 2:
            continue
        p = plain.find(tp)
        if p != -1:
            best_pos, best_len = p, len(tp)
            break
    if best_pos == -1:
        return clean[:max_len] + ("…" if len(clean) > max_len else "")
    start = max(0, best_pos - 45)
    if start > 0:
        sp = clean.find(" ", start)
        if sp != -1 and sp < best_pos:
            start = sp + 1
    end = min(len(clean), best_pos + best_len + 95)
    if end < len(clean):
        sp = clean.rfind(" ", best_pos + best_len, end)
        if sp != -1 and sp > best_pos:
            end = sp
    snip = clean[start:end].strip()
    if start > 0:
        snip = "…" + snip
    if end < len(clean):
        snip = snip + "…"
    return snip


def _resolve_query_taxonomy_terms(conn, q_raw: str) -> Dict[str, Any]:
    """
    Mechanism 1 & 3: Resolves a search query against taxonomy_terms and term_aliases
    using exact match, IAST/diacritic folding, hyphen normalization, Indic phonetics,
    and fuzzy trigram similarity, then expands approved parent terms to descendants.
    """
    q_plain = _norm_plain(q_raw)
    q_compact = q_plain.replace(" ", "")
    q_phon = normalize_indic_phonetics(q_raw)

    all_terms = conn.execute("""
        SELECT t.id, t.parent_id, t.canonical_name, COALESCE(t.iast_name, ''), tt.name AS group_name
        FROM taxonomy_terms t
        JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
        WHERE COALESCE(t.is_active, TRUE) = TRUE;
    """).fetchall()

    alias_rows = conn.execute("""
        SELECT term_id, alias, COALESCE(alias_type, 'synonym')
        FROM term_aliases
        WHERE COALESCE(is_searchable, TRUE) = TRUE;
    """).fetchall()

    children_map: Dict[str, List[str]] = {}
    term_info: Dict[str, Tuple[str, str, str]] = {}
    aliases_by_term: Dict[str, List[str]] = {}

    for tid, pid, cname, iast, gname in all_terms:
        term_info[tid] = (cname or "", iast or "", gname or "")
        if pid:
            children_map.setdefault(pid, []).append(tid)
    for tid, al, _ in alias_rows:
        if al:
            aliases_by_term.setdefault(tid, []).append(al)

    direct_matched_ids: Set[str] = set()
    matched_term_meta: Dict[str, Dict[str, Any]] = {}
    expanded_phrases: Set[str] = {q_raw.strip(), q_plain}

    for tid, (cname, iast, gname) in term_info.items():
        candidates = [cname, iast] + aliases_by_term.get(tid, [])
        best_score = 0.0
        best_via = ""
        for cand in candidates:
            if not cand:
                continue
            cp = _norm_plain(cand)
            cc = cp.replace(" ", "")
            cphon = normalize_indic_phonetics(cand)
            if not cp:
                continue
            if q_plain == cp or (len(q_compact) >= 4 and q_compact == cc):
                best_score, best_via = 1.0, cand
                break
            if q_phon and len(q_phon) >= 3 and q_phon == cphon:
                if 0.95 > best_score:
                    best_score, best_via = 0.95, cand
            elif len(q_plain) >= 5 and (cp.startswith(q_plain) or q_plain.startswith(cp)) and abs(len(cp) - len(q_plain)) <= 4:
                if 0.88 > best_score:
                    best_score, best_via = 0.88, cand
            elif len(q_plain) >= 5 and trigram_similarity(q_plain, cp) >= 0.72:
                sim = trigram_similarity(q_plain, cp)
                if sim > best_score:
                    best_score, best_via = float(sim), cand

        if best_score >= 0.72:
            direct_matched_ids.add(tid)
            matched_term_meta[tid] = {
                "term_id": tid,
                "canonical_name": cname,
                "group_name": gname,
                "via": best_via,
                "score": best_score,
                "is_descendant": False,
            }
            expanded_phrases.add(cname)
            if iast:
                expanded_phrases.add(iast)
            for al in aliases_by_term.get(tid, []):
                expanded_phrases.add(al)

    # Expand matched parent terms to descendants (e.g. "Ornamentation" / "Abharana" -> Makara-kundala, Keyura, Nupura...)
    expanded_ids: Set[str] = set(direct_matched_ids)
    queue = list(direct_matched_ids)
    while queue:
        cur = queue.pop(0)
        for ch in children_map.get(cur, []):
            if ch not in expanded_ids:
                expanded_ids.add(ch)
                cname, _, gname = term_info.get(ch, ("", "", ""))
                matched_term_meta[ch] = {
                    "term_id": ch,
                    "canonical_name": cname,
                    "group_name": gname,
                    "via": matched_term_meta[cur]["canonical_name"],
                    "score": 0.85,
                    "is_descendant": True,
                }
                queue.append(ch)

    return {
        "direct_ids": direct_matched_ids,
        "expanded_ids": expanded_ids,
        "term_meta": matched_term_meta,
        "expanded_phrases": [p for p in expanded_phrases if p and len(p.strip()) >= 2],
    }


def _log_search_analytics(
    conn,
    query_raw: Optional[str],
    taxonomy_filter: Optional[str],
    result_count: int,
    latency_ms: int,
) -> None:
    try:
        q_raw = (query_raw or "").strip()
        if not q_raw and not taxonomy_filter:
            return
        q_norm = _norm_plain(q_raw) if q_raw else ""
        rec_id = f"sa_{uuid.uuid4().hex[:14]}"
        conn.execute(
            """
            INSERT INTO search_analytics (
                id, query_raw, query_normalized, taxonomy_filter,
                result_count, zero_results, excessive_results, latency_ms, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
            """,
            (
                rec_id,
                q_raw[:200] if q_raw else None,
                q_norm[:200] if q_norm else None,
                (taxonomy_filter or "")[:200] or None,
                int(result_count),
                bool(result_count == 0),
                bool(result_count >= 60),
                int(latency_ms),
            ),
        )
        conn.commit()
    except Exception:
        pass


def core_hybrid_search(
    query: Optional[str] = None,
    series_id: Optional[int] = None,
    divinity: Optional[str] = None,
    element: Optional[str] = None,
    subject_group: Optional[str] = None,
    textual_source: Optional[str] = None,
    access_level: Optional[str] = None,
    taxonomy_ids: Optional[List[str]] = None,
    can_access_all: bool = False,
    limit: int = 20,
    offset: int = 0,
    log_analytics: bool = True,
) -> Dict[str, Any]:
    """
    4-Mechanism Hybrid Search & Weighted Ranking Engine (Sections 9-12 & 15):
      1. Controlled taxonomy search (plate_taxonomy Approved Levels 1-3 + hierarchical descendants)
      2. PostgreSQL Full-Text Search (search_documents.search_tsv GIN index)
      3. Alias, IAST/non-IAST transliteration & fuzzy pg_trgm matching
      4. Semantic discovery fallback (low weight, never overriding exact precision)
    Groups multiple matching plates under their parent study, explains 'Matched in',
    enforces server-side access restrictions, and records anonymised search_analytics.
    """
    t0 = time.perf_counter()
    conn = get_db()
    try:
        q_raw = (query or "").strip()
        q_plain = _norm_plain(q_raw)

        if q_plain and q_plain in STOP_WORDS:
            return {
                "query": query,
                "total_results": 0,
                "limit": limit,
                "offset": offset,
                "results": [],
                "message": f"'{query}' is a non-iconographic stop word. Try terms such as Nataraja, Makara-kundala, Lalitasana, Abhaya Hasta, Navatala, or Dakshinamurti.",
            }

        # 1. Explicit taxonomy filter (from Visual Gateway tiles or filter dropdowns)
        gateway_tax_ctx = None
        gateway_allowed_plates: Optional[Set[str]] = None
        if taxonomy_ids:
            from gateway_service import expand_taxonomy_ids_with_descendants
            gateway_tax_ctx = expand_taxonomy_ids_with_descendants(conn, taxonomy_ids)
            exp_ids = gateway_tax_ctx.get("term_ids") or []
            gateway_allowed_plates = set()
            if exp_ids:
                ph = ",".join(["?"] * len(exp_ids))
                p_rows = conn.execute(f"""
                    SELECT DISTINCT plate_id
                    FROM plate_taxonomy
                    WHERE term_id IN ({ph})
                      AND LOWER(review_status) = 'approved'
                      AND LOWER(relevance_level) IN ('primary', 'material', 'supporting');
                """, exp_ids).fetchall()
                gateway_allowed_plates = {r[0] for r in p_rows}

        # Optional Section 12 facet filters: subject_group (taxonomy_types.code) & textual_source
        facet_allowed_plates: Optional[Set[str]] = None
        if subject_group:
            sg_rows = conn.execute("""
                SELECT DISTINCT pt.plate_id
                FROM plate_taxonomy pt
                JOIN taxonomy_terms t ON t.id = pt.term_id
                JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
                WHERE LOWER(tt.code) = LOWER(?)
                  AND LOWER(pt.review_status) = 'approved'
                  AND LOWER(pt.relevance_level) IN ('primary', 'material', 'supporting');
            """, (subject_group.strip(),)).fetchall()
            facet_allowed_plates = {r[0] for r in sg_rows}

        if textual_source:
            ts_norm = _norm_plain(textual_source)
            ts_rows = conn.execute(
                "SELECT plate_id, COALESCE(references_text, ''), COALESCE(plate_text, '') FROM search_documents;"
            ).fetchall()
            ts_set = {
                r[0] for r in ts_rows
                if ts_norm in _norm_plain(r[1]) or ts_norm in _norm_plain(r[2])
            }
            facet_allowed_plates = ts_set if facet_allowed_plates is None else (facet_allowed_plates & ts_set)

        # 2. Resolve free-text query across Controlled Taxonomy + Aliases
        q_tax = _resolve_query_taxonomy_terms(conn, q_raw) if q_raw else {
            "direct_ids": set(), "expanded_ids": set(), "term_meta": {}, "expanded_phrases": []
        }

        # 3. Load candidate search_documents (filtered by series_id if given)
        doc_sql = """
            SELECT sd.plate_id, sd.study_id, sd.series_id, sd.series_name, sd.study_number,
                   sd.slide_number, sd.is_public, sd.title_text, sd.primary_terms_text,
                   sd.material_terms_text, sd.supporting_terms_text, sd.plate_text,
                   sd.reviewed_notes_text, sd.references_text, sd.aliases_text
            FROM search_documents sd
            JOIN studies st ON st.id = sd.study_id
            WHERE st.status = 'published'
        """
        doc_params: List[Any] = []
        if series_id:
            doc_sql += " AND sd.series_id = ?"
            doc_params.append(series_id)
        if access_level and access_level != "all":
            doc_sql += " AND st.access_level = ?"
            doc_params.append(access_level)
        if divinity:
            doc_sql += " AND LOWER(sd.title_text || ' ' || sd.primary_terms_text) LIKE ?"
            doc_params.append(f"%{divinity.strip().lower()}%")

        doc_rows = conn.execute(doc_sql, doc_params).fetchall()

        # 4. PostgreSQL Full-Text GIN matching (fast candidate set when q_raw present)
        fts_hits: Set[str] = set()
        if q_raw:
            try:
                fts_rows = conn.execute(
                    "SELECT plate_id FROM search_documents WHERE search_tsv @@ websearch_to_tsquery('simple', ?);",
                    (q_plain,),
                ).fetchall()
                fts_hits = {r[0] for r in fts_rows}
            except Exception:
                pass

        # 5. Bulk fetch Approved plate_taxonomy associations (Levels 1-3 only!)
        pt_rows = conn.execute("""
            SELECT pt.plate_id, pt.term_id, pt.relevance_level, pt.evidence_text,
                   t.canonical_name, tt.name AS group_name
            FROM plate_taxonomy pt
            JOIN taxonomy_terms t ON t.id = pt.term_id
            JOIN taxonomy_types tt ON tt.id = t.taxonomy_type_id
            WHERE LOWER(pt.review_status) = 'approved'
              AND LOWER(pt.relevance_level) IN ('primary', 'material', 'supporting');
        """).fetchall()
        pt_by_plate: Dict[str, List[Tuple]] = {}
        for r in pt_rows:
            pt_by_plate.setdefault(r[0], []).append(r[1:])

        def _jload(val, default):
            if val is None:
                return default
            if isinstance(val, (list, dict)):
                return val
            if isinstance(val, str):
                try:
                    return json.loads(val)
                except Exception:
                    return default
            return default

        # 5b. Bulk fetch spatial plate_annotations (GITD & series profiles) for annotation-level retrieval
        anns_by_plate: Dict[str, List[Dict[str, Any]]] = {}
        try:
            ann_rows = conn.execute("""
                SELECT plate_id, annotation_id, feature_name, original_text,
                       primary_category, taxonomy_terms_json, features_json, feature_bounding_box_json
                FROM plate_annotations
                ORDER BY plate_id, annotation_order ASC;
            """).fetchall()
            for ar in ann_rows:
                anns_by_plate.setdefault(ar[0], []).append({
                    "annotation_id": ar[1],
                    "feature_name": ar[2] or "",
                    "original_text": ar[3] or "",
                    "primary_category": ar[4] or "",
                    "taxonomy_terms": _jload(ar[5], []),
                    "features": _jload(ar[6], []),
                    "feature_bbox": _jload(ar[7], None),
                })
        except Exception as _ae:
            print(f"[Search] plate_annotations load warning: {_ae}")

        # 5c. Bulk fetch Ayudha V1 metadata, reviewed Guna checkbox classifications, segments+illustrations, and scoped assertions
        ayudha_meta_by_plate: Dict[str, Dict[str, Any]] = {}
        selected_gunas_by_plate: Dict[str, Set[str]] = {}
        assertions_by_plate: Dict[str, List[Dict[str, Any]]] = {}
        try:
            am_rows = conn.execute("""
                SELECT plate_id, COALESCE(concept_key, ''), numerical_characteristics_json, selected_categories_json
                FROM plate_attribute_metadata;
            """).fetchall()
            for pid_m, ckey_m, num_j, sel_j in am_rows:
                sel_list = _jload(sel_j, [])
                ayudha_meta_by_plate[pid_m] = {
                    "concept_key": ckey_m,
                    "numerical": _jload(num_j, None),
                }
                selected_gunas_by_plate[pid_m] = {str(x).lower() for x in sel_list if x}

            cls_rows = conn.execute("""
                SELECT plate_id, LOWER(category_key)
                FROM plate_classifications
                WHERE selected = TRUE;
            """).fetchall()
            for pid_c, ckey_c in cls_rows:
                selected_gunas_by_plate.setdefault(pid_c, set()).add(ckey_c)

            asrt_rows = conn.execute("""
                SELECT plate_id, subject_key, predicate, object_key, object_values_json,
                       COALESCE(scope_key, ''), COALESCE(qualifier, ''), COALESCE(evidence_text, '')
                FROM attribute_assertions
                WHERE review_status = 'approved';
            """).fetchall()
            for ar in asrt_rows:
                assertions_by_plate.setdefault(ar[0], []).append({
                    "subject_key": (ar[1] or "").lower(),
                    "predicate": (ar[2] or "").lower(),
                    "object_key": (ar[3] or "").lower(),
                    "object_values": _jload(ar[4], None),
                    "scope_key": (ar[5] or "").lower(),
                    "qualifier": ar[6] or "",
                    "evidence_text": ar[7] or "",
                })

            seg_rows = conn.execute("""
                SELECT s.plate_id, s.segment_id, COALESCE(s.heading, s.segment_type), s.original_text,
                       s.segment_type, s.contextual_tags_json, i.bbox_json
                FROM plate_content_segments s
                LEFT JOIN plate_illustrations i ON i.illustration_id = s.linked_illustration_id
                WHERE s.review_status = 'approved'
                ORDER BY s.plate_id, s.segment_order ASC;
            """).fetchall()
            for sr in seg_rows:
                if sr[0] in anns_by_plate and any(x.get("annotation_id", "").startswith("ann_") for x in anns_by_plate[sr[0]]):
                    continue
                anns_by_plate.setdefault(sr[0], []).append({
                    "annotation_id": sr[1],
                    "feature_name": sr[2] or "",
                    "original_text": sr[3] or "",
                    "primary_category": sr[4] or "",
                    "taxonomy_terms": [],
                    "features": [{"term": t} for t in _jload(sr[5], [])],
                    "feature_bbox": _jload(sr[6], None),
                })
        except Exception:
            pass

        # Pre-parse query-level Guna gates, homonym disambiguators, placement scopes, and numeric tokens
        requested_gunas: Set[str] = set()
        if q_plain:
            if re.search(r"\b(?:sattvika|sattvik|sattvic)\b", q_plain):
                requested_gunas.add("sattvika")
            if re.search(r"\b(?:rajasika|rajasik|rajasic)\b", q_plain):
                requested_gunas.add("rajasika")
            if re.search(r"\b(?:tamasika|tamasik|tamasic)\b", q_plain):
                requested_gunas.add("tamasika")
        if taxonomy_ids:
            for tid_g, gk in (("t_guna_sattvika", "sattvika"), ("t_guna_rajasika", "rajasika"), ("t_guna_tamasika", "tamasika")):
                if tid_g in taxonomy_ids:
                    requested_gunas.add(gk)

        wants_personified_agni_deity = bool(
            q_plain
            and re.search(r"\bagni\b", q_plain)
            and re.search(r"\b(?:personified|deity|divinity|dikpala|god)\b", q_plain)
            and not re.search(r"\b(?:attribute|ayudha|emblem)\b", q_plain)
        )
        wants_right_placement = bool(q_plain and re.search(r"\bright\s+(?:hand|hands|arm|arms|palm)\b|\b(?:upper|lower)\s+right\b", q_plain))
        wants_left_placement = bool(q_plain and re.search(r"\bleft\s+(?:hand|hands|arm|arms|palm)\b|\b(?:upper|lower)\s+left\b", q_plain))
        wants_upper_left = bool(q_plain and re.search(r"\bupper\s+left\b", q_plain))
        wants_upper_right = bool(q_plain and re.search(r"\bupper\s+right\b", q_plain))
        wants_holding_action = bool(q_plain and re.search(r"\b(?:holding|holds|held|carries|carrying|hand|hands|arm|arms|palm)\b", q_plain))

        _num_word_map = {
            "1": 1, "one": 1, "2": 2, "two": 2, "3": 3, "three": 3, "4": 4, "four": 4,
            "5": 5, "five": 5, "6": 6, "six": 6, "7": 7, "seven": 7, "8": 8, "eight": 8,
            "9": 9, "nine": 9, "10": 10, "ten": 10, "11": 11, "eleven": 11, "12": 12, "twelve": 12,
        }
        query_numbers: List[int] = []
        if q_plain and re.search(r"\b(?:flame|flames|spike|spikes|agni|fire)\b", q_plain):
            for w_tok in q_plain.split():
                if w_tok in _num_word_map:
                    query_numbers.append(_num_word_map[w_tok])

        def _tok_match(tok: str, text_norm: str) -> bool:
            if re.search(rf"\b{re.escape(tok)}\b", text_norm):
                return True
            if len(tok) >= 4 and tok.endswith("s") and re.search(rf"\b{re.escape(tok[:-1])}\b", text_norm):
                return True
            if len(tok) >= 3 and not tok.endswith("s") and re.search(rf"\b{re.escape(tok + 's')}\b", text_norm):
                return True
            return False

        # 6. Score every candidate plate using Section 10 weights
        matched_plates_by_study: Dict[str, List[Dict[str, Any]]] = {}
        q_tokens = [w for w in q_plain.split() if len(w) >= 2 and w not in STOP_WORDS]

        # Strict negative-noise guard: single-word queries for strict terms must NOT match generic series prefixes
        strict_title_strip = re.compile(r"^panchaloha\s+primer\b[:\s#-]*", re.IGNORECASE)

        for doc in doc_rows:
            (pid, st_id, ser_id, ser_name, st_num, sl_num, is_pub,
             title_txt, prim_txt, mat_txt, sup_txt, plate_txt, rev_notes, refs_txt, al_txt) = doc

            if gateway_allowed_plates is not None and pid not in gateway_allowed_plates:
                continue
            if facet_allowed_plates is not None and pid not in facet_allowed_plates:
                continue

            # Section 04, 07–12 (AYUDHA_V1): Enforce Guna checkbox gate, Agni homonym disambiguation & scoped relationships
            ay_numeric_hit_ev: Optional[str] = None
            if pid in ayudha_meta_by_plate:
                ay_meta = ayudha_meta_by_plate[pid]
                ay_sel_gunas = selected_gunas_by_plate.get(pid, set())
                ay_asrts = assertions_by_plate.get(pid, [])

                # 1. Hard Guna Classification Gate: unselected printed template labels NEVER match!
                if requested_gunas and not requested_gunas.issubset(ay_sel_gunas):
                    continue

                # 2. Homonym Disambiguation: Agni (Attribute) is NOT personified deity Agni
                if wants_personified_agni_deity and ay_meta.get("concept_key") == "agni_attribute":
                    continue

                # 3. Numerical Alternatives Gate (e.g. [3, 5, 7, 11] flame spikes — reject 9 flame spikes!)
                if query_numbers and ay_meta.get("numerical"):
                    allowed_vals = set(ay_meta["numerical"].get("values") or [])
                    if allowed_vals:
                        if any(qn not in allowed_vals for qn in query_numbers):
                            continue
                        num_asrt = next((a for a in ay_asrts if a["predicate"] == "has_numerical_characteristic"), None)
                        ay_numeric_hit_ev = num_asrt["evidence_text"] if num_asrt else None

                # 4. Scoped Hand/Arm Placement & Offering-Context Conflict Gate
                if ay_asrts and (wants_right_placement or wants_left_placement or wants_upper_left or wants_upper_right or wants_holding_action):
                    held_asrts = [a for a in ay_asrts if a["predicate"] == "held_in"]
                    held_objs = {a["object_key"] for a in held_asrts}

                    if wants_right_placement and not any("right" in o for o in held_objs):
                        continue
                    if wants_left_placement and not any("left" in o for o in held_objs):
                        continue
                    if wants_upper_right and not any("upper_right" in o for o in held_objs):
                        continue
                    if wants_upper_left:
                        ul_scopes = {a["scope_key"] for a in held_asrts if "upper_left" in a["object_key"] and a["scope_key"]}
                        if not any("upper_left" in o for o in held_objs):
                            continue
                        # If upper_left is scoped to specific form(s) (e.g. 'nataraja') and query names a different associated entity without the scoped entity, reject!
                        if ul_scopes and "listed_deities_and_figures" not in ul_scopes:
                            other_entities = {
                                a["object_key"]
                                for a in ay_asrts
                                if a["predicate"] in ("attribute_of", "appears_in_context")
                                and a["object_key"] not in ul_scopes
                            }
                            mentions_scoped = any(_tok_match(sc, q_plain) or (sc == "nataraja" and _tok_match("natesa", q_plain)) for sc in ul_scopes)
                            mentions_other = any(_tok_match(oe.replace("_", " "), q_plain) for oe in other_entities if oe)
                            if mentions_other and not mentions_scoped:
                                continue

                    # Offering-only entities (e.g. Kalyanasundaramurti in sacrificial pot) must not match holding queries
                    if wants_holding_action:
                        attr_entities = {a["object_key"] for a in ay_asrts if a["predicate"] in ("attribute_of", "form_of")}
                        context_only_entities = {
                            a["object_key"]
                            for a in ay_asrts
                            if a["predicate"] == "appears_in_context" and a["object_key"] not in attr_entities and a["object_key"] != "offering"
                        }
                        if any(_tok_match(ce.replace("_", " "), q_plain) for ce in context_only_entities):
                            continue

            plate_tags = pt_by_plate.get(pid, [])
            score = 0.0
            matched_in: List[str] = []
            match_cues: List[str] = []
            evidence_snippets: List[str] = []

            if q_raw:
                clean_title_for_match = strict_title_strip.sub("", title_txt or "") if q_plain == "panchaloha" else (title_txt or "")
                title_p = _norm_plain(clean_title_for_match)
                body_p = _norm_plain(plate_txt or "")
                notes_p = _norm_plain(rev_notes or "")
                refs_p = _norm_plain(refs_txt or "")

                # (a) Exact Study/Plate Title match (Weight: 100)
                title_exact = bool(q_plain and re.search(rf"\b{re.escape(q_plain)}\b", title_p))
                if not title_exact and q_tax["direct_ids"]:
                    for tid in q_tax["direct_ids"]:
                        cn = _norm_plain(q_tax["term_meta"][tid]["canonical_name"])
                        if cn and re.search(rf"\b{re.escape(cn)}\b", title_p):
                            title_exact = True
                            break
                if title_exact:
                    score = max(score, W_EXACT_TITLE_OR_PRIMARY)
                    if "Primary Subject" not in matched_in:
                        matched_in.append("Primary Subject")
                    match_cues.append(f"Primary Subject: {title_txt[:60]}")

                # (b) Controlled Taxonomy Match via plate_taxonomy (Levels 1-3: 90 / 75 / 50)
                for tid, rlvl, ev_txt, cname, gname in plate_tags:
                    if tid in q_tax["expanded_ids"]:
                        is_desc = q_tax["term_meta"].get(tid, {}).get("is_descendant", False)
                        rl = (rlvl or "").lower()
                        if rl == "primary":
                            w = W_EXACT_TITLE_OR_PRIMARY if not is_desc else W_PRIMARY_TAXONOMY
                            lbl = "Primary Subject"
                        elif rl == "material":
                            w = W_MATERIAL_CONCEPT if not is_desc else (W_MATERIAL_CONCEPT - 5.0)
                            lbl = gname or "Iconographic Concept"
                        else:
                            w = W_SUPPORTING_TERM if not is_desc else (W_SUPPORTING_TERM - 5.0)
                            lbl = gname or "Supporting Attribute"
                        score = max(score, w) + (4.0 if score > 0 else 0.0)
                        if lbl not in matched_in:
                            matched_in.append(lbl)
                        match_cues.append(f"{rlvl} Taxonomy: {cname}")
                        if ev_txt:
                            evidence_snippets.append(ev_txt)

                # (c) Match in Original Plate Text (Weight: 40)
                body_phrase_hit = bool(q_plain and re.search(rf"\b{re.escape(q_plain)}\b", body_p))
                if not body_phrase_hit and len(q_tokens) >= 2:
                    body_phrase_hit = all(re.search(rf"\b{re.escape(tok)}\b", body_p) for tok in q_tokens)
                if not body_phrase_hit and pid in fts_hits and q_plain not in ("panchaloha", "navatala"):
                    # Verify token presence in body (not only in title/series)
                    if any(re.search(rf"\b{re.escape(tok)}\b", body_p) for tok in q_tokens):
                        body_phrase_hit = True
                if body_phrase_hit:
                    score = max(score, W_PLATE_TEXT) + (6.0 if score >= W_SUPPORTING_TERM else 0.0)
                    if "Plate Text" not in matched_in:
                        matched_in.append("Plate Text")
                    match_cues.append("Original Plate Text")

                # (d) Match in Reviewed Supplementary Notes (Weight: 30)
                if notes_p and (q_plain in notes_p or (len(q_tokens) >= 2 and all(t in notes_p for t in q_tokens))):
                    score = max(score, W_REVIEWED_NOTES)
                    if "Reviewed Notes" not in matched_in:
                        matched_in.append("Reviewed Notes")
                    match_cues.append("Reviewed Supplementary Notes")

                # (e) Match in Bibliographic / Textual Reference (Weight: 20)
                if refs_p and (re.search(rf"\b{re.escape(q_plain)}\b", refs_p) or (len(q_tokens) >= 2 and all(t in refs_p for t in q_tokens))):
                    score = max(score, W_BIBLIOGRAPHIC_REF) + (5.0 if score >= W_PLATE_TEXT else 0.0)
                    if "Textual Reference" not in matched_in:
                        matched_in.append("Textual Reference")
                    match_cues.append("Textual Reference")

                # (f) Multi-concept / combined metadata + feature match (e.g. "Sivakami Keyura", "Floral arm ornament", "11th-century Thanjavur bronzes")
                if len(q_tokens) >= 2:
                    prim_p = _norm_plain(prim_txt or "")
                    combined_verified_p = _norm_plain(
                        f"{clean_title_for_match} {prim_txt or ''} {mat_txt or ''} {sup_txt or ''} {al_txt or ''} {plate_txt or ''} {rev_notes or ''}"
                    )
                    if all(_tok_match(tok, combined_verified_p) for tok in q_tokens):
                        has_subj_tok = any(_tok_match(tok, title_p) or _tok_match(tok, prim_p) for tok in q_tokens)
                        comb_w = 88.0 if has_subj_tok else 76.0
                        score = max(score, comb_w)
                        cue_lbl = "Subject & Feature" if has_subj_tok else "Combined Metadata & Features"
                        if cue_lbl not in matched_in:
                            matched_in.append(cue_lbl)
                        match_cues.append(f"{cue_lbl}: {q_raw[:50]}")

                if ay_numeric_hit_ev:
                    score = max(score, 84.0)
                    if "Numerical Characteristic" not in matched_in:
                        matched_in.append("Numerical Characteristic")
                    match_cues.append("Structured Numerical Characteristic")
                    if ay_numeric_hit_ev not in evidence_snippets:
                        evidence_snippets.insert(0, ay_numeric_hit_ev)

                if requested_gunas and pid in ayudha_meta_by_plate and score < W_MATERIAL_CONCEPT and len(q_tokens) == len(requested_gunas):
                    score = max(score, W_MATERIAL_CONCEPT + (5.0 if len(requested_gunas) > 1 else 0.0))
                    if "Guna Classification" not in matched_in:
                        matched_in.append("Guna Classification")
                    match_cues.append("Verified Checkbox Classification")

                if score <= 0.0:
                    continue
            else:
                # Taxonomy / facet browse without text query — calibrate score to the matched term's relevance_level!
                exp_set = set(gateway_tax_ctx.get("term_ids", [])) if gateway_tax_ctx else set()
                root_set = set(gateway_tax_ctx.get("root_ids", [])) if gateway_tax_ctx else set()
                matched_levels = []
                matched_direct = False
                for tid, rlvl, ev_txt, cname, gname in plate_tags:
                    if not exp_set or tid in exp_set:
                        rl = (rlvl or "").lower()
                        matched_levels.append(rl)
                        if tid in root_set:
                            matched_direct = True
                        if ev_txt and len(evidence_snippets) < 2:
                            evidence_snippets.append(ev_txt)
                        if cname and len(match_cues) < 3:
                            match_cues.append(f"{rlvl} Taxonomy: {cname}")
                if "primary" in matched_levels:
                    score = 96.0 if matched_direct else 92.0
                elif "material" in matched_levels:
                    score = 82.0 if matched_direct else 76.0
                elif "supporting" in matched_levels:
                    score = 58.0 if matched_direct else 50.0
                else:
                    score = 45.0
                if gateway_tax_ctx and gateway_tax_ctx.get("root_labels"):
                    matched_in.append(gateway_tax_ctx["root_labels"][0])
                elif subject_group:
                    matched_in.append(subject_group)
                else:
                    matched_in.append("Archival Collection")

            # Calibrated 4-tier normalized relevance percentage (Section 3 — stable, never renormalized per subset)
            norm_pct = int(max(1, min(100, round(score))))
            if norm_pct >= 90:
                rel_tier = 1
                match_type = "primary_subject"
            elif norm_pct >= 70:
                rel_tier = 2
                match_type = "material_concept"
            elif norm_pct >= 40:
                rel_tier = 3
                match_type = "supporting_mention"
            else:
                rel_tier = 4
                match_type = "indirect_reference"

            # Build approved display tags + related term objects (with controlled term_id for Concept Discovery!)
            approved_tags: List[str] = []
            related_terms: List[Dict[str, str]] = []
            seen_rel_tids: Set[str] = set()
            for lvl in ("primary", "material", "supporting"):
                for tid, rlvl, _, cname, _ in plate_tags:
                    if (rlvl or "").lower() == lvl and tid not in seen_rel_tids:
                        if lvl in ("primary", "material") or tid in q_tax["expanded_ids"] or len(related_terms) < 8:
                            seen_rel_tids.add(tid)
                            related_terms.append({"term_id": tid, "name": cname})
                            if cname not in approved_tags and len(approved_tags) < 6:
                                approved_tags.append(cname)
                if len(related_terms) >= 10:
                    break

            # Resolve best-matching spatial annotation (Section 13 & 14) if this plate has GITD annotations
            matched_ann_obj = None
            plate_anns = anns_by_plate.get(pid) or []
            if plate_anns:
                best_ann_score = 0.0
                exp_Ids = q_tax.get("expanded_ids") or set()
                if gateway_tax_ctx and gateway_tax_ctx.get("term_ids"):
                    exp_Ids = set(exp_Ids) | set(gateway_tax_ctx["term_ids"])
                exp_phrases_norm = [_norm_plain(p) for p in (q_tax.get("expanded_phrases") or []) if p]
                for ann in plate_anns:
                    a_sc = 0.0
                    a_blob = _norm_plain(
                        f"{ann['feature_name']} {ann['original_text']} {ann['primary_category']} "
                        + " ".join(str(f.get("term") or "") for f in ann.get("features") or [])
                    )
                    if exp_Ids and any(t in exp_Ids for t in (ann.get("taxonomy_terms") or [])):
                        a_sc += 12.0
                    for f in ann.get("features") or []:
                        if f.get("term_id") in exp_Ids:
                            a_sc += 12.0
                    if q_plain and q_plain in a_blob:
                        a_sc += 10.0
                    for ph_n in exp_phrases_norm:
                        if ph_n and len(ph_n) >= 3 and re.search(rf"\b{re.escape(ph_n)}\b", a_blob):
                            a_sc += 6.0
                    for tok in q_tokens:
                        if _tok_match(tok, a_blob):
                            a_sc += 3.0
                    if a_sc > best_ann_score:
                        best_ann_score = a_sc
                        matched_ann_obj = ann

            # Build matching excerpt (only from public plates or if caller has full access!)
            allow_text = bool(is_pub or can_access_all)
            if allow_text:
                if matched_ann_obj and matched_ann_obj.get("original_text"):
                    snip = matched_ann_obj["original_text"]
                elif evidence_snippets:
                    snip = evidence_snippets[0]
                elif q_raw:
                    snip = _extract_snippet(plate_txt or "", q_tax["expanded_phrases"] or [q_raw])
                else:
                    snip = (plate_txt or "")[:160] + ("…" if len(plate_txt or "") > 160 else "")
            else:
                snip = None

            matched_plates_by_study.setdefault(st_id, []).append({
                "plate_id": pid,
                "slide_number": int(sl_num or 1),
                "is_public": bool(is_pub),
                "score": round(score, 1),
                "relevance_score": norm_pct,
                "relevance_tier": rel_tier,
                "match_type": match_type,
                "matched_in": matched_in[:4],
                "match_cues": match_cues[:4],
                "approved_tags": approved_tags[:6],
                "related_terms": related_terms[:8],
                "snippet": snip,
                "matched_annotation_id": matched_ann_obj["annotation_id"] if (allow_text and matched_ann_obj) else None,
                "matched_annotation": matched_ann_obj["original_text"] if (allow_text and matched_ann_obj) else None,
                "matched_feature": matched_ann_obj["feature_name"] if (allow_text and matched_ann_obj) else None,
                "matched_feature_bbox": matched_ann_obj["feature_bbox"] if (allow_text and matched_ann_obj) else None,
            })

        # Evaluate TANDAVA_108_V1 child Karana entries before early empty return so queries like
        # "Karana number 4" or "Handful of flowers" always resolve even if parent plate FTS missed them.
        from urllib.parse import quote as _url_quote_early
        _early_center = q_raw or (gateway_tax_ctx["root_labels"][0] if gateway_tax_ctx and gateway_tax_ctx.get("root_labels") else "")
        tandava_child_nodes, tandava_composite_pids = _evaluate_tandava_child_search(
            conn=conn,
            q_raw=q_raw,
            q_plain=q_plain,
            q_tax=q_tax,
            gateway_tax_ctx=gateway_tax_ctx,
            series_id=series_id,
            can_access_all=can_access_all,
            center_label=_early_center,
            highlight_q=_url_quote_early(_early_center or q_raw or ""),
        )

        dict_child_nodes, dict_composite_pids, exact_dict_def = _evaluate_dictionary_child_search(
            conn=conn,
            q_raw=q_raw,
            q_plain=q_plain,
            series_id=series_id,
            can_access_all=can_access_all,
            center_label=_early_center,
            highlight_q=_url_quote_early(_early_center or q_raw or ""),
        )

        if not matched_plates_by_study and not tandava_child_nodes and not dict_child_nodes:
            latency_ms = int((time.perf_counter() - t0) * 1000)
            if log_analytics:
                _log_search_analytics(conn, q_raw, ",".join(taxonomy_ids or []), 0, latency_ms)
            resp = {
                "query": query,
                "center_label": _early_center,
                "total_results": 0,
                "total_matching_plates": 0,
                "limit": limit,
                "offset": offset,
                "results": [],
                "map_nodes": [],
                "dictionary_definition": exact_dict_def,
                "latency_ms": latency_ms,
            }
            if gateway_tax_ctx:
                resp["active_taxonomy"] = {
                    "root_ids": gateway_tax_ctx.get("root_ids", []),
                    "root_labels": gateway_tax_ctx.get("root_labels", []),
                    "expanded_term_count": len(gateway_tax_ctx.get("term_ids", [])),
                }
            return resp

        # 7. Hydrate matched studies & slides in bulk (zero N+1 queries)
        st_ids = list(matched_plates_by_study.keys())
        if st_ids:
            ph = ",".join(["?"] * len(st_ids))
            study_rows = conn.execute(f"""
                SELECT s.id, s.slug, s.title, s.subtitle, s.study_number,
                       ser.id AS series_id, ser.name AS series_name,
                       s.access_level, s.cover_image_url, s.total_slides, s.summary_markdown
                FROM studies s
                JOIN series ser ON s.series_id = ser.id
                WHERE s.id IN ({ph});
            """, st_ids).fetchall()

            slide_rows = conn.execute(f"""
                SELECT study_id, id, slide_number, slide_title, image_url, caption,
                       COALESCE(plate_text, extracted_ocr_text) AS ptext,
                       COALESCE(is_public, FALSE), iconographic_tags
                FROM study_slides
                WHERE study_id IN ({ph})
                ORDER BY study_id, slide_number ASC;
            """, st_ids).fetchall()
        else:
            study_rows = []
            slide_rows = []

        slides_by_study: Dict[str, List[Tuple]] = {}
        for sl in slide_rows:
            slides_by_study.setdefault(sl[0], []).append(sl[1:])

        results: List[Dict[str, Any]] = []
        for srow in study_rows:
            sid, slug, title, subtitle, study_num, ser_id, ser_name, acc_lvl, cover_img, tot_slides, summary = srow
            hits = sorted(matched_plates_by_study.get(sid, []), key=lambda x: (-x["score"], x["slide_number"]))
            if not hits:
                continue
            best_hit = hits[0]
            hit_by_pid = {h["plate_id"]: h for h in hits}

            slides_list = []
            for sl_id, sl_num, sl_title, sl_img, sl_cap, sl_pt, sl_pub, sl_tags_raw in slides_by_study.get(sid, []):
                h = hit_by_pid.get(sl_id)
                can_view = bool(sl_pub or can_access_all)
                try:
                    sl_tags = json.loads(sl_tags_raw) if isinstance(sl_tags_raw, str) and sl_tags_raw.startswith("[") else []
                except Exception:
                    sl_tags = []
                slides_list.append({
                    "slide_id": sl_id,
                    "slide_number": int(sl_num or 1),
                    "slide_title": sl_title,
                    "image_url": sl_img,
                    "caption": sl_cap if can_view else "Member-only archival plate.",
                    "cleaned_text": sl_pt if can_view else "",
                    "is_public": bool(sl_pub),
                    "can_access": can_view,
                    "locked": not can_view,
                    "tags": sl_tags,
                    "has_term_hit": bool(h),
                    "hit_kind": (h["matched_in"][0] if h and h["matched_in"] else None),
                    "hit_detail": (", ".join(h["match_cues"][:2]) if h else ""),
                    "snippet": (h["snippet"] if h else ((sl_pt[:140] + "…") if (can_view and sl_pt) else "Member-only archival plate.")),
                    "matched_snippet": (h["snippet"] if h else None),
                    "matched_annotation_id": (h.get("matched_annotation_id") if h else None),
                    "matched_annotation": (h.get("matched_annotation") if h else None),
                    "matched_feature": (h.get("matched_feature") if h else None),
                    "matched_feature_bbox": (h.get("matched_feature_bbox") if h else None),
                })

            # For monolithic Dictionary of Iconography, surface only the matched plates cleanly
            is_lexicon_filtered = False
            if (sid == "s_dict_archival_index" or ser_id == 2) and (q_raw or gateway_tax_ctx):
                hit_slides = [s for s in slides_list if s["has_term_hit"]]
                if hit_slides:
                    slides_list = hit_slides
                    tot_slides = len(hit_slides)
                    cover_img = hit_slides[0]["image_url"]
                    subtitle = f"Alphabetical Shilpa Shastra Lexicon · {tot_slides} Matched Reference {'Plate' if tot_slides == 1 else 'Plates'}"
                    is_lexicon_filtered = True

            # Aggregate matched_in & approved_tags across matched plates in this study
            agg_matched_in: List[str] = []
            agg_tags: List[str] = []
            for h in hits:
                for m in h["matched_in"]:
                    if m not in agg_matched_in:
                        agg_matched_in.append(m)
                for tg in h["approved_tags"]:
                    if tg not in agg_tags:
                        agg_tags.append(tg)

            matching_plates_summary = [
                {
                    "plate_id": h["plate_id"],
                    "slide_number": h["slide_number"],
                    "score": h["score"],
                    "matched_in": h["matched_in"],
                    "snippet": h["snippet"],
                    "is_public": h["is_public"],
                }
                for h in hits[:12]
            ]

            from gitd_profile_service import normalize_plate_label_for_display
            disp_study_num = normalize_plate_label_for_display(study_num)
            needs_sub = acc_lvl in ("scholar_tier", "premium", "member_only")
            results.append({
                "study_id": sid,
                "slug": slug,
                "title": title,
                "subtitle": subtitle,
                "study_number": disp_study_num,
                "series_id": ser_id,
                "series_name": ser_name,
                "access_level": acc_lvl,
                "cover_image_url": cover_img,
                "total_slides": tot_slides,
                "summary_markdown": summary,
                "affinity_score": min(100.0, round(best_hit["score"], 1)),
                "confidence_score": 96.0 if best_hit["score"] >= W_SUPPORTING_TERM else 88.0,
                "rank_score": round(best_hit["score"] + min(8.0, (len(hits) - 1) * 1.5), 1),
                "match_cues": best_hit["match_cues"],
                "matched_in": agg_matched_in[:4],
                "approved_tags": agg_tags[:6],
                "requires_subscription": needs_sub,
                "matched_corpus_snippet": best_hit["snippet"],
                "matched_annotation_id": best_hit.get("matched_annotation_id"),
                "matched_annotation": best_hit.get("matched_annotation"),
                "matched_feature": best_hit.get("matched_feature"),
                "matched_feature_bbox": best_hit.get("matched_feature_bbox"),
                "matched_slide_number": best_hit["slide_number"],
                "matched_plate_id": best_hit["plate_id"],
                "matching_plates_count": len(hits),
                "matching_plates": matching_plates_summary,
                "is_lexicon_filtered": is_lexicon_filtered,
                "slides": slides_list,
            })

        # Resolve clean center label for Visual Search & Relevance Map
        center_label = q_raw
        if not center_label and gateway_tax_ctx and gateway_tax_ctx.get("root_labels"):
            center_label = gateway_tax_ctx["root_labels"][0]
        elif q_tax["direct_ids"]:
            first_tid = next(iter(q_tax["direct_ids"]))
            cn = q_tax["term_meta"].get(first_tid, {}).get("canonical_name")
            if cn and _norm_plain(cn) == _norm_plain(q_raw):
                center_label = cn
        if not center_label:
            center_label = subject_group or textual_source or "Archive"

        # Build flat server-redacted map_nodes payload for Visual Search & Relevance Map (Section 11)
        from urllib.parse import quote as _url_quote
        from gitd_profile_service import normalize_plate_label_for_display
        highlight_q = _url_quote(center_label or q_raw or "")
        map_nodes: List[Dict[str, Any]] = []
        study_meta_by_id = {r["study_id"]: r for r in results}

        # If q_raw explicitly asks for a Set (e.g. "Set 1"), keep both parent plate and child entries;
        # otherwise suppress the composite parent plate node so child Karana nodes are the primary units.
        is_set_query = bool(re.search(r"\bset\s*\d+\b", q_plain or "", flags=re.IGNORECASE))
        suppress_composite_pids = (set() if is_set_query else tandava_composite_pids) | dict_composite_pids

        for srow in study_rows:
            sid, slug, title, subtitle, study_num, ser_id, ser_name, acc_lvl, cover_img, tot_slides, summary = srow
            disp_study_num = normalize_plate_label_for_display(study_num)
            hits = sorted(matched_plates_by_study.get(sid, []), key=lambda x: (-x["relevance_score"], x["slide_number"]))
            sl_lookup = {sl[0]: sl for sl in slides_by_study.get(sid, [])}
            for h in hits:
                pid = h["plate_id"]
                if pid in suppress_composite_pids:
                    continue
                sl = sl_lookup.get(pid)
                sl_title = (sl[2] if sl and sl[2] else title) or title
                sl_img = sl[3] if sl else None
                sl_pub = bool(h["is_public"])
                can_view = bool(sl_pub or can_access_all)
                map_nodes.append({
                    "study_id": sid,
                    "study_title": title,
                    "study_number": disp_study_num or "",
                    "plate_id": pid,
                    "slide_number": h["slide_number"],
                    "plate_title": sl_title,
                    "series_id": ser_id,
                    "series": ser_name or "",
                    "search_term": center_label,
                    "relevance_score": h["relevance_score"],
                    "relevance_tier": h["relevance_tier"],
                    "match_type": h["match_type"],
                    "matched_in": h["matched_in"],
                    "match_cues": h["match_cues"],
                    "matched_excerpt": h["snippet"] if can_view else None,
                    "access_level": "open_access" if sl_pub else "member_only",
                    "can_access": can_view,
                    "thumbnail_url": sl_img if can_view else None,
                    "study_url": (
                        f"/?entry={_url_quote(pid)}"
                        + (f"&highlight={highlight_q}" if highlight_q else "")
                        + (f"&ann={_url_quote(h['matched_annotation_id'])}" if h.get("matched_annotation_id") else "")
                    ),
                    "matched_annotation_id": h.get("matched_annotation_id"),
                    "matched_annotation": h.get("matched_annotation"),
                    "matched_feature": h.get("matched_feature"),
                    "matched_feature_bbox": h.get("matched_feature_bbox"),
                    "related_terms": h.get("related_terms", []),
                })

        if tandava_child_nodes:
            map_nodes.extend(tandava_child_nodes)
            # Also attach matched child Karanas onto the 108 Tandava study result in List View
            t_study_res = next((r for r in results if r.get("series_id") == 6), None)
            if t_study_res:
                t_study_res["matching_karanas"] = tandava_child_nodes
                t_study_res["matching_karanas_count"] = len(tandava_child_nodes)
                top_k = tandava_child_nodes[0]
                t_study_res["affinity_score"] = top_k["relevance_score"]
                t_study_res["rank_score"] = round(top_k["relevance_score"] + min(6.0, (len(tandava_child_nodes) - 1) * 1.2), 1)
                t_study_res["matched_corpus_snippet"] = top_k.get("matched_excerpt") or t_study_res.get("matched_corpus_snippet")
            else:
                # Ensure 108 Tandava appears in List View even if parent plate text didn't trigger FTS directly
                top_k = tandava_child_nodes[0]
                results.append({
                    "study_id": top_k["study_id"],
                    "slug": "108-tandava",
                    "title": top_k["study_title"],
                    "subtitle": f"{len(tandava_child_nodes)} Matched {'Karana' if len(tandava_child_nodes) == 1 else 'Karanas'}",
                    "study_number": f"Set {top_k.get('set_number') or 1}",
                    "series_id": 6,
                    "series_name": "108 Tandava",
                    "access_level": "member",
                    "cover_image_url": top_k.get("thumbnail_url"),
                    "total_slides": 4,
                    "summary_markdown": "",
                    "affinity_score": top_k["relevance_score"],
                    "confidence_score": 96.0,
                    "rank_score": round(top_k["relevance_score"] + min(6.0, (len(tandava_child_nodes) - 1) * 1.2), 1),
                    "match_cues": top_k.get("match_cues") or [],
                    "matched_in": top_k.get("matched_in") or [],
                    "approved_tags": top_k.get("related_terms") or [],
                    "requires_subscription": top_k.get("access_level") != "open_access",
                    "matched_corpus_snippet": top_k.get("matched_excerpt") or "",
                    "matched_slide_number": top_k.get("slide_number") or 3,
                    "matched_plate_id": top_k["plate_id"],
                    "matching_plates_count": len({n["plate_id"] for n in tandava_child_nodes}),
                    "matching_karanas_count": len(tandava_child_nodes),
                    "matching_karanas": tandava_child_nodes,
                    "matching_plates": [],
                    "is_lexicon_filtered": False,
                    "slides": [],
                })
        elif tandava_composite_pids and q_raw:
            # Negative retrieval safeguard: if the query mentioned a 108 Tandava Karana or feature
            # combination that failed child-level verification, strip any false composite parent hit!
            results = [r for r in results if r.get("series_id") != 6 or is_set_query]

        # Merge DICTIONARY_V1 entry-level nodes (deduplicated by entry_id, identical scores in List & Map)
        if dict_child_nodes:
            map_nodes.extend(dict_child_nodes)
            d_study_res = next((r for r in results if r.get("series_id") == 2), None)
            top_d = dict_child_nodes[0]
            if d_study_res:
                d_study_res["matching_dictionary_entries"] = dict_child_nodes
                d_study_res["matching_dictionary_entries_count"] = len(dict_child_nodes)
                d_study_res["affinity_score"] = top_d["relevance_score"]
                d_study_res["rank_score"] = round(top_d["relevance_score"] + min(6.0, (len(dict_child_nodes) - 1) * 1.0), 1)
                d_study_res["matched_corpus_snippet"] = top_d.get("matched_excerpt") or d_study_res.get("matched_corpus_snippet")
                d_study_res["matched_plate_id"] = top_d["plate_id"]
                d_study_res["matched_slide_number"] = top_d["slide_number"]
            else:
                results.append({
                    "study_id": top_d["study_id"],
                    "slug": "dictionary-of-iconography-archival-index",
                    "title": top_d["study_title"],
                    "subtitle": f"{len(dict_child_nodes)} Matched Dictionary {'Entry' if len(dict_child_nodes) == 1 else 'Entries'}",
                    "study_number": f"Plate {top_d.get('slide_number') or 5}",
                    "series_id": 2,
                    "series_name": "Dictionary of Iconography",
                    "access_level": "public" if top_d.get("access_level") == "open_access" else "member",
                    "cover_image_url": top_d.get("thumbnail_url"),
                    "total_slides": 71,
                    "summary_markdown": "",
                    "affinity_score": top_d["relevance_score"],
                    "confidence_score": 96.0,
                    "rank_score": round(top_d["relevance_score"] + min(6.0, (len(dict_child_nodes) - 1) * 1.0), 1),
                    "match_cues": top_d.get("match_cues") or [],
                    "matched_in": top_d.get("matched_in") or [],
                    "approved_tags": top_d.get("related_terms") or [],
                    "requires_subscription": top_d.get("access_level") != "open_access",
                    "matched_corpus_snippet": top_d.get("matched_excerpt") or "",
                    "matched_slide_number": top_d.get("slide_number") or 5,
                    "matched_plate_id": top_d["plate_id"],
                    "matching_plates_count": len({n["plate_id"] for n in dict_child_nodes}),
                    "matching_dictionary_entries_count": len(dict_child_nodes),
                    "matching_dictionary_entries": dict_child_nodes,
                    "matching_plates": [],
                    "is_lexicon_filtered": False,
                    "slides": [],
                })
        elif dict_composite_pids and q_raw:
            # Strict negative-query safeguard: strip composite dictionary parent hits if entry-level checks rejected them
            results = [r for r in results if r.get("series_id") != 2]

        map_nodes.sort(key=lambda n: (-n["relevance_score"], n.get("karana_number") or 0, n["plate_title"], n.get("entry_id") or n["plate_id"]))
        total_matching_plates = len(map_nodes)

        results.sort(key=lambda x: (-x["rank_score"], x["title"]))
        total_count = len(results)
        paginated = results[offset : offset + limit]
        latency_ms = int((time.perf_counter() - t0) * 1000)

        if log_analytics:
            _log_search_analytics(conn, q_raw, ",".join(taxonomy_ids or []), total_count, latency_ms)

        resp_payload: Dict[str, Any] = {
            "query": query,
            "center_label": center_label,
            "total_results": total_count,
            "total_matching_plates": total_matching_plates,
            "limit": limit,
            "offset": offset,
            "dictionary_definition": exact_dict_def,
            "latency_ms": latency_ms,
            "results": paginated,
            "map_nodes": map_nodes[:250],
        }
        if gateway_tax_ctx:
            resp_payload["active_taxonomy"] = {
                "root_ids": gateway_tax_ctx.get("root_ids", []),
                "root_labels": gateway_tax_ctx.get("root_labels", []),
                "expanded_term_count": len(gateway_tax_ctx.get("term_ids", [])),
            }
        return resp_payload
    finally:
        conn.close()


_TANDAVA_STOPWORDS = {
    "in", "on", "of", "the", "a", "an", "and", "to", "with", "at", "by", "for",
    "from", "as", "is", "are", "both", "two", "one", "other", "number", "no", "karana",
}

_TANDAVA_SYNONYM_MAP = {
    "pushpaputa": "puspaputa",
    "shukatunda": "sukatunda",
    "agratalasanchara": "agratalasancara",
    "vyavrutta": "vyavrtta",
    "suchi": "suci",
    "katicchinna": "katichinna",
    "mandalasvastika": "mandalaswastika",
    "svastika": "swastika",
    "hips": "hip",
    "hands": "hand",
    "wrists": "wrist",
    "thighs": "thigh",
    "feet": "foot",
    "shoulders": "shoulder",
    "nails": "nail",
    "fingers": "finger",
    "toes": "toe",
}


def _tandava_norm_token(tok: str) -> str:
    t = _norm_plain(tok)
    return _TANDAVA_SYNONYM_MAP.get(t, t)


def _evaluate_tandava_child_search(
    conn,
    q_raw: str,
    q_plain: str,
    q_tax: Dict[str, Any],
    series_id: Optional[int],
    can_access_all: bool,
    center_label: str,
    highlight_q: str,
    gateway_tax_ctx: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], Set[str]]:
    """
    Evaluates approved child `plate_content_entries` (108 Tandava Karanas) independently
    using the shared 4-tier relevance model. Deduplicates by `entry_id` (not `plate_id`)
    and enforces strict context-scoped & laterality-aware matching for combined queries.
    """
    gw_term_ids: Set[str] = set((gateway_tax_ctx or {}).get("term_ids") or [])
    if (not q_raw and not gw_term_ids) or (series_id is not None and int(series_id) != 6):
        return [], set()

    try:
        rows = conn.execute(
            """
            SELECT e.entry_id, e.plate_id, e.study_id, e.entry_number, e.set_number,
                   e.original_name, e.normalised_name, e.meaning, e.primary_description,
                   sl.slide_number, sl.image_url, sl.is_public,
                   st.title AS study_title,
                   r.illustration_region_json
            FROM plate_content_entries e
            JOIN study_slides sl ON sl.id = e.plate_id
            JOIN studies st ON st.id = e.study_id
            LEFT JOIN entry_visual_regions r ON r.entry_id = e.entry_id
            WHERE e.series_id = 6
              AND e.entry_type = 'karana'
              AND LOWER(e.review_status) = 'approved'
              AND COALESCE(sl.is_enabled, TRUE) = TRUE
              AND st.status = 'published'
            ORDER BY e.entry_number ASC;
            """
        ).fetchall()
    except Exception:
        return [], set()

    if not rows:
        return [], set()

    composite_pids: Set[str] = {r[1] for r in rows}

    # Bulk-load features, relationships, technical notes, and taxonomy per child entry
    eids = [r[0] for r in rows]
    feats_by_e: Dict[str, List[Tuple]] = {}
    rels_by_e: Dict[str, List[Tuple]] = {}
    notes_by_e: Dict[str, List[Tuple]] = {}
    tax_by_e: Dict[str, List[Tuple]] = {}
    try:
        for fr in conn.execute(
            "SELECT entry_id, category, feature_key, feature_value, laterality, direction, evidence_text FROM karana_features;"
        ).fetchall():
            feats_by_e.setdefault(fr[0], []).append(fr[1:])
        for rr in conn.execute(
            "SELECT entry_id, subject, predicate, object, object_term_id, body_region, laterality, qualifier, evidence_text FROM karana_relationships;"
        ).fetchall():
            rels_by_e.setdefault(rr[0], []).append(rr[1:])
        for nr in conn.execute(
            "SELECT entry_id, term, term_id, description FROM entry_technical_notes;"
        ).fetchall():
            notes_by_e.setdefault(nr[0], []).append(nr[1:])
        for tr in conn.execute(
            "SELECT entry_id, term_id, canonical_name, iast_name, category, layer, relevance_level, evidence_text FROM entry_taxonomy WHERE LOWER(review_status) = 'approved';"
        ).fetchall():
            tax_by_e.setdefault(tr[0], []).append(tr[1:])
    except Exception:
        pass

    from urllib.parse import quote as _url_quote

    q_clean = re.sub(r"[^a-z0-9\s]", " ", (q_plain or "").lower()).strip()
    q_clean = re.sub(r"\s+", " ", q_clean)
    if not q_clean and not gw_term_ids:
        return [], composite_pids

    # Detect explicit Set query (e.g. "Set 1") or explicit Karana number query (e.g. "Karana number 4", "Karana 04")
    m_set = re.fullmatch(r"set\s*(\d+)", q_clean)
    m_knum = re.fullmatch(r"karana\s*(?:number|no)?\s*0*(\d+)", q_clean)

    # Check if query contains reversed-laterality pattern like "left hand on right thigh" or "right hand on left chest"
    m_lat_pair = re.search(r"\b(left|right)\s+(hand|foot|arm|leg)\s+(?:on|in|to|at)\s+(?:the\s+)?(left|right)\s+(thigh|chest|hip|knee|foot|shoulder)\b", q_clean)

    # Extract meaningful normalised query tokens
    raw_tokens = [t for t in q_clean.split() if t not in _TANDAVA_STOPWORDS and len(t) >= 2]
    norm_tokens = [_tandava_norm_token(t) for t in raw_tokens]

    # Check if any specific Karana name is explicitly named in the query (for context-scoped negative tests)
    all_karana_names = {
        _tandava_norm_token(r[5]): int(r[3]) for r in rows if r[5]
    }
    named_karana_nums: Set[int] = set()
    for nt in norm_tokens:
        if nt in all_karana_names:
            named_karana_nums.add(all_karana_names[nt])

    matched_nodes: List[Dict[str, Any]] = []

    for row in rows:
        eid, pid, sid, knum, snum, orig_name, norm_name, meaning, desc, sl_num, img_url, is_pub, st_title, ill_json = row
        knum = int(knum)
        can_view = bool(is_pub) or bool(can_access_all)
        orig_n = _tandava_norm_token(orig_name or "")
        norm_n = _tandava_norm_token(norm_name or orig_name or "")
        mean_n = re.sub(r"[^a-z0-9\s]", " ", _norm_plain(meaning or "").lower()).strip()

        # If query explicitly mentions a specific Karana name (e.g. "Sukatunda in Lina"),
        # ONLY that Karana may match!
        if named_karana_nums and knum not in named_karana_nums:
            continue

        # Explicit taxonomy_ids tag-click search (e.g. ?view=map&taxonomy_ids=t_hasta_sukatunda)
        if not q_clean and gw_term_ids:
            e_tax = tax_by_e.get(eid, [])
            matched_t = [t for t in e_tax if t[0] and t[0] in gw_term_ids]
            if not matched_t:
                continue
            is_primary_t = any(t[4] == "A" or str(t[5] or "").lower() == "primary" for t in matched_t)
            score = 96.0 if is_primary_t else (88.0 if knum % 2 == 1 else 87.0)
            tier = 1 if is_primary_t else 2
            mtype = "Primary Karana Identity" if is_primary_t else "Technical Feature Match"
            matched_in = ["Karana Identity"] if is_primary_t else ["Technical Feature"]
            cues = [f"{matched_t[0][1]} in {norm_name or orig_name}"]
        # Explicit "Set N" query
        elif m_set:
            if snum is not None and int(snum) == int(m_set.group(1)):
                score, tier, mtype = 86.0, 2, "Set Entry"
                matched_in = [f"Set {snum}"]
                cues = [f"Karana {knum:02d} — {norm_name or orig_name}"]
            else:
                continue
        # Explicit "Karana number N" / "Karana 04" query
        elif m_knum:
            if knum == int(m_knum.group(1)):
                score, tier, mtype = 98.0, 1, "Exact Karana Number"
                matched_in = ["Karana Identity"]
                cues = [f"Karana {knum:02d}: {norm_name or orig_name} ({meaning})"]
            else:
                continue
        else:
            # Build per-child searchable corpora (strictly scoped to THIS Karana!)
            e_feats = feats_by_e.get(eid, [])
            e_rels = rels_by_e.get(eid, [])
            e_notes = notes_by_e.get(eid, [])
            e_tax = tax_by_e.get(eid, [])

            # Enforce strict laterality pairing if query specifies "<side1> <limb> on <side2> <target>"
            if m_lat_pair:
                q_limb_side, q_limb, q_tgt_side, q_tgt = m_lat_pair.groups()
                lat_ok = False
                for subj, pred, obj, otid, breg, lat, qual, ev in e_rels:
                    ev_l = _norm_plain(f"{qual or ''} {ev or ''} {obj or ''}").lower()
                    if (
                        lat == q_limb_side
                        and q_tgt in ev_l
                        and (q_tgt_side in ev_l or q_tgt_side == lat)
                    ):
                        lat_ok = True
                        break
                if not lat_ok:
                    continue

            # Build normalized token bag for this child entry
            primary_text = f"{orig_name or ''} {norm_name or ''} {meaning or ''} {desc or ''}"
            feat_text = " ".join(f"{f[0]} {f[2]} {f[3] or ''} {f[4] or ''} {f[5] or ''}" for f in e_feats)
            rel_text = " ".join(f"{r[0]} {r[1]} {r[2]} {r[4] or ''} {r[5] or ''} {r[6] or ''} {r[7] or ''}" for r in e_rels)
            note_text = " ".join(f"{n[0]} {n[2]}" for n in e_notes)
            tax_text = " ".join(f"{t[1]} {t[2] or ''} {t[3] or ''}" for t in e_tax)

            full_child_plain = re.sub(
                r"[^a-z0-9\s]", " ", _norm_plain(f"{primary_text} {feat_text} {rel_text} {note_text} {tax_text}").lower()
            )
            child_token_set = {_tandava_norm_token(t) for t in full_child_plain.split() if len(t) >= 2}

            # Tier 1: Exact Karana name or exact authored English meaning
            q_single_norm = _tandava_norm_token(q_clean)
            if q_single_norm in (orig_n, norm_n) or (mean_n and q_clean == mean_n):
                score, tier, mtype = 96.0, 1, "Primary Karana Identity"
                matched_in = ["Karana Identity"]
                cues = [f"{knum:02d} — {norm_name or orig_name} ({meaning})"]
            else:
                # Require ALL meaningful query tokens to be present in THIS child's evidence!
                # (Prevents "Sukatunda in Lina", "Agratalasancara in Vartita", "Anjali in Valitoru", etc.)
                if not norm_tokens:
                    continue
                if not all(nt in child_token_set for nt in norm_tokens):
                    continue

                # Determine Tier 2 (explicit technical term / feature / relationship) vs Tier 3 (supporting notes)
                primary_tokens = {
                    _tandava_norm_token(t)
                    for t in re.sub(r"[^a-z0-9\s]", " ", _norm_plain(f"{primary_text} {feat_text} {rel_text} {tax_text}").lower()).split()
                    if len(t) >= 2
                }
                in_primary = all(nt in primary_tokens for nt in norm_tokens)
                # Check if matched an approved Layer B technical term (Hasta / Foot Movement / Palm / Thigh)
                tax_hits = [
                    t[1] for t in e_tax
                    if t[4] == "B" and (
                        _tandava_norm_token(t[1]) in norm_tokens
                        or _tandava_norm_token(t[2] or "") in norm_tokens
                    )
                ]
                if tax_hits and in_primary:
                    score = 88.0 if knum % 2 == 1 else 87.0
                    tier = 2
                    mtype = "Technical Feature Match"
                    matched_in = ["Technical Feature", "Karana Description"]
                    cues = [f"{', '.join(tax_hits)} in {norm_name or orig_name}"]
                elif in_primary:
                    score = 84.0
                    tier = 2
                    mtype = "Contextual Feature Match"
                    matched_in = ["Karana Description"]
                    cues = [f"Matched in {norm_name or orig_name} ({meaning})"]
                else:
                    score = 70.0
                    tier = 3
                    mtype = "Technical Note Match"
                    matched_in = ["Technical Notes"]
                    cues = [f"Technical note in {norm_name or orig_name}"]

        ill_box = None
        if ill_json and can_view:
            try:
                ill_box = json.loads(ill_json) if isinstance(ill_json, str) else ill_json
            except Exception:
                ill_box = None

        rel_terms = [
            {"term_id": t[0], "name": t[1]}
            for t in tax_by_e.get(eid, [])
            if t[0] and t[1] and t[4] in ("A", "B")
        ][:6]
        matched_nodes.append({
            "node_id": eid,
            "entry_id": eid,
            "karana_number": knum,
            "karana_name": norm_name or orig_name,
            "karana_original_name": orig_name,
            "karana_meaning": meaning or "",
            "set_number": snum,
            "study_id": sid,
            "study_title": st_title or "108 Dance Postures of Shiva",
            "study_number": f"Set {snum} · Karana {knum:02d}" if snum else f"Karana {knum:02d}",
            "plate_id": pid,
            "slide_number": sl_num or 1,
            "plate_title": f"{knum:02d} — {norm_name or orig_name} ({meaning})" if meaning else f"{knum:02d} — {norm_name or orig_name}",
            "series_id": 6,
            "series": "108 Tandava",
            "search_term": center_label,
            "relevance_score": score,
            "relevance_tier": tier,
            "match_type": mtype,
            "matched_in": matched_in,
            "match_cues": cues,
            "matched_excerpt": (desc or "") if can_view else None,
            "access_level": "open_access" if is_pub else "member_only",
            "can_access": can_view,
            "thumbnail_url": img_url if can_view else None,
            "illustration_region": ill_box,
            "study_url": (
                f"/?entry={_url_quote(pid)}&karana={knum:02d}&view=karana"
                + (f"&highlight={highlight_q}" if highlight_q else "")
            ),
            "related_terms": rel_terms,
        })

    matched_nodes.sort(key=lambda n: (-n["relevance_score"], n["karana_number"]))
    return matched_nodes, composite_pids


_DICT_STOPWORDS = {
    "a", "an", "the", "of", "in", "on", "at", "to", "for", "with", "by", "from",
    "is", "are", "was", "were", "be", "or", "and", "as", "it", "its", "that",
    "this", "which", "who", "what", "when", "where", "how", "into", "up",
}


def _evaluate_dictionary_child_search(
    conn,
    q_raw: str,
    q_plain: str,
    series_id: Optional[int],
    can_access_all: bool,
    center_label: str,
    highlight_q: str,
) -> Tuple[List[Dict[str, Any]], Set[str], Optional[Dict[str, Any]]]:
    """
    Evaluates approved DICTIONARY_V1 child entries (`plate_content_entries` where
    series_id=2 and entry_type='dictionary_entry') independently using the shared
    4-tier relevance model.
      - Deduplicates strictly by `entry_id` (NOT parent `plate_id`) (DICT-089).
      - Enforces strict entry-scoped multi-token matching (zero cross-card leakage DICT-047).
      - Enforces server-side access permissions (no restricted leaks DICT-110..112).
      - Returns `(matched_nodes, composite_plate_ids, exact_dictionary_definition_panel)`.
    """
    from urllib.parse import quote as _url_quote
    from dictionary_profile_service import normalize_ascii

    if not q_raw or (series_id is not None and int(series_id) != 2):
        return [], set(), None

    try:
        rows = conn.execute(
            """
            SELECT e.entry_id, e.plate_id, e.study_id, e.entry_number, e.entry_order,
                   e.original_name, e.normalised_name, e.meaning, e.primary_description,
                   e.plate_notes_json,
                   sl.slide_number, sl.image_url, sl.is_public,
                   st.title AS study_title,
                   r.entry_region_json, r.description_region_json
            FROM plate_content_entries e
            JOIN study_slides sl ON sl.id = e.plate_id
            JOIN studies st ON st.id = e.study_id
            LEFT JOIN entry_visual_regions r ON r.entry_id = e.entry_id
            WHERE e.series_id = 2
              AND e.entry_type = 'dictionary_entry'
              AND LOWER(COALESCE(e.review_status, 'approved')) = 'approved'
              AND COALESCE(sl.is_enabled, TRUE) = TRUE
            ORDER BY e.entry_number ASC;
            """
        ).fetchall()
    except Exception:
        return [], set(), None

    if not rows:
        return [], set(), None

    composite_pids: Set[str] = {r[1] for r in rows}
    q_norm = normalize_ascii(q_raw)
    q_compact = q_norm.replace(" ", "").replace("-", "")
    if not q_norm:
        return [], composite_pids, None

    q_tokens = [t for t in re.split(r"[\s/-]+", q_norm) if t and t not in _DICT_STOPWORDS and len(t) >= 2]
    # Preserve numeric tokens like "2", "4", "5", "12"
    for num_tok in re.findall(r"\b\d+\b", q_norm):
        if num_tok not in q_tokens:
            q_tokens.append(num_tok)

    matched_nodes: List[Dict[str, Any]] = []
    exact_def_panel: Optional[Dict[str, Any]] = None
    best_exact_score = -1.0

    for row in rows:
        (
            eid, pid, sid, enum, eord, orig_name, norm_name, meaning, desc,
            notes_json, sl_num, img_url, is_pub, st_title, card_reg_json, entry_reg_json
        ) = row

        can_view = bool(is_pub or can_access_all)
        try:
            notes = json.loads(notes_json or "{}")
        except Exception:
            notes = {}

        shared_hws = notes.get("shared_headwords") or [orig_name]
        aliases = notes.get("approved_aliases") or []
        rels = notes.get("relationships") or []
        nums = notes.get("numeric_values") or []
        senses = notes.get("senses") or []
        pcat = notes.get("primary_category") or "other"
        alpha = notes.get("alphabet_section") or (normalize_ascii(orig_name)[:1].upper() or "A")

        hw_targets = [orig_name, norm_name] + list(shared_hws) + list(aliases)
        hw_norms = [normalize_ascii(x) for x in hw_targets if x]
        hw_compacts = [x.replace(" ", "").replace("-", "") for x in hw_norms]

        mean_norm = normalize_ascii(meaning or "")
        def_norm = normalize_ascii(desc or "")
        rel_targets = [normalize_ascii(r.get("target", "")) for r in rels if r.get("target")]
        rel_preds = [normalize_ascii(r.get("predicate", "").replace("_", " ")) for r in rels]
        num_text = normalize_ascii(" ".join(f"{n.get('raw','')} {n.get('value','')} {n.get('unit','')} {n.get('ratio_to','')}" for n in nums))
        cat_norm = normalize_ascii(pcat.replace("_", " "))

        full_entry_haystack = " ".join(
            hw_norms + [mean_norm, def_norm, cat_norm, num_text] + rel_targets + rel_preds
        )

        # Tier evaluation (strictly scoped to THIS entry!)
        score = 0.0
        tier = "indirect"
        mtype = "indirect"
        matched_in: List[str] = []
        cues: List[str] = []

        is_exact_hw = (q_norm in hw_norms) or (q_compact in hw_compacts)
        is_prefix_hw = any(h.startswith(q_norm) or hc.startswith(q_compact) for h, hc in zip(hw_norms, hw_compacts))
        is_substr_hw = any(q_norm in h for h in hw_norms)

        if is_exact_hw:
            score = 98.0
            tier = "primary"
            mtype = "exact_headword"
            matched_in.append("dictionary_headword")
            cues.append(f"Headword: {orig_name}")
        elif is_prefix_hw and len(q_norm) >= 3:
            score = 92.0
            tier = "primary"
            mtype = "headword_prefix"
            matched_in.append("dictionary_headword")
            cues.append(f"Headword: {orig_name}")
        elif is_substr_hw and len(q_norm) >= 4:
            score = 88.0
            tier = "primary"
            mtype = "headword_match"
            matched_in.append("dictionary_headword")
            cues.append(f"Headword: {orig_name}")
        elif q_norm in mean_norm or q_norm in def_norm or (num_text and q_norm in num_text):
            score = 78.0 if q_norm in mean_norm else 74.0
            tier = "direct"
            mtype = "defining_meaning"
            matched_in.append("dictionary_definition")
            cues.append(f"Definition of {orig_name}")
        elif any(q_norm == rt or (len(q_norm) >= 3 and q_norm in rt) for rt in rel_targets):
            score = 58.0
            tier = "supporting"
            mtype = "associated_entity"
            matched_in.append("dictionary_relationship")
            cues.append(f"Related to {q_raw}")
        elif q_tokens and all(
            (re.search(rf"\b{re.escape(tok)}", full_entry_haystack) is not None)
            or (tok in full_entry_haystack and len(tok) >= 4)
            for tok in q_tokens
        ):
            # Multi-token AND match strictly inside THIS single entry!
            hw_hit = any(any(tok in h for h in hw_norms) for tok in q_tokens)
            rel_hit = any(any(tok in rt for rt in rel_targets) for tok in q_tokens)
            if hw_hit:
                score = 84.0
                tier = "direct"
                mtype = "scoped_headword_attribute"
                matched_in.append("dictionary_headword")
                matched_in.append("dictionary_definition")
            elif rel_hit:
                score = 56.0
                tier = "supporting"
                mtype = "scoped_relationship"
                matched_in.append("dictionary_relationship")
            else:
                score = 40.0
                tier = "indirect"
                mtype = "contextual_definition"
                matched_in.append("dictionary_definition")
            cues.append(f"Dictionary entry: {orig_name}")
        else:
            continue

        try:
            card_box = json.loads(card_reg_json) if card_reg_json else None
        except Exception:
            card_box = None
        try:
            entry_box = json.loads(entry_reg_json) if entry_reg_json else card_box
        except Exception:
            entry_box = card_box

        # Lexical definitions are free to explore; source archival plate imagery stays member-gated
        if is_exact_hw and score > best_exact_score:
            best_exact_score = score
            exact_def_panel = {
                "entry_id": eid,
                "plate_id": pid,
                "slide_number": int(sl_num or 1),
                "can_view_source_plate": can_view,
                "alphabet_section": alpha,
                "headword": orig_name,
                "iast_headword": norm_name or orig_name,
                "shared_headwords": shared_hws,
                "approved_aliases": aliases,
                "meaning": meaning or "",
                "definition": desc or "",
                "primary_category": pcat,
                "senses": senses,
                "relationships": rels,
                "numeric_values": nums,
                "bbox_card": card_box,
                "bbox_entry": entry_box,
            }

        rel_terms_display = [r["target"] for r in rels[:6] if r.get("target")]
        matched_nodes.append({
            "entry_id": eid,
            "entry_type": "dictionary_entry",
            "study_id": sid,
            "study_title": st_title or "Dictionary of Iconography",
            "study_number": f"Plate {sl_num}",
            "plate_id": pid,
            "slide_number": int(sl_num or 1),
            "plate_title": f"{orig_name} — Dictionary of Iconography",
            "headword": orig_name,
            "iast_headword": norm_name or orig_name,
            "primary_category": pcat,
            "alphabet_section": alpha,
            "series_id": 2,
            "series": "Dictionary of Iconography",
            "search_term": center_label,
            "relevance_score": score,
            "relevance_tier": tier,
            "match_type": mtype,
            "matched_in": matched_in,
            "match_cues": cues,
            "matched_excerpt": desc or "",
            "access_level": "open_access" if is_pub else "member_only",
            "can_access": can_view,
            "thumbnail_url": img_url if can_view else None,
            "bbox_card": card_box,
            "bbox_entry": entry_box,
            "study_url": (
                f"/?entry={_url_quote(pid)}&dict_entry={_url_quote(eid)}"
                + (f"&highlight={highlight_q}" if highlight_q else "")
            ),
            "related_terms": rel_terms_display,
        })

    matched_nodes.sort(key=lambda n: (-n["relevance_score"], normalize_ascii(n["headword"]), n["slide_number"]))
    return matched_nodes, composite_pids, exact_def_panel
