"""
Targeted regression test for the evaluate_rag tuple-unpacking bug.

Bug recap: evaluate_rag previously built retrieved_files with
`[fname for _, _, _ in retrieved]`, which discarded the filename
(the 2nd element of each (score, filename, text) tuple) instead of
capturing it. That silently corrupted retrieval-hit and groundedness
checks without ever raising an exception.

This test runs one known query through evaluate_rag with a stub LLM
client (no network / API key required) and asserts the retrieved
filenames are real filename strings like "AUTH.md", not scores.
"""

from docubot import DocuBot
from evaluation import evaluate_rag


class FakeLLMClient:
    """Stub LLM client so evaluate_rag can run without a real Gemini call."""

    def answer_from_snippets(self, query, snippets):
        # Cite the first snippet's filename so groundedness passes.
        filename = snippets[0][0]
        return f"Based on {filename}, here is the answer."


def test_evaluate_rag_retrieved_files_are_filenames():
    bot = DocuBot(llm_client=FakeLLMClient())

    _, results = evaluate_rag(bot, top_k=3)

    # At least one query should have produced non-empty retrieval.
    assert any(r["retrieved"] for r in results)

    for r in results:
        for fname in r["retrieved"]:
            assert isinstance(fname, str), (
                f"Expected filename string, got {fname!r} ({type(fname)})"
            )
            assert not isinstance(fname, (int, float)), (
                "retrieved_files contains a score, not a filename -- "
                "tuple unpacking regressed in evaluate_rag"
            )
            assert fname.endswith((".md", ".txt")), (
                f"'{fname}' doesn't look like a real doc filename"
            )


if __name__ == "__main__":
    test_evaluate_rag_retrieved_files_are_filenames()
    print("OK: evaluate_rag retrieved_files contains real filenames.")
