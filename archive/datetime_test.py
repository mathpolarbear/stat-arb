from datetime import date

start = date.fromisoformat('2025-01-01')
end = date.fromisoformat('2025-01-10')

difference = end - start

print(difference)
print(difference.days)