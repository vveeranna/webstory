from flask import Blueprint, jsonify, request, current_app
from flask_login import login_required, current_user
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from ddtrace import tracer
import datadog

from app.models import Product, Category, Order, CartItem, db

api_bp = Blueprint('api', __name__)

# Rate limiting for API endpoints
limiter = Limiter(key_func=get_remote_address)

@api_bp.route('/products')
@limiter.limit("100 per minute")
@tracer.wrap('api.products.list')
def api_products():
    """API endpoint to get products"""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)  # Max 100 per page
    category_id = request.args.get('category', type=int)
    search = request.args.get('search', '', type=str)
    
    # Build query
    query = Product.query.filter_by(is_active=True)
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if search:
        query = query.filter(Product.name.contains(search))
    
    # Paginate
    products = query.paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )
    
    # Serialize products
    products_data = []
    for product in products.items:
        products_data.append({
            'id': product.id,
            'name': product.name,
            'description': product.description,
            'price': float(product.price),
            'stock_quantity': product.stock_quantity,
            'sku': product.sku,
            'image_url': product.image_url,
            'category': {
                'id': product.category.id,
                'name': product.category.name
            },
            'created_at': product.created_at.isoformat(),
            'in_stock': product.is_in_stock
        })
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.api.products.requests')
        
        span = tracer.current_span()
        if span:
            span.set_tag('api.endpoint', 'products')
            span.set_tag('products.count', len(products_data))
            span.set_tag('api.page', page)
            if search:
                span.set_tag('api.search', search)
    
    return jsonify({
        'products': products_data,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': products.total,
            'pages': products.pages,
            'has_next': products.has_next,
            'has_prev': products.has_prev
        }
    })

@api_bp.route('/products/<int:product_id>')
@limiter.limit("200 per minute")
@tracer.wrap('api.products.detail')
def api_product_detail(product_id):
    """API endpoint to get product details"""
    product = Product.query.filter_by(id=product_id, is_active=True).first()
    
    if not product:
        return jsonify({'error': 'Product not found'}), 404
    
    product_data = {
        'id': product.id,
        'name': product.name,
        'description': product.description,
        'price': float(product.price),
        'stock_quantity': product.stock_quantity,
        'sku': product.sku,
        'image_url': product.image_url,
        'category': {
            'id': product.category.id,
            'name': product.category.name,
            'description': product.category.description
        },
        'created_at': product.created_at.isoformat(),
        'updated_at': product.updated_at.isoformat(),
        'in_stock': product.is_in_stock
    }
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.api.product_detail.requests', tags=[f'product:{product_id}'])
        
        span = tracer.current_span()
        if span:
            span.set_tag('api.endpoint', 'product_detail')
            span.set_tag('product.id', product_id)
            span.set_tag('product.name', product.name)
    
    return jsonify(product_data)

@api_bp.route('/categories')
@limiter.limit("100 per minute")
@tracer.wrap('api.categories.list')
def api_categories():
    """API endpoint to get categories"""
    categories = Category.query.filter_by(is_active=True).all()
    
    categories_data = []
    for category in categories:
        categories_data.append({
            'id': category.id,
            'name': category.name,
            'description': category.description,
            'product_count': len([p for p in category.products if p.is_active])
        })
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.api.categories.requests')
        
        span = tracer.current_span()
        if span:
            span.set_tag('api.endpoint', 'categories')
            span.set_tag('categories.count', len(categories_data))
    
    return jsonify({'categories': categories_data})

@api_bp.route('/cart', methods=['GET'])
@login_required
@limiter.limit("50 per minute")
@tracer.wrap('api.cart.get')
def api_get_cart():
    """API endpoint to get cart contents"""
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    
    cart_data = []
    total = 0
    
    for item in cart_items:
        item_data = {
            'id': item.id,
            'product': {
                'id': item.product.id,
                'name': item.product.name,
                'price': float(item.product.price),
                'image_url': item.product.image_url,
                'stock_quantity': item.product.stock_quantity
            },
            'quantity': item.quantity,
            'total_price': float(item.total_price)
        }
        cart_data.append(item_data)
        total += item.total_price
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.api.cart.requests')
        datadog.statsd.histogram('webstore.api.cart.items', len(cart_data))
        
        span = tracer.current_span()
        if span:
            span.set_tag('api.endpoint', 'cart')
            span.set_tag('cart.items_count', len(cart_data))
            span.set_tag('cart.total', float(total))
            span.set_tag('user.id', current_user.id)
    
    return jsonify({
        'cart_items': cart_data,
        'total': float(total),
        'item_count': len(cart_data)
    })

@api_bp.route('/cart/add', methods=['POST'])
@login_required
@limiter.limit("20 per minute")
@tracer.wrap('api.cart.add')
def api_add_to_cart():
    """API endpoint to add item to cart"""
    data = request.get_json()
    
    if not data or 'product_id' not in data:
        return jsonify({'error': 'Product ID is required'}), 400
    
    product_id = data['product_id']
    quantity = data.get('quantity', 1)
    
    if quantity < 1:
        return jsonify({'error': 'Quantity must be at least 1'}), 400
    
    product = Product.query.filter_by(id=product_id, is_active=True).first()
    if not product:
        return jsonify({'error': 'Product not found'}), 404
    
    if quantity > product.stock_quantity:
        return jsonify({'error': f'Only {product.stock_quantity} items available'}), 400
    
    try:
        # Check if item already in cart
        cart_item = CartItem.query.filter_by(
            user_id=current_user.id,
            product_id=product_id
        ).first()
        
        if cart_item:
            new_quantity = cart_item.quantity + quantity
            if new_quantity > product.stock_quantity:
                return jsonify({'error': f'Cannot add more items. Only {product.stock_quantity} available'}), 400
            cart_item.quantity = new_quantity
        else:
            cart_item = CartItem(
                user_id=current_user.id,
                product_id=product_id,
                quantity=quantity
            )
            db.session.add(cart_item)
        
        db.session.commit()
        
        # Custom Datadog metrics
        if current_app.config.get('DD_TRACE_ENABLED', True):
            datadog.statsd.increment('webstore.api.cart.items_added')
            
            span = tracer.current_span()
            if span:
                span.set_tag('api.endpoint', 'cart_add')
                span.set_tag('product.id', product_id)
                span.set_tag('cart.quantity', quantity)
                span.set_tag('user.id', current_user.id)
        
        return jsonify({
            'message': 'Item added to cart successfully',
            'cart_item': {
                'id': cart_item.id,
                'quantity': cart_item.quantity,
                'total_price': float(cart_item.total_price)
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        
        # Track API errors
        if current_app.config.get('DD_TRACE_ENABLED', True):
            datadog.statsd.increment('webstore.api.errors', tags=['endpoint:cart_add'])
        
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/orders')
@login_required
@limiter.limit("30 per minute")
@tracer.wrap('api.orders.list')
def api_orders():
    """API endpoint to get user orders"""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 10, type=int), 50)
    
    orders = Order.query.filter_by(user_id=current_user.id)\
        .order_by(Order.created_at.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    orders_data = []
    for order in orders.items:
        orders_data.append({
            'id': order.id,
            'order_number': order.order_number,
            'status': order.status,
            'payment_status': order.payment_status,
            'total_amount': float(order.total_amount),
            'created_at': order.created_at.isoformat(),
            'item_count': len(order.order_items)
        })
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.api.orders.requests')
        
        span = tracer.current_span()
        if span:
            span.set_tag('api.endpoint', 'orders')
            span.set_tag('orders.count', len(orders_data))
            span.set_tag('user.id', current_user.id)
    
    return jsonify({
        'orders': orders_data,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': orders.total,
            'pages': orders.pages,
            'has_next': orders.has_next,
            'has_prev': orders.has_prev
        }
    })

@api_bp.route('/health')
@tracer.wrap('api.health')
def api_health():
    """API health check endpoint"""
    from datetime import datetime
    
    try:
        # Test database connection
        db.session.execute('SELECT 1')
        db_status = 'healthy'
    except Exception as e:
        db_status = 'unhealthy'
    
    health_data = {
        'status': 'healthy' if db_status == 'healthy' else 'unhealthy',
        'timestamp': datetime.utcnow().isoformat(),
        'database': db_status,
        'version': current_app.config.get('DD_VERSION', '1.0.0'),
        'service': current_app.config.get('DD_SERVICE', 'webstore')
    }
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        status_tag = 'healthy' if db_status == 'healthy' else 'unhealthy'
        datadog.statsd.increment('webstore.api.health_checks', tags=[f'status:{status_tag}'])
    
    status_code = 200 if db_status == 'healthy' else 503
    return jsonify(health_data), status_code
