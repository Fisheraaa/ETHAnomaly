# Ethereum Anomaly Transaction Detection Prototype

> **Note:** As a first-year college student with limited in-depth knowledge and budget constraints, I haven't used models I'm not fully familiar with or built an actual deployment. However, implementing these enhancements would be straightforward thanks to my strong vibe-coding ability.

## Introduction
This project fetches the latest block transactions from the Ethereum Sepolia testnet(user can change to mainnet), detects anomalous transactions through multiple rules, and provides an interactive visualization dashboard.

## Tech Stack
- Python 3.8+
- Web3.py: Connect to Ethereum nodes
- Pandas / NumPy: Data processing
- Streamlit: Web application framework
- Plotly: Interactive charts

## Features
- **Data Fetching**: Automatically fetch transactions from the latest N blocks and save raw data.
- **Data Cleaning**: Filter zero-value transactions and convert amounts from wei to ETH.
- **Address Statistics**: Calculate transaction count and total ETH for each sending address.
- **Anomaly Detection**:
  - **Box Plot Rule (IQR)**: Mark transactions with amounts below Q1-1.5IQR or above Q3+1.5IQR (multiplier adjustable).
  - **Top 1% Large Transactions**: Mark transactions with amounts exceeding the 99th percentile.
  - **High-Frequency Addresses**: Mark all transactions from addresses with transaction counts exceeding the threshold (threshold can be configured as absolute count or relative ratio).
- **Visualization Dashboard**: Display overview metrics, amount distribution, anomaly list, address ranking, and anomaly reason distribution. Support manual data refresh.

## Quick Start

### 1. Prepare Environment
- Install Python 3.8 or higher.
- Register on [Infura](https://infura.io/) to get a Sepolia testnet API Key.

### 2. Clone Project and Install Dependencies
```bash
git clone <repository-url>
cd ETHAnomaly
pip install -r requirements.txt
```

### 3. Configure API Key

Copy `.env.example` to `.env` and fill in your Infura API Key:

```
INFURA_API_KEY=your_actual_key
```

Other optional configuration items (such as `NUM_BLOCKS`, `IQR_MULTIPLIER`, etc.) can also be set in `.env`.

### 4. Run Data Fetching

```bash
python fetch_data.py
```

This will generate `raw_transactions.csv` in the `data/` directory.

### 5. Run Cleaning and Anomaly Detection

```bash
python analyze.py
```

This will generate `cleaned_transactions.csv`, `address_stats.csv`, and `anomalies.csv`.

### 6. Start Visualization Dashboard

```bash
streamlit run app.py
```

The browser will automatically open `http://localhost:8501`. Click the "🔄 Refresh Data" button in the sidebar to manually clear the cache and reload the latest data.

## Parameter Tuning Instructions

All parameters can be configured via environment variables or the `.env` file:

- **`NUM_BLOCKS`**: Number of blocks to fetch, affecting data volume and detection thresholds.
- **`HIGH_FREQ_MODE` / `HIGH_FREQ_THRESHOLD` / `HIGH_FREQ_RATIO`**:
    - `absolute`: Fixed count threshold (e.g., 10 times).
    - `relative`: Relative ratio (e.g., 0.01 means 1% of total transactions), automatically adapting to data volume, with a minimum threshold of 1.
- **`IQR_MULTIPLIER`**: Increasing the multiplier will reduce anomaly marking, and vice versa.
- **`MIN_SAMPLES_FOR_IQR`**: Minimum number of samples required for IQR detection, skip if below this value.
- **`MAX_CONSECUTIVE_FAILURES` / `MAX_TOTAL_FAILURES`**: Control fault tolerance behavior during data fetching.

After modifying parameters, re-run `analyze.py` for the new thresholds to take effect.

## Robustness Analysis

- Filtering out `value=0` transactions may miss important contract calls (e.g., token transfers), causing false negatives.
- Improper handling of empty `to` fields (contract creation) affects the completeness of receiver address statistics.
- Only counting sender addresses fails to identify abnormal behavior from high-frequency receivers.
- IQR detection can become ineffective when data is highly concentrated or contains many duplicate values, requiring lower bound protection and fallback strategies.
- The batch-processing mode limits data freshness, making it impossible to respond to anomalous transactions in real time.

## Future Roadmap

### Short-term
- Add email alerts: automatically send notifications when anomalies are detected.
- Introduce a sliding window baseline: assess the relative abnormality of addresses by incorporating historical data.

### Mid-term
- Integrate machine learning models (e.g., Isolation Forest, Autoencoders) to enhance detection intelligence.
- Add time-series anomaly detection to monitor network-level metrics (e.g., transaction volume, gas price).

### Long-term
- Dockerize the application: enable containerized deployment for consistent environments.
- Deploy on AWS Free Tier: make the service publicly accessible for continuous operation.
- Support Ethereum Mainnet: switch networks via configuration and handle large-scale mainnet data.

## FAQ

**Q: What if some blocks fail during data fetching?**
A: The program will skip failed blocks and continue, but will stop if consecutive failures exceed the threshold or total failures exceed the upper limit. Check the network or adjust related parameters.

**Q: Why does the high-frequency address threshold sometimes mark all addresses in relative mode?**
A: When `int(len(cleaned) * HIGH_FREQ_RATIO)` results in 0, the program automatically increases it to 1 to avoid misjudgment. If a large number of addresses are still marked, check if `HIGH_FREQ_RATIO` is too large.

**Q: Why hasn't the visualization dashboard data been updated?**
A: The dashboard caches data for 10 minutes by default. You can wait for automatic refresh or click the "🔄 Refresh Data" button in the sidebar to force reload.

**Q: How to view only anomalies caused by high-frequency addresses?**
A: In `anomalies.csv`, transactions with `'freq'` in the `reason` column are high-frequency address anomalies. You can filter them using pandas.

## License

MIT
