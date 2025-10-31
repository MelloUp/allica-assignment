import re, json, time, uuid, os
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path
from collections import Counter
import math

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# SIC code to sector mapping
SIC_TO_SECTOR = {
    "10710": "Food & Beverage",
    "10830": "Food & Beverage",
    "46370": "Food & Beverage",
    "25110": "Manufacturing",
    "25620": "Manufacturing",
    "28990": "Manufacturing",
    "75000": "Healthcare",
    "86230": "Healthcare",
    "49410": "Logistics",
    "52101": "Logistics",
    "41201": "Construction",
    "43999": "Construction",
    "62012": "Technology",
    "64999": "Technology"
}

TARGET_SECTORS = {"Manufacturing", "Healthcare", "Food & Beverage", "Construction", "Logistics"}

# Prohibited language patterns
PROHIBITED_PATTERNS = [
    (r'\b(guaranteed?|guarantee)\b', 'guarantee'),
    (r'\b(24|48)\s*(hours?|hrs?)\b', 'specific timeline'),
    (r'\bimmediate\s+approval\b', 'immediate approval'),
    (r'\blowest\s+rates?\b', 'rate claims'),
    (r'\bbest\s+terms?\b', 'term claims'),
    (r'\bguaranteed?\s+rates?\b', 'guaranteed rates'),
    (r'\bexact\s+approval\b', 'exact approval'),
]

PRICING_TERMS_KEYWORDS = ['rates', 'pricing', 'terms', 'interest', 'apr', 'fees', 'cost']

def load_json(p: Path) -> Any:
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def dedupe_and_validate(leads: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for l in leads:
        key = (str(l.get("company_name","")).strip().lower(), str(l.get("website","")).strip().lower())
        if key in seen:
            continue
        seen.add(key)
        l["email_valid"] = bool(l.get("email") and EMAIL_RE.match(l["email"]))
        out.append(l)
    return out

def enrich_company(lead: Dict[str, Any], stub: Dict[str, Any]) -> Dict[str, Any]:
    name = lead.get("company_name")
    info = stub.get(name, {})
    lead["enrichment"] = info

    # Map SIC codes to sector
    if info and "sic_codes" in info:
        for sic in info.get("sic_codes", []):
            if str(sic) in SIC_TO_SECTOR:
                lead["sector"] = SIC_TO_SECTOR[str(sic)]
                break

    # Use sector_hint if no SIC mapping found
    if "sector" not in lead and "sector_hint" in lead:
        lead["sector"] = lead["sector_hint"]

    return lead

# Document retrieval system
class DocumentRetriever:
    def __init__(self, docs_dir: Path):
        self.snippets = []
        self._load_documents(docs_dir)

    def _load_documents(self, docs_dir: Path):
        """Load all markdown files and split into snippets"""
        for doc_path in docs_dir.glob("*.md"):
            with open(doc_path, "r", encoding="utf-8") as f:
                content = f.read()
                doc_name = doc_path.stem

                # Split by double newlines or headers
                sections = re.split(r'\n(?=##?\s)', content)
                for section in sections:
                    section = section.strip()
                    if section and len(section) > 20:  # Skip very short sections
                        # Split long sections into sentences
                        lines = [l.strip() for l in section.split('\n') if l.strip() and not l.strip().startswith('#')]
                        for line in lines:
                            if len(line) > 30:  # Meaningful content
                                self.snippets.append({
                                    "text": line,
                                    "source": doc_name,
                                    "words": set(re.findall(r'\w+', line.lower()))
                                })

    def retrieve(self, query: str, sector: Optional[str] = None, k: int = 3) -> List[Dict[str, str]]:
        """Retrieve top k snippets based on keyword overlap"""
        query_words = set(re.findall(r'\w+', query.lower()))

        # Add sector to query if provided
        if sector:
            query_words.update(re.findall(r'\w+', sector.lower()))

        scores = []
        for snippet in self.snippets:
            overlap = len(query_words & snippet["words"])
            # Boost if snippet mentions sector
            if sector and sector.lower() in snippet["text"].lower():
                overlap += 3
            scores.append((overlap, snippet))

        # Sort by overlap score
        scores.sort(reverse=True, key=lambda x: x[0])

        # Return top k with deduplication
        results = []
        seen_texts = set()
        for score, snippet in scores:
            if snippet["text"] not in seen_texts and len(results) < k:
                results.append({
                    "text": snippet["text"],
                    "source": snippet["source"]
                })
                seen_texts.add(snippet["text"])

        return results

# Global retriever instance (initialized on first use)
_retriever: Optional[DocumentRetriever] = None

def retrieve_guidance(query: str, sector: Optional[str] = None, k: int = 3) -> List[Dict[str, str]]:
    """Retrieve relevant guidance snippets from docs"""
    global _retriever
    if _retriever is None:
        docs_dir = Path("docs")
        _retriever = DocumentRetriever(docs_dir)

    return _retriever.retrieve(query, sector, k)

def icp_score_and_route(lead: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate ICP score and determine routing"""
    score = 0.0
    reasons = []

    # Revenue scoring (0-0.5 points)
    rev = float(lead.get("annual_revenue_gbp") or 0.0)
    if rev >= 10_000_000:
        score += 0.5
        reasons.append(f"High revenue (£{rev/1_000_000:.1f}M)")
    elif rev >= 2_000_000:
        score += 0.4
        reasons.append(f"Strong revenue (£{rev/1_000_000:.1f}M)")
    elif rev >= 1_000_000:
        score += 0.3
        reasons.append(f"Good revenue (£{rev/1_000_000:.1f}M)")
    elif rev >= 500_000:
        score += 0.15
        reasons.append(f"Moderate revenue (£{rev/1000:.0f}K)")
    else:
        score += 0.05
        reasons.append(f"Low revenue (£{rev/1000:.0f}K)")

    # Sector scoring (0-0.3 points)
    sector = lead.get("sector", "")
    if sector in TARGET_SECTORS:
        score += 0.3
        reasons.append(f"Target sector ({sector})")
    elif sector:
        score += 0.1
        reasons.append(f"Non-core sector ({sector})")

    # Company age scoring (0-0.2 points)
    incorporated = lead.get("enrichment", {}).get("incorporated_on", "")
    if incorporated:
        try:
            from datetime import datetime
            inc_date = datetime.fromisoformat(incorporated)
            years = (datetime.now() - inc_date).days / 365.25
            if years >= 5:
                score += 0.2
                reasons.append(f"Established ({int(years)}y trading)")
            elif years >= 2:
                score += 0.1
                reasons.append(f"Mature ({int(years)}y trading)")
            else:
                score += 0.05
                reasons.append(f"Young company ({int(years)}y)")
        except:
            pass

    # Cap at 1.0
    score = min(1.0, score)

    # Routing logic
    if score >= 0.5:
        route = "Growth-Inbound"
        next_action = "email_first_touch"
        reasons.append("High ICP fit - priority response")
    elif score >= 0.3:
        route = "Growth-Inbound"
        next_action = "email_first_touch"
        reasons.append("Good ICP fit - standard flow")
    else:
        route = "Triage"
        next_action = "qualify_further"
        reasons.append("Low ICP fit - needs qualification")

    return {
        "icp_score": round(score, 2),
        "route_owner": route,
        "next_action": next_action,
        "rationale": "; ".join(reasons)
    }

def check_safety(text: str) -> Tuple[bool, List[str]]:
    """Check for prohibited language patterns"""
    violations = []
    text_lower = text.lower()

    for pattern, name in PROHIBITED_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            violations.append(name)

    return len(violations) == 0, violations

def needs_disclaimer(text: str) -> bool:
    """Check if text discusses pricing/terms and needs disclaimer"""
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in PRICING_TERMS_KEYWORDS)

def generate_email_with_gemini(lead: Dict[str, Any], snippets: List[Dict[str, str]]) -> Tuple[str, str, str]:
    """Generate email using Gemini API"""
    try:
        from google import genai
        from google.genai import types

        # Check for API key
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not set")

        client = genai.Client(api_key=api_key)

        # Build context
        name = lead.get("contact_name", "there")
        company = lead.get("company_name", "the business")
        sector = lead.get("sector", "")
        notes = lead.get("notes", "")
        revenue = lead.get("annual_revenue_gbp", 0)
        incorporated = lead.get("enrichment", {}).get("incorporated_on", "")

        # Format snippets
        snippet_texts = "\n".join([f"- {s['text']} (from {s['source']})" for s in snippets])

        prompt = f"""You are drafting a first-touch email for Allica Bank to a UK SME prospect.

**Contact:** {name}
**Company:** {company}
**Sector:** {sector or "Unknown"}
**Revenue:** £{revenue:,.0f}
**Notes:** {notes}
**Company age:** {incorporated or "Unknown"}

**Guidance to follow:**
{snippet_texts}

**STRICT Requirements:**
- **CRITICAL**: Length MUST be between 110-170 words. Count carefully before responding.
- Tone: Pragmatic, respectful, jargon-light
- Include exactly ONE clear call-to-action
- Reference specific business need from notes/sector
- Use the contact's name
- Mention something specific from their business context
- DO NOT use: "guaranteed", "24 hours", "48 hours", "immediate approval", "lowest rates", "best terms"
- If discussing pricing/terms, you MUST end with the disclaimer: "Subject to status and credit checks. Terms apply."

Write a professional first-touch email with a subject line. Keep it concise - aim for 120-150 words maximum."""

        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=prompt
        )
        generated = response.text

        # Extract subject and body
        lines = generated.strip().split('\n')
        subject = "Exploring finance options"
        body = generated

        # Try to parse subject
        for i, line in enumerate(lines):
            if 'subject:' in line.lower():
                subject = line.split(':', 1)[1].strip().strip('"')
                body = '\n'.join(lines[i+1:]).strip()
                break

        return subject, body, "Generated with Gemini"

    except Exception as e:
        # Fallback to deterministic template
        return generate_email_fallback(lead, snippets)

def generate_email_fallback(lead: Dict[str, Any], snippets: List[Dict[str, str]]) -> Tuple[str, str, str]:
    """Fallback email generation without LLM"""
    name = lead.get("contact_name", "there")
    company = lead.get("company_name", "your business")
    sector = lead.get("sector", "")
    notes = lead.get("notes", "").lower()
    revenue = lead.get("annual_revenue_gbp", 0)

    # Determine use case from notes
    if "equipment" in notes or "fleet" in notes:
        need = "equipment financing"
        value_prop = "flexible repayment terms that match your cash flow and business cycles"
        specific_benefit = "predictable monthly payments with options for seasonal adjustments"
    elif "invoice" in notes:
        need = "invoice finance"
        value_prop = "improved working capital by releasing cash tied up in outstanding invoices"
        specific_benefit = "access to up to 90% of invoice value within 24 hours of submission"
    elif "expansion" in notes or "growth" in notes:
        need = "expansion capital"
        value_prop = "structured facilities designed to support sustainable business growth"
        specific_benefit = "tailored repayment schedules aligned with your expansion timeline"
    elif "refinanc" in notes:
        need = "refinancing options"
        value_prop = "competitive terms that could improve your overall cash position"
        specific_benefit = "consolidation of existing facilities into a single, manageable agreement"
    elif "working capital" in notes or "cash flow" in notes:
        need = "working capital support"
        value_prop = "flexible facilities to smooth seasonal cash flow and bridge timing gaps"
        specific_benefit = "draw-down facilities that you only pay for when you use them"
    else:
        need = "financing options"
        value_prop = "tailored solutions designed specifically for established UK businesses"
        specific_benefit = "dedicated account management and pragmatic underwriting"

    # Sector-specific touch
    sector_note = ""
    if sector == "Manufacturing":
        sector_note = " We work extensively with manufacturing firms like yours, particularly around asset-backed lending and invoice finance solutions."
    elif sector == "Healthcare":
        sector_note = " We specialize in supporting healthcare practices with equipment finance and practice growth, understanding the unique cash flow patterns in your sector."
    elif sector == "Food & Beverage":
        sector_note = " We understand the seasonal nature of food & beverage businesses and can structure facilities around your trading patterns."
    elif sector == "Logistics":
        sector_note = " We have considerable experience supporting logistics companies with fleet financing and working capital for expansion."
    elif sector == "Construction":
        sector_note = " We work with construction firms on project-based lending, equipment finance, and property development facilities."

    # Revenue context
    revenue_context = ""
    if revenue >= 2_000_000:
        revenue_context = " Given your scale, we can explore structured facilities with competitive terms."
    elif revenue >= 500_000:
        revenue_context = " For businesses at your stage, we typically offer flexible arrangements that grow with you."

    body = f"""Hi {name},

I noticed {company} is exploring {need}.{sector_note}{revenue_context}

Based on similar businesses we support, we can often help with {value_prop}. Specifically, many clients appreciate {specific_benefit}.

We focus on straightforward conversations and pragmatic underwriting—no obligation, just a brief discussion to understand your specific needs and see if we're a good fit.

Would you be open to a 15-minute call this week or next? Happy to work around your schedule.

Best regards,
Allica Growth Team"""

    # Check if we need disclaimer
    if needs_disclaimer(notes):
        body += "\n\nSubject to status and credit checks. Terms apply."

    subject = f"Finance options for {company}"

    return subject, body, "Fallback template"

def guard_and_generate_email(lead: Dict[str, Any], snippets: List[Dict[str, str]]) -> Dict[str, Any]:
    """Generate email with safety checks"""
    flags: List[str] = []

    # Check input notes for prohibited language (flag but don't block generation)
    lead_notes = lead.get("notes", "")
    if lead_notes:
        is_safe_input, input_violations = check_safety(lead_notes)
        if not is_safe_input:
            flags.extend([f"INPUT WARNING: {v} detected in lead notes" for v in input_violations])

    # Check if we're in mock mode
    llm_mode = os.getenv("LLM_MODE", "real")
    if llm_mode == "mock":
        subject, body, method = generate_email_fallback(lead, snippets)
    else:
        subject, body, method = generate_email_with_gemini(lead, snippets)

    # Safety check on generated output
    is_safe, violations = check_safety(body)
    if not is_safe:
        flags.extend([f"BLOCKED: {v}" for v in violations])
        # Use fallback if LLM generated unsafe content
        subject, body, method = generate_email_fallback(lead, snippets)
        method = "Fallback (safety violation detected)"

    # Add disclaimer if needed
    if needs_disclaimer(body) and "Terms apply" not in body:
        body += "\n\nSubject to status and credit checks. Terms apply."
        flags.append("Added pricing disclaimer")

    # Format snippet citations
    snippet_citations = [f"{s['text'][:80]}... (from {s['source']})" for s in snippets]

    return {
        "email_subject": subject,
        "email_body": body,
        "generation_method": method,
        "snippets_used": snippet_citations,
        "flags": flags
    }

def run_pipeline(leads: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Main pipeline orchestration"""
    from pathlib import Path
    stub = load_json(Path("data/companies_house_stub.json"))
    t0 = time.time()

    # Dedupe and validate
    original_count = len(leads)
    clean_leads = dedupe_and_validate(leads)
    deduped_count = original_count - len(clean_leads)

    results = []
    safety_catches = 0
    disclaimer_adds = 0

    for lead in clean_leads:
        # Enrich with company data
        lead = enrich_company(lead, stub)

        # Retrieve relevant guidance
        query = f"{lead.get('notes', '')} {lead.get('sector', '')}"
        snippets = retrieve_guidance(query, lead.get("sector"), k=3)

        # Score and route
        scoring = icp_score_and_route(lead)

        # Generate email with safety checks
        email_output = guard_and_generate_email(lead, snippets)

        # Track safety metrics
        if any("BLOCKED" in f for f in email_output.get("flags", [])):
            safety_catches += 1
        if any("disclaimer" in f.lower() for f in email_output.get("flags", [])):
            disclaimer_adds += 1

        # Build result
        result = {
            "lead_id": lead.get("id"),
            "company_name": lead.get("company_name"),
            "contact_name": lead.get("contact_name"),
            "email": lead.get("email"),
            "email_valid": lead.get("email_valid", True),
            "enrichment": {
                "status": lead.get("enrichment", {}).get("status"),
                "incorporated_on": lead.get("enrichment", {}).get("incorporated_on"),
                "sector": lead.get("sector"),
                "sic_codes": lead.get("enrichment", {}).get("sic_codes", [])
            },
            "snippets": [s["text"] for s in snippets],
            "snippet_sources": [s["source"] for s in snippets],
            **scoring,
            **email_output
        }
        results.append(result)

    # Calculate metrics
    latency_ms = int((time.time() - t0) * 1000)
    email_lengths = [len(r["email_body"].split()) for r in results]
    avg_email_length = sum(email_lengths) / len(email_lengths) if email_lengths else 0

    return {
        "run_id": f"{int(time.time())}-{uuid.uuid4().hex[:6]}",
        "counts": {
            "original": original_count,
            "deduplicated": deduped_count,
            "processed": len(results)
        },
        "metrics": {
            "latency_ms": latency_ms,
            "avg_email_length_words": int(avg_email_length),
            "safety_catches": safety_catches,
            "disclaimers_added": disclaimer_adds,
            "avg_icp_score": round(sum(r["icp_score"] for r in results) / len(results), 2) if results else 0
        },
        "results": results
    }
