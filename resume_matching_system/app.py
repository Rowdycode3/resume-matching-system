"""
AI-Based Resume and Job Description Matching System
Main Flask Application Entry Point
"""

import os
import json
import logging
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, send_from_directory
from werkzeug.utils import secure_filename
from datetime import datetime

from database import db, Resume, JobDescription, MatchResult
from modules.text_extractor import extract_text_from_file
from modules.nlp_processor import NLPProcessor
from modules.matching_engine import ResumeMatchingEngine
from modules.feedback_generator import FeedbackGenerator

# ─── App Configuration ────────────────────────────────────────────────────────

app = Flask(__name__)
app.config['SECRET_KEY'] = 'resume-matching-secret-key-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///resume_matching.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max file size
app.config['ALLOWED_EXTENSIONS'] = {'pdf', 'docx', 'txt'}

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize database
db.init_app(app)

# ─── Jinja2 custom filters ────────────────────────────────────────────────────

@app.template_filter('from_json')
def from_json_filter(value):
    """Convert a JSON string to a Python object inside Jinja2 templates."""
    if not value:
        return []
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return []

# Global instances
nlp_processor = NLPProcessor()
matching_engine = ResumeMatchingEngine()
feedback_generator = FeedbackGenerator()

# ─── Helpers ─────────────────────────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def ensure_upload_folder():
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'resumes'), exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'job_descriptions'), exist_ok=True)


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """Landing / Dashboard page."""
    stats = {
        'total_resumes': Resume.query.count(),
        'total_jobs': JobDescription.query.count(),
        'total_matches': MatchResult.query.count(),
        'avg_score': 0
    }
    results = MatchResult.query.order_by(MatchResult.similarity_score.desc()).limit(5).all()
    if results:
        scores = [r.similarity_score for r in results]
        stats['avg_score'] = round(sum(scores) / len(scores), 1)
    return render_template('index.html', stats=stats, recent_results=results)


@app.route('/upload')
def upload_page():
    """Resume & JD upload page."""
    return render_template('upload.html')


@app.route('/results')
def results_page():
    """Results dashboard page."""
    job_id = request.args.get('job_id', type=int)
    jobs = JobDescription.query.order_by(JobDescription.created_at.desc()).all()

    if job_id:
        current_job = JobDescription.query.get_or_404(job_id)
        results = (MatchResult.query
                   .filter_by(job_description_id=job_id)
                   .order_by(MatchResult.rank.asc())
                   .all())
    else:
        current_job = jobs[0] if jobs else None
        results = []
        if current_job:
            results = (MatchResult.query
                       .filter_by(job_description_id=current_job.id)
                       .order_by(MatchResult.rank.asc())
                       .all())

    return render_template('results.html', jobs=jobs, current_job=current_job, results=results)


@app.route('/candidate/<int:result_id>')
def candidate_detail(result_id):
    """Detailed candidate profile page."""
    result = MatchResult.query.get_or_404(result_id)
    resume = Resume.query.get(result.resume_id)
    job = JobDescription.query.get(result.job_description_id)

    feedback_data = json.loads(result.feedback) if result.feedback else {}
    matched_keywords = json.loads(result.matched_keywords) if result.matched_keywords else []
    missing_keywords = json.loads(result.missing_keywords) if result.missing_keywords else []

    return render_template('candidate_detail.html',
                           result=result,
                           resume=resume,
                           job=job,
                           feedback=feedback_data,
                           matched_keywords=matched_keywords,
                           missing_keywords=missing_keywords)


@app.route('/jobs')
def jobs_page():
    """Job descriptions management page."""
    jobs = JobDescription.query.order_by(JobDescription.created_at.desc()).all()
    return render_template('jobs.html', jobs=jobs)


@app.route('/resumes')
def resumes_page():
    """Resume management / library page."""
    resumes = Resume.query.order_by(Resume.created_at.desc()).all()
    return render_template('resumes.html', resumes=resumes)


# ─── API Endpoints ────────────────────────────────────────────────────────────

@app.route('/api/upload/resumes', methods=['POST'])
def upload_resumes():
    """Upload multiple resume files."""
    ensure_upload_folder()

    if 'resumes' not in request.files:
        return jsonify({'error': 'No resume files provided'}), 400

    files = request.files.getlist('resumes')
    if not files or all(f.filename == '' for f in files):
        return jsonify({'error': 'No files selected'}), 400

    uploaded = []
    errors = []

    for file in files:
        if file.filename == '':
            continue
        if not allowed_file(file.filename):
            errors.append(f'{file.filename}: Unsupported file type (use PDF, DOCX, or TXT)')
            continue

        try:
            filename = secure_filename(file.filename)
            # Avoid duplicate filenames
            base, ext = os.path.splitext(filename)
            counter = 1
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', filename)
            while os.path.exists(save_path):
                filename = f"{base}_{counter}{ext}"
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', filename)
                counter += 1

            file.save(save_path)

            # Extract text
            raw_text = extract_text_from_file(save_path)
            if not raw_text.strip():
                errors.append(f'{file.filename}: Could not extract text from file')
                os.remove(save_path)
                continue

            # NLP processing
            processed_text = nlp_processor.preprocess(raw_text)
            candidate_name = nlp_processor.extract_candidate_name(raw_text)
            skills = nlp_processor.extract_skills(raw_text)

            # Store in database
            resume = Resume(
                filename=filename,
                original_filename=file.filename,
                candidate_name=candidate_name,
                raw_text=raw_text,
                processed_text=processed_text,
                extracted_skills=json.dumps(skills),
                file_path=save_path
            )
            db.session.add(resume)
            db.session.flush()

            uploaded.append({
                'id': resume.id,
                'filename': file.filename,
                'candidate_name': candidate_name,
                'skills': skills[:10]
            })

        except Exception as e:
            logger.error(f'Error processing {file.filename}: {e}')
            errors.append(f'{file.filename}: Processing failed — {str(e)}')

    db.session.commit()

    return jsonify({
        'success': True,
        'uploaded': uploaded,
        'errors': errors,
        'message': f'Successfully uploaded {len(uploaded)} resume(s)'
    })


@app.route('/api/upload/job', methods=['POST'])
def upload_job():
    """Upload a job description (file or plain text)."""
    ensure_upload_folder()

    job_title = request.form.get('job_title', 'Untitled Position')
    company = request.form.get('company', '')
    job_text = request.form.get('job_text', '').strip()

    # File upload path
    if 'job_file' in request.files and request.files['job_file'].filename:
        file = request.files['job_file']
        if not allowed_file(file.filename):
            return jsonify({'error': 'Unsupported file type for job description'}), 400

        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], 'job_descriptions', filename)
        file.save(save_path)
        job_text = extract_text_from_file(save_path)

    if not job_text:
        return jsonify({'error': 'Job description text is required'}), 400

    try:
        processed_text = nlp_processor.preprocess(job_text)
        required_skills = nlp_processor.extract_skills(job_text)

        job = JobDescription(
            title=job_title,
            company=company,
            raw_text=job_text,
            processed_text=processed_text,
            required_skills=json.dumps(required_skills)
        )
        db.session.add(job)
        db.session.commit()

        return jsonify({
            'success': True,
            'job_id': job.id,
            'job_title': job_title,
            'required_skills': required_skills[:15],
            'message': 'Job description uploaded successfully'
        })
    except Exception as e:
        logger.error(f'Error processing job description: {e}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/match', methods=['POST'])
def run_matching():
    """Run the matching engine for a given job description against all resumes."""
    data = request.get_json()
    job_id = data.get('job_id')
    resume_ids = data.get('resume_ids', [])  # empty = all resumes

    if not job_id:
        return jsonify({'error': 'job_id is required'}), 400

    job = JobDescription.query.get(job_id)
    if not job:
        return jsonify({'error': 'Job description not found'}), 404

    if resume_ids:
        resumes = Resume.query.filter(Resume.id.in_(resume_ids)).all()
    else:
        resumes = Resume.query.all()

    if not resumes:
        return jsonify({'error': 'No resumes found to match'}), 400

    try:
        # Clear old results for this job
        MatchResult.query.filter_by(job_description_id=job_id).delete()
        db.session.commit()

        # Run matching
        scores = matching_engine.calculate_similarity(
            job.processed_text,
            [r.processed_text for r in resumes]
        )

        # Build ranked results
        ranked = sorted(zip(resumes, scores), key=lambda x: x[1], reverse=True)

        results = []
        for rank, (resume, score) in enumerate(ranked, start=1):
            resume_skills = json.loads(resume.extracted_skills) if resume.extracted_skills else []
            job_skills = json.loads(job.required_skills) if job.required_skills else []

            matched_kw, missing_kw = feedback_generator.get_skill_gap(resume_skills, job_skills)
            feedback = feedback_generator.generate_feedback(score, matched_kw, missing_kw, resume.raw_text)
            highlighted = feedback_generator.highlight_keywords(resume.raw_text, job_skills)

            match_result = MatchResult(
                resume_id=resume.id,
                job_description_id=job_id,
                similarity_score=round(score * 100, 2),
                rank=rank,
                matched_keywords=json.dumps(matched_kw),
                missing_keywords=json.dumps(missing_kw),
                feedback=json.dumps(feedback),
                highlighted_text=highlighted
            )
            db.session.add(match_result)
            db.session.flush()

            results.append({
                'rank': rank,
                'result_id': match_result.id,
                'candidate_name': resume.candidate_name,
                'filename': resume.original_filename,
                'score': round(score * 100, 2),
                'matched_keywords': matched_kw[:8],
                'missing_keywords': missing_kw[:8],
                'feedback_summary': feedback.get('summary', '')
            })

        db.session.commit()

        return jsonify({
            'success': True,
            'job_title': job.title,
            'total_resumes': len(resumes),
            'results': results
        })

    except Exception as e:
        logger.error(f'Matching error: {e}')
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/api/resumes', methods=['GET'])
def get_resumes():
    """Get all uploaded resumes."""
    resumes = Resume.query.order_by(Resume.created_at.desc()).all()
    return jsonify([{
        'id': r.id,
        'candidate_name': r.candidate_name,
        'filename': r.original_filename,
        'skills': json.loads(r.extracted_skills) if r.extracted_skills else [],
        'created_at': r.created_at.isoformat()
    } for r in resumes])


@app.route('/api/resumes/<int:resume_id>', methods=['DELETE'])
def delete_resume(resume_id):
    """Delete a resume."""
    resume = Resume.query.get_or_404(resume_id)
    try:
        if os.path.exists(resume.file_path):
            os.remove(resume.file_path)
        MatchResult.query.filter_by(resume_id=resume_id).delete()
        db.session.delete(resume)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Resume deleted'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/jobs/<int:job_id>', methods=['DELETE'])
def delete_job(job_id):
    """Delete a job description."""
    job = JobDescription.query.get_or_404(job_id)
    try:
        MatchResult.query.filter_by(job_description_id=job_id).delete()
        db.session.delete(job)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Job description deleted'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats')
def get_stats():
    """Get overall system statistics."""
    return jsonify({
        'total_resumes': Resume.query.count(),
        'total_jobs': JobDescription.query.count(),
        'total_matches': MatchResult.query.count()
    })


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# ─── Application Bootstrap ────────────────────────────────────────────────────

@app.before_request
def create_tables():
    """Ensure DB tables exist on first request."""
    db.create_all()


if __name__ == '__main__':
    ensure_upload_folder()
    with app.app_context():
        db.create_all()
        logger.info('Database tables created.')
    app.run(debug=True, port=5000)
