# bot/main.py
import os, time, yaml, joblib, json
import pandas as pd
from datetime import datetime
from bot.utils import ensure_dirs, setup_logger, save_state, load_state, now_iso
from bot.indicators import add_technical_features
from bot.risk import calc_size_by_risk
from bot.executor import Executor

ROOT = os.path.dirname(os.path.abspath(__file__))

# load config
cfg_path = os.path.join(ROOT, 'config.yaml')
with open(cfg_path) as f:
    cfg = yaml.safe_load(f)

LOG_DIR = '/app/logs'
STATE_DIR = '/app/state'
MODEL_DIR = '/app/model'
ensure_dirs([LOG_DIR, STATE_DIR, MODEL_DIR])
logger = setup_logger(cfg.get('log_file', '/app/logs/bot_ml.log'))

# init executor
executor = Executor(cfg['exchange'], cfg.get('api_key',''), cfg.get('api_secret',''), paper_mode=cfg.get('paper_mode', True))

# load model & scaler if available
model = None
scaler = None
try:
    model = joblib.load(cfg['model_path'])
    scaler = joblib.load(cfg['scaler_path'])
    logger.info('Loaded model and scaler.')
except Exception as e:
    logger.warning('Model/scaler not loaded: %s', e)

STATE_FILE = cfg['state_file']

def get_balance_quote():
    if cfg.get('paper_mode', True):
        st = load_state(STATE_FILE)
        return st.get('paper_quote', 1000.0)
    bal = executor.fetch_balance()
    # exchange dependent structure
    quote = 'USDT'
    q = bal.get(quote, {}).get('free', 0) if isinstance(bal, dict) else 0
    return q

def paper_debit(amt):
    st = load_state(STATE_FILE)
    st.setdefault('paper_quote', 1000.0)
    st['paper_quote'] -= amt
    save_state(STATE_FILE, st)

def paper_credit(amt):
    st = load_state(STATE_FILE)
    st.setdefault('paper_quote', 1000.0)
    st['paper_quote'] += amt
    save_state(STATE_FILE, st)

def compute_signal_from_df(df):
    df_feat = add_technical_features(df)
    feat = df_feat.drop(columns=['open','high','low','close','volume'])
    Xs = scaler.transform(feat)
    probs = model.predict_proba(Xs)[:,1]
    return probs[-1], df_feat.iloc[-1]['close']

def main_loop():
    state = load_state(STATE_FILE)
    logger.info('Starting main loop. paper_mode=%s', cfg.get('paper_mode'))
    while True:
        try:
            for symbol in cfg['symbols']:
                # fetch data via ccxt if not paper, otherwise expect a data provider
                if cfg.get('paper_mode', True):
                    # load sample CSV in /app/data/<symbol>.csv
                    csv_path = f'/app/data/{symbol.replace("/","_")}_{cfg["timeframe"]}.csv'
                    if not os.path.exists(csv_path):
                        logger.warning('No data CSV for %s at %s', symbol, csv_path)
                        continue
                    df = pd.read_csv(csv_path, parse_dates=['datetime']).set_index('datetime').tail(500)
                else:
                    ohlcv = executor.fetch_ohlcv(symbol, cfg['timeframe'], limit=500)
                    df = pd.DataFrame(ohlcv, columns=['timestamp','open','high','low','close','volume'])
                    df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
                    df.set_index('datetime', inplace=True)
                prob, price = compute_signal_from_df(df)
                logger.info('%s prob=%.3f price=%.4f', symbol, prob, price)
                # determine if open pos
                pos = state.get('positions', {}).get(symbol)
                in_pos = pos is not None
                quote_bal = get_balance_quote()
                if prob >= cfg['prob_threshold'] and (not in_pos) and quote_bal >= cfg['min_quote_balance']:
                    size = calc_size_by_risk(quote_bal, price, cfg['risk_per_trade'], cfg['stop_loss_pct'])
                    if size * price < 1:
                        logger.info('Calculated size too small to open position for %s', symbol)
                    else:
                        if cfg.get('paper_mode', True):
                            # simulate buy
                            logger.info('PAPER BUY %s amount=%.8f price=%.4f', symbol, size, price)
                            paper_debit(size * price)
                            entry = price
                        else:
                            order = executor.create_market_buy(symbol, size)
                            entry = float(order.get('average', price)) if order else price
                        sl = entry * (1 - cfg['stop_loss_pct'])
                        tp = entry * (1 + cfg['take_profit_pct'])
                        state.setdefault('positions', {})[symbol] = {
                            'size': size,
                            'entry': entry,
                            'sl': sl,
                            'tp': tp,
                            'opened_at': now_iso()
                        }
                        save_state(STATE_FILE, state)
                        logger.info('Opened pos %s size=%.8f entry=%.4f sl=%.4f tp=%.4f', symbol, size, entry, sl, tp)
                # monitor
                pos = state.get('positions', {}).get(symbol)
                if pos:
                    # current price
                    last = price
                    if last <= pos['sl'] or last >= pos['tp']:
                        # sell
                        if cfg.get('paper_mode', True):
                            logger.info('PAPER SELL %s size=%.8f price=%.4f', symbol, pos['size'], last)
                            # credit proceeds
                            paper_credit(pos['size'] * last)
                        else:
                            executor.create_market_sell(symbol, pos['size'])
                        state['positions'].pop(symbol, None)
                        save_state(STATE_FILE, state)
                        logger.info('Closed pos %s at price %.4f', symbol, last)
            time.sleep(cfg.get('poll_interval', 60))
        except Exception as e:
            logger.exception('Error in main loop: %s', e)
            time.sleep(10)

if __name__ == '__main__':
    main_loop()
