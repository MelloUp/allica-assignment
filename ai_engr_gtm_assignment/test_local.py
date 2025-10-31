#!/usr/bin/env python3
"""Quick local test script for the pipeline"""
import json
import os
from app.pipeline import run_pipeline

# Use mock mode for testing without API key
os.environ["LLM_MODE"] = "mock"

def main():
    print("=" * 60)
    print("ALLICA GTM PIPELINE - LOCAL TEST")
    print("=" * 60)
    print()

    # Load sample leads
    with open("data/leads_small.json", "r") as f:
        leads = json.load(f)

    print(f"Loaded {len(leads)} leads")
    print("Running pipeline...\n")

    # Run pipeline
    result = run_pipeline(leads)

    # Print summary
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Run ID: {result['run_id']}")
    print(f"Original leads: {result['counts']['original']}")
    print(f"Deduplicated: {result['counts']['deduplicated']}")
    print(f"Processed: {result['counts']['processed']}")
    print()
    print("Metrics:")
    for key, value in result['metrics'].items():
        print(f"  {key}: {value}")
    print()

    # Show first result
    if result['results']:
        first = result['results'][0]
        print("=" * 60)
        print(f"SAMPLE OUTPUT: {first['company_name']}")
        print("=" * 60)
        print(f"Contact: {first['contact_name']}")
        print(f"ICP Score: {first['icp_score']}")
        print(f"Route: {first['route_owner']} → {first['next_action']}")
        print(f"Rationale: {first['rationale']}")
        print()
        print("Email:")
        print(f"Subject: {first['email_subject']}")
        print()
        print(first['email_body'])
        print()
        if first['flags']:
            print(f"Flags: {', '.join(first['flags'])}")
        print()

    # Save full output
    output_file = "test_output.json"
    with open(output_file, "w") as f:
        json.dump(result, f, indent=2)
    print(f"Full output saved to {output_file}")


if __name__ == "__main__":
    main()
