import pandas as pd
import numpy as np
import os
import uuid
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import io
import magic
from sqlalchemy.orm import Session

import config
from database.models import Upload, User
from database.connection import get_db_session

class DataProcessor:
    @staticmethod
    def validate_file(file_content: bytes, filename: str, user_plan: str) -> Dict[str, Any]:
        """Validate uploaded file"""
        validation_result = {
            'valid': True,
            'errors': [],
            'file_size_mb': 0,
            'file_type': None
        }
        
        # Check file size
        file_size_mb = len(file_content) / (1024 * 1024)
        validation_result['file_size_mb'] = file_size_mb
        
        max_size = config.PLANS[user_plan]['max_file_size_mb']
        if file_size_mb > max_size:
            validation_result['valid'] = False
            validation_result['errors'].append(f"File size ({file_size_mb:.1f}MB) exceeds limit ({max_size}MB)")
        
        # Check file extension
        file_ext = Path(filename).suffix.lower()
        if file_ext not in config.ALLOWED_EXTENSIONS:
            validation_result['valid'] = False
            validation_result['errors'].append(f"File type {file_ext} not supported. Allowed: {', '.join(config.ALLOWED_EXTENSIONS)}")
        
        # Check file content type
        try:
            mime_type = magic.from_buffer(file_content, mime=True)
            validation_result['file_type'] = mime_type
            
            expected_mime_types = {
                '.csv': ['text/csv', 'text/plain', 'application/csv'],
                '.xlsx': ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'],
                '.xls': ['application/vnd.ms-excel']
            }
            
            if file_ext in expected_mime_types:
                if mime_type not in expected_mime_types[file_ext]:
                    validation_result['valid'] = False
                    validation_result['errors'].append(f"File content doesn't match extension {file_ext}")
        
        except Exception as e:
            print(f"Warning: Could not verify file mime type: {e}")
        
        return validation_result
    
    @staticmethod
    def process_uploaded_file(
        file_content: bytes, 
        filename: str, 
        user_id: str
    ) -> Tuple[Optional[Upload], Optional[pd.DataFrame]]:
        """Process uploaded file and create Upload record"""
        
        db = get_db_session()
        try:
            # Get user and validate plan limits
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return None, None
            
            # Validate file
            validation = DataProcessor.validate_file(file_content, filename, user.plan_type)
            if not validation['valid']:
                print(f"File validation failed: {validation['errors']}")
                return None, None
            
            # Generate unique filename
            file_id = str(uuid.uuid4())
            file_ext = Path(filename).suffix.lower()
            stored_filename = f"{file_id}{file_ext}"
            
            # Create uploads directory if it doesn't exist
            upload_dir = Path("uploads")
            upload_dir.mkdir(exist_ok=True)
            file_path = upload_dir / stored_filename
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_content)
            
            # Parse file to DataFrame
            df = DataProcessor.parse_file(file_content, file_ext)
            if df is None:
                return None, None
            
            # Check row count limits
            max_rows = config.PLANS[user.plan_type]['max_rows']
            if len(df) > max_rows:
                print(f"File has {len(df)} rows, exceeds limit of {max_rows}")
                return None, None
            
            # Detect columns
            columns_info = DataProcessor.analyze_columns(df)
            
            # Create upload record
            upload = Upload(
                user_id=user_id,
                filename=stored_filename,
                original_filename=filename,
                file_path=str(file_path),
                file_size=len(file_content),
                data_rows_count=len(df),
                columns_detected=columns_info,
                processing_status='uploaded'
            )
            
            db.add(upload)
            db.commit()
            db.refresh(upload)
            
            return upload, df
            
        except Exception as e:
            db.rollback()
            print(f"Error processing file: {e}")
            return None, None
        finally:
            db.close()
    
    @staticmethod
    def parse_file(file_content: bytes, file_ext: str) -> Optional[pd.DataFrame]:
        """Parse file content into DataFrame"""
        try:
            file_obj = io.BytesIO(file_content)
            
            if file_ext == '.csv':
                # Try different encodings and separators
                encodings = ['utf-8', 'latin-1', 'cp1252']
                separators = [',', ';', '\t']
                
                for encoding in encodings:
                    for separator in separators:
                        try:
                            file_obj.seek(0)
                            df = pd.read_csv(file_obj, encoding=encoding, sep=separator)
                            if len(df.columns) > 1:  # Valid CSV should have multiple columns
                                return df
                        except:
                            continue
                
                # Last resort - try with pandas auto-detection
                file_obj.seek(0)
                return pd.read_csv(file_obj)
                
            elif file_ext in ['.xlsx', '.xls']:
                file_obj.seek(0)
                return pd.read_excel(file_obj)
            
            return None
            
        except Exception as e:
            print(f"Error parsing file: {e}")
            return None
    
    @staticmethod
    def analyze_columns(df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze DataFrame columns and their characteristics"""
        columns_info = {
            'total_columns': len(df.columns),
            'total_rows': len(df),
            'columns': {}
        }
        
        for col in df.columns:
            col_info = {
                'name': col,
                'dtype': str(df[col].dtype),
                'null_count': int(df[col].isnull().sum()),
                'null_percentage': float(df[col].isnull().sum() / len(df) * 100),
                'unique_count': int(df[col].nunique()),
                'sample_values': df[col].dropna().head(5).tolist()
            }
            
            # Infer column type
            col_info['inferred_type'] = DataProcessor.infer_column_type(df[col])
            
            columns_info['columns'][col] = col_info
        
        return columns_info
    
    @staticmethod
    def infer_column_type(series: pd.Series) -> str:
        """Infer the semantic type of a column"""
        # Remove null values for analysis
        clean_series = series.dropna()
        
        if len(clean_series) == 0:
            return 'empty'
        
        # Check for common demographic fields
        col_name = series.name.lower() if series.name else ''
        
        if 'age' in col_name:
            return 'age'
        elif 'gender' in col_name or 'sex' in col_name:
            return 'gender'
        elif 'income' in col_name or 'salary' in col_name:
            return 'income'
        elif 'email' in col_name:
            return 'email'
        elif 'phone' in col_name:
            return 'phone'
        elif 'city' in col_name or 'location' in col_name or 'address' in col_name:
            return 'location'
        elif 'country' in col_name or 'state' in col_name:
            return 'geographic'
        elif 'name' in col_name:
            return 'name'
        elif 'id' in col_name:
            return 'identifier'
        
        # Infer based on data patterns
        if pd.api.types.is_numeric_dtype(clean_series):
            if clean_series.min() >= 0 and clean_series.max() <= 150:
                return 'age'
            elif clean_series.min() >= 0:
                return 'numeric_positive'
            else:
                return 'numeric'
        
        elif pd.api.types.is_datetime64_any_dtype(clean_series):
            return 'datetime'
        
        else:
            # Categorical analysis
            unique_ratio = clean_series.nunique() / len(clean_series)
            
            if unique_ratio < 0.1:  # Low cardinality
                return 'categorical'
            elif unique_ratio > 0.9:  # High cardinality
                return 'text_identifier'
            else:
                return 'text'
    
    @staticmethod
    def clean_data(df: pd.DataFrame, upload_id: str) -> pd.DataFrame:
        """Clean and normalize the data"""
        db = get_db_session()
        try:
            # Start data cleaning
            db.query(Upload).filter(Upload.id == upload_id).update({
                'processing_status': 'processing'
            })
            db.commit()
            
            cleaned_df = df.copy()
            
            # Basic cleaning steps
            # 1. Remove completely empty rows
            cleaned_df = cleaned_df.dropna(how='all')
            
            # 2. Remove duplicate rows
            initial_rows = len(cleaned_df)
            cleaned_df = cleaned_df.drop_duplicates()
            duplicates_removed = initial_rows - len(cleaned_df)
            
            # 3. Standardize column names
            cleaned_df.columns = [col.strip().lower().replace(' ', '_') for col in cleaned_df.columns]
            
            # 4. Clean specific data types
            for col in cleaned_df.columns:
                if cleaned_df[col].dtype == 'object':
                    # Clean text columns
                    cleaned_df[col] = cleaned_df[col].astype(str).str.strip()
                    cleaned_df[col] = cleaned_df[col].replace(['', 'nan', 'null', 'none'], np.nan)
            
            # 5. Handle missing values based on column type
            for col in cleaned_df.columns:
                col_type = DataProcessor.infer_column_type(cleaned_df[col])
                
                if col_type in ['categorical', 'gender']:
                    # Fill categorical with mode
                    mode_val = cleaned_df[col].mode()
                    if len(mode_val) > 0:
                        cleaned_df[col] = cleaned_df[col].fillna(mode_val[0])
                
                elif col_type in ['age', 'numeric', 'income']:
                    # Fill numeric with median
                    median_val = cleaned_df[col].median()
                    cleaned_df[col] = cleaned_df[col].fillna(median_val)
            
            # Update upload status
            db.query(Upload).filter(Upload.id == upload_id).update({
                'processing_status': 'completed',
                'cleaned_flag': True
            })
            db.commit()
            
            print(f"Data cleaning completed. Removed {duplicates_removed} duplicate rows.")
            
            return cleaned_df
            
        except Exception as e:
            db.rollback()
            db.query(Upload).filter(Upload.id == upload_id).update({
                'processing_status': 'failed',
                'error_message': str(e)
            })
            db.commit()
            print(f"Error cleaning data: {e}")
            return df
        finally:
            db.close()
    
    @staticmethod
    def generate_data_summary(df: pd.DataFrame) -> Dict[str, Any]:
        """Generate summary statistics for persona generation"""
        summary = {
            'total_records': len(df),
            'demographics': {},
            'behaviors': {},
            'text_insights': {}
        }
        
        for col in df.columns:
            col_type = DataProcessor.infer_column_type(df[col])
            clean_col = df[col].dropna()
            
            if col_type == 'age':
                summary['demographics']['age'] = {
                    'mean': float(clean_col.mean()),
                    'median': float(clean_col.median()),
                    'min': int(clean_col.min()),
                    'max': int(clean_col.max()),
                    'distribution': clean_col.value_counts().head(10).to_dict()
                }
            
            elif col_type == 'gender':
                summary['demographics']['gender'] = clean_col.value_counts().to_dict()
            
            elif col_type == 'location':
                summary['demographics']['location'] = clean_col.value_counts().head(10).to_dict()
            
            elif col_type == 'income':
                summary['demographics']['income'] = {
                    'mean': float(clean_col.mean()),
                    'median': float(clean_col.median()),
                    'quartiles': {
                        'q1': float(clean_col.quantile(0.25)),
                        'q3': float(clean_col.quantile(0.75))
                    }
                }
            
            elif col_type == 'categorical':
                # These could be preferences, behaviors, etc.
                if len(clean_col.unique()) <= 20:  # Only for manageable categories
                    summary['behaviors'][col] = clean_col.value_counts().to_dict()
            
            elif col_type == 'text':
                # Extract common words/phrases
                text_data = ' '.join(clean_col.astype(str).tolist())
                words = text_data.lower().split()
                word_freq = pd.Series(words).value_counts().head(10)
                summary['text_insights'][col] = word_freq.to_dict()
        
        return summary 