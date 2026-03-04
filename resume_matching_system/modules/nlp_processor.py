"""
NLP Processing Module
Handles tokenization, stopword removal, stemming/lemmatization,
candidate name extraction, and skill extraction.
"""

import re
import string
import logging
from typing import List, Tuple

logger = logging.getLogger(__name__)

# ─── NLTK Setup ──────────────────────────────────────────────────────────────

def _setup_nltk():
    """Download required NLTK data silently."""
    import nltk
    resources = [
        ('tokenizers/punkt', 'punkt'),
        ('tokenizers/punkt_tab', 'punkt_tab'),
        ('corpora/stopwords', 'stopwords'),
        ('corpora/wordnet', 'wordnet'),
        ('taggers/averaged_perceptron_tagger', 'averaged_perceptron_tagger'),
        ('taggers/averaged_perceptron_tagger_eng', 'averaged_perceptron_tagger_eng'),
    ]
    for path, pkg in resources:
        try:
            nltk.data.find(path)
        except LookupError:
            nltk.download(pkg, quiet=True)

_setup_nltk()

from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer, PorterStemmer

# ─── Tech Skills Dictionary ────────────────────────────────────────────────────

TECH_SKILLS = {
    # Programming Languages
    'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'ruby', 'go',
    'rust', 'swift', 'kotlin', 'scala', 'r', 'matlab', 'php', 'perl',
    # Web
    'html', 'css', 'react', 'angular', 'vue', 'nodejs', 'django', 'flask',
    'fastapi', 'spring', 'express', 'jquery', 'bootstrap', 'tailwind',
    'next.js', 'nuxt.js', 'graphql', 'rest', 'api',
    # Data / ML / AI
    'machine learning', 'deep learning', 'nlp', 'tensorflow', 'pytorch',
    'keras', 'scikit-learn', 'pandas', 'numpy', 'matplotlib', 'seaborn',
    'opencv', 'transformers', 'bert', 'gpt', 'llm', 'data science',
    'data analysis', 'statistics', 'regression', 'classification',
    # Databases
    'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'sqlite', 'oracle',
    'elasticsearch', 'cassandra', 'dynamodb',
    # Cloud / DevOps
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'ci/cd', 'jenkins',
    'github actions', 'terraform', 'ansible', 'linux', 'bash', 'git',
    # Other
    'agile', 'scrum', 'jira', 'microservices', 'blockchain', 'cybersecurity',
    'networking', 'ui/ux', 'figma', 'excel', 'powerbi', 'tableau',
    # Soft Skills
    'communication', 'leadership', 'teamwork', 'problem solving',
    'critical thinking', 'time management', 'project management'
}

# ─── Name Patterns ────────────────────────────────────────────────────────────

NAME_PATTERNS = [
    r'^([A-Z][a-z]+ [A-Z][a-z]+)',
    r'Name[:\s]+([A-Z][a-z]+ [A-Z][a-z]+)',
    r'OBJECTIVE|SUMMARY|EXPERIENCE|EDUCATION|SKILLS',
]


# ─── NLP Processor Class ──────────────────────────────────────────────────────

class NLPProcessor:
    """
    Full NLP pipeline:
      1. Clean & normalise text
      2. Tokenise
      3. Remove stop words
      4. Lemmatise tokens
      5. Reconstruct processed string for TF-IDF
    """

    def __init__(self):
        self.lemmatizer = WordNetLemmatizer()
        self.stemmer = PorterStemmer()
        self.stop_words = set(stopwords.words('english'))
        # Keep some important words that NLTK treats as stopwords
        self.stop_words -= {'not', 'no', 'nor', 'but', 'however'}

    # ── Public API ────────────────────────────────────────────────────────────

    def preprocess(self, text: str, use_stemming: bool = False) -> str:
        """
        Full preprocessing pipeline.
        Returns a single whitespace-separated token string for TF-IDF.
        """
        text = self._clean(text)
        tokens = self._tokenize(text)
        tokens = self._remove_stopwords(tokens)
        if use_stemming:
            tokens = [self.stemmer.stem(t) for t in tokens]
        else:
            tokens = [self.lemmatizer.lemmatize(t) for t in tokens]
        return ' '.join(tokens)

    def extract_candidate_name(self, text: str) -> str:
        """Heuristically extract a candidate name from raw resume text."""
        lines = [l.strip() for l in text.split('\n') if l.strip()]

        # Try first non-empty line – often the name
        if lines:
            first = lines[0]
            # Looks like a name: 2-4 words, each capitalised, no numbers
            parts = first.split()
            if (2 <= len(parts) <= 4
                    and all(p[0].isupper() for p in parts if p)
                    and not any(char.isdigit() for char in first)):
                return first

        # Regex scan through first 10 lines
        for line in lines[:10]:
            m = re.match(r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})$', line)
            if m:
                return m.group(1)

        return 'Unknown Candidate'

    def extract_skills(self, text: str) -> List[str]:
        """Extract tech and soft skills from raw text."""
        lower = text.lower()
        found = []
        for skill in TECH_SKILLS:
            if re.search(r'\b' + re.escape(skill) + r'\b', lower):
                found.append(skill)
        return sorted(set(found))

    def get_keywords(self, text: str, top_n: int = 20) -> List[str]:
        """Return the most important keywords by TF-IDF weight."""
        from sklearn.feature_extraction.text import TfidfVectorizer
        processed = self.preprocess(text)
        vec = TfidfVectorizer(max_features=top_n)
        try:
            tfidf = vec.fit_transform([processed])
            return vec.get_feature_names_out().tolist()
        except Exception:
            return []

    # ── Private Helpers ───────────────────────────────────────────────────────

    def _clean(self, text: str) -> str:
        """Remove noise while preserving alphanumeric and basic punctuation."""
        text = text.lower()
        # Remove email addresses
        text = re.sub(r'\S+@\S+', ' ', text)
        # Remove URLs
        text = re.sub(r'https?://\S+', ' ', text)
        # Remove phone numbers
        text = re.sub(r'[\+\(]?[1-9][0-9\-\(\)\s]{7,}[0-9]', ' ', text)
        # Keep alphanumeric and spaces
        text = re.sub(r'[^a-z0-9\s\+\#\/]', ' ', text)
        # Collapse whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _tokenize(self, text: str) -> List[str]:
        """Word-level tokenisation."""
        try:
            return word_tokenize(text)
        except Exception:
            return text.split()

    def _remove_stopwords(self, tokens: List[str]) -> List[str]:
        """Filter out stopwords and single-character tokens."""
        return [t for t in tokens if t not in self.stop_words and len(t) > 1]
