
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import config

_PROGRESS_PATH = os.path.join(config.VECTOR_STORE_DIR, "index_progress.json")


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def ler() -> dict[str, Any]:
    if not os.path.isfile(_PROGRESS_PATH):
        return {"running": False, "stage": "idle", "message": "", "current": 0, "total": 0}
    try:
        with open(_PROGRESS_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {"running": False, "stage": "idle", "message": "", "current": 0, "total": 0}


def gravar(
    *,
    running: bool,
    stage: str,
    message: str,
    current: int = 0,
    total: int = 0,
) -> None:
    os.makedirs(config.VECTOR_STORE_DIR, exist_ok=True)
    payload = {
        "running": running,
        "stage": stage,
        "message": message,
        "current": current,
        "total": total,
        "updated_at": _agora(),
    }
    with open(_PROGRESS_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def iniciar(total_pdfs: int) -> None:
    gravar(
        running=True,
        stage="extract",
        message=f"Extraindo texto de {total_pdfs} PDF(s)…",
        current=0,
        total=total_pdfs,
    )


def pdf_extraido(indice: int, total: int, nome: str, paginas: int) -> None:
    gravar(
        running=True,
        stage="extract",
        message=f"PDF {indice}/{total}: {nome} ({paginas} páginas)",
        current=indice,
        total=total,
    )


def iniciar_embeddings(total_chunks: int) -> None:
    gravar(
        running=True,
        stage="embed",
        message=f"Gerando embeddings ({total_chunks} trechos)…",
        current=0,
        total=total_chunks,
    )


def lote_embeddings(fim: int, total: int) -> None:
    gravar(
        running=True,
        stage="embed",
        message=f"Embeddings Azure: {fim}/{total} trechos",
        current=fim,
        total=total,
    )


def concluir(num_chunks: int, num_docs: int) -> None:
    gravar(
        running=False,
        stage="done",
        message=f"Concluído: {num_chunks} trechos de {num_docs} PDF(s).",
        current=num_chunks,
        total=num_chunks,
    )


def falhar(erro: str) -> None:
    gravar(running=False, stage="error", message=erro, current=0, total=0)
