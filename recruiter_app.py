from flask import Blueprint, render_template, request, jsonify, session
import os
import PyPDF2
import docx
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re
import numpy as np
from werkzeug.utils import secure_filename
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module='spacy')

recruiter_bp = Blueprint('recruiter', __name__)

# Configuration
UPLOAD_FOLDER = 'uploads/recruiter'
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

# Load spaCy model
try:
    nlp = spacy.load('en_core_web_sm')
    print("✅ spaCy model loaded for recruiter module")
except OSError:
    print("❌ spaCy model not found. Please install: python -m spacy download en_core_web_sm")
    nlp = None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_path):
    """Extract text from PDF file"""
    try:
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return ""

def extract_text_from_docx(file_path):
    """Extract text from DOCX file"""
    try:
        doc = docx.Document(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text
    except Exception as e:
        print(f"Error reading DOCX: {e}")
        return ""

def preprocess_text(text):
    """Clean and preprocess text"""
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^\w\s.,!?;:]', '', text)
    return text.strip()

def extract_skills(text):
    """Extract skills from text using spaCy"""
    if not nlp:
        return []
    
    doc = nlp(text)
    skills = []
    
    # Simple skill extraction
    for chunk in doc.noun_chunks:
        if len(chunk.text.split()) <= 3:
            skills.append(chunk.text.lower())
    
    # Common technical skills
    tech_skills = ['python', 'java', 'javascript', 'sql', 'html', 'css', 'react', 'node', 'aws', 
                   'docker', 'kubernetes', 'machine learning', 'data analysis', 'project management']
    
    for skill in tech_skills:
        if skill in text.lower():
            skills.append(skill)
    
    return list(set(skills))

def calculate_match_score(job_description, resume_text):
    """Calculate match score between job description and resume"""
    job_desc_clean = preprocess_text(job_description)
    resume_clean = preprocess_text(resume_text)
    
    # TF-IDF Vectorization
    vectorizer = TfidfVectorizer(stop_words='english')
    try:
        tfidf_matrix = vectorizer.fit_transform([job_desc_clean, resume_clean])
        cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        match_score = round(cosine_sim * 100, 2)
    except:
        match_score = 0
    
    # Extract skills for analysis
    job_skills = extract_skills(job_desc_clean)
    resume_skills = extract_skills(resume_clean)
    
    # Calculate skill match
    if job_skills:
        skill_match = len(set(job_skills) & set(resume_skills)) / len(job_skills) * 100
    else:
        skill_match = 0
    
    # Combine scores (weighted average)
    final_score = (match_score * 0.7) + (skill_match * 0.3)
    
    return min(100, final_score), job_skills, resume_skills

def generate_recruiter_suggestions(job_description, resume_text, job_skills, resume_skills, match_score):
    """Generate suggestions from recruiter perspective"""
    suggestions = []
    
    missing_skills = set(job_skills) - set(resume_skills)
    if missing_skills:
        suggestions.append(f"Missing key skills: {', '.join(list(missing_skills)[:3])}")
    
    # Experience level assessment
    exp_keywords = ['years', 'experience', 'senior', 'lead', 'managed', 'directed']
    exp_count = sum(1 for keyword in exp_keywords if keyword in resume_text.lower())
    
    if exp_count < 3 and 'senior' in job_description.lower():
        suggestions.append("Candidate may lack senior-level experience")
    elif exp_count > 5 and 'junior' in job_description.lower():
        suggestions.append("Candidate may be overqualified for this position")
    
    # Match score based suggestions
    if match_score < 40:
        suggestions.append("Low match - consider for different roles")
    elif match_score < 60:
        suggestions.append("Moderate match - screen for cultural fit")
    elif match_score < 80:
        suggestions.append("Good match - schedule technical interview")
    else:
        suggestions.append("Excellent match - prioritize for hiring process")
    
    # Resume quality checks
    if len(resume_text) < 300:
        suggestions.append("Resume appears too brief - request more details")
    elif len(resume_text) > 2000:
        suggestions.append("Resume is lengthy - may need better focus")
    
    return suggestions[:5]

def get_match_description(score):
    """Get descriptive text for match score"""
    if score >= 90:
        return "Exceptional match - perfect candidate"
    elif score >= 80:
        return "Excellent match with strong alignment"
    elif score >= 70:
        return "Strong match - highly recommended"
    elif score >= 60:
        return "Good match - worth interviewing"
    elif score >= 50:
        return "Moderate match - consider screening"
    elif score >= 40:
        return "Basic match - review carefully"
    else:
        return "Poor match - unlikely to succeed"

def get_candidate_status(score):
    """Get candidate status for recruiters"""
    if score >= 80:
        return "Top Candidate"
    elif score >= 60:
        return "Recommended"
    elif score >= 40:
        return "Consider"
    else:
        return "Not Suitable"

@recruiter_bp.route('/dashboard')
def recruiter_dashboard():
    return render_template('recruiter_dashboard.html')

@recruiter_bp.route('/analyze', methods=['POST'])
def analyze_resumes():
    """Analyze multiple resumes for recruiters"""
    try:
        job_description = request.form.get('job_description', '')
        
        if 'resumes' not in request.files:
            return jsonify({'error': 'No files uploaded'}), 400
        
        files = request.files.getlist('resumes')
        if not files or files[0].filename == '':
            return jsonify({'error': 'No files selected'}), 400
        
        results = []
        
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file_path = os.path.join(UPLOAD_FOLDER, filename)
                file.save(file_path)
                
                # Extract text based on file type
                if filename.lower().endswith('.pdf'):
                    resume_text = extract_text_from_pdf(file_path)
                else:
                    resume_text = extract_text_from_docx(file_path)
                
                # Clean up temporary file
                os.remove(file_path)
                
                if not resume_text.strip():
                    continue
                
                # Calculate match score and get skills
                match_score, job_skills, resume_skills = calculate_match_score(job_description, resume_text)
                
                # Generate suggestions
                suggestions = generate_recruiter_suggestions(job_description, resume_text, job_skills, resume_skills, match_score)
                
                # Prepare result
                result = {
                    'name': filename.rsplit('.', 1)[0],
                    'score': round(match_score),
                    'matchDetails': get_match_description(match_score),
                    'strengths': list(resume_skills)[:6],
                    'suggestions': suggestions,
                    'status': get_candidate_status(match_score),
                    'experience': len(resume_text) > 500  # Simple experience indicator
                }
                
                results.append(result)
        
        # Sort results by score (highest first)
        results.sort(key=lambda x: x['score'], reverse=True)
        
        # Calculate statistics
        stats = {
            'total_candidates': len(results),
            'average_score': round(sum(r['score'] for r in results) / len(results)) if results else 0,
            'top_candidates': len([r for r in results if r['score'] >= 80]),
            'qualified_candidates': len([r for r in results if r['score'] >= 60])
        }
        
        return jsonify({
            'results': results,
            'stats': stats,
            'job_title': extract_job_title(job_description)
        })
    
    except Exception as e:
        print(f"Error in recruiter analysis: {e}")
        return jsonify({'error': 'An error occurred during analysis'}), 500

def extract_job_title(job_description):
    """Extract potential job title from job description"""
    titles = ['developer', 'engineer', 'manager', 'analyst', 'designer', 'specialist', 'consultant']
    for title in titles:
        if title in job_description.lower():
            return title.capitalize()
    return "Position"