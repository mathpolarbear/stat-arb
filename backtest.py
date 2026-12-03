from collections import defaultdict
import csv
from statistics import mean, stdev
from datetime import date as dt

stocksA = []; stocksB = []; sessions = []; dates = []

# get data from csv!
with open('events.csv', newline='') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        stocksA.append(float(row['price_a']))
        stocksB.append(float(row['price_b']))
        sessions.append(row['session'])
        dates.append(row['Date'])

splitIndex = 0
for i, date in enumerate(dates):
    if date >= '2025-01-01':
        splitIndex = i
        break

trainingSpreads = [
    a - b
    for a, b, session in zip(stocksA[:splitIndex], stocksB[:splitIndex], sessions[:splitIndex])
    if session == 'close'
]

trainingMean = mean(trainingSpreads)
trainingSTD = stdev(trainingSpreads)

def z(x, mean, std):
    return (x - mean) / std if std != 0 else 0

# make shares, entry price, exit price, action pending, realized pnl
shares = defaultdict(float)
entryPrice = []; exitPrice = []
pendingAction = None
prevDate = 0; prevZ = 0
realizedPnL = 0.0

# initialize log to track trades :p
tradeLog = []


for stockA, stockB, session, date in zip(stocksA[splitIndex:], stocksB[splitIndex:], sessions[splitIndex:], dates[splitIndex:]):

    # if it is a market close indicate what to do at open (entry/exit) and whether to short or buy
    if session == 'close':

        # calculate difference in stock prices
        spread = stockA - stockB
        zScore = z(spread, trainingMean, trainingSTD)

        if zScore >= 2 and shares['A'] == 0:
            pendingAction = 'entry'
        if zScore <= -2 and shares['A'] == 0:
            pendingAction = 'reverseEntry'

        if shares['A'] < 0 and zScore <= 0:
            pendingAction = 'exit'
        if shares['A'] > 0 and zScore >= 0:
            pendingAction = 'exit'
        
        # save signal zscore and date
        if pendingAction:
            prevZ = zScore
            prevDate = date

    # if it is a market open based on the pending action, enter and short/buy each stock OR exit and calculate realized PnL and sell our shares
    if session == 'open':
        if pendingAction == 'entry':
            tradeLog.append({'signalDate': prevDate, 'signalZScore': prevZ, 'executionDate': date, 'direction': 'Short Spread', 'executionPriceA': stockA, 'executionPriceB': stockB})
            shares['A'] -= 1
            shares['B'] += 1
            entryPrice.append([stockA, stockB])
            pendingAction = None

        if pendingAction == 'reverseEntry':
            tradeLog.append({'signalDate': prevDate, 'signalZScore': prevZ, 'executionDate': date, 'direction': 'Long Spread', 'executionPriceA': stockA, 'executionPriceB': stockB})
            shares['A'] += 1
            shares['B'] -= 1
            entryPrice.append([stockA, stockB])
            pendingAction = None

        if pendingAction == 'exit':
            tradeRealizedPnL = shares['A'] * (stockA - entryPrice[-1][0]) + shares['B'] * (stockB - entryPrice[-1][1])
            realizedPnL += tradeRealizedPnL
            tradeLog[-1].update({'exitSignalDate': prevDate, 'exitSignalZScore': prevZ, 'exitDate': date, 'exitPriceA': stockA, 'exitPriceB': stockB, 'realizedPnL': tradeRealizedPnL, 'Holding Days': (dt.fromisoformat(date) - dt.fromisoformat(tradeLog[-1]['executionDate'])).days})
            shares['A'] = 0
            shares['B'] = 0
            exitPrice.append([stockA, stockB])
            pendingAction = None

    # calculate unrealized PnL
    if shares['A'] == 0:
        unrealizedPnL = 0.0
    if shares['A'] != 0:
        unrealizedPnL = shares['A'] * (stockA - entryPrice[-1][0]) + shares['B'] * (stockB - entryPrice[-1][1])

for trade in tradeLog:
    if 'Holding Days' not in trade:
        trade['Holding Days'] = (dt.fromisoformat(dates[-1]) - dt.fromisoformat(trade['executionDate'])).days

# gather results
completedTrades = [trade for trade in tradeLog if 'exitDate' in trade]

# print results
print('Total entries:', len(tradeLog))
print('Completed trades:', len(completedTrades)) 
print('Open positions:', len(tradeLog) - len(completedTrades)) 
print('Average holding days:', sum(trade['Holding Days'] for trade in completedTrades) / len(completedTrades)) if completedTrades else print('Average holding days: N/A')
print('Winning trades:', len([trade for trade in completedTrades if trade['realizedPnL'] > 0])) 
print('Losing trades:', len([trade for trade in completedTrades if trade['realizedPnL'] < 0])) 
print('Win rate:', len([trade for trade in completedTrades if trade['realizedPnL'] > 0]) / len(completedTrades)) if completedTrades else print('Win rate: N/A')
print('Average realized P&L:', sum(trade['realizedPnL'] for trade in completedTrades) / len(completedTrades)) if completedTrades else print('Average realized P&L: N/A')
print('Largest realized profit:', max(trade['realizedPnL'] for trade in completedTrades)) if completedTrades else print('Largest realized profit: N/A')
print('Largest realized loss:', min(trade['realizedPnL'] for trade in completedTrades)) if completedTrades else print('Largest realized loss: N/A')
print('Cumulative realized P&L:', sum(trade['realizedPnL'] for trade in completedTrades))  
print("Unrealized P&L:", unrealizedPnL)
print('Total P&L:', realizedPnL + unrealizedPnL)

    


        