import streamlit as st
import pandas as pd
import plotly.express as px

@st.cache_data(ttl=600)
def load_data():
    try:
        cleaned = pd.read_csv('data/cleaned_transactions.csv')
        anomalies = pd.read_csv('data/anomalies.csv')
        stats = pd.read_csv('data/address_stats.csv')
        return cleaned, anomalies, stats
    except FileNotFoundError as e:
        st.error(f"Data file missing: {e}, please run fetch_data.py and analyze.py first")
        return None, None, None
    except Exception as e:
        st.error(f"Data loading failed: {e}")
        return None, None, None

def main():
    st.title("Ethereum Anomaly Transaction Detection Dashboard")
    
    # Sidebar
    with st.sidebar:
        st.header("Controls")
        if st.button("🔄 Refresh Data"):
            st.cache_data.clear()
            st.rerun()
    
    # Load data
    cleaned, anomalies, stats = load_data()
    
    # Check if data loading was successful
    if cleaned is None:
        st.stop()
    
    # Metric cards
    st.header("Overview Metrics")
    col1, col2, col3 = st.columns(3)
    
    total_tx = len(cleaned) if not cleaned.empty else 0
    anomaly_tx = len(anomalies) if not anomalies.empty else 0
    anomaly_ratio = f"{anomaly_tx/total_tx*100:.2f}%" if total_tx > 0 else "0%"
    
    col1.metric("Total Transactions", total_tx)
    col2.metric("Anomaly Transactions", anomaly_tx)
    col3.metric("Anomaly Ratio", anomaly_ratio)
    
    # Transaction amount distribution histogram
    st.header("Transaction Amount Distribution")
    if not cleaned.empty:
        fig = px.histogram(cleaned, x='value_eth', nbins=50, title='Transaction Amount Distribution (ETH)', log_y=True)
        st.plotly_chart(fig)
    else:
        st.info("No transaction data")
    
    # Anomaly transaction details table
    st.header("Anomaly Transaction Details")
    if not anomalies.empty:
        # Select key columns
        display_cols = ['hash', 'from', 'to', 'value_eth', 'reason', 'block_number']
        # Configure column display
        column_config = {
            'hash': st.column_config.TextColumn(
                "Transaction Hash",
                help="Full transaction hash",
                width="medium"
            ),
            'value_eth': st.column_config.NumberColumn(
                "Amount (ETH)",
                format="%.6f"
            )
        }
        st.dataframe(anomalies[display_cols], column_config=column_config)
    else:
        st.info("No anomaly transactions")
    
    # Address transaction amount top 20 bar chart
    st.header("Address Transaction Amount Ranking")
    if not stats.empty:
        stats_top20 = stats.nlargest(20, 'total_eth')
        # Create truncated address column
        stats_top20['address_short'] = stats_top20['address'].str[:6] + '...' + stats_top20['address'].str[-4:]
        fig = px.bar(stats_top20, x='address_short', y='total_eth', title='Top 20 Addresses by Total ETH')
        st.plotly_chart(fig)
    else:
        st.info("No address statistics data")
    
    # Anomaly reason distribution pie chart
    st.header("Anomaly Reason Distribution")
    if not anomalies.empty:
        # Split and flatten reasons
        reasons_flat = anomalies['reason'].str.split(',').explode().str.strip()
        reasons_flat = reasons_flat[reasons_flat != '']
        if not reasons_flat.empty:
            reason_counts = reasons_flat.value_counts()
            fig = px.pie(names=reason_counts.index, values=reason_counts.values, title='Anomaly Reason Distribution')
            st.plotly_chart(fig)
        else:
            st.info("No anomaly reason data")
    else:
        st.info("No anomaly data")

if __name__ == "__main__":
    main()