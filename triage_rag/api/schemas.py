from typing import Any

from pydantic import BaseModel, Field


class TriagemRequest(BaseModel):
    relato: str = Field(..., min_length=10)
    comparar_sem_rag: bool = False
    usar_rag: bool | None = None


class CasoAmostra(BaseModel):
    id: str
    titulo: str
    categoria: str = ""
    cor_esperada: str
    relato: str


class IndexStatusResponse(BaseModel):
    use_rag: bool
    precisa_reindexar: bool
    num_pdfs: int
    status: dict[str, Any]
    mensagem: str | None = None


class IndexRebuildResponse(BaseModel):
    ok: bool
    info: dict[str, Any] | None = None
    erro: str | None = None


class HealthResponse(BaseModel):
    ok: bool
    erros_config: list[str]
