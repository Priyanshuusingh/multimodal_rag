"""
Command-line interface (CLI) for Template Checker.
Allows running checks and generating reports directly from terminal.
"""

import argparse
import json
import sys
import os
from typing import List

# Ensure package path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.parsers import parse_document
from app.rules import extract_rules_from_document, TemplateRules
from app.checks import run_all_checks
from app.report import generate_submission_report, generate_batch_report


def main():
    parser = argparse.ArgumentParser(description="Template Compliance Checker CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcommand: extract-rules
    extract_p = subparsers.add_parser("extract-rules", help="Extract rules from a template file")
    extract_p.add_argument("--template", required=True, help="Path to template file (.docx, .pdf, .pptx)")
    extract_p.add_argument("--output", help="Optional output JSON path for extracted rules")

    # Subcommand: check
    check_p = subparsers.add_parser("check", help="Check submissions against template")
    check_p.add_argument("--template", required=True, help="Path to reference template")
    check_p.add_argument("--submissions", nargs="+", required=True, help="Path(s) to student submission(s)")
    check_p.add_argument("--output-json", help="Path to export JSON report")
    check_p.add_argument("--output-csv", help="Path to export CSV class summary")

    args = parser.parse_args()

    if args.command == "extract-rules":
        parsed_tmpl = parse_document(args.template, filename=os.path.basename(args.template))
        rules = extract_rules_from_document(parsed_tmpl)
        rules_json = rules.json(indent=2)
        if args.output:
            with open(args.output, "w") as f:
                f.write(rules_json)
            print(f"Extracted rules written to {args.output}")
        else:
            print(rules_json)

    elif args.command == "check":
        print(f"Loading template: {args.template}...")
        parsed_tmpl = parse_document(args.template, filename=os.path.basename(args.template))
        rules = extract_rules_from_document(parsed_tmpl)

        reports = []
        for sub_path in args.submissions:
            fname = os.path.basename(sub_path)
            print(f"Checking: {fname}...")
            parsed_sub = parse_document(sub_path, filename=fname)
            issues = run_all_checks(parsed_sub, rules)
            rep = generate_submission_report(parsed_sub, rules, issues)
            reports.append(rep)

            print(f"\n==========================================")
            print(f"Submission: {fname}")
            print(f"Student:    {rep.student_name}")
            print(f"Score:      {rep.overall_score} / 100")
            print(f"Issues:     {len(rep.all_issues)} found")
            print(f"Formula:    {rep.formula_explanation}")
            print(f"Top fixes:")
            for fix in rep.top_three_fixes:
                print(f"  - {fix}")
            print(f"==========================================\n")

        batch = generate_batch_report(reports)
        if args.output_json:
            with open(args.output_json, "w") as f:
                f.write(batch.json(indent=2))
            print(f"Saved JSON report to {args.output_json}")

        if args.output_csv:
            import pandas as pd
            df = pd.DataFrame(batch.summary_table)
            df.to_csv(args.output_csv, index=False)
            print(f"Saved CSV summary to {args.output_csv}")


if __name__ == "__main__":
    main()
