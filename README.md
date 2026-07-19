# AI Revenue Forecaster 🚀

A production-ready AI-powered forecasting platform for digital marketing agencies, developed for the NetElixir AIgnition 3.0 Hackathon. 

This solution accurately predicts future ecommerce performance using historical marketing data and advanced probabilistic Machine Learning ensembles.

## 🌟 Key Features

1. **Automated ML Pipeline**: 
   - Dynamically ingests `data/*.csv` files (Google Ads, Meta Ads, Microsoft Ads, Shopify).
   - Extracts advanced features (Lags, Rolling Means, Seasonality, Holidays).
   - Generates predictions using pre-trained ensembles (Random Forest, LightGBM, XGBoost) strictly conforming to `run.sh` automated testing constraints.

2. **Probabilistic Forecasting**:
   - Generates expected Revenue and ROAS for 30, 60, and 90-day horizons.
   - Provides strict Lower Bound (P10) and Upper Bound (P90) Confidence Intervals via Quantile Regression.

3. **Premium SaaS Next.js UI**:
   - Implemented with Next.js App Router, TailwindCSS, and Framer Motion for an Apple-like UX.
   - Interactive Recharts visualizing Revenue shares and confidence bands.

4. **Explainable AI (XAI)**:
   - Feature Importance generated natively via SHAP values.
   - Natural Language Query API (Copilot) utilizing generative AI concepts to explain budget shifts.

5. **Budget Simulator**:
   - Instant "What-If" scenario simulation to test how altering channel budgets impacts expected ROAS.

## 🏗 Architecture

- **Frontend**: Next.js 14, React, TailwindCSS, Framer Motion, Recharts.
- **Backend API**: FastAPI (Python), SQLAlchemy (SQLite/PostgreSQL compatible), FPDF (for PDF export).
- **ML Engine**: Scikit-Learn (Random Forest), LightGBM (Quantile), XGBoost, SHAP.
- **Data Pipeline**: Pandas, FastParquet.
- **Deployment**: Docker, Docker-Compose.

## 📂 Folder Structure

```
.
├── backend/            # FastAPI Application (API Endpoints, Database)
├── frontend/           # Next.js Application (UI)
├── data/               # Dynamic Input datasets (.csv)
├── src/                # Machine Learning Pipeline scripts
├── pickle/             # Pre-trained models (model.pkl)
├── output/             # Forecast predictions (predictions.csv)
├── docker-compose.yml  # Full-stack orchestration
├── run.sh              # Automated evaluation entrypoint
└── README.md           # You are here
```

## 🚀 How to Run

### Automated Organizer Evaluation Mode
To test the core ML prediction pipeline natively:
```bash
# 1. Place any unseen CSV datasets into the data/ folder.
# 2. Run the shell script:
./run.sh ./data ./pickle/model.pkl ./output/predictions.csv
# 3. View the results generated in output/predictions.csv
```
*Note: The script expects Python 3.10+ and a valid virtual environment.*

### Full-Stack SaaS Mode (Docker)
To boot the beautiful Next.js frontend and FastAPI backend:
```bash
docker-compose up --build
```
- **UI**: `http://localhost:3000`
- **API**: `http://localhost:8000`

## 🧠 Model Training & Selection

The `src/train.py` script automatically evaluates **LightGBM**, **XGBoost**, and **Random Forest** on a temporal holdout set (latest 30 days). The model with the lowest RMSE is selected as the baseline predictor. 
To guarantee accurate Confidence Intervals, we utilize **LightGBM Quantile Regressors** at alpha `0.10` and `0.90` to produce the probabilistic lower and upper bounds natively. SHAP values are extracted and saved into the payload.
