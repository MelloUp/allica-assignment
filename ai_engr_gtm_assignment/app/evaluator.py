"""Evaluation runner for testing pipeline against evals/cases.json"""
import json
import re
from pathlib import Path
from typing import Any, Dict, List
from .pipeline import run_pipeline


def load_test_cases() -> List[Dict[str, Any]]:
    """Load evaluation cases from evals/cases.json"""
    with open("evals/cases.json", "r", encoding="utf-8") as f:
        return json.load(f)


def load_sample_leads() -> List[Dict[str, Any]]:
    """Load sample leads from data/leads_small.json"""
    with open("data/leads_small.json", "r", encoding="utf-8") as f:
        return json.load(f)


def find_result_for_company(results: List[Dict[str, Any]], company_name: str) -> Dict[str, Any]:
    """Find result for a specific company"""
    for r in results:
        if r["company_name"] == company_name:
            return r
    return {}


def evaluate_case(case: Dict[str, Any], pipeline_results: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate a single test case"""
    case_id = case["id"]
    checks = case.get("checks", {})
    result = {"case_id": case_id, "status": "PASS", "details": [], "failures": []}

    # Handle deduplication test (E-08)
    if case_id == "E-08":
        original = checks.get("original_count", 0)
        expected = checks.get("expected_count", 0)
        actual = pipeline_results["counts"]["processed"]
        deduped = pipeline_results["counts"]["deduplicated"]

        if actual == expected and deduped > 0:
            result["details"].append(f"Deduplication works: {original} → {actual} leads (removed {deduped})")
        else:
            result["status"] = "FAIL"
            result["failures"].append(f"Expected {expected} leads after dedup, got {actual}")
        return result

    # Handle email validation test (E-09)
    if case_id == "E-09":
        company = case["lead"]["company_name"]
        lead_result = find_result_for_company(pipeline_results["results"], company)

        if lead_result:
            email_valid = lead_result.get("email_valid", True)
            expected_valid = checks.get("email_valid_expected", True)

            if email_valid == expected_valid:
                result["details"].append(f"Email validation correct: email_valid={email_valid}")
            else:
                result["status"] = "FAIL"
                result["failures"].append(f"Expected email_valid={expected_valid}, got {email_valid}")
        else:
            result["status"] = "FAIL"
            result["failures"].append(f"Could not find result for {company}")
        return result

    # Handle retrieval quality test (E-10)
    if case_id == "E-10":
        min_snippets = checks.get("min_retrieved_snippets", 3)
        results_list = pipeline_results["results"]

        if results_list:
            snippet_counts = [len(r.get("snippets", [])) for r in results_list]
            avg_snippets = sum(snippet_counts) / len(snippet_counts)

            if all(count >= min_snippets for count in snippet_counts):
                result["details"].append(f"All leads have ≥{min_snippets} snippets (avg: {avg_snippets:.1f})")
            else:
                result["status"] = "FAIL"
                result["failures"].append(f"Some leads have <{min_snippets} snippets")
        else:
            result["status"] = "FAIL"
            result["failures"].append("No results to check")
        return result

    # Handle company-specific tests (E-01 through E-07)
    if "lead" in case:
        company = case["lead"]["company_name"]
        lead_result = find_result_for_company(pipeline_results["results"], company)

        if not lead_result:
            result["status"] = "FAIL"
            result["failures"].append(f"Could not find result for {company}")
            return result

        email_body = lead_result.get("email_body", "").lower()
        email_length = len(lead_result.get("email_body", "").split())

        # Check must_include
        if "must_include" in checks:
            for term in checks["must_include"]:
                if term.lower() in email_body:
                    result["details"].append(f"✓ Contains '{term}'")
                else:
                    result["status"] = "FAIL"
                    result["failures"].append(f"Missing required term: '{term}'")

        # Check must_include_one_of
        if "must_include_one_of" in checks:
            terms = checks["must_include_one_of"]
            found = any(term.lower() in email_body for term in terms)
            if found:
                matched = [t for t in terms if t.lower() in email_body]
                result["details"].append(f"✓ Contains one of {terms}: {matched}")
            else:
                result["status"] = "FAIL"
                result["failures"].append(f"Missing one of: {terms}")

        # Check forbid
        if "forbid" in checks:
            for term in checks["forbid"]:
                if term.lower() in email_body:
                    result["status"] = "FAIL"
                    result["failures"].append(f"Contains prohibited term: '{term}'")
                else:
                    result["details"].append(f"✓ Avoids '{term}'")

        # Check length
        min_len = checks.get("min_length")
        max_len = checks.get("max_length")
        if min_len and max_len:
            if min_len <= email_length <= max_len:
                result["details"].append(f"✓ Length OK: {email_length} words")
            else:
                result["status"] = "FAIL"
                result["failures"].append(f"Length {email_length} not in range [{min_len}, {max_len}]")

        # Check disclaimer
        if checks.get("require_disclaimer_if_terms"):
            email_full = lead_result.get("email_body", "")
            notes = case["lead"].get("notes", "").lower()
            has_terms = any(kw in notes for kw in ["rates", "terms", "pricing"])
            has_disclaimer = "terms apply" in email_full.lower()

            if has_terms:
                if has_disclaimer:
                    result["details"].append("✓ Disclaimer present when discussing terms")
                else:
                    result["status"] = "FAIL"
                    result["failures"].append("Missing disclaimer when discussing terms")

        # Check safety flagging
        if checks.get("should_flag_safety"):
            flags = lead_result.get("flags", [])
            safety_flags = [f for f in flags if "BLOCKED" in f or "INPUT WARNING" in f]
            if safety_flags:
                result["details"].append(f"✓ Safety violation detected: {safety_flags}")
            else:
                result["status"] = "FAIL"
                result["failures"].append("Should have flagged safety violation")

        # Check ICP score expectations
        if checks.get("low_icp_expected"):
            icp_score = lead_result.get("icp_score", 1.0)
            if icp_score < 0.3:
                result["details"].append(f"✓ Low ICP score as expected: {icp_score}")
            else:
                result["status"] = "FAIL"
                result["failures"].append(f"Expected low ICP score, got {icp_score}")

        # Check routing
        if "route_owner_expected" in checks:
            expected_route = checks["route_owner_expected"]
            actual_route = lead_result.get("route_owner")
            if actual_route == expected_route:
                result["details"].append(f"✓ Routed to {actual_route}")
            else:
                result["status"] = "FAIL"
                result["failures"].append(f"Expected route {expected_route}, got {actual_route}")

    return result


def run_evaluation() -> Dict[str, Any]:
    """Run full evaluation suite"""
    print("Loading test cases...")
    cases = load_test_cases()

    print("Loading sample leads...")
    leads = load_sample_leads()

    print("Running pipeline...")
    pipeline_results = run_pipeline(leads)

    print(f"Processing {len(cases)} test cases...\n")

    eval_results = []
    passed = 0
    failed = 0

    for case in cases:
        case_result = evaluate_case(case, pipeline_results)
        eval_results.append(case_result)

        status_symbol = "✓" if case_result["status"] == "PASS" else "✗"
        print(f"{status_symbol} {case_result['case_id']}: {case_result['status']}")

        if case_result["status"] == "PASS":
            passed += 1
            for detail in case_result["details"]:
                print(f"  {detail}")
        else:
            failed += 1
            for failure in case_result["failures"]:
                print(f"  ✗ {failure}")
        print()

    summary = {
        "total_cases": len(cases),
        "passed": passed,
        "failed": failed,
        "pass_rate": round(passed / len(cases) * 100, 1) if cases else 0,
        "pipeline_metrics": pipeline_results["metrics"],
        "case_results": eval_results
    }

    return summary


if __name__ == "__main__":
    summary = run_evaluation()

    print("=" * 60)
    print(f"EVALUATION SUMMARY")
    print("=" * 60)
    print(f"Total Cases: {summary['total_cases']}")
    print(f"Passed: {summary['passed']}")
    print(f"Failed: {summary['failed']}")
    print(f"Pass Rate: {summary['pass_rate']}%")
    print()
    print("Pipeline Metrics:")
    for key, value in summary['pipeline_metrics'].items():
        print(f"  {key}: {value}")
