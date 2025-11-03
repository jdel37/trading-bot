# ml/train_model.py
import argparse, joblib, os
import pandas as pd
import numpy as np
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from ml.features import build_features

def prepare(csv_path, horizon=1, ret_thr=0.001):
    df = pd.read_csv(csv_path, parse_dates=['datetime']).set_index('datetime')
    dff = build_features(df)
    dff['future_ret'] = dff['close'].shift(-horizon) / dff['close'] - 1
    dff['target'] = (dff['future_ret'] > ret_thr).astype(int)
    dff = dff.dropna()
    X = dff.drop(columns=['open','high','low','close','volume','future_ret','target'])
    y = dff['target']
    return X, y

def train(csv_path, out_model='model.pkl', out_scaler='scaler.pkl'):
    X, y = prepare(csv_path)
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    clf = RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42, n_jobs=-1)
    # quick time-series CV print
    tscv = TimeSeriesSplit(n_splits=5)
    scores = []
    for train_idx, test_idx in tscv.split(Xs):
        clf.fit(Xs[train_idx], y.iloc[train_idx])
        scores.append(clf.score(Xs[test_idx], y.iloc[test_idx]))
    print('CV scores:', scores, 'mean:', np.mean(scores))
    # fit full
    clf.fit(Xs, y)
    joblib.dump(clf, out_model)
    joblib.dump(scaler, out_scaler)
    print('Saved model to', out_model, 'and scaler to', out_scaler)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--model_out', default='model.pkl')
    parser.add_argument('--scaler_out', default='scaler.pkl')
    args = parser.parse_args()
    train(args.data, args.model_out, args.scaler_out)
