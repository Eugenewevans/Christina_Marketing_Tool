from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Float, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime, timedelta
import uuid

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    company = Column(String(200))
    signup_date = Column(DateTime, default=func.now())
    plan_type = Column(String(50), default='free')
    verified = Column(Boolean, default=False)
    verification_token = Column(String(255))
    reset_token = Column(String(255))
    reset_token_expires = Column(DateTime)
    last_login = Column(DateTime)
    deleted_at = Column(DateTime)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Privacy settings
    consent_marketing = Column(Boolean, default=False)
    consent_analytics = Column(Boolean, default=False)
    gdpr_consent_date = Column(DateTime)
    
    # Relationships
    uploads = relationship("Upload", back_populates="user")
    personas = relationship("Persona", back_populates="user")
    payments = relationship("Payment", back_populates="user")

class Upload(Base):
    __tablename__ = 'uploads'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500))
    file_size = Column(Integer)
    upload_date = Column(DateTime, default=func.now())
    data_rows_count = Column(Integer)
    columns_detected = Column(JSON)
    cleaned_flag = Column(Boolean, default=False)
    processing_status = Column(String(50), default='uploaded')  # uploaded, processing, completed, failed
    error_message = Column(Text)
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="uploads")
    personas = relationship("Persona", back_populates="upload")

class Persona(Base):
    __tablename__ = 'personas'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    upload_id = Column(String, ForeignKey('uploads.id'), nullable=False)
    persona_index = Column(Integer, nullable=False)  # 1, 2, 3, etc. for multiple personas from same upload
    
    # Persona data
    persona_name = Column(String(200))
    persona_json = Column(JSON)  # Full persona data structure
    generation_prompt = Column(Text)
    
    # File exports
    pdf_path = Column(String(500))
    json_path = Column(String(500))
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    generation_time_seconds = Column(Float)
    
    # Relationships
    user = relationship("User", back_populates="personas")
    upload = relationship("Upload", back_populates="personas")

class Payment(Base):
    __tablename__ = 'payments'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    stripe_customer_id = Column(String(255))
    stripe_subscription_id = Column(String(255))
    stripe_payment_intent_id = Column(String(255))
    
    plan_type = Column(String(50), nullable=False)
    amount = Column(Float)
    currency = Column(String(3), default='USD')
    status = Column(String(50))  # active, canceled, past_due, incomplete, etc.
    
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    trial_end = Column(DateTime)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="payments")

class DataRequest(Base):
    __tablename__ = 'data_requests'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey('users.id'), nullable=False)
    request_type = Column(String(50), nullable=False)  # export, delete
    status = Column(String(50), default='pending')  # pending, processing, completed, failed
    
    # Export/delete details
    data_types = Column(JSON)  # List of data types to export/delete
    export_file_path = Column(String(500))
    
    requested_at = Column(DateTime, default=func.now())
    completed_at = Column(DateTime)
    expires_at = Column(DateTime, default=lambda: datetime.utcnow() + timedelta(days=30))

class AuditLog(Base):
    __tablename__ = 'audit_logs'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey('users.id'))
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50))
    resource_id = Column(String)
    details = Column(JSON)
    ip_address = Column(String(45))
    user_agent = Column(Text)
    created_at = Column(DateTime, default=func.now()) 