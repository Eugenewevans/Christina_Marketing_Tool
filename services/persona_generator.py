import openai
import json
import time
from typing import Dict, List, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session

import config
from database.models import Persona, Upload, User
from database.connection import get_db_session
from services.data_processor import DataProcessor

# Configure OpenAI
openai.api_key = config.OPENAI_API_KEY

class PersonaGenerator:
    
    PERSONA_TEMPLATE = """
    Based on the customer data analysis below, create a detailed customer persona. 
    
    Data Summary:
    {data_summary}
    
    Create a realistic persona with the following structure (respond ONLY with valid JSON):
    {{
        "name": "Fictional name for this persona",
        "demographics": {{
            "age_range": "Age range (e.g., '25-35')",
            "gender": "Gender",
            "location": "Primary location/region",
            "income_level": "Income bracket",
            "education": "Education level",
            "occupation": "Job title/industry"
        }},
        "psychographics": {{
            "personality_traits": ["trait1", "trait2", "trait3"],
            "values": ["value1", "value2", "value3"],
            "interests": ["interest1", "interest2", "interest3"],
            "lifestyle": "Lifestyle description"
        }},
        "behaviors": {{
            "shopping_habits": "How they typically shop",
            "brand_loyalty": "Brand loyalty level and preferences",
            "decision_making": "How they make purchasing decisions",
            "media_consumption": "Preferred media channels and platforms"
        }},
        "goals": {{
            "primary_goals": ["goal1", "goal2"],
            "secondary_goals": ["goal3", "goal4"]
        }},
        "pain_points": {{
            "major_challenges": ["challenge1", "challenge2"],
            "frustrations": ["frustration1", "frustration2"]
        }},
        "communication": {{
            "preferred_channels": ["channel1", "channel2"],
            "messaging_tone": "Preferred communication style",
            "content_preferences": "Types of content they engage with"
        }},
        "marketing_insights": {{
            "key_motivators": ["motivator1", "motivator2"],
            "objections": ["objection1", "objection2"],
            "sample_headlines": ["headline1", "headline2"],
            "recommended_approach": "Marketing strategy recommendations"
        }}
    }}
    
    Ensure the persona is:
    1. Realistic and based on the actual data patterns
    2. Detailed and actionable for marketing purposes
    3. Distinct from other personas you might create
    4. Professional and appropriate for business use
    """
    
    @staticmethod
    def generate_personas(upload_id: str, num_personas: int = 3) -> List[Dict[str, Any]]:
        """Generate multiple personas from uploaded data"""
        
        db = get_db_session()
        try:
            # Get upload and user info
            upload = db.query(Upload).filter(Upload.id == upload_id).first()
            if not upload:
                return []
            
            user = db.query(User).filter(User.id == upload.user_id).first()
            if not user:
                return []
            
            # Check user plan limits
            max_personas = config.PLANS[user.plan_type]['max_personas']
            if max_personas != -1 and num_personas > max_personas:
                num_personas = max_personas
            
            # Load and process data
            import pandas as pd
            df = pd.read_csv(upload.file_path) if upload.file_path.endswith('.csv') else pd.read_excel(upload.file_path)
            
            # Clean data
            cleaned_df = DataProcessor.clean_data(df, upload_id)
            
            # Generate data summary
            data_summary = DataProcessor.generate_data_summary(cleaned_df)
            
            # Generate personas
            personas = []
            for i in range(num_personas):
                start_time = time.time()
                
                # Create persona-specific data subset for variation
                persona_data = PersonaGenerator.create_persona_variant(data_summary, i, num_personas)
                
                # Generate persona using AI
                persona = PersonaGenerator.generate_single_persona(persona_data, i + 1)
                
                if persona:
                    generation_time = time.time() - start_time
                    
                    # Save persona to database
                    persona_record = Persona(
                        user_id=upload.user_id,
                        upload_id=upload_id,
                        persona_index=i + 1,
                        persona_name=persona.get('name', f'Persona {i + 1}'),
                        persona_json=persona,
                        generation_prompt=PersonaGenerator.PERSONA_TEMPLATE.format(data_summary=json.dumps(persona_data, indent=2)),
                        generation_time_seconds=generation_time
                    )
                    
                    db.add(persona_record)
                    personas.append(persona)
            
            db.commit()
            return personas
            
        except Exception as e:
            db.rollback()
            print(f"Error generating personas: {e}")
            return []
        finally:
            db.close()
    
    @staticmethod
    def generate_single_persona(data_summary: Dict[str, Any], persona_index: int) -> Optional[Dict[str, Any]]:
        """Generate a single persona using OpenAI GPT-4"""
        
        try:
            if not config.OPENAI_API_KEY:
                # Return mock persona for development
                return PersonaGenerator.create_mock_persona(persona_index)
            
            prompt = PersonaGenerator.PERSONA_TEMPLATE.format(
                data_summary=json.dumps(data_summary, indent=2)
            )
            
            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert marketing strategist who creates detailed customer personas based on data analysis. Always respond with valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=2000,
                temperature=0.7
            )
            
            persona_text = response.choices[0].message.content.strip()
            
            # Clean and parse JSON
            persona_text = PersonaGenerator.clean_json_response(persona_text)
            persona = json.loads(persona_text)
            
            # Validate persona structure
            if PersonaGenerator.validate_persona(persona):
                return persona
            else:
                print(f"Generated persona failed validation")
                return PersonaGenerator.create_mock_persona(persona_index)
                
        except Exception as e:
            print(f"Error generating persona with AI: {e}")
            return PersonaGenerator.create_mock_persona(persona_index)
    
    @staticmethod
    def clean_json_response(text: str) -> str:
        """Clean AI response to extract valid JSON"""
        # Remove any text before the first {
        start_idx = text.find('{')
        if start_idx == -1:
            raise ValueError("No JSON object found in response")
        
        # Remove any text after the last }
        end_idx = text.rfind('}')
        if end_idx == -1:
            raise ValueError("No complete JSON object found in response")
        
        return text[start_idx:end_idx + 1]
    
    @staticmethod
    def validate_persona(persona: Dict[str, Any]) -> bool:
        """Validate that generated persona has required structure"""
        required_keys = ['name', 'demographics', 'psychographics', 'behaviors', 'goals', 'pain_points', 'communication', 'marketing_insights']
        
        for key in required_keys:
            if key not in persona:
                return False
        
        # Check demographics
        demo_keys = ['age_range', 'gender', 'location', 'income_level']
        for key in demo_keys:
            if key not in persona['demographics']:
                return False
        
        return True
    
    @staticmethod
    def create_persona_variant(base_summary: Dict[str, Any], index: int, total_personas: int) -> Dict[str, Any]:
        """Create variations in data focus for different personas"""
        variant_summary = base_summary.copy()
        
        # Add variation instructions
        if index == 0:
            variant_summary['focus'] = "Focus on the most common/average characteristics"
        elif index == 1:
            variant_summary['focus'] = "Focus on the higher-income, premium segment"
        elif index == 2:
            variant_summary['focus'] = "Focus on the younger, tech-savvy segment"
        else:
            variant_summary['focus'] = f"Focus on segment {index + 1}, highlighting unique characteristics"
        
        return variant_summary
    
    @staticmethod
    def create_mock_persona(persona_index: int) -> Dict[str, Any]:
        """Create a mock persona for development/fallback"""
        
        mock_personas = [
            {
                "name": "Sarah Mitchell",
                "demographics": {
                    "age_range": "28-35",
                    "gender": "Female",
                    "location": "Urban Northeast",
                    "income_level": "$60,000-$80,000",
                    "education": "Bachelor's Degree",
                    "occupation": "Marketing Manager"
                },
                "psychographics": {
                    "personality_traits": ["Ambitious", "Detail-oriented", "Social"],
                    "values": ["Work-life balance", "Quality", "Sustainability"],
                    "interests": ["Fitness", "Travel", "Professional development"],
                    "lifestyle": "Busy professional who values efficiency and quality experiences"
                },
                "behaviors": {
                    "shopping_habits": "Researches thoroughly before purchasing, prefers online shopping with fast delivery",
                    "brand_loyalty": "Moderately loyal to brands that consistently deliver quality",
                    "decision_making": "Data-driven, reads reviews, seeks recommendations from peers",
                    "media_consumption": "LinkedIn, Instagram, industry blogs, podcasts during commute"
                },
                "goals": {
                    "primary_goals": ["Career advancement", "Financial security"],
                    "secondary_goals": ["Maintaining health", "Building professional network"]
                },
                "pain_points": {
                    "major_challenges": ["Time management", "Information overload"],
                    "frustrations": ["Poor customer service", "Hidden fees or costs"]
                },
                "communication": {
                    "preferred_channels": ["Email", "LinkedIn", "Mobile apps"],
                    "messaging_tone": "Professional but friendly, direct and informative",
                    "content_preferences": "Case studies, how-to guides, industry insights"
                },
                "marketing_insights": {
                    "key_motivators": ["Time savings", "Professional credibility", "ROI"],
                    "objections": ["Price concerns", "Time to implement"],
                    "sample_headlines": ["Boost Your Career in 30 Days", "The Smart Professional's Guide to..."],
                    "recommended_approach": "Focus on professional benefits and time-saving aspects"
                }
            },
            {
                "name": "Michael Chen",
                "demographics": {
                    "age_range": "42-50",
                    "gender": "Male",
                    "location": "Suburban West Coast",
                    "income_level": "$100,000-$150,000",
                    "education": "Master's Degree",
                    "occupation": "Senior Director"
                },
                "psychographics": {
                    "personality_traits": ["Strategic", "Family-oriented", "Quality-focused"],
                    "values": ["Family time", "Expertise", "Long-term thinking"],
                    "interests": ["Golf", "Wine", "Technology trends"],
                    "lifestyle": "Established professional balancing executive responsibilities with family life"
                },
                "behaviors": {
                    "shopping_habits": "Prefers premium brands, values convenience and reliability",
                    "brand_loyalty": "Highly loyal to proven brands and service providers",
                    "decision_making": "Thorough evaluation, seeks expert opinions, considers long-term value",
                    "media_consumption": "Wall Street Journal, industry publications, executive forums"
                },
                "goals": {
                    "primary_goals": ["Business growth", "Legacy building"],
                    "secondary_goals": ["Family security", "Personal expertise development"]
                },
                "pain_points": {
                    "major_challenges": ["Scaling operations", "Team development"],
                    "frustrations": ["Inefficient processes", "Vendor reliability issues"]
                },
                "communication": {
                    "preferred_channels": ["Executive briefings", "Industry events", "Email"],
                    "messaging_tone": "Executive-level, strategic, results-focused",
                    "content_preferences": "White papers, case studies, strategic insights"
                },
                "marketing_insights": {
                    "key_motivators": ["Strategic advantage", "Risk mitigation", "Proven results"],
                    "objections": ["Implementation complexity", "Team adoption"],
                    "sample_headlines": ["Strategic Solutions for Enterprise Leaders", "Proven Methods for..."],
                    "recommended_approach": "Emphasize strategic value and proven track record"
                }
            },
            {
                "name": "Emma Rodriguez",
                "demographics": {
                    "age_range": "22-28",
                    "gender": "Female",
                    "location": "Urban South",
                    "income_level": "$35,000-$50,000",
                    "education": "Some College",
                    "occupation": "Digital Content Creator"
                },
                "psychographics": {
                    "personality_traits": ["Creative", "Trend-conscious", "Collaborative"],
                    "values": ["Authenticity", "Social impact", "Innovation"],
                    "interests": ["Social media", "Fashion", "Environmental causes"],
                    "lifestyle": "Digital-first lifestyle, values experiences over possessions"
                },
                "behaviors": {
                    "shopping_habits": "Mobile-first, influenced by social media, price-conscious",
                    "brand_loyalty": "Loyal to brands that align with values and engage authentically",
                    "decision_making": "Influenced by peer reviews and social proof",
                    "media_consumption": "TikTok, Instagram, YouTube, Twitter"
                },
                "goals": {
                    "primary_goals": ["Creative fulfillment", "Financial independence"],
                    "secondary_goals": ["Social impact", "Personal brand building"]
                },
                "pain_points": {
                    "major_challenges": ["Financial stability", "Standing out in crowded market"],
                    "frustrations": ["Inauthentic marketing", "Complex processes"]
                },
                "communication": {
                    "preferred_channels": ["Social media", "Mobile messaging", "Video content"],
                    "messaging_tone": "Casual, authentic, visually engaging",
                    "content_preferences": "Video content, infographics, user-generated content"
                },
                "marketing_insights": {
                    "key_motivators": ["Social proof", "Authentic storytelling", "Value for money"],
                    "objections": ["Budget constraints", "Brand authenticity concerns"],
                    "sample_headlines": ["Join the Movement", "Real Stories, Real Results"],
                    "recommended_approach": "Focus on authenticity, social proof, and affordable value"
                }
            }
        ]
        
        # Return the appropriate mock persona, cycling through if needed
        return mock_personas[persona_index % len(mock_personas)]
    
    @staticmethod
    def get_user_personas(user_id: str) -> List[Dict[str, Any]]:
        """Get all personas for a user"""
        db = get_db_session()
        try:
            personas = db.query(Persona).filter(Persona.user_id == user_id).order_by(Persona.created_at.desc()).all()
            return [persona.persona_json for persona in personas if persona.persona_json]
        finally:
            db.close()
    
    @staticmethod
    def get_upload_personas(upload_id: str) -> List[Persona]:
        """Get all personas for a specific upload"""
        db = get_db_session()
        try:
            return db.query(Persona).filter(Persona.upload_id == upload_id).order_by(Persona.persona_index).all()
        finally:
            db.close() 