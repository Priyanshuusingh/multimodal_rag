"""
Template Checker page – rendered inside the Multimodal RAG Streamlit app
when the user clicks the "📋 Template Checker" button.
"""

import os
import sys
import io
import streamlit as st
import pandas as pd

# ─── Path setup so checker modules can be imported ────────────────────────────
_BASE = os.path.dirname(os.path.abspath(__file__))
_CHECKER_SITE = os.path.join(_BASE, "checker", "venv", "lib", "python3.10", "site-packages")
_CHECKER_SRC = os.path.join(_BASE, "checker", "template-checker")

for p in (_CHECKER_SITE, _CHECKER_SRC):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.parsers import parse_document
from app.rules import extract_rules_from_document, TemplateRules
from app.checks import run_all_checks
from app.report import (
    generate_submission_report,
    generate_batch_report,
    batch_report_to_dataframe,
    SingleSubmissionReport,
)


def render_checker():
    """Render the full Template Checker UI inside the main area."""

    # ── Session state defaults ────────────────────────────────────────────────
    if "checker_rules" not in st.session_state:
        st.session_state["checker_rules"] = None
    if "checker_batch_report" not in st.session_state:
        st.session_state["checker_batch_report"] = None
    if "checker_template_name" not in st.session_state:
        st.session_state["checker_template_name"] = None

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        """
    <div style="text-align:center; padding: 2rem 0 1rem;">
        <h1 style="font-size:2.8rem; font-weight:700; color:white; letter-spacing:-0.02em;">
            📋 Template <span style="color:#a78bfa;">Checker</span>
        </h1>
        <p style="color:#94a3b8; font-size:1rem;">
            Upload a reference template, review the extracted rules, and
            batch-check student submissions with transparent scoring.
        </p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # ── Step 1 – Upload Reference Template ────────────────────────────────────
    st.subheader("1️⃣  Reference Template")

    template_file = st.file_uploader(
        "Upload Teacher Template",
        type=["docx", "pdf", "pptx"],
        help="Upload the official assignment template (.docx preferred).",
        key="checker_template_uploader",
    )

    if template_file is not None and (
        st.session_state["checker_template_name"] != template_file.name
    ):
        with st.spinner("Parsing template and extracting rules…"):
            buffer = io.BytesIO(template_file.getvalue())
            parsed_template = parse_document(buffer, filename=template_file.name)
            rules = extract_rules_from_document(parsed_template)
            st.session_state["checker_rules"] = rules
            st.session_state["checker_template_name"] = template_file.name
        st.success(f"✅ Loaded rules from: **{template_file.name}**")

    # ── Step 2 – Rule Customization ───────────────────────────────────────────
    if st.session_state["checker_rules"] is not None:
        rules: TemplateRules = st.session_state["checker_rules"]

        st.subheader("2️⃣  Rule Customization")
        st.caption("Teacher has the final say on rules, tolerances, and weights.")

        col_w, col_t = st.columns(2)

        with col_w:
            with st.expander("⚖️ Grading Weights (%)", expanded=False):
                w_struct = st.slider("Structure", 0.0, 100.0, float(rules.weights.structure), 5.0, key="ck_w_struct")
                w_fmt = st.slider("Formatting & Alignment", 0.0, 100.0, float(rules.weights.formatting_alignment), 5.0, key="ck_w_fmt")
                w_spell = st.slider("Spelling & Grammar", 0.0, 100.0, float(rules.weights.spelling_grammar), 5.0, key="ck_w_spell")
                w_sim = st.slider("Content Similarity", 0.0, 100.0, float(rules.weights.content_similarity), 5.0, key="ck_w_sim")

                total_w = w_struct + w_fmt + w_spell + w_sim
                if total_w != 100.0:
                    st.warning(f"Weights sum to {total_w}%. Normalizing to 100% recommended.")
                rules.weights.structure = w_struct
                rules.weights.formatting_alignment = w_fmt
                rules.weights.spelling_grammar = w_spell
                rules.weights.content_similarity = w_sim

        with col_t:
            with st.expander("📏 Tolerances", expanded=False):
                tol_font = st.number_input("Font Size Tolerance (pt)", value=float(rules.tolerances.font_size_pt), step=0.1, key="ck_tol_font")
                tol_margin = st.number_input("Margin Tolerance (cm)", value=float(rules.tolerances.margin_cm), step=0.05, key="ck_tol_margin")
                rules.tolerances.font_size_pt = tol_font
                rules.tolerances.margin_cm = tol_margin

        with st.expander("📑 Required Sections", expanded=False):
            sec_text = st.text_area(
                "Required Section Titles (one per line)",
                value="\n".join(rules.required_sections),
                key="ck_sections",
            )
            rules.required_sections = [s.strip() for s in sec_text.splitlines() if s.strip()]
            rules.section_order_matters = st.checkbox("Enforce section sequence", value=rules.section_order_matters, key="ck_order")

        with st.expander("📚 Custom Dictionary", expanded=False):
            dict_text = st.text_area(
                "Allowed Custom Words / Jargon (comma separated)",
                value=", ".join(rules.custom_dictionary),
                key="ck_dict",
            )
            rules.custom_dictionary = [w.strip() for w in dict_text.split(",") if w.strip()]

        with st.expander("🔎 View Extracted Rules JSON", expanded=False):
            st.json(rules.dict(exclude_none=True))

    else:
        st.info("👆 Upload a template above to generate baseline rules.")
        return  # Nothing more to show until a template is loaded

    # ── Step 3 – Upload & Check Submissions ───────────────────────────────────
    st.markdown("---")
    st.subheader("3️⃣  Student Submissions")

    submission_files = st.file_uploader(
        "Upload Submissions (single or bulk)",
        type=["docx", "pdf", "pptx"],
        accept_multiple_files=True,
        help="Upload one or more student assignment files to check against the template.",
        key="checker_submission_uploader",
    )

    run_button = st.button("🚀 Run Compliance Check", type="primary", key="ck_run")

    if run_button:
        if not submission_files:
            st.error("Please upload at least one submission file.")
        else:
            with st.spinner(f"Evaluating {len(submission_files)} submission(s)…"):
                reports = []
                progress_bar = st.progress(0.0)
                for idx, sfile in enumerate(submission_files):
                    buffer = io.BytesIO(sfile.getvalue())
                    doc = parse_document(buffer, filename=sfile.name)
                    issues = run_all_checks(doc, st.session_state["checker_rules"])
                    rep = generate_submission_report(doc, st.session_state["checker_rules"], issues)
                    reports.append(rep)
                    progress_bar.progress((idx + 1) / len(submission_files))

                batch_report = generate_batch_report(reports)
                st.session_state["checker_batch_report"] = batch_report
                st.success(f"✅ Completed checks for {len(submission_files)} submission(s)!")

    # ── Results ───────────────────────────────────────────────────────────────
    if st.session_state["checker_batch_report"] is not None:
        batch = st.session_state["checker_batch_report"]

        st.markdown("---")
        st.header("📊 Class Results Overview")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Submissions Checked", batch.total_submissions)
        m2.metric("Class Average Score", f"{batch.average_score:.1f} / 100")
        m3.metric("Highest Score", f"{batch.highest_score:.1f}")
        m4.metric("Lowest Score", f"{batch.lowest_score:.1f}")

        df = batch_report_to_dataframe(batch)
        st.dataframe(df, use_container_width=True)

        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Download Class Summary CSV",
            data=csv_data,
            file_name="class_compliance_summary.csv",
            mime="text/csv",
            key="ck_csv",
        )

        # ── Individual Submission Inspector ───────────────────────────────────
        st.markdown("---")
        st.header("🔍 Individual Submission Inspector")

        sub_names = [f"{r.student_name} ({r.filename})" for r in batch.submissions]
        selected_idx = st.selectbox(
            "Select a submission to inspect:",
            range(len(sub_names)),
            format_func=lambda i: sub_names[i],
            key="ck_select",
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

        # Top Fixes
        st.markdown("### 🛠️ Top Recommended Fixes")
        for fix in selected_report.top_three_fixes:
            st.warning(fix)

        # Skipped checks
        if selected_report.skipped_or_approximate_checks:
            with st.expander("ℹ️ Skipped / Approximate Checks Notice"):
                for note in selected_report.skipped_or_approximate_checks:
                    st.write(f"- {note}")

        # All issues table
        st.markdown("### 📋 All Identified Issues")
        if selected_report.all_issues:
            issues_df = pd.DataFrame(selected_report.all_issues)
            display_cols = ["severity", "category", "location", "message", "found", "expected", "deduction"]
            st.dataframe(
                issues_df[[c for c in display_cols if c in issues_df.columns]],
                use_container_width=True,
            )
        else:
            st.success("🎉 No compliance issues detected! Document matches the template perfectly.")
