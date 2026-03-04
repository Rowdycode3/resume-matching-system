"""
Database Models for Resume Matching System
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Resume(db.Model):
    """Stores uploaded resume data."""
    __tablename__ = 'resumes'

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    candidate_name = db.Column(db.String(255), default='Unknown Candidate')
    raw_text = db.Column(db.Text, nullable=False)
    processed_text = db.Column(db.Text, nullable=False)
    extracted_skills = db.Column(db.Text, default='[]')  # JSON list
    file_path = db.Column(db.String(512), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    match_results = db.relationship('MatchResult', backref='resume', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Resume {self.candidate_name}>'


class JobDescription(db.Model):
    """Stores job description data."""
    __tablename__ = 'job_descriptions'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    company = db.Column(db.String(255), default='')
    raw_text = db.Column(db.Text, nullable=False)
    processed_text = db.Column(db.Text, nullable=False)
    required_skills = db.Column(db.Text, default='[]')  # JSON list
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    match_results = db.relationship('MatchResult', backref='job_description', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<JobDescription {self.title}>'


class MatchResult(db.Model):
    """Stores matching results between a resume and a job description."""
    __tablename__ = 'match_results'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id'), nullable=False)
    job_description_id = db.Column(db.Integer, db.ForeignKey('job_descriptions.id'), nullable=False)
    similarity_score = db.Column(db.Float, nullable=False)  # 0–100
    rank = db.Column(db.Integer, nullable=False)
    matched_keywords = db.Column(db.Text, default='[]')   # JSON list
    missing_keywords = db.Column(db.Text, default='[]')   # JSON list
    feedback = db.Column(db.Text, default='{}')            # JSON object
    highlighted_text = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<MatchResult resume={self.resume_id} job={self.job_description_id} score={self.similarity_score}>'
