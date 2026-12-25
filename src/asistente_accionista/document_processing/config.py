from pathlib import Path

CURRENT_DIR = Path.cwd()

ROOT_PATH = CURRENT_DIR
CORPUS_DIR = ROOT_PATH / "data" / "corpus-sp500"
COMPANY_TICKERS_PATH = ROOT_PATH / "data" / "sec" / "company_tickers.json"

SEC_HEADERS = {
    "User-Agent": "PontIA asistente-accionista victorlopez.workspace@gmail.com",
    "Accept": "application/json",
}

if __name__ == "__main__":
    print(f"Directorio actual: {CURRENT_DIR}")
    print(f"Directorio raíz del proyecto: {ROOT_PATH}")
