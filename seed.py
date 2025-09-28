from app import app
from database import db, seed_data

with app.app_context():
    db.create_all()  # Ensure tables exist
    seed_data()      # Seed the database with your questions and related data
    db.session.commit()

print("Database seeding complete.")
