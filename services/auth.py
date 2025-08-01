import bcrypt
import jwt
import uuid
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any

import config
from database.models import User, AuditLog
from database.connection import get_db_session

class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    @staticmethod
    def create_jwt_token(user_id: str, email: str) -> str:
        """Create JWT access token"""
        payload = {
            'user_id': user_id,
            'email': email,
            'exp': datetime.utcnow() + timedelta(hours=config.JWT_ACCESS_TOKEN_EXPIRE_HOURS),
            'iat': datetime.utcnow()
        }
        return jwt.encode(payload, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM)
    
    @staticmethod
    def verify_jwt_token(token: str) -> Optional[Dict[str, Any]]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    @staticmethod
    def create_user(
        email: str, 
        password: str, 
        first_name: str = None, 
        last_name: str = None,
        company: str = None,
        consent_marketing: bool = False,
        consent_analytics: bool = False
    ) -> Optional[User]:
        """Create new user account"""
        db = get_db_session()
        try:
            # Check if user already exists
            existing_user = db.query(User).filter(User.email == email.lower()).first()
            if existing_user:
                return None
            
            # Create verification token
            verification_token = str(uuid.uuid4())
            
            # Create new user
            user = User(
                email=email.lower(),
                password_hash=AuthService.hash_password(password),
                first_name=first_name,
                last_name=last_name,
                company=company,
                verification_token=verification_token,
                consent_marketing=consent_marketing,
                consent_analytics=consent_analytics,
                gdpr_consent_date=datetime.utcnow() if (consent_marketing or consent_analytics) else None
            )
            
            db.add(user)
            db.commit()
            db.refresh(user)
            
            # Send verification email
            AuthService.send_verification_email(user.email, verification_token)
            
            # Log action
            AuthService.log_action(user.id, 'user_created', 'user', user.id, db)
            
            return user
            
        except Exception as e:
            db.rollback()
            print(f"Error creating user: {e}")
            return None
        finally:
            db.close()
    
    @staticmethod
    def authenticate_user(email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password"""
        db = get_db_session()
        try:
            user = db.query(User).filter(
                User.email == email.lower(),
                User.deleted_at.is_(None)
            ).first()
            
            if user and AuthService.verify_password(password, user.password_hash):
                # Update last login
                user.last_login = datetime.utcnow()
                db.commit()
                
                # Log action
                AuthService.log_action(user.id, 'user_login', 'user', user.id, db)
                
                return user
            
            return None
            
        except Exception as e:
            print(f"Error authenticating user: {e}")
            return None
        finally:
            db.close()
    
    @staticmethod
    def verify_email(token: str) -> bool:
        """Verify email with verification token"""
        db = get_db_session()
        try:
            user = db.query(User).filter(User.verification_token == token).first()
            if user:
                user.verified = True
                user.verification_token = None
                db.commit()
                
                # Log action
                AuthService.log_action(user.id, 'email_verified', 'user', user.id, db)
                
                return True
            return False
            
        except Exception as e:
            db.rollback()
            print(f"Error verifying email: {e}")
            return False
        finally:
            db.close()
    
    @staticmethod
    def initiate_password_reset(email: str) -> bool:
        """Initiate password reset process"""
        db = get_db_session()
        try:
            user = db.query(User).filter(
                User.email == email.lower(),
                User.deleted_at.is_(None)
            ).first()
            
            if user:
                # Generate reset token
                reset_token = str(uuid.uuid4())
                user.reset_token = reset_token
                user.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
                db.commit()
                
                # Send reset email
                AuthService.send_password_reset_email(user.email, reset_token)
                
                # Log action
                AuthService.log_action(user.id, 'password_reset_requested', 'user', user.id, db)
                
                return True
            
            return False
            
        except Exception as e:
            db.rollback()
            print(f"Error initiating password reset: {e}")
            return False
        finally:
            db.close()
    
    @staticmethod
    def reset_password(token: str, new_password: str) -> bool:
        """Reset password with reset token"""
        db = get_db_session()
        try:
            user = db.query(User).filter(
                User.reset_token == token,
                User.reset_token_expires > datetime.utcnow(),
                User.deleted_at.is_(None)
            ).first()
            
            if user:
                user.password_hash = AuthService.hash_password(new_password)
                user.reset_token = None
                user.reset_token_expires = None
                db.commit()
                
                # Log action
                AuthService.log_action(user.id, 'password_reset_completed', 'user', user.id, db)
                
                return True
            
            return False
            
        except Exception as e:
            db.rollback()
            print(f"Error resetting password: {e}")
            return False
        finally:
            db.close()
    
    @staticmethod
    def get_user_by_id(user_id: str) -> Optional[User]:
        """Get user by ID"""
        db = get_db_session()
        try:
            return db.query(User).filter(
                User.id == user_id,
                User.deleted_at.is_(None)
            ).first()
        finally:
            db.close()
    
    @staticmethod
    def send_verification_email(email: str, token: str):
        """Send email verification email"""
        try:
            if not config.SMTP_USERNAME:
                print("SMTP not configured, skipping email verification")
                return
            
            msg = MIMEMultipart()
            msg['From'] = config.FROM_EMAIL
            msg['To'] = email
            msg['Subject'] = f"Verify your {config.APP_NAME} account"
            
            verification_url = f"http://localhost:8501/verify?token={token}"
            
            body = f"""
            Welcome to {config.APP_NAME}!
            
            Please click the link below to verify your email address:
            {verification_url}
            
            If you didn't create an account, please ignore this email.
            
            Best regards,
            The {config.APP_NAME} Team
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT)
            server.starttls()
            server.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
            server.send_message(msg)
            server.quit()
            
        except Exception as e:
            print(f"Error sending verification email: {e}")
    
    @staticmethod
    def send_password_reset_email(email: str, token: str):
        """Send password reset email"""
        try:
            if not config.SMTP_USERNAME:
                print("SMTP not configured, skipping password reset email")
                return
            
            msg = MIMEMultipart()
            msg['From'] = config.FROM_EMAIL
            msg['To'] = email
            msg['Subject'] = f"Reset your {config.APP_NAME} password"
            
            reset_url = f"http://localhost:8501/reset-password?token={token}"
            
            body = f"""
            You requested a password reset for your {config.APP_NAME} account.
            
            Please click the link below to reset your password:
            {reset_url}
            
            This link will expire in 1 hour.
            
            If you didn't request this reset, please ignore this email.
            
            Best regards,
            The {config.APP_NAME} Team
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT)
            server.starttls()
            server.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
            server.send_message(msg)
            server.quit()
            
        except Exception as e:
            print(f"Error sending password reset email: {e}")
    
    @staticmethod
    def log_action(user_id: str, action: str, resource_type: str, resource_id: str, db: Session):
        """Log user action for audit purposes"""
        try:
            log_entry = AuditLog(
                user_id=user_id,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id
            )
            db.add(log_entry)
            db.commit()
        except Exception as e:
            print(f"Error logging action: {e}")
    
    @staticmethod
    def update_user_plan(user_id: str, plan_type: str) -> bool:
        """Update user subscription plan"""
        db = get_db_session()
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user.plan_type = plan_type
                db.commit()
                
                # Log action
                AuthService.log_action(user_id, 'plan_updated', 'user', user_id, db)
                
                return True
            return False
            
        except Exception as e:
            db.rollback()
            print(f"Error updating user plan: {e}")
            return False
        finally:
            db.close() 