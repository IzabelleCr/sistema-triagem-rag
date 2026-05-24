from __future__ import annotations

import json
import os
import sys
import threading
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import config
from api.schemas import (
    CasoAmostra,
    HealthResponse,
    IndexRebuildResponse,
    IndexStatusResponse,
    TriagemRequest,
)
from modules import pipeline, retriever
from utils import index_progress, logger

_reindex_lock = threading.Lock()
_reindex_running = False

app = FastAPI(
    title="Triagem UPA API",
    description="Apoio à classificação Manchester (RAG + Gemini)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_CASOS_PATH = Path(config.CASOS_DIR) / "casos_amostra.json"
_MANCHESTER_COLORS = config.MANCHESTER_COLORS


def _carregar_casos() -> list[dict[str, Any]]:
    if not _CASOS_PATH.is_file():
        return []
    with open(_CASOS_PATH, encoding="utf-8") as f:
        return json.load(f)


def _serializar_bloco(bloco: dict[str, Any]) -> dict[str, Any]:
    validado = bloco["validado"]
    return {
        "modo": bloco["modo"],
        "dados_normalizados": bloco["dados_normalizados"],
        "chunks": bloco["chunks"],
        "ratio_citacoes_verificadas": validado["ratio_citacoes_verificadas"],
        "alertas_inconsistencia": validado["alertas_inconsistencia"],
        "passou_validacao": validado["passou_validacao"],
        "resposta": validado["response_validada"],
    }


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    erros = config.validar_configuracao()
    return HealthResponse(ok=len(erros) == 0, erros_config=erros)


@app.get("/api/config/tema")
def tema() -> dict[str, Any]:
    return {
        "manchester_colors": _MANCHESTER_COLORS,
        "primary": config.PRIMARY,
        "primary_dark": config.PRIMARY_DARK,
    }


@app.get("/api/casos", response_model=list[CasoAmostra])
def listar_casos() -> list[CasoAmostra]:
    return [CasoAmostra(**c) for c in _carregar_casos()]


@app.get("/api/index/status", response_model=IndexStatusResponse)
def status_indice() -> IndexStatusResponse:
    pdfs = list(Path(config.DOCS_DIR).glob("*.pdf"))
    status = retriever.status_indice()
    precisa = config.USE_RAG and retriever.precisa_reindexar()
    mensagem = None
    if not config.USE_RAG:
        mensagem = "RAG desativado (USE_RAG=false)."
    elif not pdfs:
        mensagem = "Nenhum PDF em docs/. Adicione os protocolos para usar o RAG."
    elif precisa:
        mensagem = (
            "A base de protocolos está desatualizada. "
            "Atualize antes de analisar — pode levar 15–40 min."
        )
    elif status.get("existe"):
        mensagem = (
            f"Base carregada: {status.get('num_chunks', '—')} trechos · "
            f"{status.get('num_docs', '—')} PDF(s)."
        )
    return IndexStatusResponse(
        use_rag=config.USE_RAG,
        precisa_reindexar=precisa,
        num_pdfs=len(pdfs),
        status=status,
        mensagem=mensagem,
    )


def _executar_reindex_em_background() -> None:
    global _reindex_running
    try:
        retriever.build_index(force=True)
    except Exception as exc:
        logger.error("Falha na indexação: %s", exc)
        index_progress.falhar(str(exc))
    finally:
        with _reindex_lock:
            _reindex_running = False


@app.get("/api/index/progress")
def progresso_indice() -> dict[str, Any]:
    prog = index_progress.ler()
    with _reindex_lock:
        prog["job_running"] = _reindex_running
    return prog


@app.post("/api/index/rebuild", response_model=IndexRebuildResponse)
def reindexar() -> IndexRebuildResponse:
    global _reindex_running
    if not config.USE_RAG:
        raise HTTPException(status_code=400, detail="RAG desativado na configuração.")

    with _reindex_lock:
        if _reindex_running or index_progress.ler().get("running"):
            raise HTTPException(status_code=409, detail="Indexação já em andamento.")
        _reindex_running = True

    thread = threading.Thread(target=_executar_reindex_em_background, daemon=True)
    thread.start()
    return IndexRebuildResponse(
        ok=True,
        info={"started": True, "message": "Indexação iniciada em segundo plano."},
    )


@app.post("/api/triagem")
def triagem(body: TriagemRequest) -> dict[str, Any]:
    relato = body.relato.strip()
    usar_rag = config.USE_RAG and (body.usar_rag if body.usar_rag is not None else True)

    if usar_rag and retriever.precisa_reindexar():
        raise HTTPException(
            status_code=409,
            detail="Atualize a base de protocolos antes de analisar.",
        )

    try:
        resultado = pipeline.executar_triagem(
            relato,
            comparar_sem_rag=body.comparar_sem_rag,
            usar_rag=usar_rag,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    bloco_com = resultado["com_rag"]
    validado_com = bloco_com["validado"]
    resp_com = validado_com["response_validada"]
    texto_norm = bloco_com["dados_normalizados"]["texto_normalizado"]

    logger.registrar_interacao(
        relato_original=relato,
        relato_normalizado=texto_norm,
        modo="COM_RAG" if usar_rag else "SEM_RAG",
        classificacao_cor=resp_com.get("classificacao_manchester", {}).get("cor", ""),
        ratio_citacoes=validado_com["ratio_citacoes_verificadas"],
        chunks_recuperados=len(bloco_com["chunks"]),
        response_completa=resp_com,
    )

    saida: dict[str, Any] = {
        "relato_original": relato,
        "com_rag": _serializar_bloco(bloco_com),
    }

    if body.comparar_sem_rag and "sem_rag" in resultado:
        bloco_sem = resultado["sem_rag"]
        validado_sem = bloco_sem["validado"]
        resp_sem = validado_sem["response_validada"]
        logger.registrar_interacao(
            relato_original=relato,
            relato_normalizado=bloco_sem["dados_normalizados"]["texto_normalizado"],
            modo="SEM_RAG",
            classificacao_cor=resp_sem.get("classificacao_manchester", {}).get("cor", ""),
            ratio_citacoes=validado_sem["ratio_citacoes_verificadas"],
            chunks_recuperados=0,
            response_completa=resp_sem,
        )
        saida["sem_rag"] = _serializar_bloco(bloco_sem)

    return saida
