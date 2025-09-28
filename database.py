# database.py
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from flask_login import UserMixin

# Create a single SQLAlchemy instance. Do not call init_app() here.
db = SQLAlchemy()

# -----------------------------
# User and Authentication Model
# -----------------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    progress = db.relationship('UserProgress', backref='user', lazy=True)
    leitner_progress = db.relationship('LeitnerProgress', backref='user', lazy=True)
    high_scores = db.relationship('HighScores', backref='user', lazy=True)
    # For custom time trial questions
    time_trial_questions = db.relationship('TimeTrialQuestion', backref='user', lazy=True)

# -----------------------------
# Worlds, Levels and Questions
# -----------------------------
class World(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)  
    description = db.Column(db.String(255), nullable=True)
    
    # Relationships
    levels = db.relationship('Level', backref='world', lazy=True)
    user_progress = db.relationship('UserProgress', backref='world', lazy=True)
    high_scores = db.relationship('HighScores', backref='world', lazy=True)
    time_trial_questions = db.relationship('TimeTrialQuestion', backref='world', lazy=True)

class Level(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    world_id = db.Column(db.Integer, db.ForeignKey('world.id'), nullable=False)
    level_number = db.Column(db.Integer, nullable=False) 
    title = db.Column(db.String(100), nullable=True)  
    # Relationships
    questions = db.relationship('Question', backref='level', lazy=True)

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    level_id = db.Column(db.Integer, db.ForeignKey('level.id'), nullable=False)
    # Added to distinguish questions from different worlds
    world_id = db.Column(db.Integer, db.ForeignKey('world.id'), nullable=True)
    question_text = db.Column(db.String(500), nullable=False)
    correct_answer = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.Integer, default=1) 
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Relationships
    leitner_progress = db.relationship('LeitnerProgress', backref='question', lazy=True)

# -----------------------------
# Custom Time Trial Questions (User-created)
# -----------------------------
class TimeTrialQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    made_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    world_id = db.Column(db.Integer, db.ForeignKey('world.id'), nullable=True)
    question_text = db.Column(db.String(500), nullable=False)
    correct_answer = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# -----------------------------
# Leitner System for Spaced Repetition
# -----------------------------
class LeitnerProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'), nullable=False)
    leitner_box = db.Column(db.Integer, default=1) 
    last_reviewed = db.Column(db.DateTime, default=datetime.utcnow)

# -----------------------------
# SM-2 Progress for Time Trial Game
# -----------------------------
class SM2Progress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    # If you wish to use the pre-existing questions, reference Question;
    # otherwise, you might use TimeTrialQuestion if using custom questions exclusively.
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'), nullable=False)
    ef = db.Column(db.Float, default=2.5)   # Easiness Factor starts at 2.5
    repetition = db.Column(db.Integer, default=0)  # Number of consecutive correct responses
    interval = db.Column(db.Integer, default=0)    # Interval in game rounds/trials
    next_trial = db.Column(db.Integer, default=0)    # The game round when the question should next appear
    last_reviewed = db.Column(db.DateTime, default=datetime.utcnow)

# -----------------------------
# User Progress in Each World
# -----------------------------
class UserProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    world_id = db.Column(db.Integer, db.ForeignKey('world.id'), nullable=False)
    current_level = db.Column(db.Integer, default=1)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    rank = db.Column(db.String(50))

# -----------------------------
# High Scores for Both Game Modes
# -----------------------------
class HighScores(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    world_id = db.Column(db.Integer, db.ForeignKey('world.id'), nullable=True)
    level_id = db.Column(db.Integer, nullable=True)  # Newly added column
    score = db.Column(db.Integer, default=0)
    achieved_at = db.Column(db.DateTime, default=datetime.utcnow)
    game_type = db.Column(db.String(50), nullable=False)
