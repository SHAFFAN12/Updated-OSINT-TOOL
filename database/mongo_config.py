import os

# Uses the same env vars as the main FastAPI app (see .env.example).
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DATABASE", "osint_threat_db")
