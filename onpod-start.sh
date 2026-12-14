#!/bin/sh
set -e

# 보고서·원본 CSV 는 /workspace 에 두어 재배포에도 남게 한다.
if [ -d /workspace ]; then
  mkdir -p /workspace/data/outputs
  if [ ! -L /app/data ]; then
    rm -rf /app/data
    ln -s /workspace/data /app/data
  fi
fi

exec python -m streamlit run /app/app.py \
  --server.port=8501 \
  --server.address=0.0.0.0 \
  --server.headless=true \
  --server.enableCORS=false \
  --server.enableXsrfProtection=false
