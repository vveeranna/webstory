from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from ddtrace import tracer
import datadog

from app.models import Product, CartItem, db
from app.forms import AddToCartForm, UpdateCartForm

cart_bp = Blueprint('cart', __name__)

@cart_bp.route('/')
@login_required
@tracer.wrap('cart.view')
def view_cart():
    """View shopping cart"""
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    
    total = sum(item.total_price for item in cart_items)
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.page_views', tags=['page:cart'])
        datadog.statsd.histogram('webstore.cart.total_value', float(total))
        datadog.statsd.histogram('webstore.cart.item_count', len(cart_items))
        
        span = tracer.current_span()
        if span:
            span.set_tag('cart.items_count', len(cart_items))
            span.set_tag('cart.total_value', float(total))
            span.set_tag('user.id', current_user.id)
    
    return render_template('cart/view.html', cart_items=cart_items, total=total)

@cart_bp.route('/add/<int:product_id>', methods=['POST'])
@login_required
@tracer.wrap('cart.add_item')
def add_to_cart(product_id):
    """Add product to cart"""
    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()
    form = AddToCartForm()
    
    if form.validate_on_submit():
        quantity = form.quantity.data
        
        # Check stock availability
        if quantity > product.stock_quantity:
            flash(f'Only {product.stock_quantity} items available in stock', 'warning')
            return redirect(url_for('products.product_detail', product_id=product_id))
        
        # Check if item already in cart
        cart_item = CartItem.query.filter_by(
            user_id=current_user.id,
            product_id=product_id
        ).first()
        
        try:
            if cart_item:
                # Update existing cart item
                new_quantity = cart_item.quantity + quantity
                if new_quantity > product.stock_quantity:
                    flash(f'Cannot add more items. Only {product.stock_quantity} available', 'warning')
                    return redirect(url_for('products.product_detail', product_id=product_id))
                
                cart_item.quantity = new_quantity
                action = 'updated'
            else:
                # Create new cart item
                cart_item = CartItem(
                    user_id=current_user.id,
                    product_id=product_id,
                    quantity=quantity
                )
                db.session.add(cart_item)
                action = 'added'
            
            db.session.commit()
            
            # Custom Datadog metrics
            if current_app.config.get('DD_TRACE_ENABLED', True):
                datadog.statsd.increment('webstore.cart.items_added', tags=[f'product:{product_id}'])
                
                span = tracer.current_span()
                if span:
                    span.set_tag('product.id', product_id)
                    span.set_tag('product.name', product.name)
                    span.set_tag('cart.quantity', quantity)
                    span.set_tag('cart.action', action)
                    span.set_tag('user.id', current_user.id)
            
            flash(f'{product.name} {action} to cart!', 'success')
            
        except Exception as e:
            db.session.rollback()
            flash('Error adding item to cart', 'danger')
            
            # Track cart errors
            if current_app.config.get('DD_TRACE_ENABLED', True):
                datadog.statsd.increment('webstore.cart.errors', tags=['action:add'])
    
    return redirect(url_for('products.product_detail', product_id=product_id))

@cart_bp.route('/update/<int:cart_item_id>', methods=['POST'])
@login_required
@tracer.wrap('cart.update_item')
def update_cart_item(cart_item_id):
    """Update cart item quantity"""
    cart_item = CartItem.query.filter_by(
        id=cart_item_id,
        user_id=current_user.id
    ).first_or_404()
    
    form = UpdateCartForm()
    
    if form.validate_on_submit():
        quantity = form.quantity.data
        
        try:
            if quantity == 0:
                # Remove item from cart
                db.session.delete(cart_item)
                action = 'removed'
                flash(f'{cart_item.product.name} removed from cart', 'info')
            else:
                # Check stock availability
                if quantity > cart_item.product.stock_quantity:
                    flash(f'Only {cart_item.product.stock_quantity} items available', 'warning')
                    return redirect(url_for('cart.view_cart'))
                
                # Update quantity
                cart_item.quantity = quantity
                action = 'updated'
                flash(f'{cart_item.product.name} quantity updated', 'success')
            
            db.session.commit()
            
            # Custom Datadog metrics
            if current_app.config.get('DD_TRACE_ENABLED', True):
                datadog.statsd.increment('webstore.cart.items_updated', tags=[f'action:{action}'])
                
                span = tracer.current_span()
                if span:
                    span.set_tag('cart_item.id', cart_item_id)
                    span.set_tag('cart.action', action)
                    span.set_tag('cart.new_quantity', quantity)
                    span.set_tag('user.id', current_user.id)
            
        except Exception as e:
            db.session.rollback()
            flash('Error updating cart item', 'danger')
            
            # Track cart errors
            if current_app.config.get('DD_TRACE_ENABLED', True):
                datadog.statsd.increment('webstore.cart.errors', tags=['action:update'])
    
    return redirect(url_for('cart.view_cart'))

@cart_bp.route('/remove/<int:cart_item_id>', methods=['POST'])
@login_required
@tracer.wrap('cart.remove_item')
def remove_from_cart(cart_item_id):
    """Remove item from cart"""
    cart_item = CartItem.query.filter_by(
        id=cart_item_id,
        user_id=current_user.id
    ).first_or_404()
    
    product_name = cart_item.product.name
    
    try:
        db.session.delete(cart_item)
        db.session.commit()
        
        # Custom Datadog metrics
        if current_app.config.get('DD_TRACE_ENABLED', True):
            datadog.statsd.increment('webstore.cart.items_removed')
            
            span = tracer.current_span()
            if span:
                span.set_tag('cart_item.id', cart_item_id)
                span.set_tag('user.id', current_user.id)
        
        flash(f'{product_name} removed from cart', 'info')
        
    except Exception as e:
        db.session.rollback()
        flash('Error removing item from cart', 'danger')
        
        # Track cart errors
        if current_app.config.get('DD_TRACE_ENABLED', True):
            datadog.statsd.increment('webstore.cart.errors', tags=['action:remove'])
    
    return redirect(url_for('cart.view_cart'))

@cart_bp.route('/clear', methods=['POST'])
@login_required
@tracer.wrap('cart.clear')
def clear_cart():
    """Clear all items from cart"""
    try:
        cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
        item_count = len(cart_items)
        
        for item in cart_items:
            db.session.delete(item)
        
        db.session.commit()
        
        # Custom Datadog metrics
        if current_app.config.get('DD_TRACE_ENABLED', True):
            datadog.statsd.increment('webstore.cart.cleared')
            datadog.statsd.histogram('webstore.cart.cleared_items', item_count)
            
            span = tracer.current_span()
            if span:
                span.set_tag('cart.cleared_items', item_count)
                span.set_tag('user.id', current_user.id)
        
        flash('Cart cleared successfully', 'info')
        
    except Exception as e:
        db.session.rollback()
        flash('Error clearing cart', 'danger')
        
        # Track cart errors
        if current_app.config.get('DD_TRACE_ENABLED', True):
            datadog.statsd.increment('webstore.cart.errors', tags=['action:clear'])
    
    return redirect(url_for('cart.view_cart'))

@cart_bp.route('/count')
@login_required
@tracer.wrap('cart.get_count')
def get_cart_count():
    """Get cart item count (AJAX endpoint)"""
    count = CartItem.query.filter_by(user_id=current_user.id).count()
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        span = tracer.current_span()
        if span:
            span.set_tag('cart.count', count)
            span.set_tag('user.id', current_user.id)
    
    return jsonify({'count': count})
