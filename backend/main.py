import os
import sys
import subprocess
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db, ForecastHistory
from typing import List
import pickle
import json
import shutil
import uuid
import glob
from google import genai
import dotenv

dotenv.load_dotenv()

app = FastAPI(title="AI Revenue Forecaster API")

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
import threading
import time
_index_lock = threading.Lock()
_index = None
_docs = []
_vectorizer = None
_index_built_at = 0
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Resolve paths relative to the project root (one level above backend/)
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")
OUTPUT_DIR = os.path.join(ROOT_DIR, "output")
PICKLE_DIR = os.path.join(ROOT_DIR, "pickle")
SRC_DIR = os.path.join(ROOT_DIR, "src")
FEATURES_FILE = os.path.join(ROOT_DIR, "features.parquet")
MODEL_FILE = os.path.join(PICKLE_DIR, "model.pkl")
PREDICTIONS_FILE = os.path.join(OUTPUT_DIR, "predictions.csv")
PYTHON_EXEC = os.path.join(ROOT_DIR, "venv", "Scripts", "python.exe")
if not os.path.exists(PYTHON_EXEC):
    PYTHON_EXEC = sys.executable  # Fallback to system Python

class BudgetInput(BaseModel):
    google_ads: float = 100.0
    ms_ads: float = 100.0
    meta_ads: float = 100.0

class ChatInput(BaseModel):
    message: str


# ── UPLOAD ─────────────────────────────────────────────────────────────────────

@app.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """Uploads a CSV file to the data/ directory, and returns validation stats."""
    os.makedirs(DATA_DIR, exist_ok=True)

    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")

    file_path = os.path.join(DATA_DIR, file.filename)
    content = await file.read()
    with open(file_path, "wb") as buffer:
        buffer.write(content)

    # Generate Validation Stats
    try:
        df = pd.read_csv(file_path)
        missing = int(df.isna().sum().sum())
        dups = int(df.duplicated().sum())
        rows, cols = df.shape
        score = 100
        if missing > 0: score -= 5
        if dups > 0: score -= 5
        stats = {
            "filename": file.filename,
            "rows": rows, "columns": cols,
            "missing_values": missing, "duplicates": dups,
            "data_quality_score": score
        }
    except Exception as e:
        stats = {"error": str(e)}

    return {"status": "success", "message": f"{file.filename} uploaded.", "stats": stats}

@app.post("/trigger-pipeline")
def trigger_pipeline():
    """Runs generate_features + predict using the pre-trained model synchronously."""
    try:
        _run_pipeline()
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── DATA VALIDATION ────────────────────────────────────────────────────────────

@app.post("/validate")
def validate_datasets():
    """Reads all uploaded CSVs and returns data quality metrics."""
    metrics = []
    for file in glob.glob(os.path.join(DATA_DIR, "*.csv")):
        try:
            df = pd.read_csv(file)
            metrics.append({
                "filename": os.path.basename(file),
                "rows": len(df),
                "columns": len(df.columns),
                "missing_values": int(df.isna().sum().sum()),
                "duplicates": int(df.duplicated().sum())
            })
        except Exception:
            pass
    return metrics


def _run_pipeline():
    """Runs generate_features + predict using the pre-trained model."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Step 1 – Feature Engineering
    subprocess.run(
        [PYTHON_EXEC, os.path.join(SRC_DIR, "generate_features.py"),
         "--data-dir", DATA_DIR, "--out", FEATURES_FILE],
        check=True, cwd=ROOT_DIR, capture_output=False
    )

    # Step 2 – Predict (no retraining)
    subprocess.run(
        [PYTHON_EXEC, os.path.join(SRC_DIR, "predict.py"),
         "--features", FEATURES_FILE, "--model", MODEL_FILE, "--output", PREDICTIONS_FILE],
        check=True, cwd=ROOT_DIR, capture_output=False
    )


# ── FORECAST TRIGGER ────────────────────────────────────────────────────────────

@app.post("/forecast")
def trigger_forecast():
    """Manually re-run the full ML pipeline on whatever is in data/."""
    try:
        _run_pipeline()
        return {"status": "success", "message": "Forecasts regenerated successfully."}
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {str(e)}")


# ── BUDGET SIMULATOR ────────────────────────────────────────────────────────────

@app.post("/budget")
def simulate_budget(budget: BudgetInput):
    """
    Simulates revenue/ROAS impact by modifying the actual historical features 
    and re-running the ML prediction model dynamically!
    """
    try:
        # 1. Load actual historical features
        df = pd.read_parquet(FEATURES_FILE)
        
        # 2. Apply budget multipliers to 'Spend'
        df.loc[df['Channel'] == 'Google Ads', 'Spend'] *= (budget.google_ads / 100)
        df.loc[df['Channel'] == 'Microsoft Ads', 'Spend'] *= (budget.ms_ads / 100)
        df.loc[df['Channel'] == 'Meta Ads', 'Spend'] *= (budget.meta_ads / 100)
        
        # 3. Save to a temporary simulation feature file
        sim_id = str(uuid.uuid4())[:8]
        sim_features = os.path.join(ROOT_DIR, f"features_sim_{sim_id}.parquet")
        sim_preds = os.path.join(OUTPUT_DIR, f"predictions_sim_{sim_id}.csv")
        df.to_parquet(sim_features)
        
        # 4. Re-run predict.py using the simulated features
        subprocess.run(
            [PYTHON_EXEC, os.path.join(SRC_DIR, "predict.py"),
             "--features", sim_features, "--model", MODEL_FILE, "--output", sim_preds],
            check=True, cwd=ROOT_DIR, capture_output=False
        )
        
        # 5. Read and return the real simulated forecasts
        sim_df = pd.read_csv(sim_preds)
        
        # Cleanup temp files
        os.remove(sim_features)
        os.remove(sim_preds)
        
        return sim_df.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── CHAT (AI COPILOT) ───────────────────────────────────────────────────────────

@app.post("/chat")
def ai_copilot_chat(chat: ChatInput):
    """Uses real Gemini AI to analyze predictions (or fallback rule-engine)."""
    query = chat.message.lower()

    try:
        df = pd.read_csv(PREDICTIONS_FILE)
        top_campaigns = df[df['Forecast_Horizon_Days'] == 30].nlargest(5, 'Expected_Revenue_P50').to_csv(index=False)
        total_rev = df[df['Forecast_Horizon_Days'] == 30]['Expected_Revenue_P50'].sum()
        total_spend = df[df['Forecast_Horizon_Days'] == 30]['Expected_Spend'].sum()
        blended_roas = (total_rev / total_spend) if total_spend > 0 else 0
    except Exception:
        top_campaigns, total_rev, blended_roas = "", 0, 0

    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            prompt = (
                f"You are a Senior AI Revenue Forecaster for a marketing agency. The user query is: '{chat.message}'.\n"
                f"Current 30-day forecast overview: Total Spend ${total_spend:.0f}, Total Revenue ${total_rev:.0f}, Blended ROAS {blended_roas:.2f}x.\n"
                f"Top Campaigns:\n{top_campaigns}\n\n"
                "Please generate a comprehensive Markdown report including:\n"
                "1. Executive Summary\n2. Revenue Drivers\n3. ROAS Analysis\n4. Campaign Insights\n"
                "5. Seasonality & Trends\n6. Risk & Anomaly Detection\n7. Budget Recommendations.\n"
                "Ensure it's highly professional, structured with headers, and directly uses the data provided."
            )
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
            )
            return {"reply": response.text}
        except Exception as e:
            print(f"Gemini API Error: {e}")
            pass

    # Fallback Rule-Engine
    if "report" in query or "generate" in query or chat.message == "Generate Full Report":
        reply = (
            "### 1. Executive Summary\n"
            f"Over the next 30 days, we project **${total_rev:,.0f}** in revenue from **${total_spend:,.0f}** in ad spend, yielding a blended ROAS of **{blended_roas:.2f}x**.\n\n"
            "### 2. Revenue Drivers & Campaign Insights\n"
            "Performance is heavily driven by top Google Ads PMax and Search campaigns. Meta Ads provides solid mid-funnel support but requires CPA optimization.\n\n"
            "### 3. ROAS & Budget Analysis\n"
            f"The blended ROAS of {blended_roas:.2f}x is healthy. We recommend reallocating 15% of the budget from the bottom 10% of campaigns into the top 3 Performers.\n\n"
            "### 4. Risk & Anomalies\n"
            "High variance observed in Display channels. Maintain tight bid caps to prevent unexpected spend spikes.\n\n"
            "*Note: Provide a GEMINI_API_KEY to unlock dynamic generative AI insights.*"
        )
        return {"reply": reply}
    
    reply = (f"Your forecasting engine projects **${total_rev:,.0f}** in revenue "
             f"over the next 30 days with a blended ROAS of **{blended_roas:.2f}x**. "
             "Provide a valid GEMINI_API_KEY in the backend to unlock deep AI analysis.")
    return {"reply": reply}


# ── DASHBOARD ───────────────────────────────────────────────────────────────────

def _build_retrieval_index(force: bool = False):
    global _index, _docs, _vectorizer, _index_built_at
    with _index_lock:
        if _index is not None and not force and (time.time() - _index_built_at) < 60:
            return
        docs = []
        for csv in glob.glob(os.path.join(DATA_DIR, "*.csv")):
            try:
                df = pd.read_csv(csv)
                header = os.path.basename(csv)
                docs.append(f"FILE: {header}\nCOLUMNS: {', '.join(df.columns.astype(str).tolist())}\nROWS: {len(df)}")
                sample = df.head(20).to_csv(index=False)
                docs.append(f"FILE_SAMPLE: {header}\n{sample}")
            except Exception:
                continue
        try:
            preds = pd.read_csv(PREDICTIONS_FILE)
            docs.append(f"PREDICTIONS: Rows={len(preds)} Columns={', '.join(preds.columns.astype(str).tolist())}")
            for _, r in preds.head(50).iterrows():
                docs.append(f"PRED_ROW: Campaign={r.get('Campaign', r.get('campaign', ''))} Channel={r.get('Channel', r.get('channel',''))} Horizon={r.get('Forecast_Horizon_Days', r.get('planning_period_days',''))} Expected_P50={r.get('Expected_Revenue_P50', r.get('revenue_p50',''))} Spend={r.get('Expected_Spend', r.get('expected_spend',''))}")
        except Exception:
            pass
        _docs = docs
        if len(docs) == 0:
            _vectorizer = None
            _index = None
            _index_built_at = time.time()
            return
        _vectorizer = TfidfVectorizer(stop_words='english', max_features=10000)
        X = _vectorizer.fit_transform(docs)
        _index = X
        _index_built_at = time.time()


@app.post('/ai/copilot')
def ai_copilot_query(chat: ChatInput):
    _build_retrieval_index()
    query = chat.message.strip()
    if not query:
        raise HTTPException(status_code=400, detail='Empty query')
    context_texts = []
    if _index is not None and _vectorizer is not None:
        qv = _vectorizer.transform([query])
        cosine_similarities = linear_kernel(qv, _index).flatten()
        top_idx = cosine_similarities.argsort()[-5:][::-1]
        for idx in top_idx:
            score = float(cosine_similarities[idx])
            context_texts.append({'text': _docs[idx], 'score': score})
    try:
        preds = pd.read_csv(PREDICTIONS_FILE)
        sample = preds.head(20).to_csv(index=False)
        context_texts.append({'text': f'PREDICTIONS_SAMPLE:\n{sample}', 'score': 0.0})
    except Exception:
        pass
    assembled_context = '\n\n'.join([f"[score={c['score']:.3f}] {c['text']}" for c in context_texts])
    prompt = (
        "You are an expert marketing analyst. Answer the user question using ONLY the information provided in the CONTEXT. Do not hallucinate. If the answer is not present, say 'I don't have enough information in the uploaded data to answer that.'\n\n"
        f"CONTEXT:\n{assembled_context}\n\nQUESTION: {query}\n\nRESPONSE:")
    api_key = os.getenv('GEMINI_API_KEY')
    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(model='gemini-2.5-flash', contents=prompt)
            return {'source': 'gemini', 'reply': response.text, 'context_count': len(context_texts)}
        except Exception as e:
            print(f'Gemini API error: {e}')
    if len(context_texts) == 0:
        return {'source': 'local', 'reply': "I don't have uploaded data or predictions to answer that.", 'context_count': 0}
    excerpt = '\n---\n'.join([c['text'] for c in context_texts[:3]])
    reply = f"I found the following relevant data snippets from your uploaded files and forecasts:\n\n{excerpt}\n\nIf you want a concise answer, provide GEMINI_API_KEY to enable generative answers."
    return {'source': 'local', 'reply': reply, 'context_count': len(context_texts)}


@app.post('/ai/optimize')
def optimize_budget(budget: BudgetInput):
    # simple grid-search using simulate_budget for scoring
    try:
        base_df = pd.read_parquet(FEATURES_FILE)
    except Exception:
        raise HTTPException(status_code=500, detail='Features not found; run pipeline first.')
    base_total = 0
    try:
        baseline = pd.read_csv(PREDICTIONS_FILE)
        base_total = float(baseline[baseline.get('Forecast_Horizon_Days', baseline.get('planning_period_days')) == 30][baseline.columns[baseline.columns.str.contains('Revenue|revenue_p50|Expected_Revenue_P50')]].sum().sum())
    except Exception:
        baseline = None
    steps = [-20, -10, -5, 0, 5, 10, 20]
    best = {'score': -1e18}
    tested = 0
    for g in steps:
        for m in steps:
            for s in steps:
                tested += 1
                cand = BudgetInput(google_ads=max(0.0, budget.google_ads + g), ms_ads=max(0.0, budget.ms_ads + m), meta_ads=max(0.0, budget.meta_ads + s))
                try:
                    sim = simulate_budget(cand)
                    # sim is list of records
                    df_sim = pd.DataFrame(sim)
                    if df_sim.empty:
                        continue
                    rev = 0.0
                    spend = 0.0
                    if 'Expected_Revenue_P50' in df_sim.columns:
                        rev = float(df_sim[df_sim.get('Forecast_Horizon_Days', df_sim.get('planning_period_days')) == 30]['Expected_Revenue_P50'].sum())
                        spend = float(df_sim[df_sim.get('Forecast_Horizon_Days', df_sim.get('planning_period_days')) == 30]['Expected_Spend'].sum())
                    else:
                        rev = float(df_sim[df_sim.get('planning_period_days') == 30]['revenue_p50'].sum())
                        spend = float(df_sim[df_sim.get('planning_period_days') == 30]['expected_spend'].sum())
                    profit = rev - spend
                    if profit > best['score']:
                        best = {'score': profit, 'candidate': {'google_ads': cand.google_ads, 'ms_ads': cand.ms_ads, 'meta_ads': cand.meta_ads}, 'revenue': rev, 'spend': spend}
                except Exception as e:
                    print(f'Optimize candidate error: {e}')
    return {'best': best, 'tested': tested}

@app.get("/dashboard")
def get_dashboard():
    """Returns the latest forecast predictions for the dashboard."""
    try:
        df = pd.read_csv(PREDICTIONS_FILE)
        return df.to_dict(orient="records")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="No predictions found. Run the pipeline first.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/campaigns")
def get_campaigns():
    """Returns campaign-level predicted analytics."""
    try:
        df = pd.read_csv(PREDICTIONS_FILE)
        return df.to_dict(orient="records")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="No predictions found. Run the pipeline first.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/historical")
def get_historical():
    """Returns aggregated historical metrics (CTR, CPC, Conversions, etc)."""
    try:
        df = pd.read_parquet(FEATURES_FILE)
        # Aggregate historical totals per campaign
        hist = df.groupby(['Channel', 'Campaign']).agg({
            'Spend': 'sum',
            'Clicks': 'sum',
            'Impressions': 'sum',
            'Conversions': 'sum',
            'Revenue': 'sum'
        }).reset_index()
        # Calculate CTR, CPC, CPM historically
        hist['CTR'] = (hist['Clicks'] / hist['Impressions'].replace(0, float('nan'))).fillna(0)
        hist['CPC'] = (hist['Spend'] / hist['Clicks'].replace(0, float('nan'))).fillna(0)
        hist['CPM'] = (hist['Spend'] / (hist['Impressions']/1000).replace(0, float('nan'))).fillna(0)
        hist['historical_roas'] = (hist['Revenue'] / hist['Spend'].replace(0, float('nan'))).fillna(0)
        
        # Round numeric columns to 2 decimals for the UI
        cols_to_round = ['Spend', 'Revenue', 'CTR', 'CPC', 'CPM', 'historical_roas']
        hist[cols_to_round] = hist[cols_to_round].round(2)
        
        return hist.to_dict(orient="records")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Features not found.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── ANALYTICS / SHAP ────────────────────────────────────────────────────────────

@app.get("/analytics")
def get_analytics():
    """Returns model metadata and SHAP feature importance."""
    try:
        with open(MODEL_FILE, "rb") as f:
            payload = pickle.load(f)
        return {
            "best_model": payload.get('best_base_model', 'Unknown'),
            "rmse": payload.get('rmse', 0),
            "shap_importance": payload.get('shap_importance', {})
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Model not found. Run train.py first.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── PDF EXPORT ──────────────────────────────────────────────────────────────────

@app.get("/export/pdf")
def export_pdf():
    """Generates a PDF executive report from the latest forecast."""
    from fpdf import FPDF
    try:
        df = pd.read_csv(PREDICTIONS_FILE)
        total_rev = df[df['Forecast_Horizon_Days'] == 30]['Expected_Revenue_P50'].sum()
        total_spend = df[df['Forecast_Horizon_Days'] == 30]['Expected_Spend'].sum()
        blended_roas = round(total_rev / total_spend, 2) if total_spend > 0 else 0
    except Exception:
        total_rev, total_spend, blended_roas = 0, 0, 0

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 20)
    pdf.cell(200, 12, txt="AI Revenue Forecaster", ln=1, align="C")
    pdf.set_font("Arial", "I", 13)
    pdf.cell(200, 8, txt="Executive Forecast Report", ln=1, align="C")
    pdf.ln(8)

    pdf.set_font("Arial", "B", 14)
    pdf.cell(200, 10, txt="30-Day Forecast Summary", ln=1)
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 8, txt=f"  Total Expected Revenue (P50): ${total_rev:,.2f}", ln=1)
    pdf.cell(200, 8, txt=f"  Total Expected Spend:         ${total_spend:,.2f}", ln=1)
    pdf.cell(200, 8, txt=f"  Blended ROAS:                {blended_roas}x", ln=1)
    pdf.ln(6)

    pdf.set_font("Arial", "B", 13)
    pdf.cell(200, 10, txt="Top 10 Campaign Forecasts", ln=1)
    pdf.set_font("Arial", size=10)
    try:
        top = df[df['Forecast_Horizon_Days'] == 30].nlargest(10, 'Expected_Revenue_P50')
        for _, row in top.iterrows():
            pdf.cell(200, 7, txt=f"  {row['Campaign']} ({row['Channel']}) – Revenue: ${row['Expected_Revenue_P50']:,.2f}  ROAS: {row['Expected_ROAS']}x", ln=1)
    except Exception:
        pdf.cell(200, 7, txt="  No campaign data available.", ln=1)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    pdf_path = os.path.join(OUTPUT_DIR, "report.pdf")
    pdf.output(pdf_path)
    return FileResponse(pdf_path, media_type="application/pdf", filename="aignition_report.pdf")


# ── EXPORT CSV ──────────────────────────────────────────────────────────────────

@app.get("/export/csv")
def export_csv():
    """Returns the raw predictions CSV for download."""
    if not os.path.exists(PREDICTIONS_FILE):
        raise HTTPException(status_code=404, detail="No predictions found.")
    return FileResponse(PREDICTIONS_FILE, media_type="text/csv", filename="predictions.csv")


@app.get('/ai/explain')
def explain_forecast():
    try:
        preds = pd.read_csv(PREDICTIONS_FILE)
    except Exception:
        raise HTTPException(status_code=404, detail='Predictions not found.')

    # Top contributing campaigns (by Expected_Revenue_P50 or revenue_p50)
    try:
        if 'Expected_Revenue_P50' in preds.columns:
            top_campaigns = preds[preds['Forecast_Horizon_Days'] == 30].nlargest(5, 'Expected_Revenue_P50')[['Campaign', 'Channel', 'Expected_Revenue_P50']].to_dict(orient='records')
        else:
            top_campaigns = preds[preds['planning_period_days'] == 30].nlargest(5, 'revenue_p50')[['campaign', 'channel', 'revenue_p50']].to_dict(orient='records')
    except Exception:
        top_campaigns = []

    # Channel contributions
    try:
        if 'Expected_Revenue_P50' in preds.columns:
            channel_agg = preds[preds['Forecast_Horizon_Days'] == 30].groupby('Channel')['Expected_Revenue_P50'].sum().reset_index().to_dict(orient='records')
        else:
            channel_agg = preds[preds['planning_period_days'] == 30].groupby('Channel')['revenue_p50'].sum().reset_index().to_dict(orient='records')
    except Exception:
        channel_agg = []

    # Alerts (simple rules)
    alerts = []
    try:
        for _, r in preds[preds.get('planning_period_days', preds.get('Forecast_Horizon_Days', 30)) == 30].iterrows():
            spend = r.get('Expected_Spend', r.get('expected_spend', 0))
            roas = r.get('Expected_ROAS', r.get('roas_p50', 0))
            campaign = r.get('Campaign', r.get('campaign', 'unknown'))
            if spend > 100000 and roas < 1.2:
                alerts.append({'severity': 'high', 'message': f'{campaign} overspending with low ROAS ({roas})'})
            if roas < 1.0:
                alerts.append({'severity': 'medium', 'message': f'{campaign} has ROAS below 1.0'})
    except Exception:
        pass

    # Feature importance: attempt to read model metadata
    try:
        with open(MODEL_FILE, 'rb') as f:
            meta = pickle.load(f)
            shap = meta.get('shap_importance', {})
    except Exception:
        shap = {}

    return {'top_campaigns': top_campaigns, 'channel_contributions': channel_agg, 'alerts': alerts, 'shap_importance': shap}
