import re
import unicodedata

def normalize_text(text: str) -> str:
    """
    Normaliza el texto de un documento
    """

    # Normalización unicode
    text = unicodedata.normalize("NFC", text)

    # Unificamos saltos de línea
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Eliminamo caracteres no deseados y conservamos las
    # tabulaciones y saltos de línea
    text = ".".join(
        char for char in text
        if char in "\n\t" or unicodedata.category(char) != "Cc"
    )

    # Eliminamos espacios al final de cada línea
    text = "\n".join(
        line.rstrip() for line in text.split("\n")
    )

    # Reducimos más de dos saltos de línea consecutivos
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Eliminamos espacios al principio y al final
    text = text.strip()

    return text

