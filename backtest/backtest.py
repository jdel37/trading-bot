# backtest/backtest.py
import pandas as pd
import joblib
import argparse
from ml.features import build_features
from backtest.metrics import compute_metrics
from sklearn.preprocessing import StandardScaler

def vector_backtest(csv_path, model_path, scaler_path, initial_cash=400.0, risk_per_trade=0.01,
                    stop_loss_pct=0.03, take_profit_pct=0.06, prob_threshold=0.65, fee=0.00075):
    df = pd.read_csv(csv_path, parse_dates=['datetime']).set_index('datetime')
    df_feat = build_features(df)
    features = df_feat.drop(columns=['open','high','low','close','volume'])
    clf = joblib.load(model_path)
    scaler = joblib.load(scaler_path)
    Xs = scaler.transform(features)
    probs = clf.predict_proba(Xs)[:,1]
    df_feat['prob'] = probs
    df_feat['signal'] = (df_feat['prob'] >= prob_threshold).astype(int)

    cash = initial_cash
    position = 0.0
    entry_price = None
    equity = []
    for i in range(len(df_feat)-1):
        row = df_feat.iloc[i]
        nxt = df_feat.iloc[i+1]
        price = row['close']
        if row['signal'] == 1 and position == 0:
            stop_dist = price * stop_loss_pct
            risk_amount = cash * risk_per_trade
            if stop_dist <= 0:
                continue
            size = risk_amount / stop_dist
            cost = size * price
            if cost > cash * 0.99:
                size = (cash * 0.99) / price
            if size * price < 1:
                continue
            position = size
            entry_price = price
            cash -= cost * (1 + fee)
        if position > 0:
            sl = entry_price * (1 - stop_loss_pct)
            tp = entry_price * (1 + take_profit_pct)
            low = nxt['low']
            high = nxt['high']
            closed = False
            exit_price = None
            if low <= sl:
                exit_price = sl
                closed = True
            elif high >= tp:
                exit_price = tp
                closed = True
            elif df_feat['signal'].iloc[i+1] == 0:
                exit_price = nxt['close']
                closed = True
            if closed:
                proceeds = position * exit_price * (1 - fee)
                cash += proceeds
                position = 0.0
                entry_price = None
        total = cash + (position * price if position>0 else 0)
        equity.append(total)
    final = cash + (position * df_feat['close'].iloc[-1] if position>0 else 0)
    metrics = compute_metrics(pd.Series(equity))
    return final, pd.Series(equity), metrics

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--scaler', required=True)
    args = parser.parse_args()
    final, eq, metrics = vector_backtest(args.data, args.model, args.scaler)
    print('Final value:', final)
    print('Metrics:', metrics)
    eq.plot()
