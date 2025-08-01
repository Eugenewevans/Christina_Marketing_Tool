import stripe
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

import config
from database.models import Payment, User
from database.connection import get_db_session
from services.auth import AuthService

# Configure Stripe
stripe.api_key = config.STRIPE_SECRET_KEY

class SubscriptionService:
    
    @staticmethod
    def create_stripe_customer(user_id: str, email: str, name: str = None) -> Optional[str]:
        """Create a Stripe customer"""
        
        try:
            if not config.STRIPE_SECRET_KEY:
                print("Stripe not configured")
                return None
            
            customer = stripe.Customer.create(
                email=email,
                name=name,
                metadata={'user_id': user_id}
            )
            
            return customer.id
            
        except stripe.error.StripeError as e:
            print(f"Stripe error creating customer: {e}")
            return None
        except Exception as e:
            print(f"Error creating Stripe customer: {e}")
            return None
    
    @staticmethod
    def create_subscription(
        user_id: str, 
        plan_type: str, 
        payment_method_id: str = None
    ) -> Optional[Dict[str, Any]]:
        """Create a subscription for a user"""
        
        try:
            if plan_type not in config.PLANS:
                return None
            
            if not config.STRIPE_SECRET_KEY:
                # Mock subscription for development
                return SubscriptionService.create_mock_subscription(user_id, plan_type)
            
            db = get_db_session()
            user = db.query(User).filter(User.id == user_id).first()
            
            if not user:
                db.close()
                return None
            
            # Create or get Stripe customer
            customer_id = SubscriptionService.get_or_create_customer(user)
            
            if not customer_id:
                db.close()
                return None
            
            # Create subscription in Stripe
            plan_info = config.PLANS[plan_type]
            
            subscription = stripe.Subscription.create(
                customer=customer_id,
                items=[{
                    'price_data': {
                        'currency': 'usd',
                        'recurring': {'interval': 'month'},
                        'product_data': {'name': plan_info['name']},
                        'unit_amount': int(plan_info['price'] * 100)  # Convert to cents
                    }
                }],
                payment_behavior='default_incomplete',
                payment_settings={'save_default_payment_method': 'on_subscription'},
                expand=['latest_invoice.payment_intent'],
                metadata={'user_id': user_id, 'plan_type': plan_type}
            )
            
            # Save payment record
            payment = Payment(
                user_id=user_id,
                stripe_customer_id=customer_id,
                stripe_subscription_id=subscription.id,
                plan_type=plan_type,
                amount=plan_info['price'],
                currency='USD',
                status=subscription.status,
                start_date=datetime.now(),
                end_date=datetime.now() + timedelta(days=30)
            )
            
            db.add(payment)
            
            # Update user plan
            user.plan_type = plan_type
            
            db.commit()
            db.close()
            
            return {
                'subscription_id': subscription.id,
                'client_secret': subscription.latest_invoice.payment_intent.client_secret,
                'status': subscription.status
            }
            
        except stripe.error.StripeError as e:
            print(f"Stripe error creating subscription: {e}")
            return None
        except Exception as e:
            print(f"Error creating subscription: {e}")
            return None
    
    @staticmethod
    def get_or_create_customer(user: User) -> Optional[str]:
        """Get existing Stripe customer or create new one"""
        
        try:
            # Check if user already has a Stripe customer ID
            db = get_db_session()
            existing_payment = db.query(Payment).filter(
                Payment.user_id == user.id,
                Payment.stripe_customer_id.isnot(None)
            ).first()
            
            if existing_payment and existing_payment.stripe_customer_id:
                db.close()
                return existing_payment.stripe_customer_id
            
            # Create new customer
            customer_name = f"{user.first_name or ''} {user.last_name or ''}".strip()
            customer_id = SubscriptionService.create_stripe_customer(
                user.id, 
                user.email, 
                customer_name or None
            )
            
            db.close()
            return customer_id
            
        except Exception as e:
            print(f"Error getting/creating customer: {e}")
            return None
    
    @staticmethod
    def cancel_subscription(user_id: str) -> bool:
        """Cancel user's subscription"""
        
        try:
            if not config.STRIPE_SECRET_KEY:
                # Mock cancellation
                return SubscriptionService.cancel_mock_subscription(user_id)
            
            db = get_db_session()
            
            # Get active payment
            payment = db.query(Payment).filter(
                Payment.user_id == user_id,
                Payment.status == 'active'
            ).first()
            
            if not payment or not payment.stripe_subscription_id:
                db.close()
                return False
            
            # Cancel in Stripe
            stripe.Subscription.modify(
                payment.stripe_subscription_id,
                cancel_at_period_end=True
            )
            
            # Update payment status
            payment.status = 'canceled'
            
            # Revert user to free plan at end of billing period
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user.plan_type = 'free'
            
            db.commit()
            db.close()
            
            return True
            
        except stripe.error.StripeError as e:
            print(f"Stripe error canceling subscription: {e}")
            return False
        except Exception as e:
            print(f"Error canceling subscription: {e}")
            return False
    
    @staticmethod
    def handle_webhook(payload: str, sig_header: str) -> bool:
        """Handle Stripe webhook events"""
        
        try:
            if not config.STRIPE_WEBHOOK_SECRET:
                return False
            
            event = stripe.Webhook.construct_event(
                payload, sig_header, config.STRIPE_WEBHOOK_SECRET
            )
            
            # Handle different event types
            if event['type'] == 'invoice.payment_succeeded':
                SubscriptionService.handle_payment_succeeded(event['data']['object'])
            
            elif event['type'] == 'invoice.payment_failed':
                SubscriptionService.handle_payment_failed(event['data']['object'])
            
            elif event['type'] == 'customer.subscription.deleted':
                SubscriptionService.handle_subscription_deleted(event['data']['object'])
            
            elif event['type'] == 'customer.subscription.updated':
                SubscriptionService.handle_subscription_updated(event['data']['object'])
            
            return True
            
        except ValueError as e:
            print(f"Invalid payload: {e}")
            return False
        except stripe.error.SignatureVerificationError as e:
            print(f"Invalid signature: {e}")
            return False
        except Exception as e:
            print(f"Error handling webhook: {e}")
            return False
    
    @staticmethod
    def handle_payment_succeeded(invoice: Dict[str, Any]):
        """Handle successful payment"""
        
        try:
            subscription_id = invoice.get('subscription')
            if not subscription_id:
                return
            
            db = get_db_session()
            
            payment = db.query(Payment).filter(
                Payment.stripe_subscription_id == subscription_id
            ).first()
            
            if payment:
                payment.status = 'active'
                payment.end_date = datetime.now() + timedelta(days=30)
                
                # Ensure user has correct plan
                user = db.query(User).filter(User.id == payment.user_id).first()
                if user:
                    user.plan_type = payment.plan_type
                
                db.commit()
            
            db.close()
            
        except Exception as e:
            print(f"Error handling payment succeeded: {e}")
    
    @staticmethod
    def handle_payment_failed(invoice: Dict[str, Any]):
        """Handle failed payment"""
        
        try:
            subscription_id = invoice.get('subscription')
            if not subscription_id:
                return
            
            db = get_db_session()
            
            payment = db.query(Payment).filter(
                Payment.stripe_subscription_id == subscription_id
            ).first()
            
            if payment:
                payment.status = 'past_due'
                
                # Send notification email or take other actions
                
                db.commit()
            
            db.close()
            
        except Exception as e:
            print(f"Error handling payment failed: {e}")
    
    @staticmethod
    def handle_subscription_deleted(subscription: Dict[str, Any]):
        """Handle subscription deletion"""
        
        try:
            subscription_id = subscription.get('id')
            if not subscription_id:
                return
            
            db = get_db_session()
            
            payment = db.query(Payment).filter(
                Payment.stripe_subscription_id == subscription_id
            ).first()
            
            if payment:
                payment.status = 'canceled'
                
                # Revert user to free plan
                user = db.query(User).filter(User.id == payment.user_id).first()
                if user:
                    user.plan_type = 'free'
                
                db.commit()
            
            db.close()
            
        except Exception as e:
            print(f"Error handling subscription deleted: {e}")
    
    @staticmethod
    def handle_subscription_updated(subscription: Dict[str, Any]):
        """Handle subscription updates"""
        
        try:
            subscription_id = subscription.get('id')
            status = subscription.get('status')
            
            if not subscription_id:
                return
            
            db = get_db_session()
            
            payment = db.query(Payment).filter(
                Payment.stripe_subscription_id == subscription_id
            ).first()
            
            if payment:
                payment.status = status
                db.commit()
            
            db.close()
            
        except Exception as e:
            print(f"Error handling subscription updated: {e}")
    
    @staticmethod
    def get_user_subscription_status(user_id: str) -> Dict[str, Any]:
        """Get user's current subscription status"""
        
        try:
            db = get_db_session()
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                db.close()
                return {'status': 'not_found'}
            
            # Get latest payment
            payment = db.query(Payment).filter(
                Payment.user_id == user_id
            ).order_by(Payment.created_at.desc()).first()
            
            plan_info = config.PLANS.get(user.plan_type, config.PLANS['free'])
            
            result = {
                'user_plan': user.plan_type,
                'plan_name': plan_info['name'],
                'plan_price': plan_info['price'],
                'status': 'free' if user.plan_type == 'free' else (payment.status if payment else 'unknown'),
                'subscription_id': payment.stripe_subscription_id if payment else None,
                'end_date': payment.end_date.isoformat() if payment and payment.end_date else None,
                'limits': {
                    'max_personas': plan_info['max_personas'],
                    'max_file_size_mb': plan_info['max_file_size_mb'],
                    'max_rows': plan_info['max_rows']
                }
            }
            
            db.close()
            return result
            
        except Exception as e:
            print(f"Error getting subscription status: {e}")
            return {'status': 'error'}
    
    @staticmethod
    def create_mock_subscription(user_id: str, plan_type: str) -> Dict[str, Any]:
        """Create mock subscription for development"""
        
        try:
            db = get_db_session()
            
            plan_info = config.PLANS[plan_type]
            
            # Create mock payment record
            payment = Payment(
                user_id=user_id,
                stripe_customer_id=f"mock_customer_{user_id}",
                stripe_subscription_id=f"mock_sub_{user_id}_{datetime.now().timestamp()}",
                plan_type=plan_type,
                amount=plan_info['price'],
                currency='USD',
                status='active',
                start_date=datetime.now(),
                end_date=datetime.now() + timedelta(days=30)
            )
            
            db.add(payment)
            
            # Update user plan
            AuthService.update_user_plan(user_id, plan_type)
            
            db.commit()
            db.close()
            
            return {
                'subscription_id': payment.stripe_subscription_id,
                'client_secret': 'mock_client_secret',
                'status': 'active'
            }
            
        except Exception as e:
            print(f"Error creating mock subscription: {e}")
            return None
    
    @staticmethod
    def cancel_mock_subscription(user_id: str) -> bool:
        """Cancel mock subscription for development"""
        
        try:
            db = get_db_session()
            
            # Update payment status
            payment = db.query(Payment).filter(
                Payment.user_id == user_id,
                Payment.status == 'active'
            ).first()
            
            if payment:
                payment.status = 'canceled'
            
            # Revert user to free plan
            AuthService.update_user_plan(user_id, 'free')
            
            db.commit()
            db.close()
            
            return True
            
        except Exception as e:
            print(f"Error canceling mock subscription: {e}")
            return False
    
    @staticmethod
    def check_usage_limits(user_id: str) -> Dict[str, Any]:
        """Check current usage against plan limits"""
        
        try:
            db = get_db_session()
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                db.close()
                return {'valid': False, 'error': 'User not found'}
            
            plan_limits = config.PLANS[user.plan_type]
            
            # Count current usage
            from database.models import Upload, Persona
            
            uploads_count = db.query(Upload).filter(Upload.user_id == user_id).count()
            personas_count = db.query(Persona).filter(Persona.user_id == user_id).count()
            
            # Check limits
            result = {
                'valid': True,
                'plan_type': user.plan_type,
                'usage': {
                    'personas': personas_count,
                    'uploads': uploads_count
                },
                'limits': {
                    'max_personas': plan_limits['max_personas'],
                    'max_file_size_mb': plan_limits['max_file_size_mb'],
                    'max_rows': plan_limits['max_rows']
                },
                'can_create_persona': True,
                'can_upload_file': True
            }
            
            # Check persona limit
            if plan_limits['max_personas'] != -1 and personas_count >= plan_limits['max_personas']:
                result['can_create_persona'] = False
                result['valid'] = False
                result['error'] = f"Persona limit reached ({plan_limits['max_personas']})"
            
            db.close()
            return result
            
        except Exception as e:
            print(f"Error checking usage limits: {e}")
            return {'valid': False, 'error': 'Error checking limits'} 