import yfinance as yf; import pandas as pd
stockA, stockB = 'GOOG', 'GOOGL'

df = yf.download(tickers=[stockA, stockB], start='2024-01-01', end='2026-01-1', interval='1d', auto_adjust=True)


events = []
for date, row in df.iterrows():
    events.append((date, 'open', float(row[("Open", stockA)]), float(row[("Open", stockB)])))
    events.append((date, 'close', float(row[("Close", stockA)]), float(row[("Close", stockB)])))

new_df = pd.DataFrame(events, columns=['Date', 'session', 'price_a', 'price_b'])
print(new_df.head(5))

new_df.to_csv('events.csv', index=False)