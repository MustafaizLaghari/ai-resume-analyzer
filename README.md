# AI Resume Analyzer

A Streamlit web app that analyzes resumes for ATS (Applicant Tracking System) compatibility and provides AI-powered feedback using the Claude API.

## Features

- **ATS Score Dashboard** — Overall score with keyword, section, and format breakdowns
- **Keyword Analysis** — Checks for industry-specific keywords across Data Science, Software Engineering, and Data Analyst roles
- **Structure Check** — Verifies essential resume sections are present
- **Format Check** — Validates email, phone, LinkedIn, length, action verbs, and pronoun usage
- **AI Feedback** — Optional Claude-powered detailed review with rewritten summary and action items

## Tech Stack

- Python 3.12
- Streamlit (web framework)
- Anthropic Claude API (AI feedback)
- PyPDF2 (PDF text extraction)

## Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/ai-resume-analyzer.git
cd ai-resume-analyzer

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

## Usage

1. Upload a resume (PDF or TXT)
2. Select your target role category
3. View your ATS compatibility score
4. (Optional) Enter your Anthropic API key for AI-powered feedback

## Screenshots

![Dashboard](screenshots/dashboard.png)

## License

MIT
