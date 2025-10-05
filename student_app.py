from flask import Blueprint, render_template, request, jsonify, session
import os
import PyPDF2
import docx
import re
from werkzeug.utils import secure_filename

student_bp = Blueprint('student', __name__)

UPLOAD_FOLDER = 'uploads/student'
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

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

@student_bp.route('/dashboard')
def student_dashboard():
    return render_template('student_dashboard.html')

@student_bp.route('/analyze', methods=['POST'])
def analyze_student_resume():
    """Analyze single resume for students with career guidance"""
    try:
        career_field = request.form.get('career_field', 'software_development')
        experience_level = request.form.get('experience_level', 'entry')
        target_role = request.form.get('target_role', '')
        
        if 'resume' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['resume']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            
            # Extract text
            if filename.lower().endswith('.pdf'):
                resume_text = extract_text_from_pdf(file_path)
            else:
                resume_text = extract_text_from_docx(file_path)
            
            # Clean up temporary file
            os.remove(file_path)
            
            if not resume_text.strip():
                return jsonify({'error': 'Could not extract text from resume'}), 400
            
            # Analyze resume for students
            analysis = analyze_student_resume_content(resume_text, career_field, experience_level, target_role)
            
            return jsonify({'analysis': analysis})
    
    except Exception as e:
        print(f"Error in student analysis: {e}")
        return jsonify({'error': 'An error occurred during analysis'}), 500

def analyze_student_resume_content(resume_text, career_field, experience_level, target_role):
    """Comprehensive analysis for student resumes"""
    analysis = {
        'overall_score': 0,
        'section_scores': {},
        'improvement_suggestions': [],
        'career_advice': [],
        'ats_compatibility': {},
        'skill_gaps': [],
        'strengths': [],
        'resume_stats': {}
    }
    
    # Calculate section scores
    analysis['section_scores'] = {
        'contact_info': check_contact_info(resume_text),
        'education': check_education_section(resume_text),
        'skills': check_skills_section(resume_text),
        'experience': check_experience_section(resume_text, experience_level),
        'achievements': check_achievements(resume_text),
        'summary': check_summary_section(resume_text)
    }
    
    # Overall score (weighted average)
    weights = {'contact_info': 0.1, 'education': 0.2, 'skills': 0.25, 
               'experience': 0.25, 'achievements': 0.15, 'summary': 0.05}
    analysis['overall_score'] = round(sum(
        analysis['section_scores'][section] * weights[section] 
        for section in analysis['section_scores']
    ))
    
    # Generate suggestions and analysis
    analysis['improvement_suggestions'] = generate_student_suggestions(analysis['section_scores'], career_field)
    analysis['career_advice'] = generate_career_advice(career_field, experience_level, target_role)
    analysis['skill_gaps'] = identify_skill_gaps(resume_text, career_field)
    analysis['strengths'] = identify_strengths(resume_text, career_field)
    analysis['ats_compatibility'] = check_ats_compatibility(resume_text)
    analysis['resume_stats'] = calculate_resume_stats(resume_text)
    
    return analysis

def check_contact_info(text):
    """Check for complete contact information"""
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    
    score = 0
    if re.search(email_pattern, text):
        score += 40
    if re.search(phone_pattern, text):
        score += 30
    if any(platform in text.lower() for platform in ['linkedin', 'github', 'portfolio']):
        score += 30
    
    return min(score, 100)

def check_education_section(text):
    """Check education section completeness"""
    education_keywords = ['education', 'university', 'college', 'degree', 'bachelor', 'master', 'phd', 'diploma', 'gpa']
    found_keywords = sum(1 for keyword in education_keywords if keyword in text.lower())
    return min(found_keywords * 15, 100)

def check_skills_section(text):
    """Check skills section"""
    skills_keywords = ['skills', 'technical', 'programming', 'languages', 'tools', 'technologies', 'frameworks']
    found_keywords = sum(1 for keyword in skills_keywords if keyword in text.lower())
    
    # Count technical skills mentioned
    tech_skills = ['python', 'java', 'javascript', 'sql', 'html', 'css', 'react', 'node', 'aws']
    tech_count = sum(1 for skill in tech_skills if skill in text.lower())
    
    return min((found_keywords * 10) + (tech_count * 5), 100)

def check_experience_section(text, experience_level):
    """Check experience section"""
    exp_keywords = ['experience', 'work', 'employment', 'internship', 'projects', 'volunteer']
    found_keywords = sum(1 for keyword in exp_keywords if keyword in text.lower())
    
    base_score = min(found_keywords * 15, 100)
    
    # Adjust based on experience level
    if experience_level == 'entry' and 'internship' in text.lower():
        base_score += 20
    elif experience_level == 'mid' and any(word in text.lower() for word in ['managed', 'led', 'directed']):
        base_score += 20
    elif experience_level == 'senior' and any(word in text.lower() for word in ['strategy', 'leadership', 'oversaw']):
        base_score += 20
    
    return min(base_score, 100)

def check_achievements(text):
    """Check for achievements and accomplishments"""
    achievement_indicators = ['achieved', 'improved', 'increased', 'reduced', 'led', 'managed', 'created', 'developed', 'implemented']
    quantifiable_indicators = ['%', '$', 'years', 'months', 'users', 'revenue', 'efficiency']
    
    achievement_count = sum(1 for indicator in achievement_indicators if indicator in text.lower())
    quantifiable_count = sum(1 for indicator in quantifiable_indicators if indicator in text.lower())
    
    return min((achievement_count * 10) + (quantifiable_count * 5), 100)

def check_summary_section(text):
    """Check for professional summary"""
    summary_keywords = ['summary', 'objective', 'profile', 'about']
    has_summary = any(keyword in text.lower() for keyword in summary_keywords)
    return 80 if has_summary else 40

def generate_student_suggestions(section_scores, career_field):
    """Generate personalized suggestions for students"""
    suggestions = []
    
    if section_scores['contact_info'] < 80:
        suggestions.append("Add professional email, phone, and LinkedIn profile")
    
    if section_scores['education'] < 70:
        suggestions.append("Highlight relevant coursework, projects, and academic achievements")
    
    if section_scores['skills'] < 70:
        suggestions.append(f"Add more {career_field.replace('_', ' ')} specific technical skills")
    
    if section_scores['experience'] < 60:
        suggestions.append("Include relevant projects, internships, or volunteer experience with detailed descriptions")
    
    if section_scores['achievements'] < 50:
        suggestions.append("Add quantifiable achievements using numbers and metrics")
    
    if section_scores['summary'] < 60:
        suggestions.append("Add a professional summary highlighting your key qualifications")
    
    # General suggestions
    suggestions.append("Use action verbs to start each bullet point")
    suggestions.append("Keep resume length to 1 page for entry-level, 2 pages for experienced")
    suggestions.append("Use consistent formatting and professional fonts")
    suggestions.append("Tailor your resume for each specific job application")
    
    return suggestions[:8]

def generate_career_advice(career_field, experience_level, target_role):
    """Generate career-specific advice"""
    advice = []
    
    career_names = {
        'software_development': 'Software Development',
        'data_science': 'Data Science',
        'business_analyst': 'Business Analysis',
        'marketing': 'Digital Marketing',
        'finance': 'Finance',
        'design': 'UI/UX Design'
    }
    
    field_name = career_names.get(career_field, career_field.replace('_', ' ').title())
    
    if experience_level == 'entry':
        advice.append(f"Build {field_name} projects for your portfolio")
        advice.append("Look for internships and entry-level positions")
        advice.append("Network with professionals on LinkedIn")
        advice.append("Consider relevant certifications or online courses")
    elif experience_level == 'mid':
        advice.append(f"Highlight your {field_name} accomplishments with metrics")
        advice.append("Show career progression and increased responsibilities")
        advice.append("Consider leadership or mentorship opportunities")
        advice.append("Update your skills with latest industry trends")
    else:
        advice.append("Emphasize strategic impact and business outcomes")
        advice.append("Showcase team leadership and mentorship experience")
        advice.append("Highlight industry recognition and thought leadership")
        advice.append("Consider executive education or advanced certifications")
    
    if target_role:
        advice.append(f"Research specific requirements for {target_role} roles")
        advice.append(f"Network with professionals currently in {target_role} positions")
    
    return advice

def identify_skill_gaps(resume_text, career_field):
    """Identify missing skills for the target career field"""
    # Define required skills for different career fields
    career_skills = {
        'software_development': ['python', 'java', 'javascript', 'git', 'sql', 'debugging', 'agile', 'testing'],
        'data_science': ['python', 'r', 'sql', 'machine learning', 'statistics', 'data visualization', 'pandas'],
        'business_analyst': ['sql', 'excel', 'requirements', 'documentation', 'stakeholder', 'analytics'],
        'marketing': ['seo', 'social media', 'content', 'analytics', 'campaign', 'brand', 'digital'],
        'finance': ['excel', 'financial modeling', 'analysis', 'reporting', 'accounting', 'compliance'],
        'design': ['figma', 'adobe', 'ui/ux', 'wireframing', 'prototyping', 'user research']
    }
    
    required_skills = career_skills.get(career_field, [])
    missing_skills = [skill for skill in required_skills if skill not in resume_text.lower()]
    
    return missing_skills[:6]

def identify_strengths(resume_text, career_field):
    """Identify existing strengths in the resume"""
    strengths = []
    
    # Check for common strengths
    if len(resume_text) > 800:
        strengths.append("Detailed experience descriptions")
    
    if any(word in resume_text.lower() for word in ['led', 'managed', 'directed']):
        strengths.append("Leadership experience")
    
    if any(word in resume_text.lower() for word in ['python', 'java', 'javascript', 'sql']):
        strengths.append("Technical programming skills")
    
    if any(word in resume_text.lower() for word in ['project', 'initiative', 'campaign']):
        strengths.append("Project experience")
    
    if any(word in resume_text.lower() for word in ['improved', 'increased', 'reduced', 'saved']):
        strengths.append("Quantifiable achievements")
    
    return strengths[:5]

def check_ats_compatibility(resume_text):
    """Check ATS (Applicant Tracking System) compatibility"""
    compatibility = {
        'format_score': 85,
        'keyword_optimization': 70,
        'section_structure': 80,
        'readability': 75
    }
    
    # Simple checks
    if len(resume_text) > 2500:  # Too long
        compatibility['readability'] -= 15
    if '\t' in resume_text:  # Tabs can cause issues
        compatibility['format_score'] -= 10
    if any(section in resume_text.lower() for section in ['summary', 'experience', 'education', 'skills']):
        compatibility['section_structure'] += 10
    
    return compatibility

def calculate_resume_stats(resume_text):
    """Calculate resume statistics"""
    words = resume_text.split()
    sentences = resume_text.split('.')
    
    return {
        'word_count': len(words),
        'sentence_count': len(sentences),
        'avg_sentence_length': round(len(words) / len(sentences)) if sentences else 0,
        'achievement_count': sum(1 for word in ['achieved', 'improved', 'increased'] if word in resume_text.lower())
    }