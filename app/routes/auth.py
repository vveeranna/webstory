from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from flask_login import login_user, logout_user, login_required, current_user
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from ddtrace import tracer
import datadog

from app.models import User, db
from app.forms import LoginForm, RegisterForm

auth_bp = Blueprint('auth', __name__)

# Rate limiting for authentication endpoints
limiter = Limiter(key_func=get_remote_address)

@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
@tracer.wrap('auth.login')
def login():
    """User login"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = LoginForm()
    
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        if user and user.check_password(form.password.data) and user.is_active:
            login_user(user, remember=form.remember_me.data)
            
            # Custom Datadog metrics
            if current_app.config.get('DD_TRACE_ENABLED', True):
                datadog.statsd.increment('webstore.user_logins', tags=['status:success'])
                
                # Add custom span tags
                span = tracer.current_span()
                if span:
                    span.set_tag('user.id', user.id)
                    span.set_tag('user.username', user.username)
                    span.set_tag('login.success', True)
            
            flash('Login successful!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('main.index'))
        else:
            # Track failed login attempts
            if current_app.config.get('DD_TRACE_ENABLED', True):
                datadog.statsd.increment('webstore.user_logins', tags=['status:failed'])
                
                span = tracer.current_span()
                if span:
                    span.set_tag('login.success', False)
                    span.set_tag('login.username', form.username.data)
            
            flash('Invalid username or password', 'danger')
    
    return render_template('auth/login.html', form=form)

@auth_bp.route('/register', methods=['GET', 'POST'])
@limiter.limit("3 per minute")
@tracer.wrap('auth.register')
def register():
    """User registration"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = RegisterForm()
    
    if form.validate_on_submit():
        # Check if user already exists
        existing_user = User.query.filter(
            (User.username == form.username.data) | 
            (User.email == form.email.data)
        ).first()
        
        if existing_user:
            if existing_user.username == form.username.data:
                flash('Username already exists', 'danger')
            else:
                flash('Email already registered', 'danger')
        else:
            # Create new user
            user = User(
                username=form.username.data,
                email=form.email.data,
                first_name=form.first_name.data,
                last_name=form.last_name.data
            )
            user.set_password(form.password.data)
            
            try:
                db.session.add(user)
                db.session.commit()
                
                # Custom Datadog metrics
                if current_app.config.get('DD_TRACE_ENABLED', True):
                    datadog.statsd.increment('webstore.user_registrations', tags=['status:success'])
                    
                    span = tracer.current_span()
                    if span:
                        span.set_tag('user.id', user.id)
                        span.set_tag('registration.success', True)
                
                flash('Registration successful! Please log in.', 'success')
                return redirect(url_for('auth.login'))
                
            except Exception as e:
                db.session.rollback()
                
                # Track registration failures
                if current_app.config.get('DD_TRACE_ENABLED', True):
                    datadog.statsd.increment('webstore.user_registrations', tags=['status:failed'])
                
                flash('Registration failed. Please try again.', 'danger')
    
    return render_template('auth/register.html', form=form)

@auth_bp.route('/logout')
@login_required
@tracer.wrap('auth.logout')
def logout():
    """User logout"""
    user_id = current_user.id if current_user.is_authenticated else None
    
    logout_user()
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.user_logouts')
        
        span = tracer.current_span()
        if span and user_id:
            span.set_tag('user.id', user_id)
    
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))

@auth_bp.route('/profile')
@login_required
@tracer.wrap('auth.profile')
def profile():
    """User profile page"""
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.page_views', tags=['page:profile'])
        
        span = tracer.current_span()
        if span:
            span.set_tag('user.id', current_user.id)
    
    return render_template('auth/profile.html', user=current_user)
