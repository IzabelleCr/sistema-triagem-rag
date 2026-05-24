
from typing import Any, Literal

import config
from modules import generator, normalizer, retriever, safety_validator

ModoPipeline = Literal["COM_RAG", "SEM_RAG"]


def _recuperar_chunks(texto_normalizado: str) -> list[dict[str, Any]]:
    if not config.USE_RAG:
        return []
    try:
        return retriever.recuperar(texto_normalizado)
    except Exception:
        return []


def executar_modo(
    relato: str,
    modo: ModoPipeline,
    *,
    usar_rag: bool | None = None,
    dados_normalizados: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Executa RAG (opcional) + geração + validação para um modo.

    Passe `dados_normalizados` para evitar segunda chamada ao normalizador.
    """
    if dados_normalizados is None:
        dados_normalizados = normalizer.normalizar(relato)
    texto = dados_normalizados["texto_normalizado"]

    rag_ativo = config.USE_RAG if usar_rag is None else usar_rag
    chunks: list[dict[str, Any]] = []
    if modo == "COM_RAG" and rag_ativo:
        chunks = _recuperar_chunks(texto)
        resposta = generator.gerar_com_rag(texto, chunks)
    else:
        resposta = generator.gerar_sem_rag(texto)

    validado = safety_validator.validar(
        resposta,
        chunks if modo == "COM_RAG" else [],
        modo=modo,
    )

    return {
        "dados_normalizados": dados_normalizados,
        "chunks": chunks,
        "resposta": resposta,
        "validado": validado,
        "modo": modo,
    }


def executar_triagem(
    relato: str,
    *,
    comparar_sem_rag: bool = False,
    usar_rag: bool | None = None,
) -> dict[str, Any]:
    """
    Normaliza uma vez e gera classificação COM RAG; opcionalmente SEM RAG para comparação.
    """
    dados_norm = normalizer.normalizar(relato)

    resultado_com = executar_modo(
        relato,
        "COM_RAG",
        usar_rag=usar_rag,
        dados_normalizados=dados_norm,
    )
    saida: dict[str, Any] = {
        "relato_original": relato,
        "com_rag": resultado_com,
    }

    if comparar_sem_rag:
        saida["sem_rag"] = executar_modo(
            relato,
            "SEM_RAG",
            usar_rag=False,
            dados_normalizados=dados_norm,
        )

    return saida
