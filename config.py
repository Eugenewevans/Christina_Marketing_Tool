import os
from dotenv import load_dotenv

load_dotenv()

# Database Configuration
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://user:password@localhost:5432/marketing_personas')

# OpenAI Configuration
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

# Stripe Configuration
STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY')
STRIPE_PUBLISHABLE_KEY = os.getenv('STRIPE_PUBLISHABLE_KEY')
STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET')

# AWS S3 Configuration
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
AWS_S3_BUCKET = os.getenv('AWS_S3_BUCKET', 'marketing-personas-storage')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')

# JWT Configuration
JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_ACCESS_TOKEN_EXPIRE_HOURS = 24

# App Configuration
APP_NAME = "Marketing Persona AI"
APP_VERSION = "1.0.0"
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

# Subscription Plans
PLANS = {
    'free': {
        'name': 'Free Trial',
        'max_personas': 2,
        'max_file_size_mb': 1,
        'max_rows': 1000,
        'price': 0
    },
    'pro': {
        'name': 'Professional',
        'max_personas': -1,  # Unlimited
        'max_file_size_mb': 50,
        'max_rows': 100000,
        'price': 29.99
    }
}

# File Upload Configuration
MAX_FILE_SIZE_MB = 50
ALLOWED_EXTENSIONS = {'.csv', '.xlsx', '.xls'}

# Email Configuration
SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USERNAME = os.getenv('SMTP_USERNAME')
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')
FROM_EMAIL = os.getenv('FROM_EMAIL', 'noreply@marketingpersonaai.com')

# Security Configuration
BCRYPT_ROUNDS = 12
SESSION_TIMEOUT_HOURS = 24

# Privacy Configuration
DATA_RETENTION_DAYS = 365
ANONYMIZATION_DELAY_DAYS = 30 