
import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

import config

_logger = logging.getLogger(__name__)


def _garantir_diretorio() -> None:
    """Cria o diretório de logs se não existir."""
    os.makedirs(config.LOGS_DIR, exist_ok=True)


def _caminho_log() -> str:
    return os.path.join(config.LOGS_DIR, "interactions.jsonl")


def registrar_interacao(
    relato_original: str,
    relato_normalizado: str,
    modo: str,
    classificacao_cor: str,
    ratio_citacoes: float,
    chunks_recuperados: int,
    response_completa: dict[str, Any],
) -> None:
    """
    Registra uma interação completa no arquivo JSONL de logs.

    Parâmetros
    ----------
    relato_original       : str   — texto bruto do usuário
    relato_normalizado    : str   — texto após normalização
    modo                  : str   — "COM_RAG" | "SEM_RAG"
    classificacao_cor     : str   — cor Manchester classificada
    ratio_citacoes        : float — proporção de citações verificadas
    chunks_recuperados    : int   — número de chunks usados
    response_completa     : dict  — JSON completo validado (sem credenciais)
    """
    _garantir_diretorio()

    # Remove campos potencialmente sensíveis antes de logar
    response_sanitizada = _sanitizar_response(response_completa)

    entrada = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "relato_original": relato_original,
        "relato_normalizado": relato_normalizado,
        "modo": modo,
        "classificacao_cor": classificacao_cor,
        "ratio_citacoes": ratio_citacoes,
        "chunks_recuperados": chunks_recuperados,
        "response_completa": response_sanitizada,
    }

    try:
        with open(_caminho_log(), "a", encoding="utf-8") as f:
            f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    except OSError as exc:
        _logger.error("Falha ao escrever no log de interações: %s", exc)


def _sanitizar_response(response: dict[str, Any]) -> dict[str, Any]:
    """Remove campos que não devem aparecer em logs (ex: tokens, chaves)."""
    campos_sensiveis = {"token", "key", "credential", "secret", "password"}
    if not isinstance(response, dict):
        return response
    return {
        k: v for k, v in response.items()
        if not any(s in k.lower() for s in campos_sensiveis)
    }


def ler_historico() -> list[dict[str, Any]]:
    """
    Lê todas as interações registradas no JSONL.

    Retorna lista de dicts, da mais recente para a mais antiga.
    Ignora linhas malformadas silenciosamente.
    """
    caminho = _caminho_log()
    if not os.path.exists(caminho):
        return []

    interacoes: list[dict[str, Any]] = []
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    interacoes.append(json.loads(linha))
                except json.JSONDecodeError as exc:
                    _logger.warning("Linha de log malformada ignorada: %s", exc)
    except OSError as exc:
        _logger.error("Falha ao ler arquivo de log: %s", exc)

    return list(reversed(interacoes))


def exportar_log_completo() -> str:
    """
    Retorna o conteúdo completo do arquivo JSONL como string para download.
    """
    caminho = _caminho_log()
    if not os.path.exists(caminho):
        return ""
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            return f.read()
    except OSError as exc:
        _logger.error("Falha ao exportar log: %s", exc)
        return ""
