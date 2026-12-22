# RequirementIQ

Turn a rough software project idea into a structured development specification
using LangChain. This is **not a chatbot** and does not build or deploy the
application. It generates a planning document for human review.

## Problem statement

Clients often describe software in a single sentence. Before development,
engineers need requirements, technical designs, user stories and tests.
RequirementIQ turns that rough description into eight connected planning
sections without making the user answer compulsory clarification questions.

## Setup (Windows, VS Code)

Use Python 3.11 or 3.12. Extract the ZIP, then open the RequirementIQ folder in
VS Code. In a PowerShell terminal:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If Python 3.12 is not installed, use your installed Python 3.11 instead
(`py -3.11`). Using the virtual environment's interpreter directly ensures pip
and Streamlit run in that environment, even without activating it.

Open `.env` in VS Code and set your own Gemini API key:

```env
GEMINI_API_KEY=your_real_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Create a key at https://aistudio.google.com/apikey and choose a model that is
actually available to your account. Model access, quotas and pricing can change.
The default model is configurable; no API key or model access is bundled.

Run the app:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL shown in the terminal (normally http://localhost:8501).
On macOS/Linux use `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt`,
`cp .env.example .env` and `.venv/bin/python -m streamlit run app.py`.

## How to use it

1. Enter an idea such as "I want to build an online food ordering application."
2. Click **Generate plan**.
3. Wait for the plan to generate; only a simple loading message is displayed.
4. Read the full development plan, or choose a single module from View section.
5. Download the readable Markdown report or structured JSON data.

The interface contains no chain logs, backend stages, raw JSON, or provider
debug messages. All eight result modules are presented as human-readable
sections, with cards, headings, lists, and database field tables. The original
project description and suggested requirements are distinguished clearly.
To generate another specification, open Edit your project idea.

The color theme is configured in `.streamlit/config.toml`. The interface is
in `app.py` and report formatting is in `report.py`. The generation workflow
and model configuration are unchanged. Processing progress is logged to the
terminal; detailed tracing is available through optional LangSmith.

Every output is generated dynamically from the user's input. No food ordering
example or predefined project is used by the application. Inapplicable sections
may have empty lists. Suggested functionality is not confirmed functionality.

## Eight output modules

| Module | Output |
| --- | --- |
| Requirements | Actors, functional and non-functional requirements, IDs and stated/suggested status |
| Gap analysis | Missing requirements, ambiguities, impact and options |
| User stories | Actor, goal, benefit, acceptance criteria and requirement references |
| Database schema | Proposed tables, columns, relationships and assumptions |
| API specifications | Proposed endpoint, method, access, request/response fields and references |
| Test cases | Positive, negative and edge-case specifications |
| Milestones | Ordered development tasks, requirement IDs and dependencies |
| Contradiction review | LLM findings plus deterministic Python validation warnings |

## Architecture

```mermaid
flowchart TD
    I[Project idea] --> R[Extract requirements]
    R --> P[Parallel: design]
    P --> G[Gap analysis]
    P --> U[User stories]
    P --> D[Database schema]
    P --> A[API design]
    G --> J[Combine]
    U --> J
    D --> J
    A --> J
    J --> T[Generate test cases]
    J --> M[Generate milestones]
    T --> C[Review contradictions]
    M --> C
    C --> V[Python reference checks]
    V --> O[Eight sections and export]
```

The application is organized into four stages and normally makes eight LLM
requests. Retries/fallbacks can increase that count. Stage 2 and Stage 3 use
parallel processing; the configurable concurrency limit defaults to two
concurrent requests to reduce pressure on rate limits.

### Example flow

Suppose the user enters: "Customers can order food online and restaurants
can manage their menus."

1. Requirements might include FR-01 (customers place orders), FR-02 (restaurants
   manage menus). Payment and delivery are not specified.
2. Four chains receive the same requirements. Gap analysis identifies payment
   and delivery questions. The design chains draft stories, tables and endpoints
   while labeling additional decisions as assumptions.
3. The testing and milestone chains receive **all earlier generated sections**,
   not just the original idea.
4. Contradiction review receives the original idea plus the seven sections.
   For example, it can flag an API for an unconfirmed feature presented as
   mandatory. Python checks missing/unknown requirement IDs, duplicated IDs,
   duplicate endpoints/tables, test references, and milestone ordering.
5. The report displays all eight outputs. Nothing is automatically built,
   executed, silently confirmed or deployed.

These example outputs are illustrative; the LLM may produce different valid
results. Validation flags findings for review rather than claiming correctness.

## LangChain concepts with code locations

| Concept | Where and why |
| --- | --- |
| ChatGoogleGenerativeAI | `config.py`: connect to Gemini |
| ChatPromptTemplate | `prompts.py`: role, task and dynamic user inputs |
| LCEL / RunnableSequence | `chains.py`: connect prompt, model and validation with the pipe operator |
| with_structured_output | `chains.py`: request a schema-shaped LLM response for seven modules, and as milestone fallback |
| Pydantic | `schemas.py`: define the expected fields and validate types |
| PydanticOutputParser | `chains.py`: parse the milestones JSON output into a Pydantic object |
| RunnableLambda | `chains.py`: convert model outputs to dictionaries and prepare inputs |
| RunnablePassthrough.assign | `chains.py`: keep the project idea and add extracted requirements |
| RunnableParallel | `chains.py`: execute independent generation chains concurrently |
| invoke | `chains.py`: execute each processing stage |
| with_fallbacks | `chains.py`: use a second configured model/key on failed chains |
| LangSmith | optional environment variables for traces, latency and troubleshooting |

### Read the code in this order

- **schemas.py:** What does the final structured data look like?
- **config.py:** How is the LLM created?
- **prompts.py:** What instructions does each chain receive?
- **chains.py:** How are prompts, models and outputs connected?
- **validation.py:** Which problems can Python check without an LLM?
- **report.py:** How do dictionaries become a readable report?
- **app.py:** How does Streamlit call the workflow and display the results?

A typical chain follows the same straightforward approach as a small
educational example: create the prompt, configure the model, compose the chain
and invoke it. Pydantic classes describe output data, not complicated application
architecture.

The main flow is the four steps in `generate_plan()`. You can see exactly where
each chain runs. No LangGraph, agents, RAG, embeddings, vector database, custom
framework, or chatbot is involved.

## API errors, fallback and tracing

The API key is read from `.env` on the backend; it is not requested in the UI.
Never commit the real `.env` file. The included `.gitignore` excludes it.

If you have another authorized Gemini API key, set `GEMINI_API_KEY_2`. You may
also configure `GEMINI_FALLBACK_MODEL` using an available model. A failed structured
chain can try the alternate configuration. The milestone chain additionally
tries native structured output if its explicit parser path fails.
Fallbacks can consume more requests. A second key under the same project may
share quota and cannot guarantee recovery from a provider-wide 503 outage.

- 429: slow down, wait for the quota to reset, or use an available account/model.
  Set `MAX_CONCURRENCY=1` if needed.
- 503: provider temporarily unavailable; retry later.
- 404: verify your model name in Google AI Studio.
- 401/403: verify API key validity and model/project access.

For optional LangSmith tracing, set `LANGSMITH_TRACING=true`,
`LANGSMITH_API_KEY` and `LANGSMITH_PROJECT=RequirementIQ` in `.env`.
When enabled, inputs and outputs can be sent to LangSmith; do not enable tracing
for sensitive client descriptions without permission. The project description is
also sent to Gemini during generation. Never include secrets in project ideas.

## Test locally

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_project
```

Tests use a small artificial example to check the eight schemas, report
formatting, reference checking, and an LCEL workflow with a fake model (including
a simulated fallback), plus a Streamlit UI test using an artificial generated
plan. The Streamlit and LangChain tests run when their packages are installed.
No live API is required for these tests.

## Scope and limitations

- This is a proposal generator, not a production architecture approval tool.
- Database schemas and APIs are suggestions; no tables or endpoints are created.
- Test cases are generated, not executed. The user must review the plan.
- The current successful plan is held in Streamlit session state. Export it to
  keep it; there is no login or persistent project-history database.
- Markdown and JSON exports are provided. PDF export and individual section
  regeneration are not part of this focused version.
- No mandatory clarification stage; gaps are reported with options.
- Setup and a live run require compatible packages, the user's own API key and
  accessible Gemini model.

## References

- Coding style inspiration:
  https://github.com/campusx-official/langchain-text-splitters
- Gemini integration:
  https://docs.langchain.com/oss/python/integrations/chat/google_generative_ai
- LangChain runnable reference:
  https://reference.langchain.com/python/langchain-core/runnables/base
- Gemini model list: https://ai.google.dev/gemini-api/docs/models

The RequirementIQ implementation is original; the reference repository was
used for its readable teaching style, not copied for its text splitting code.
