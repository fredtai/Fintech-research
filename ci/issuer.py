import requests
from bs4 import BeautifulSoup
r = requests.get("https://www.microsoft.com/investor/reports/ar25/index.html",timeout=20)
print(f"::notice::status {r.status_code} size {len(r.content)} final {r.url}")
for table in BeautifulSoup(r.content,"html.parser").find_all("table"):
    lines=[" ".join(tr.stripped_strings) for tr in table.find_all("tr")]
    if any("total assets" in line.lower() for line in lines):
        print("::notice::"+str(lines[:3]+[x for x in lines if "total assets" in x.lower() or "equity" in x.lower()])[:500])
