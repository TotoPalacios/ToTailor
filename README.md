# ToTailor: Automated CV Tailoring

ToTailor turns your comprehensive career database (`master_profile.yaml` or `.json`) into a verified, 1-page PDF resume in seconds. It handles gap analysis, uses strict anti-hallucination guardrails, archives your applications, and provides a preview dashboard.

---

## Capabilities

- **Master Profile (`master_profile.yaml` / `example_profile.yaml`):**
  - Keep your full history—every role, project, skill, and certification—in one place.
  - Organize items by thematic pillars (`data`, `automation`, `finance`, `operations`, `management`, etc.).
  - Draft 2–3 framing variants per achievement (technical, business, financial, leadership) so the engine can choose the best angle for each job.
  - **Privacy:** `master_profile.yaml`, `master_profile.json`, `.env`, and `applications/` are git-ignored to keep your personal data local.
- **Job Ingestion:** Paste the text directly, pass a local `.txt`/`.md` file (`-f`), or provide a public job posting URL (`-u`).
- **Scoring & Tailoring Engine:**
  - Use LLMs (OpenAI, Gemini, or Anthropic via `.env`) for high-level synthesis.
  - Or run the zero-API-key deterministic engine for instant, offline results.
- **Guardrails & Anti-Hallucination:**
  - Every bullet must map to a verified `achievement_id` in your profile.
  - The engine blocks invented percentages, currency amounts, or unverified skills.
  - Automatic compaction and PyMuPDF verify page counts to guarantee a 1-page PDF.
- **Gap Analysis:** Surfaces missing requirements and flags gaps against your profile before compilation.
- **Application Archive:** Every run saves the JD, `tailored_cv.json`, `gap_analysis.json`, `guardrail_report.json`, and the PDF to `applications/YYYY-MM_Company_Role/`.
- **Templates & Web Studio:**
  - `editorial_ribbon`: Asymmetric 2-column grid with layered geometric crimson ribbons.
  - `executive_split`: Split crimson/black masthead with clean single-column layout.
  - Web UI supports Dark and Light modes.

---

## Quick Start

### 1. Install Dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -e ".[dev]"
playwright install chromium
```

### 2. Create Your Private Master Profile
Copy `example_profile.yaml` to `master_profile.yaml` (git-ignored) and add your career history. You can also point `TOTAILOR_PROFILE_PATH` in `.env` to a file outside this repository.

### 3. Generate a Tailored 1-Page CV (CLI)
```bash
# From a local job description file
python -m totailor generate -f sample_jobs/senior_data_automation_engineer.txt

# Using the executive_split template
python -m totailor generate -f sample_jobs/fintech_operations_lead.txt --template executive_split

# From a job posting URL
python -m totailor generate -u https://example.com/jobs/12345

# Interactive paste mode
python -m totailor generate
```

### 4. Launch the Standalone Desktop App (ToTailor Studio)
Open **ToTailor Studio** as its own standalone window:
- **Windows:** Double-click `Launch ToTailor.vbs` or `ToTailor Studio.bat`.
- Or run via CLI:
```bash
python -m totailor app
# Optional: create a Windows Desktop shortcut with custom icon
python -m totailor shortcut
```
You can also access the UI in a browser with `python -m totailor serve` (`http://127.0.0.1:8000`).

### 5. Run Tests
```bash
pytest -v
```
