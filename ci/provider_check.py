"""Inspect consolidated statement units and labels."""
from io import BytesIO
import requests
from pypdf import PdfReader

for year in [2025,2024]:
    url = f"https://www.apple.com/newsroom/pdfs/fy{year}-q4/FY{year%100}_Q4_Consolidated_Financial_Statements.pdf"
    r = requests.get(url,timeout=15)
    r.raise_for_status()
    p = PdfReader(BytesIO(r.content)).pages[1].extract_text()
    print(f"::notice::{year} " + " ".join(p[:400].split()))
    print("::notice::" + repr([line for line in p.splitlines() if 'total assets' in line.lower() or 'equity' in line.lower()])[:350])
