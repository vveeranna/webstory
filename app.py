#!/usr/bin/env python3
"""
WebStore Application Entry Point
A secure e-commerce application with Datadog APM monitoring
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from app import create_app, db
from app.models import User, Product, Category, Order, OrderItem, CartItem

# Create Flask application
app = create_app()

@app.shell_context_processor
def make_shell_context():
    """Make database models available in Flask shell"""
    return {
        'db': db,
        'User': User,
        'Product': Product,
        'Category': Category,
        'Order': Order,
        'OrderItem': OrderItem,
        'CartItem': CartItem
    }

@app.cli.command()
def init_db():
    """Initialize the database with sample data"""
    from flask.cli import with_appcontext
    from werkzeug.security import generate_password_hash
    import click
    
    click.echo('Initializing database...')
    
    # Create all tables
    db.create_all()
    
    # Create admin user
    admin = User(
        username='admin',
        email='admin@webstore.com',
        first_name='Admin',
        last_name='User',
        is_admin=True
    )
    admin.set_password('admin123')
    
    # Create sample categories
    electronics = Category(name='Electronics', description='Electronic devices and gadgets')
    clothing = Category(name='Clothing', description='Fashion and apparel')
    books = Category(name='Books', description='Books and literature')
    
    # Create sample products
    products = [
        Product(
            name='Laptop Computer',
            description='High-performance laptop for work and gaming',
            price=999.99,
            stock_quantity=10,
            sku='LAPTOP001',
            category=electronics
        ),
        Product(
            name='Smartphone',
            description='Latest smartphone with advanced features',
            price=699.99,
            stock_quantity=25,
            sku='PHONE001',
            category=electronics
        ),
        Product(
            name='T-Shirt',
            description='Comfortable cotton t-shirt',
            price=19.99,
            stock_quantity=50,
            sku='SHIRT001',
            category=clothing
        ),
        Product(
            name='Python Programming Book',
            description='Learn Python programming from scratch',
            price=39.99,
            stock_quantity=30,
            sku='BOOK001',
            category=books
        )
    ]
    
    # Add all items to session
    db.session.add(admin)
    db.session.add_all([electronics, clothing, books])
    db.session.add_all(products)
    
    try:
        db.session.commit()
        click.echo('Database initialized successfully!')
    except Exception as e:
        db.session.rollback()
        click.echo(f'Error initializing database: {e}')

if __name__ == '__main__':
    app.run(
        host=os.environ.get('HOST', '0.0.0.0'),
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('FLASK_ENV') == 'development'
    )
