"""
Metrics calculation module for veterinary hospital BI dashboard.
Calculates key business metrics from the database.
"""

import sqlite3
import pandas as pd
import yaml
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MetricsCalculator:
    """Calculates business metrics from the database."""
    
    def __init__(self, db_path: str = None, config_path: str = "config/config.yaml"):
        """Initialize metrics calculator."""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.db_path = db_path or self.config['data']['database']
        self.start_date = self.config['date_range']['start_date']
        self.end_date = self.config['date_range']['end_date']
        self.client_lifespan_years = self.config['business_rules']['client_lifespan_years']
        self.retention_lookback_months = self.config['business_rules']['retention_lookback_months']
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        return sqlite3.connect(self.db_path)
    
    def calculate_new_clients(self) -> int:
        """
        Calculate number of new clients in the period.
        New client = first activity date falls within the date range.
        """
        conn = self.get_connection()
        
        query = """
            SELECT COUNT(DISTINCT client_id) as new_clients
            FROM clients
            WHERE is_new_client = 1
        """
        
        result = pd.read_sql_query(query, conn)
        conn.close()
        
        new_clients = int(result['new_clients'].iloc[0])
        logger.info(f"New clients: {new_clients}")
        return new_clients
    
    def calculate_active_clients(self, start_date: str = None, end_date: str = None) -> int:
        """
        Calculate number of active clients in the period.
        Active client = had at least one transaction in the date range.
        """
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        conn = self.get_connection()
        
        query = """
            SELECT COUNT(DISTINCT client_id) as active_clients
            FROM invoices
            WHERE invoice_date BETWEEN ? AND ?
        """
        
        result = pd.read_sql_query(query, conn, params=[start, end])
        conn.close()
        
        active_clients = int(result['active_clients'].iloc[0])
        logger.info(f"Active clients: {active_clients}")
        return active_clients
    
    def calculate_cac(self, start_date: str = None, end_date: str = None) -> Optional[float]:
        """
        Calculate Customer Acquisition Cost.
        CAC = Total marketing spend / Number of new clients
        """
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        conn = self.get_connection()
        
        # Get marketing spend
        query_spend = """
            SELECT SUM(total_spend) as total_marketing_spend
            FROM marketing_spend
            WHERE period_start = ? AND period_end = ?
        """
        
        spend_result = pd.read_sql_query(
            query_spend, conn, 
            params=[start, end]
        )
        
        marketing_spend = spend_result['total_marketing_spend'].iloc[0]
        
        conn.close()
        
        if pd.isna(marketing_spend) or marketing_spend == 0:
            logger.warning("No marketing spend data available")
            return None
        
        new_clients = self.calculate_new_clients()
        
        if new_clients == 0:
            logger.warning("No new clients to calculate CAC")
            return None
        
        cac = marketing_spend / new_clients
        logger.info(f"CAC: ${cac:.2f}")
        return cac
    
    def calculate_retention_rate(self, start_date: str = None, end_date: str = None) -> Optional[float]:
        """
        Calculate client retention rate.
        Retention = (Clients active in current period who were also active in prior period) / 
                    Clients active in prior period
        """
        start_str = start_date or self.start_date
        end_str = end_date or self.end_date
        
        conn = self.get_connection()
        
        # Parse dates
        start = pd.to_datetime(start_str)
        end = pd.to_datetime(end_str)
        
        # Calculate prior period (same length as current period)
        period_length = (end - start).days
        prior_start = start - timedelta(days=period_length)
        prior_end = start - timedelta(days=1)
        
        # Get clients active in prior period
        query_prior = """
            SELECT DISTINCT client_id
            FROM invoices
            WHERE invoice_date >= ? AND invoice_date <= ?
        """
        
        prior_clients = pd.read_sql_query(
            query_prior, conn,
            params=[prior_start.strftime('%Y-%m-%d'), prior_end.strftime('%Y-%m-%d')]
        )
        
        # Get clients active in current period
        query_current = """
            SELECT DISTINCT client_id
            FROM invoices
            WHERE invoice_date >= ? AND invoice_date <= ?
        """
        
        current_clients = pd.read_sql_query(
            query_current, conn,
            params=[start_str, end_str]
        )
        
        conn.close()
        
        if len(prior_clients) == 0:
            logger.warning("No clients in prior period to calculate retention")
            return None
        
        # Find clients in both periods (retained)
        prior_ids = set(prior_clients['client_id'])
        current_ids = set(current_clients['client_id'])
        retained_ids = prior_ids.intersection(current_ids)
        
        retention_rate = (len(retained_ids) / len(prior_ids)) * 100
        logger.info(f"Retention rate: {retention_rate:.1f}%")
        return retention_rate
    
    def calculate_appointment_show_rate(self, start_date: str = None, end_date: str = None) -> Optional[float]:
        """
        Calculate appointment show rate.
        Show Rate = (Appointments where client showed up / Total scheduled appointments) * 100
        """
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        conn = self.get_connection()
        
        query = """
            SELECT 
                COUNT(*) as total_appointments,
                SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) as showed_up
            FROM appointments
            WHERE appointment_date IS NOT NULL
                AND appointment_date BETWEEN ? AND ?
        """
        
        result = pd.read_sql_query(query, conn, params=[start, end])
        conn.close()
        
        total = result['total_appointments'].iloc[0]
        showed = result['showed_up'].iloc[0]
        
        if total == 0:
            logger.warning("No appointments to calculate show rate")
            return None
        
        show_rate = (showed / total) * 100
        logger.info(f"Appointment show rate: {show_rate:.1f}%")
        return show_rate
    
    def calculate_average_transaction_value(self, start_date: str = None, end_date: str = None) -> Optional[float]:
        """
        Calculate average transaction value.
        ATV = Total invoice amount / Number of transactions
        """
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        conn = self.get_connection()
        
        query = """
            SELECT 
                AVG(total_amount) as avg_transaction,
                COUNT(*) as transaction_count
            FROM invoices
            WHERE total_amount > 0
                AND invoice_date BETWEEN ? AND ?
        """
        
        result = pd.read_sql_query(query, conn, params=[start, end])
        conn.close()
        
        atv = result['avg_transaction'].iloc[0]
        count = result['transaction_count'].iloc[0]
        
        if pd.isna(atv) or count == 0:
            logger.warning("No transactions to calculate ATV")
            return None
        
        logger.info(f"Average transaction value: ${atv:.2f} ({count} transactions)")
        return atv
    
    # Customer Lifetime Value calculation removed per user request
    # CLV was inflated due to short timeframe extrapolation
    
    def calculate_all_metrics(self, start_date: str = None, end_date: str = None) -> Dict[str, Optional[float]]:
        """Calculate all business metrics."""
        logger.info("Calculating all metrics...")
        
        metrics = {
            'new_clients': self.calculate_new_clients(),
            'active_clients': self.calculate_active_clients(start_date, end_date),
            'cac': self.calculate_cac(start_date, end_date),
            'retention_rate': self.calculate_retention_rate(start_date, end_date),
            'appointment_show_rate': self.calculate_appointment_show_rate(start_date, end_date),
            'avg_transaction_value': self.calculate_average_transaction_value(start_date, end_date)
        }
        
        logger.info("Metrics calculation complete")
        return metrics
    
    def get_monthly_metrics(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """Get metrics broken down by month."""
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        # Convert to YYYY-MM format for comparison
        start_month = start[:7]  # '2025-01-01' -> '2025-01'
        end_month = end[:7]
        
        conn = self.get_connection()
        
        query = """
            SELECT * FROM v_monthly_revenue
            WHERE month BETWEEN ? AND ?
            ORDER BY month
        """
        
        monthly_data = pd.read_sql_query(query, conn, params=[start_month, end_month])
        conn.close()
        
        return monthly_data
    
    def get_top_clients(self, limit: int = 20, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """Get top clients by lifetime value, filtered by date range."""
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        conn = self.get_connection()
        
        query = f"""
            SELECT 
                c.client_id,
                c.first_name,
                c.last_name,
                SUM(i.total_amount) as total_spent,
                COUNT(i.invoice_id) as total_transactions,
                AVG(i.total_amount) as avg_transaction,
                CAST(JULIANDAY(?) - JULIANDAY(MIN(i.invoice_date)) AS INTEGER) as days_as_client
            FROM clients c
            JOIN invoices i ON c.client_id = i.client_id
            WHERE i.invoice_date BETWEEN ? AND ?
            GROUP BY c.client_id, c.first_name, c.last_name
            ORDER BY total_spent DESC
            LIMIT {limit}
        """
        
        top_clients = pd.read_sql_query(query, conn, params=[end, start, end])
        conn.close()
        
        return top_clients
    
    def get_new_clients_trend(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """Get new clients by month, filtered by date range."""
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        # Convert to YYYY-MM format
        start_month = start[:7]
        end_month = end[:7]
        
        conn = self.get_connection()
        
        query = """
            SELECT 
                strftime('%Y-%m', first_activity_date) as month,
                COUNT(*) as new_clients
            FROM clients
            WHERE is_new_client = 1
                AND first_activity_date IS NOT NULL
            GROUP BY strftime('%Y-%m', first_activity_date)
            HAVING month BETWEEN ? AND ?
            ORDER BY month
        """
        
        trend = pd.read_sql_query(query, conn, params=[start_month, end_month])
        conn.close()
        
        return trend
    
    def get_retention_trend(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """
        Calculate retention rate for each month, filtered by date range.
        For each month, compare to the previous month.
        """
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        # Convert to YYYY-MM format
        start_month = start[:7]
        end_month = end[:7]
        
        conn = self.get_connection()
        
        query = """
            SELECT 
                strftime('%Y-%m', invoice_date) as month,
                client_id
            FROM invoices
            WHERE invoice_date IS NOT NULL
            GROUP BY strftime('%Y-%m', invoice_date), client_id
            ORDER BY month
        """
        
        monthly_clients = pd.read_sql_query(query, conn)
        conn.close()
        
        if len(monthly_clients) == 0:
            return pd.DataFrame(columns=['month', 'retention_rate'])
        
        # Filter out any NULL months and calculate retention for each month
        monthly_clients = monthly_clients[monthly_clients['month'].notna()]
        months = sorted(monthly_clients['month'].unique())
        retention_data = []
        
        for i in range(1, len(months)):
            prev_month = months[i-1]
            curr_month = months[i]
            
            # Only include months within the selected date range
            if curr_month < start_month or curr_month > end_month:
                continue
            
            prev_clients = set(monthly_clients[monthly_clients['month'] == prev_month]['client_id'])
            curr_clients = set(monthly_clients[monthly_clients['month'] == curr_month]['client_id'])
            
            if len(prev_clients) > 0:
                retained = len(prev_clients.intersection(curr_clients))
                retention_rate = (retained / len(prev_clients)) * 100
                
                retention_data.append({
                    'month': curr_month,
                    'retention_rate': retention_rate,
                    'retained_clients': retained,
                    'previous_clients': len(prev_clients)
                })
        
        return pd.DataFrame(retention_data)
    
    def get_show_rate_by_month(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """Get appointment show rate by month, filtered by date range."""
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        # Convert to YYYY-MM format
        start_month = start[:7]
        end_month = end[:7]
        
        conn = self.get_connection()
        
        query = """
            SELECT 
                strftime('%Y-%m', appointment_date) as month,
                COUNT(*) as total_appointments,
                SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) as showed_up,
                ROUND(100.0 * SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) as show_rate
            FROM appointments
            WHERE appointment_date IS NOT NULL
            GROUP BY strftime('%Y-%m', appointment_date)
            HAVING month BETWEEN ? AND ?
            ORDER BY month
        """
        
        show_rate = pd.read_sql_query(query, conn, params=[start_month, end_month])
        conn.close()
        
        return show_rate
    
    def get_appointment_hourly_distribution(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """Get appointment distribution by hour of day."""
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        conn = self.get_connection()
        
        query = """
            SELECT 
                CAST(strftime('%H', appointment_date) AS INTEGER) as hour,
                COUNT(*) as appointment_count,
                SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) as showed_up,
                SUM(CASE WHEN client_showed = 0 THEN 1 ELSE 0 END) as no_shows,
                ROUND(100.0 * SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) as show_rate
            FROM appointments
            WHERE appointment_date IS NOT NULL
                AND appointment_date >= ? AND appointment_date <= ?
            GROUP BY hour
            ORDER BY hour
        """
        
        hourly = pd.read_sql_query(query, conn, params=[start, end])
        conn.close()
        
        return hourly
    
    def get_appointment_day_of_week(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """Get appointment distribution by day of week."""
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        conn = self.get_connection()
        
        query = """
            SELECT 
                CASE CAST(strftime('%w', appointment_date) AS INTEGER)
                    WHEN 0 THEN 'Sunday'
                    WHEN 1 THEN 'Monday'
                    WHEN 2 THEN 'Tuesday'
                    WHEN 3 THEN 'Wednesday'
                    WHEN 4 THEN 'Thursday'
                    WHEN 5 THEN 'Friday'
                    WHEN 6 THEN 'Saturday'
                END as day_of_week,
                CASE CAST(strftime('%w', appointment_date) AS INTEGER)
                    WHEN 0 THEN 0
                    WHEN 1 THEN 1
                    WHEN 2 THEN 2
                    WHEN 3 THEN 3
                    WHEN 4 THEN 4
                    WHEN 5 THEN 5
                    WHEN 6 THEN 6
                END as dow_order,
                COUNT(*) as total_appointments,
                SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) as showed_up,
                ROUND(100.0 * SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) as show_rate
            FROM appointments
            WHERE appointment_date IS NOT NULL
                AND appointment_date >= ? AND appointment_date <= ?
            GROUP BY day_of_week, dow_order
            ORDER BY dow_order
        """
        
        dow = pd.read_sql_query(query, conn, params=[start, end])
        conn.close()
        
        return dow
    
    def get_appointment_daily_stats(self, start_date: str = None, end_date: str = None) -> Dict:
        """Get overall appointment utilization statistics."""
        start = start_date or self.start_date
        end = end_date or self.end_date
        
        conn = self.get_connection()
        
        # Get main stats
        query = """
            SELECT 
                COUNT(*) as total_appointments,
                COUNT(DISTINCT DATE(appointment_date)) as total_days,
                ROUND(COUNT(*) * 1.0 / NULLIF(COUNT(DISTINCT DATE(appointment_date)), 0), 1) as avg_appointments_per_day,
                SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) as total_showed,
                SUM(CASE WHEN client_showed = 0 THEN 1 ELSE 0 END) as total_no_shows,
                ROUND(100.0 * SUM(CASE WHEN client_showed = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 1) as overall_show_rate
            FROM appointments
            WHERE appointment_date IS NOT NULL
                AND appointment_date >= ? AND appointment_date <= ?
        """
        
        stats = pd.read_sql_query(query, conn, params=[start, end])
        
        # Get daily counts for max/min
        daily_query = """
            SELECT DATE(appointment_date) as date, COUNT(*) as daily_count
            FROM appointments
            WHERE appointment_date IS NOT NULL
                AND appointment_date >= ? AND appointment_date <= ?
            GROUP BY DATE(appointment_date)
        """
        
        daily_counts = pd.read_sql_query(daily_query, conn, params=[start, end])
        conn.close()
        
        if len(stats) > 0:
            max_per_day = int(daily_counts['daily_count'].max()) if len(daily_counts) > 0 else 0
            min_per_day = int(daily_counts['daily_count'].min()) if len(daily_counts) > 0 else 0
            
            return {
                'total_appointments': int(stats['total_appointments'].iloc[0]),
                'total_days': int(stats['total_days'].iloc[0]),
                'avg_per_day': float(stats['avg_appointments_per_day'].iloc[0]) if pd.notna(stats['avg_appointments_per_day'].iloc[0]) else 0.0,
                'total_showed': int(stats['total_showed'].iloc[0]),
                'total_no_shows': int(stats['total_no_shows'].iloc[0]),
                'show_rate': float(stats['overall_show_rate'].iloc[0]) if pd.notna(stats['overall_show_rate'].iloc[0]) else 0.0,
                'max_per_day': max_per_day,
                'min_per_day': min_per_day
            }
        return {}


def main():
    """Test metrics calculation."""
    calculator = MetricsCalculator()
    
    print("\n=== Business Metrics ===")
    metrics = calculator.calculate_all_metrics()
    
    print(f"\nNew Clients: {metrics['new_clients']}")
    print(f"Active Clients: {metrics['active_clients']}")
    print(f"Customer Acquisition Cost: ${metrics['cac']:.2f}" if metrics['cac'] else "CAC: N/A")
    print(f"Retention Rate: {metrics['retention_rate']:.1f}%" if metrics['retention_rate'] else "Retention: N/A")
    print(f"Appointment Show Rate: {metrics['appointment_show_rate']:.1f}%" if metrics['appointment_show_rate'] else "Show Rate: N/A")
    print(f"Average Transaction Value: ${metrics['avg_transaction_value']:.2f}" if metrics['avg_transaction_value'] else "ATV: N/A")
    
    print("\n=== Monthly Revenue ===")
    monthly = calculator.get_monthly_metrics()
    print(monthly.to_string(index=False))
    
    print("\n=== Top 10 Clients ===")
    top_clients = calculator.get_top_clients(limit=10)
    print(top_clients.to_string(index=False))


if __name__ == "__main__":
    main()


