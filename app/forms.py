from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, TextAreaField, IntegerField, DecimalField, SelectField
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange, Optional
from wtforms.widgets import TextArea

class LoginForm(FlaskForm):
    """User login form"""
    username = StringField('Username', validators=[
        DataRequired(message='Username is required'),
        Length(min=3, max=80, message='Username must be between 3 and 80 characters')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required')
    ])
    remember_me = BooleanField('Remember Me')

class RegisterForm(FlaskForm):
    """User registration form"""
    username = StringField('Username', validators=[
        DataRequired(message='Username is required'),
        Length(min=3, max=80, message='Username must be between 3 and 80 characters')
    ])
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address'),
        Length(max=120, message='Email must be less than 120 characters')
    ])
    first_name = StringField('First Name', validators=[
        DataRequired(message='First name is required'),
        Length(min=1, max=50, message='First name must be between 1 and 50 characters')
    ])
    last_name = StringField('Last Name', validators=[
        DataRequired(message='Last name is required'),
        Length(min=1, max=50, message='Last name must be between 1 and 50 characters')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required'),
        Length(min=6, message='Password must be at least 6 characters long')
    ])
    password_confirm = PasswordField('Confirm Password', validators=[
        DataRequired(message='Please confirm your password'),
        EqualTo('password', message='Passwords must match')
    ])

class ProductForm(FlaskForm):
    """Product creation/edit form"""
    name = StringField('Product Name', validators=[
        DataRequired(message='Product name is required'),
        Length(min=1, max=200, message='Product name must be between 1 and 200 characters')
    ])
    description = TextAreaField('Description', widget=TextArea())
    price = DecimalField('Price', validators=[
        DataRequired(message='Price is required'),
        NumberRange(min=0.01, message='Price must be greater than 0')
    ], places=2)
    stock_quantity = IntegerField('Stock Quantity', validators=[
        DataRequired(message='Stock quantity is required'),
        NumberRange(min=0, message='Stock quantity cannot be negative')
    ])
    sku = StringField('SKU', validators=[
        DataRequired(message='SKU is required'),
        Length(min=1, max=50, message='SKU must be between 1 and 50 characters')
    ])
    category_id = SelectField('Category', validators=[
        DataRequired(message='Category is required')
    ], coerce=int)
    image_url = StringField('Image URL', validators=[
        Optional(),
        Length(max=255, message='Image URL must be less than 255 characters')
    ])

class CategoryForm(FlaskForm):
    """Category creation/edit form"""
    name = StringField('Category Name', validators=[
        DataRequired(message='Category name is required'),
        Length(min=1, max=100, message='Category name must be between 1 and 100 characters')
    ])
    description = TextAreaField('Description', widget=TextArea())

class AddToCartForm(FlaskForm):
    """Add to cart form"""
    quantity = IntegerField('Quantity', validators=[
        DataRequired(message='Quantity is required'),
        NumberRange(min=1, message='Quantity must be at least 1')
    ], default=1)

class UpdateCartForm(FlaskForm):
    """Update cart item form"""
    quantity = IntegerField('Quantity', validators=[
        DataRequired(message='Quantity is required'),
        NumberRange(min=0, message='Quantity cannot be negative')
    ])

class CheckoutForm(FlaskForm):
    """Checkout form"""
    shipping_address = TextAreaField('Shipping Address', validators=[
        DataRequired(message='Shipping address is required')
    ], widget=TextArea())
    billing_address = TextAreaField('Billing Address', validators=[
        DataRequired(message='Billing address is required')
    ], widget=TextArea())
    payment_method = SelectField('Payment Method', validators=[
        DataRequired(message='Payment method is required')
    ], choices=[
        ('credit_card', 'Credit Card'),
        ('debit_card', 'Debit Card'),
        ('paypal', 'PayPal'),
        ('bank_transfer', 'Bank Transfer')
    ])
    same_as_shipping = BooleanField('Billing address same as shipping')

class SearchForm(FlaskForm):
    """Search form"""
    query = StringField('Search', validators=[
        Length(max=200, message='Search query must be less than 200 characters')
    ])
    category = SelectField('Category', coerce=int, validators=[Optional()])
