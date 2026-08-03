"""
Core DocuBot class responsible for:
- Loading documents from the docs/ folder
- Building a simple retrieval index (Phase 1)
- Retrieving relevant snippets (Phase 1)
- Supporting retrieval only answers
- Supporting RAG answers when paired with Gemini (Phase 2)
"""

import os
import glob
import re



class DocuBot:
    MIN_RELEVANCE_SCORE = 2  # Minimum query-word matches required for meaningful evidence

    def __init__(self, docs_folder="docs", llm_client=None):
        """
        docs_folder: directory containing project documentation files
        llm_client: optional Gemini client for LLM based answers
        """
        self.docs_folder = docs_folder
        self.llm_client = llm_client

        # Load documents into memory
        self.documents = self.load_documents()  # List of (filename, text)

        # Build chunks (paragraphs) for retrieval
        self.chunks = self.build_chunks(self.documents)

        # Build a retrieval index (implemented in Phase 1)
        self.index = self.build_index(self.documents)

    # -----------------------------------------------------------
    # Document Loading
    # -----------------------------------------------------------

    def load_documents(self):
        """
        Loads all .md and .txt files inside docs_folder.
        Returns a list of tuples: (filename, text)
        """
        docs = []
        pattern = os.path.join(self.docs_folder, "*.*")
        for path in glob.glob(pattern):
            if path.endswith(".md") or path.endswith(".txt"):
                with open(path, "r", encoding="utf8") as f:
                    text = f.read()
                filename = os.path.basename(path)
                docs.append((filename, text))
        return docs

    def chunk_document(self, text):
        """
        Split a document into paragraphs (separated by blank lines).
        Returns a list of non-empty paragraph strings.
        """
        paragraphs = re.split(r"\n\s*\n", text)
        return [p.strip() for p in paragraphs if p.strip()]

    def build_chunks(self, documents):
        """
        Convert a list of (filename, text) documents into a flat list of
        (filename, chunk_text) tuples, one per paragraph.
        """
        chunks = []
        for filename, text in documents:
            paragraphs = self.chunk_document(text)
            for paragraph in paragraphs:
                chunks.append((filename, paragraph))
        return chunks

    # -----------------------------------------------------------
    # Index Construction (Phase 1)
    # -----------------------------------------------------------

    def build_index(self, documents):
        """
        Build a tiny inverted index mapping lowercase words to the documents
        they appear in.

        Example structure:
        {
            "token": ["AUTH.md", "API_REFERENCE.md"],
            "database": ["DATABASE.md"]
        }

        """
        index = {}
        for filename, text in documents:
            tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
            for token in tokens:
                index.setdefault(token, []).append(filename)
        return index

    # -----------------------------------------------------------
    # Scoring and Retrieval (Phase 1)
    # -----------------------------------------------------------

    def score_document(self, query, text):
        """
        TODO (Phase 1):
        Return a simple relevance score for how well the text matches the query.

        Suggested baseline:
        - Convert query into lowercase words
        - Count how many appear in the text
        - Return the count as the score
        """
        query_words = re.findall(r"[a-z0-9]+", query.lower())
        text_words = set(re.findall(r"[a-z0-9]+", text.lower()))
        return sum(1 for word in query_words if word in text_words)

    def retrieve(self, query, top_k=3):
        """
        Use the index and scoring function to select top_k relevant document snippets.

        Return a list of (score, filename, text) sorted by score descending.
        Score represents the number of query words matching the snippet.
        """
        scored = []
        for filename, text in self.chunks:
            score = self.score_document(query, text)
            if score > 0:
                scored.append((score, filename, text))

        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:top_k]

    # -----------------------------------------------------------
    # Answering Modes
    # -----------------------------------------------------------

    def answer_retrieval_only(self, query, top_k=3):
        """
        Phase 1 retrieval only mode.
        Returns raw snippets and filenames with no LLM involved.
        """
        scored_snippets = self.retrieve(query, top_k=top_k)

        if not scored_snippets or scored_snippets[0][0] < self.MIN_RELEVANCE_SCORE:
            return "I do not know based on these docs."

        formatted = []
        for _, filename, text in scored_snippets:
            formatted.append(f"[{filename}]\n{text}\n")

        return "\n---\n".join(formatted)

    def answer_rag(self, query, top_k=3):
        """
        Phase 2 RAG mode.
        Uses student retrieval to select snippets, then asks Gemini
        to generate an answer using only those snippets.
        """
        if self.llm_client is None:
            raise RuntimeError(
                "RAG mode requires an LLM client. Provide a GeminiClient instance."
            )

        scored_snippets = self.retrieve(query, top_k=top_k)

        if not scored_snippets or scored_snippets[0][0] < self.MIN_RELEVANCE_SCORE:
            return "I do not know based on these docs."

        snippets = [(filename, text) for _, filename, text in scored_snippets]
        return self.llm_client.answer_from_snippets(query, snippets)

    # -----------------------------------------------------------
    # Bonus Helper: concatenated docs for naive generation mode
    # -----------------------------------------------------------

    def full_corpus_text(self):
        """
        Returns all documents concatenated into a single string.
        This is used in Phase 0 for naive 'generation only' baselines.
        """
        return "\n\n".join(text for _, text in self.documents)
