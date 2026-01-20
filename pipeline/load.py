"""
Data loading module for veterinary hospital data.
Loads transformed data into SQLite database.
"""

import sqlite3
import pandas as pd
import yaml
from pathlib import Path
from typing import Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataLoader:
    """Loads transformed data into SQLite database."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize loader with configuration."""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.db_path = self.config['data']['database']
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
    
    def create_schema(self, conn: sqlite3.Connection):
        """Create database schema with tables and indexes."""
        logger.info("Creating database schema...")
        
        cursor = conn.cursor()
        
        # Clients table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                client_id TEXT PRIMARY KEY,
                first_name TEXT,
                last_name TEXT,
                email TEXT,
                phone TEXT,
                created_date DATE,
                first_activity_date DATE,
                revenue_ytd REAL,
                is_active BOOLEAN,
                is_new_client BOOLEAN,
                is_active_in_period BOOLEAN
            )
        """)
        
        # Patients table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                patient_id TEXT PRIMARY KEY,
                patient_name TEXT,
                species TEXT,
                breed TEXT,
                client_id TEXT,
                last_visit_date DATE,
                created_date DATE,
                FOREIGN KEY (client_id) REFERENCES clients(client_id)
            )
        """)
        
        # Invoices table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                invoice_id TEXT PRIMARY KEY,
                client_id TEXT,
                patient_id TEXT,
                patient_name TEXT,
                invoice_date DATE,
                total_amount REAL,
                status TEXT,
                FOREIGN KEY (client_id) REFERENCES clients(client_id),
                FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
            )
        """)
        
        # Appointments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_name TEXT,
                owner_name TEXT,
                owner_last_name TEXT,
                appointment_date DATE,
                is_completed BOOLEAN,
                client_showed BOOLEAN
            )
        """)
        
        # Receipts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS receipts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                receipt_date DATE,
                invoice_id TEXT,
                invoice_total REAL,
                FOREIGN KEY (invoice_id) REFERENCES invoices(invoice_id)
            )
        """)
        
        # Marketing spend table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS marketing_spend (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                period_start DATE,
                period_end DATE,
                total_spend REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for better query performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_clients_active ON clients(is_active_in_period)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_clients_new ON clients(is_new_client)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_date ON invoices(invoice_date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_client ON invoices(client_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_appointments_date ON appointments(appointment_date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_client ON patients(client_id)")
        
        conn.commit()
        logger.info("Database schema created successfully")
    
    def create_views(self, conn: sqlite3.Connection):
        """Create useful views for common queries."""
        logger.info("Creating database views...")
        
        cursor = conn.cursor()
        
        # Active clients view
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS v_active_clients AS
            SELECT 
                c.*,
                COUNT(DISTINCT i.invoice_id) as invoice_count,
                SUM(i.total_amount) as total_spent,
                MAX(i.invoice_date) as last_invoice_date
            FROM clients c
            LEFT JOIN invoices i ON c.client_id = i.client_id
            WHERE c.is_active_in_period = 1
            GROUP BY c.client_id
        """)
        
        # New clients view
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS v_new_clients AS
            SELECT 
                c.*,
                COUNT(DISTINCT i.invoice_id) as invoice_count,
                SUM(i.total_amount) as total_spent
            FROM clients c
            LEFT JOIN invoices i ON c.client_id = i.client_id
            WHERE c.is_new_client = 1
            GROUP BY c.client_id
        """)
        
        # Monthly revenue view
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS v_monthly_revenue AS
            SELECT 
                strftime('%Y-%m', invoice_date) as month,
                COUNT(DISTINCT invoice_id) as invoice_count,
                COUNT(DISTINCT client_id) as unique_clients,
                SUM(total_amount) as total_revenue,
                AVG(total_amount) as avg_invoice_amount
            FROM invoices
            WHERE invoice_date IS NOT NULL
            GROUP BY strftime('%Y-%m', invoice_date)
            ORDER BY month
        """)
        
        # Client lifetime value view
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS v_client_lifetime_value AS
            SELECT 
                c.client_id,
                c.first_name,
                c.last_name,
                c.first_activity_date,
                COUNT(DISTINCT i.invoice_id) as total_transactions,
                SUM(i.total_amount) as total_spent,
                AVG(i.total_amount) as avg_transaction,
                MAX(i.invoice_date) as last_transaction_date,
                julianday(MAX(i.invoice_date)) - julianday(MIN(i.invoice_date)) as days_as_client
            FROM clients c
            LEFT JOIN invoices i ON c.client_id = i.client_id
            GROUP BY c.client_id
            HAVING total_transactions > 0
        """)
        
        conn.commit()
        logger.info("Database views created successfully")
    
    def clear_tables(self, conn: sqlite3.Connection):
        """Clear all data from tables (for refresh)."""
        logger.info("Clearing existing data...")
        
        cursor = conn.cursor()
        cursor.execute("DELETE FROM receipts")
        cursor.execute("DELETE FROM appointments")
        cursor.execute("DELETE FROM invoices")
        cursor.execute("DELETE FROM patients")
        cursor.execute("DELETE FROM clients")
        cursor.execute("DELETE FROM marketing_spend")
        conn.commit()
        
        logger.info("Existing data cleared")
    
    def load_data(self, transformed_data: Dict[str, pd.DataFrame], 
                  refresh: bool = True):
        """
        Load transformed data into database.
        
        Args:
            transformed_data: Dictionary of transformed DataFrames
            refresh: If True, clear existing data before loading
        """
        logger.info("Loading data into database...")
        
        conn = sqlite3.connect(self.db_path)
        
        try:
            # Create schema if not exists
            self.create_schema(conn)
            
            # Clear existing data if refresh
            if refresh:
                self.clear_tables(conn)
            
            # Load each table
            if 'clients' in transformed_data:
                df = transformed_data['clients'].copy()
                # Convert date columns to string for SQLite
                date_cols = ['created_date', 'first_activity_date']
                for col in date_cols:
                    if col in df.columns:
                        df[col] = df[col].astype(str).replace('NaT', None)
                
                df.to_sql('clients', conn, if_exists='append', index=False)
                logger.info(f"Loaded {len(df)} clients")
            
            if 'patients' in transformed_data:
                df = transformed_data['patients'].copy()
                date_cols = ['last_visit_date', 'created_date']
                for col in date_cols:
                    if col in df.columns:
                        df[col] = df[col].astype(str).replace('NaT', None)
                
                df.to_sql('patients', conn, if_exists='append', index=False)
                logger.info(f"Loaded {len(df)} patients")
            
            if 'invoices' in transformed_data:
                df = transformed_data['invoices'].copy()
                if 'invoice_date' in df.columns:
                    df['invoice_date'] = df['invoice_date'].astype(str).replace('NaT', None)
                
                df.to_sql('invoices', conn, if_exists='append', index=False)
                logger.info(f"Loaded {len(df)} invoices")
            
            if 'appointments' in transformed_data:
                df = transformed_data['appointments'].copy()
                if 'appointment_date' in df.columns:
                    df['appointment_date'] = df['appointment_date'].astype(str).replace('NaT', None)
                
                df.to_sql('appointments', conn, if_exists='append', index=False)
                logger.info(f"Loaded {len(df)} appointments")
            
            if 'receipts' in transformed_data:
                df = transformed_data['receipts'].copy()
                if 'receipt_date' in df.columns:
                    df['receipt_date'] = df['receipt_date'].astype(str).replace('NaT', None)
                
                df.to_sql('receipts', conn, if_exists='append', index=False)
                logger.info(f"Loaded {len(df)} receipts")
            
            # Load marketing spend
            if '_metadata' in transformed_data:
                metadata = transformed_data['_metadata']
                if 'marketing_spend' in metadata and metadata['marketing_spend']:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO marketing_spend (period_start, period_end, total_spend)
                        VALUES (?, ?, ?)
                    """, (
                        self.config['date_range']['start_date'],
                        self.config['date_range']['end_date'],
                        metadata['marketing_spend']
                    ))
                    conn.commit()
                    logger.info(f"Loaded marketing spend: ${metadata['marketing_spend']:,.2f}")
            
            # Create views
            self.create_views(conn)
            
            logger.info("Data loading complete")
            
        finally:
            conn.close()
    
    def get_connection(self) -> sqlite3.Connection:
        """Get a connection to the database."""
        return sqlite3.connect(self.db_path)


def main():
    """Test loading functionality."""
    from extract import DataExtractor
    from transform import DataTransformer
    
    # Extract and transform
    extractor = DataExtractor()
    raw_data = extractor.extract_all()
    
    transformer = DataTransformer()
    transformed_data = transformer.transform_all(raw_data)
    
    # Load
    loader = DataLoader()
    loader.load_data(transformed_data)
    
    # Query to verify
    conn = loader.get_connection()
    cursor = conn.cursor()
    
    print("\n=== Database Summary ===")
    
    tables = ['clients', 'patients', 'invoices', 'appointments', 'receipts', 'marketing_spend']
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"{table.capitalize()}: {count} records")
    
    # Test views
    cursor.execute("SELECT COUNT(*) FROM v_active_clients")
    active = cursor.fetchone()[0]
    print(f"\nActive clients: {active}")
    
    cursor.execute("SELECT COUNT(*) FROM v_new_clients")
    new = cursor.fetchone()[0]
    print(f"New clients: {new}")
    
    conn.close()


if __name__ == "__main__":
    main()


