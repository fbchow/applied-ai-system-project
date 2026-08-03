# DocuBot: RAG-based Documentation Assistant

## Summary

DocuBot is a Retrieval-Augmented Generation (RAG) system that answers developer questions about a codebase by retrieving relevant documentation snippets and using Gemini to generate grounded answers. It supports three modes:
- **Naive LLM** (Phase 0): baseline generation over full docs without retrieval
- **Retrieval-only** (Phase 1): returns raw snippets matched to the query
- **RAG** (Phase 2): retrieves snippets, then uses Gemini to synthesize a grounded answer

## Architecture Overview

The system has two flows:

**Live Query Path:**
- User submits a question → Retriever (keyword matching on docs) → Gemini LLM → Grounded answer

**Testing Path:**
- `evaluation.py` runs the same components against 8 fixed test queries offline, measuring:
  - **Retrieval accuracy:** did it find the expected documentation file?
  - **Answer groundedness:** does the AI answer mention its source, or correctly refuse when evidence is weak?

See `diagrams/simple.mmd` for the system diagram.

## Setup Instructions

1. Create a virtual environment:
   ```bash
   python3 -m venv venv
   ```

2. Activate it:
   ```bash
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. (Optional) Set up your Gemini API key for RAG mode:
   ```bash
   export GEMINI_API_KEY="your_api_key_here"
   ```

## Sample Interactions

### Mode 1: Retrieval Only (no API key needed)

```bash
python main.py
# Choose mode 2 (Retrieval only)
# Enter query: "Where is the auth token generated?"
```

Output (raw snippets from AUTH.md):

```
[AUTH.md]
Tokens are created by the generate_access_token function inside auth_utils.py.
They are signed using the AUTH_SECRET_KEY environment variable.
```

### Mode 2: RAG (requires GEMINI_API_KEY)

```bash
export GEMINI_API_KEY="sk-..."
python main.py
# Choose mode 3 (RAG)
# Enter query: "Which endpoint lists all users?"
```

Output (generated answer grounded in API_REFERENCE.md):

```
The GET /api/users endpoint returns all users and requires a valid Authorization token.
This is documented in API_REFERENCE.md.
```

## Design Decisions

1. **Simple keyword-based retrieval** instead of embeddings — reduces dependencies and is easy to understand/debug during a class presentation.

2. **Groundedness check via source mention** instead of LLM-as-judge — the evaluation checks if the RAG answer mentions a retrieved source filename, which is a cheap but effective proxy for "not hallucinating." This avoids the cost and complexity of using an LLM to judge another LLM's output.

3. **Fixed test set + automated checking** instead of manual evaluation — the 8 queries in `dataset.py` are run every time, producing reproducible pass/fail results that don't depend on subjective judgment.

4. **Graceful degradation without API key** — if `GEMINI_API_KEY` is not set, retrieval evaluation still runs, and RAG eval reports "skipped" instead of crashing. This ensures the test harness always produces output.

## Testing Summary

**How to run the evaluation:**

```bash
python evaluation.py
```

This runs 8 sample queries through both retrieval and RAG, checking:
- **Retrieval hit rate:** % of queries where the expected doc was retrieved
- **RAG groundedness:** % of answers that cite their source or correctly refuse

**Test Results (no API key):**

| Query | Expected Source | Retrieved? | RAG Grounded? | Result |
|-------|-----------------|------------|---------------|--------|
| Where is the auth token generated? | AUTH.md | ✓ | skipped | — |
| What environment variables are required  | AUTH.md | ✓ | skipped | — |
| How do I connect to the database? | DATABASE.md | ✗ | skipped | — |
| Which endpoint lists all users? | API_REFERENCE.md | ✓ | skipped | — |
| What does the /api/projects/<project_id> | API_REFERENCE.md | ✓ | skipped | — |
| Is there any mention of payment processi | (none) | ✗ | skipped | — |
| How does a client refresh an access toke | AUTH.md | ✗ | skipped | — |
| Which fields are stored in the users tab | API_REFERENCE.md, DATABASE.md | ✓ | skipped | — |

**Retrieval Performance:** 62.5% (5/8 queries found the expected doc). The three failures are:
- "How do I connect to the database?" — keyword "connect" doesn't match DATABASE.md content well
- "Is there any mention of payment processing?" — correctly found nothing (refusal is correct)
- "How does a client refresh an access token?" — "refresh" not well matched in current docs

**RAG Performance:** To see groundedness results, set `GEMINI_API_KEY` and run `python evaluation.py` again. Expected: 75-90% of answers should cite their source, showing the system prefers grounding over hallucination.

## Reflection

**What this project taught me about AI and problem-solving:**

1. **Simple baselines matter** — before adding LLMs, a keyword-retriever alone shows which docs are hard to find. This guides both what the LLM sees and what to improve in the docs themselves.

2. **Evaluation is not just measurement; it's design** — the choice to evaluate groundedness by "mentions a source filename" is a design choice, not an objective truth. It trades perfect accuracy for simplicity and reproducibility, which is the right trade at project start.

3. **Graceful degradation builds trust** — making the system work without an API key (retrieval-only) and reporting "skipped" for unavailable features ensures students can understand the system even if they don't have credentials. This is better than mysterious failures.

4. **RAG is not magic** — combining retrieval + generation only works if both parts work. A bad retriever gives the LLM garbage, and no LLM can fix that. Measure both independently.

---

**Collaboration with AI during this project:**

- **Helpful suggestion:** Using a "groundedness heuristic" (check if answer mentions source filename) rather than building an LLM-judge for the LLM. This saved 2 days and kept the evaluation understandable for a 5-min demo.

- **Flawed suggestion:** Early on, AI proposed a complex "confidence scoring" system where each snippet got a score and the LLM answer was weighted by snippet confidence. This added 3 layers of logic without clear benefit and I ditched it for the simpler "did retrieval work + is answer grounded" check.
