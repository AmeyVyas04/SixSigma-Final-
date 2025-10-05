# Additional recruiter-specific utility functions
def calculate_team_fit_score(candidate_skills, team_skills):
    """Calculate how well candidate fits with existing team skills"""
    if not team_skills:
        return 50  # Default score if no team skills provided
    
    overlap = set(candidate_skills) & set(team_skills)
    complement = set(candidate_skills) - set(team_skills)
    
    # Balance between fitting in and bringing new skills
    fit_score = (len(overlap) / len(team_skills)) * 60
    diversity_bonus = min(len(complement) * 5, 40)
    
    return min(fit_score + diversity_bonus, 100)

def generate_interview_questions(candidate_skills, job_requirements):
    """Generate relevant interview questions based on skills and requirements"""
    questions = []
    
    # Technical questions based on skills
    for skill in candidate_skills[:5]:
        questions.append(f"Can you describe your experience with {skill}?")
    
    # Behavioral questions
    behavioral_questions = [
        "Tell me about a challenging project you worked on and how you overcame obstacles.",
        "Describe a time when you had to learn a new technology quickly.",
        "How do you handle conflicting priorities or tight deadlines?",
        "Can you give an example of how you've collaborated with a team?"
    ]
    
    questions.extend(behavioral_questions)
    return questions[:8]  # Limit to 8 questions