# InterviewCoach 🎯

**Agentic interview preparation powered by LangGraph + Mistral AI**

An AI-powered interview coach that analyzes job offers and CVs, simulates realistic multi-turn interviews, and delivers structured feedback — deployed on HuggingFace Spaces.

---

## Demo

> 🚧 Live demo coming soon — deployment in progress

---

## What it does

InterviewCoach runs a 3-act pipeline:

| Act | What happens |
|-----|-------------|
| **1 · Analysis** | Upload a job offer + CV → the agent extracts key skills, company context, and predicts question types |
| **2 · Interview simulation** | Multi-turn conversational interview with memory — the agent plays the recruiter, alternating technical, behavioral (STAR method), and situational questions |
| **3 · Feedback** | Per-answer or end-of-session structured feedback: relevance score, structure score, gaps identified, and a suggested reformulation |

---

## Architecture

```
interviewcoach/
├── app.py                   # Streamlit entry point
├── graph/
│   ├── state.py             # InterviewState (typed LangGraph state)
│   ├── graph.py             # Graph assembly + conditional edges
│   └── nodes/
│       ├── ingest.py        # Document parsing (PDF / text)
│       ├── analyze.py       # Job offer + CV analysis via Mistral
│       ├── router.py        # Question type routing (no LLM call)
│       ├── questions.py     # ask_technical / ask_behavioral / ask_situational
│       ├── collect.py       # Answer collection + memory management
│       └── feedback.py      # Scoring, reformulation, final report
├── core/
│   ├── mistral_client.py    # Centralized Mistral client (chat / chat_json / chat_history)
│   └── prompts.py           # All system prompts — single point of change
├── ui/
│   ├── act1.py              # Upload screen
│   ├── act2.py              # Interview chat screen
│   ├── act3.py              # Feedback screen
│   └── components/          # Reusable widgets (chat bubbles, profile cards)
└── tests/                   # Unit tests (no API key required)
```

**Stack:** LangGraph · Mistral AI (`mistral-large-latest`) · Streamlit · PyMuPDF · Plotly · HuggingFace Spaces

---

## LangGraph pipeline

```
START
  └─► ingest_documents        # validate + clean input text
        └─► analyze_profile   # extract job_profile + candidate_profile

              └─► route_question ◄──────────────────────┐
                    ├─► ask_technical                    │
                    ├─► ask_behavioral  (STAR)           │  loop
                    └─► ask_situational                  │
                              └─► collect_answer ────────┘
                                    │
                              should_continue?
                                    └─► generate_feedback
                                          └─► generate_reformulation
                                                └─► END
```

The `should_continue` conditional edge stops the loop when:
- `turn_count >= max_turns` (configurable, default 8)
- `session_active = False` (user clicks "End session")

---

## Quickstart

### 1. Clone and install

```bash
git clone https://github.com/your-username/interviewcoach.git
cd interviewcoach
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env and add your Mistral API key
```

```env
MISTRAL_API_KEY=your_key_here
MISTRAL_MODEL=mistral-large-latest
MAX_TURNS=8
```

Get a Mistral API key at [console.mistral.ai](https://console.mistral.ai).

### 3. Run

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501).

---

## Usage

1. **Upload** your job offer (PDF or paste text) and your CV
2. **Review** the generated profile — skills, company context, expected question types
3. **Start** the interview — answer each question in the chat input
4. **Toggle** immediate feedback on/off depending on whether you want coaching during or after the session
5. **End** the session at any time to get your full report with scores and a Plotly radar chart

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `MISTRAL_API_KEY` | — | Required. Your Mistral API key |
| `MISTRAL_MODEL` | `mistral-large-latest` | Model used for all LLM calls |
| `MAX_TURNS` | `8` | Number of interview questions per session |

Session length is also configurable from the UI (5 / 8 / 12 questions) before starting.

---

## Running tests

No API key required for unit tests — they cover pure logic only (input validation, JSON parsing, graph routing).

```bash
pytest tests/ -v
```

---

## Roadmap

- [x] Act 1 — Document analysis (job offer + CV)
- [x] Act 2 — Multi-turn interview simulation with memory
- [x] Act 3 — Structured feedback + reformulation suggestion
- [ ] Radar chart — end-of-session skill breakdown (Plotly)
- [ ] FR ↔ EN toggle — bilingual interview mode
- [ ] Cover letter generator — from job profile + CV
- [ ] CV/offer fit score — gap analysis with actionable suggestions
- [ ] Async parallel LLM calls — faster Act 1 analysis

---

## Project context

Built as a portfolio project to demonstrate agentic AI architecture using LangGraph, with a focus on:
- Clean state management across a multi-step pipeline
- Separation of concerns (graph logic / LLM client / UI)
- Production-ready structure deployable on HuggingFace Spaces

Part of a broader AI portfolio including [AI Act Navigator](https://huggingface.co/spaces/your-username/ai-act-navigator) (RAG assistant for EU AI Act compliance) and [Quiz dans ta bulle](https://huggingface.co/spaces/your-username/quiz-dans-ta-bulle).

---

## License

MIT
