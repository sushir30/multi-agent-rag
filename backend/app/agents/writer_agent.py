# app/agents/writer_agent.py

import os
import re
from huggingface_hub import InferenceClient

from app.config import HF_MODEL_NAME, HF_MAX_TOKENS, HF_TEMPERATURE
from app.agents.json_utils import safe_parse_json, FALLBACK_RESPONSE
from app.debug import debug_print, DebugConfig


class WriterAgent:
    def __init__(self):
        token = os.getenv("HF_API_KEY")
        if not token:
            raise ValueError("HF_API_KEY not set")

        # HF Router auto-selects provider
        self.client = InferenceClient(token=token)

    # =========================================================
    # PROMPT BUILDERS
    # =========================================================

    def _build_rag_prompt(self, question, contexts, memory):
        memory_block = ""
        if memory and memory.has_context():
            memory_block = f"\nPrevious answer:\n{memory.last_answer}\n"

        context_block = "\n\n".join(
            f"[Page {c['page']}]\n{c['text']}"
            for c in contexts
            if c["text"].strip()
        ) or "No relevant document content was retrieved."

        return f"""
You are a research assistant.

Use the document as the primary source.

If the document contains definitions, explanations, formulas,
or descriptions related to the question, summarize them clearly.

Only if the document truly does NOT contain relevant information,
use general knowledge and explicitly say so.

If the document does NOT explicitly state the answer,
begin with:
"The document does not explicitly state this, but generally ..."

Return STRICT JSON ONLY:

{{
  "answer": "...",
  "confidence": 0.0
}}

Rules:
- No markdown
- No explanations outside JSON

{memory_block}

Document Context:
{context_block}

Question:
{question}
""".strip()

    def _build_direct_prompt(self, question, memory):
        memory_block = ""
        if memory and memory.has_context():
            memory_block = f"\nPrevious answer:\n{memory.last_answer}\n"

        return f"""
You are an intelligent assistant.

Return STRICT JSON ONLY:

{{
  "answer": "...",
  "citations": [],
  "confidence": 0.0
}}

Rules:
- No markdown
- citations MUST be an empty list

{memory_block}

Question:
{question}
""".strip()

    # =========================================================
    # MAIN GENERATION
    # =========================================================

    def generate_answer(self, question, retrieved_chunks, route, memory):
        try:
            contexts = [
                {
                    "text": c["metadata"].get("text", ""),
                    "page": c["metadata"].get("page", -1),
                }
                for c in retrieved_chunks
            ]

            prompt = (
                self._build_rag_prompt(question, contexts, memory)
                if route == "rag"
                else self._build_direct_prompt(question, memory)
            )

            debug_print(
                DebugConfig.SHOW_WRITER,
                "WriterAgent: generating answer via HF Router"
            )

            response = self.client.chat.completions.create(
                model=HF_MODEL_NAME,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=HF_MAX_TOKENS,
                temperature=HF_TEMPERATURE,
            )

            raw_text = response.choices[0].message.content
            debug_print(
                DebugConfig.SHOW_RAW_LLM,
                f"\n🧪 RAW LLM OUTPUT\n{raw_text}\n"
            )

            parsed = safe_parse_json(raw_text, self.client)

            # -------------------------
            # Post-processing
            # -------------------------
            if route == "rag":
                citations = self._attribute_sentences(
                    parsed.get("answer", ""),
                    retrieved_chunks
                )
                parsed["citations"] = citations
                parsed["confidence"] = self._compute_confidence(
                    citations,
                    retrieved_chunks
                )
            else:
                parsed["citations"] = []
                parsed["confidence"] = round(parsed.get("confidence", 0.7), 2)

            return parsed

        except Exception as e:
            import traceback
            traceback.print_exc()

            debug_print(
                DebugConfig.SHOW_WRITER,
                f"WriterAgent hard fallback triggered: {e}"
            )

            return FALLBACK_RESPONSE.copy()

    # =========================================================
    # SENTENCE → PAGE ATTRIBUTION
    # =========================================================

    def _attribute_sentences(self, answer: str, retrieved_chunks):
        """
        Maps answer sentences to document pages using lexical overlap.
        Lightweight, explainable, non-hallucinatory.
        """
        sentences = self._split_sentences(answer)
        page_map = {}

        for sentence in sentences:
            s_lower = sentence.lower()
            s_tokens = s_lower.split()

            for chunk in retrieved_chunks:
                chunk_text = chunk["metadata"].get("text", "").lower()
                page = chunk["metadata"].get("page", -1)

                # match on first few meaningful tokens
                if any(token in chunk_text for token in s_tokens[:5]):
                    page_map.setdefault(page, []).append(sentence)
                    break

        return [
            {"page": page, "sentences": sents}
            for page, sents in page_map.items()
        ]

    def _split_sentences(self, text: str):
        return [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", text)
            if s.strip()
        ]

    # =========================================================
    # CONFIDENCE SCORING
    # =========================================================

    def _compute_confidence(self, citations, retrieved_chunks):
        if not retrieved_chunks:
            return 0.0

        citation_coverage = min(
            len(citations) / max(len(retrieved_chunks), 1),
            1.0
        )

        scores = [
            c.get("score", 0.25)  # fallback if score missing
            for c in retrieved_chunks
        ]
        avg_retrieval = sum(scores) / len(scores)
        retrieval_score = min(avg_retrieval * 4, 1.0)

        return round(
            0.6 * citation_coverage + 0.4 * retrieval_score,
            2
        )
