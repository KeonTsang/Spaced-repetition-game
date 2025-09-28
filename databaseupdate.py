# database.py
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import bcrypt
from flask_login import UserMixin

# Create the SQLAlchemy object without attaching it to an app yet.
db = SQLAlchemy()

# -----------------------------
# User and Authentication Model
# -----------------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow())
    
    # Relationships
    progress = db.relationship('UserProgress', backref='user', lazy=True)
    leitner_progress = db.relationship('LeitnerProgress', backref='user', lazy=True)
    high_scores = db.relationship('HighScores', backref='user', lazy=True)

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
    question_text = db.Column(db.String(500), nullable=False)
    correct_answer = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.Integer, default=1) 
    created_at = db.Column(db.DateTime, default=datetime.utcnow())
    # Relationships
    leitner_progress = db.relationship('LeitnerProgress', backref='question', lazy=True)

# -----------------------------
# Leitner System for Spaced Repetition
# -----------------------------
class LeitnerProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('question.id'), nullable=False)
    leitner_box = db.Column(db.Integer, default=1) 
    last_reviewed = db.Column(db.DateTime, default=datetime.utcnow())

# -----------------------------
# User Progress in Each World (Level-Based)
# -----------------------------
class UserProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    world_id = db.Column(db.Integer, db.ForeignKey('world.id'), nullable=False)
    current_level = db.Column(db.Integer, default=1)  # The level the user is currently on in this world
    last_updated = db.Column(db.DateTime, default=datetime.utcnow())

# -----------------------------
# High Scores for Time Trial Mode
# -----------------------------
class HighScores(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    # Optionally, store a world id if high scores are tracked per world
    world_id = db.Column(db.Integer, db.ForeignKey('world.id'), nullable=True)
    score = db.Column(db.Integer, default=0)
    achieved_at = db.Column(db.DateTime, default=datetime.utcnow())




# -----------------------------
# Main block: run when database.py is executed directly.
# -----------------------------
if __name__ == '__main__':
    # Import the Flask app from app.py so we share the same configuration and app.db
    from app import app
    # (Re)initialize the db with the imported app in case it wasn't already done.
    db.init_app(app)
    with app.app_context():
        db.create_all()  # Create tables if they don't exist
      
        db.session.commit()
    print("Done seeding database.")
