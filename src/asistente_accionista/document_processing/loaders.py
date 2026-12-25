from langchain_community.document_loaders import UnstructuredMarkdownLoader
from langchain_core.documents import Document
from .normalization import normalize_text
from pathlib import Path

def normalize_document(document: Document) -> Document:
    document.page_content = normalize_text(document.page_content)
    return document

def load_documents(corpus_dir: Path) -> list[Document]:
    docs_list = list()
    ticker_list = [folder.name for folder in corpus_dir.iterdir()]

    for ticker in ticker_list:
        print("====="*10)
        print(f"Procesando los documentos del ticker {ticker}")
        ticker_path = corpus_dir / ticker

        docs_type_list = [folder.name for folder in ticker_path.iterdir()]

        for doc_type in docs_type_list:
            earnings_calls_path = ticker_path / doc_type

            print("Procesando archivos de: ", earnings_calls_path)

            gen = earnings_calls_path.rglob("*.md")

            for path_file in gen:

                loader = UnstructuredMarkdownLoader(str(path_file), mode="single")
                doc = loader.load()[0]

                docs_list.append({
                    "doc": doc,
                    "path_file": path_file,
                    "ticker": ticker,
                    "document_type": doc_type
                })


    return docs_list
