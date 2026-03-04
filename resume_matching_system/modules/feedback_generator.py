"""
Feedback Generator Module
Generates skill gap analysis, improvement suggestions, and keyword highlighting.
"""

import re
import logging
from typing import List, Tuple, Dict, Any

logger = logging.getLogger(__name__)

# ─── Improvement Suggestions by Score Range ──────────────────────────────────

SCORE_ADVICE = {
    'excellent': [
        "Your profile is an excellent match for this role!",
        "Highlight your most impactful projects prominently at the top.",
        "Quantify achievements with metrics (e.g., 'Improved performance by 30%').",
        "Consider adding a concise professional summary tailored to this role."
    ],
    'good': [
        "Your profile is a strong candidate for this role.",
        "Bridge skill gaps by adding relevant coursework or certifications.",
        "Tailor your resume summary to mirror the job description keywords.",
        "Include more measurable outcomes in your experience bullets."
    ],
    'fair': [
        "Your profile partially matches this role — there is room to improve.",
        "Focus on acquiring the missing technical skills listed below.",
        "Add relevant personal or open-source projects to demonstrate skills.",
        "Use the exact keywords from the job description in your resume.",
        "Consider adding a skills section that directly mirrors JD requirements."
    ],
    'weak': [
        "This role requires skills that are not strongly reflected in your resume.",
        "Pursue online courses or certifications to fill skill gaps.",
        "Rebuild your resume structure: place skills and summary at the top.",
        "Ensure your resume is ATS-friendly by using standard section headings.",
        "Apply for junior or associated roles while upskilling."
    ]
}


class FeedbackGenerator:
    """Generates personalised resume feedback and skill gap analysis."""

    def get_skill_gap(
        self,
        resume_skills: List[str],
        job_skills: List[str]
    ) -> Tuple[List[str], List[str]]:
        """
        Compare resume skills vs job-required skills.
        Returns (matched_skills, missing_skills).
        """
        resume_set = {s.lower().strip() for s in resume_skills}
        job_set = {s.lower().strip() for s in job_skills}

        matched = sorted(resume_set & job_set)
        missing = sorted(job_set - resume_set)
        return matched, missing

    def generate_feedback(
        self,
        score: float,           # 0–1 range
        matched_skills: List[str],
        missing_skills: List[str],
        resume_text: str
    ) -> Dict[str, Any]:
        """
        Build a structured feedback object.
        """
        score_pct = score * 100

        # Determine tier
        if score_pct >= 80:
            tier = 'excellent'
        elif score_pct >= 60:
            tier = 'good'
        elif score_pct >= 40:
            tier = 'fair'
        else:
            tier = 'weak'

        advice = SCORE_ADVICE[tier]

        # Resume length check
        word_count = len(resume_text.split())
        length_feedback = self._length_feedback(word_count)

        # Section completeness check
        sections_found, sections_missing = self._check_sections(resume_text)

        # Summary line
        summary = self._build_summary(score_pct, matched_skills, missing_skills)

        return {
            'summary': summary,
            'score_tier': tier,
            'advice': advice,
            'length_feedback': length_feedback,
            'word_count': word_count,
            'sections_found': sections_found,
            'sections_missing': sections_missing,
            'matched_count': len(matched_skills),
            'missing_count': len(missing_skills)
        }

    def highlight_keywords(self, text: str, keywords: List[str]) -> str:
        """
        Wrap matched keywords in <mark> tags for HTML display.
        Only highlights the first 500 characters to keep UI clean.
        """
        snippet = text[:1500]
        for kw in keywords:
            pattern = re.compile(r'\b' + re.escape(kw) + r'\b', re.IGNORECASE)
            snippet = pattern.sub(
                lambda m: f'<mark class="kw-highlight">{m.group()}</mark>',
                snippet
            )
        return snippet + ('...' if len(text) > 1500 else '')

    # ── Private Helpers ───────────────────────────────────────────────────────

    def _build_summary(self, score_pct, matched, missing):
        if score_pct >= 80:
            return f"Outstanding match ({score_pct:.1f}%). You have {len(matched)} of the required skills."
        elif score_pct >= 60:
            return f"Good match ({score_pct:.1f}%). {len(missing)} skill(s) could strengthen your profile."
        elif score_pct >= 40:
            return f"Moderate match ({score_pct:.1f}%). Addressing {len(missing)} missing skills will help."
        else:
            return f"Low match ({score_pct:.1f}%). Significant upskilling or resume tailoring is recommended."

    def _length_feedback(self, word_count: int) -> str:
        if word_count < 200:
            return "Resume appears too short. Expand your experience and skills sections."
        elif word_count > 1000:
            return "Resume may be too long. Aim for concise, impactful descriptions (ideally 400–700 words)."
        else:
            return "Resume length is appropriate."

    def _check_sections(self, text: str) -> Tuple[List[str], List[str]]:
        """Check for presence of key resume sections."""
        standard_sections = {
            'Summary': r'\b(summary|objective|profile|about)\b',
            'Experience': r'\b(experience|work history|employment)\b',
            'Education': r'\b(education|academic|degree|university|college)\b',
            'Skills': r'\b(skills|expertise|competencies|technologies)\b',
            'Projects': r'\b(projects|portfolio|work samples)\b',
            'Certifications': r'\b(certif|certification|course|training)\b',
        }
        lower = text.lower()
        found = []
        missing = []
        for section, pattern in standard_sections.items():
            if re.search(pattern, lower):
                found.append(section)
            else:
                missing.append(section)
        return found, missing
