#!/bin/bash
# DeepQuant CSI1000 — 一键启动
set -e

VENV="deepquant/.venv/bin/python"
export PYTHONPATH="deepquant:deepquant_gateway:deepquant_ctp:deepquant_server:deepquant_csi1000"

for p in 8080 8888 8889; do
  lsof -ti :$p 2>/dev/null | xargs kill -9 2>/dev/null || true
done
sleep 1

echo "🚀 DeepQuant CSI1000 启动中..."

# Gateway (CFFEX IM+MO)
$VENV deepquant_gateway/run.py --instance ctp-csi1000 &
sleep 5

# Server
$VENV deepquant_server/run.py &
sleep 5

# DataRecorder
$VENV deepquant_datarecorder/run.py --gateway http://127.0.0.1:8889 &
sleep 2

# Web
$VENV deepquant_web/run.py &

echo ""
echo "✅ CSI1000 就绪"
echo "   Gateway :8889"
echo "   Server  :8888"
echo "   Web     http://127.0.0.1:8080"
wait
