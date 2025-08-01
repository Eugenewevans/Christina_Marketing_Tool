from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
import json
import os
from typing import Dict, Any, Optional
from datetime import datetime
import boto3
from botocore.exceptions import ClientError

import config

class ExportService:
    
    @staticmethod
    def export_persona_to_pdf(persona_data: Dict[str, Any], filename: str = None) -> Optional[str]:
        """Export persona to PDF format"""
        
        try:
            if not filename:
                persona_name = persona_data.get('name', 'persona').lower().replace(' ', '_')
                filename = f"{persona_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
            # Create exports directory
            os.makedirs('exports', exist_ok=True)
            filepath = os.path.join('exports', filename)
            
            # Create PDF document
            doc = SimpleDocTemplate(filepath, pagesize=A4)
            styles = getSampleStyleSheet()
            story = []
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=TA_CENTER,
                textColor=colors.HexColor('#667eea')
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=16,
                spaceAfter=12,
                spaceBefore=20,
                textColor=colors.HexColor('#764ba2')
            )
            
            subheading_style = ParagraphStyle(
                'CustomSubHeading',
                parent=styles['Heading3'],
                fontSize=14,
                spaceAfter=8,
                spaceBefore=12,
                textColor=colors.HexColor('#333333')
            )
            
            # Title
            story.append(Paragraph(f"Customer Persona: {persona_data.get('name', 'Unknown')}", title_style))
            story.append(Spacer(1, 20))
            
            # Demographics section
            story.append(Paragraph("Demographics", heading_style))
            demo = persona_data.get('demographics', {})
            
            demo_data = [
                ['Age Range', demo.get('age_range', 'N/A')],
                ['Gender', demo.get('gender', 'N/A')],
                ['Location', demo.get('location', 'N/A')],
                ['Income Level', demo.get('income_level', 'N/A')],
                ['Education', demo.get('education', 'N/A')],
                ['Occupation', demo.get('occupation', 'N/A')]
            ]
            
            demo_table = Table(demo_data, colWidths=[2*inch, 4*inch])
            demo_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f8f9fa')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e9ecef'))
            ]))
            
            story.append(demo_table)
            story.append(Spacer(1, 20))
            
            # Psychographics section
            story.append(Paragraph("Psychographics", heading_style))
            psycho = persona_data.get('psychographics', {})
            
            if psycho.get('personality_traits'):
                story.append(Paragraph("Personality Traits", subheading_style))
                for trait in psycho['personality_traits']:
                    story.append(Paragraph(f"• {trait}", styles['Normal']))
                story.append(Spacer(1, 10))
            
            if psycho.get('values'):
                story.append(Paragraph("Values", subheading_style))
                for value in psycho['values']:
                    story.append(Paragraph(f"• {value}", styles['Normal']))
                story.append(Spacer(1, 10))
            
            if psycho.get('interests'):
                story.append(Paragraph("Interests", subheading_style))
                for interest in psycho['interests']:
                    story.append(Paragraph(f"• {interest}", styles['Normal']))
                story.append(Spacer(1, 10))
            
            if psycho.get('lifestyle'):
                story.append(Paragraph("Lifestyle", subheading_style))
                story.append(Paragraph(psycho['lifestyle'], styles['Normal']))
                story.append(Spacer(1, 20))
            
            # Goals and Pain Points
            story.append(Paragraph("Goals & Pain Points", heading_style))
            
            goals = persona_data.get('goals', {})
            pain_points = persona_data.get('pain_points', {})
            
            col_data = []
            
            # Primary goals
            if goals.get('primary_goals'):
                col_data.append(['Primary Goals', '\n'.join([f"• {goal}" for goal in goals['primary_goals']])])
            
            # Secondary goals
            if goals.get('secondary_goals'):
                col_data.append(['Secondary Goals', '\n'.join([f"• {goal}" for goal in goals['secondary_goals']])])
            
            # Major challenges
            if pain_points.get('major_challenges'):
                col_data.append(['Major Challenges', '\n'.join([f"• {challenge}" for challenge in pain_points['major_challenges']])])
            
            # Frustrations
            if pain_points.get('frustrations'):
                col_data.append(['Frustrations', '\n'.join([f"• {frustration}" for frustration in pain_points['frustrations']])])
            
            if col_data:
                goals_table = Table(col_data, colWidths=[2*inch, 4*inch])
                goals_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
                    ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 11),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e9ecef'))
                ]))
                
                story.append(goals_table)
                story.append(Spacer(1, 20))
            
            # Communication Preferences
            story.append(Paragraph("Communication Preferences", heading_style))
            comm = persona_data.get('communication', {})
            
            comm_data = []
            if comm.get('preferred_channels'):
                comm_data.append(['Preferred Channels', ', '.join(comm['preferred_channels'])])
            if comm.get('messaging_tone'):
                comm_data.append(['Messaging Tone', comm['messaging_tone']])
            if comm.get('content_preferences'):
                comm_data.append(['Content Preferences', comm['content_preferences']])
            
            if comm_data:
                comm_table = Table(comm_data, colWidths=[2*inch, 4*inch])
                comm_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
                    ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 11),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e9ecef'))
                ]))
                
                story.append(comm_table)
                story.append(Spacer(1, 20))
            
            # Marketing Insights
            story.append(Paragraph("Marketing Insights", heading_style))
            marketing = persona_data.get('marketing_insights', {})
            
            if marketing.get('key_motivators'):
                story.append(Paragraph("Key Motivators", subheading_style))
                for motivator in marketing['key_motivators']:
                    story.append(Paragraph(f"• {motivator}", styles['Normal']))
                story.append(Spacer(1, 10))
            
            if marketing.get('objections'):
                story.append(Paragraph("Common Objections", subheading_style))
                for objection in marketing['objections']:
                    story.append(Paragraph(f"• {objection}", styles['Normal']))
                story.append(Spacer(1, 10))
            
            if marketing.get('sample_headlines'):
                story.append(Paragraph("Sample Headlines", subheading_style))
                for headline in marketing['sample_headlines']:
                    story.append(Paragraph(f"• \"{headline}\"", styles['Normal']))
                story.append(Spacer(1, 10))
            
            if marketing.get('recommended_approach'):
                story.append(Paragraph("Recommended Marketing Approach", subheading_style))
                story.append(Paragraph(marketing['recommended_approach'], styles['Normal']))
            
            # Footer
            story.append(Spacer(1, 40))
            footer_style = ParagraphStyle(
                'Footer',
                parent=styles['Normal'],
                fontSize=10,
                alignment=TA_CENTER,
                textColor=colors.grey
            )
            story.append(Paragraph(f"Generated by {config.APP_NAME} on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", footer_style))
            
            # Build PDF
            doc.build(story)
            
            return filepath
            
        except Exception as e:
            print(f"Error generating PDF: {e}")
            return None
    
    @staticmethod
    def export_persona_to_json(persona_data: Dict[str, Any], filename: str = None) -> Optional[str]:
        """Export persona to JSON format"""
        
        try:
            if not filename:
                persona_name = persona_data.get('name', 'persona').lower().replace(' ', '_')
                filename = f"{persona_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            # Create exports directory
            os.makedirs('exports', exist_ok=True)
            filepath = os.path.join('exports', filename)
            
            # Add metadata
            export_data = {
                'persona': persona_data,
                'metadata': {
                    'exported_at': datetime.now().isoformat(),
                    'exported_by': config.APP_NAME,
                    'version': config.APP_VERSION
                }
            }
            
            # Write JSON file
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            return filepath
            
        except Exception as e:
            print(f"Error generating JSON: {e}")
            return None
    
    @staticmethod
    def upload_to_s3(filepath: str, s3_key: str) -> Optional[str]:
        """Upload file to S3 and return public URL"""
        
        try:
            if not all([config.AWS_ACCESS_KEY_ID, config.AWS_SECRET_ACCESS_KEY, config.AWS_S3_BUCKET]):
                print("AWS S3 not configured")
                return None
            
            s3_client = boto3.client(
                's3',
                aws_access_key_id=config.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=config.AWS_SECRET_ACCESS_KEY,
                region_name=config.AWS_REGION
            )
            
            # Upload file
            s3_client.upload_file(filepath, config.AWS_S3_BUCKET, s3_key)
            
            # Generate public URL
            url = f"https://{config.AWS_S3_BUCKET}.s3.{config.AWS_REGION}.amazonaws.com/{s3_key}"
            
            return url
            
        except ClientError as e:
            print(f"Error uploading to S3: {e}")
            return None
    
    @staticmethod
    def export_user_data(user_id: str) -> Optional[str]:
        """Export all user data for GDPR compliance"""
        
        try:
            from database.connection import get_db_session
            from database.models import User, Upload, Persona, Payment, AuditLog
            
            db = get_db_session()
            
            # Get all user data
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return None
            
            uploads = db.query(Upload).filter(Upload.user_id == user_id).all()
            personas = db.query(Persona).filter(Persona.user_id == user_id).all()
            payments = db.query(Payment).filter(Payment.user_id == user_id).all()
            audit_logs = db.query(AuditLog).filter(AuditLog.user_id == user_id).all()
            
            # Compile data
            export_data = {
                'user_profile': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'company': user.company,
                    'signup_date': user.signup_date.isoformat() if user.signup_date else None,
                    'plan_type': user.plan_type,
                    'verified': user.verified,
                    'consent_marketing': user.consent_marketing,
                    'consent_analytics': user.consent_analytics,
                    'gdpr_consent_date': user.gdpr_consent_date.isoformat() if user.gdpr_consent_date else None
                },
                'uploads': [
                    {
                        'id': upload.id,
                        'filename': upload.original_filename,
                        'upload_date': upload.upload_date.isoformat() if upload.upload_date else None,
                        'data_rows_count': upload.data_rows_count,
                        'processing_status': upload.processing_status
                    }
                    for upload in uploads
                ],
                'personas': [
                    {
                        'id': persona.id,
                        'persona_name': persona.persona_name,
                        'created_at': persona.created_at.isoformat() if persona.created_at else None,
                        'persona_data': persona.persona_json
                    }
                    for persona in personas
                ],
                'payments': [
                    {
                        'id': payment.id,
                        'plan_type': payment.plan_type,
                        'amount': payment.amount,
                        'currency': payment.currency,
                        'status': payment.status,
                        'start_date': payment.start_date.isoformat() if payment.start_date else None,
                        'end_date': payment.end_date.isoformat() if payment.end_date else None
                    }
                    for payment in payments
                ],
                'audit_logs': [
                    {
                        'id': log.id,
                        'action': log.action,
                        'resource_type': log.resource_type,
                        'created_at': log.created_at.isoformat() if log.created_at else None
                    }
                    for log in audit_logs
                ],
                'export_metadata': {
                    'exported_at': datetime.now().isoformat(),
                    'exported_by': config.APP_NAME,
                    'version': config.APP_VERSION,
                    'data_retention_policy': f"{config.DATA_RETENTION_DAYS} days"
                }
            }
            
            # Create filename
            filename = f"user_data_export_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            # Save file
            os.makedirs('exports', exist_ok=True)
            filepath = os.path.join('exports', filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            db.close()
            return filepath
            
        except Exception as e:
            print(f"Error exporting user data: {e}")
            return None
    
    @staticmethod
    def delete_user_data(user_id: str) -> bool:
        """Delete all user data for GDPR compliance"""
        
        try:
            from database.connection import get_db_session
            from database.models import User, Upload, Persona, Payment, AuditLog, DataRequest
            
            db = get_db_session()
            
            # Delete in correct order (respecting foreign keys)
            db.query(AuditLog).filter(AuditLog.user_id == user_id).delete()
            db.query(DataRequest).filter(DataRequest.user_id == user_id).delete()
            db.query(Persona).filter(Persona.user_id == user_id).delete()
            db.query(Upload).filter(Upload.user_id == user_id).delete()
            db.query(Payment).filter(Payment.user_id == user_id).delete()
            
            # Mark user as deleted (soft delete) or hard delete
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user.deleted_at = datetime.now()
                user.email = f"deleted_{user_id}@deleted.com"  # Anonymize email
                user.first_name = None
                user.last_name = None
                user.company = None
            
            db.commit()
            db.close()
            
            return True
            
        except Exception as e:
            print(f"Error deleting user data: {e}")
            return False 