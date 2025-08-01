# 🎯 Marketing Persona AI - MVP

An AI-powered web application for automatically generating customer personas from uploaded data. Built with Streamlit and powered by OpenAI GPT-4.

## 🌟 Features

### Core Functionality
- **Data Upload**: Support for CSV/XLSX files with customer data
- **AI Persona Generation**: Automatically generate 3-5 detailed customer personas using GPT-4
- **Beautiful UI**: Clean, modern interface built with Streamlit
- **Export Options**: Download personas as PDF or JSON

### User Management
- **Authentication**: Secure signup/login with email verification
- **Subscription Plans**: Free trial and paid Professional plan
- **Usage Limits**: Plan-based restrictions on file size, rows, and personas

### Privacy & Compliance
- **GDPR/CCPA Ready**: Data export, deletion, and consent management
- **Secure Storage**: Encrypted data at rest, HTTPS in transit
- **Audit Logging**: Complete activity tracking

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL database
- OpenAI API key

### Local Development Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd marketing-persona-ai
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Set up database**
```bash
# Using Docker Compose (recommended)
docker-compose up -d db

# Or install PostgreSQL locally and create database
createdb marketing_personas
```

5. **Initialize database tables**
```bash
python -c "from database.connection import init_database; init_database()"
```

6. **Run the application**
```bash
streamlit run app.py
```

Visit `http://localhost:8501` to access the application.

### Docker Setup

1. **Using Docker Compose (recommended)**
```bash
# Copy environment file
cp .env.example .env
# Edit .env with your configuration

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f app
```

2. **Build and run manually**
```bash
docker build -t marketing-persona-ai .
docker run -p 8501:8501 marketing-persona-ai
```

## 📋 Configuration

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@localhost:5432/db` |
| `OPENAI_API_KEY` | OpenAI API key for GPT-4 | `sk-...` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `STRIPE_SECRET_KEY` | Stripe secret key for billing | None |
| `AWS_ACCESS_KEY_ID` | AWS access key for S3 storage | None |
| `JWT_SECRET_KEY` | Secret for JWT tokens | Auto-generated |
| `SMTP_USERNAME` | Email server username | None |

## 🏗️ Architecture

### Tech Stack
- **Frontend**: Streamlit (Python web framework)
- **Backend**: Python with SQLAlchemy ORM
- **Database**: PostgreSQL
- **AI**: OpenAI GPT-4 API
- **Authentication**: JWT tokens with bcrypt hashing
- **File Storage**: Local filesystem (S3 support available)
- **Billing**: Stripe integration

### Project Structure
```
marketing-persona-ai/
├── app.py                 # Main Streamlit application
├── config.py             # Configuration and settings
├── requirements.txt      # Python dependencies
├── database/
│   ├── models.py         # SQLAlchemy database models
│   └── connection.py     # Database connection management
├── services/
│   ├── auth.py           # Authentication service
│   ├── data_processor.py # Data upload and processing
│   ├── persona_generator.py # AI persona generation
│   ├── export_service.py # PDF/JSON export functionality
│   └── subscription_service.py # Stripe billing integration
├── uploads/              # Uploaded files storage
├── exports/              # Generated export files
└── docker-compose.yml    # Docker services configuration
```

## 📊 Database Schema

### Core Tables
- **users**: User accounts and preferences
- **uploads**: File upload metadata
- **personas**: Generated persona data
- **payments**: Subscription and billing records
- **audit_logs**: Activity tracking for compliance

## 🎯 Usage Guide

### 1. Account Setup
1. Sign up with email and password
2. Verify email address
3. Choose subscription plan (Free trial or Professional)

### 2. Upload Data
1. Prepare CSV/XLSX file with customer data
2. Include columns like: age, gender, location, income, preferences, behaviors
3. Upload file (respects plan limits)
4. Review data preview and column analysis

### 3. Generate Personas
1. Consent to data processing
2. Select number of personas (1-5)
3. Click "Generate Personas"
4. Review generated persona profiles

### 4. Export & Use
1. View detailed persona cards
2. Export as PDF for presentations
3. Download JSON for integration
4. Use insights for marketing campaigns

## 🔧 Development

### Adding New Features
1. Create feature branch
2. Add tests for new functionality
3. Update documentation
4. Submit pull request

### Database Migrations
```bash
# Create new migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head
```

### Testing
```bash
# Run tests
python -m pytest tests/

# Run with coverage
python -m pytest --cov=. tests/
```

## 🚀 Deployment

### Streamlit Cloud
1. Connect GitHub repository
2. Set environment variables in Streamlit Cloud dashboard
3. Deploy automatically on push

### AWS/GCP
1. Build Docker image
2. Push to container registry
3. Deploy to ECS/Cloud Run
4. Configure load balancer and SSL

### Environment-Specific Settings
- **Development**: DEBUG=True, local database
- **Staging**: Similar to production, test data
- **Production**: DEBUG=False, managed database, HTTPS

## 🔒 Security

### Authentication
- Bcrypt password hashing (12 rounds)
- JWT tokens with configurable expiration
- Email verification required

### Data Protection
- HTTPS enforcement in production
- Environment variable secrets
- SQL injection prevention via ORM
- File upload validation

### Privacy Compliance
- GDPR/CCPA data export/deletion
- User consent tracking
- Activity audit logging
- Data retention policies

## 📈 Subscription Plans

### Free Trial
- 2 personas maximum
- 1 MB file size limit
- 1,000 rows maximum
- Basic features

### Professional ($29.99/month)
- Unlimited personas
- 50 MB file size limit
- 100,000 rows maximum
- Priority support
- Advanced export options

## 🐛 Troubleshooting

### Common Issues

**Database Connection Errors**
```bash
# Check database is running
docker-compose ps db

# Reset database
docker-compose down -v
docker-compose up -d db
```

**OpenAI API Errors**
- Verify API key is correct
- Check API quota and billing
- Monitor rate limits

**File Upload Issues**
- Check file format (CSV/XLSX only)
- Verify file size within limits
- Ensure proper encoding (UTF-8)

### Logs and Monitoring
```bash
# View application logs
docker-compose logs -f app

# Database logs
docker-compose logs -f db

# Check health status
curl http://localhost:8501/_stcore/health
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

- **Documentation**: See this README and inline code comments
- **Issues**: Create GitHub issue for bugs
- **Feature Requests**: Open GitHub discussion
- **Email**: support@marketingpersonaai.com

## 🗺️ Roadmap

### Phase 1 (Current MVP)
- ✅ Core persona generation
- ✅ User authentication
- ✅ Basic subscription billing
- ✅ Export functionality

### Phase 2 (Planned)
- 🔲 API integrations (HubSpot, Shopify)
- 🔲 Team collaboration features
- 🔲 Advanced analytics dashboard
- 🔲 Custom persona templates

### Phase 3 (Future)
- 🔲 Multi-language support
- 🔲 Advanced AI models
- 🔲 Integration marketplace
- 🔲 White-label solutions 