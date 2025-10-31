# Implementation Guide (Optional Reference)

This guide is **advisory, not prescriptive**. Use it to orient yourself, or ignore pieces that don’t fit your approach. We care most about **clarity of thinking, grounded outputs, and safe, operable delivery** within the timebox.

---

## Purpose

Design a lightweight workflow that turns raw inbound interest from UK SMEs into **confident, compliant first contact**. You decide how to structure it. A minimal API + tiny page is sufficient. Heuristics or LLMs are both acceptable; if you use an LLM, include a deterministic fallback so the system still runs offline.

---

## Data & Materials (provided)

- `data/leads_small.json` — small sample of inbound leads (includes at least one duplicate).
- `data/companies_house_stub.json` — mock company context (treat as an external lookup).
- `docs/` — internal guidance to ground decisions and messaging.
- `data/SIC_CODES.md` — useful reference for sector/industry.
- (Optional) `evals/cases.json` — simple cases you can use to compute a tiny quality report.
- (Optional) `out/` — where you can write `runs/<timestamp>/{results,report}.json`.

---

## One Possible Architecture (example only)

1. **Ingest & Hygiene**
   - Read leads (from the request or default file).
   - Normalise company + domain; remove obvious duplicates.
   - Validate emails at a basic level.

2. **Enrich**
   - Pull light company context (e.g., status, SIC, incorporation date) from the stub.
   - Use it only if it **changes decisions or messaging**.

3. **Retrieve Guidance**
   - Build a tiny retriever over `docs/` (keyword overlap or embeddings).
   - Keep the top few snippets and **cite them** when you use them.

4. **Prioritise & Route**
   - Produce a prioritisation signal (e.g., `icp_score` in `[0,1]` or an ordinal rank).
   - Decide `route_owner` and `next_action` with a **brief, human‑readable rationale**.

5. **Draft First‑Touch**
   - Short, grounded, policy‑safe message (single CTA).
   - Cite the guidance you used.

6. **Safety**
   - Block or rewrite risky claims (e.g., guarantees, specific approval times).
   - If pricing/terms are mentioned, append:  
     _“Subject to status and credit checks. Terms apply.”_
   - Redact obvious PII (emails/phones) from any **logs/exports**.

7. **Output**
   - Return per‑lead results as JSON (see API reference for a **suggested shape**).
   - Optionally export a tiny `report.json` with a couple of metrics (e.g., grounding hits, safety catches, average email length).

> If you want a concrete path, FastAPI + a minimal Vercel deploy works well—but it’s entirely optional.

---

## Design Prompts (to guide your choices)

- **Deduplication:** What’s your canonical key? Name? Domain? Both? How do you handle collisions or subsidiaries?
- **Enrichment:** When does enrichment change routing or messaging? How do you record that rationale?
- **Retrieval:** Keyword overlap vs. embeddings? Fixed top‑k vs. score threshold? How do you expose what was used?
- **Prioritisation:** ICP score or rank—what features matter (e.g., revenue band, company age, sector)? How do you keep it explainable?
- **Safety:** Which patterns are risky for this domain? How do you rewrite vs. block? Where do you add a disclaimer?
- **Operability:** What’s the simplest way for a non‑engineer to run and review outputs? What gets logged/exported?
- **Cost/Latency:** If you use external services, how do you keep it snappy and cheap? What’s your offline fallback?
- **Observability:** What tiny metrics or traces help you iterate?

---

## Helpful Examples (use, adapt, or ignore)

**Email validation (basic pattern):**
```python
EMAIL_RE = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
