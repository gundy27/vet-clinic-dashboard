"""
Data extraction module for veterinary hospital data.
Loads CSVs and Excel files from raw data directory.
"""

import pandas as pd
import yaml
from pathlib import Path
from typing import Dict, Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataExtractor:
    """Extracts raw data from CSV and Excel files."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize extractor with configuration."""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.raw_dir = Path(self.config['data']['raw_dir'])
        self.files = self.config['files']
    
    def load_animals(self) -> pd.DataFrame:
        """Load animals/patients data."""
        logger.info("Loading animals data...")
        file_path = self.raw_dir / self.files['animals']
        
        df = pd.read_csv(file_path, low_memory=False)
        logger.info(f"Loaded {len(df)} animal records")
        return df
    
    def load_contacts(self) -> pd.DataFrame:
        """Load contacts/clients data."""
        logger.info("Loading contacts data...")
        file_path = self.raw_dir / self.files['contacts']
        
        df = pd.read_csv(file_path, low_memory=False)
        logger.info(f"Loaded {len(df)} contact records")
        return df
    
    def load_appointments(self) -> pd.DataFrame:
        """Load appointment status data."""
        logger.info("Loading appointments data...")
        file_path = self.raw_dir / self.files['appointments']
        
        df = pd.read_csv(file_path, low_memory=False)
        logger.info(f"Loaded {len(df)} appointment records")
        return df
    
    def load_invoices(self) -> pd.DataFrame:
        """Load invoice/credit summary data."""
        logger.info("Loading invoices data...")
        file_path = self.raw_dir / self.files['invoices']
        
        df = pd.read_csv(file_path, low_memory=False)
        logger.info(f"Loaded {len(df)} invoice records")
        return df
    
    def load_receipts(self) -> pd.DataFrame:
        """Load receipts data."""
        logger.info("Loading receipts data...")
        file_path = self.raw_dir / self.files['receipts']
        
        df = pd.read_csv(file_path, low_memory=False)
        logger.info(f"Loaded {len(df)} receipt records")
        return df
    
    def load_marketing_spend(self) -> Optional[float]:
        """Extract marketing spend from P&L CSV or Excel file."""
        logger.info("Extracting marketing spend from P&L file...")
        
        # Check if P&L file is configured
        pnl_file_name = self.files.get('pnl_csv') or self.files.get('pnl_excel')
        if not pnl_file_name:
            logger.warning("No P&L file configured")
            return None
        
        file_path = self.raw_dir / pnl_file_name
        row_num = self.files.get('pnl_marketing_row')
        col_num = self.files.get('pnl_marketing_col')
        sheet_name = self.files.get('pnl_sheet_name', 'Summary P&L')  # Default sheet name
        
        if not row_num or not col_num:
            logger.warning("P&L marketing row or column not configured")
            return None
        
        try:
            # Check if file exists
            if not file_path.exists():
                logger.warning(f"P&L file not found: {file_path}")
                return None
            
            # Check if file is Excel or CSV
            if file_path.suffix.lower() in ['.xlsx', '.xls']:
                # Read Excel file
                logger.info(f"Reading Excel file: {file_path}, sheet: {sheet_name}")
                try:
                    df = pd.read_excel(file_path, sheet_name=sheet_name, header=None, engine='openpyxl')
                except Exception as excel_error:
                    logger.warning(f"Error reading Excel file with openpyxl: {excel_error}")
                    # Try without specifying engine
                    try:
                        df = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
                    except Exception as e2:
                        logger.error(f"Failed to read Excel file: {e2}")
                        return None
            else:
                # Read CSV file
                logger.info(f"Reading CSV file: {file_path}")
                df = pd.read_csv(file_path, header=None)
            
            # Get the marketing row (rows are 0-indexed in pandas, but config is 1-indexed)
            marketing_row = df.iloc[row_num - 1]
            
            # Get the specific column for 2025 YTD (columns are also 0-indexed in pandas, but config is 1-indexed)
            marketing_value = marketing_row.iloc[col_num - 1]
            
            # Clean the value - remove commas and spaces, convert to float
            if pd.notna(marketing_value):
                # Handle string values with commas and spaces
                if isinstance(marketing_value, str):
                    cleaned_value = marketing_value.replace(',', '').replace(' ', '').strip()
                    try:
                        marketing_spend = float(cleaned_value)
                        logger.info(f"Found marketing spend: ${marketing_spend:,.2f}")
                        return marketing_spend
                    except ValueError:
                        logger.warning(f"Could not convert marketing value to number: {marketing_value}")
                        return None
                elif isinstance(marketing_value, (int, float)):
                    logger.info(f"Found marketing spend: ${marketing_value:,.2f}")
                    return float(marketing_value)
            
            logger.warning("Could not find marketing spend value in specified location")
            return None
            
        except Exception as e:
            logger.error(f"Error loading marketing spend: {e}")
            return None
    
    def extract_all(self) -> Dict[str, pd.DataFrame]:
        """Extract all data sources."""
        logger.info("Starting full data extraction...")
        
        data = {
            'animals': self.load_animals(),
            'contacts': self.load_contacts(),
            'appointments': self.load_appointments(),
            'invoices': self.load_invoices(),
            'receipts': self.load_receipts()
        }
        
        # Add marketing spend as metadata
        marketing_spend = self.load_marketing_spend()
        data['_metadata'] = {'marketing_spend': marketing_spend}
        
        logger.info("Data extraction complete")
        return data


def main():
    """Test extraction functionality."""
    extractor = DataExtractor()
    data = extractor.extract_all()
    
    print("\n=== Extraction Summary ===")
    for name, df in data.items():
        if name == '_metadata':
            print(f"\nMetadata:")
            print(f"  Marketing Spend: ${df['marketing_spend']:,.2f}" if df['marketing_spend'] else "  Marketing Spend: Not found")
        else:
            print(f"\n{name.capitalize()}:")
            print(f"  Records: {len(df)}")
            print(f"  Columns: {len(df.columns)}")
            print(f"  Sample columns: {list(df.columns[:5])}")


if __name__ == "__main__":
    main()


