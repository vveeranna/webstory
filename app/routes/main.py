from flask import Blueprint, render_template, request, current_app
from flask_login import current_user
from sqlalchemy import or_
from ddtrace import tracer
import datadog

from app.models import Product, Category, db

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
@tracer.wrap('main.index')
def index():
    """Home page with featured products"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    category_id = request.args.get('category', type=int)
    
    # Build query
    query = Product.query.filter_by(is_active=True)
    
    if search:
        query = query.filter(
            or_(
                Product.name.contains(search),
                Product.description.contains(search)
            )
        )
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    # Paginate results
    products = query.paginate(
        page=page,
        per_page=current_app.config['PRODUCTS_PER_PAGE'],
        error_out=False
    )
    
    categories = Category.query.filter_by(is_active=True).all()
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        # Track page views
        datadog.statsd.increment('webstore.page_views', tags=['page:home'])
        
        # Track search queries
        if search:
            datadog.statsd.increment('webstore.searches', tags=['query:search'])
        
        # Add custom span tags
        span = tracer.current_span()
        if span:
            span.set_tag('products.count', products.total)
            span.set_tag('search.query', search)
            if category_id:
                span.set_tag('category.id', category_id)
    
    return render_template(
        'main/index.html',
        products=products,
        categories=categories,
        search=search,
        selected_category=category_id
    )

@main_bp.route('/about')
@tracer.wrap('main.about')
def about():
    """About page"""
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.page_views', tags=['page:about'])
    
    return render_template('main/about.html')

@main_bp.route('/contact')
@tracer.wrap('main.contact')
def contact():
    """Contact page"""
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.page_views', tags=['page:contact'])
    
    return render_template('main/contact.html')

@main_bp.route('/health')
@tracer.wrap('main.health_check')
def health_check():
    """Health check endpoint for monitoring"""
    from flask import jsonify
    from datetime import datetime
    
    try:
        # Test database connection
        db.session.execute('SELECT 1')
        db_status = 'healthy'
    except Exception as e:
        db_status = f'unhealthy: {str(e)}'
    
    health_data = {
        'status': 'healthy' if db_status == 'healthy' else 'unhealthy',
        'timestamp': datetime.utcnow().isoformat(),
        'database': db_status,
        'version': current_app.config.get('DD_VERSION', '1.0.0')
    }
    
    # Send health metrics to Datadog
    if current_app.config.get('DD_TRACE_ENABLED', True):
        status_tag = 'healthy' if db_status == 'healthy' else 'unhealthy'
        datadog.statsd.increment('webstore.health_checks', tags=[f'status:{status_tag}'])
    
    return jsonify(health_data)
