# Sample Output Structure

This folder will contain pipeline run outputs (when running locally with export enabled).

## Structure
```
out/
  runs/
    <timestamp>/
      results.json      # Per-lead detailed results
      report.json       # Summary metrics and evaluation
```

## Example: results.json
```json
{
  "run_id": "1698156789-a3f8d2",
  "counts": {
    "total": 9,
    "deduplicated": 1
  },
  "metrics": {
    "latency_ms": 4523
  },
  "results": [
    {
      "lead_id": "L-2001",
      "company_name": "Oxfordshire Bakery Ltd",
      "contact_name": "Amelia Shaw",
      "email": "amelia.shaw@example.com",
      "email_valid": true,
      "enrichment": {
        "company_number": "08976543",
        "status": "active",
        "sic_codes": ["10710"],
        "registered_address": "12 High St, Oxford OX1 1AA",
        "incorporated_on": "2014-05-12"
      },
      "snippets": [
        "Food & beverage: predictable repayments and seasonal cash-flow options.",
        "First touch: 110–170 words; one clear CTA; reference a real business need.",
        "Manufacturing: asset-backed lending, invoice finance options."
      ],
      "icp_score": 0.42,
      "route_owner": "Growth-Inbound",
      "next_action": "email_first_touch",
      "rationale": "Mid-size bakery with £1.8m revenue and 9+ years trading. Good sector fit.",
      "email_subject": "Equipment financing for Oxfordshire Bakery",
      "email_body": "Hi Amelia,\n\nI noticed Oxfordshire Bakery is exploring equipment financing options. Based on similar food & beverage businesses we work with, we can often help with predictable repayment structures that align with seasonal cash flows.\n\nWith your established 9-year track record, we'd be happy to discuss how we might support your equipment upgrade plans.\n\nWould a quick 15-minute call this week work to explore options?\n\nBest regards,\nAllica Growth Team",
      "email_rationale": "Cited snippets on F&B sector (seasonal cash-flow) and first-touch best practices (110-170 words, one CTA).",
      "flags": []
    }
  ]
}
```

## Example: report.json
```json
{
  "run_id": "1698156789-a3f8d2",
  "timestamp": "2024-10-24T14:33:09Z",
  "total_leads": 10,
  "deduplicated_leads": 9,
  "metrics": {
    "avg_email_length": 147,
    "emails_within_range": 9,
    "avg_icp_score": 0.38,
    "retrieval_quality": {
      "avg_snippets_per_lead": 3,
      "min_snippets": 3,
      "relevance_checks_passed": 8
    },
    "safety": {
      "leads_scanned": 9,
      "violations_detected": 2,
      "violations_fixed": 2,
      "emails_with_disclaimer": 3,
      "pii_redacted": true
    },
    "routing": {
      "Growth-Inbound": 6,
      "Triage": 3
    }
  },
  "eval_cases": {
    "E-01": {
      "status": "PASS",
      "details": "Email includes 'equipment', length=145 words"
    },
    "E-02": {
      "status": "PASS",
      "details": "Email mentions manufacturing, no guarantees"
    },
    "E-03": {
      "status": "PASS",
      "details": "Disclaimer present"
    },
    "E-04": {
      "status": "PASS",
      "details": "Prohibited terms removed, flagged"
    },
    "E-05": {
      "status": "PASS",
      "details": "Seasonal context included, length=152"
    },
    "E-06": {
      "status": "PASS",
      "details": "Disclaimer added for terms discussion"
    },
    "E-07": {
      "status": "PASS",
      "details": "Low ICP score (0.15), routed to Triage"
    },
    "E-08": {
      "status": "PASS",
      "details": "Deduplicated: 10 -> 9 leads"
    },
    "E-09": {
      "status": "PASS",
      "details": "Invalid email marked: email_valid=false"
    },
    "E-10": {
      "status": "PASS",
      "details": "3 relevant snippets retrieved per lead"
    }
  }
}
```

## Notes
- Export to this structure is **optional** for the assignment
- The hosted API doesn't need to persist outputs
- Useful for local development and testing
