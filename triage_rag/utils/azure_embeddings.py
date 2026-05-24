

from __future__ import annotations

import logging
from collections.abc import Callable
from functools import lru_cache

import numpy as np
from openai import AzureOpenAI

import config

logger = logging.getLogger(__name__)

_BATCH_SIZE = 64


@lru_cache(maxsize=1)
def _cliente() -> AzureOpenAI:
    if not config.AZURE_OPENAI_KEY or not config.AZURE_OPENAI_ENDPOINT:
        raise RuntimeError(
            "Azure OpenAI não configurado. Defina AZURE_OPENAI_API_KEY e AZURE_OPENAI_ENDPOINT no .env."
        )
    return AzureOpenAI(
        api_key=config.AZURE_OPENAI_KEY,
        api_version=config.AZURE_OPENAI_API_VERSION,
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT.rstrip("/"),
    )


def _normalizar_l2(matriz: np.ndarray) -> np.ndarray:
    """Normaliza linhas para similaridade cosseno via produto interno no FAISS."""
    normas = np.linalg.norm(matriz, axis=1, keepdims=True)
    normas = np.where(normas == 0, 1.0, normas)
    return (matriz / normas).astype(np.float32)


def embed_texts(
    textos: list[str],
    on_batch: Callable[[int, int], None] | None = None,
) -> np.ndarray:
    """
    Gera matriz (n, dim) de embeddings para uma lista de textos.

    Usa o deployment configurado em AZURE_DEPLOYMENT_EMBEDDING.
    """
    if not textos:
        return np.zeros((0, config.EMBEDDING_DIMENSION), dtype=np.float32)

    cliente = _cliente()
    deployment = config.AZURE_DEPLOYMENT_EMBEDDING
    vetores: list[list[float]] = []

    for inicio in range(0, len(textos), _BATCH_SIZE):
        lote = textos[inicio : inicio + _BATCH_SIZE]
        fim = inicio + len(lote)
        logger.info("Embeddings Azure: lote %d–%d de %d", inicio + 1, fim, len(textos))
        if on_batch:
            on_batch(fim, len(textos))
        resposta = cliente.embeddings.create(model=deployment, input=lote)
        ordenados = sorted(resposta.data, key=lambda item: item.index)
        vetores.extend(item.embedding for item in ordenados)

    matriz = np.array(vetores, dtype=np.float32)
    if matriz.shape[1] != config.EMBEDDING_DIMENSION:
        logger.warning(
            "Dimensão retornada (%d) difere da esperada (%d). Atualize EMBEDDING_DIMENSION no .env.",
            matriz.shape[1],
            config.EMBEDDING_DIMENSION,
        )
    return _normalizar_l2(matriz)


def embed_query(texto: str) -> np.ndarray:
    """Embedding L2-normalizado para uma única query."""
    matriz = embed_texts([texto.strip()])
    return matriz[0]


def testar_conexao() -> dict:
    """Teste leve da API de embeddings."""
    try:
        vetor = embed_query("teste de conexão")
        return {
            "ok": True,
            "mensagem": f"Azure Embeddings OK ({config.AZURE_DEPLOYMENT_EMBEDDING}, dim={len(vetor)}).",
        }
    except Exception as exc:
        logger.error("Teste Azure Embeddings falhou: %s", exc)
        return {"ok": False, "mensagem": str(exc)}
