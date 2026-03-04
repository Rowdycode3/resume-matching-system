"""
Resume-Job Matching Engine
Uses TF-IDF + Cosine Similarity to score and rank resumes.
"""

import logging
from typing import List, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


class ResumeMatchingEngine:
    """
    Algorithm explanation
    ─────────────────────
    1.  All preprocessed texts (job description + all resumes) are fed into a
        TF-IDF Vectorizer.
        - TF  (Term Frequency)  = how often a term appears in a document.
        - IDF (Inverse Document Frequency) = penalises terms that appear in
          many documents (they carry less discriminative power).
        Together they produce a dense numerical feature vector per document.

    2.  Cosine Similarity measures the angle between two TF-IDF vectors:
            similarity = (A · B) / (||A|| × ||B||)
        A result of 1.0 means identical, 0.0 means completely different.

    3.  Resumes are ranked by their cosine similarity score (descending).
    """

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),   # unigrams + bigrams
            max_features=8000,
            sublinear_tf=True,    # apply log(1+tf) scaling
            min_df=1
        )

    def calculate_similarity(
        self,
        job_text: str,
        resume_texts: List[str]
    ) -> List[float]:
        """
        Calculate cosine similarity scores for all resumes against the JD.

        Returns a list of floats in [0, 1] in the same order as resume_texts.
        """
        if not job_text.strip():
            return [0.0] * len(resume_texts)

        corpus = [job_text] + resume_texts

        try:
            tfidf_matrix = self.vectorizer.fit_transform(corpus)
            # Row 0 = job description; rows 1..n = resumes
            job_vector = tfidf_matrix[0]
            resume_vectors = tfidf_matrix[1:]
            scores = cosine_similarity(job_vector, resume_vectors).flatten()
            return scores.tolist()
        except Exception as e:
            logger.error(f'TF-IDF / cosine similarity error: {e}')
            return [0.0] * len(resume_texts)

    def get_top_features(self, text: str, top_n: int = 15) -> List[Tuple[str, float]]:
        """Return the most important TF-IDF terms for a given text."""
        try:
            vec = TfidfVectorizer(max_features=top_n, sublinear_tf=True)
            matrix = vec.fit_transform([text])
            names = vec.get_feature_names_out()
            scores = matrix.toarray()[0]
            pairs = sorted(zip(names, scores), key=lambda x: x[1], reverse=True)
            return pairs[:top_n]
        except Exception as e:
            logger.error(f'Feature extraction error: {e}')
            return []

    def score_label(self, score: float) -> str:
        """Convert a 0-100 score to a human-friendly label."""
        if score >= 80:
            return 'Excellent Match'
        elif score >= 60:
            return 'Good Match'
        elif score >= 40:
            return 'Fair Match'
        elif score >= 20:
            return 'Weak Match'
        else:
            return 'Poor Match'
