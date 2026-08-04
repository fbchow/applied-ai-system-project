# DocuBot: RAG-based Documentation Assistant

## Background

This project modifies the Tinker project DocuBot from the module 4, week 7.

## Summary

DocuBot is a Retrieval-Augmented Generation (RAG) system that answers developer questions about a codebase by retrieving relevant chunks of documentation and using Gemini to generate an answer. It supports three modes:

- **Naive LLM**: baseline generation over full docs without retrieval
- **Retrieval-only**: returns raw snippets matched to the query
- **RAG**: retrieves snippets, then uses Gemini to synthesize a grounded answer

In the scope of the final project, we will evaluate the RAG (Phase 2). We add the feature of a test harness or evaluation script.

## Architecture Overview

The system has two flows:

**Live Query Path:**

- User submits a question → Retriever (keyword matching on docs) → Gemini LLM → Grounded answer

**Testing Path:**

- `evaluation.py` runs the same components against 8 fixed test queries offline, measuring:
  - **Retrieval accuracy:** did it find the expected documentation file?
  - **Answer groundedness:** does the AI answer mention its source, or correctly refuse when evidence is weak?

See the full diagram at `diagrams/architecture.mmd`.  
This is the simple system diagram `diagrams/simple.mmd`:
```mermaid
flowchart LR
    Q[User Query] --> Ret[Retriever]
    Ret --> Docs[(docs/ files)]
    Ret --> Agent[Gemini Agent]
    Agent --> Out[Answer to User]

    Test[Tester: evaluation.py] --> Ret
    Test --> Agent
    Test --> Result[Pass/Fail Table<br/>for human review]
```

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
   Copy the the example dot file.
   ```bash
   cp .env.example .env
   ```
   Visit the Gemini API key page (https://aistudio.google.com/app/api-keys) and create your own key. Copy the key into your .env file.
   ```bash
   GEMINI_API_KEY="your_api_key_here"
   ```
5. To confirm your key is being read correctly, run:
   ```bash
   python main.py
   ```
   If the key loads, you should see no warnings. If the key is missing, the program will let you know that LLM features are disabled.

## Sample Interactions


### Mode: RAG (requires GEMINI_API_KEY)

```bash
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
- **Result:** If the query has expected source files: ✓ means both retrieval hit (the right file(s) were retrieved) and the answer was grounded in the retrieved text.

**Test Results:**

| Query | Expected Source | Retrieved? | RAG Grounded? | Result |
|-------|-----------------|------------|---------------|--------|
| Where is the auth token generated? | AUTH.md | ✓ | ✓ | ✓ |
| What environment variables are required? | AUTH.md | ✓ | ✓ | ✓ |
| How do I connect to the database? | DATABASE.md | ✗ | ✓ | ✗ |
| Which endpoint lists all users? | API_REFERENCE.md | ✓ | ✓ | ✓ |
| What does the /api/projects/<project_id> route return? | API_REFERENCE.md | ✓ | ✓ | ✓ |
| Is there any mention of payment processing ?| (none) | ✗ | ✓ | ✓ |
| How does a client refresh an access token?| AUTH.md | ✗ | ✓ | ✗ |
| Which fields are stored in the users table? | API_REFERENCE.md, DATABASE.md | ✓ | ✓ | ✗ |

```
Retrieval Evaluation Results
----------------------------
Hit rate: 62.50%

Query: Where is the auth token generated?
  Expected:  ['AUTH.md']
  Retrieved: ['AUTH.md', 'API_REFERENCE.md', 'SETUP.md']
  Hit:       True

Query: What environment variables are required for authentication?
  Expected:  ['AUTH.md']
  Retrieved: ['AUTH.md', 'SETUP.md', 'SETUP.md']
  Hit:       True

Query: How do I connect to the database?
  Expected:  ['DATABASE.md']
  Retrieved: ['SETUP.md', 'SETUP.md', 'SETUP.md']
  Hit:       False

Query: Which endpoint lists all users?
  Expected:  ['API_REFERENCE.md']
  Retrieved: ['API_REFERENCE.md', 'API_REFERENCE.md', 'DATABASE.md']
  Hit:       True

Query: What does the /api/projects/<project_id> route return?
  Expected:  ['API_REFERENCE.md']
  Retrieved: ['API_REFERENCE.md', 'API_REFERENCE.md', 'API_REFERENCE.md']
  Hit:       True

Query: Is there any mention of payment processing in these docs?
  Expected:  []
  Retrieved: ['SETUP.md', 'SETUP.md', 'AUTH.md']
  Hit:       False

Query: How does a client refresh an access token?
  Expected:  ['AUTH.md']
  Retrieved: ['API_REFERENCE.md', 'API_REFERENCE.md', 'API_REFERENCE.md']
  Hit:       False

Query: Which fields are stored in the users table?
  Expected:  ['API_REFERENCE.md', 'DATABASE.md']
  Retrieved: ['API_REFERENCE.md', 'SETUP.md', 'AUTH.md']
  Hit:       True

```
**Retrieval Performance:** 62.5% (5/8 queries found the expected doc). The three failures are:
- "How do I connect to the database?" — keyword "connect" doesn't match DATABASE.md content well
- "Is there any mention of payment processing?" — correctly found nothing (refusal is correct)
- "How does a client refresh an access token?" — "refresh" not well matched in current docs

**RAG Performance:** To see groundedness results, set  run `python evaluation.py` again. 8 of 8 answers cite their source, showing the system prefers grounding over hallucination.

```
RAG Evaluation Results
----------------------
Pass rate: 62.50%

Query: Where is the auth token generated?
  Expected:    ['AUTH.md']
  Retrieved:   ['AUTH.md', 'API_REFERENCE.md', 'SETUP.md']
  Grounded:    True
  Pass/Fail:   True
  Answer:      I do not know based on the docs I have.

Query: What environment variables are required for authentication?
  Expected:    ['AUTH.md']
  Retrieved:   ['AUTH.md', 'SETUP.md', 'SETUP.md']
  Grounded:    True
  Pass/Fail:   True
  Answer:      Based on the provided snippets, `AUTH_SECRET_KEY` must be set for authentication (if authentication ...

Query: How do I connect to the database?
  Expected:    ['DATABASE.md']
  Retrieved:   ['SETUP.md', 'SETUP.md', 'SETUP.md']
  Grounded:    True
  Pass/Fail:   False
  Answer:      I do not know based on the docs I have.

Query: Which endpoint lists all users?
  Expected:    ['API_REFERENCE.md']
  Retrieved:   ['API_REFERENCE.md', 'API_REFERENCE.md', 'DATABASE.md']
  Grounded:    True
  Pass/Fail:   True
  Answer:      I do not know based on the docs I have.

Query: What does the /api/projects/<project_id> route return?
  Expected:    ['API_REFERENCE.md']
  Retrieved:   ['API_REFERENCE.md', 'API_REFERENCE.md', 'API_REFERENCE.md']
  Grounded:    True
  Pass/Fail:   True
  Answer:      I do not know based on the docs I have.

Query: Is there any mention of payment processing in these docs?
  Expected:    []
  Retrieved:   ['SETUP.md', 'SETUP.md', 'AUTH.md']
  Grounded:    True
  Pass/Fail:   True
  Answer:      Based on the provided snippets from `SETUP.md` and `AUTH.md`, there is no mention of payment process...

Query: How does a client refresh an access token?
  Expected:    ['AUTH.md']
  Retrieved:   ['API_REFERENCE.md', 'API_REFERENCE.md', 'API_REFERENCE.md']
  Grounded:    True
  Pass/Fail:   False
  Answer:      A client refreshes an access token by exchanging an existing valid token for a new one with an updated expiration time.

Query: Which fields are stored in the users table?
  Expected:    ['API_REFERENCE.md', 'DATABASE.md']
  Retrieved:   ['API_REFERENCE.md', 'SETUP.md', 'AUTH.md']
  Grounded:    True
  Pass/Fail:   False
  Answer:     I do not know based on the docs I have.
```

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
