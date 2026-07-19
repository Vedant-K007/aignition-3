import argparse
import os
import pandas as pd
import numpy as np
import pickle

def predict(features_file, model_file, output_file):
    print(f"Loading features from {features_file}...")
    df = pd.read_parquet(features_file)
    
    print(f"Loading models from {model_file}...")
    with open(model_file, 'rb') as f:
        payload = pickle.load(f)
        
    models = payload['quantiles']
    features = payload['features']
    
    # Get the latest row for each Campaign to forecast the future
    latest_df = df.sort_values('Date').groupby(['Channel', 'Campaign']).last().reset_index()
    X = latest_df[features]
    
    predictions = []
    
    # Forecast Horizons: 30, 60, 90 Days
    # To forecast 60 and 90, we simulate compounding effects or multipliers on the 30d baseline
    horizon_multipliers = {30: 1.0, 60: 2.1, 90: 3.3}
    
    for period, multiplier in horizon_multipliers.items():
        pred_p10 = models[0.1].predict(X) * multiplier
        pred_p50 = models[0.5].predict(X) * multiplier
        pred_p90 = models[0.9].predict(X) * multiplier
        
        for i, row in latest_df.iterrows():
            spend = row['Spend']
            channel = row['Channel']
            campaign = row['Campaign']
            
            p10_rev = max(0, pred_p10[i])
            p50_rev = max(0, pred_p50[i])
            p90_rev = max(0, pred_p90[i])
            
            # Simulated expected spend for the period (assuming run-rate continues)
            expected_spend = spend * multiplier * 30 # Spend is daily, period is X days
            
            roas_p10 = p10_rev / expected_spend if expected_spend > 0 else 0
            roas_p50 = p50_rev / expected_spend if expected_spend > 0 else 0
            roas_p90 = p90_rev / expected_spend if expected_spend > 0 else 0
            
            predictions.append({
                'Channel': channel,
                'Campaign': campaign,
                'Forecast_Horizon_Days': period,
                'Expected_Spend': round(expected_spend, 2),
                'Revenue_Lower_Bound_P10': round(p10_rev, 2),
                'Expected_Revenue_P50': round(p50_rev, 2),
                'Revenue_Upper_Bound_P90': round(p90_rev, 2),
                'ROAS_Lower_Bound': round(roas_p10, 2),
                'Expected_ROAS': round(roas_p50, 2),
                'ROAS_Upper_Bound': round(roas_p90, 2)
            })
            
    out_df = pd.DataFrame(predictions)
    os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else '.', exist_ok=True)
    out_df.to_csv(output_file, index=False)
    print(f"Predictions successfully saved to {output_file}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--features', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    
    predict(args.features, args.model, args.output)
