import os
import logging
import pandas as pd
import numpy as np
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Configurable parameters (can be overridden via environment variables)
HIGH_FREQ_MODE = os.getenv("HIGH_FREQ_MODE", "absolute")        # 'absolute' or 'relative'
HIGH_FREQ_THRESHOLD = int(os.getenv("HIGH_FREQ_THRESHOLD", 10))  # Absolute count threshold
HIGH_FREQ_RATIO = float(os.getenv("HIGH_FREQ_RATIO", 0.01))      # Relative ratio threshold
WEI_PER_ETH = 10**18
IQR_MULTIPLIER = float(os.getenv("IQR_MULTIPLIER", 1.5))         # Box plot multiplier
MIN_SAMPLES_FOR_IQR = int(os.getenv("MIN_SAMPLES_FOR_IQR", 10))  # Minimum samples for IQR detection

def main():
    # Check if raw data file exists
    raw_path = 'data/raw_transactions.csv'
    if not os.path.exists(raw_path):
        logging.error(f"Raw data file not found: {raw_path}, please run fetch_data.py first")
        return
    
    # Read raw data
    logging.info("Reading raw transaction data")
    df = pd.read_csv(raw_path)
    
    # Data cleaning
    logging.info("Starting data cleaning")
    
    # Filter zero-value transactions
    cleaned = df[df['value'] > 0].copy()
    
    # Unit conversion
    cleaned['value_eth'] = cleaned['value'] / WEI_PER_ETH
    
    # Handle missing values
    cleaned['to'] = cleaned['to'].fillna('')
    
    # Save cleaned data
    cleaned_path = 'data/cleaned_transactions.csv'
    cleaned.to_csv(cleaned_path, index=False, encoding='utf-8')
    logging.info(f"Cleaned data saved to {cleaned_path}, total {len(cleaned)} transactions")
    
    # Address statistics (by sender)
    logging.info("Generating address statistics")
    address_stats = cleaned.groupby('from').agg(
        tx_count=('hash', 'count'),
        total_eth=('value_eth', 'sum')
    ).reset_index()
    address_stats = address_stats.rename(columns={'from': 'address'})
    
    # Save address statistics
    stats_path = 'data/address_stats.csv'
    address_stats.to_csv(stats_path, index=False, encoding='utf-8')
    logging.info(f"Address statistics saved to {stats_path}")
    
    # Anomaly detection
    logging.info("Starting anomaly detection")
    
    # Initialize anomaly masks
    iqr_mask = pd.Series(False, index=cleaned.index)
    top1_mask = pd.Series(False, index=cleaned.index)
    freq_mask = pd.Series(False, index=cleaned.index)
    
    # Method A: Box plot rule (IQR)
    if len(cleaned) >= MIN_SAMPLES_FOR_IQR:
        q1 = cleaned['value_eth'].quantile(0.25)
        q3 = cleaned['value_eth'].quantile(0.75)
        iqr = q3 - q1
        
        if iqr > 0:
            lower_bound = q1 - IQR_MULTIPLIER * iqr
            upper_bound = q3 + IQR_MULTIPLIER * iqr
            iqr_mask = (cleaned['value_eth'] < lower_bound) | (cleaned['value_eth'] > upper_bound)
            logging.info(f"IQR detection completed, marked {iqr_mask.sum()} anomalies")
        else:
            logging.warning("IQR is 0, skipping this method")
    else:
        logging.warning(f"Insufficient samples ({len(cleaned)}), skipping IQR detection")
    
    # Method B: Top 1% large transactions
    if len(cleaned) > 0:
        threshold = cleaned['value_eth'].quantile(0.99)
        top1_mask = cleaned['value_eth'] > threshold
        logging.info(f"Top 1% detection completed, marked {top1_mask.sum()} anomalies")
    
    # Method C: High-frequency addresses
    if len(cleaned) > 0:
        # Calculate high-frequency threshold
        if HIGH_FREQ_MODE == 'absolute':
            freq_threshold = HIGH_FREQ_THRESHOLD
        else:  # relative
            freq_threshold = int(len(cleaned) * HIGH_FREQ_RATIO)
        
        # Lower bound protection
        freq_threshold = max(1, freq_threshold)
        
        # Get high-frequency addresses
        freq_addresses = address_stats[address_stats['tx_count'] > freq_threshold]['address'].tolist()
        freq_mask = cleaned['from'].isin(freq_addresses)
        logging.info(f"High-frequency address detection completed, marked {freq_mask.sum()} anomalies")
    
    # Merge anomalies
    conditions = {
        'iqr': iqr_mask,
        'top1': top1_mask,
        'freq': freq_mask
    }
    
    reasons = pd.Series('', index=cleaned.index)
    for name, mask in conditions.items():
        reasons[mask] = reasons[mask] + name + ','
    
    reasons = reasons.str.rstrip(',')
    anomaly_df = cleaned[reasons != ''].copy()
    anomaly_df['reason'] = reasons[reasons != '']
    
    # Deduplicate by transaction hash
    anomaly_df = anomaly_df.drop_duplicates(subset='hash')
    
    # Save anomaly data
    anomaly_path = 'data/anomalies.csv'
    anomaly_df.to_csv(anomaly_path, index=False, encoding='utf-8')
    logging.info(f"Anomaly transactions saved to {anomaly_path}, total {len(anomaly_df)} anomalies")
    
    # Empty data handling
    if len(cleaned) == 0:
        logging.warning("Cleaned data is empty, skipping anomaly detection")

if __name__ == "__main__":
    main()