# ToTailor — Automated Tailored CV Generator

**ToTailor** turns a comprehensive, decoupled career database (`master_profile.yaml` or `.json`) and any target job posting into a verified, **1-page editorial PDF resume** in seconds — complete with gap analysis, strict anti-hallucination Pydantic guardrails, traceable application archiving, and a Light/Dark Preview Dashboard.

---

## Key Capabilities

- **Decoupled Master Profile (`master_profile.yaml` / `example_profile.yaml`):**
  - Store every role, project, skill, certification, and metric in full detail.
  - Tag items by thematic pillars (`data`, `automation`, `finance`, `operations`, `management`, etc.).
  - Author **2–3 framing variants per achievement** (`technical`, `business`, `financial`, `leadership`) so the engine picks the strongest angle for each target job.
  - **Privacy by default:** `master_profile.yaml`, `master_profile.json`, `.env`, and `applications/` are `.gitignore`d so personal data is never committed.
- **Flexible Job Ingestion:** Paste in terminal, pass a local `.txt`/`.md` file (`-f`), or scrape a public job posting URL (`-u`).
- **Dual-Mode Scoring & Tailoring Engine:**
  - **LLM Structured Outputs** (OpenAI, Google Gemini, or Anthropic via `.env` keys), OR
  - **Zero-API-Key Deterministic Engine** (runs offline out-of-the-box for instant, reproducible results).
- **Strict Anti-Hallucination & 1-Page Guardrails:**
  - Every bullet must map to a verified `achievement_id` + `variant_angle` in your Master Profile.
  - Numeric/metric verification blocks invented percentages, dollar amounts, companies, dates, or unverified skills.
  - Automatic compaction + PyMuPDF page-count verification guarantees a crisp **1-page PDF**.
- **Gap Analysis Detector:** Surfaces matched requirements with profile evidence and flags missing keywords before PDF compilation.
- **Application History Archive:** Every run writes `applications/YYYY-MM_Company_Role/` with the original JD, `tailored_cv.json`, `gap_analysis.json`, `guardrail_report.json`, and `CV_LastName_Company_Role.pdf`.
- **Two Brand-Cohesive 1-Page Templates & Web Studio:**
  - `editorial_ribbon` (Asymmetric 2-column Swiss editorial grid with layered geometric crimson ribbons)
  - `executive_split` (Split crimson/black masthead with clean single-column executive layout)
  - Web UI supporting **Dark Mode** (`#2B2B1F` / `#111111` + `#E31B23` / `#7C0808` + `#FFFFFF`) and **Light Mode** (`#FFFFFF` / `#BFBFA8` + `#E31B23` / `#7C0808` + `#111111`).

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
Copy `example_profile.yaml` to `master_profile.yaml` (gitignored) and populate your career history, or point `TOTAILOR_PROFILE_PATH` in `.env` to a private file outside the repository.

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

### 4. Launch the Standalone Desktop App (`ToTailor Studio`)
No VS Code or browser tabs required — open **ToTailor Studio** as its own standalone desktop window:
- **Double-click** `Launch ToTailor.vbs` (silent launch, no console window) or `ToTailor Studio.bat`
- Or run via CLI:
```bash
python -m totailor app
# Optional: create a Windows Desktop shortcut with custom icon
python -m totailor shortcut
```
You can also serve it in a regular browser tab with `python -m totailor serve` (`http://127.0.0.1:8000`).

### 5. Run Tests
```bash
pytest -v
```
