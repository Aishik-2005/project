"""NLP Preprocessor for Municipal Grievance Text."""
import re
from typing import List

# Standard English stopwords commonly occurring in municipal citizen complaints
STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both",
    "but", "by", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does", "doesn't",
    "doing", "don't", "down", "during", "each", "few", "for", "from", "further", "had", "hadn't",
    "has", "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here",
    "here's", "hers", "herself", "him", "himself", "his", "how", "how's", "i", "i'd", "i'll",
    "i'm", "i've", "if", "in", "into", "is", "isn't", "it", "it's", "its", "itself", "let's",
    "me", "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off", "on",
    "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own",
    "same", "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so", "some",
    "such", "than", "that", "that's", "the", "their", "theirs", "them", "themselves", "then",
    "there", "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this",
    "those", "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we",
    "we'd", "we'll", "we're", "we've", "were", "weren't", "what", "what's", "when", "when's",
    "where", "where's", "which", "while", "who", "who's", "whom", "why", "why's", "with",
    "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your",
    "yours", "yourself", "yourselves", "please", "sir", "madam", "dear", "complaint", "issue"
}

SEVERITY_KEYWORDS = {
    "burst": 2.5,
    "pipe burst": 3.0,
    "flooding": 2.2,
    "overflow": 2.0,
    "contamination": 2.8,
    "contaminated": 2.8,
    "foul smell": 1.8,
    "hospital": 2.4,
    "school": 2.2,
    "hazard": 2.0,
    "hazardous": 2.2,
    "accident": 2.5,
    "electric shock": 3.0,
    "open drain": 2.3,
    "manhole": 2.0,
    "sparking": 2.5,
    "knee-deep": 2.0,
}


def clean_text(text: str) -> str:
    """Normalize and clean input complaint text."""
    if not text:
        return ""
    text = text.lower()
    # Remove URLs, phone numbers, special noise
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"\b\d{10}\b", " ", text)
    # Retain alphanumeric and spaces
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    # Collapse multiple whitespaces
    tokens = [w for w in text.split() if len(w) > 2 and w not in STOPWORDS]
    return " ".join(tokens)


def extract_severity_score(text: str) -> float:
    """Compute normalized text severity score [0.0 - 1.0] from critical civic keywords."""
    if not text:
        return 0.3
    lower = text.lower()
    score = 0.0
    for keyword, weight in SEVERITY_KEYWORDS.items():
        if keyword in lower:
            score += weight
    normalized = min(1.0, max(0.1, score / 4.0))
    return normalized
