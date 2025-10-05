from flask import Flask, render_template, request, redirect, url_for, session
import os
from recruiter_app import recruiter_bp
from student_app import student_bp

app = Flask(__name__)
app.config['SECRET_KEY'] = 'resume-analyzer-pro-secret-key-2024'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Register blueprints
app.register_blueprint(recruiter_bp, url_prefix='/recruiter')
app.register_blueprint(student_bp, url_prefix='/student')

@app.route('/')
def index():
    """Landing page with mode selection"""
    return render_template('index.html')

@app.route('/select_mode', methods=['POST'])
def select_mode():
    """Redirect to selected mode"""
    mode = request.form.get('mode')
    session['user_mode'] = mode
    
    if mode == 'recruiter':
        return redirect(url_for('recruiter.recruiter_dashboard'))
    elif mode == 'student':
        return redirect(url_for('student.student_dashboard'))
    else:
        return redirect(url_for('index'))

@app.route('/switch_mode')
def switch_mode():
    """Allow users to switch between modes"""
    session.pop('user_mode', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('uploads/recruiter', exist_ok=True)
    os.makedirs('uploads/student', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    os.makedirs('static/images', exist_ok=True)
    
    print("🚀 Resume Analyzer Pro Starting...")
    print("📊 Access the application at: http://127.0.0.1:5000")
    
    # Debug: Print all available routes
    print("\n🌐 Available Routes:")
    with app.app_context():
        for rule in app.url_map.iter_rules():
            if rule.endpoint != 'static':  # Skip static files
                methods = ','.join(rule.methods)
                print(f"  {rule.endpoint:40} {rule.rule:50} [{methods}]")
    
    print("\n🔍 Looking for recruiter routes...")
    with app.app_context():
        for rule in app.url_map.iter_rules():
            if 'recruiter' in rule.endpoint:
                print(f"  ✅ Found: {rule.endpoint} -> {rule.rule}")
    
    print("\n🔗 Try these URLs:")
    print("   Home: http://127.0.0.1:5000/")
    print("   Recruiter: http://127.0.0.1:5000/recruiter/dashboard")
    print("   Student: http://127.0.0.1:5000/student/dashboard")

    app.run(debug=True, host='127.0.0.1', port=5000)