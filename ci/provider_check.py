"""Inspect structure of public financial tables before choosing field mappings."""
import requests

for name, url, params in [
    ("Nasdaq", "https://api.nasdaq.com/api/company/AAPL/financials", {"frequency": 1}),
    ("Eastmoney", "https://datacenter-web.eastmoney.com/api/data/v1/get", dict(
        reportName="RPT_DMSK_FN_BALANCE", columns="ALL",
        filter="""(SECURITY_CODE="600519")(REPORT_DATE='2024-12-31')""", pageSize=1)),
    ("Apple", "https://www.apple.com/newsroom/2025/10/apple-reports-fourth-quarter-results/", {}),
]:
    try:
        r = requests.get(url, params=params, timeout=12)
        print(f"::notice::{name} {r.status_code}")
        r.raise_for_status()
        if name == "Nasdaq":
            data = r.json()["data"]["balanceSheetTable"]
            print("::notice::" + str(data["headers"])[:220])
            for item in data["rows"]:
                key = (item.get('value1') or '').lower()
                if 'total assets' in key or 'equity' in key:
                    print("::notice::" + str(item)[:230])
        if name == "Eastmoney":
            row = r.json()["result"]["data"][0]
            print("::notice::" + str({k:v for k,v in row.items() if k.startswith(('SECURITY','REPORT_DATE','TOTAL_','EQUITY','PARENT','CURRENCY'))})[:800])
        if name == "Apple":
            import re
            print("::notice::" + str(re.findall('https://www.apple.com/[^" ]+?pdf',r.text))[:200])
    except Exception as e:
        print(f"::warning::{name} {type(e).__name__}")
