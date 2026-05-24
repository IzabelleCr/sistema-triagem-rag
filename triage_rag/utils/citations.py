

from __future__ import annotations

import re
import unicodedata
from typing import Any


def _normalizar_texto(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def trecho_aparece_no_chunk(trecho: str, texto_chunk: str) -> bool:
    """Verifica se o trecho citado aparece (total ou parcialmente) no chunk original."""
    a = _normalizar_texto(trecho)
    b = _normalizar_texto(texto_chunk)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    palavras = [p for p in a.split() if len(p) > 3]
    if not palavras:
        return a in b
    presentes = sum(1 for p in palavras if p in b)
    return presentes / len(palavras) >= 0.4


def trecho_para_citacao(texto: str, max_chars: int = 320) -> str:
    t = re.sub(r"\s+", " ", (texto or "").strip())
    if len(t) <= max_chars:
        return t
    cortado = t[:max_chars]
    ultimo_ponto = cortado.rfind(". ")
    if ultimo_ponto > max_chars // 2:
        return cortado[: ultimo_ponto + 1].strip()
    return cortado.rstrip() + "…"


def _citacao_valida(citacao: dict[str, Any]) -> bool:
    return bool((citacao.get("trecho_recuperado") or "").strip()) and bool(
        (citacao.get("fonte") or "").strip()
    )


def _citacao_cobre_chunk(citacao: dict[str, Any], chunk: dict[str, Any]) -> bool:
    fonte_c = (citacao.get("fonte") or "").strip()
    fonte_ch = (chunk.get("source") or "").strip()
    if fonte_c and fonte_ch and fonte_c != fonte_ch:
        if fonte_c not in fonte_ch and fonte_ch not in fonte_c:
            return False
    trecho = citacao.get("trecho_recuperado") or ""
    return trecho_aparece_no_chunk(trecho, chunk.get("text") or "")


def garantir_citacoes_dos_chunks(
    resultado: dict[str, Any],
    chunks: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Garante ao menos uma citação verificável por trecho recuperado quando há RAG.
    Complementa se o modelo omitir ou preencher citacoes_utilizadas de forma incompleta.
    """
    if not chunks or resultado.get("erro"):
        return resultado

    citacoes = list(resultado.get("citacoes_utilizadas") or [])
    validas = [c for c in citacoes if _citacao_valida(c)]
    chunks_sem_cobertura = [ch for ch in chunks if not any(_citacao_cobre_chunk(c, ch) for c in validas)]

    if not chunks_sem_cobertura:
        resultado["citacoes_utilizadas"] = validas if validas else citacoes
        return resultado

    cls = resultado.get("classificacao_manchester") or {}
    disc = (cls.get("discriminador_principal") or "Classificação Manchester").strip()
    just = (cls.get("justificativa") or "").strip()
    cor = (cls.get("cor") or "").strip()

    novas = list(validas)
    complementadas = False

    for i, chunk in enumerate(chunks_sem_cobertura):
        if i == 0 and not validas:
            afirmacao = f"Discriminador Manchester: {disc}"
        elif just:
            afirmacao = just if len(just) <= 220 else just[:217] + "…"
        else:
            afirmacao = f"Fundamentação no protocolo para classificação {cor or 'de risco'}"

        novas.append({
            "afirmacao": afirmacao,
            "fonte": chunk.get("source", ""),
            "pagina": chunk.get("page", 0),
            "trecho_recuperado": trecho_para_citacao(chunk.get("text") or ""),
            "score_similaridade": float(chunk.get("score") or 0),
            "fonte_nao_encontrada": False,
            "citacao_sintetizada": True,
        })
        complementadas = True

    resultado["citacoes_utilizadas"] = novas
    if complementadas:
        meta = resultado.setdefault("metadados", {})
        meta["citacoes_complementadas"] = True
    return resultado
