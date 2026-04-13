import streamlit as st
import os
import json
import re
from PyPDF2 import PdfReader
from anthropic import Anthropic

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="wide",
)

# ── Constants ────────────────────────────────────────────────────────────────
ATS_KEYWORDS = {
    "data_science": [
        "python", "r", "sql", "machine learning", "deep learning", "nlp",
        "natural language processing", "tensorflow", "pytorch", "scikit-learn",
        "pandas", "numpy", "data visualization", "tableau", "power bi",
        "statistics", "a/b testing", "regression", "classification",
        "clustering", "neural network", "data pipeline", "etl", "spark",
        "hadoop", "aws", "azure", "gcp", "docker", "git", "jupyter",
        "data cleaning", "data wrangling", "feature engineering",
        "model deployment", "api", "rest", "agile",
    ],
    "software_engineer": [
        "python", "java", "javascript", "typescript", "c++", "go", "rust",
        "react", "node.js", "sql", "nosql", "mongodb", "postgresql",
        "docker", "kubernetes", "aws", "azure", "gcp", "ci/cd",
        "git", "github", "rest", "api", "microservices", "agile", "scrum",
        "unit testing", "integration testing", "system design",
        "data structures", "algorithms", "linux", "terraform",
    ],
    "data_analyst": [
        "sql", "excel", "python", "r", "tableau", "power bi", "looker",
        "data visualization", "statistics", "reporting", "dashboard",
        "etl", "data cleaning", "data modeling", "a/b testing",
        "google analytics", "business intelligence", "kpi", "metrics",
        "pivot table", "vlookup", "regression", "forecasting",
    ],
}

SECTION_CHECKLIST = [
    "contact information",
    "professional summary",
    "work experience",
    "education",
    "skills",
]

OPTIONAL_SECTIONS = [
    "certifications",
    "projects",
    "publications",
    "volunteer",
    "awards",
    "languages",
]


# ── Helper Functions ─────────────────────────────────────────────────────────
def extract_text_from_pdf(uploaded_file) -> str:
    """Extract text content from an uploaded PDF file."""
    reader = PdfReader(uploaded_file)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text.strip()


def extract_text_from_txt(uploaded_file) -> str:
    """Extract text from a plain text file."""
    return uploaded_file.read().decode("utf-8").strip()


def get_resume_text(uploaded_file) -> str:
    """Route file to the correct text extractor."""
    name = uploaded_file.name.lower()
    if name.endswith(".pdf"):
        return extract_text_from_pdf(uploaded_file)
    elif name.endswith(".txt"):
        return extract_text_from_txt(uploaded_file)
    else:
        st.error("Unsupported file format. Please upload a PDF or TXT file.")
        return ""


def calculate_ats_score(resume_text: str, job_category: str) -> dict:
    """Calculate ATS compatibility score based on keyword matching and structure."""
    text_lower = resume_text.lower()
    results = {}

    # 1. Keyword matching
    keywords = ATS_KEYWORDS.get(job_category, ATS_KEYWORDS["data_science"])
    found = [kw for kw in keywords if kw in text_lower]
    missing = [kw for kw in keywords if kw not in text_lower]
    keyword_score = min(100, int((len(found) / len(keywords)) * 100))

    results["keyword_score"] = keyword_score
    results["keywords_found"] = found
    results["keywords_missing"] = missing

    # 2. Section detection
    sections_found = []
    sections_missing = []
    for section in SECTION_CHECKLIST:
        # Check for common variations of section headers
        variations = [section, section.replace(" ", ""), section.upper()]
        if any(v in text_lower for v in variations):
            sections_found.append(section)
        else:
            sections_missing.append(section)

    section_score = int((len(sections_found) / len(SECTION_CHECKLIST)) * 100)
    results["section_score"] = section_score
    results["sections_found"] = sections_found
    results["sections_missing"] = sections_missing

    # 3. Optional sections bonus
    optional_found = [s for s in OPTIONAL_SECTIONS if s in text_lower]
    results["optional_sections"] = optional_found

    # 4. Formatting checks
    format_checks = {}
    format_checks["has_email"] = bool(
        re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", resume_text)
    )
    format_checks["has_phone"] = bool(
        re.search(r"[\+]?[\d\s\-\(\)]{10,}", resume_text)
    )
    format_checks["has_linkedin"] = "linkedin" in text_lower
    format_checks["reasonable_length"] = 300 <= len(resume_text.split()) <= 1000
    format_checks["has_action_verbs"] = any(
        verb in text_lower
        for verb in [
            "managed", "developed", "created", "analyzed", "implemented",
            "designed", "led", "improved", "built", "reduced", "increased",
            "delivered", "optimized", "automated", "collaborated",
        ]
    )
    format_checks["no_personal_pronouns"] = not any(
        f" {p} " in f" {text_lower} " for p in ["i ", " me ", " my ", " mine "]
    )

    format_score = int(
        (sum(format_checks.values()) / len(format_checks)) * 100
    )
    results["format_score"] = format_score
    results["format_checks"] = format_checks

    # 5. Overall score (weighted)
    overall = int(
        keyword_score * 0.45 + section_score * 0.30 + format_score * 0.25
    )
    results["overall_score"] = overall

    return results


def get_ai_feedback(resume_text: str, job_category: str, api_key: str) -> str:
    """Get detailed AI-powered feedback on the resume using Claude API."""
    client = Anthropic(api_key=api_key)

    prompt = f"""You are an expert resume reviewer and career coach. Analyze the following resume for someone targeting {job_category.replace('_', ' ')} roles.

Provide a detailed review with these sections:

## Overall Impression
A brief 2-3 sentence assessment.

## Strengths
- List 3-5 specific strengths of this resume

## Areas for Improvement
- List 3-5 specific, actionable improvements with examples of better phrasing

## ATS Optimization Tips
- List 3-5 specific keywords or phrases they should add
- Suggest where to place them naturally

## Rewritten Professional Summary
Write an improved professional summary for this candidate (3-4 sentences).

## Action Items (Priority Order)
Number the top 5 things this person should change immediately.

RESUME:
{resume_text}
"""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )

    return message.content[0].text


def display_score_gauge(label: str, score: int):
    """Display a colored score bar."""
    if score >= 80:
        color = "#28a745"
        rating = "Excellent"
    elif score >= 60:
        color = "#ffc107"
        rating = "Good"
    elif score >= 40:
        color = "#fd7e14"
        rating = "Needs Work"
    else:
        color = "#dc3545"
        rating = "Poor"

    st.markdown(f"**{label}:** {score}/100 — {rating}")
    st.markdown(
        f"""<div style="background:#e9ecef;border-radius:10px;height:20px;width:100%;">
            <div style="background:{color};width:{score}%;height:20px;border-radius:10px;"></div>
        </div>""",
        unsafe_allow_html=True,
    )
    st.write("")


# ── Main App ─────────────────────────────────────────────────────────────────
def main():
    st.title("AI Resume Analyzer")
    st.markdown(
        "Upload your resume and get an **ATS compatibility score** "
        "plus **AI-powered feedback** to improve your chances."
    )

    st.divider()

    # Sidebar settings
    with st.sidebar:
        st.header("Settings")

        job_category = st.selectbox(
            "Target Role Category",
            options=list(ATS_KEYWORDS.keys()),
            format_func=lambda x: x.replace("_", " ").title(),
        )

        st.divider()
        st.subheader("AI Feedback (Optional)")
        api_key = st.text_input(
            "Anthropic API Key",
            type="password",
            help="Get your key at console.anthropic.com. Required only for AI feedback.",
        )

        st.divider()
        st.markdown(
            "**Built by [Mustafaiz Laghari](https://www.linkedin.com/in/mustafaiz-ali-laghari-32b9a8324)**"
        )

    # File upload
    uploaded_file = st.file_uploader(
        "Upload your resume (PDF or TXT)",
        type=["pdf", "txt"],
    )

    if uploaded_file is not None:
        resume_text = get_resume_text(uploaded_file)

        if not resume_text:
            st.error("Could not extract text from the file. Please try another format.")
            return

        # Show extracted text in expander
        with st.expander("View Extracted Resume Text"):
            st.text(resume_text)

        st.divider()

        # Calculate ATS score
        results = calculate_ats_score(resume_text, job_category)

        # ── Score Dashboard ──────────────────────────────────────────────
        st.header("ATS Score Dashboard")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            display_score_gauge("Overall", results["overall_score"])
        with col2:
            display_score_gauge("Keywords", results["keyword_score"])
        with col3:
            display_score_gauge("Sections", results["section_score"])
        with col4:
            display_score_gauge("Format", results["format_score"])

        st.divider()

        # ── Detailed Results ─────────────────────────────────────────────
        tab1, tab2, tab3 = st.tabs(
            ["Keyword Analysis", "Structure Check", "Format Check"]
        )

        with tab1:
            col_found, col_missing = st.columns(2)
            with col_found:
                st.subheader(f"Keywords Found ({len(results['keywords_found'])})")
                for kw in results["keywords_found"]:
                    st.markdown(f"- :green[{kw}]")

            with col_missing:
                st.subheader(f"Keywords Missing ({len(results['keywords_missing'])})")
                for kw in results["keywords_missing"][:15]:
                    st.markdown(f"- :red[{kw}]")
                if len(results["keywords_missing"]) > 15:
                    st.caption(
                        f"...and {len(results['keywords_missing']) - 15} more"
                    )

        with tab2:
            col_have, col_need = st.columns(2)
            with col_have:
                st.subheader("Sections Found")
                for s in results["sections_found"]:
                    st.markdown(f"- :green[{s.title()}]")
                if results["optional_sections"]:
                    st.caption("Bonus sections: " + ", ".join(
                        s.title() for s in results["optional_sections"]
                    ))

            with col_need:
                st.subheader("Sections Missing")
                for s in results["sections_missing"]:
                    st.markdown(f"- :red[{s.title()}]")

        with tab3:
            st.subheader("Format Checks")
            labels = {
                "has_email": "Email address found",
                "has_phone": "Phone number found",
                "has_linkedin": "LinkedIn URL found",
                "reasonable_length": "Resume length is appropriate (300-1000 words)",
                "has_action_verbs": "Uses strong action verbs",
                "no_personal_pronouns": "Avoids personal pronouns (I, me, my)",
            }
            for key, label in labels.items():
                val = results["format_checks"][key]
                icon = ":green[PASS]" if val else ":red[FAIL]"
                st.markdown(f"- {icon} — {label}")

        st.divider()

        # ── AI Feedback ──────────────────────────────────────────────────
        st.header("AI-Powered Feedback")

        if api_key:
            if st.button("Get AI Feedback", type="primary"):
                with st.spinner("Analyzing your resume with Claude AI..."):
                    try:
                        feedback = get_ai_feedback(resume_text, job_category, api_key)
                        st.markdown(feedback)
                    except Exception as e:
                        st.error(f"Error getting AI feedback: {str(e)}")
        else:
            st.info(
                "Enter your Anthropic API key in the sidebar to unlock "
                "AI-powered resume feedback. The ATS score above works without it."
            )


if __name__ == "__main__":
    main()
