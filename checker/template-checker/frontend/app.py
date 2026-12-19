"""
Streamlit Teacher Dashboard for Template Checker.
Allows teachers to upload templates, edit rules and weights,
batch-review student submissions, and inspect transparent deductions.
"""

import os
import sys
import io
import json
import streamlit as st
import pandas as pd

# Add app to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.parsers import parse_document
from app.rules import extract_rules_from_document, TemplateRules
from app.checks import run_all_checks
from app.report import (
    generate_submission_report,
    generate_batch_report,
    batch_report_to_dataframe,
    SingleSubmissionReport,
)

st.set_page_config(
    page_title="Template Checker - Teacher Dashboard",
    page_icon="📋",
    layout="wide",
)

st.title("📋 Template Compliance & Grading Checker")
st.markdown(
    "Upload a reference template, review extracted formatting & structure rules, "
    "and check student assignments with transparent, per-issue scoring."
)

# Initialize Session State
if "rules" not in st.session_state:
    st.session_state["rules"] = None
if "batch_report" not in st.session_state:
    st.session_state["batch_report"] = None
if "template_name" not in st.session_state:
    st.session_state["template_name"] = None

# Sidebar: Template Upload & Rule Review
with st.sidebar:
    st.header("1. Reference Template")
    template_file = st.file_uploader(
        "Upload Teacher Template",
        type=["docx", "pdf", "pptx"],
        help="Upload the official assignment template (.docx preferred).",
    )

    if template_file is not None and (
        st.session_state["template_name"] != template_file.name
    ):
        with st.spinner("Parsing template and extracting rules..."):
            buffer = io.BytesIO(template_file.getvalue())
            parsed_template = parse_document(buffer, filename=template_file.name)
            rules = extract_rules_from_document(parsed_template)
            st.session_state["rules"] = rules
            st.session_state["template_name"] = template_file.name
        st.success(f"Loaded rules from: {template_file.name}")

    st.markdown("---")
    st.header("2. Rule Customization")
    st.caption("Teacher has the final say on rules, tolerances, and weights.")

    if st.session_state["rules"] is not None:
        rules: TemplateRules = st.session_state["rules"]

        # Category Weights
        with st.expander("⚖️ Grading Weights (%)", expanded=False):
            w_struct = st.slider("Structure", 0.0, 100.0, float(rules.weights.structure), 5.0)
            w_fmt = st.slider("Formatting & Alignment", 0.0, 100.0, float(rules.weights.formatting_alignment), 5.0)
            w_spell = st.slider("Spelling & Grammar", 0.0, 100.0, float(rules.weights.spelling_grammar), 5.0)
            w_sim = st.slider("Content Similarity", 0.0, 100.0, float(rules.weights.content_similarity), 5.0)

            total_w = w_struct + w_fmt + w_spell + w_sim
            if total_w != 100.0:
                st.warning(f"Weights sum to {total_w}%. Normalizing to 100% recommended.")
            rules.weights.structure = w_struct
            rules.weights.formatting_alignment = w_fmt
            rules.weights.spelling_grammar = w_spell
            rules.weights.content_similarity = w_sim

        # Tolerances
        with st.expander("📏 Tolerances", expanded=False):
            tol_font = st.number_input("Font Size Tolerance (pt)", value=float(rules.tolerances.font_size_pt), step=0.1)
            tol_margin = st.number_input("Margin Tolerance (cm)", value=float(rules.tolerances.margin_cm), step=0.05)
            rules.tolerances.font_size_pt = tol_font
            rules.tolerances.margin_cm = tol_margin

        # Required Sections
        with st.expander("📑 Required Sections", expanded=False):
            sec_text = st.text_area(
                "Required Section Titles (one per line)",
                value="\n".join(rules.required_sections),
            )
            rules.required_sections = [s.strip() for s in sec_text.splitlines() if s.strip()]
            rules.section_order_matters = st.checkbox("Enforce section sequence", value=rules.section_order_matters)

        # Custom Dictionary
        with st.expander("📚 Custom Dictionary", expanded=False):
            dict_text = st.text_area(
                "Allowed Custom Words / Jargon (comma separated)",
                value=", ".join(rules.custom_dictionary),
            )
            rules.custom_dictionary = [w.strip() for w in dict_text.split(",") if w.strip()]

        st.json(rules.dict(exclude_none=True), expanded=False)
    else:
        st.info("Upload a template above to generate baseline rules.")

# Main Screen: Submissions Check
st.subheader("3. Student Submissions")
submission_files = st.file_uploader(
    "Upload Submissions (single or bulk)",
    type=["docx", "pdf", "pptx"],
    accept_multiple_files=True,
    help="Upload one or more student assignment files to check against the template.",
)

col_act1, col_act2 = st.columns([1, 4])
with col_act1:
    run_button = st.button("🚀 Run Compliance Check", type="primary", disabled=st.session_state["rules"] is None)

if run_button:
    if not submission_files:
        st.error("Please upload at least one submission file.")
    elif st.session_state["rules"] is None:
        st.error("Please upload a reference template first.")
    else:
        with st.spinner(f"Evaluating {len(submission_files)} submission(s)..."):
            reports = []
            progress_bar = st.progress(0.0)

            for idx, sfile in enumerate(submission_files):
                buffer = io.BytesIO(sfile.getvalue())
                doc = parse_document(buffer, filename=sfile.name)
                issues = run_all_checks(doc, st.session_state["rules"])
                rep = generate_submission_report(doc, st.session_state["rules"], issues)
                reports.append(rep)
                progress_bar.progress((idx + 1) / len(submission_files))

            batch_report = generate_batch_report(reports)
            st.session_state["batch_report"] = batch_report
            st.success(f"Completed checks for {len(submission_files)} submission(s)!")

# Display Results
if st.session_state["batch_report"] is not None:
    batch: SingleSubmissionReport = st.session_state["batch_report"]

    st.markdown("---")
    st.header("📊 Class Results Overview")

    # Metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Submissions Checked", batch.total_submissions)
    m2.metric("Class Average Score", f"{batch.average_score:.1f} / 100")
    m3.metric("Highest Score", f"{batch.highest_score:.1f}")
    m4.metric("Lowest Score", f"{batch.lowest_score:.1f}")

    # Summary Table
    df = batch_report_to_dataframe(batch)
    st.dataframe(df, use_container_width=True)

    # Download CSV
    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "📥 Download Class Summary CSV",
        data=csv_data,
        file_name="class_compliance_summary.csv",
        mime="text/csv",
    )

    st.markdown("---")
    st.header("🔍 Individual Submission Inspector")

    sub_names = [f"{r.student_name} ({r.filename})" for r in batch.submissions]
    selected_idx = st.selectbox(
        "Select a submission to inspect:",
        range(len(sub_names)),
        format_func=lambda i: sub_names[i],
    )

    selected_report = batch.submissions[selected_idx]

    c_score1, c_score2 = st.columns([1, 2])
    with c_score1:
        st.subheader(f"Score: {selected_report.overall_score} / 100")
        st.caption(f"Student: **{selected_report.student_name}** | File: `{selected_report.filename}`")
        st.caption(f"Pages: {selected_report.page_count} | Words: {selected_report.word_count}")

    with c_score2:
        st.markdown("**Category Breakdown:**")
        cats = selected_report.category_scores
        for c_key, c_data in cats.items():
            st.write(
                f"- **{c_data['category_name']}** ({c_data['weight_pct']}%): "
                f"`{c_data['raw_score']}/100` "
                f"(Penalty: -{c_data['penalty']} pts | {c_data['issue_count']} issues)"
            )
        st.info(f"📐 **Formula:** {selected_report.formula_explanation}")

    # Top Three Fixes
    st.markdown("### 🛠️ Top Recommended Fixes")
    for fix in selected_report.top_three_fixes:
        st.warning(fix)

    # Skipped or Approximate Checks Notice
    if selected_report.skipped_or_approximate_checks:
        with st.expander("ℹ️ Skipped / Approximate Checks Notice"):
            for note in selected_report.skipped_or_approximate_checks:
                st.write(f"- {note}")

    # Detailed Issues List
    st.markdown("### 📋 All Identified Issues")
    if selected_report.all_issues:
        issues_df = pd.DataFrame(selected_report.all_issues)
        display_cols = ["severity", "category", "location", "message", "found", "expected", "deduction"]
        st.dataframe(
            issues_df[[c for c in display_cols if c in issues_df.columns]],
            use_container_width=True,
        )
    else:
        st.success("🎉 No compliance issues detected! Document matches the template requirements perfectly.")
