import pandas as pd
import numpy as np
from datetime import datetime
import os
import glob

class DataCleaner:
    def __init__(self):
        self.unified_schema = [
            'Date', 'Campaign', 'Campaign Type', 'Channel', 
            'Spend', 'Clicks', 'Impressions', 'Conversions', 'Revenue'
        ]

    def detect_and_clean(self, file_path):
        """Automatically detects the schema and cleans it."""
        try:
            df = pd.read_csv(file_path)
            cols = [c.lower() for c in df.columns]
            
            # Google Ads Signature
            if 'metrics_cost_micros' in cols or 'segments_date' in cols:
                return self.clean_google_ads(df)
            
            # Meta Ads Signature
            elif 'date_start' in cols and 'spend' in cols and 'reach' in cols:
                return self.clean_meta_ads(df)
            
            # Bing Ads Signature
            elif 'timeperiod' in cols and 'campaignid' in cols:
                return self.clean_bing_ads(df)
            
            # Shopify Signature (has order_id and total_price)
            elif 'order_id' in cols and 'total_price' in cols:
                return self.clean_shopify(df)
            
            # GA4 Signature (has channel + campaign_type + revenue)
            elif 'channel' in cols and 'campaign_type' in cols and 'revenue' in cols:
                return self.clean_ga4(df)
                
            # Generic fallback
            elif 'date' in cols and ('revenue' in cols or 'conversions' in cols):
                return self.clean_generic(df)
                
            else:
                print(f"Warning: Could not auto-detect schema for {file_path}. Using generic fallback.")
                return self.clean_generic(df)
        except Exception as e:
            print(f"Error parsing {file_path}: {str(e)}")
            return pd.DataFrame(columns=self.unified_schema)

    def clean_google_ads(self, df):
        df = df.copy()
        # Case insensitive rename
        col_map = {
            'segments_date': 'Date', 'campaign_name': 'Campaign',
            'campaign_advertising_channel_type': 'Campaign Type',
            'metrics_cost_micros': 'Spend', 'metrics_clicks': 'Clicks',
            'metrics_impressions': 'Impressions', 'metrics_conversions': 'Conversions',
            'metrics_conversions_value': 'Revenue'
        }
        
        rename_dict = {}
        for c in df.columns:
            for k, v in col_map.items():
                if k.lower() == c.lower():
                    rename_dict[c] = v
                    
        df = df.rename(columns=rename_dict)
        df['Channel'] = 'Google Ads'
        if 'Spend' in df.columns:
            df['Spend'] = pd.to_numeric(df['Spend'], errors='coerce') / 1000000.0
        return self._enforce_schema(df)

    def clean_meta_ads(self, df):
        df = df.copy()
        col_map = {
            'date_start': 'Date', 'campaign_name': 'Campaign',
            'spend': 'Spend', 'clicks': 'Clicks',
            'impressions': 'Impressions', 'conversion': 'Conversions'
        }
        
        rename_dict = {}
        for c in df.columns:
            for k, v in col_map.items():
                if k.lower() == c.lower():
                    rename_dict[c] = v
                    
        df = df.rename(columns=rename_dict)
        df['Channel'] = 'Meta Ads'
        df['Campaign Type'] = 'Generic'
        
        if 'Conversions' in df.columns and 'Revenue' not in df.columns:
            df['Revenue'] = pd.to_numeric(df['Conversions'], errors='coerce').fillna(0) * 50.0 
            
        return self._enforce_schema(df)

    def clean_bing_ads(self, df):
        df = df.copy()
        col_map = {
            'timeperiod': 'Date', 'campaignname': 'Campaign',
            'campaigntype': 'Campaign Type'
        }
        
        rename_dict = {}
        for c in df.columns:
            for k, v in col_map.items():
                if k.lower() == c.lower():
                    rename_dict[c] = v
                    
        df = df.rename(columns=rename_dict)
        df['Channel'] = 'Microsoft Ads'
        return self._enforce_schema(df)
        
    def clean_shopify(self, df):
        """Shopify: date, order_id, source_medium, total_price"""
        df = df.copy()
        rename_dict = {}
        for c in df.columns:
            cl = c.lower()
            if cl == 'date': rename_dict[c] = 'Date'
            elif cl == 'total_price': rename_dict[c] = 'Revenue'
            elif cl == 'source_medium': rename_dict[c] = 'Campaign'
        df = df.rename(columns=rename_dict)
        df['Channel'] = 'Shopify'
        df['Campaign Type'] = 'E-Commerce'
        df['Conversions'] = 1  # Each order = 1 conversion
        return self._enforce_schema(df)

    def clean_ga4(self, df):
        """GA4: date, channel, campaign_type, spend, conversions, revenue"""
        df = df.copy()
        rename_dict = {}
        for c in df.columns:
            cl = c.lower()
            if cl == 'date': rename_dict[c] = 'Date'
            elif cl == 'channel': rename_dict[c] = 'Channel'
            elif cl == 'campaign_type': rename_dict[c] = 'Campaign Type'
            elif cl == 'spend': rename_dict[c] = 'Spend'
            elif cl == 'conversions': rename_dict[c] = 'Conversions'
            elif cl == 'revenue': rename_dict[c] = 'Revenue'
        df = df.rename(columns=rename_dict)
        # GA4 channel names → standardized
        channel_map = {'google ads': 'Google Ads', 'meta ads': 'Meta Ads', 'ms ads': 'Microsoft Ads'}
        if 'Channel' in df.columns:
            df['Channel'] = df['Channel'].str.lower().map(channel_map).fillna('GA4')
        df['Campaign'] = df.get('Campaign Type', 'Unknown').astype(str) + '_GA4'
        return self._enforce_schema(df)

    def clean_generic(self, df):
        df = df.copy()
        rename_dict = {}
        for c in df.columns:
            if c.lower() == 'date': rename_dict[c] = 'Date'
            elif 'campaign' in c.lower() and 'type' not in c.lower(): rename_dict[c] = 'Campaign'
            elif 'type' in c.lower(): rename_dict[c] = 'Campaign Type'
            elif 'spend' in c.lower() or 'cost' in c.lower(): rename_dict[c] = 'Spend'
            elif 'click' in c.lower(): rename_dict[c] = 'Clicks'
            elif 'impression' in c.lower(): rename_dict[c] = 'Impressions'
            elif 'conversion' in c.lower(): rename_dict[c] = 'Conversions'
            elif 'revenue' in c.lower(): rename_dict[c] = 'Revenue'
            
        df = df.rename(columns=rename_dict)
        df['Channel'] = 'Unknown/Generic'
        return self._enforce_schema(df)

    def _enforce_schema(self, df):
        for col in self.unified_schema:
            if col not in df.columns:
                df[col] = 0.0 if col in ['Spend', 'Clicks', 'Impressions', 'Conversions', 'Revenue'] else 'Generic'
                
        df = df[self.unified_schema]
        
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        df = df.dropna(subset=['Date'])
        
        numeric_cols = ['Spend', 'Clicks', 'Impressions', 'Conversions', 'Revenue']
        df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors='coerce').fillna(0)
        
        # Outlier Detection & Treatment (IQR method)
        for col in numeric_cols:
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1
            upper_bound = Q3 + 3 * IQR # Using 3x IQR for extreme outliers in marketing
            df[col] = np.where(df[col] > upper_bound, upper_bound, df[col])
            
        df['Campaign Type'] = df['Campaign Type'].astype(str).str.title()
        
        return df

    def extract_time_features(self, df):
        df = df.copy()
        df['Date'] = pd.to_datetime(df['Date'])
        df['Day'] = df['Date'].dt.day
        df['Week'] = df['Date'].dt.isocalendar().week.astype(int)
        df['Month'] = df['Date'].dt.month
        df['Quarter'] = df['Date'].dt.quarter
        df['Weekend'] = df['Date'].dt.dayofweek >= 5
        df['Season'] = df['Month'] % 12 // 3 + 1
        
        # Holiday flag (simplified proxy: Q4 Nov/Dec are heavy holiday periods)
        df['Holiday'] = df['Month'].isin([11, 12]).astype(int)
        
        return df
