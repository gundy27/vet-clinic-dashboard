"""
Data transformation module for veterinary hospital data.
Cleans, normalizes, and transforms raw data into analysis-ready format.
"""

import pandas as pd
import numpy as np
import yaml
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import logging
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataTransformer:
    """Transforms raw veterinary data into clean, normalized format."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize transformer with configuration."""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.start_date = pd.to_datetime(self.config['date_range']['start_date'])
        self.end_date = pd.to_datetime(self.config['date_range']['end_date'])
        self.followup_window = self.config['business_rules']['followup_window_days']
    
    def normalize_date(self, date_series: pd.Series, date_format: str = None) -> pd.Series:
        """
        Normalize dates to YYYY-MM-DD format.
        Handles multiple input formats.
        """
        if date_series is None or len(date_series) == 0:
            return date_series
        
        # Try multiple parsing strategies
        def parse_flexible_date(date_val):
            if pd.isna(date_val):
                return pd.NaT
            
            if isinstance(date_val, (datetime, pd.Timestamp)):
                return pd.to_datetime(date_val)
            
            # Convert to string
            date_str = str(date_val).strip()
            
            if not date_str or date_str.lower() in ['nat', 'none', '']:
                return pd.NaT
            
            # Try common formats
            formats = [
                '%m-%d-%Y',  # 08-03-2013
                '%m/%d/%Y',  # 08/03/2013
                '%Y-%m-%d',  # 2013-08-03
                '%Y/%m/%d',  # 2013/08/03
                '%d-%m-%Y',  # 03-08-2013
                '%d/%m/%Y',  # 03/08/2013
            ]
            
            for fmt in formats:
                try:
                    return pd.to_datetime(date_str, format=fmt)
                except:
                    continue
            
            # Try pandas auto-parsing as last resort
            try:
                return pd.to_datetime(date_str)
            except:
                return pd.NaT
        
        return date_series.apply(parse_flexible_date)
    
    def clean_contacts(self, contacts_df: pd.DataFrame) -> pd.DataFrame:
        """Clean and normalize contacts (clients) data."""
        logger.info("Cleaning contacts data...")
        
        df = contacts_df.copy()
        
        # Normalize column names
        df.columns = df.columns.str.strip()
        
        # Key columns for clients
        df['client_id'] = df.get('Contact Code', df.get('Contact Id'))
        df['first_name'] = df.get('Contact First Name', '')
        df['last_name'] = df.get('Contact Last Name', '')
        df['email'] = df.get('Email Addresses', '')
        df['phone'] = df.get('Mobile Numbers', df.get('Phone Numbers', ''))
        
        # Normalize created date
        if 'Contact Created At' in df.columns:
            df['created_date'] = self.normalize_date(df['Contact Created At'])
        else:
            df['created_date'] = pd.NaT
        
        # Get revenue
        df['revenue_ytd'] = pd.to_numeric(df.get('Revenue Spend YTD', 0), errors='coerce').fillna(0)
        
        # Clean active status
        df['is_active'] = df.get('Contact Is Active', 'YES').str.upper() == 'YES'
        
        # Deduplicate on client_id
        df = df.drop_duplicates(subset=['client_id'], keep='first')
        
        logger.info(f"Cleaned {len(df)} unique clients")
        return df[['client_id', 'first_name', 'last_name', 'email', 'phone', 
                   'created_date', 'revenue_ytd', 'is_active']]
    
    def clean_animals(self, animals_df: pd.DataFrame, contacts_df: pd.DataFrame) -> pd.DataFrame:
        """Clean and normalize animals (patients) data."""
        logger.info("Cleaning animals data...")
        
        df = animals_df.copy()
        
        # Normalize column names
        df.columns = df.columns.str.strip()
        
        # Normalize contacts column names too (raw inputs may have whitespace)
        contacts = contacts_df.copy()
        contacts.columns = contacts.columns.str.strip()
        
        # Key columns
        df['patient_id'] = df.get('Animal Id', df.get('Animal Code'))
        df['patient_name'] = df.get('Animal Name', '')
        df['species'] = df.get('Species', '')
        df['breed'] = df.get('Breed', '')
        
        # Owner mapping
        df['owner_code'] = df.get('Owner Contact Code', '')
        
        # Map to client_id from contacts
        # EzyVet exports typically use Contact Code as the stable client identifier.
        # Animal exports link owners via Owner Contact Code, which matches Contact Code.
        if 'Contact Code' in contacts.columns:
            codes = contacts['Contact Code'].astype(str)
            contact_mapping = dict(zip(codes, codes))
        else:
            contact_mapping = {}
        df['client_id'] = df['owner_code'].map(contact_mapping)
        
        # If no mapping found, use owner_code as client_id
        df['client_id'] = df['client_id'].fillna(df['owner_code'])
        
        # Dates
        if 'Last Visit' in df.columns:
            df['last_visit_date'] = self.normalize_date(df['Last Visit'])
        else:
            df['last_visit_date'] = pd.NaT
        
        if 'Animal Record Created At' in df.columns:
            df['created_date'] = self.normalize_date(df['Animal Record Created At'])
        else:
            df['created_date'] = pd.NaT
        
        # Deduplicate
        df = df.drop_duplicates(subset=['patient_id'], keep='first')
        
        logger.info(f"Cleaned {len(df)} unique patients")
        return df[['patient_id', 'patient_name', 'species', 'breed', 'client_id', 
                   'last_visit_date', 'created_date']]
    
    def clean_invoices(self, invoices_df: pd.DataFrame) -> pd.DataFrame:
        """Clean and normalize invoice data."""
        logger.info("Cleaning invoices data...")
        
        df = invoices_df.copy()
        
        # Normalize column names
        df.columns = df.columns.str.strip()
        
        
        # Key columns
        df['invoice_id'] = df.get('Invoice', df.get('Number'))
        df['client_id'] = df.get('Contact Code', df.get('Client'))
        df['patient_id'] = df.get('Patient Code', '')
        df['patient_name'] = df.get('Patient Name', '')
        
        # Normalize invoice date
        if 'Date' in df.columns:
            df['invoice_date'] = self.normalize_date(df['Date'])
        else:
            df['invoice_date'] = pd.NaT
        
        # Financial amounts
        df['total_amount'] = pd.to_numeric(
            df.get('Invoice / Credits Amount Inc. TAX', 
                   df.get('Total Debits(Inc.TAX)', 0)), 
            errors='coerce'
        ).fillna(0)
        
        # Status
        df['status'] = df.get('Status', 'Unknown')
        
        # Don't filter by date range - load all invoices for retention calculation
        # The metrics calculator will filter as needed
        
        # Deduplicate
        df = df.drop_duplicates(subset=['invoice_id'], keep='first')
        
        logger.info(f"Cleaned {len(df)} invoices (all dates for retention calculation)")
        return df[['invoice_id', 'client_id', 'patient_id', 'patient_name', 
                   'invoice_date', 'total_amount', 'status']]
    
    def clean_appointments(self, appointments_df: pd.DataFrame) -> pd.DataFrame:
        """Clean and normalize appointment data."""
        logger.info("Cleaning appointments data...")
        
        df = appointments_df.copy()
        
        # Normalize column names
        df.columns = df.columns.str.strip()
        
        # Extract key info
        df['patient_name'] = df.get('Animal', '')
        df['owner_name'] = df.get('Owner', '')
        
        # Parse owner name to extract last name as potential client match
        def extract_last_name(owner_str):
            if pd.isna(owner_str) or owner_str == '':
                return ''
            # Format is usually "LastName, FirstName"
            parts = str(owner_str).split(',')
            return parts[0].strip() if len(parts) > 0 else owner_str
        
        df['owner_last_name'] = df['owner_name'].apply(extract_last_name)
        
        # Normalize appointment date
        if 'Appointment Date/Time' in df.columns:
            df['appointment_date'] = self.normalize_date(df['Appointment Date/Time'])
        else:
            df['appointment_date'] = pd.NaT
        
        # Status columns - sum to get completion status
        status_cols = [col for col in df.columns if col not in ['Animal', 'Owner', 'Appointment Date/Time', 'Time To Complete']]
        
        # Mark as "showed up" if client arrived (any status indicating they came in)
        show_indicators = ['Arrived - In Lobby', 'In Waiting Room', 'In Consultation', 
                           'In Procedure', 'Complete', 'Checked-out PAID', 'Departed',
                           'In Hospital', 'In Discharge', 'Ready to Checkout']
        
        df['client_showed'] = False
        for indicator in show_indicators:
            if indicator in df.columns:
                df['client_showed'] |= (pd.to_numeric(df[indicator], errors='coerce').fillna(0) > 0)
        
        # Also keep the old is_completed for reference
        if 'Complete' in df.columns:
            df['is_completed'] = pd.to_numeric(df['Complete'], errors='coerce').fillna(0) > 0
        elif 'Checked-out PAID' in df.columns:
            df['is_completed'] = pd.to_numeric(df['Checked-out PAID'], errors='coerce').fillna(0) > 0
        else:
            df['is_completed'] = False
        
        # Filter by date range
        df = df[
            (df['appointment_date'] >= self.start_date) & 
            (df['appointment_date'] <= self.end_date)
        ]
        
        logger.info(f"Cleaned {len(df)} appointments in date range")
        return df[['patient_name', 'owner_name', 'owner_last_name', 'appointment_date', 'is_completed', 'client_showed']]
    
    def clean_receipts(self, receipts_df: pd.DataFrame) -> pd.DataFrame:
        """Clean and normalize receipts data."""
        logger.info("Cleaning receipts data...")
        
        df = receipts_df.copy()
        
        # Normalize column names
        df.columns = df.columns.str.strip()
        
        
        # Key columns
        df['receipt_date'] = self.normalize_date(df.get('Date', pd.Series()))
        df['invoice_id'] = df.get('Number', '')
        df['invoice_total'] = pd.to_numeric(df.get('Invoice Total', 0), errors='coerce').fillna(0)
        
        # Don't filter by date range - load all receipts for retention calculation
        
        logger.info(f"Cleaned {len(df)} receipts (all dates for retention calculation)")
        return df[['receipt_date', 'invoice_id', 'invoice_total']]
    
    def map_client_first_activity(self, clients_df: pd.DataFrame, 
                                   invoices_df: pd.DataFrame,
                                   appointments_df: pd.DataFrame) -> pd.DataFrame:
        """
        Map each client to their first activity date using Contact Created At.
        This is the definitive date when the contact was added to the system.
        """
        logger.info("Mapping client first activity...")
        
        # Use created_date from Contact Created At as the definitive first activity date
        clients = clients_df.copy()
        clients['first_activity_date'] = clients['created_date']
        
        # Mark as new client if created date falls within our date range
        clients['is_new_client'] = (
            (clients['first_activity_date'] >= self.start_date) & 
            (clients['first_activity_date'] <= self.end_date)
        )
        
        logger.info(f"Identified {clients['is_new_client'].sum()} new clients in period")
        return clients
    
    def identify_active_clients(self, clients_df: pd.DataFrame, 
                               invoices_df: pd.DataFrame) -> pd.DataFrame:
        """
        Mark clients as active if they had any transaction in date range.
        """
        logger.info("Identifying active clients...")
        
        # Get clients with invoices in period
        active_client_ids = invoices_df[
            (invoices_df['invoice_date'] >= self.start_date) & 
            (invoices_df['invoice_date'] <= self.end_date)
        ]['client_id'].unique()
        
        clients_df['is_active_in_period'] = clients_df['client_id'].isin(active_client_ids)
        
        logger.info(f"Identified {clients_df['is_active_in_period'].sum()} active clients in period")
        return clients_df
    
    def calculate_appointment_show_rate(self, appointments_df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate which appointments had clients show up.
        This is more accurate than follow-up compliance given available data.
        """
        logger.info("Calculating appointment show rate...")
        
        # client_showed is already calculated in clean_appointments
        # No additional processing needed
        
        return appointments_df
    
    def transform_all(self, raw_data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """
        Execute full transformation pipeline.
        """
        logger.info("Starting full data transformation...")
        
        # Step 1: Clean individual datasets
        contacts_clean = self.clean_contacts(raw_data['contacts'])
        animals_clean = self.clean_animals(raw_data['animals'], raw_data['contacts'])
        invoices_clean = self.clean_invoices(raw_data['invoices'])
        appointments_clean = self.clean_appointments(raw_data['appointments'])
        receipts_clean = self.clean_receipts(raw_data['receipts'])
        
        # Step 2: Map client first activity
        contacts_clean = self.map_client_first_activity(
            contacts_clean, invoices_clean, appointments_clean
        )
        
        # Step 3: Identify active clients
        contacts_clean = self.identify_active_clients(contacts_clean, invoices_clean)
        
        # Step 4: Calculate appointment show rate
        appointments_clean = self.calculate_appointment_show_rate(appointments_clean)
        
        # Step 5: Fill missing client IDs in invoices using patient mapping
        if 'patient_id' in invoices_clean.columns:
            patient_to_client = animals_clean.set_index('patient_id')['client_id'].to_dict()
            invoices_clean['client_id'] = invoices_clean.apply(
                lambda row: patient_to_client.get(row['patient_id'], row['client_id']) 
                if pd.isna(row['client_id']) or row['client_id'] == '' 
                else row['client_id'],
                axis=1
            )
        
        logger.info("Data transformation complete")
        
        transformed_data = {
            'clients': contacts_clean,
            'patients': animals_clean,
            'invoices': invoices_clean,
            'appointments': appointments_clean,
            'receipts': receipts_clean,
            '_metadata': raw_data.get('_metadata', {})
        }
        
        return transformed_data


def main():
    """Test transformation functionality."""
    from extract import DataExtractor
    
    extractor = DataExtractor()
    raw_data = extractor.extract_all()
    
    transformer = DataTransformer()
    transformed_data = transformer.transform_all(raw_data)
    
    print("\n=== Transformation Summary ===")
    for name, df in transformed_data.items():
        if name == '_metadata':
            print(f"\nMetadata: {df}")
        else:
            print(f"\n{name.capitalize()}:")
            print(f"  Records: {len(df)}")
            print(f"  Columns: {list(df.columns)}")
            if name == 'clients':
                print(f"  New clients: {df['is_new_client'].sum()}")
                print(f"  Active clients: {df['is_active_in_period'].sum()}")


if __name__ == "__main__":
    main()


