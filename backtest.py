from collections import defaultdict
import csv

stocksA = []; stocksB = []; sessions = []

# get data from csv!
with open('events.csv', newline='') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        stocksA.append(float(row['price_a']))
        stocksB.append(float(row['price_b']))
        sessions.append(row['session'])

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
            


    


        