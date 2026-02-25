import os
import time
import logging
import requests
from web3 import Web3
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Configurable parameters (can be overridden via environment variables)
NUM_BLOCKS = int(os.getenv("NUM_BLOCKS", 100))          # Number of blocks to fetch
SLEEP_INTERVAL = float(os.getenv("SLEEP_INTERVAL", 0.2)) # Request interval (seconds)
MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))           # Maximum retries per block
BASE_DELAY = float(os.getenv("BASE_DELAY", 1))           # Base delay for retries (seconds)
MAX_CONSECUTIVE_FAILURES = int(os.getenv("MAX_CONSECUTIVE_FAILURES", 5))  # Consecutive failure threshold
MAX_TOTAL_FAILURES = int(os.getenv("MAX_TOTAL_FAILURES", 20))             # Total failure upper limit (exit if exceeded)
INFURA_API_KEY = os.getenv("INFURA_API_KEY", "YOUR_KEY_HERE")
SEPOLIA_ENDPOINT = f"https://sepolia.infura.io/v3/{INFURA_API_KEY}"

def main():
    # Connect to node
    w3 = Web3(Web3.HTTPProvider(SEPOLIA_ENDPOINT))
    if not w3.is_connected():
        logging.error("Failed to connect to Sepolia testnet, please check network or API Key")
        return
    
    # Get latest block number
    latest_block = w3.eth.block_number
    logging.info(f"Latest block number: {latest_block}")
    
    # Calculate start block
    start_block = max(0, latest_block - NUM_BLOCKS + 1)
    if start_block < 0:
        logging.warning("Block count exceeds available blocks, starting from block 0")
        start_block = 0
    
    # Initialize variables
    transactions = []
    consecutive_failures = 0
    total_failures = 0
    
    # Iterate through blocks
    for block_number in range(latest_block, start_block - 1, -1):
        # Check failure thresholds
        if total_failures >= MAX_TOTAL_FAILURES:
            logging.error("Too many total failures, stopping data fetching")
            break
        
        # Fetch block with retry mechanism
        for retry in range(MAX_RETRIES):
            try:
                block = w3.eth.get_block(block_number, full_transactions=True)
                # Reset consecutive failure counter
                consecutive_failures = 0
                
                # Process transactions
                if block.transactions:
                    for tx in block.transactions:
                        tx_data = {
                            'hash': tx.hash.hex(),
                            'from': tx['from'],
                            'to': tx.get('to', None),
                            'value': tx['value'],
                            'gas': tx['gas'],
                            'gasPrice': tx['gasPrice'],
                            'block_number': block.number,
                            'timestamp': block.timestamp
                        }
                        transactions.append(tx_data)
                
                logging.info(f"Successfully processed block {block_number}, containing {len(block.transactions)} transactions")
                break
                
            except (requests.exceptions.RequestException, ConnectionError) as e:
                logging.warning(f"Failed to fetch block {block_number} (retry {retry+1}/{MAX_RETRIES}): {str(e)}")
                time.sleep(BASE_DELAY * (2 ** retry))
            except Exception as e:
                logging.warning(f"Failed to fetch block {block_number} (retry {retry+1}/{MAX_RETRIES}): {str(e)}")
                time.sleep(BASE_DELAY * (2 ** retry))
        else:
            # All retries failed
            logging.warning(f"Block {block_number} ultimately failed, skipping")
            consecutive_failures += 1
            total_failures += 1
            
            # Check consecutive failures
            if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                logging.warning("Consecutive failures reached threshold, resetting counter and continuing with subsequent blocks, please check network")
                consecutive_failures = 0
        
        # Avoid rate limiting
        time.sleep(SLEEP_INTERVAL)
    
    # Save data
    if transactions:
        # Create data directory
        os.makedirs('data', exist_ok=True)
        
        # Convert to DataFrame
        df = pd.DataFrame(transactions)
        
        # Save as CSV
        output_path = 'data/raw_transactions.csv'
        df.to_csv(output_path, index=False, encoding='utf-8')
        logging.info(f"Data saved successfully, total {len(df)} transactions, saved to {output_path}")
    else:
        logging.warning("No transaction data fetched")

if __name__ == "__main__":
    main()