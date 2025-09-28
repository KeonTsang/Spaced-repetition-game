# app.py
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import bcrypt
from datetime import datetime, timedelta
import os
import random
import math


from database import db, User, Question, LeitnerProgress, UserProgress, HighScores, TimeTrialQuestion, SM2Progress, World, Level

base = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'thisisasecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(base, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_POOL_SIZE'] = 1        
app.config['SQLALCHEMY_MAX_OVERFLOW'] = 0       
app.config['SQLALCHEMY_POOL_TIMEOUT'] = 20 

# Initialize the SQLAlchemy instance with the app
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
@login_required
def dashboard():
    # Get the view parameter. Default to 'child' if not provided.
    view = request.args.get('view', default='child', type=str)
    if view == 'teacher':
        return render_template('educatordashboard.html')
    else:
        return render_template('dashboard.html')



@app.route('/sm2_progress', methods=['GET'])
@login_required
def get_sm2_progress():
    """
    Returns all SM2 progress records for the current user.
    For each record, include:
      - The question text (from the Question table)
      - EF (Easiness Factor)
      - Repetition (number of times answered correctly)
      - Interval (gap until next review)
      - Next due (the next scheduled round/ time for review)
      - Last reviewed (timestamp of the last review)
    """
    sm2_records = SM2Progress.query.filter_by(user_id=current_user.id).all()
    progress_list = []
    for record in sm2_records:
        question = Question.query.get(record.question_id)
        progress_list.append({
            'question_text': question.question_text if question else 'N/A',
            'ef': record.ef,
            'repetition': record.repetition,
            'interval': record.interval,
            'next_trial': record.next_trial,
            'last_reviewed': record.last_reviewed.strftime("%Y-%m-%d %H:%M:%S") if record.last_reviewed else None
        })
    return jsonify({'sm2Progress': progress_list})

#for time trial game
@app.route('/all_high_scores', methods=['GET'])
@login_required
def get_all_high_scores():
    """
    Returns all high score records for the current user for games other than 2D.
    Filters by:
      - current user's id
      - game_type not equal to '2d'
    Each record includes:
      - Game type
      - World ID
      - Level (if available)
      - Score
      - When the high score was achieved
    """
    scores = HighScores.query.filter(HighScores.user_id == current_user.id, HighScores.game_type != '2d').all()
    score_list = []
    for score in scores:
        score_list.append({
            'game_type': score.game_type,
            'world_id': score.world_id,
            'level_id': score.level_id if hasattr(score, 'level_id') else None,
            'score': score.score,
            'achieved_at': score.achieved_at.strftime("%Y-%m-%d %H:%M:%S") if score.achieved_at else None
        })
    return jsonify({'highScores': score_list})

@app.route('/time_trial_stats', methods=['GET'])
@login_required
def get_time_trial_stats():
    """
    Returns key time trial statistics for the current user:
      - questions_answered: Count of SM2Progress records for the user.
      - last_game_played: The most recent 'last_reviewed' timestamp.
      - worst_questions: Up to three questions with the lowest EF.
    """
    # Get all SM2Progress records for the current user
    records = SM2Progress.query.filter_by(user_id=current_user.id).all()
    
    #count the number of records
    questions_answered = len(records)
    
    # Find the most recent game played
    last_game_played = None
    for rec in records:
        if rec.last_reviewed:
            if last_game_played is None or rec.last_reviewed > last_game_played:
                last_game_played = rec.last_reviewed
                
    #determine the worst questions based on the lowest EF
    # For records where EF is None, treat it as very high so that they are ignored.
    sorted_records = sorted(records, key=lambda r: r.ef if r.ef is not None else float('inf'))
    worst = []
    for rec in sorted_records:
        # Only consider records with a valid EF value.
        if rec.ef is not None:
            question = Question.query.get(rec.question_id)
            worst.append({
                'question_text': question.question_text if question else "N/A",
                'ef': rec.ef
            })
            if len(worst) == 3:
                break

    last_game_played_str = last_game_played.strftime("%Y-%m-%d %H:%M:%S") if last_game_played else None

    return jsonify({
        'questions_answered': questions_answered,
        'last_game_played': last_game_played_str,
        'worst_questions': worst
    })



@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for('login'))


@app.route('/game')
@login_required
def game():
    #only accessible if the user is logged in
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
        # calc interval based on box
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
    #Fetch all progress records for this user except the mastered ones (box 3)
    progress_records = (LeitnerProgress.query
                        .filter_by(user_id=current_user.id)
                        .filter(LeitnerProgress.leitner_box != 3)
                        .all())

    # Pick up to 3 at random
    selected = random.sample(progress_records, min(len(progress_records), 3))

    # Build the payload
    review_questions = []
    for record in selected:
        question = Question.query.get(record.question_id)
        if question:
            review_questions.append({
                'id': record.question_id,
                'leitner_box': record.leitner_box,
                'question_text': question.question_text,
                'correct_answer': question.correct_answer
            })

    return jsonify({'reviewQuestions': review_questions})



@app.route('/update_progress', methods=['POST'])
@login_required
def update_progress():
    data = request.get_json()
    app.logger.info("update_progress data: %s", data)
    new_level = data.get('current_level')
    # Default world_id is 1 (mathos world)
    world_id = data.get('world_id', 1)
    
    if new_level is None:
        return jsonify({'status': 'error', 'message': 'current_level is required'}), 400

    #find existing progress record for the user and world
    user_prog = UserProgress.query.filter_by(user_id=current_user.id, world_id=world_id).first()
    if not user_prog:
        # Create a new record if one does not exist.
        user_prog = UserProgress(user_id=current_user.id,
                                 world_id=world_id,
                                 current_level=new_level,
                                 rank=0,  
                                 last_updated=datetime.utcnow())
        db.session.add(user_prog)
        app.logger.info("Created new progress record for user %s, world %s, level %s", current_user.id, world_id, new_level)
    else:
        user_prog.current_level = new_level
  
        user_prog.last_updated = datetime.utcnow()
        app.logger.info("Updated progress record for user %s to level %s", current_user.id, new_level)
    db.session.commit()
    return jsonify({'status': 'success', 'current_level': user_prog.current_level})


@app.route('/get_progress', methods=['GET'])
@login_required
def get_progress():
    user_prog = UserProgress.query.filter_by(user_id=current_user.id, world_id=1).first()
    if user_prog:
        return jsonify({'current_level': user_prog.current_level})
    else:
        return jsonify({'current_level': 1})
    
    
@app.route('/get_high_score', methods=['GET'])
@login_required
def get_high_score():
    level_id = request.args.get('level_id', type=int)
    game_type = request.args.get('game_type') 
    if level_id is None:
        return jsonify({'high_score': 0})
    if game_type:
        high_score = HighScores.query.filter_by(user_id=current_user.id, level_id=level_id, game_type=game_type).first()
    else:
        high_score = HighScores.query.filter_by(user_id=current_user.id, level_id=level_id).first()
    return jsonify({'high_score': high_score.score if high_score else 0})

@app.route('/get_time_trial_high_score', methods=['GET'])
@login_required
def get_time_trial_high_score():
 
    high_score = (
        HighScores.query
        .filter_by(user_id=current_user.id, game_type='time_trial_intermediate')
        .order_by(HighScores.score.desc())
        .first()
    )
    return jsonify({'high_score': high_score.score if high_score else 0})


@app.route('/update_high_score', methods=['POST'])
@login_required
def update_high_score():
    data = request.get_json()
    print(">> update_high_score called with data:", data)  # Debug 
    app.logger.info("update_high_score called with data: %s", data)
    
    #Retrieve required fields
    game_type = data.get('game_type')
    world_id = data.get('world_id')
    score = data.get('score', 0)
    level_id = data.get('level_id') 
    
    if game_type is None or world_id is None:
        print(">> Missing game_type or world_id")
        return jsonify({'status': 'error', 'message': 'game_type and world_id are required'}), 400

    #query using  composite key.
    query = HighScores.query.filter_by(user_id=current_user.id,
                                       world_id=world_id,
                                       game_type=game_type)
    if level_id is not None:
        query = query.filter_by(level_id=level_id)
    high_score = query.first()

    if not high_score:
        # Create new high score record
        if level_id is not None:
            high_score = HighScores(user_id=current_user.id, world_id=world_id, game_type=game_type, level_id=level_id, score=score)
        else:
            high_score = HighScores(user_id=current_user.id, world_id=world_id, game_type=game_type, score=score)
        db.session.add(high_score)
        db.session.commit()
        print(">> Created new high score entry:", high_score.score)
        return jsonify({'status': 'success', 'high_score': high_score.score})
    else:
        if score > high_score.score:
            high_score.score = score
            high_score.achieved_at = datetime.utcnow()
            db.session.commit()
            print(">> Updated high score entry to:", high_score.score)
            return jsonify({'status': 'success', 'high_score': high_score.score})
        else:
            print(">> Score not higher than current high score:", high_score.score)
            return jsonify({'status': 'success', 'high_score': high_score.score})


@app.route('/get_time_trial_question', methods=['GET'])
@login_required
def get_time_trial_question():
    global current_round

    questions = Question.query.filter_by(world_id=1).all()

    due_questions = []
    for q in questions:
        sm2 = SM2Progress.query.filter_by(user_id=current_user.id, question_id=q.id).first()
        if not sm2 or sm2.next_trial == 0 or sm2.next_trial <= current_round:
            due_questions.append(q)
    
    if not due_questions:
        due_questions = questions
    
    selected_question = random.choice(due_questions)
    return jsonify({
        'id': selected_question.id,
        'question_text': selected_question.question_text
    })


@app.route('/submit_answer', methods=['POST'])
@login_required
def submit_answer():
    global current_round
    data = request.get_json()
    question_id = data.get('question_id')
    user_answer = data.get('answer')
    response_time = data.get('response_time', 0)  # in seconds

    # Retrieve the question.
    question = Question.query.get(question_id)
    if not question:
        return jsonify({'error': 'Question not found'}), 404


    correct = (user_answer.strip().lower() == question.correct_answer.strip().lower())

    # Calculate recall quality based on correctness and response time.
    def calculate_quality(correct, response_time):
        if not correct:
            return 2  # Low quality for wrong answers.
        if response_time < 2.0:
            return 5
        elif response_time < 4.0:
            return 4
        elif response_time < 6.0:
            return 3
        else:
            return 2
    q_value = calculate_quality(correct, response_time)

    sm2 = SM2Progress.query.filter_by(user_id=current_user.id, question_id=question_id).first()
    if not sm2:
        sm2 = SM2Progress(user_id=current_user.id, question_id=question_id)
        db.session.add(sm2)
    if sm2.ef is None:
        sm2.ef = 2.5
    if sm2.repetition is None:
        sm2.repetition = 0
    if sm2.interval is None:
        sm2.interval = 1

    #update EF using SM-2 formula
    old_ef = sm2.ef
    new_ef = old_ef - 0.8 + (0.28 * q_value) - (0.02 * q_value * q_value)
    new_ef = max(new_ef, 1.3)  #Min EF is 1.3
    sm2.ef = new_ef

    #Update repetition and interval
    if q_value < 3:
        sm2.repetition = 0
        sm2.interval = 1
    else:
        sm2.repetition += 1
        if sm2.repetition == 1:
            sm2.interval = 1
        elif sm2.repetition == 2:
            sm2.interval = 6
        else:
            sm2.interval = int(round(sm2.interval * new_ef))
    # Set the next trial round
    question_set_size = Question.query.filter_by(world_id=1).count()
    baseline_size = 30
    base_cap = 30
    max_interval = int(math.floor(base_cap * (question_set_size / baseline_size)))
    #dynamic cap:
    sm2.interval = min(sm2.interval, max_interval)
    
  
    sm2.next_trial = current_round + sm2.interval

    sm2.last_reviewed = datetime.utcnow()
    db.session.commit()

    # Increment round counter.
    current_round += 1


    # Return feedback
    return jsonify({
        'correct': correct,
        'quality': q_value,
        'new_ef': new_ef,
        'correct_answer': question.correct_answer
    })


@app.route('/time_trial', methods=['GET'])
@login_required
def time_trial():
    global current_round
    current_round = 1  #set the round counter at the start of a session
    return render_template('time_trial.html')



@app.route('/end_session', methods=['POST'])
@login_required
def end_session():
    global current_round
   
    final_round = current_round - 1
    if final_round < 1:
        final_round = 1

    # Retrieve all SM2 progress records for the current user
    sm2_records = SM2Progress.query.filter_by(user_id=current_user.id).all()
    for record in sm2_records:
        if record.next_trial is not None:
            #djust next_trial relative to the session end
            adjusted_next_trial = record.next_trial - final_round
            #Ensure that adjusted next_trial is at least 1
            if adjusted_next_trial < 1:
                adjusted_next_trial = 1
            record.next_trial = adjusted_next_trial
    db.session.commit()

    #reset the session round counter for the next session
    current_round = 1

    return jsonify({'status': 'success', 'message': 'Session ended and scheduling rebased.'})


@app.route('/get_rank', methods=['GET'])
@login_required
def get_rank():
    MIN_QUESTIONS = 10 

    records = SM2Progress.query.filter_by(user_id=current_user.id).all()
    answered = len(records)


    if answered < MIN_QUESTIONS:
        return jsonify({
            'rank': f'Rank Locked – answer {MIN_QUESTIONS - answered} more questions to unlock',
            'average_ef': None,
            'progress': 0,
            'questions_answered': answered,
            'required': MIN_QUESTIONS
        })

    # 3) Compute average EF over all valid EF values
    ef_values = [r.ef for r in records if r.ef is not None]
    total_ef  = sum(ef_values)
    avg_ef    = total_ef / len(ef_values)


    if avg_ef < 2.0:
        rank, lb, ub = "Bronze", 1.3, 2.0
    elif avg_ef < 2.5:
        rank, lb, ub = "Silver", 2.0, 2.5
    elif avg_ef < 3.0:
        rank, lb, ub = "Gold",   2.5, 3.0
    else:
        rank, lb, ub = "Master", 3.0, 5.0

    progress = ((avg_ef - lb) / (ub - lb)) * 100
    progress = min(max(progress, 0), 100)

    return jsonify({
        'rank':       rank,
        'average_ef': round(avg_ef, 2),
        'progress':   round(progress, 2),
        'answered':   answered
    })




# -----------------------------
# Teardown
# -----------------------------
@app.teardown_appcontext
def shutdown_session(exception=None):
    db.session.remove()

# -----------------------------
# Create/Update the Database and Run the App
# -----------------------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # This will create/update tables as needed
    app.run(debug=True)
