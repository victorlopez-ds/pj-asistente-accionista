import requests
from .config import SEC_HEADERS, COMPANY_TICKERS_PATH
from pathlib import Path
import json
import os

def download_cik_mapper(dest: Path) -> dict:
    """Descarga company_tickers.json y lo devuelve como dict."""
    url = "https://www.sec.gov/files/company_tickers.json"
    r = requests.get(url, headers=SEC_HEADERS, timeout=30)
    r.raise_for_status()

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(r.text, encoding="utf-8")

    return r.json()

def obtain_cik_mapper() -> dict:
    if COMPANY_TICKERS_PATH.is_file():
        with COMPANY_TICKERS_PATH.open("r", encoding="utf-8") as f:
            cik_mapper = json.load(f)
    else:
        cik_mapper = download_cik_mapper(COMPANY_TICKERS_PATH)

    cik_mapper = {row["ticker"]: row["cik_str"] for row in cik_mapper.values()}
    cik_mapper["XOM"] = 34088
    
    return cik_mapper


def obtain_sec_submissions(cik):
    """Descarga submissions.json y lo devuelve como dict."""
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    r = requests.get(url, headers=SEC_HEADERS, timeout=30)
    r.raise_for_status()

    return r.json()

def obtain_filing_date(submissions: dict, year: str) -> str:
    """year es el año del fichero, p. ej. '2025'."""
    def match(rows):
        for form, filed, reported in rows:
            if form == "10-K" and reported.startswith(f"{year}-"):
                return filed

        return None

    recent = submissions["filings"]["recent"]
    filed = match(zip(recent["form"], recent["filingDate"], recent["reportDate"]))
    if filed:
        return filed

    # Si no se encuentra en recent, lo buscamos en ficheros pasados
    start, end = f"{year}-01-01", f"{int(year) + 1}-03-31"
    for extra in submissions["filings"]["files"]:
        if extra["filingTo"] < start or extra["filingFrom"] > end:
            continue

        url = f"https://data.sec.gov/submissions/{extra['name']}"
        r = requests.get(url, headers=SEC_HEADERS, timeout=30)
        r.raise_for_status()
        data = r.json()

        filed = match(zip(data["form"], data["filingDate"], data["reportDate"]))
        if filed:
            return filed

    raise ValueError(f"No hay 10-K con report date en {year}")

if __name__ == "__main__":
    cik_mapper_json = download_cik_mapper(COMPANY_TICKERS_PATH)
    cik_mapper = obtain_cik_mapper(cik_mapper_json)
    cik_mapper["XOM"] = 34088