import sys
import io
from flask import Flask, jsonify, request, g
from flask_cors import CORS
from config import Config
from database_setup import db_manager
import time
from functools import wraps

# ── Fix stdout encoding for Windows (avoids charmap crashes on Unicode output) ─
if sys.stdout and hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if sys.stderr and hasattr(sys.stderr, 'buffer'):
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Import Blueprints
from routes.chat_routes import chat_bp
from routes.lab_routes import lab_bp
from routes.prescription_routes import prescription_bp
from routes.auth_routes import auth_bp
from routes.profile_routes import profile_bp
from routes.dashboard_routes import dashboard_bp
from routes.support_routes import support_bp
from routes.admin_routes import admin_bp
from routes.health_routes import health_bp


def get_client_ip():
    """Get client IP address"""
    return request.environ.get('HTTP_X_FORWARDED_FOR', request.environ.get('REMOTE_ADDR', 'unknown'))

def rate_limit(limit):
    """Custom rate limit decorator for specific endpoints"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not app.config.get('RATE_LIMIT_ENABLED', True):
                return f(*args, **kwargs)
            client_ip = get_client_ip()
            if not hasattr(app, '_rate_limits'):
                app._rate_limits = {}
            current_time = time.time()
            window_start = current_time - 60
            if client_ip not in app._rate_limits:
                app._rate_limits[client_ip] = []
            app._rate_limits[client_ip] = [
                req_time for req_time in app._rate_limits[client_ip]
                if req_time > window_start
            ]
            if len(app._rate_limits[client_ip]) >= limit:
                return jsonify({
                    "error": "Rate limit exceeded",
                    "message": "Too many requests. Please try again later."
                }), 429
            app._rate_limits[client_ip].append(current_time)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def create_app():
    # Validate environment variables before full launch
    Config.validate_keys()

    app = Flask(__name__)

    # Security configuration
    app.config['RATE_LIMIT_ENABLED'] = True
    app.config['SECRET_KEY'] = 'medbot-pro-secret-key-2026'

    # CORS — allow both 5173 (primary) and 5174 (secondary dev port)
    allowed_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    CORS(app,
         resources={
             r"/api/*": {
                 "origins": allowed_origins,
                 "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                 "allow_headers": ["Content-Type", "Authorization", "X-Admin-Key"],
                 "supports_credentials": True
             }
         })

    # ── Security headers ───────────────────────────────────────────────────────
    @app.after_request
    def add_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        # CSP — allow Firebase, Google APIs, and self; must NOT block auth popups
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://*.googleapis.com https://*.gstatic.com https://*.firebaseapp.com; "
            "connect-src 'self' https://*.googleapis.com https://*.firebaseio.com https://*.firebaseapp.com wss://*.firebaseio.com https://identitytoolkit.googleapis.com https://api.sendgrid.com; "
            "frame-src 'self' https://*.firebaseapp.com https://accounts.google.com; "
            "img-src 'self' data: blob: https:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:;"
        )
        return response

    # ── Performance tracking ───────────────────────────────────────────────────
    @app.before_request
    def before_request():
        g.start_time = time.time()

    @app.after_request
    def after_request(response):
        if hasattr(g, 'start_time'):
            response.headers['X-Response-Time'] = f"{(time.time() - g.start_time):.3f}s"
        return response

    # ── Database ───────────────────────────────────────────────────────────────
    app.db = db_manager.get_database()
    app.db_type = db_manager.db_type
    print(f"[DB] Active database: {db_manager.db_type}")

    # Simple response cache
    app.cache = {}
    app.cache_timeout = 300  # 5 minutes

    # ── Register Blueprints ────────────────────────────────────────────────────
    app.register_blueprint(chat_bp, url_prefix='/api/chat')
    app.register_blueprint(lab_bp, url_prefix='/api/lab')
    app.register_blueprint(prescription_bp, url_prefix='/api/prescription')
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(profile_bp, url_prefix='/api/profile')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(support_bp, url_prefix='/api/support')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(health_bp, url_prefix='/api/health')

    # ── Health Check Endpoint ──────────────────────────────────────────────────
    @app.route('/api/health', methods=['GET'])
    def health_check():
        db_info = db_manager.get_db_info()
        return jsonify({
            "status": "healthy",
            "message": "MedBotPro API is running.",
            # Fields used by Admin.tsx
            "connected": db_info["connected"],
            "db_type": db_info["type"],
            "db_name": db_info["name"],
            "db_label": db_info["label"],
            # Legacy fields kept for compatibility
            "database_connected": db_info["connected"],
            "database_type": db_info["type"],
            "version": "3.0.0"
        }), 200

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=Config.PORT, debug=(Config.FLASK_ENV == 'development'))
