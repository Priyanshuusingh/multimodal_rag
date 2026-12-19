"""
Script to generate test templates and submissions:
- sample_template.docx
- good_submission.docx
- bad_submission.docx
- sample_template.pptx
- bad_submission.pptx
- sample_template.pdf
- bad_submission.pdf
"""

import os
import docx
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
import pptx
from pptx.util import Inches as PptxInches, Pt as PptxPt
from pptx.enum.text import PP_ALIGN
import fitz  # PyMuPDF


def create_sample_template_docx(path: str):
    doc = docx.Document()

    # Set normal style default line spacing and font
    if 'Normal' in doc.styles:
        doc.styles['Normal'].font.name = 'Times New Roman'
        doc.styles['Normal'].font.size = Pt(12)
        doc.styles['Normal'].paragraph_format.line_spacing = 1.5

    # Margins

    sec = doc.sections[0]

    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.5)

    # Footer with page number simulation
    footer = sec.footer
    f_p = footer.paragraphs[0]
    f_p.text = "Page 1 of 5 | Template Reference Document"
    f_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Title Page
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("Title Page: Machine Learning Research Report")
    r_title.font.name = "Times New Roman"
    r_title.font.size = Pt(16)
    r_title.font.bold = True

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run("[Insert Author Name and Affiliation]")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(12)

    doc.add_page_break()

    # Table of Contents
    p_toc = doc.add_paragraph()
    r_toc = p_toc.add_run("Table of Contents")
    r_toc.font.name = "Times New Roman"
    r_toc.font.size = Pt(14)
    r_toc.font.bold = True

    p_toc_item = doc.add_paragraph()
    p_toc_item.text = "1. Abstract ................................................ 2\n2. Introduction .......................................... 2\n3. Methodology .......................................... 3\n4. Conclusion ............................................. 4\n5. References ............................................. 5"

    # Abstract
    p_abs_h = doc.add_paragraph()
    r_abs_h = p_abs_h.add_run("Abstract")
    r_abs_h.font.name = "Times New Roman"
    r_abs_h.font.size = Pt(14)
    r_abs_h.font.bold = True
    p_abs_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.line_spacing = 1.5
    r_abs = p_abs.add_run(
        "This study provides a structured exploration of machine learning algorithms for automated compliance detection. "
        "We investigate supervised techniques and document layout representations to ensure academic fidelity."
    )
    r_abs.font.name = "Times New Roman"
    r_abs.font.size = Pt(12)

    # Introduction
    p_intro_h = doc.add_paragraph()
    r_intro_h = p_intro_h.add_run("Introduction")
    r_intro_h.font.name = "Times New Roman"
    r_intro_h.font.size = Pt(14)
    r_intro_h.font.bold = True
    p_intro_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_intro = doc.add_paragraph()
    p_intro.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_intro.paragraph_format.line_spacing = 1.5
    r_intro = p_intro.add_run(
        "Academic formatting requires meticulous attention to typography, margins, heading hierarchies, and bibliographic consistency. "
        "Prior literature emphasizes that consistent formatting fosters readability and professional presentation across scientific documents."
    )
    r_intro.font.name = "Times New Roman"
    r_intro.font.size = Pt(12)

    # Methodology
    p_meth_h = doc.add_paragraph()
    r_meth_h = p_meth_h.add_run("Methodology")
    r_meth_h.font.name = "Times New Roman"
    r_meth_h.font.size = Pt(14)
    r_meth_h.font.bold = True
    p_meth_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_meth = doc.add_paragraph()
    p_meth.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_meth.paragraph_format.line_spacing = 1.5
    r_meth = p_meth.add_run(
        "We employ multi-layer heuristic parsers to extract formatting properties from XML structures, followed by statistical validation. "
        "Tolerances are applied to prevent spurious deductions on minor rounding variances."
    )
    r_meth.font.name = "Times New Roman"
    r_meth.font.size = Pt(12)

    p_fig = doc.add_paragraph()
    p_fig.text = "Figure 1: Architectural diagram of the multi-stage evaluation pipeline."
    p_fig.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Conclusion
    p_conc_h = doc.add_paragraph()
    r_conc_h = p_conc_h.add_run("Conclusion")
    r_conc_h.font.name = "Times New Roman"
    r_conc_h.font.size = Pt(14)
    r_conc_h.font.bold = True
    p_conc_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_conc = doc.add_paragraph()
    p_conc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_conc.paragraph_format.line_spacing = 1.5
    r_conc = p_conc.add_run(
        "In conclusion, transparent scoring coupled with actionable guidance enables students to rapidly refine their academic documents."
    )
    r_conc.font.name = "Times New Roman"
    r_conc.font.size = Pt(12)

    # References
    p_ref_h = doc.add_paragraph()
    r_ref_h = p_ref_h.add_run("References")
    r_ref_h.font.name = "Times New Roman"
    r_ref_h.font.size = Pt(14)
    r_ref_h.font.bold = True
    p_ref_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_ref = doc.add_paragraph()
    p_ref.text = "[1] Smith, J. (2023). Principles of Document Verification. IEEE Trans. Softw. Eng.\n[2] Doe, A. (2022). Automated Typography Evaluation. ACM Comput. Surv."

    doc.save(path)


def create_good_submission_docx(path: str):
    doc = docx.Document()

    if 'Normal' in doc.styles:
        doc.styles['Normal'].font.name = 'Times New Roman'
        doc.styles['Normal'].font.size = Pt(12)
        doc.styles['Normal'].paragraph_format.line_spacing = 1.5

    sec = doc.sections[0]


    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.5)

    footer = sec.footer
    f_p = footer.paragraphs[0]
    f_p.text = "Page 1 | Student Alice Smith"
    f_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("Title Page: Deep Learning for Document Layout Analysis")
    r_title.font.name = "Times New Roman"
    r_title.font.size = Pt(16)
    r_title.font.bold = True

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.text = "Alice Smith - Student ID: 987654"

    doc.add_page_break()

    # TOC
    p_toc = doc.add_paragraph()
    r_toc = p_toc.add_run("Table of Contents")
    r_toc.font.name = "Times New Roman"
    r_toc.font.size = Pt(14)
    r_toc.font.bold = True

    # Abstract
    p_abs_h = doc.add_paragraph()
    r_abs_h = p_abs_h.add_run("Abstract")
    r_abs_h.font.name = "Times New Roman"
    r_abs_h.font.size = Pt(14)
    r_abs_h.font.bold = True
    p_abs_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.line_spacing = 1.5
    r_abs = p_abs.add_run(
        "This project investigates automated layout detection using neural network architectures. "
        "Experimental evaluations show superior precision across diverse document formatting styles."
    )
    r_abs.font.name = "Times New Roman"
    r_abs.font.size = Pt(12)

    # Introduction
    p_intro_h = doc.add_paragraph()
    r_intro_h = p_intro_h.add_run("Introduction")
    r_intro_h.font.name = "Times New Roman"
    r_intro_h.font.size = Pt(14)
    r_intro_h.font.bold = True
    p_intro_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_intro = doc.add_paragraph()
    p_intro.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_intro.paragraph_format.line_spacing = 1.5
    r_intro = p_intro.add_run(
        "Understanding document layout structures has become essential for automated archiving and verification. "
        "Academic compliance ensures that manuscripts meet institutional publication standards."
    )
    r_intro.font.name = "Times New Roman"
    r_intro.font.size = Pt(12)

    # Methodology
    p_meth_h = doc.add_paragraph()
    r_meth_h = p_meth_h.add_run("Methodology")
    r_meth_h.font.name = "Times New Roman"
    r_meth_h.font.size = Pt(14)
    r_meth_h.font.bold = True
    p_meth_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_meth = doc.add_paragraph()
    p_meth.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_meth.paragraph_format.line_spacing = 1.5
    r_meth = p_meth.add_run(
        "Our method extracts XML elements and calculates font frequency distributions. "
        "Heuristic tolerance thresholds prevent penalizing minor point-size rounding differences."
    )
    r_meth.font.name = "Times New Roman"
    r_meth.font.size = Pt(12)

    p_fig = doc.add_paragraph()
    p_fig.text = "Figure 1: Evaluation framework overview."
    p_fig.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Conclusion
    p_conc_h = doc.add_paragraph()
    r_conc_h = p_conc_h.add_run("Conclusion")
    r_conc_h.font.name = "Times New Roman"
    r_conc_h.font.size = Pt(14)
    r_conc_h.font.bold = True
    p_conc_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_conc = doc.add_paragraph()
    p_conc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_conc.paragraph_format.line_spacing = 1.5
    r_conc = p_conc.add_run(
        "In conclusion, our pipeline successfully automated formatting validation with high accuracy and transparent explanations."
    )
    r_conc.font.name = "Times New Roman"
    r_conc.font.size = Pt(12)

    # References
    p_ref_h = doc.add_paragraph()
    r_ref_h = p_ref_h.add_run("References")
    r_ref_h.font.name = "Times New Roman"
    r_ref_h.font.size = Pt(14)
    r_ref_h.font.bold = True
    p_ref_h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_ref = doc.add_paragraph()
    p_ref.text = "[1] Alice, S. (2024). Robust Document Parsing. Journal of AI Research."

    doc.save(path)


def create_bad_submission_docx(path: str):
    doc = docx.Document()

    # Bad Margins: 1.0cm instead of 2.5/3.0cm
    sec = doc.sections[0]
    sec.top_margin = Cm(1.0)
    sec.bottom_margin = Cm(1.0)
    sec.left_margin = Cm(1.0)
    sec.right_margin = Cm(1.0)

    # NO Footer / NO Page numbers

    # Wrong Title & Leftover Placeholder
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.LEFT  # Should be centered
    r_title = p_title.add_run("Title Page: Machine Learning Report")
    r_title.font.name = "Arial"  # Wrong font: Arial instead of Times New Roman
    r_title.font.size = Pt(11)  # Wrong size: 11 instead of 16
    r_title.font.bold = False  # Should be bold

    p_ph = doc.add_paragraph()
    p_ph.text = "Author: Your Name Here"  # Placeholder!

    # NO TOC

    # Abstract with Arial 10pt, left-aligned, single line spacing, spelling errors, repeated word
    p_abs_h = doc.add_paragraph()
    p_abs_h.text = "Abstract"
    p_abs_h.alignment = WD_ALIGN_PARAGRAPH.LEFT  # Wrong alignment

    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.LEFT  # Should be justified
    p_abs.paragraph_format.line_spacing = 1.0  # Should be 1.5
    r_abs = p_abs.add_run(
        "This is the the report describing our experyment in artificial technolagy. "
        "We tested multiple models with flawed parameters and incomplete evaluations."
    )
    r_abs.font.name = "Arial"  # Wrong font
    r_abs.font.size = Pt(10)  # Wrong size

    # MISSING Methodology section completely!

    # Conclusion comes BEFORE Introduction! (Order violation)
    doc.add_heading("Conclusion", level=1)
    p_conc = doc.add_paragraph()
    p_conc.text = "We concluded that more work is needed."

    # Introduction comes after Conclusion
    doc.add_heading("Introduction", level=1)
    p_intro = doc.add_paragraph()
    p_intro.text = "This introduction is placed out of order."

    # References
    doc.add_heading("References", level=1)


    doc.save(path)


def create_sample_pptx(path: str):
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Presentation Title"
    slide.placeholders[1].text = "Subtitle: Template Presentation"

    slide2 = prs.slides.add_slide(prs.slide_layouts[1])
    slide2.shapes.title.text = "Introduction"
    slide2.placeholders[1].text = "Key concept overview and methodology description."

    prs.save(path)


def create_sample_pdf(path: str, title: str = "Academic Research Report"):
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4

    # Top Margin ~ 70pt (~2.5cm)
    page.insert_text(fitz.Point(200, 80), title, fontsize=16, fontname="times-bold")
    page.insert_text(fitz.Point(100, 140), "Abstract", fontsize=14, fontname="times-bold")
    page.insert_text(
        fitz.Point(100, 170),
        "This is an academic study comparing automated document formatting checks against reference templates.",
        fontsize=12,
        fontname="times-roman",
    )
    page.insert_text(fitz.Point(100, 220), "Introduction", fontsize=14, fontname="times-bold")
    page.insert_text(
        fitz.Point(100, 250),
        "Document formatting is vital for institutional standards and scientific clarity.",
        fontsize=12,
        fontname="times-roman",
    )
    page.insert_text(fitz.Point(100, 300), "Conclusion", fontsize=14, fontname="times-bold")
    page.insert_text(
        fitz.Point(100, 330),
        "The proposed evaluation framework offers high accuracy and actionable feedback.",
        fontsize=12,
        fontname="times-roman",
    )
    page.insert_text(fitz.Point(280, 800), "Page 1", fontsize=10, fontname="times-roman")

    doc.save(path)
    doc.close()


def generate_all_samples(out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    t_docx = os.path.join(out_dir, "sample_template.docx")
    g_docx = os.path.join(out_dir, "good_submission.docx")
    b_docx = os.path.join(out_dir, "bad_submission.docx")
    t_pptx = os.path.join(out_dir, "sample_template.pptx")
    b_pptx = os.path.join(out_dir, "bad_submission.pptx")
    t_pdf = os.path.join(out_dir, "sample_template.pdf")
    b_pdf = os.path.join(out_dir, "bad_submission.pdf")

    print(f"Generating sample docx templates & submissions in {out_dir}...")
    create_sample_template_docx(t_docx)
    create_good_submission_docx(g_docx)
    create_bad_submission_docx(b_docx)

    print("Generating PPTX samples...")
    create_sample_pptx(t_pptx)
    create_sample_pptx(b_pptx)

    print("Generating PDF samples...")
    create_sample_pdf(t_pdf, "Reference Template Academic Report")
    create_sample_pdf(b_pdf, "Student Submission Academic Report")

    print("All sample files generated successfully.")


if __name__ == "__main__":
    generate_all_samples(os.path.join(os.path.dirname(__file__), "samples"))
