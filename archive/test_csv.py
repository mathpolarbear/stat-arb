import csv
with open('toy_prices.csv', newline='') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        print(row['price_a'], row['price_b'])