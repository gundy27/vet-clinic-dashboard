"""
Streamlit dashboard for veterinary hospital business intelligence.
Main application file.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import yaml
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from pipeline.extract import DataExtractor
from pipeline.transform import DataTransformer
from pipeline.load import DataLoader
from pipeline.metrics import MetricsCalculator


# Page configuration
st.set_page_config(
    page_title="Vet Hospital Business Intelligence Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .metric-value {
        font-size: 2.5em;
        font-weight: bold;
        color: #1f77b4;
    }
    .metric-label {
        font-size: 1.2em;
        color: #555;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=3600)
def load_config():
    """Load configuration."""
    with open('config/config.yaml', 'r') as f:
        return yaml.safe_load(f)


@st.cache_data(ttl=3600)
def get_metrics(start_date: str, end_date: str):
    """Get all business metrics."""
    calculator = MetricsCalculator()
    return calculator.calculate_all_metrics(start_date, end_date)


@st.cache_data(ttl=3600)
def get_monthly_revenue(start_date: str, end_date: str):
    """Get monthly revenue data."""
    calculator = MetricsCalculator()
    return calculator.get_monthly_metrics(start_date, end_date)


@st.cache_data(ttl=3600)
def get_new_clients_trend(start_date: str, end_date: str):
    """Get new clients trend."""
    calculator = MetricsCalculator()
    return calculator.get_new_clients_trend(start_date, end_date)


@st.cache_data(ttl=3600)
def get_retention_trend(start_date: str, end_date: str):
    """Get retention trend."""
    calculator = MetricsCalculator()
    return calculator.get_retention_trend(start_date, end_date)


@st.cache_data(ttl=3600)
def get_show_rate_trend(start_date: str, end_date: str):
    """Get appointment show rate trend."""
    calculator = MetricsCalculator()
    return calculator.get_show_rate_by_month(start_date, end_date)


@st.cache_data(ttl=3600)
def get_top_clients(limit: int, start_date: str, end_date: str):
    """Get top clients."""
    calculator = MetricsCalculator()
    return calculator.get_top_clients(limit, start_date, end_date)


@st.cache_data(ttl=3600)
def get_appointment_hourly(start_date: str, end_date: str):
    """Get appointment hourly distribution."""
    calculator = MetricsCalculator()
    return calculator.get_appointment_hourly_distribution(start_date, end_date)


@st.cache_data(ttl=3600)
def get_appointment_day_of_week(start_date: str, end_date: str):
    """Get appointment day of week distribution."""
    calculator = MetricsCalculator()
    return calculator.get_appointment_day_of_week(start_date, end_date)


@st.cache_data(ttl=3600)
def get_appointment_daily_stats(start_date: str, end_date: str):
    """Get appointment daily statistics."""
    calculator = MetricsCalculator()
    return calculator.get_appointment_daily_stats(start_date, end_date)


def format_currency(value):
    """Format value as currency."""
    if value is None:
        return "N/A"
    return f"${value:,.2f}"


def format_percentage(value):
    """Format value as percentage."""
    if value is None:
        return "N/A"
    return f"{value:.1f}%"


def refresh_data():
    """Refresh all data from source files."""
    with st.spinner("Extracting data from CSV files..."):
        extractor = DataExtractor()
        raw_data = extractor.extract_all()
    
    with st.spinner("Transforming and cleaning data..."):
        transformer = DataTransformer()
        transformed_data = transformer.transform_all(raw_data)
    
    with st.spinner("Loading data into database..."):
        loader = DataLoader()
        loader.load_data(transformed_data, refresh=True)
    
    # Clear cache
    st.cache_data.clear()
    
    st.success("✅ Data refreshed successfully!")


def main():
    """Main dashboard application."""
    
    # Load config
    config = load_config()
    
    # Header
    st.title("🏥 " + config['dashboard']['title'])
    st.markdown("---")
    
    # Sidebar
    with st.sidebar:
        st.header("Controls")
        
        # Refresh button
        if st.button("🔄 Refresh Data", use_container_width=True):
            refresh_data()
        
        st.markdown("---")
        
        # Date range filter
        st.header("Date Range Filter")
        config_start = datetime.strptime(config['date_range']['start_date'], '%Y-%m-%d')
        config_end = datetime.strptime(config['date_range']['end_date'], '%Y-%m-%d')
        
        ui_start_date = st.date_input(
            "Start Date",
            value=config_start,
            min_value=config_start,
            max_value=config_end
        )
        
        ui_end_date = st.date_input(
            "End Date", 
            value=config_end,
            min_value=config_start,
            max_value=config_end
        )
        
        # Validate date range
        if ui_start_date > ui_end_date:
            st.error("Start date must be before end date")
            st.stop()
        
        # Convert to string format
        filter_start = ui_start_date.strftime('%Y-%m-%d')
        filter_end = ui_end_date.strftime('%Y-%m-%d')
        
        st.info(f"**Active Analysis Period**\n\n{filter_start} to {filter_end}")
        st.caption(f"Pipeline data range: {config['date_range']['start_date']} to {config['date_range']['end_date']}")
        st.caption("Note: 'New Clients' count remains fixed based on pipeline processing.")
        
        st.markdown("---")
        
        # Settings
        st.header("Settings")
        top_n = st.slider("Top Clients to Display", 5, 50, 20)
        
        st.markdown("---")
        st.caption("Last updated: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    # Check if database exists
    db_path = Path(config['data']['database'])
    if not db_path.exists():
        st.warning("⚠️ Database not found. Please refresh data to initialize.")
        if st.button("Initialize Data", type="primary"):
            refresh_data()
        return
    
    # Get metrics
    try:
        metrics = get_metrics(filter_start, filter_end)
    except Exception as e:
        st.error(f"Error loading metrics: {e}")
        st.info("Please try refreshing the data.")
        return
    
    # Key Metrics Row 1
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📊 New Clients",
            value=metrics['new_clients'] if metrics['new_clients'] else "N/A",
            help="Number of new clients acquired in the period"
        )
    
    with col2:
        st.metric(
            label="👥 Active Clients",
            value=metrics['active_clients'] if metrics['active_clients'] else "N/A",
            help="Number of clients with at least one transaction in the period"
        )
    
    with col3:
        st.metric(
            label="📅 Appointment Show Rate",
            value=format_percentage(metrics['appointment_show_rate']),
            help="Percentage of scheduled appointments where clients showed up"
        )
    
    with col4:
        st.metric(
            label="🔄 Retention Rate",
            value=format_percentage(metrics['retention_rate']),
            help="Percentage of clients from previous period who remained active"
        )
    
    # Key Metrics Row 2
    col5, col6 = st.columns(2)
    
    with col5:
        st.metric(
            label="💰 Customer Acquisition Cost",
            value=format_currency(metrics['cac']),
            help="Total marketing spend divided by new clients"
        )
    
    with col6:
        st.metric(
            label="💵 Avg Transaction Value",
            value=format_currency(metrics['avg_transaction_value']),
            help="Average invoice amount across all transactions"
        )
    
    st.markdown("---")
    
    # Charts Section
    st.header("📈 Trends & Analytics")
    
    # Row 1: New Clients and Revenue
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.subheader("New Clients Over Time")
        new_clients_df = get_new_clients_trend(filter_start, filter_end)
        
        if not new_clients_df.empty:
            fig = px.line(
                new_clients_df,
                x='month',
                y='new_clients',
                markers=True,
                title='Monthly New Client Acquisitions'
            )
            fig.update_layout(
                xaxis_title="Month",
                yaxis_title="New Clients",
                hovermode='x unified'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No new client data available")
    
    with col_right:
        st.subheader("Monthly Revenue")
        monthly_revenue = get_monthly_revenue(filter_start, filter_end)
        
        if not monthly_revenue.empty:
            fig = px.bar(
                monthly_revenue,
                x='month',
                y='total_revenue',
                title='Revenue by Month'
            )
            fig.update_layout(
                xaxis_title="Month",
                yaxis_title="Revenue ($)",
                hovermode='x unified'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No revenue data available")
    
    # Row 2: Retention and Show Rate
    col_left2, col_right2 = st.columns(2)
    
    with col_left2:
        st.subheader("Client Retention Trend")
        retention_df = get_retention_trend(filter_start, filter_end)
        
        if not retention_df.empty:
            fig = px.line(
                retention_df,
                x='month',
                y='retention_rate',
                markers=True,
                title='Month-over-Month Retention Rate'
            )
            fig.update_layout(
                xaxis_title="Month",
                yaxis_title="Retention Rate (%)",
                hovermode='x unified'
            )
            fig.add_hline(
                y=retention_df['retention_rate'].mean(),
                line_dash="dash",
                line_color="red",
                annotation_text="Average"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Not enough data to calculate retention trend")
    
    with col_right2:
        st.subheader("Appointment Show Rate")
        show_rate_df = get_show_rate_trend(filter_start, filter_end)
        
        if not show_rate_df.empty:
            fig = px.bar(
                show_rate_df,
                x='month',
                y='show_rate',
                title='Monthly Appointment Show Rate'
            )
            fig.update_layout(
                xaxis_title="Month",
                yaxis_title="Show Rate (%)",
                hovermode='x unified'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No show rate data available")
    
    # Row 3: Average Transaction Value Trend
    st.subheader("Average Transaction Value Over Time")
    
    if not monthly_revenue.empty:
        # Create a line chart for average transaction value
        fig = px.line(
            monthly_revenue,
            x='month',
            y='avg_invoice_amount',
            markers=True,
            title='Monthly Average Transaction Value'
        )
        fig.update_layout(
            xaxis_title="Month",
            yaxis_title="Average Transaction Value ($)",
            hovermode='x unified'
        )
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # Appointment Utilization Section
    st.header("📅 Appointment Utilization")
    
    # Get appointment utilization stats
    appt_stats = get_appointment_daily_stats(filter_start, filter_end)
    
    if appt_stats:
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                label="📊 Total Appointments",
                value=appt_stats['total_appointments'],
                help="Total scheduled appointments in the period"
            )
        
        with col2:
            st.metric(
                label="📈 Avg per Day",
                value=f"{appt_stats['avg_per_day']:.1f}",
                help="Average number of appointments per day"
            )
        
        with col3:
            st.metric(
                label="✅ Show Rate",
                value=format_percentage(appt_stats['show_rate']),
                help="Percentage of appointments where clients showed up"
            )
        
        with col4:
            st.metric(
                label="📉 No-Shows",
                value=appt_stats['total_no_shows'],
                help="Total number of no-shows"
            )
        
        # Additional stats
        col5, col6 = st.columns(2)
        with col5:
            st.metric(
                label="⬆️ Max per Day",
                value=appt_stats['max_per_day'],
                help="Maximum appointments in a single day"
            )
        with col6:
            st.metric(
                label="⬇️ Min per Day",
                value=appt_stats['min_per_day'],
                help="Minimum appointments in a single day"
            )
        
        st.markdown("---")
        
        # Hourly Distribution
        st.subheader("Appointments by Hour of Day")
        hourly_df = get_appointment_hourly(filter_start, filter_end)
        
        if not hourly_df.empty:
            # Create bar chart for hourly distribution
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                x=hourly_df['hour'].apply(lambda x: f"{int(x):02d}:00"),
                y=hourly_df['appointment_count'],
                name='Total Appointments',
                marker_color='lightblue',
                text=hourly_df['appointment_count'],
                textposition='outside'
            ))
            
            fig.add_trace(go.Bar(
                x=hourly_df['hour'].apply(lambda x: f"{int(x):02d}:00"),
                y=hourly_df['showed_up'],
                name='Showed Up',
                marker_color='green',
                text=hourly_df['showed_up'],
                textposition='outside'
            ))
            
            fig.update_layout(
                title='Appointment Distribution by Hour',
                xaxis_title="Hour of Day",
                yaxis_title="Number of Appointments",
                barmode='group',
                hovermode='x unified',
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Show rate by hour
            fig2 = px.bar(
                hourly_df,
                x=hourly_df['hour'].apply(lambda x: f"{int(x):02d}:00"),
                y='show_rate',
                title='Show Rate by Hour',
                labels={'show_rate': 'Show Rate (%)', 'x': 'Hour of Day'}
            )
            fig2.update_traces(marker_color='steelblue')
            fig2.add_hline(
                y=appt_stats['show_rate'],
                line_dash="dash",
                line_color="red",
                annotation_text=f"Overall Average ({appt_stats['show_rate']:.1f}%)"
            )
            fig2.update_layout(height=350)
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No hourly appointment data available")
        
        # Day of Week Distribution
        st.subheader("Appointments by Day of Week")
        dow_df = get_appointment_day_of_week(filter_start, filter_end)
        
        if not dow_df.empty:
            # Create bar chart for day of week
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                x=dow_df['day_of_week'],
                y=dow_df['total_appointments'],
                name='Total Appointments',
                marker_color='lightcoral',
                text=dow_df['total_appointments'],
                textposition='outside'
            ))
            
            fig.add_trace(go.Bar(
                x=dow_df['day_of_week'],
                y=dow_df['showed_up'],
                name='Showed Up',
                marker_color='darkgreen',
                text=dow_df['showed_up'],
                textposition='outside'
            ))
            
            fig.update_layout(
                title='Appointment Distribution by Day of Week',
                xaxis_title="Day of Week",
                yaxis_title="Number of Appointments",
                barmode='group',
                hovermode='x unified',
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Show rate by day of week
            fig2 = px.bar(
                dow_df,
                x='day_of_week',
                y='show_rate',
                title='Show Rate by Day of Week',
                labels={'show_rate': 'Show Rate (%)'}
            )
            fig2.update_traces(marker_color='teal')
            fig2.add_hline(
                y=appt_stats['show_rate'],
                line_dash="dash",
                line_color="red",
                annotation_text=f"Overall Average ({appt_stats['show_rate']:.1f}%)"
            )
            fig2.update_layout(height=350)
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No day of week appointment data available")
    
    st.markdown("---")
    
    # Top Clients Table
    st.header(f"🏆 Top {top_n} Clients by Lifetime Value")
    
    top_clients_df = get_top_clients(top_n, filter_start, filter_end)
    
    if not top_clients_df.empty:
        # Format the dataframe
        display_df = top_clients_df.copy()
        display_df['total_spent'] = display_df['total_spent'].apply(lambda x: f"${x:,.2f}")
        display_df['avg_transaction'] = display_df['avg_transaction'].apply(lambda x: f"${x:,.2f}")
        display_df['days_as_client'] = display_df['days_as_client'].apply(lambda x: f"{int(x)} days")
        
        display_df.columns = ['Client ID', 'First Name', 'Last Name', 'Total Spent', 
                              'Transactions', 'Avg Transaction', 'Days as Client']
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )
        
        # Download button
        csv = top_clients_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Top Clients CSV",
            data=csv,
            file_name=f"top_clients_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    else:
        st.info("No client data available")
    
    # Footer
    st.markdown("---")
    st.caption("Vet Hospital Business Intelligence Dashboard v1.0")


if __name__ == "__main__":
    main()


