import os
import pandas as pd
import numpy as np
import lightgbm as lgb
import xgboost as xgb
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_percentage_error, mean_squared_error
import pickle
import shap
import argparse
from catboost import CatBoostRegressor
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False

def train_model(features_file, model_out):
    print(f"Loading features from {features_file}...")
    df = pd.read_parquet(features_file)
    
    # Target: Predict revenue 30 days out
    df = df.sort_values(by=['Channel', 'Campaign', 'Date'])
    df['target_revenue_30d'] = df.groupby(['Channel', 'Campaign'])['Revenue'].shift(-30)
    
    train_df = df.dropna(subset=['target_revenue_30d']).copy()
    
    features = [
        'Spend', 'Month', 'Day', 'Week', 'Quarter', 'Weekend', 'Season', 'Holiday',
        'revenue_lag_1', 'revenue_lag_7', 'spend_lag_1', 
        'rolling_7d_spend', 'rolling_30d_spend', 'rolling_30d_spend_std',
        'rolling_7d_revenue', 'rolling_30d_revenue', 'historical_roas',
        'CTR', 'CPC', 'CPM'
    ]
    
    # Train/Val split (Temporal)
    split_idx = int(len(train_df) * 0.8)
    X_train, y_train = train_df[features].iloc[:split_idx], train_df['target_revenue_30d'].iloc[:split_idx]
    X_val, y_val = train_df[features].iloc[split_idx:], train_df['target_revenue_30d'].iloc[split_idx:]
    
    print("Training models to compare: LightGBM, XGBoost, Random Forest...")
    
    models_to_test = {}
    
    # 1. LightGBM
    lgb_model = lgb.LGBMRegressor(random_state=42, n_estimators=100)
    lgb_model.fit(X_train, y_train)
    lgb_preds = lgb_model.predict(X_val)
    models_to_test['LightGBM'] = {'model': lgb_model, 'rmse': mean_squared_error(y_val, lgb_preds, squared=False)}
    
    # 2. XGBoost
    xgb_model = xgb.XGBRegressor(random_state=42, n_estimators=100)
    xgb_model.fit(X_train, y_train)
    xgb_preds = xgb_model.predict(X_val)
    models_to_test['XGBoost'] = {'model': xgb_model, 'rmse': mean_squared_error(y_val, xgb_preds, squared=False)}
    
    # 3. Random Forest
    rf_model = RandomForestRegressor(random_state=42, n_estimators=50, n_jobs=-1)
    rf_model.fit(X_train, y_train)
    rf_preds = rf_model.predict(X_val)
    models_to_test['RandomForest'] = {'model': rf_model, 'rmse': mean_squared_error(y_val, rf_preds, squared=False)}
    
    # 4. CatBoost
    cb_model = CatBoostRegressor(random_state=42, iterations=100, verbose=0)
    cb_model.fit(X_train, y_train)
    cb_preds = cb_model.predict(X_val)
    models_to_test['CatBoost'] = {'model': cb_model, 'rmse': mean_squared_error(y_val, cb_preds, squared=False)}

    # 5. Prophet (Comparison)
    if PROPHET_AVAILABLE:
        # Prophet requires 'ds' and 'y' columns. We'll do a simplified aggregate comparison.
        prophet_df = train_df[['Date', 'target_revenue_30d']].rename(columns={'Date': 'ds', 'target_revenue_30d': 'y'})
        prophet_train = prophet_df.iloc[:split_idx]
        prophet_val = prophet_df.iloc[split_idx:]
        try:
            p_model = Prophet()
            p_model.fit(prophet_train)
            p_preds = p_model.predict(prophet_val[['ds']])
            models_to_test['Prophet'] = {'model': p_model, 'rmse': mean_squared_error(prophet_val['y'], p_preds['yhat'], squared=False)}
        except Exception as e:
            print(f"Prophet skipped due to error: {e}")
    
    # Select Best Model
    best_model_name = min(models_to_test, key=lambda k: models_to_test[k]['rmse'])
    print(f"Best model selected: {best_model_name} with RMSE: {models_to_test[best_model_name]['rmse']}")
    
    # For probabilistic forecasts, we will train Quantile versions of LightGBM 
    # since it natively supports quantile regression easily, regardless of which base model won the RMSE test
    # This ensures we satisfy the strict "Confidence Interval / Lower / Upper Bound" requirement perfectly.
    print("Training LightGBM Quantile Regressors for Probabilistic Bounds (p10, p50, p90)...")
    quantiles = {}
    X_full = train_df[features]
    y_full = train_df['target_revenue_30d']
    
    for q in [0.1, 0.5, 0.9]:
        clf = lgb.LGBMRegressor(objective='quantile', alpha=q, random_state=42, n_estimators=150)
        clf.fit(X_full, y_full)
        quantiles[q] = clf

    # Compute SHAP values on a sample for Explainable AI
    print("Computing SHAP values...")
    explainer = shap.TreeExplainer(quantiles[0.5])
    sample_X = X_full.sample(min(1000, len(X_full)), random_state=42)
    shap_values = explainer.shap_values(sample_X)
    
    # Average absolute SHAP values per feature
    if isinstance(shap_values, list): # Multi-class or specific objective
        shap_values = shap_values[0]
    shap_abs = np.abs(shap_values).mean(axis=0)
    shap_dict = dict(zip(features, shap_abs))
    
    final_payload = {
        'best_base_model': best_model_name,
        'quantiles': quantiles,
        'features': features,
        'shap_importance': shap_dict,
        'rmse': models_to_test[best_model_name]['rmse']
    }
    
    os.makedirs(os.path.dirname(model_out), exist_ok=True)
    with open(model_out, 'wb') as f:
        pickle.dump(final_payload, f)
        
    print(f"Final Model Payload saved to {model_out}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--features', default='features.parquet')
    parser.add_argument('--model', default='pickle/model.pkl')
    args = parser.parse_args()
    
    train_model(args.features, args.model)
