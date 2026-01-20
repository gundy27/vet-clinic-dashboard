#!/usr/bin/env python3
"""
Main pipeline runner for veterinary hospital BI dashboard.
Executes the full ETL pipeline: Extract -> Transform -> Load
"""

import logging
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from pipeline.extract import DataExtractor
from pipeline.transform import DataTransformer
from pipeline.load import DataLoader
from pipeline.metrics import MetricsCalculator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Run the complete data pipeline."""
    
    logger.info("=" * 80)
    logger.info("VETERINARY HOSPITAL BI DASHBOARD - PIPELINE EXECUTION")
    logger.info("=" * 80)
    
    try:
        # Step 1: Extract
        logger.info("\n[STEP 1/4] EXTRACTING DATA...")
        logger.info("-" * 80)
        extractor = DataExtractor()
        raw_data = extractor.extract_all()
        logger.info("✓ Extraction complete")
        
        # Step 2: Transform
        logger.info("\n[STEP 2/4] TRANSFORMING DATA...")
        logger.info("-" * 80)
        transformer = DataTransformer()
        transformed_data = transformer.transform_all(raw_data)
        logger.info("✓ Transformation complete")
        
        # Step 3: Load
        logger.info("\n[STEP 3/4] LOADING DATA TO DATABASE...")
        logger.info("-" * 80)
        loader = DataLoader()
        loader.load_data(transformed_data, refresh=True)
        logger.info("✓ Loading complete")
        
        # Step 4: Calculate Metrics (verification)
        logger.info("\n[STEP 4/4] CALCULATING METRICS...")
        logger.info("-" * 80)
        calculator = MetricsCalculator()
        metrics = calculator.calculate_all_metrics()
        
        # Display results
        logger.info("\n" + "=" * 80)
        logger.info("PIPELINE EXECUTION COMPLETE - RESULTS SUMMARY")
        logger.info("=" * 80)
        
        print("\n📊 KEY BUSINESS METRICS")
        print("-" * 80)
        print(f"  New Clients:              {metrics['new_clients']}")
        print(f"  Active Clients:           {metrics['active_clients']}")
        
        if metrics['cac']:
            print(f"  Customer Acquisition Cost: ${metrics['cac']:,.2f}")
        else:
            print(f"  Customer Acquisition Cost: N/A")
        
        if metrics['retention_rate']:
            print(f"  Retention Rate:           {metrics['retention_rate']:.1f}%")
        else:
            print(f"  Retention Rate:           N/A")
        
        if metrics['appointment_show_rate']:
            print(f"  Appointment Show Rate:    {metrics['appointment_show_rate']:.1f}%")
        else:
            print(f"  Appointment Show Rate:    N/A")
        
        if metrics['avg_transaction_value']:
            print(f"  Avg Transaction Value:    ${metrics['avg_transaction_value']:,.2f}")
        else:
            print(f"  Avg Transaction Value:    N/A")
        
        print("\n" + "=" * 80)
        print("✅ SUCCESS! You can now run the dashboard with:")
        print("   streamlit run dashboard/app.py")
        print("=" * 80 + "\n")
        
        return 0
        
    except Exception as e:
        logger.error(f"\n❌ PIPELINE FAILED: {e}", exc_info=True)
        print("\n" + "=" * 80)
        print("❌ PIPELINE EXECUTION FAILED")
        print("=" * 80)
        print(f"\nError: {e}")
        print("\nPlease check:")
        print("  1. CSV files are in data/raw/ directory")
        print("  2. File names in config/config.yaml match your files")
        print("  3. Date formats in CSV files are consistent")
        print("  4. Excel file exists and has correct sheet/row")
        print("\n" + "=" * 80 + "\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())


