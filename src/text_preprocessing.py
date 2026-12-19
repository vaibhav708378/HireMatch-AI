"""NLP text preprocessing utilities with lazy spaCy loading and graceful fallback."""

from __future__ import annotations

import logging
import re
from collections import Counter
from threading import Lock
from typing import Any

logger = logging.getLogger("hirematch.nlp")

_nlp_instance: Any = None
_nlp_load_attempted = False
_nlp_lock = Lock()

# Fallback stop words used only if spaCy model is unavailable.
FALLBACK_STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could", "should",
    "may", "might", "must", "can", "this", "that", "these", "those", "it", "its",
    "as", "into", "about", "using", "used", "use", "work", "working", "worked",
    "experience", "experienced", "strong", "good", "well", "also", "such", "we",
    "you", "your", "our", "their", "they", "he", "she", "i", "me", "my", "am",
    "not", "no", "nor", "if", "then", "than", "when", "where", "which", "who",
    "whom", "what", "how", "why", "all", "any", "both", "each", "few", "more",
    "most", "other", "some", "over", "under", "again", "further", "once", "here",
    "there", "very", "just", "only", "own", "same", "so", "too", "etc", "via",
    "per", "within", "across", "including", "related", "ability", "role", "team",
}


def get_nlp():
    """Lazily load and cache the spaCy English pipeline once per process."""
    global _nlp_instance, _nlp_load_attempted
    if _nlp_load_attempted:
        return _nlp_instance

    with _nlp_lock:
        if _nlp_load_attempted:
            return _nlp_instance
        _nlp_load_attempted = True
        try:
            import spacy

            _nlp_instance = spacy.load("en_core_web_sm")
            logger.info("Loaded spaCy model 'en_core_web_sm'.")
        except Exception as exc:
            logger.warning(
                "spaCy model 'en_core_web_sm' unavailable (%s). Using regex/NLP fallback.",
                type(exc).__name__,
            )
            _nlp_instance = None
    return _nlp_instance


def get_nlp_status() -> dict[str, Any]:
    """Return current NLP runtime availability for diagnostics and API transparency."""
    nlp = get_nlp()
    if nlp is not None:
        return {
            "spacy_available": True,
            "model": nlp.meta.get("name", "en_core_web_sm"),
            "version": nlp.meta.get("version", "unknown"),
        }
    return {
        "spacy_available": False,
        "model": None,
        "version": None,
    }


def clean_raw_text(text: str) -> str:
    """Normalize whitespace and control characters while keeping structure."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    text = text.replace("\u2022", "- ").replace("\u25cf", "- ").replace("\u25aa", "- ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def preprocess_text(text: str) -> str:
    """Preprocess text by stripping URLs/emails, lemmatizing, and removing stopwords.

    Preserves technical tokens such as C++, C#, Node.js, and .NET.
    """
    if not text or not text.strip():
        return ""

    # Remove URLs and email addresses
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", text)
    cleaned = re.sub(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b", " ", cleaned)

    # Preserve +, #, and internal dots (e.g., node.js, c++, c#, .net)
    cleaned = re.sub(r"[^a-zA-Z0-9+#.\s-]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    nlp = get_nlp()
    tokens: list[str] = []

    if nlp is not None:
        # Cap length to keep CPU predictable on very large documents
        doc = nlp(cleaned[:100_000])
        for token in doc:
            raw = token.text.strip(".,;:")
            if not raw or token.is_punct or token.is_space:
                continue
            low = raw.lower()
            if token.is_stop and low not in {"c", "r", "go"}:
                continue
            if len(low) == 1 and low not in {"c", "r"}:
                continue
            # Keep technical symbols intact instead of over-lemmatizing
            if any(ch in raw for ch in "+#."):
                tokens.append(low.strip("."))
            else:
                lemma = token.lemma_.lower().strip(".,;:")
                if lemma and lemma not in FALLBACK_STOP_WORDS and len(lemma) > 1:
                    tokens.append(lemma)
    else:
        for raw in cleaned.split():
            tok = raw.strip(".,;:-").lower()
            if not tok or tok in FALLBACK_STOP_WORDS:
                continue
            if len(tok) == 1 and tok not in {"c", "r"}:
                continue
            tokens.append(tok)

    return " ".join(tokens)


def extract_keywords(text: str, top_n: int = 20) -> list[str]:
    """Extract salient domain keywords and noun phrases from text."""
    if not text or not text.strip():
        return []

    nlp = get_nlp()
    counts: Counter[str] = Counter()

    if nlp is not None:
        doc = nlp(text[:50_000])
        for chunk in doc.noun_chunks:
            phrase = re.sub(r"\s+", " ", chunk.text).strip(" .,:;-•()[]").lower()
            # Filter noisy determiners/pronouns at start
            phrase = re.sub(r"^(the|a|an|our|your|their|strong|good|proven|hands-on)\s+", "", phrase)
            words = phrase.split()
            if 1 <= len(words) <= 3 and 3 <= len(phrase) <= 40:
                if not all(w in FALLBACK_STOP_WORDS for w in words):
                    counts[phrase] += 1

        for token in doc:
            if (
                token.pos_ in {"NOUN", "PROPN"}
                and not token.is_stop
                and not token.is_punct
                and len(token.text) >= 2
                and token.text.isalpha()
            ):
                counts[token.lemma_.lower()] += 1
    else:
        cleaned = preprocess_text(text)
        for token in cleaned.split():
            if len(token) >= 3 and not token.isdigit():
                counts[token] += 1

    # Remove duplicates that are already contained in higher-value phrases? Keep crisp top terms.
    keywords: list[str] = []
    seen: set[str] = set()
    for term, _freq in counts.most_common(top_n * 3):
        if term in seen or term.isdigit():
            continue
        if len(term) < 2:
            continue
        if term in FALLBACK_STOP_WORDS:
            continue
        seen.add(term)
        keywords.append(term)
        if len(keywords) >= top_n:
            break

    return keywords


def extract_sentences(text: str) -> list[str]:
    """Split text into cleaned lines/sentences for quality inspection."""
    if not text:
        return []
    lines: list[str] = []
    for raw_line in text.splitlines():
        line = re.sub(r"^[\s•\-*▪●◦–—]+", "", raw_line).strip()
        if line:
            lines.append(line)
    return lines


if __name__ == "__main__":
    sample = """
    I am working on Python programming
    and developing machine learning projects using Node.js and C++.
    """
    print(preprocess_text(sample))
