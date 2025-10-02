from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from ddtrace import tracer
import datadog
import uuid
from datetime import datetime

from app.models import Order, OrderItem, CartItem, Product, db
from app.forms import CheckoutForm

orders_bp = Blueprint('orders', __name__)

@orders_bp.route('/')
@login_required
@tracer.wrap('orders.list')
def list_orders():
    """List user's orders"""
    page = request.args.get('page', 1, type=int)
    
    orders = Order.query.filter_by(user_id=current_user.id)\
        .order_by(Order.created_at.desc())\
        .paginate(page=page, per_page=10, error_out=False)
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.page_views', tags=['page:orders'])
        
        span = tracer.current_span()
        if span:
            span.set_tag('orders.count', orders.total)
            span.set_tag('user.id', current_user.id)
    
    return render_template('orders/list.html', orders=orders)

@orders_bp.route('/<int:order_id>')
@login_required
@tracer.wrap('orders.detail')
def order_detail(order_id):
    """Order detail page"""
    order = Order.query.filter_by(
        id=order_id,
        user_id=current_user.id
    ).first_or_404()
    
    # Custom Datadog metrics
    if current_app.config.get('DD_TRACE_ENABLED', True):
        datadog.statsd.increment('webstore.order_views', tags=[f'order:{order_id}'])
        
        span = tracer.current_span()
        if span:
            span.set_tag('order.id', order_id)
            span.set_tag('order.status', order.status)
            span.set_tag('order.total', float(order.total_amount))
            span.set_tag('user.id', current_user.id)
    
    return render_template('orders/detail.html', order=order)

@orders_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
@tracer.wrap('orders.checkout')
def checkout():
    """Checkout process"""
    # Get cart items
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    
    if not cart_items:
        flash('Your cart is empty', 'warning')
        return redirect(url_for('cart.view_cart'))
    
    # Check stock availability for all items
    for item in cart_items:
        if item.quantity > item.product.stock_quantity:
            flash(f'Insufficient stock for {item.product.name}. Only {item.product.stock_quantity} available.', 'danger')
            return redirect(url_for('cart.view_cart'))
    
    form = CheckoutForm()
    total = sum(item.total_price for item in cart_items)
    
    if form.validate_on_submit():
        try:
            # Generate unique order number
            order_number = f"ORD-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
            
            # Create order
            order = Order(
                order_number=order_number,
                user_id=current_user.id,
                total_amount=total,
                shipping_address=form.shipping_address.data,
                billing_address=form.billing_address.data if not form.same_as_shipping.data else form.shipping_address.data,
                payment_method=form.payment_method.data,
                status='pending',
                payment_status='pending'
            )
            
            db.session.add(order)
            db.session.flush()  # Get order ID
            
            # Create order items and update stock
            for cart_item in cart_items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=cart_item.product_id,
                    quantity=cart_item.quantity,
                    unit_price=cart_item.product.price,
                    total_price=cart_item.total_price
                )
                db.session.add(order_item)
                
                # Update product stock
                cart_item.product.stock_quantity -= cart_item.quantity
            
            # Clear cart
            for cart_item in cart_items:
                db.session.delete(cart_item)
            
            db.session.commit()
            
            # Custom Datadog metrics
            if current_app.config.get('DD_TRACE_ENABLED', True):
                datadog.statsd.increment('webstore.orders.created')
                datadog.statsd.histogram('webstore.orders.value', float(total))
                datadog.statsd.histogram('webstore.orders.items', len(cart_items))
                
                span = tracer.current_span()
                if span:
                    span.set_tag('order.id', order.id)
                    span.set_tag('order.number', order_number)
                    span.set_tag('order.total', float(total))
                    span.set_tag('order.items_count', len(cart_items))
                    span.set_tag('user.id', current_user.id)
            
            flash(f'Order {order_number} placed successfully!', 'success')
            return redirect(url_for('orders.order_detail', order_id=order.id))
            
        except Exception as e:
            db.session.rollback()
            
            # Track checkout errors
            if current_app.config.get('DD_TRACE_ENABLED', True):
                datadog.statsd.increment('webstore.orders.errors', tags=['action:create'])
            
            flash('Error processing order. Please try again.', 'danger')
    
    return render_template(
        'orders/checkout.html',
        form=form,
        cart_items=cart_items,
        total=total
    )

@orders_bp.route('/<int:order_id>/cancel', methods=['POST'])
@login_required
@tracer.wrap('orders.cancel')
def cancel_order(order_id):
    """Cancel an order"""
    order = Order.query.filter_by(
        id=order_id,
        user_id=current_user.id
    ).first_or_404()
    
    if order.status not in ['pending', 'confirmed']:
        flash('Order cannot be cancelled', 'warning')
        return redirect(url_for('orders.order_detail', order_id=order_id))
    
    try:
        # Update order status
        order.status = 'cancelled'
        
        # Restore product stock
        for item in order.order_items:
            item.product.stock_quantity += item.quantity
        
        db.session.commit()
        
        # Custom Datadog metrics
        if current_app.config.get('DD_TRACE_ENABLED', True):
            datadog.statsd.increment('webstore.orders.cancelled')
            
            span = tracer.current_span()
            if span:
                span.set_tag('order.id', order_id)
                span.set_tag('user.id', current_user.id)
        
        flash('Order cancelled successfully', 'info')
        
    except Exception as e:
        db.session.rollback()
        
        # Track cancellation errors
        if current_app.config.get('DD_TRACE_ENABLED', True):
            datadog.statsd.increment('webstore.orders.errors', tags=['action:cancel'])
        
        flash('Error cancelling order', 'danger')
    
    return redirect(url_for('orders.order_detail', order_id=order_id))
