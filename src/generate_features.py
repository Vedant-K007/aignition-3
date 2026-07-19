import argparse
import os
import glob
import pandas as pd
import numpy as np
from data_cleaner import DataCleaner

def create_features(data_dir, out_file):
    print(f"Reading all CSV data from {data_dir}...")
    cleaner = DataCleaner()
    
    dfs = []
    
    # Recursively find all CSVs
    csv_files = glob.glob(os.path.join(data_dir, '**', '*.csv'), recursive=True)
    
    for f in csv_files:
        print(f"Processing {f}...")
        cleaned = cleaner.detect_and_clean(f)
        if not cleaned.empty:
            dfs.append(cleaned)
            
    if not dfs:
        raise ValueError(f"No valid CSV datasets found in {data_dir}.")
        
    unified_df = pd.concat(dfs, ignore_index=True)
    unified_df = cleaner.extract_time_features(unified_df)
    
    # Feature engineering for aggregate periods
    df = unified_df.copy()
    
    # Advanced KPIs
    df['CTR'] = np.where(df['Impressions'] > 0, df['Clicks'] / df['Impressions'], 0)
    df['CPC'] = np.where(df['Clicks'] > 0, df['Spend'] / df['Clicks'], 0)
    df['CPM'] = np.where(df['Impressions'] > 0, (df['Spend'] / df['Impressions']) * 1000, 0)
    
    # Sort by date for rolling/lag features
    df = df.sort_values(by=['Channel', 'Campaign', 'Date'])
    
    # Group by Channel and Campaign
    grouped = df.groupby(['Channel', 'Campaign'])
    
    # Lags
    df['revenue_lag_1'] = grouped['Revenue'].shift(1)
    df['revenue_lag_7'] = grouped['Revenue'].shift(7)
    df['spend_lag_1'] = grouped['Spend'].shift(1)
    
    # Rolling stats (7d and 30d)
    df['rolling_7d_spend'] = grouped['Spend'].transform(lambda x: x.rolling(7, min_periods=1).mean())
    df['rolling_30d_spend'] = grouped['Spend'].transform(lambda x: x.rolling(30, min_periods=1).mean())
    df['rolling_30d_spend_std'] = grouped['Spend'].transform(lambda x: x.rolling(30, min_periods=1).std()).fillna(0)
    
    df['rolling_7d_revenue'] = grouped['Revenue'].transform(lambda x: x.rolling(7, min_periods=1).mean())
    df['rolling_30d_revenue'] = grouped['Revenue'].transform(lambda x: x.rolling(30, min_periods=1).mean())
    
    # Historical ROAS
    df['historical_roas'] = np.where(df['rolling_30d_spend'] > 0, df['rolling_30d_revenue'] / df['rolling_30d_spend'], 0)
    
    # Drop NAs created by lags, or fill with 0
    df = df.fillna(0)
    
    os.makedirs(os.path.dirname(out_file) if os.path.dirname(out_file) else '.', exist_ok=True)
    df.to_parquet(out_file, index=False)
    print(f"Advanced Features saved to {out_file} (Shape: {df.shape})")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-dir', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    
    create_features(args.data_dir, args.out)
