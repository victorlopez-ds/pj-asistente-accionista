
from pathlib import Path

from .loaders import load_documents, normalize_document
from .metadata import assign_metadata
from .sec_client import obtain_cik_mapper
from .config import CORPUS_DIR


class CorpusProcessor:

    def __init__(self, corpus_dir: Path = CORPUS_DIR):
        self.corpus_dir = corpus_dir
        self.cik_mapper = obtain_cik_mapper()
        self.processed_documents = list()

    def process(self):
        documents = load_documents(self.corpus_dir)

        self.processed_documents = []

        for doc_dict in documents:
            document = doc_dict["doc"]

            # Normalizamos el texto del documento
            document = normalize_document(document)

            # Le asignamos metadatos
            metadata = assign_metadata(
                doc=document,
                path_file=doc_dict["path_file"],
                ticker=doc_dict["ticker"],
                document_type=doc_dict["document_type"],
                cik_mapper=self.cik_mapper,
            )

            document.metadata.update(metadata)
            self.processed_documents.append(document)

        return self.processed_documents


if __name__ == "__main__":
    processor = CorpusProcessor(CORPUS_DIR)
    documents = processor.process()

    print(f"Documentos procesados: {len(documents)}")