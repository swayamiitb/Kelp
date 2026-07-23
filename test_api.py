import requests
import json

r = requests.get('http://localhost:8000/api/v1/market-news', timeout=30)
data = r.json()
print('=' * 60)
print('MARKET NEWS API RESPONSE')
print('=' * 60)
for i, n in enumerate(data['news'], 1):
    title = n.get('title', 'No title')[:60]
    source = n.get('source', 'Unknown')
    date = n.get('date', 'No date')
    summary = n.get('summary', 'No summary')[:80]
    print(f"{i}. {title}...")
    print(f"   Source: {source} | Date: {date}")
    print(f"   Summary: {summary}...")
    print()
