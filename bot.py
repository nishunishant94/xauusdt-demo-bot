
import os
import time
import json
import hmac
import hashlib
import urllib.parse
import urllib.request

BASE = "https://demo-fapi.binance.com"
SYMBOL = "XAUUSDT"
INTERVAL = "1m"
FAST = 5
SLOW = 50

API_KEY = os.getenv("BINANCE_API_KEY", "")
API_SECRET = os.getenv("BINANCE_API_SECRET", "")

# Keep disabled until Demo connection is verified.
ENABLE_ORDERS = False

def request(path, params=None, signed=False):
    params = params or {}
    headers = {}

    if signed:
        params["timestamp"] = int(time.time() * 1000)
        query = urllib.parse.urlencode(params)
        signature = hmac.new(
            API_SECRET.encode(),
            query.encode(),
            hashlib.sha256
        ).hexdigest()
        query += "&signature=" + signature
        headers["X-MBX-APIKEY"] = API_KEY
    else:
        query = urllib.parse.urlencode(params)

    url = BASE + path + ("?" + query if query else "")
    req = urllib.request.Request(url, headers=headers)

    with urllib.request.urlopen(req, timeout=15) as response:
        return json.loads(response.read())

def ema(values, period):
    result = values[0]
    multiplier = 2 / (period + 1)
    for value in values[1:]:
        result = (value * multiplier) + (result * (1 - multiplier))
    return result

def main():
    if not API_KEY or not API_SECRET:
        raise RuntimeError("API credentials missing from environment")

    info = request("/fapi/v1/exchangeInfo")
    symbols = [s["symbol"] for s in info["symbols"]]

    if SYMBOL not in symbols:
        raise RuntimeError("XAUUSDT is not available on this Demo endpoint")

    print("Binance Futures Demo market connection OK")
    print("Symbol:", SYMBOL)
    print("Mode:", "ORDER ENABLED" if ENABLE_ORDERS else "DRY RUN")

    previous = None

    while True:
        candles = request("/fapi/v1/klines", {
            "symbol": SYMBOL,
            "interval": INTERVAL,
            "limit": 100
        })

        # Ignore the currently forming candle.
        closes = [float(c[4]) for c in candles[:-1]]

        fast = ema(closes[-30:], FAST)
        slow = ema(closes[-100:], SLOW)

        signal = "BUY" if fast > slow else "SELL"

        if previous is not None and signal != previous:
            print("NEW CONFIRMED CROSSOVER:", signal)

        previous = signal
        print("EMA5:", fast, "EMA50:", slow)

        time.sleep(10)

if __name__ == "__main__":
    main()
