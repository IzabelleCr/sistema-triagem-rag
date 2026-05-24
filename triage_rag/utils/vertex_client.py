

import logging

import vertexai
from google.oauth2 import service_account
from vertexai.generative_models import GenerativeModel

import config

logger = logging.getLogger(__name__)

_vertex_inicializado = False


def inicializar_vertexai() -> None:
    """Inicializa o SDK Vertex AI uma vez por processo."""
    global _vertex_inicializado
    if _vertex_inicializado:
        return

    erros = config.validar_configuracao()
    if erros:
        raise RuntimeError(" | ".join(erros))

    credenciais = service_account.Credentials.from_service_account_file(
        config.CREDENTIALS_PATH,
        scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )
    vertexai.init(
        project=config.GEMINI_PROJECT,
        location=config.GEMINI_LOCATION,
        credentials=credenciais,
    )
    _vertex_inicializado = True
    logger.debug(
        "Vertex AI inicializado (project=%s, location=%s)",
        config.GEMINI_PROJECT,
        config.GEMINI_LOCATION,
    )


def criar_modelo(system_instruction: str | None = None) -> GenerativeModel:
    """Retorna um GenerativeModel após garantir que o Vertex AI está pronto."""
    inicializar_vertexai()
    kwargs: dict = {"model_name": config.GEMINI_MODEL}
    if system_instruction:
        kwargs["system_instruction"] = system_instruction
    return GenerativeModel(**kwargs)


def testar_conexao() -> dict:
    """Teste leve de conectividade com o Gemini."""
    try:
        modelo = criar_modelo()
        modelo.generate_content(
            contents="Responda apenas 'ok'.",
            generation_config={"temperature": 0.0, "max_output_tokens": 5},
        )
        return {"ok": True, "mensagem": "Conexão com Gemini estabelecida com sucesso."}
    except Exception as exc:
        logger.error("Teste de conexão falhou: %s", exc)
        return {"ok": False, "mensagem": str(exc)}
