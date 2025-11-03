# Trading Bot (ML) — Repo

Estructura:
- bot/: live trader, executor, risk, indicators
- ml/: feature engineering y entrenamiento
- backtest/: backtesting
- infra/: Dockerfile, docker-compose, systemd

1. Llenar `bot/config.yaml` con tus parámetros.
2. Coloca datos CSV en `/app/data` para paper mode: `SYMBOL_Timeframe.csv` (por ejemplo `BTC_USDT_1h.csv`) con columns datetime,open,high,low,close,volume.
3. Entrenar modelo:
   - `python ml/train_model.py --data data/BTC_USDT_1h.csv --model_out model/model.pkl --scaler_out model/scaler.pkl`
4. Mover `model.pkl` y `scaler.pkl` a `model/` (o ajustar rutas en config)
5. Ejecutar en paper_mode=true para probar:
   - `docker build -t trading-bot .`
   - `docker run --rm -v $(pwd)/data:/app/data trading-bot`
6. Revisa logs en `/app/logs/bot_ml.log`

**IMPORTANTE**: probar en paper mode y validar performance (backtest + forward test) antes de operar real.
