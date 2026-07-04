"""
PhishGuard - AI-Based Phishing Detection System
Entry point for the Flask application.
"""

from app import create_app
import os

app = create_app(os.getenv("FLASK_ENV", "development"))

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=(os.getenv("FLASK_ENV") == "development")
    )
