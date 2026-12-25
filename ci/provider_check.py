"""Check for issuer-supplied statements and reporting units."""
from bs4 import BeautifulSoup
import requests
import yfinance as yf
for year in [2025,2024]:
    try:
        url = f"https://www.apple.com/newsroom/{year}/10/apple-reports-fourth-quarter-results/"
        r = requests.get(url,timeout=12)
        r.raise_for_status()
        links = [str(a.get("href")) for a in BeautifulSoup(r.content,"html.parser").select('a[href]') if any(k in a['href'].lower() for k in ['pdf','investor','cdn','financial','q4'])]
        print(f"::notice::Apple {year} {links[:5]}")
    except Exception as exc:
        print(f"::warning::Apple {type(exc).__name__}")
try:
    y=yf.Ticker("600519.SS")
    print("::notice::"+str(y.info.get("financialCurrency")))
    for k in ["Total Assets","Total Equity Gross Minority Interest","Total Liabilities Net Minority Interest"]:
        print("::notice::"+k+" "+str(y.balance_sheet.loc[k].dropna().to_list())[:180])
except Exception as exc:
    print(f"::warning::Yahoo {type(exc).__name__}")
