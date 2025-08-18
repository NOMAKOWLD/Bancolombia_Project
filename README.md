# Flask Data Analytics Application

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [System Components](#system-components)
- [Routes &amp; Endpoints](#routes--endpoints)
- [Services](#services)
- [Data Models](#data-models)
- [Configuration](#configuration)
- [Security Features](#security-features)
- [Caching Strategy](#caching-strategy)
- [Deployment](#deployment)
- [Development Setup](#development-setup)
- [API Documentation](#api-documentation)

## 🎯 Overview

This is a Flask-based data analytics web application designed for client data management and financial transaction analysis. The system provides both web interfaces and REST APIs for data visualization, client search, and analytics reporting.

### Key Features

- **User Authentication & Authorization** with session management and rate limiting
- **Real-time Data Analytics** with KPI dashboards and visualizations
- **Dual Data Storage** supporting MySQL and AWS DynamoDB
- **Client Search & Management** with transaction categorization
- **Exploratory Data Analysis (EDA)** tools and interactive dashboards
- **Cloud Integration** with AWS services for scalability
- **Caching System** for performance optimization
- **Security Features** including CSRF protection and input validation

## 🏗️ Architecture

### System Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Web Client    │    │   API Clients    │    │   Admin Panel   │
└─────────┬───────┘    └────────┬─────────┘    └─────────┬───────┘
          │                     │                        │
          └─────────────────────┼────────────────────────┘
                                │
                    ┌───────────▼────────────┐
                    │    Flask Application   │
                    │  (Gunicorn Workers)    │
                    └───────────┬────────────┘
                                │
                    ┌───────────┴────────────┐
                    │                        │
            ┌───────▼───────┐      ┌────────▼────────┐
            │   MySQL       │      │  AWS DynamoDB   │
            │  Database     │      │   (NoSQL)       │
            └───────────────┘      └─────────────────┘
```

### Application Structure

```
app/
├── config/          # Environment configurations
├── models/          # Database models and entities
├── routes/          # Route handlers (web & API)
├── services/        # Business logic services
├── templates/       # Jinja2 templates
├── static/          # Static assets (CSS, JS, images)
└── utils/           # Utility modules and helpers
```

## 🔧 System Components

### Core Application (`app/__init__.py`)

- **Application Factory Pattern**: Creates and configures Flask app
- **Environment Configuration**: Loads settings based on ENV variable
- **Extension Initialization**: Sets up Flask extensions
- **Blueprint Registration**: Registers all route blueprints
- **Error Handler Registration**: Custom error handling
- **CSRF Protection**: Automatic CSRF token generation

### Configuration System (`app/config/`)

- **`default.py`**: Base configuration class
- **`development.py`**: Development environment settings
- **`production.py`**: Production environment settings

Key settings include:

- Database connection strings
- JWT token expiration
- Session management
- Security headers
- Cookie settings

## 🛣️ Routes & Endpoints

### Web Routes (`app/routes/web/`)

#### Authentication Routes (`auth.py`)

| Route       | Method    | Description     | Rate Limit |
| ----------- | --------- | --------------- | ---------- |
| `/login`  | GET, POST | User login page | 5/minute   |
| `/logout` | GET       | User logout     | -          |

#### Main Routes (`index.py`)

| Route               | Method | Description                                          | Auth Required |
| ------------------- | ------ | ---------------------------------------------------- | ------------- |
| `/`               | GET    | Main index (redirects to login if not authenticated) | No            |
| `/index`          | GET    | Same as root route                                   | No            |
| `/dashboard`      | GET    | Summary dashboard                                    | Yes           |
| `/buscar/cliente` | GET    | Client search page                                   | No            |

#### EDA Routes (`eda.py`)

| Route                     | Method | Description           | Cache |
| ------------------------- | ------ | --------------------- | ----- |
| `/eda`                  | GET    | EDA dashboard page    | No    |
| `/eda/api/summary`      | GET    | EDA summary data      | 3600s |
| `/eda/api/histogram`    | GET    | Histogram data        | 3600s |
| `/eda/api/by_categoria` | GET    | Data by category      | 3600s |
| `/eda/api/by_tipo_doc`  | GET    | Data by document type | 3600s |
| `/eda/api/scatter`      | GET    | Scatter plot data     | 3600s |
| `/eda/api/sample`       | GET    | Sample table data     | 3600s |

### API Routes (`app/routes/api/`)

#### Authentication API (`api_auth.py`)

| Route                   | Method | Description     | Response               |
| ----------------------- | ------ | --------------- | ---------------------- |
| `/api/auth/api/login` | POST   | JWT token login | JSON with access_token |

#### Data API (`api_data.py`)

| Route                                            | Method | Description                        | CSRF   |
| ------------------------------------------------ | ------ | ---------------------------------- | ------ |
| `/api/data/upload_clients`                     | POST   | Upload clients to cloud            | Exempt |
| `/api/data/dashboard/kpis`                     | GET    | Get dashboard KPIs                 | Exempt |
| `/api/data/cliente/<documento>`                | GET    | Get client by document             | Exempt |
| `/api/data/dashboard/transactions_by_category` | GET    | Transaction data by category       | Exempt |
| `/api/data/dashboard/by_category`              | GET    | Amount data by category            | Exempt |
| `/api/data/dashboard/by_tipo_doc`              | GET    | Data by document type              | Exempt |
| `/api/data/dashboard/histogram`                | GET    | Histogram data with bins parameter | Exempt |

## 🔨 Services

### Authentication Service (`app/services/auth.py`)

- **Login Controller**: Handles user authentication
- **Security Features**:
  - Failed login attempt tracking
  - Account lockout after 5 failed attempts
  - 15-minute lockout duration
  - Remember me functionality
- **Session Management**: Flask-Login integration

### Data Loading Services (`app/services/data_loader.py`)

#### LocalDataLoader

- **Database Integration**: Loads from MySQL using SQLAlchemy
- **Caching**: Memoized with 1-hour timeout
- **Data Processing**: Handles decimal precision and formatting

#### CloudDataLoader

- **DynamoDB Integration**: Loads from AWS DynamoDB
- **Caching**: Memoized with 1-hour timeout
- **Client Search**: Individual client lookup by document number
- **Pagination**: Handles DynamoDB pagination automatically

### Analytics Service (`app/services/analytics.py`)

- **Snapshot Generation**: Creates cached data snapshots
- **KPI Calculation**: Computes key performance indicators
- **Data Aggregation**: Groups by category and document type
- **Statistical Analysis**: Histogram generation and scatter plots
- **Sampling**: Reservoir sampling for large datasets
- **Cache Strategy**: 30-minute memoization

#### Key Methods

- `build_snapshot()`: Creates comprehensive data snapshot
- `get_kpis()`: Returns calculated KPIs
- `by_categoria()`: Groups data by category
- `histogram()`: Generates histogram data
- `scatter()`: Creates scatter plot samples

### EDA Service (`app/services/eda.py`)

- **Exploratory Data Analysis**: Statistical summaries
- **Data Visualization**: Chart data preparation
- **Engine Integration**: SQL query optimization
- **DataFrame Operations**: Pandas integration

### Cloud Services

#### DynamoDB Service (`app/services/dynamodb.py`)

- **Query Builder**: Flexible query construction
- **Pagination**: Automatic result pagination
- **Error Handling**: Comprehensive error management
- **Decimal Support**: Maintains decimal precision
- **Projection**: Field selection for performance
- **Filtering**: Advanced filtering capabilities

#### Cloud Uploader (`app/services/cloud_uploader.py`)

- **Data Migration**: MySQL to DynamoDB transfer
- **Batch Processing**: Efficient batch uploads
- **Data Transformation**: Format conversion for DynamoDB
- **Error Recovery**: Detailed error logging

## 📊 Data Models

### User Model (`app/models/entities/users.py`)

```python
class User(UserMixin, db.Model):
    id: int (Primary Key)
    first_name: str(100)
    last_name: str(100)
    user: str(50) (Unique)
    password: str(500) (Hashed)
    profile: str(30)
    email: str(100)
    active: str(3)
    type_id: str(10)
    end_date: Date
    failed_login_attempts: int (Default: 0)
    last_failed_login_at: DateTime
```

### Clients Model (`app/models/clientes.py`)

```python
class Clientes(db.Model):
    id: int (Primary Key, Auto-increment)
    documento: BigInteger
    tipo_doc: SmallInteger
    categoria: str(255)
    mnt_trx_mm: Numeric(22,17)
    num_trx: Integer
    pct_mnt_tot: Numeric(18,17)
    pct_num_trx_tot: Numeric(18,17)
```

## ⚙️ Configuration

### Environment Variables

```bash
# Application
ENV=development|production
SECRET_KEY=your-secret-key

# Database
MYSQL_USER=username
MYSQL_PASSWORD=password
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=database_name

# AWS
DYNAMODB_TABLE=ClientesTable
AWS_REGION=us-east-2
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret

# Caching
REDIS_URL=redis://localhost:6379

# Logging
LOG_LEVEL=INFO|DEBUG|WARNING|ERROR
```

### Database Configuration

- **MySQL**: Primary relational database
- **Connection Pooling**: SQLAlchemy with PyMySQL
- **Charset**: UTF8MB4 for full Unicode support
- **Bind Keys**: Multiple database support

### DynamoDB Configuration

- **Region**: US-East-2 (configurable)
- **Table**: ClientesTable (configurable)
- **Indexes**: documento-index for client lookups
- **Capacity**: On-demand billing mode

## 🔐 Security Features

### Authentication & Authorization

- **Flask-Login**: Session management
- **Password Hashing**: Werkzeug secure hashing
- **JWT Tokens**: API authentication
- **Rate Limiting**: Flask-Limiter protection
- **Account Lockout**: Brute force protection

### CSRF Protection

- **Flask-WTF**: CSRF token validation
- **Automatic Headers**: X-CSRF-Token in responses
- **API Exemptions**: Selective CSRF bypass

### Session Security

- **HTTP Only Cookies**: XSS protection
- **Secure Cookies**: HTTPS enforcement
- **SameSite**: CSRF mitigation
- **Session Timeout**: 20-minute expiration

### Input Validation

- **WTForms**: Form validation
- **SQL Injection**: Parameterized queries
- **Data Sanitization**: Input cleaning

## 💾 Caching Strategy

### Redis Cache

- **Flask-Caching**: Centralized cache management
- **Memoization**: Function result caching
- **Query String**: URL parameter caching
- **TTL Management**: Configurable timeouts

### Cache Layers

1. **Database Queries**: 1-hour cache for static data
2. **Analytics**: 30-minute cache for computed results
3. **API Responses**: 1-hour cache for expensive operations
4. **EDA Results**: 1-hour cache for analysis data

### Cache Keys

- Function-based automatic key generation
- Query parameter inclusion
- Environment-specific prefixes

## 🚀 Deployment

### Docker Configuration

```dockerfile
FROM python:3.12-slim
# MySQL client and build tools
RUN apt-get update && apt-get install -y \
    gcc pkg-config default-libmysqlclient-dev
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "index:app", "-b", "0.0.0.0:8050"]
```

### Gunicorn Configuration (`gunicorn_config.py`)

```python
bind = "0.0.0.0:8050"
workers = 2
```

### Production Deployment

1. **Container Orchestration**: Docker/Kubernetes
2. **Load Balancing**: Application Load Balancer
3. **Auto Scaling**: Based on CPU/memory metrics
4. **Health Checks**: Application health endpoints
5. **Monitoring**: CloudWatch integration

## 💻 Development Setup

### Prerequisites

- Python 3.12+
- MySQL 8.0+
- Redis (optional, for caching)
- AWS CLI (for DynamoDB)

### Installation

```bash
# Clone repository
git clone <repository-url>
cd flask-analytics-app

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your configuration

# Initialize database
flask db init
flask db migrate
flask db upgrade

# Run development server
python index.py
```

### Development Environment

- **Debug Mode**: Enabled in development
- **Hot Reload**: Automatic code reloading
- **Detailed Logging**: Debug-level logging
- **Local Database**: MySQL development instance

## 📚 API Documentation

### Authentication

All API endpoints require authentication except login. Use JWT tokens in the Authorization header:

```http
Authorization: Bearer <jwt-token>
```

### Response Format

```json
{
    "status": "success|error|warning",
    "data": {}, 
    "message": "Optional message"
}
```

### Error Codes

- **200**: Success
- **400**: Bad Request
- **401**: Unauthorized
- **404**: Not Found
- **429**: Rate Limited
- **500**: Internal Server Error

### Sample Requests

#### Get KPIs

```bash
curl -X GET http://localhost:8050/api/data/dashboard/kpis \
  -H "Authorization: Bearer <token>"
```

#### Get Client Data

```bash
curl -X GET http://localhost:8050/api/data/cliente/12345678 \
  -H "Authorization: Bearer <token>"
```

#### Upload Clients

```bash
curl -X POST http://localhost:8050/api/data/upload_clients \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json"
```

## 📊 Monitoring & Logging

### Logging Configuration

- **Structured Logging**: JSON format for production
- **Log Levels**: DEBUG, INFO, WARNING, ERROR
- **Log Rotation**: Size-based rotation
- **Centralized Logging**: CloudWatch integration

### Metrics & Monitoring

- **Application Metrics**: Request/response times
- **Database Metrics**: Connection pool, query performance
- **Cache Metrics**: Hit ratios, memory usage
- **Error Tracking**: Exception monitoring

## 🔄 Data Flow

### Client Data Pipeline

1. **Source**: MySQL database (clientes_raw table)
2. **Processing**: LocalDataLoader with decimal precision
3. **Caching**: Redis cache with 1-hour TTL
4. **Cloud Sync**: DynamoDB upload via CloudUploader
5. **Analytics**: Real-time analysis via CloudAnalyticsService

### Request Flow

1. **Client Request**: Web browser or API client
2. **Authentication**: Session/JWT validation
3. **Route Handler**: Blueprint routing
4. **Service Layer**: Business logic processing
5. **Data Access**: Database/cache queries
6. **Response**: JSON/HTML response

## 🛠️ Troubleshooting

### Common Issues

1. **Database Connection**: Check MySQL credentials and connectivity
2. **DynamoDB Access**: Verify AWS credentials and table permissions
3. **Cache Issues**: Redis connection and memory limits
4. **High Memory Usage**: Large dataset processing - consider pagination
5. **Performance**: Enable caching and check database indexes

### Debug Commands

```bash
# Check database connection
flask shell -c "from app.utils.db import db; print(db.engine.execute('SELECT 1').fetchone())"

# Clear cache
flask shell -c "from app.utils.caching import cache; cache.clear()"

# Test DynamoDB
flask shell -c "from app.services.dynamodb import DynamoDBService; print(DynamoDBService.run_query(allow_scan=True, global_limit=1))"
```

This comprehensive documentation provides a complete overview of the Flask Data Analytics Application, covering all major components, configurations, and operational aspects.
