
import json
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DOCS_DIR = os.path.join(BASE_DIR, "docs")
VECTOR_STORE_DIR = os.path.join(BASE_DIR, "vector_store")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
DATA_DIR = os.path.join(BASE_DIR, "data")
CASOS_DIR = os.path.join(DATA_DIR, "casos")


def _env_bool(name: str, default: bool = False) -> bool:
    valor = os.getenv(name, str(default)).strip().lower()
    return valor in ("1", "true", "yes", "sim", "on")


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return float(raw)


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return int(raw)


def _resolver_credentials_path() -> str:
    """Primeiro caminho existente entre env e nomes alternativos na pasta credentials/."""
    candidatos = [
        os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip(),
        os.path.join(BASE_DIR, "credentials", "gemini_credentials.json"),
        os.path.join(BASE_DIR, "credentials", "credenciais_gemini.json"),
    ]
    for caminho in candidatos:
        if caminho and os.path.isfile(caminho):
            return os.path.abspath(caminho)
    return os.path.abspath(candidatos[1])


def _resolver_gemini_project(credentials_path: str) -> str:
    projeto = (
        os.getenv("GEMINI_PROJECT", "").strip()
        or os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
    )
    if projeto:
        return projeto
    if os.path.isfile(credentials_path):
        try:
            with open(credentials_path, encoding="utf-8") as f:
                dados = json.load(f)
            return dados.get("project_id", "").strip()
        except (OSError, json.JSONDecodeError):
            pass
    return ""


CREDENTIALS_PATH = _resolver_credentials_path()
GEMINI_PROJECT = _resolver_gemini_project(CREDENTIALS_PATH)
GEMINI_LOCATION = os.getenv("GEMINI_LOCATION", "us-central1")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_TEMPERATURE = _env_float("GEMINI_TEMPERATURE", 0.0)

USE_RAG = _env_bool("USE_RAG", True)
VERIFY_CITATIONS = _env_bool("VERIFY_CITATIONS", USE_RAG)
# False = pula chamada extra ao Gemini; usa normalização leve local (mais rápido)
USE_LLM_NORMALIZER = _env_bool("USE_LLM_NORMALIZER", False)
# False = verifica citações só por texto (sem chamadas extras à Azure)
VERIFY_CITATIONS_EMBEDDINGS = _env_bool("VERIFY_CITATIONS_EMBEDDINGS", False)

# Embeddings — Azure OpenAI (metodologia do TCC)
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "azure").strip().lower()
AZURE_DEPLOYMENT_EMBEDDING = os.getenv(
    "AZURE_DEPLOYMENT_EMBEDDING", "text-embedding-3-large"
)
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "").strip()
AZURE_OPENAI_KEY = (
    os.getenv("AZURE_OPENAI_KEY") or os.getenv("AZURE_OPENAI_API_KEY", "")
).strip()
AZURE_OPENAI_API_VERSION = os.getenv(
    "AZURE_OPENAI_API_VERSION", "2025-01-01-preview"
).strip()
EMBEDDING_DIMENSION = _env_int("EMBEDDING_DIMENSION", 3072)

TOP_K = _env_int("TOP_K", 3)
MIN_SIMILARITY = _env_float("SIMILARITY_THRESHOLD", _env_float("MIN_SIMILARITY", 0.40))
CITATION_VERIFICATION_THRESHOLD = _env_float("CITATION_VERIFICATION_THRESHOLD", 0.50)

CHUNK_SIZE = _env_int("CHUNK_SIZE", 1000)
CHUNK_OVERLAP = _env_int("CHUNK_OVERLAP", 200)

MANCHESTER_PRIORITY: dict[str, int] = {
    "VERMELHO": 1,
    "LARANJA": 2,
    "AMARELO": 3,
    "VERDE": 4,
    "AZUL": 5,
}

MANCHESTER_COLORS: dict[str, str] = {
    "VERMELHO": "#D32F2F",
    "LARANJA": "#F57C00",
    "AMARELO": "#F9A825",
    "VERDE": "#388E3C",
    "AZUL": "#1565C0",
}

PRIMARY = "#1E5A96"
PRIMARY_DARK = "#154A7A"
BACKGROUND = "#F0F4F8"
SIDEBAR_BG = "#FFFFFF"
CARD_BG = "#FFFFFF"
TEXT_MAIN = "#1E293B"
TEXT_MUTED = "#64748B"
BORDER = "#E2E8F0"
ACCENT = "#0E7490"


def validar_configuracao() -> list[str]:
    """Retorna lista de problemas de configuração (vazia = OK)."""
    erros: list[str] = []
    if not GEMINI_PROJECT:
        erros.append("GEMINI_PROJECT não definido (adicione ao .env ou use JSON com project_id).")
    if not os.path.isfile(CREDENTIALS_PATH):
        erros.append(
            f"Credenciais GCP não encontradas em '{CREDENTIALS_PATH}'. "
            "Coloque o JSON da service account em credentials/."
        )
    if USE_RAG and EMBEDDING_PROVIDER == "azure":
        if not AZURE_OPENAI_KEY:
            erros.append("AZURE_OPENAI_API_KEY não definida (necessária para embeddings RAG).")
        if not AZURE_OPENAI_ENDPOINT:
            erros.append("AZURE_OPENAI_ENDPOINT não definido (necessário para embeddings RAG).")
        if not AZURE_DEPLOYMENT_EMBEDDING:
            erros.append("AZURE_DEPLOYMENT_EMBEDDING não definido.")
    return erros
