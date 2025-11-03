# bot/risk.py
def calc_size_by_risk(equity_quote, price, risk_per_trade, stop_loss_pct):
    """
    equity_quote: amount in quote currency (e.g., USDT) available
    price: current price of base asset
    returns: amount of base asset to buy
    """
    stop_dist = price * stop_loss_pct
    if stop_dist <= 0:
        return 0.0
    risk_amount = equity_quote * risk_per_trade
    size = risk_amount / stop_dist
    # Cap by available equity
    cost = size * price
    if cost > equity_quote * 0.99:
        size = (equity_quote * 0.99) / price
    return max(0.0, float(size))
