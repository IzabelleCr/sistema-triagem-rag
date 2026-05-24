
import hashlib
import logging
import os
import pickle
import uuid
from pathlib import Path
from typing import Any

import faiss
import numpy as np
import pdfplumber
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config
from utils import azure_embeddings, index_progress

logger = logging.getLogger(__name__)

Chunk = dict[str, Any]
RetrievedChunk = dict[str, Any]

_BACKEND_FILE = "index_backend.txt"


def _hash_docs_dir() -> str:
    doc_path = Path(config.DOCS_DIR)
    pdfs = sorted(doc_path.glob("*.pdf"))
    fingerprint = "|".join(f"{p.name}:{p.stat().st_size}" for p in pdfs)
    return hashlib.md5(fingerprint.encode()).hexdigest()


def _hash_file_path() -> str:
    return os.path.join(config.VECTOR_STORE_DIR, "docs_hash.txt")


def _backend_file_path() -> str:
    return os.path.join(config.VECTOR_STORE_DIR, _BACKEND_FILE)


def _backend_atual() -> str:
    return f"azure:{config.AZURE_DEPLOYMENT_EMBEDDING}:{config.EMBEDDING_DIMENSION}"


def _index_needs_rebuild() -> bool:
    index_path = os.path.join(config.VECTOR_STORE_DIR, "index.faiss")
    meta_path = os.path.join(config.VECTOR_STORE_DIR, "index.pkl")
    hash_path = _hash_file_path()
    backend_path = _backend_file_path()

    if not os.path.exists(index_path) or not os.path.exists(meta_path):
        return True
    if not os.path.exists(hash_path) or not os.path.exists(backend_path):
        return True

    with open(hash_path, encoding="utf-8") as f:
        hash_salvo = f.read().strip()
    with open(backend_path, encoding="utf-8") as f:
        backend_salvo = f.read().strip()

    return hash_salvo != _hash_docs_dir() or backend_salvo != _backend_atual()


def _extrair_texto_pdf(caminho_pdf: str) -> list[dict[str, Any]]:
    paginas: list[dict[str, Any]] = []
    nome_arquivo = os.path.basename(caminho_pdf)

    try:
        with pdfplumber.open(caminho_pdf) as pdf:
            for i, pagina in enumerate(pdf.pages, start=1):
                texto = pagina.extract_text()
                if texto and texto.strip():
                    paginas.append({
                        "page_text": texto.strip(),
                        "page_num": i,
                        "source": nome_arquivo,
                    })
    except Exception as exc:
        logger.error("Erro ao extrair PDF '%s': %s", caminho_pdf, exc)

    return paginas


def _criar_chunks(paginas: list[dict[str, Any]]) -> list[Chunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[Chunk] = []
    for pagina in paginas:
        for parte in splitter.split_text(pagina["page_text"]):
            if len(parte.strip()) < 50:
                continue
            chunks.append({
                "text": parte.strip(),
                "source": pagina["source"],
                "page": pagina["page_num"],
                "chunk_id": str(uuid.uuid4()),
            })
    return chunks


def build_index(force: bool = False) -> dict[str, Any]:
    """Constrói ou reconstrói o índice FAISS com embeddings Azure OpenAI."""
    os.makedirs(config.VECTOR_STORE_DIR, exist_ok=True)
    os.makedirs(config.DOCS_DIR, exist_ok=True)

    erros = config.validar_configuracao()
    if erros:
        raise RuntimeError(" | ".join(erros))

    pdfs = list(Path(config.DOCS_DIR).glob("*.pdf"))
    if not pdfs:
        logger.warning("Nenhum PDF em '%s'.", config.DOCS_DIR)
        return {"num_chunks": 0, "num_docs": 0, "hash_docs": ""}

    if not force and not _index_needs_rebuild():
        meta = _carregar_metadados()
        return {
            "num_chunks": len(meta),
            "num_docs": len({c["source"] for c in meta}),
            "hash_docs": _hash_docs_dir(),
        }

    logger.info("Indexando %d PDFs com Azure OpenAI (%s)...", len(pdfs), config.AZURE_DEPLOYMENT_EMBEDDING)
    index_progress.iniciar(len(pdfs))

    todas_paginas: list[dict[str, Any]] = []
    for i, pdf_path in enumerate(pdfs, start=1):
        paginas = _extrair_texto_pdf(str(pdf_path))
        todas_paginas.extend(paginas)
        index_progress.pdf_extraido(i, len(pdfs), pdf_path.name, len(paginas))
        logger.info("  '%s': %d páginas", pdf_path.name, len(paginas))

    if not todas_paginas:
        return {"num_chunks": 0, "num_docs": 0, "hash_docs": ""}

    chunks = _criar_chunks(todas_paginas)
    textos = [c["text"] for c in chunks]
    index_progress.iniciar_embeddings(len(textos))
    embeddings = azure_embeddings.embed_texts(textos, on_batch=index_progress.lote_embeddings)

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    faiss.write_index(index, os.path.join(config.VECTOR_STORE_DIR, "index.faiss"))
    with open(os.path.join(config.VECTOR_STORE_DIR, "index.pkl"), "wb") as f:
        pickle.dump(chunks, f)
    with open(_hash_file_path(), "w", encoding="utf-8") as f:
        f.write(_hash_docs_dir())
    with open(_backend_file_path(), "w", encoding="utf-8") as f:
        f.write(_backend_atual())

    logger.info("Índice FAISS salvo (%d chunks, dim=%d).", len(chunks), embeddings.shape[1])
    index_progress.concluir(len(chunks), len(pdfs))
    return {"num_chunks": len(chunks), "num_docs": len(pdfs), "hash_docs": _hash_docs_dir()}


def _carregar_indice() -> tuple[faiss.Index, list[Chunk]]:
    index_path = os.path.join(config.VECTOR_STORE_DIR, "index.faiss")
    meta_path = os.path.join(config.VECTOR_STORE_DIR, "index.pkl")

    if not os.path.exists(index_path) or not os.path.exists(meta_path):
        raise FileNotFoundError(
            f"Índice não encontrado em '{config.VECTOR_STORE_DIR}'. Execute a indexação primeiro."
        )

    index = faiss.read_index(index_path)
    with open(meta_path, "rb") as f:
        chunks = pickle.load(f)
    return index, chunks


def _carregar_metadados() -> list[Chunk]:
    meta_path = os.path.join(config.VECTOR_STORE_DIR, "index.pkl")
    if not os.path.exists(meta_path):
        return []
    with open(meta_path, "rb") as f:
        return pickle.load(f)


def recuperar(query: str, k: int = config.TOP_K) -> list[RetrievedChunk]:
    """Recupera chunks via FAISS + embedding Azure da query."""
    if not query or not query.strip():
        raise ValueError("Query não pode ser vazia.")

    try:
        index, chunks = _carregar_indice()
    except FileNotFoundError as exc:
        logger.warning("%s", exc)
        return []

    query_vec = azure_embeddings.embed_query(query.strip()).reshape(1, -1)
    scores, indices = index.search(query_vec, k)

    resultados: list[RetrievedChunk] = []
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1 or float(score) < config.MIN_SIMILARITY:
            continue
        chunk = chunks[idx]
        resultados.append({
            "text": chunk["text"],
            "source": chunk["source"],
            "page": chunk["page"],
            "chunk_id": chunk["chunk_id"],
            "score": round(float(score), 4),
        })

    return resultados


def precisa_reindexar() -> bool:
    """True se há PDFs novos/alterados ou índice ausente."""
    if not list(Path(config.DOCS_DIR).glob("*.pdf")):
        return False
    return _index_needs_rebuild()


def status_indice() -> dict[str, Any]:
    index_path = os.path.join(config.VECTOR_STORE_DIR, "index.faiss")
    meta_path = os.path.join(config.VECTOR_STORE_DIR, "index.pkl")

    if not os.path.exists(index_path) or not os.path.exists(meta_path):
        return {
            "existe": False,
            "num_chunks": 0,
            "num_docs": 0,
            "fontes": [],
            "hash_atual": "",
            "backend": "",
        }

    chunks = _carregar_metadados()
    backend = ""
    if os.path.exists(_backend_file_path()):
        with open(_backend_file_path(), encoding="utf-8") as f:
            backend = f.read().strip()

    return {
        "existe": True,
        "num_chunks": len(chunks),
        "num_docs": len({c["source"] for c in chunks}),
        "fontes": sorted({c["source"] for c in chunks}),
        "hash_atual": _hash_docs_dir(),
        "backend": backend or _backend_atual(),
    }
