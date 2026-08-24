import sys
import os

# Add parent dir to sys.path so database package can be imported directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import engine, Base
from database.models import User, Keyword, Post, Analysis, SearchSession

def init_db():
    print("[MEMBER 7 DB] Creating PostgreSQL database tables...")
    Base.metadata.create_all(bind=engine)
    print("[MEMBER 7 DB] Database tables successfully initialized!")

if __name__ == "__main__":
    init_db()
