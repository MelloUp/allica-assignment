# Allica — Senior AI Engineer (GTM) Take‑Home (Hosted)

## Business Problem

We need a simple way to turn raw inbound interest from established UK SMEs into confident, compliant first contact. Today, signals are scattered, duplicated, and missing context, which slows decisions and creates risk. Design a lightweight workflow that accepts a small list of prospects, removes obvious duplicates, adds essential company context, and outputs a clear owner, priority, next step, and a concise, policy‑safe first‑touch message. It should be easy for non‑engineers to run and review, and produce a compact quality check so we can learn and improve quickly.

## Timebox

**3–5 focused hours.** Aim to ship a small, end‑to‑end solution that demonstrates clear thinking, good product judgment, and pragmatic engineering.

---

## Quick Start

**Local setup (2 minutes):**

```bash
# Clone and setup
cd ai_engr_gtm_assignment
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run tests (no API key needed)
export LLM_MODE=mock
python3 -m app.evaluator  # Should show 100% pass rate

# Quick demo
python3 test_local.py

# Start server
uvicorn app.index:app --reload --port 8000
# Visit http://localhost:8000/index.html
```

**With real Gemini API:**

```bash
# Get free API key: https://aistudio.google.com/app/apikey
export GEMINI_API_KEY=your-api-key-here
export LLM_MODE=real
python3 test_local.py
```

**Test results:** ✅ 100% pass rate (10/10 test cases)

---

## What to Submit

* A **public GitHub repo**.
* A **hosted URL** (API + minimal page) **or** a reproducible local run. Hosted is preferred if feasible.
* A concise **Quick Start** in the README (local run + how you deployed, if hosted).
* A short **Design Notes** section explaining decisions, trade‑offs, and “what you’d ship next”.

## Outcomes We’re Looking For (what “good” looks like)

* **Coverage & hygiene**: All provided leads are processed; duplicates are handled; emails look valid at a basic level.
* **Useful enrichment**: Company context that actually informs prioritisation or messaging.
* **Explainable decisions**: For each prospect, a clear owner, priority, and next best action with a brief rationale.
* **Actionable first‑touch**: A short, grounded, policy‑safe email draft with a single CTA.
* **Safety**: Avoid or rewrite risky claims (e.g., guarantees, specific approval times). Add a disclaimer when pricing/terms appear:
  *“Subject to status and credit checks. Terms apply.”*
* **Operability**: A simple way to run end‑to‑end (API + tiny page or local script), and a compact quality read‑out.

---

## Constraints & Latitude

You have wide latitude in **how** you solve this. Keep it small and shippable.

* **Data & docs**: Use the provided samples in `/data` and guidance in `/docs` to ground your decisions and drafts.
* **Approach**: Heuristics or ML/LLMs are both acceptable. If you use an LLM, include a deterministic fallback so the pipeline still runs offline.
* **Stack**: Your choice. An HTTP endpoint and a minimal static page are sufficient.
* **Safety & privacy**: Do basic redaction in any logs you keep (e.g., obvious emails/phones).

---

## Deliverables (minimum)

Return, per prospect:

* Enrichment summary
* Top guidance/snippets consulted (e.g., up to 3, with brief rationale)
* `icp_score` or equivalent prioritisation signal in `[0,1]` (or a clear ordinal scale)
* `route_owner` and `next_action`
* Short first‑touch draft (plain text, single CTA)
* Safety flags / notes

Optionally (especially for local runs), write artifacts to `/out/runs/<timestamp>/`:

* `results.json` (per‑lead outputs and trace excerpts)
* `report.json` (tiny quality report: e.g., grounding hits, safety catches, avg email length)

---

## Reference Interface (optional but convenient)

You may expose a **`POST /run`** endpoint that accepts leads JSON and returns per‑lead results as above.
A minimal static page (e.g., from `/public`) can POST to `/run` and render results inline.

---

## Reference Data & Docs (provided)

* `/data/leads_small.json` — sample leads (includes at least one duplicate for a smoke test)
* `/data/companies_house_stub.json` — simple company context reference (treat like an external lookup)
* `/docs/` — internal guidance to ground decisions and messaging
* `data/SIC_CODES.md` — reference for interpreting Companies House SIC codes

---

## Evaluation Approach

We’ll favour **clarity, grounding, and safety** over fancy tooling. Specifically:

* Does your workflow produce **actionable** outputs with **brief, explainable** rationale?
* Are the drafts **concise** and **grounded** (with a single clear CTA)?
* Do your safety checks **catch and handle** risky language and add disclaimers when appropriate?
* Is it **easy to run** and **inspect** (hosted or local)?
* Is your **Design Notes** section thoughtful about trade‑offs and next steps?

---

## Hints & Sample Path (non‑binding)

Below are suggestions you can draw from or ignore entirely:

* **Ingest & hygiene**: Load leads, normalise company/domain, remove obvious dupes, and do basic email pattern checks.
* **Enrich**: Pull lightweight company context from the stub to inform prioritisation and outreach.
* **Retrieve guidance**: Build a tiny retriever over `/docs` (keyword overlap or embeddings) and cite the top snippets you used.
* **Score & route**: Produce an ICP‑style score (0–1) or ordinal rank; set `route_owner` and `next_action` with 1–2 bullets of rationale.
* **Generate first‑touch**: Draft ~100–170 words, grounded in enrichment and guidance; include one CTA.
* **Safety**: Block or rewrite guarantees and specific approval timelines; append the pricing/terms disclaimer when relevant; redact PII in logs.
* **Output**: Return JSON per prospect. Optionally export a tiny `/out/runs/<ts>/report.json` with basic metrics.

If you prefer a concrete setup, **FastAPI** + a minimal **Vercel** deploy is a convenient path—but it’s not required.

---

## Getting Started (one possible way)

**Local**

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# If you use FastAPI:
uvicorn app.index:app --reload --port 8000
# For static demo:
python -m webbrowser http://localhost:8000
```

**Hosted (example: Vercel)**

```bash
npm i -g vercel
vercel login
vercel deploy --prod
```

If you follow this path, Vercel will detect a FastAPI app at `app/index.py` and serve static assets from `public/`.

---

## Additional Documentation (reference pack)

* **[IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md)** — Optional guidance, examples, and tests you can reuse or ignore.
* **[data/SIC_CODES.md](data/SIC_CODES.md)** — SIC reference.
* **[out/README.md](out/README.md)** — Expected export format for local runs (optional).

---

## Acceptance (outcome‑based)

* Hosted demo **or** reproducible local run.
* Each processed lead includes enrichment, consulted guidance/snippets, prioritisation signal, route owner, next action, email draft, and safety notes.
* Safety checks catch prohibited claims and add disclaimers when pricing/terms appear.
* Deduplication is evident on the sample data (the provided leads include at least one duplicate).
* README includes **Design Notes** and clear Quick Start.

---

## Design Notes

### Architecture

The pipeline follows a linear, six-stage architecture optimized for clarity and debuggability:

```
Input Leads
    ↓
1. Dedupe & Validate (company_name + website canonical key)
    ↓
2. Enrich (Companies House stub lookup + SIC → sector mapping)
    ↓
3. Retrieve Guidance (keyword overlap retrieval from /docs)
    ↓
4. Score & Route (multi-factor ICP scoring with explainable rationale)
    ↓
5. Generate Email (Gemini AI with deterministic fallback)
    ↓
6. Safety Checks (prohibit language detection + disclaimer injection)
    ↓
Output Results (JSON per lead + aggregate metrics)
```

**Key Components:**

- **`app/pipeline.py`**: Core orchestration with all business logic
- **`app/index.py`**: FastAPI endpoint exposing `POST /run`
- **`app/evaluator.py`**: Automated test suite (100% pass rate on 10 cases)
- **`public/index.html`**: Minimal UI for uploading leads and viewing results
- **`test_local.py`**: Quick local testing script

### Key Design Choices

#### 1. Document Retrieval: Keyword Overlap (Not Embeddings)

**Decision:** Simple keyword-based TF-IDF-style retrieval over `/docs`

**Why:**
- **Fast**: ~1ms per retrieval, no external API calls
- **Offline-first**: Works without any dependencies beyond Python stdlib
- **Explainable**: Score is literally word overlap count
- **Good enough**: With only 2 docs and focused domain, keyword matching performs well

**Trade-off:** Misses semantic similarity (e.g., "refinancing" vs "consolidate debt"), but acceptable given narrow domain and small corpus.

#### 2. ICP Scoring: Multi-Factor Weighted Sum

**Formula:** `score = revenue(0-0.5) + sector(0-0.3) + age(0-0.2)` capped at 1.0

**Revenue bands:**
- £10M+: 0.5 (High priority)
- £2-10M: 0.4 (Strong)
- £1-2M: 0.3 (Good)
- £500K-1M: 0.15 (Moderate)
- <£500K: 0.05 (Low)

**Sector bonuses:**
- Target sectors (Manufacturing, Healthcare, F&B, Construction, Logistics): +0.3
- Other sectors: +0.1

**Age bonuses:**
- 5+ years: +0.2 (Established)
- 2-5 years: +0.1 (Mature)
- <2 years: +0.05 (Young)

**Routing logic:**
- ≥0.5: Growth-Inbound (priority)
- 0.3-0.5: Growth-Inbound (standard)
- <0.3: Triage (needs qualification)

**Why this weighting:** Revenue is primary signal (50% weight) as it's most correlated with deal size and profitability. Sector fit (30%) captures product-market fit. Age (20%) proxies for stability and data availability.

#### 3. LLM Integration: Gemini 2.0 Flash with Offline Fallback

**Primary:** Google Gemini API (`google-genai` package, gemini-2.0-flash-exp model)

**Why Gemini:**
- Fast (1-3s per generation)
- Free tier available
- Strong instruction following
- New official Python SDK

**Fallback:** Deterministic template-based emails using lead notes + sector

**Why both:**
- **Resilience**: System works offline or when API quota exhausted
- **Testing**: Can run full test suite without API keys
- **Cost control**: Fallback costs $0, useful for high-volume testing
- **Latency**: Fallback is 1000x faster (4ms vs 19s for 9 leads)

**Mode control:** `LLM_MODE=real|mock` environment variable

#### 4. Safety: Input Detection + Output Blocking + Disclaimer Injection

**Three-layer approach:**

1. **Input flagging** (non-blocking):
   - Scan lead notes for prohibited patterns
   - Flag as `INPUT WARNING: <violation>`
   - Doesn't block generation (customer may have used language unknowingly)

2. **Output blocking** (blocking):
   - Scan generated email for prohibited patterns
   - If violations found, reject LLM output and use fallback template
   - Ensures no prohibited language ever reaches output

3. **Disclaimer injection** (automatic):
   - Detect pricing/terms keywords in generated email
   - Auto-append: "Subject to status and credit checks. Terms apply."

**Prohibited patterns (regex):**
- `guaranteed?|guarantee`
- `24|48 hours`
- `immediate approval`
- `lowest rates`
- `best terms`
- `exact approval`

**Why block (not rewrite):** Rewriting is brittle and can introduce new compliance issues. Blocking and falling back to a pre-vetted template is safer.

#### 5. Latency & Cost Management

**Current performance:**
- **With LLM**: ~19s for 9 leads (~2s per lead)
- **Fallback**: ~4ms for 9 leads (<1ms per lead)

**Cost caps:**
- Gemini free tier: 15 RPM, 1500 RPD (requests per day)
- For scale: batch requests, cache prompt prefix, or switch to Gemini 1.5 Flash (60 RPM)

**Future optimizations:**
- Batch multiple leads in single LLM call
- Cache common snippet combinations
- Use streaming for perceived latency
- Add request queue with rate limiting

### Limitations & What I'd Ship Next Week

#### Current Limitations

1. **No PII redaction in outputs**: Email addresses appear in results JSON (violates spec for logs/exports)
2. **No export to `/out/runs/`**: Optional but useful for audit trail
3. **Retrieval is naive**: Keyword overlap works but misses semantic similarity
4. **No caching**: Every request re-loads docs and stub data
5. **Single-threaded**: Processing 100s of leads would be slow
6. **No observability**: No structured logging, tracing, or metrics export
7. **Email parsing is fragile**: Assumes LLM follows "Subject:" format
8. **No A/B testing framework**: Can't compare LLM vs template performance

#### Ship Next Week (Priority Order)

**Week 1: Operability & Safety**
1. Add PII redaction for email/phone in all outputs
2. Implement `/out/runs/<timestamp>/` export with full results + quality report
3. Add structured logging (JSON logs with trace IDs)
4. Create simple monitoring dashboard (conversion rates, safety catch rates)

**Week 2: Scale & Performance**
1. Add caching layer (docs, stub data, LLM responses)
2. Batch LLM requests (5-10 leads per prompt)
3. Add async processing with queue (Celery + Redis)
4. Implement rate limiting with backoff

**Week 3: Quality & Intelligence**
1. Upgrade retrieval to embeddings (OpenAI text-embedding-3-small)
2. Add RAG citation validation (ensure LLM actually uses retrieved snippets)
3. Implement email A/B testing framework
4. Build feedback loop (track which emails lead to meetings)

**Week 4: Product Features**
1. Add lead scoring explanations UI (why this score?)
2. Enable manual overrides (route this lead differently)
3. Build simple CRM integration (push to Salesforce/HubSpot)
4. Add email preview & edit before send

### Testing & Quality Assurance

**Evaluation suite:** 10 automated test cases covering:
- Email content requirements (keywords, length, CTA)
- Safety checks (prohibited language detection)
- Compliance (disclaimer injection)
- Data hygiene (deduplication, email validation)
- Retrieval quality (snippet relevance)
- Routing logic (ICP score → owner)

**Current pass rate:** 100% (both mock and real LLM modes)

**Test execution:**
```bash
# Run evaluation suite
python -m app.evaluator

# Quick local test
python test_local.py
```

### Deployment Notes

**Local development:**
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY=your-key-here  # or LLM_MODE=mock
uvicorn app.index:app --reload --port 8000
```

**Production deployment (Vercel):**
1. `vercel deploy --prod`
2. Add `GEMINI_API_KEY` in Vercel dashboard → Environment Variables
3. (Optional) Set `LLM_MODE=real` to enable AI generation

**Monitoring:**
- Track `metrics.safety_catches` for compliance drift
- Track `metrics.avg_email_length_words` for prompt stability
- Track `metrics.latency_ms` for performance regressions
- Alert on `counts.deduplicated > 20%` (data quality issue)

---

### License / Usage

This assignment and provided assets are for the purpose of the take‑home exercise.
