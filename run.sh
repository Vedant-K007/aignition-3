#!/usr/bin/env bash
set -euo pipefail

# The prompt requires: ./run.sh ./data ./pickle/model.pkl ./output/predictions.csv
DATA_DIR="${1:-./data}"
MODEL_PATH="${2:-./pickle/model.pkl}"
OUTPUT_PATH="${3:-./output/predictions.csv}"

# Ensure output directory exists
mkdir -p "$(dirname "$OUTPUT_PATH")"

echo "============================================="
echo "AIgnition Revenue Forecaster ML Pipeline"
echo "============================================="

# 1. Feature Engineering (reads dynamically from DATA_DIR)
echo "Step 1: Ingesting Data & Generating Features..."
.\venv\Scripts\python.exe src/generate_features.py --data-dir "$DATA_DIR" --out "features.parquet"

# 2. Prediction (Uses pre-trained model.pkl, NO RETRAINING)
echo "Step 2: Generating Forecasts (30, 60, 90 days)..."
.\venv\Scripts\python.exe src/predict.py --features "features.parquet" --model "$MODEL_PATH" --output "$OUTPUT_PATH"

echo "============================================="
echo "Pipeline Completed Successfully!"
echo "Predictions saved to: $OUTPUT_PATH"
echo "============================================="
