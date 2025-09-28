from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin, current_user
import bcrypt
from datetime import datetime, timedelta
import os
from database import db, User, Question, LeitnerProgress, UserProgress, HighScores
import random

base = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'thisisasecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(base, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_POOL_SIZE'] = 1        
app.config['SQLALCHEMY_MAX_OVERFLOW'] = 0       
app.config['SQLALCHEMY_POOL_TIMEOUT'] = 20 

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'



@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/update_leitner', methods=['POST'])
@login_required
def update_leitner():
    data = request.get_json()
    question_id = data.get('question_id')
    correct = data.get('correct', False)
    #try to find an existing progress record for this user and question.
    progress = LeitnerProgress.query.filter_by(user_id=current_user.id, question_id=question_id).first()
    if not progress:
        #If none exists create one with initial box = 1.
        progress = LeitnerProgress(user_id=current_user.id, question_id=question_id, leitner_box=1)
        db.session.add(progress)
    if correct:
        #f correct and box level is less than 3 =increments.
        if progress.leitner_box < 3:
            progress.leitner_box += 1
    else:
        #incorrect, reset to box 1.
        progress.leitner_box = 1
    progress.last_reviewed = datetime.utcnow()
    db.session.commit()
    return jsonify({'status': 'success', 'new_box': progress.leitner_box})


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # Retrieve
        username = request.form.get('username')
        password = request.form.get('password')
        
        #valid requirements
        if not username or not password:
            flash("Username and password are required!", "error")
            return redirect(url_for('register'))
        
        #check if the username exists
        if User.query.filter_by(username=username).first():
            flash("Username already exists. Please choose a different one.", "error")
            return redirect(url_for('register'))
        
        # Hash the password using bcrypt
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Create and add the new user
        new_user = User(created_at=datetime.utcnow(), username=username,  password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        

        
        
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for('login'))
    
 
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        #Retrieve  data
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Validate
        if not username or not password:
            flash("Please enter both username and password.", "error")
            return redirect(url_for('login'))
        
        # Find user
        user = User.query.filter_by(username=username).first()
        if user and bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
            login_user(user)
            flash("Logged in successfully!", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid username or password.", "error")
            return redirect(url_for('login'))
    
    # Render the login form
    return render_template('login.html')


@app.route('/dashboard')
@login_required  # Only accessible if logged in
def dashboard():
    return render_template('dashboard.html')



@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for('login'))


@app.route('/game')
@login_required
def game():
    # Only accessible if the user is logged in.
    return render_template('indexUpdate.html')


@app.route('/get_question', methods=['GET'])
def get_question():
    level = request.args.get('level', 2, type=int)
    questions = Question.query.filter_by(level_id=level).all()
    questions_data = [{
        'id': q.id,
        'question_text': q.question_text,
        'correct_answer': q.correct_answer
    } for q in questions]
    return jsonify({'questions': questions_data})




@app.route('/leitner_progress', methods=['GET'])
@login_required
def get_user_progress():
    now = datetime.utcnow()
    progress_records = LeitnerProgress.query.filter_by(user_id=current_user.id).all()
    progress_data = []
    for record in progress_records:
        question = Question.query.get(record.question_id)
        # Calculate interval based on box.
        if record.leitner_box == 1:
            interval = timedelta(days=1)
        elif record.leitner_box == 2:
            interval = timedelta(days=2)
        elif record.leitner_box == 3:
            interval = timedelta(days=3)
        else:
            interval = timedelta(days=1)
        next_review = record.last_reviewed + interval
        due = now >= next_review
        progress_data.append({
            'question_id': record.question_id,
            'leitner_box': record.leitner_box,
            'question_text': question.question_text if question else "Question not found",
            'due': due,
            'next_review': next_review.strftime("%Y-%m-%d %H:%M:%S")
        })
    total_answered = len(progress_data)
    return jsonify({'totalAnswered': total_answered, 'progress': progress_data})

@app.route('/reviewQuestions', methods=['GET'])
@login_required
def get_review_questions():
    import random
    from datetime import datetime, timedelta
    # Get all progress records for the current user.
    progress_records = LeitnerProgress.query.filter_by(user_id=current_user.id).all()
    
    # Define due intervals for each box.
    due_intervals = {
        1: timedelta(days=1),
        2: timedelta(days=2),
        3: timedelta(days=3)
    }
    
    # Filter for only the questions that are due.
    due_records = []
    now = datetime.utcnow()
    for record in progress_records:
        interval = due_intervals.get(record.leitner_box, timedelta(days=1))
        if now - record.last_reviewed >= interval:
            due_records.append(record)
    
    selected_questions = []
    # Aim to select up to 3 review questions that are due.
    for _ in range(3):
        if not due_records:
            break  # No more due questions.
        record = random.choice(due_records)
        question = Question.query.get(record.question_id)
        if question:
            selected_questions.append({
                'id': record.question_id,  
                'leitner_box': record.leitner_box,
                'question_text': question.question_text,
                'correct_answer': question.correct_answer
            })
            # Remove to avoid duplicates.
            due_records.remove(record)
    
    return jsonify({'reviewQuestions': selected_questions})


@app.route('/update_progress', methods=['POST'])
@login_required
def update_progress():
    data = request.get_json()
    new_level = data.get('current_level')
    # Default world_id is 1 (mathos world)
    world_id = data.get('world_id', 1)
    
    if new_level is None:
        return jsonify({'status': 'error', 'message': 'current_level is required'}), 400

    # Find existing progress record for the user and world.
    user_prog = UserProgress.query.filter_by(user_id=current_user.id, world_id=world_id).first()
    if not user_prog:
        # Create a new record if one does not exist.
        user_prog = UserProgress(user_id=current_user.id, world_id=world_id,
                                 current_level=new_level, last_updated=datetime.utcnow())
        db.session.add(user_prog)
    else:
        user_prog.current_level = new_level
        user_prog.last_updated = datetime.utcnow()
    db.session.commit()
    return jsonify({'status': 'success', 'current_level': user_prog.current_level})

@app.route('/get_progress', methods=['GET'])
@login_required
def get_progress():
    user_prog = UserProgress.query.filter_by(user_id=current_user.id, world_id=1).first()
    if user_prog:
        return jsonify({'current_level': user_prog.current_level})
    else:
        # If no progress record exists, default to level 1.
        return jsonify({'current_level': 1})
    
@app.route('/get_high_score', methods=['GET'])
@login_required
def get_high_score():
    world_id = request.args.get('world_id', type=int)
    if world_id is None:
        return jsonify({'high_score': 0})
    high_score = HighScores.query.filter_by(user_id=current_user.id, world_id=world_id).first()
    return jsonify({'high_score': high_score.score if high_score else 0})

@app.route('/update_high_score', methods=['POST'])
@login_required
def update_high_score():
    data = request.get_json()
    app.logger.info("update_high_score called with data: %s", data)
    world_id = data.get('world_id')
    score = data.get('score', 0)
    if world_id is None:
        return jsonify({'status': 'error', 'message': 'world_id is required'}), 400
    # Using your model defined as HighScores
    high_score = HighScores.query.filter_by(user_id=current_user.id, world_id=world_id).first()
    if not high_score:
        high_score = HighScores(user_id=current_user.id, world_id=world_id, score=score)
        db.session.add(high_score)
        app.logger.info("Creating new high score record for world_id=%s with score=%s", world_id, score)
    else:
        if score > high_score.score:
            high_score.score = score
            high_score.achieved_at = datetime.utcnow()
            app.logger.info("Updating high score for world_id=%s to new score=%s", world_id, score)
    db.session.commit()
    return jsonify({'status': 'success', 'high_score': high_score.score})




@app.teardown_appcontext
def shutdown_session(exception=None):
    db.session.remove()


# -----------------------------
# Create the Database and Run the App
# -----------------------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Create tables if they don't exist
    app.run(debug=True)

