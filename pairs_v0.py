from collections import defaultdict

stocksA = [
    '$100', '$104', '$105', '$103', '$102',
    '$99',  '$98',  '$100', '$102', '$104',
    '$103', '$107', '$108', '$104', '$110',
    '$100', '$99',  '$102', '$103', '$105',
    '$104',
]

stocksB = [
    '$100', '$100', '$101', '$103', '$104',
    '$104', '$105', '$103', '$103', '$103',
    '$102', '$102', '$102', '$104', '$103',
    '$105', '$106', '$104', '$103', '$104',
    '$103',
]

sessions = [
    'close', 'close', 'open', 'close', 'open',
    'close', 'open',  'close', 'open', 'close',
    'open',  'close', 'open',  'close', 'open',
    'close', 'open',  'close', 'open', 'close',
    'open',
]

# convert stock arrays to floats and remove $
for i in range(len(stocksA)):
    stocksA[i] = float(stocksA[i][1:])
    stocksB[i] = float(stocksB[i][1:])

# make shares, entry price, exit price, action pending, realized pnl
shares = defaultdict(float)
entryPrice = []; exitPrice = []
pendingAction = None
realizedPnL = 0.0


for stockA, stockB, session in zip(stocksA, stocksB, sessions):
    # calculate difference in stock prices
    spread = stockA - stockB

    # if it is a market close indicate what to do at open (entry/exit) and whether to short or buy
    if session == 'close':
        if spread >= 4 and shares['A'] == 0:
            pendingAction = 'entry'
        if spread <= -4 and shares['A'] == 0:
            pendingAction = 'reverseEntry'

        if shares['A'] < 0 and spread <= 0:
            pendingAction = 'exit'
        if shares['A'] > 0 and spread >= 0:
            pendingAction = 'exit'

    # if it is a market open based on the pending action, enter and short/buy each stock OR exit and calculate realized PnL and sell our shares
    if session == 'open':
        if pendingAction == 'entry':
            shares['A'] -= 1
            shares['B'] += 1
            entryPrice.append([stockA, stockB])
            pendingAction = None

        if pendingAction == 'reverseEntry':
            shares['A'] += 1
            shares['B'] -= 1
            entryPrice.append([stockA, stockB])
            pendingAction = None

        if pendingAction == 'exit':
            realizedPnL += shares['A'] * (stockA - entryPrice[-1][0]) + shares['B'] * (stockB - entryPrice[-1][1])
            shares['A'] = 0
            shares['B'] = 0
            exitPrice.append([stockA, stockB])
            pendingAction = None

    # calculate unrealized PnL
    if shares['A'] == 0:
        unrealizedPnL = 0.0
    if shares['A'] != 0:
        unrealizedPnL = shares['A'] * (stockA - entryPrice[-1][0]) + shares['B'] * (stockB - entryPrice[-1][1])
    
    print(realizedPnL + unrealizedPnL)
            


    


        