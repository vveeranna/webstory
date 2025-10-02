# WebStore - Secure E-commerce Platform

A modern, secure e-commerce web application built with Flask, featuring Datadog APM monitoring and comprehensive security measures.

## 🚀 Features

### Core Functionality
- **Product Management**: Browse, search, and filter products by category
- **User Authentication**: Secure registration and login system
- **Shopping Cart**: Add, update, and remove items from cart
- **Order Management**: Complete checkout process and order tracking
- **Admin Features**: Product and category management (admin users)

### Security Features
- **CSRF Protection**: All forms protected with CSRF tokens
- **Rate Limiting**: API and authentication endpoints rate-limited
- **Password Hashing**: Secure password storage with bcrypt
- **Session Security**: Secure session management
- **Input Validation**: Comprehensive form validation
- **Security Headers**: XSS protection, content type options, frame options

### Monitoring & APM
- **Datadog APM**: Complete application performance monitoring
- **Custom Metrics**: Business metrics tracking (orders, cart actions, etc.)
- **Distributed Tracing**: Request tracing across all components
- **Health Checks**: Application and database health monitoring
- **Error Tracking**: Automatic error detection and reporting

### API Features
- **REST API**: Complete RESTful API for all operations
- **Rate Limited**: API endpoints protected with rate limiting
- **JSON Responses**: Structured JSON responses for all API calls
- **Pagination**: Efficient pagination for large datasets

## 🛠 Technology Stack

- **Backend**: Flask 2.3.3, Python 3.8+
- **Database**: SQLAlchemy with PostgreSQL/SQLite support
- **Security**: Flask-WTF, Flask-Bcrypt, Flask-Login, Flask-Limiter
- **Monitoring**: Datadog APM, ddtrace
- **Frontend**: Bootstrap 5, Font Awesome, Vanilla JavaScript
- **Testing**: pytest, pytest-flask

## 📋 Prerequisites

- Python 3.8 or higher
- PostgreSQL (optional, SQLite works for development)
- Redis (optional, for advanced rate limiting)
- Datadog account (for APM monitoring)

## 🔧 Installation & Setup

### 1. Clone and Setup Environment

```bash
# Clone the repository
git clone <repository-url>
cd webstore

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your configuration
nano .env
```

### 3. Required Environment Variables

```bash
# Flask Configuration
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=your-secret-key-here

# Database (PostgreSQL recommended for production)
DATABASE_URL=postgresql://username:password@localhost/webstore_db
# Or use SQLite for development:
# DATABASE_URL=sqlite:///webstore.db

# Datadog Configuration
DD_SERVICE=webstore
DD_ENV=development
DD_VERSION=1.0.0
DD_TRACE_ENABLED=true
DD_LOGS_INJECTION=true
DD_API_KEY=your-datadog-api-key
DD_APP_KEY=your-datadog-app-key

# Optional: Redis for advanced rate limiting
REDIS_URL=redis://localhost:6379/0
```

### 4. Database Setup

```bash
# Initialize database with sample data
flask init-db

# Or manually create tables
flask shell
>>> from app import db
>>> db.create_all()
>>> exit()
```

### 5. Run the Application

```bash
# Development mode
python app.py

# Or using Flask CLI
flask run

# Production mode with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

The application will be available at `http://localhost:5000`

## 🔐 Default Admin Account

After running `flask init-db`, you can login with:
- **Username**: admin
- **Password**: admin123
- **Email**: admin@webstore.com

**⚠️ Important**: Change the default admin password immediately in production!

## 📊 Datadog APM Setup

### 1. Install Datadog Agent

Follow the [Datadog Agent installation guide](https://docs.datadoghq.com/agent/) for your platform.

### 2. Configure APM

```bash
# Enable APM in datadog.yaml
apm_config:
  enabled: true
  
# Restart Datadog Agent
sudo systemctl restart datadog-agent
```

### 3. Environment Variables

Set your Datadog API keys in the `.env` file:

```bash
DD_API_KEY=your-datadog-api-key
DD_APP_KEY=your-datadog-app-key
DD_TRACE_ENABLED=true
```

### 4. Custom Metrics Available

- `webstore.page_views` - Page view tracking
- `webstore.user_logins` - Login attempts (success/failed)
- `webstore.user_registrations` - User registrations
- `webstore.orders.created` - New orders
- `webstore.orders.value` - Order values
- `webstore.cart.items_added` - Cart additions
- `webstore.api.requests` - API request counts
- `webstore.health_checks` - Health check status

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test file
pytest tests/test_models.py

# Run with verbose output
pytest -v
```

## 🚀 Deployment

### Docker Deployment

```bash
# Build Docker image
docker build -t webstore .

# Run with Docker Compose
docker-compose up -d
```

### Production Considerations

1. **Environment Variables**: Set all production environment variables
2. **Database**: Use PostgreSQL for production
3. **Secret Key**: Generate a secure secret key
4. **HTTPS**: Enable SSL/TLS in production
5. **Rate Limiting**: Configure Redis for distributed rate limiting
6. **Monitoring**: Ensure Datadog APM is properly configured
7. **Backup**: Set up regular database backups

## 📚 API Documentation

### Authentication Endpoints

- `POST /auth/login` - User login
- `POST /auth/register` - User registration
- `GET /auth/logout` - User logout

### Product Endpoints

- `GET /api/products` - List products (paginated)
- `GET /api/products/<id>` - Get product details
- `GET /api/categories` - List categories

### Cart Endpoints (Authenticated)

- `GET /api/cart` - Get cart contents
- `POST /api/cart/add` - Add item to cart

### Order Endpoints (Authenticated)

- `GET /api/orders` - List user orders
- `POST /orders/checkout` - Create new order

### Health Endpoints

- `GET /health` - Application health check
- `GET /api/health` - API health check

## 🔒 Security Features

### CSRF Protection
All forms include CSRF tokens automatically. API endpoints require proper token validation.

### Rate Limiting
- Authentication endpoints: 5 requests per minute
- API endpoints: 100 requests per minute
- Cart operations: 20 requests per minute

### Password Security
- Minimum 6 characters
- Bcrypt hashing with salt
- Secure session management

### Security Headers
- X-Content-Type-Options: nosniff
- X-Frame-Options: DENY
- X-XSS-Protection: 1; mode=block
- Strict-Transport-Security (HTTPS only)

## 📈 Monitoring & Observability

### Datadog Integration
- **APM Traces**: Complete request tracing
- **Custom Metrics**: Business and technical metrics
- **Error Tracking**: Automatic error detection
- **Performance Monitoring**: Response times and throughput

### Health Checks
- Database connectivity
- Application status
- System resources

### Logging
- Structured logging with correlation IDs
- Error logging with stack traces
- Security event logging

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Check the health endpoints: `/health` and `/api/health`
- Review Datadog dashboards for performance metrics
- Check application logs for error details

## 🔄 Version History

- **v1.0.0** - Initial release with core e-commerce functionality
- **v1.0.0** - Datadog APM integration
- **v1.0.0** - Security enhancements and rate limiting

---

**Built with ❤️ using Flask, secured with Datadog APM**
