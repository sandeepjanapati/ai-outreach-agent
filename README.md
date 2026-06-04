# AI Outreach Agent

A multi-step AI agent that automates hyper-personalized B2B sales outreach. It ingests structured business data (Excel, Word), runs an **8-step Gemini LLM pipeline** per contact — including ICP analysis, persona-aware messaging, multi-channel draft generation, self-evaluation, and iterative refinement — then delivers ready-to-send cold emails and LinkedIn messages with full campaign tracking.

Built to demonstrate end-to-end AI engineering: **LLM orchestration, prompt chaining, structured data extraction, agentic self-correction, email automation, and a CLI-driven campaign management system.**

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        DATA LAYER                               │
│  ICP.xlsx (3 sheets) + Contacts.xlsx + Personas.xlsx + .docx    │
│  ↓ flexible column-name matching (keyword-based)                │
│  DataLoader → companies[] + contacts[] + icp_definitions[]      │
│              + personas{} + product_context                     │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                     AI AGENT LAYER                              │
│  8 sequential Gemini API calls per contact:                     │
│                                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐    │
│  │ 1. ICP   │→ │ 2.Persona│→ │ 3. Cold  │→ │ 4. LinkedIn  │    │
│  │   Fit    │  │  Angle   │  │  Email   │  │   Request    │    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────────┘    │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐    │
│  │5.LinkedIn│→ │ 6. Email │→ │ 7. Self- │→ │ 8. Improve   │    │
│  │Follow-up │  │Follow-up │  │  Check   │  │    Once      │    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────────┘    │
│                                                                 │
│  Output: ICP fit, persona angle, 4 drafts, quality report       │
└──────────────────────────┬──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                    DELIVERY LAYER                                │
│  EmailSender (Gmail SMTP) + Tracker (CSV) + JSON per contact    │
└─────────────────────────────────────────────────────────────────┘
```

---

## AI/ML Engineering Highlights

### LLM Orchestration & Prompt Chaining
The agent runs **8 sequential Gemini API calls** where the output of each step feeds into the next. The ICP analysis (Step 1) and persona angle (Step 2) become context for email drafting (Step 3). All four drafts are concatenated and fed into the self-check (Step 7), whose results drive the improvement pass (Step 8). This creates a **chain-of-thought pipeline** where each step builds on prior reasoning.

### Agentic Self-Correction Loop
Steps 7–8 implement a **self-evaluation and refinement cycle**. The agent grades its own drafts against 8 quality criteria (specificity, non-generic test, pain-point grounding, data-point inclusion, persona match, CTA clarity, email word count, LinkedIn character count), then rewrites anything that failed. This is the same generate → evaluate → improve pattern used in advanced AI agent architectures.

### Structured Data Extraction & Fusion
The `DataLoader` ingests 4 heterogeneous source files (3 Excel workbooks with multiple sheets + 1 Word document), performs **flexible column-name matching** using keyword detection (not hard-coded column indices), merges data across sheets (revenue/employee data from `Companies_Filtered` is joined into `Target Companies`), and builds a unified in-memory data model. This handles real-world messy data where column headers vary.

### Persona Detection via Rule-Based NLP
Each contact's designation is classified into one of three personas using keyword matching:

| Persona | Trigger Keywords | Example Designations |
|---------|-----------------|---------------------|
| **End-User** | regional, zonal, area, territory, state, branch, rsm, asm | Area Sales Manager, Regional Sales Manager |
| **Influencer-Champion** | marketing, trade, brand, channel, cmo, activation, loyalty, campaign | Trade Marketing Manager, Channel Head |
| **Decision-Maker** | *(default fallback)* | VP Sales, GM Sales, National Head |

The detected persona loads the corresponding profile from `User_Personas.xlsx`, which is injected into the Gemini prompt to align messaging with the contact's likely goals and pain points.

### Prompt Engineering Patterns
Every Gemini prompt enforces strict constraints to prevent generic, low-quality LLM output:

- **Grounding instructions** — "Use the EXACT pain points provided below — do not make up new ones"
- **Banned phrase lists** — "NEVER use: synergy, leverage, unlock, game-changer"
- **Anti-pattern rules** — "Do NOT start with 'I hope this email finds you well'"
- **Structural format enforcement** — "Output format: SUBJECT: [subject] BODY: [body]"
- **Length constraints** — Cold email <150 words, LinkedIn request <300 chars
- **CTA variation** — "CTA must be UNIQUE — do NOT always say '15 minutes this Thursday'"
- **Identity enforcement** — "Do NOT write [Your Name] — use the actual name provided"

### Robust LLM Output Parsing with Fallbacks
The `_parse_improved()` method handles Gemini's inconsistent formatting. It parses structured output by detecting field prefixes (`COLD_EMAIL_SUBJECT:`, `COLD_EMAIL_BODY:`, etc.), accumulates multi-line content, and falls back to extracting from earlier-step drafts if the final improvement step doesn't follow the expected format. This makes the pipeline resilient to LLM output variance.

---

## 8-Step Agent Workflow (Detail)

| Step | Gemini Call | Input | Output | Constraints |
|------|------------|-------|--------|-------------|
| **1. ICP Fit Analysis** | Analyze why this company needs the product | Company data, sub-category, revenue, channel structure, pain points from ICP Excel | 3–4 sentence company-specific fit summary | Must cite industry, scale, channel structure, and exact pain points from data |
| **2. Persona Angle** | Determine outreach angle based on contact's role | Contact designation, persona profile, pain points | 2–3 sentence persona mapping | Must explain why this persona cares |
| **3. Cold Email** | Write personalized cold email | Full context + ICP fit + persona angle | Subject line + <150-word body | Company-specific opening, one CTA, no banned phrases |
| **4. LinkedIn Request** | Write connection request | Contact name, designation, company, industry | <300-character message | No selling, professional warmth |
| **5. LinkedIn Follow-up** | Write post-connection message | Company, pain points | <200-character message | Soft CTA, case study reference |
| **6. Email Follow-up** | Write day-5 follow-up email | Original cold email, pain points | Subject (Re: original) + <100-word body | New data point, lower-friction CTA, no "Just following up" |
| **7. Self-Check** | Quality review all 4 drafts | All drafts + company data + pain points | PASS/FAIL on 8 criteria | Specificity, non-generic, pain-point accuracy, data points, persona match, CTA, lengths |
| **8. Improve Once** | Rewrite failed drafts | Self-check results + original drafts + context | Improved versions of all 4 artifacts | Fix all failures, sharpen even if all passed |

---

## Project Structure

```
ai-outreach-agent/
├── main.py                      # CLI — menu loop, row selection, confirmation flow
├── requirements.txt             # Python dependencies (5 packages)
├── .env                         # API keys and SMTP credentials (git-ignored)
│
├── services/
│   ├── __init__.py
│   ├── agent.py                 # OutreachAgent — 8-step Gemini pipeline, prompt templates
│   ├── data_loader.py           # DataLoader — reads Excel/Word, flexible column matching
│   ├── email_sender.py          # EmailSender — Gmail SMTP, body cleanup, dry-run mode
│   └── tracker.py               # Tracker — CSV-based campaign log, stats, status updates
│
├── data/                        # Source data (Excel workbooks + Word doc)
│   ├── ICP.xlsx                 # 3 sheets: Target Companies, Companies_Filtered, ICP definitions
│   ├── ICP-Contacts.xlsx        # Contact names, designations, LinkedIn URLs, emails
│   ├── User_Personas.xlsx       # 3 persona profiles: Decision-Maker, Influencer-Champion, End-User
│   ├── Product Context.docx     # Product description injected into all Gemini prompts
│   ├── tracking.csv             # Auto-generated campaign log (30+ fields per contact)
│   └── tracking.xlsx            # Tracking data in Excel format
│
└── output/                      # Per-contact JSON outputs (regenerable via Gemini)
    └── {company}_{row}.json     # Full agent output: all 8 steps + metadata + status
```

---

## Tech Stack

| Layer | Technology | Role |
|-------|-----------|------|
| **LLM** | Google Gemini API (`gemini-3.1-flash-lite`) | 8 chained inference calls per contact |
| **Data Ingestion** | pandas + openpyxl + python-docx | Multi-sheet Excel parsing, Word doc extraction |
| **Email Delivery** | Python smtplib (Gmail SMTP/TLS) | Automated cold email sending with dry-run mode |
| **Campaign Tracking** | pandas + CSV | 30+ field per-contact tracking, status updates, dashboard stats |
| **Configuration** | python-dotenv | Environment-based secrets management |
| **Interface** | Python CLI (asyncio) | Interactive menu with row selection, confirmation, and live progress |

---

## CLI Interface

```
MENU:
  [1] Show all contacts (with row numbers)
  [2] Process selected contacts
  [3] Show dashboard / stats
  [4] View status of a company
  [5] Update response status
  [6] Exit
```

- **[1]** — Displays all contacts with company, name, designation, and email availability (✅/❌)
- **[2]** — Select rows (`0,1,2` or `0-5` or `all`), choose dry-run vs. real send, confirm, then run the full 8-step pipeline
- **[3]** — Campaign dashboard: total processed, breakdown by response status, persona type, and priority
- **[4]** — Look up any company's full tracked record (all 30+ fields)
- **[5]** — Update response status: `pending` → `replied` / `meeting_booked` / `not_interested` / `no_response`

---

## Output

Each processed contact produces a JSON file with 30+ fields:

```json
{
  "company_name": "...",
  "sub_category": "...",
  "revenue": "...",
  "contact_name": "...",
  "contact_title": "...",
  "persona_targeted": "Influencer-Champion",
  "icp_fit_summary": "3-4 sentence analysis grounded in ICP data...",
  "persona_angle": "2-3 sentence persona mapping...",
  "pain_points_from_icp": "Exact pain points from ICP Excel...",
  "channel_structure": "Manufacturer → Distributors → Dealers → ...",
  "cold_email_subject": "...",
  "cold_email_body": "...",
  "linkedin_request": "...",
  "linkedin_followup": "...",
  "email_followup_subject": "Re: ...",
  "email_followup_body": "...",
  "self_check": "1. SPECIFICITY: PASS — ... 8. LINKEDIN LENGTH: PASS — ...",
  "cold_email_status": "sent",
  "followup_date": "2026-05-18",
  "response_status": "pending"
}
```

All outputs are also appended to `data/tracking.csv` for aggregate campaign management.

---

## Quality Controls

| Control | How It Works |
|---------|-------------|
| **ICP-grounded pain points** | Gemini is instructed to use exact pain points from the ICP Excel sheet — not hallucinate new ones |
| **Banned phrase filter** | Prompts explicitly ban overused phrases: "synergy", "leverage", "unlock", "game-changer", "I hope this email finds you well" |
| **Length enforcement** | Cold email <150 words, LinkedIn request <300 chars, follow-up <100 words |
| **CTA variation** | Agent is instructed to vary CTAs across contacts to avoid robotic repetition |
| **Self-check loop** | Step 7 grades all drafts on 8 criteria; Step 8 rewrites failures |
| **Sender name enforcement** | `EmailSender` replaces `[Your Name]` placeholders with the actual sender name from `.env` |
| **Fallback parsing** | If Gemini doesn't follow the structured output format, parser extracts from earlier-step drafts |

---

## Setup

### Prerequisites
- Python 3.10+
- A [Google Gemini API key](https://aistudio.google.com/apikey)
- Gmail App Password (optional — for real email delivery)

### Install

```bash
git clone https://github.com/your-username/ai-outreach-agent.git
cd ai-outreach-agent
pip install -r requirements.txt
```

### Configure

Create a `.env` file in the project root:

```env
# Gemini API
GEMINI_API_KEY=your-gemini-api-key-here

# Gmail SMTP (leave blank for dry-run mode)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-gmail-app-password
SENDER_NAME=Your Name
SENDER_TITLE=Your Title, Your Company

# Agent
FOLLOWUP_DAYS=5
```

> **Note:** `SMTP_PASSWORD` requires a [Gmail App Password](https://support.google.com/accounts/answer/185833), not your regular Gmail password. If SMTP credentials are empty, the agent runs in **dry-run mode** — it generates all content but does not send emails.

### Prepare Data

Place your data files in `data/`:
- `ICP.xlsx` — sheets: `Target Companies`, `Companies_Filtered`, `ICP`
- `ICP-Contacts.xlsx` — sheet: `Contacts`
- `User_Personas.xlsx` — sheets: `Decision-Maker`, `Influencer-Champion`, `End-User`
- `Product Context.docx` — product/service description

The data loader uses **flexible column matching** (keyword-based), so exact column headers don't need to match perfectly.

### Run

```bash
python main.py
```

---

## Dependencies

| Package | Version | Why |
|---------|---------|-----|
| `google-generativeai` | 0.8.0 | Gemini API client for all 8 LLM inference calls |
| `pandas` | 2.2.0 | Multi-sheet Excel ingestion, CSV campaign tracking, dashboard aggregation |
| `openpyxl` | 3.1.5 | Excel engine used by pandas for `.xlsx` file parsing |
| `python-docx` | 1.1.0 | Extracts product context from `.docx` files |
| `python-dotenv` | 1.0.0 | Loads API keys and SMTP credentials from `.env` |

---

## Skills Demonstrated

- **LLM Orchestration** — Multi-step prompt chaining with context propagation across 8 sequential Gemini calls
- **Agentic AI Patterns** — Self-evaluation (Step 7) and iterative refinement (Step 8) implementing a generate → critique → improve loop
- **Prompt Engineering** — Grounding instructions, banned phrases, structural format enforcement, length constraints, and identity injection
- **Data Engineering** — Heterogeneous data fusion from Excel (multi-sheet) and Word sources with flexible schema matching
- **Robust LLM Parsing** — Structured output extraction with multi-level fallback handling for inconsistent model responses
- **Email Automation** — Gmail SMTP integration with TLS, body sanitization, placeholder replacement, and dry-run mode
- **Campaign System** — CSV-based tracking with 30+ fields, status updates, company lookups, and aggregate dashboard stats
- **CLI Design** — Interactive menu system with row selection (single, range, all), confirmation prompts, and real-time progress output
