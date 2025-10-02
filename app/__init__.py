import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_cors import CORS

# Datadog APM imports
from ddtrace import patch_all, tracer
from ddtrace.contrib.flask import TraceMiddleware
import datadog

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
bcrypt = Bcrypt()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address)

def create_app(config_name=None):
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Load configuration
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    from config.config import config
    app.config.from_object(config[config_name])
    
    # Initialize Datadog APM
    if app.config.get('DD_TRACE_ENABLED', True):
        # Patch all supported libraries
        patch_all()
        
        # Initialize Datadog tracer
        tracer.configure(
            hostname=os.environ.get('DD_AGENT_HOST', 'localhost'),
            port=int(os.environ.get('DD_AGENT_PORT', 8126)),
        )
        
        # Initialize Datadog API client
        datadog.initialize(
            api_key=os.environ.get('DD_API_KEY'),
            app_key=os.environ.get('DD_APP_KEY'),
        )
        
        # Add Flask tracing middleware
        TraceMiddleware(app, tracer, service=app.config.get('DD_SERVICE', 'webstore'))
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    CORS(app)
    
    # Configure Flask-Login
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        return User.query.get(int(user_id))
    
    # Register blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.products import products_bp
    from app.routes.cart import cart_bp
    from app.routes.orders import orders_bp
    from app.routes.api import api_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(products_bp, url_prefix='/products')
    app.register_blueprint(cart_bp, url_prefix='/cart')
    app.register_blueprint(orders_bp, url_prefix='/orders')
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        from flask import render_template
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        from flask import render_template
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(429)
    def ratelimit_handler(e):
        from flask import render_template, jsonify, request
        if request.is_json:
            return jsonify(error="Rate limit exceeded", message=str(e.description)), 429
        return render_template('errors/429.html'), 429
    
    # Security headers
    @app.after_request
    def security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        return response
    
    # Custom Datadog metrics
    @app.before_request
    def before_request():
        if app.config.get('DD_TRACE_ENABLED', True):
            from flask import request
            # Add custom tags to traces
            span = tracer.current_span()
            if span:
                span.set_tag('http.url', request.url)
                span.set_tag('user.agent', request.headers.get('User-Agent', ''))
    
    return app
