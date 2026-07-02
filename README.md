# AutoDocAgent: Autonomous Business Document Generator

AutoDocAgent is a Python-based autonomous AI agent exposed via a FastAPI endpoint. It takes a natural-language document request, plans the steps required, executes each step via LLM section drafting, runs a self-reflection loop to verify completeness, and compiles the results into a professionally formatted Microsoft Word (`.docx`) file.

## Features

- **Autonomous Planning**: Dynamically creates a task list (4-6 sections) and chooses the appropriate document type based on user request.
- **Robust Execution**: Loops through each planned task and drafts detailed, context-aware content.
- **Engineering Improvement: Multi-step Planning + Self-Check (Reflection)**: Evaluates the complete draft document against the user's initial request. If any gaps are detected, performs a targeted retry to generate the missing content.
- **Professional DocX Builder**: Converts text and markdown tables dynamically into native, styled Microsoft Word tables with custom primary and secondary brand colors.
- **API Key Fallback Guardrails**: Includes a complete mock client. If no API keys are configured or calls fail, it falls back to a deterministic but request-aligned local mock builder so the API never hard-fails.

---

## Directory Structure

```
autodoc-agent/
├── main.py                # FastAPI app & endpoints
├── agent/
│   ├── planner.py         # Analyze request -> task plan + doc type
│   ├── executor.py        # Drafts individual sections sequentially
│   ├── reflector.py       # Self-check + targeted retry logic
│   └── llm_client.py      # LLM client with retries and mock fallback
├── docbuilder/
│   └── build_docx.py      # python-docx rendering & table parsing
├── models/
│   └── schemas.py         # Pydantic schemas
├── output/                 # Generated .docx files directory
├── .env                   # Configuration file
├── requirements.txt       # Python packages
└── README.md
```

---

## Getting Started

### 1. Prerequisite Installation

Make sure Python is installed, then install the dependencies:
```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create or update the `.env` file in the root folder. You can choose to run in **mock mode** without keys or configure **Gemini** or **Groq**:
```env
# Set LLM_PROVIDER to 'gemini' or 'groq' or 'mock'
LLM_PROVIDER=mock

# Provide API keys for real LLM operations
GEMINI_API_KEY=your_gemini_key_here
GROQ_API_KEY=your_groq_key_here
```

### 3. Start the Server

Start the FastAPI application using Uvicorn:
```bash
python -m uvicorn main:app --reload
```
By default, the server runs on `http://127.0.0.1:8000`.

---

## API Endpoints

### 1. Document Generator: `POST /agent`
- **Request Body**:
  ```json
  {
    "request": "Create meeting minutes for a product roadmap discussion between engineering and marketing teams."
  }
  ```
- **Response Body**:
  ```json
  {
    "status": "success",
    "plan": [
      "Identify Attendees and Meeting Details",
      "Summarize Agenda and Product Roadmap Discussion",
      "List Key Decisions Made",
      "Outline Action Items and Next Steps"
    ],
    "reflection_notes": "All required sections present. No retries needed.",
    "document_path": "/output/meeting_minutes_product_roadmap_discussion.docx",
    "summary": "Generated a 4-section Meeting Minutes document covering: Identify Attendees and Meeting Details, Summarize Agenda and Product Roadmap Discussion, List Key Decisions Made, Outline Action Items and Next Steps"
  }
  ```

### 2. Download Document: `GET /output/{filename}`
Download the generated document by passing the filename from the `document_path` response (e.g., `meeting_minutes_product_roadmap_discussion.docx`).

---

## Design Choices & Key Insights

1. **Self-Correction & Autonomy (Self-Check)**:
   Instead of using simple templates, the agent reflects on its own generated content before sending the final response. It specifically looks for standard components (such as "timeline", "owner responsibilities", or "risk matrices") relative to the document type. Gaps result in targeted API execution for those missing parts without regenerating the entire file.
2. **Dynamic Table Construction**:
   Standard Markdown table formats (e.g. `| heading | heading |`) are parsed from the LLM content streams. The custom `docbuilder` translates these string matrices into native, styled Word tables complete with primary navy background headers and alternate light-gray zebra-striping rows.
3. **Resilience & Backoff**:
   API failures are handled with linear-backoff retries. If the service limits or keys expire, a mock generator translates request intent into clean, structure-correct fallback documents ensuring the server always responds with a `200 OK` status and a valid `.docx` download.
