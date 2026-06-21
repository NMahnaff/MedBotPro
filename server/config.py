import os
from dotenv import load_dotenv

# Load environment variables from .env file corresponding to the executing path
load_dotenv()

class Config:
    """Base configuration class with environment fallbacks."""

    # Secret Key for Flask sessions
    SECRET_KEY = os.environ.get('SECRET_KEY', 'medbot-super-secret-default-key-2026')

    # MongoDB settings
    MONGO_URI = os.environ.get('MONGO_URI')

    # AI API Keys
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')

    # Email Configuration (Gmail SMTP)
    EMAIL_USER = os.environ.get('EMAIL_USER', '')
    EMAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD', '')

    # Server ports
    PORT = int(os.environ.get('PORT', 5000))
    FLASK_ENV = os.environ.get('FLASK_ENV', 'development')

    @staticmethod
    def validate_keys():
        """Helper to ensure critical keys exist when starting the server"""
        missing = []
        if not Config.MONGO_URI:
            missing.append('MONGO_URI')
        if not Config.GEMINI_API_KEY:
            missing.append('GEMINI_API_KEY')

        if missing:
            print(f"[WARN] Missing environment variables: {', '.join(missing)}")
            print("[INFO] Server will run with limited functionality.")
            print("[INFO] Please update your .env file.")

        if not Config.EMAIL_USER or not Config.EMAIL_PASSWORD:
            print("[INFO] EMAIL_USER/EMAIL_PASSWORD not set. Email features will be in demo mode.")
