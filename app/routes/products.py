from flask import Blueprint, render_template, request, current_app, abort
from ddtrace import tracer
import datadog

from app.models import Product, Category

products_bp = Blueprint('products', __name__)

@products_bp.route('/')
@tracer.wrap('products.list')
def list_products():
    """List all products with pagination and filtering"""
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category', type=int)
    sort_by = request.args.get('sort', 'name')
    
    # Build query
    query = Product.query.filter_by(is_active=True)
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    # Apply sorting
    if sort_by == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_by == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort_by == 'name':
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.created_at.desc())
    
    # Paginate results
    products = query.paginate(
        page=page,
        per_page=current_app.config['PRODUCTS_PER_PAGE'],
        error_out=False
    )
    
    categories = Category.query.filter_by(is_active=True).all()
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.page_views', tags=['page:products'])
        
        span = tracer.current_span()
        if span:
            span.set_tag('products.count', products.total)
            span.set_tag('products.sort', sort_by)
            if category_id:
                span.set_tag('category.id', category_id)
    
    return render_template(
        'products/list.html',
        products=products,
        categories=categories,
        selected_category=category_id,
        sort_by=sort_by
    )

@products_bp.route('/<int:product_id>')
@tracer.wrap('products.detail')
def product_detail(product_id):
    """Product detail page"""
    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()
    
    # Get related products from the same category
    related_products = Product.query.filter(
        Product.category_id == product.category_id,
        Product.id != product.id,
        Product.is_active == True
    ).limit(4).all()
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.product_views', tags=[f'product:{product.id}'])
        
        span = tracer.current_span()
        if span:
            span.set_tag('product.id', product.id)
            span.set_tag('product.name', product.name)
            span.set_tag('product.category', product.category.name)
            span.set_tag('product.price', float(product.price))
    
    return render_template(
        'products/detail.html',
        product=product,
        related_products=related_products
    )

@products_bp.route('/category/<int:category_id>')
@tracer.wrap('products.by_category')
def products_by_category(category_id):
    """Products filtered by category"""
    category = Category.query.filter_by(id=category_id, is_active=True).first_or_404()
    
    page = request.args.get('page', 1, type=int)
    sort_by = request.args.get('sort', 'name')
    
    # Build query
    query = Product.query.filter_by(category_id=category_id, is_active=True)
    
    # Apply sorting
    if sort_by == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_by == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort_by == 'name':
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.created_at.desc())
    
    # Paginate results
    products = query.paginate(
        page=page,
        per_page=current_app.config['PRODUCTS_PER_PAGE'],
        error_out=False
    )
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.category_views', tags=[f'category:{category.id}'])
        
        span = tracer.current_span()
        if span:
            span.set_tag('category.id', category.id)
            span.set_tag('category.name', category.name)
            span.set_tag('products.count', products.total)
    
    return render_template(
        'products/category.html',
        products=products,
        category=category,
        sort_by=sort_by
    )
