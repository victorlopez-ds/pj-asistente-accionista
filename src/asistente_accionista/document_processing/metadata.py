import re
from datetime import date
from pathlib import Path

from .sec_client import obtain_sec_submissions, obtain_filing_date

# Funciones necesarios para obtener los metadatos

def obtain_filename(path_file: Path) -> str:
    """
    A partir del path obtenemos el nombre del fichero,
    que será el identificador del documento
    """

    return path_file.stem

def obtain_doc_id(
        path_file: Path,
        ticker: str,
        document_type: str
) -> str:
    """
    A partir del path, el ticker y el doc type 
    obtenemos el identificador del documento
    """
    filename = obtain_filename(path_file)
    return ticker + "_" + document_type + "_" + filename

def obtain_quarter(path_file: Path) -> int:
    """
    A partir del path obtenemos el cuatrimestre al que pertenece
    el documento
    """

    filename = obtain_filename(path_file)
    coincidencia = re.search(r'Q(\d)', filename)

    return int(coincidencia.group(0).replace("Q", ""))

def obtain_fiscal_year(path_file: Path) -> int:
    """
    A partir del path obtenemos el año fiscal al que pertenece el
    documento
    """

    filename = obtain_filename(path_file)
    coincidencia = re.search(r'\d{4}', filename)

    return int(coincidencia.group(0))

def obtain_event_date(path_file: Path) -> str:
    """
    A partir del path obtenemos la fecha del evento
    """

    filename = obtain_filename(path_file)
    coincidencia = re.search(r'\d{4}-\d{2}-\d{2}', filename)

    fecha_str = coincidencia.group(0)

    return date.fromisoformat(fecha_str)

def obtain_accession_number(path_file: Path) -> str:
    """
    A partir del path leemos e iteramos por cada fila
    del fichero hasta encontrar "Commission File Number"
    """

    coincidencia = False
    string_of_interest = "Commission File Number"

    with open(path_file, "r", encoding="utf-8") as f:
        while (line := f.readline()) and not coincidencia:
            sanitized_line = line.strip("\r\n")

            if string_of_interest in sanitized_line:
                coincidencia = re.search(r"\d{3}-\d{5}", sanitized_line)


    if coincidencia:
        return coincidencia.group(0)

    else:
        return ""

def assign_metadata(
        doc,
        path_file: Path,
        ticker: str,
        document_type: str,
        cik_mapper: dict
) -> dict:
    """
    Asigna metadatos al documento de earnings calls
    """
    doc.metadata["ticker"] = ticker
    doc.metadata["document_type"] = document_type
    doc.metadata["document_id"] = obtain_doc_id(path_file, ticker, document_type)

    fiscal_year = obtain_fiscal_year(path_file)
    doc.metadata["fiscal_year"] = fiscal_year

    if document_type == "earnings_calls":
        doc.metadata["fiscal_quarter"] = obtain_quarter(path_file)
        doc.metadata["event_date"] = obtain_event_date(path_file)

    elif document_type == "10-K":
        cik = str(cik_mapper[ticker])
        cik = (10 - len(cik)) * '0' + cik
        submissions = obtain_sec_submissions(cik)

        doc.metadata["filing_date"] = obtain_filing_date(submissions, fiscal_year)
        doc.metadata["accession_number"] = obtain_accession_number(path_file)

    else:
        raise ValueError(f"Tipo de documento inválido o no encontrado: {document_type}")
    
    return doc.metadata