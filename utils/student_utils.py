# Additional student-specific utility functions
def generate_learning_resources(skill_gaps, career_field):
    """Generate learning resource recommendations based on skill gaps"""
    resources = {
        'software_development': {
            'python': ['Python.org', 'Codecademy Python', 'Real Python'],
            'java': ['Oracle Java Tutorials', 'Codecademy Java', 'Java for Beginners'],
            'javascript': ['MDN Web Docs', 'JavaScript.info', 'FreeCodeCamp JS'],
            'sql': ['SQLZoo', 'Mode Analytics SQL', 'Khan Academy SQL']
        },
        'data_science': {
            'python': ['DataCamp', 'Kaggle Learn', 'Towards Data Science'],
            'machine learning': ['Coursera ML', 'Fast.ai', 'Machine Learning Mastery'],
            'statistics': ['Khan Academy Statistics', 'StatQuest', 'Seeing Theory']
        }
    }
    
    field_resources = resources.get(career_field, {})
    recommendations = []
    
    for gap in skill_gaps:
        if gap in field_resources:
            recommendations.append({
                'skill': gap,
                'resources': field_resources[gap]
            })
    
    return recommendations

def calculate_career_readiness(overall_score, experience_level):
    """Calculate career readiness score based on resume score and experience"""
    base_score = overall_score
    
    # Adjust based on experience level
    experience_multipliers = {
        'entry': 0.8,
        'mid': 1.0,
        'senior': 1.2,
        'executive': 1.5
    }
    
    multiplier = experience_multipliers.get(experience_level, 1.0)
    readiness_score = min(base_score * multiplier, 100)
    
    # Categorize readiness
    if readiness_score >= 80:
        return "Highly Ready - Strong candidate for target roles"
    elif readiness_score >= 60:
        return "Ready - Good candidate with some preparation needed"
    elif readiness_score >= 40:
        return "Developing - Needs significant improvement"
    else:
        return "Beginning - Focus on foundational skills and experience"