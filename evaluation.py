"""
A lightweight evaluation harness for DocuBot.

This module helps students compare:
- naive generation over the full docs
- retrieval only answers
- RAG answers (retrieval + Gemini)

Evaluation metrics:
- Retrieval hit rate: fraction of queries where expected docs appear in results
- RAG groundedness: whether RAG answers are grounded in retrieved snippets (not hallucinated)
- Per-query pass/fail combining both signals

Gracefully handles missing GEMINI_API_KEY: retrieval eval always runs,
RAG eval reports "skipped" without crashing.
"""

from dataset import SAMPLE_QUERIES


# -----------------------------------------------------------
# Expected document signals for evaluation
# -----------------------------------------------------------
# This dictionary maps a query substring to the filename(s)
# that should be relevant. It does NOT need to be perfect.
# It simply gives students a way to measure improvements.
#
# Example:
#   If a query contains the phrase "auth token",
#   evaluation expects AUTH.md to appear in the retrieval results.
#
EXPECTED_SOURCES = {
    "auth token": ["AUTH.md"],
    "environment variables": ["AUTH.md"],
    "database": ["DATABASE.md"],
    "users": ["API_REFERENCE.md"],
    "projects": ["API_REFERENCE.md"],
    "refresh": ["AUTH.md"],
    "users table": ["DATABASE.md"],
}


def expected_files_for_query(query):
    """
    Returns a list of expected filenames based on simple substring matching.
    """
    query_lower = query.lower()
    matches = []
    for key, files in EXPECTED_SOURCES.items():
        if key in query_lower:
            matches.extend(files)
    return matches


# -----------------------------------------------------------
# Evaluation function
# -----------------------------------------------------------

def evaluate_retrieval(bot, top_k=3):
    """
    Runs DocuBot's retrieval system against SAMPLE_QUERIES.
    Returns a tuple: (hit_rate, detailed_results)

    hit_rate: fraction of queries where at least one retrieved snippet's
              filename matched an expected filename.
    detailed_results: list of dictionaries with structured info.
    """
    results = []
    hits = 0

    for query in SAMPLE_QUERIES:
        expected = expected_files_for_query(query)
        retrieved = bot.retrieve(query, top_k=top_k)

        retrieved_files = [fname for _, fname, _ in retrieved]

        hit = any(f in retrieved_files for f in expected) if expected else False
        if hit:
            hits += 1

        results.append({
            "query": query,
            "expected": expected,
            "retrieved": retrieved_files,
            "hit": hit
        })

    hit_rate = hits / len(SAMPLE_QUERIES)
    return hit_rate, results


# -----------------------------------------------------------
# RAG Evaluation
# -----------------------------------------------------------

def evaluate_rag(bot, top_k=3):
    """
    Evaluates DocuBot's RAG answers for groundedness.

    Checks:
    - Was retrieval correct? (expected file in retrieved results)
    - Is the RAG answer grounded? (mentions a retrieved source, doesn't hallucinate)

    If bot.llm_client is None (no GEMINI_API_KEY):
    - Returns results with "skipped": True marker per query
    - Does not crash; allows graceful degradation

    Returns: (pass_rate, results)
    - pass_rate: fraction of queries where both retrieval and groundedness pass
    - results: list of dicts with query, expected, retrieved, answer, is_grounded, pass_fail, skipped
    """
    results = []
    passes = 0

    if bot.llm_client is None:
        for query in SAMPLE_QUERIES:
            expected = expected_files_for_query(query)
            results.append({
                "query": query,
                "expected": expected,
                "retrieved": [],
                "answer": "(skipped: no GEMINI_API_KEY)",
                "is_grounded": None,
                "pass_fail": None,
                "skipped": True
            })
        return 0.0, results

    for query in SAMPLE_QUERIES:
        expected = expected_files_for_query(query)
        retrieved = bot.retrieve(query, top_k=top_k)
        retrieved_files = [fname for _, fname, _ in retrieved]

        answer = bot.answer_rag(query, top_k=top_k)

        hit = any(f in retrieved_files for f in expected) if expected else False

        is_grounded = _check_groundedness(answer, retrieved_files)

        pass_fail = hit and is_grounded if expected else is_grounded
        if pass_fail:
            passes += 1

        results.append({
            "query": query,
            "expected": expected,
            "retrieved": retrieved_files,
            "answer": answer,
            "is_grounded": is_grounded,
            "pass_fail": pass_fail,
            "skipped": False
        })

    pass_rate = passes / len(SAMPLE_QUERIES) if SAMPLE_QUERIES else 0.0
    return pass_rate, results


def _check_groundedness(answer, retrieved_files):
    """
    Simple heuristic: answer is grounded if:
    - It's a refusal ("I do not know...") — correct abstention, grounded, OR
    - It mentions at least one of the retrieved source filenames

    This approximates "the model cited its sources" as a proxy for groundedness.
    """
    refusal_marker = "I do not know"
    if refusal_marker in answer:
        return True

    answer_lower = answer.lower()
    for fname in retrieved_files:
        if fname.lower() in answer_lower:
            return True

    return False


# -----------------------------------------------------------
# Pretty printing
# -----------------------------------------------------------

def print_eval_results(hit_rate, results):
    """
    Nicely formats retrieval evaluation results.
    """
    print("\nRetrieval Evaluation Results")
    print("----------------------------")
    print(f"Hit rate: {hit_rate:.2%}\n")

    for item in results:
        print(f"Query: {item['query']}")
        print(f"  Expected:  {item['expected']}")
        print(f"  Retrieved: {item['retrieved']}")
        print(f"  Hit:       {item['hit']}")
        print()


def print_rag_eval_results(pass_rate, results):
    """
    Nicely formats RAG evaluation results.
    """
    print("\nRAG Evaluation Results")
    print("----------------------")

    if results and results[0].get("skipped"):
        print("Status: Skipped (no GEMINI_API_KEY)\n")
        for item in results:
            print(f"Query: {item['query']}")
            print(f"  Status: Skipped")
            print()
        return

    print(f"Pass rate: {pass_rate:.2%}\n")

    for item in results:
        print(f"Query: {item['query']}")
        print(f"  Expected:    {item['expected']}")
        print(f"  Retrieved:   {item['retrieved']}")
        print(f"  Grounded:    {item['is_grounded']}")
        print(f"  Pass/Fail:   {item['pass_fail']}")
        if item['answer']:
            answer_preview = (item['answer'][:100] + "...") if len(item['answer']) > 100 else item['answer']
            print(f"  Answer:      {answer_preview}")
        print()


def results_to_markdown_table(retrieval_results, rag_results):
    """
    Converts evaluation results into a markdown table.

    Returns a string with columns:
    Query | Expected Source | Retrieved? | RAG Grounded? | Result
    """
    lines = [
        "| Query | Expected Source | Retrieved? | RAG Grounded? | Result |",
        "|-------|-----------------|------------|---------------|--------|",
    ]

    for i, ret_item in enumerate(retrieval_results):
        query = ret_item['query']
        expected = ", ".join(ret_item['expected']) if ret_item['expected'] else "(none)"
        retrieved = "✓" if ret_item['hit'] else "✗"

        if rag_results[i].get("skipped"):
            rag_grounded = "skipped"
            result = "—"
        else:
            rag_item = rag_results[i]
            rag_grounded = "✓" if rag_item['is_grounded'] else "✗"
            result = "✓" if rag_item['pass_fail'] else "✗"

        lines.append(f"| {query[:40]} | {expected} | {retrieved} | {rag_grounded} | {result} |")

    return "\n".join(lines)


# -----------------------------------------------------------
# Optional CLI entry point
# -----------------------------------------------------------

if __name__ == "__main__":
    from docubot import DocuBot
    from dotenv import load_dotenv

    load_dotenv()

    print("DocuBot Evaluation Harness")
    print("==========================\n")

    try:
        from llm_client import GeminiClient
        llm_client = GeminiClient()
    except RuntimeError:
        print("Warning: GEMINI_API_KEY not set. RAG evaluation will be skipped.\n")
        llm_client = None

    bot = DocuBot(llm_client=llm_client)

    ret_rate, ret_results = evaluate_retrieval(bot)
    print_eval_results(ret_rate, ret_results)

    rag_rate, rag_results = evaluate_rag(bot)
    print_rag_eval_results(rag_rate, rag_results)

    print("="*70)
    print("Markdown Table (copy into README.md Testing Summary):")
    print("="*70)
    table = results_to_markdown_table(ret_results, rag_results)
    print(table)
    print()
