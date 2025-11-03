# bot/executor.py
import ccxt
import time
import traceback

class Executor:
    def __init__(self, exchange_id, api_key, api_secret, paper_mode=True):
        self.paper_mode = paper_mode
        self.exchange_id = exchange_id
        self.api = None
        if not paper_mode:
            exchange_class = getattr(ccxt, exchange_id)
            self.api = exchange_class({
                'apiKey': api_key,
                'secret': api_secret,
                'enableRateLimit': True
            })

    def fetch_ohlcv(self, symbol, timeframe='1h', limit=300):
        if self.paper_mode:
            raise RuntimeError('Paper mode: data should be passed externally for tests')
        return self.api.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)

    def fetch_balance(self):
        if self.paper_mode:
            # caller should manage simulated balances
            return {}
        bal = self.api.fetch_balance()
        return bal

    def create_market_buy(self, symbol, amount):
        if self.paper_mode:
            return {'status': 'paper', 'symbol': symbol, 'side': 'buy', 'amount': amount}
        try:
            return self.api.create_market_order(symbol, 'buy', amount)
        except Exception as e:
            traceback.print_exc()
            return None

    def create_market_sell(self, symbol, amount):
        if self.paper_mode:
            return {'status': 'paper', 'symbol': symbol, 'side': 'sell', 'amount': amount}
        try:
            return self.api.create_market_order(symbol, 'sell', amount)
        except Exception as e:
            traceback.print_exc()
            return None

    def fetch_ticker(self, symbol):
        if self.paper_mode:
            return {}
        return self.api.fetch_ticker(symbol)
