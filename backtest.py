# ==================================================
# Imports
# ==================================================
from collections import defaultdict
import csv
from statistics import mean, stdev
from datetime import date as dt
import matplotlib.pyplot as plt

stocksA = []; stocksB = []; sessions = []; dates = []

# ==================================================
# Get Historical Data
# ==================================================
with open('events.csv', newline='') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        stocksA.append(float(row['price_a']))
        stocksB.append(float(row['price_b']))
        sessions.append(row['session'])
        dates.append(row['Date'])

splitIndex = None
for i, date in enumerate(dates):
    if date >= '2025-01-01':
        splitIndex = i
        break
if splitIndex is None:
    raise ValueError('No testing period found')

# ==================================================
# Training Statistics
# ==================================================
trainingSpreads = [
    a - b
    for a, b, session in zip(stocksA[:splitIndex], stocksB[:splitIndex], sessions[:splitIndex])
    if session == 'close'
]

if len(trainingSpreads) < 2:
    raise ValueError('Fewer than two training closing observations')

# get mean and std then initialize z function
trainingMean = mean(trainingSpreads)
trainingSTD = stdev(trainingSpreads)

if trainingSTD == 0:
    raise ValueError('Standard deviation equals 0')

def z(x, mean, std):
    return (x - mean) / std

# ==================================================
# Backtest Variable Initialization
# ==================================================
costBps = 1
totalCosts = 0.0

capital = 100000
if capital <= 0:
    raise ValueError('Starting capital must be greater than 0')

grossPeakEquity = capital; netPeakEquity = capital - totalCosts; grossMaxDrawdown = 0; netMaxDrawdown = 0
equityCurve = [{'date': '2025-01-01', 'session': 'initial', 'grossEquity': capital, 'netEquity': capital - totalCosts}]
zScoreHistory = []
# make shares, entry price, exit price, action pending, realized pnl
shares = defaultdict(float)
entryPrice = []
pendingAction = None
prevDate = 0; prevZ = 0
realizedPnL = 0.0
zThreshold = 1.25

# initialize log to track trades :p
tradeLog = []

# ==================================================
# Trading Engine
# ==================================================
if 'close' not in sessions[splitIndex:]:
    raise ValueError('No closes in testing period')

for stockA, stockB, session, date in zip(stocksA[splitIndex:], stocksB[splitIndex:], sessions[splitIndex:], dates[splitIndex:]):

    # if it is a market close indicate what to do at open (entry/exit) and whether to short or buy
    if session == 'close':

        # calculate difference in stock prices
        spread = stockA - stockB
        zScore = z(spread, trainingMean, trainingSTD)
        zScoreHistory.append({'date': date, 'zScore': zScore})

        if zScore >= zThreshold and shares['A'] == 0:
            pendingAction = 'entry'
        if zScore <= -zThreshold and shares['A'] == 0:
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
        numShares = int(capital // (stockA + stockB))
        if pendingAction == 'entry':
            if numShares > 0:
                tradeLog.append({'signalDate': prevDate, 'signalZScore': prevZ, 'executionDate': date, 'direction': 'Short Spread', 'executionPriceA': stockA, 'executionPriceB': stockB, 'sharesA': -numShares, 'sharesB': numShares, 'grossExposure': numShares * (stockA + stockB), 'entryCost': numShares * (stockA + stockB) * .0001 * costBps})
                totalCosts += numShares * (stockA + stockB) * .0001 * costBps
                shares['A'] -= 1 * numShares
                shares['B'] += 1 * numShares
                entryPrice.append([stockA, stockB])
            pendingAction = None

        if pendingAction == 'reverseEntry': 
            if numShares > 0:
                tradeLog.append({'signalDate': prevDate, 'signalZScore': prevZ, 'executionDate': date, 'direction': 'Long Spread', 'executionPriceA': stockA, 'executionPriceB': stockB, 'sharesA': numShares, 'sharesB': -numShares, 'grossExposure': numShares * (stockA + stockB), 'entryCost': numShares * (stockA + stockB) * .0001 * costBps})
                totalCosts += numShares * (stockA + stockB) * .0001 * costBps
                shares['A'] += 1 * numShares 
                shares['B'] -= 1 * numShares
                entryPrice.append([stockA, stockB])
            pendingAction = None


        if pendingAction == 'exit':
            tradeRealizedPnL = shares['A'] * (stockA - entryPrice[-1][0]) + shares['B'] * (stockB - entryPrice[-1][1])
            realizedPnL += tradeRealizedPnL
            exitCost = ((abs(shares['A']) * stockA) + (abs(shares['B'])) * stockB) * .0001 * costBps
            totalCosts += exitCost
            tradeLog[-1].update({'exitSignalDate': prevDate, 'exitSignalZScore': prevZ, 'exitDate': date, 'exitPriceA': stockA, 'exitPriceB': stockB, 'realizedPnL': tradeRealizedPnL, 'Holding Days': (dt.fromisoformat(date) - dt.fromisoformat(tradeLog[-1]['executionDate'])).days, 'exitCost': exitCost, 'totalTradeCost': tradeLog[-1]['entryCost'] + exitCost, 'netRealizedPnL': tradeRealizedPnL - (tradeLog[-1]['entryCost'] + exitCost)})
            shares['A'] = 0
            shares['B'] = 0
            pendingAction = None

    # calculate unrealized PnL
    if shares['A'] == 0:
        unrealizedPnL = 0.0
    if shares['A'] != 0:
        unrealizedPnL = shares['A'] * (stockA - entryPrice[-1][0]) + shares['B'] * (stockB - entryPrice[-1][1])
    
    # equity curve and drawdown :P
    grossEquity = capital + realizedPnL + unrealizedPnL
    netEquity = grossEquity - totalCosts
    equityCurve.append({'date': date, 'session': session, 'grossEquity': grossEquity, 'netEquity': netEquity})
    grossPeakEquity = max(grossPeakEquity, grossEquity)
    netPeakEquity = max(netPeakEquity, netEquity)
    grossMaxDrawdown = max(grossMaxDrawdown, (grossPeakEquity - grossEquity) / grossPeakEquity * 100)
    netMaxDrawdown = max(netMaxDrawdown, (netPeakEquity - netEquity) / netPeakEquity * 100)

for trade in tradeLog:
    if 'Holding Days' not in trade:
        trade['Holding Days'] = (dt.fromisoformat(dates[-1]) - dt.fromisoformat(trade['executionDate'])).days

# gather results
completedTrades = [trade for trade in tradeLog if 'exitDate' in trade]

for trade in tradeLog:
    print(trade)
# ==================================================
# Performance
# ==================================================
print('Total entries:', len(tradeLog))
print('Completed trades:', len(completedTrades)) 
print('Open positions:', len(tradeLog) - len(completedTrades)) 
print('Average holding days:', sum(trade['Holding Days'] for trade in completedTrades) / len(completedTrades)) if completedTrades else print('Average holding days: N/A')
print('Gross winning trades:', len([trade for trade in completedTrades if trade['realizedPnL'] > 0])) 
print('Net winning trades:', len([trade for trade in completedTrades if trade['netRealizedPnL'] > 0]))
print('Gross losing trades:', len([trade for trade in completedTrades if trade['realizedPnL'] < 0])) 
print('Net losing trades:', len([trade for trade in completedTrades if trade['netRealizedPnL'] < 0]))
print('Gross win rate:', len([trade for trade in completedTrades if trade['realizedPnL'] > 0]) / len(completedTrades)) if completedTrades else print('Win rate: N/A')
print('Net win rate:', len([trade for trade in completedTrades if trade['netRealizedPnL'] > 0]) / len(completedTrades)) if completedTrades else print('Win rate: N/A')
print('Gross average realized P&L:', sum(trade['realizedPnL'] for trade in completedTrades) / len(completedTrades)) if completedTrades else print('Average realized P&L: N/A')
print('Net average realized P&L:', sum(trade['netRealizedPnL'] for trade in completedTrades) / len(completedTrades)) if completedTrades else print('Average realized P&L: N/A')
print('Gross best realized trade:', max(trade['realizedPnL'] for trade in completedTrades)) if completedTrades else print('Gross best realized trade: N/A')
print('Net best realized trade:', max(trade['netRealizedPnL'] for trade in completedTrades)) if completedTrades else print('Net best realized trade: N/A')
print('Gross worst realized trade:', min(trade['realizedPnL'] for trade in completedTrades)) if completedTrades else print('Gross worst realized trade: N/A')
print('Net worst realized trade:', min(trade['netRealizedPnL'] for trade in completedTrades)) if completedTrades else print('Net worst realized trade: N/A')
print('Gross cumulative realized P&L:', sum(trade['realizedPnL'] for trade in completedTrades))
print('Net cumulative realized P&L:', sum(trade['netRealizedPnL'] for trade in completedTrades))
print('Gross unrealized P&L:', unrealizedPnL)
if shares['A'] or shares['B']:
    print('Net unrealized P&L:', unrealizedPnL - tradeLog[-1]['entryCost'])
else:
    print('Net unrealized P&L:', unrealizedPnL)
print('Gross total P&L:', realizedPnL + unrealizedPnL)
print('Total transaction costs:', totalCosts)
print('Net total P&L:', realizedPnL + unrealizedPnL - totalCosts)
print('Gross percentage return:', (equityCurve[-1]['grossEquity'] - equityCurve[0]['grossEquity']) / equityCurve[0]['grossEquity'] * 100, '%')
print('Net percentage return:', (equityCurve[-1]['netEquity'] - equityCurve[0]['netEquity']) / equityCurve[0]['netEquity'] * 100, '%')
print('Gross maximum drawdown:', grossMaxDrawdown, '%')
print('Net maximum drawdown:', netMaxDrawdown, '%')

# ==================================================
# Visualizations
# ==================================================
# extract from equitycurve
ePltDates = []
pltGrossEquity = []
pltNetEquity = []
for d in equityCurve:
    ePltDates.append(dt.fromisoformat(d['date'])); pltGrossEquity.append(d['grossEquity']); pltNetEquity.append(d['netEquity'])

# initialize equity plot!
fig, ax = plt.subplots(figsize=(10,5))
ax.axhline(capital, linestyle='--', linewidth=2,
 label='Starting Capital', color='black')
ax.plot(ePltDates, pltGrossEquity, label='Gross Equity', linewidth=2)
ax.plot(ePltDates, pltNetEquity, label='Net Equity', linewidth=2)

# labels bleh
ax.set_title('Gross vs. Net Equity')
ax.set_xlabel('Date')
ax.set_ylabel('Portfolio equity ($)')
ax.legend()

ax.ticklabel_format(useOffset=False, axis='y')

# save it
fig.tight_layout()
plt.savefig('equity_curve.png', bbox_inches='tight')

#extract from zScoreHistory
pltZScore = []
zPltDates = []
for d in zScoreHistory:
    pltZScore.append(d['zScore']); zPltDates.append(dt.fromisoformat(d['date']))


#markers
shortDates = []
shortZScores = []
longDates = []
longZScores = []
exitDates = []
exitZScores = []

for trade in tradeLog:
    if trade['direction'] == 'Short Spread':
        shortDates.append(dt.fromisoformat(trade['signalDate'])); shortZScores.append(trade['signalZScore'])
    else:
        longDates.append(dt.fromisoformat(trade['signalDate'])); longZScores.append(trade['signalZScore'])

    if 'exitDate' in trade:
        exitDates.append(dt.fromisoformat(trade['exitSignalDate'])); exitZScores.append(trade['exitSignalZScore'])

#initialize z score plot
fig2, ax2 = plt.subplots(figsize=(10,5))
ax2.axhline(zThreshold, linestyle='--', linewidth=2, color='red')
ax2.axhline(-zThreshold, linestyle='--', linewidth=2, color='red')
ax2.axhline(0, linestyle='--', linewidth=2, color='grey')
ax2.plot(zPltDates, pltZScore, label='Z-Score', linewidth=2)
ax2.scatter(shortDates, shortZScores, marker='v', color='red', label='Short Entry')
ax2.scatter(longDates, longZScores, marker='^', color='green', label='Long Entry')
ax2.scatter(exitDates, exitZScores, marker='o', color='orange', label='Exit Signal')

#labels
ax2.set_title('Z-Score Spread')
ax2.set_xlabel('Date')
ax2.set_ylabel('Z-Score')
ax2.legend()

ax2.ticklabel_format(useOffset=False, axis='y')

# save it
fig2.tight_layout()
plt.savefig('zscore_plot.png', bbox_inches='tight')
plt.show()



        