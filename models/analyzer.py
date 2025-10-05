import pickle
import numpy as np
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re
from utils.common_utils import preprocess_text

class ResumeAnalyzer:
    def __init__(self, model_path='models/'):
        self.model_path = model_path
        self.category_model = None
        self.tfidf_vectorizer = None
        self.skill_keywords = None
        self.nlp = None
        self.load_models()
        self.load_skill_keywords()
    
    def load_models(self):
        """Load trained ML models"""
        try:
            with open(f'{self.model_path}/resume_classifier.pkl', 'rb') as f:
                self.category_model = pickle.load(f)
            
            with open(f'{self.model_path}/tfidf_vectorizer.pkl', 'rb') as f:
                self.tfidf_vectorizer = pickle.load(f)
            
            # Load spaCy model
            try:
                self.nlp = spacy.load('en_core_web_sm')
            except OSError:
                print("⚠️ spaCy model not found. Installing...")
                import os
                os.system("python -m spacy download en_core_web_sm")
                self.nlp = spacy.load('en_core_web_sm')
            
            print("✅ ML Models loaded successfully!")
            return True
        except Exception as e:
            print(f"❌ Error loading models: {e}")
            return False
    
    def load_skill_keywords(self):
        """Load skill keywords for different categories"""
        self.skill_keywords = {
            'Data Science': ['python', 'machine learning', 'data analysis', 'sql', 'statistics', 
                           'pandas', 'numpy', 'tensorflow', 'pytorch', 'deep learning'],
            'Software Development': ['java', 'python', 'javascript', 'c++', 'git', 'agile', 
                                   'react', 'node.js', 'docker', 'kubernetes', 'aws'],
            'Business Analyst': ['sql', 'excel', 'requirements', 'documentation', 'analytics',
                               'power bi', 'tableau', 'stakeholder', 'uml'],
            'Marketing': ['seo', 'social media', 'content', 'analytics', 'campaign', 
                         'brand', 'digital marketing', 'google analytics'],
            'Finance': ['excel', 'financial modeling', 'analysis', 'reporting', 'accounting',
                       'compliance', 'risk management', 'investment'],
            'Design': ['figma', 'adobe', 'ui/ux', 'wireframing', 'prototyping', 
                      'user research', 'graphic design']
        }
    
    def predict_category(self, resume_text):
        """Predict the most suitable category for the resume"""
        if self.category_model is None:
            return "General", 0.0
        
        try:
            cleaned_text = preprocess_text(resume_text)
            features = self.tfidf_vectorizer.transform([cleaned_text])
            prediction = self.category_model.predict(features)[0]
            probability = np.max(self.category_model.predict_proba(features))
            
            return prediction, probability
        except Exception as e:
            print(f"❌ Error in category prediction: {e}")
            return "General", 0.0
    
    def extract_skills_ml(self, resume_text, predicted_category):
        """Extract skills using ML and pattern matching"""
        skills_found = set()
        resume_lower = resume_text.lower()
        
        # Check for skills based on predicted category
        if predicted_category in self.skill_keywords:
            for skill in self.skill_keywords[predicted_category]:
                if skill in resume_lower:
                    skills_found.add(skill)
        
        # General skill extraction using spaCy
        if self.nlp:
            doc = self.nlp(resume_text)
            for chunk in doc.noun_chunks:
                if len(chunk.text.split()) <= 3:
                    skills_found.add(chunk.text.lower())
        
        # Extract technical skills using patterns
        technical_patterns = [
            r'\b(python|java|javascript|c\+\+|c#|ruby|php|swift|kotlin)\b',
            r'\b(react|angular|vue|node\.js|django|flask|spring)\b',
            r'\b(sql|mysql|postgresql|mongodb|redis)\b',
            r'\b(aws|azure|google cloud|docker|kubernetes)\b',
            r'\b(machine learning|deep learning|ai|data science)\b'
        ]
        
        for pattern in technical_patterns:
            matches = re.findall(pattern, resume_text, re.IGNORECASE)
            skills_found.update([match.lower() for match in matches])
        
        return list(skills_found)[:10]  # Return top 10 skills
    
    def calculate_experience_level(self, resume_text):
        """Calculate experience level based on resume content"""
        experience_indicators = {
            'senior': ['senior', 'lead', 'principal', 'architect', 'manager', 'director', 'head'],
            'mid': ['mid-level', 'experienced', 'professional', 'specialist'],
            'entry': ['junior', 'entry', 'graduate', 'intern', 'trainee']
        }
        
        years_pattern = r'(\d+)\s*(?:years?|yrs?)'
        years_matches = re.findall(years_pattern, resume_text, re.IGNORECASE)
        
        total_years = 0
        for match in years_matches:
            try:
                total_years += int(match)
            except:
                pass
        
        # Determine level based on years and keywords
        resume_lower = resume_text.lower()
        
        if total_years >= 8 or any(word in resume_lower for word in experience_indicators['senior']):
            return "Senior", total_years
        elif total_years >= 3 or any(word in resume_lower for word in experience_indicators['mid']):
            return "Mid-Level", total_years
        else:
            return "Entry-Level", total_years
    
    def analyze_resume_ml(self, resume_text, job_description=None):
        """Comprehensive ML analysis of resume"""
        analysis = {
            'predicted_category': '',
            'category_confidence': 0.0,
            'skills': [],
            'experience_level': '',
            'years_experience': 0,
            'ml_score': 0.0,
            'recommendations': []
        }
        
        # Predict category
        category, confidence = self.predict_category(resume_text)
        analysis['predicted_category'] = category
        analysis['category_confidence'] = confidence
        
        # Extract skills
        analysis['skills'] = self.extract_skills_ml(resume_text, category)
        
        # Calculate experience level
        exp_level, years = self.calculate_experience_level(resume_text)
        analysis['experience_level'] = exp_level
        analysis['years_experience'] = years
        
        # Calculate ML-based score
        analysis['ml_score'] = self.calculate_ml_score(resume_text, category, confidence, len(analysis['skills']))
        
        # Generate recommendations
        analysis['recommendations'] = self.generate_ml_recommendations(analysis)
        
        return analysis
    
    def calculate_ml_score(self, resume_text, category, confidence, skills_count):
        """Calculate comprehensive ML score for the resume"""
        base_score = confidence * 50  # Category confidence contributes 50%
        
        # Skills contribution (up to 30%)
        skills_score = min(skills_count / 10 * 30, 30)
        
        # Experience indicators (up to 20%)
        exp_keywords = ['experience', 'project', 'achieved', 'managed', 'led']
        exp_count = sum(1 for keyword in exp_keywords if keyword in resume_text.lower())
        exp_score = min(exp_count / 5 * 20, 20)
        
        total_score = base_score + skills_score + exp_score
        return min(total_score, 100)
    
    def generate_ml_recommendations(self, analysis):
        """Generate ML-based recommendations"""
        recommendations = []
        
        category = analysis['predicted_category']
        confidence = analysis['category_confidence']
        skills = analysis['skills']
        exp_level = analysis['experience_level']
        
        # Category-based recommendations
        if confidence < 0.6:
            recommendations.append(f"Consider focusing more on {category} specific content")
        
        # Skills recommendations
        if len(skills) < 5:
            recommendations.append("Add more technical skills relevant to your target role")
        
        # Experience level recommendations
        if exp_level == "Entry-Level" and len(skills) < 3:
            recommendations.append("Consider adding personal projects to demonstrate skills")
        elif exp_level == "Mid-Level" and 'managed' not in ' '.join(skills).lower():
            recommendations.append("Highlight leadership and project management experience")
        
        # General ML recommendations
        recommendations.extend([
            "Use quantifiable achievements (e.g., 'increased efficiency by 20%')",
            "Include relevant certifications and courses",
            "Tailor your resume for specific job applications",
            "Highlight both technical and soft skills"
        ])
        
        return recommendations[:5]  # Return top 5 recommendations

# Global analyzer instance
resume_analyzer = ResumeAnalyzer()