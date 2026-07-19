import os
import pandas as pd
import numpy as np

def generate_synthetic_data(data_dir='./data'):
    os.makedirs(data_dir, exist_ok=True)
    np.random.seed(42)
    
    # Generate dates from 2024-01-01 to 2025-12-31
    dates = pd.date_range(start='2024-01-01', end='2025-12-31')
    
    channels = ['google ads', 'ms ads', 'meta ads', 'organic', 'affiliate']
    campaign_types = ['search', 'shopping', 'display', 'performance_max']
    
    records = []
    
    for d in dates:
        seasonality = 1.0 + 0.3 * np.sin(2 * np.pi * d.timetuple().tm_yday / 365.25)
        
        for c in channels:
            for ct in campaign_types:
                if c == 'organic' or c == 'affiliate':
                    if ct != 'search': continue
                
                spend = np.random.uniform(50, 1500) * seasonality if c in ['google ads', 'ms ads', 'meta ads'] else 0
                
                roas = np.random.uniform(2.5, 6.0) if spend > 0 else 0
                revenue = spend * roas if spend > 0 else np.random.uniform(100, 1000) * seasonality
                
                conversions = int(revenue / np.random.uniform(50, 150))
                
                records.append({
                    'date': d.strftime('%Y-%m-%d'),
                    'channel': c,
                    'campaign_type': ct,
                    'spend': round(spend, 2),
                    'conversions': conversions,
                    'revenue': round(revenue, 2)
                })
                
    df = pd.DataFrame(records)
    
    # We create ga4_conversions.csv and shopify_conversions.csv from this
    ga4_df = df.copy()
    
    shopify_records = []
    for d in dates:
        for c in channels:
            rev = df[(df['date'] == d.strftime('%Y-%m-%d')) & (df['channel'] == c)]['revenue'].sum()
            shopify_records.append({
                'date': d.strftime('%Y-%m-%d'),
                'order_id': f'ORD-{np.random.randint(100000, 999999)}',
                'source_medium': c,
                'total_price': round(rev * np.random.uniform(0.9, 1.1), 2)
            })
            
    shopify_df = pd.DataFrame(shopify_records)
    
    ga4_df.to_csv(f'{data_dir}/ga4_conversions.csv', index=False)
    shopify_df.to_csv(f'{data_dir}/shopify_conversions.csv', index=False)
    print("Synthetic data generated.")

if __name__ == '__main__':
    generate_synthetic_data()
