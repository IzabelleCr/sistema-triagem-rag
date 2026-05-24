import json
import logging
from typing import Any

import config
from utils import vertex_client

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """Você é um assistente clínico especializado em triagem de emergência no Brasil.
Sua tarefa é analisar relatos de sintomas em linguagem coloquial brasileira e extrair informações clínicas estruturadas.

Responda EXCLUSIVAMENTE com um JSON válido, sem markdown, sem texto adicional.

FORMATO OBRIGATÓRIO:
{
  "texto_normalizado": "Relato reescrito em linguagem clínica formal e objetiva",
  "sintomas": ["lista", "de", "sintomas", "identificados"],
  "duracao": "duração formatada ou null se não mencionada",
  "intensidade": "LEVE | MODERADA | INTENSA | null",
  "localizacao": "localização da dor/sintoma ou null",
  "fatores_moduladores": {
    "melhora": ["fatores que melhoram"],
    "piora": ["fatores que pioram"]
  },
  "dados_demograficos": {
    "idade": numero_ou_null,
    "sexo": "masculino | feminino | null"
  },
  "sinais_de_alerta_identificados": ["sinais de alerta que você identificou no relato"]
}

REGRAS:
- Converta expressões coloquiais para termos clínicos (ex: "dor no peito apertando" → "dor torácica em aperto")
- Preserve TODOS os sintomas mencionados, mesmo que descritos de forma imprecisa
- Se um campo não puder ser determinado, use null
- sinais_de_alerta_identificados deve listar apenas sinais objetivamente presentes no relato"""


def _inicializar_modelo():
    """Retorna o modelo Gemini com system prompt de normalização."""
    return vertex_client.criar_modelo(system_instruction=_SYSTEM_PROMPT)


def normalizar(relato: str) -> dict[str, Any]:
    """
    Normaliza um relato de sintomas em linguagem coloquial para texto clínico estruturado.

    Usa o Gemini para compreender a linguagem natural e extrair campos semânticos,
    eliminando a fragilidade de abordagens baseadas em regex para PT-BR coloquial.

    Parâmetros
    ----------
    relato : str
        Texto bruto digitado pelo usuário na interface.

    Retorna
    -------
    dict com os campos:
        - texto_normalizado        : str
        - texto_original           : str
        - sintomas                 : list[str]
        - duracao                  : str | None
        - intensidade              : str | None
        - localizacao              : str | None
        - fatores_moduladores      : dict
        - dados_demograficos       : dict
        - sinais_de_alerta_identificados : list[str]
    """
    if not relato or not relato.strip():
        raise ValueError("O relato não pode ser vazio.")

    if not config.USE_LLM_NORMALIZER:
        dados = _fallback_normalizar(relato)
        dados["texto_original"] = relato
        return dados

    try:
        modelo = _inicializar_modelo()
        resposta = modelo.generate_content(
            contents=f"Analise o seguinte relato de sintomas:\n\n{relato.strip()}",
            generation_config={"temperature": 0.0, "response_mime_type": "application/json"},
        )

        texto_resposta = resposta.text.strip()

        # Limpa blocos markdown caso o modelo os inclua mesmo com mime_type json
        if texto_resposta.startswith("```"):
            texto_resposta = texto_resposta.split("```")[1]
            if texto_resposta.startswith("json"):
                texto_resposta = texto_resposta[4:]

        dados = json.loads(texto_resposta)

    except json.JSONDecodeError as exc:
        logger.error("Falha ao parsear JSON do normalizador: %s", exc)
        dados = _fallback_normalizar(relato)
    except Exception as exc:
        logger.error("Erro na chamada ao Gemini para normalização: %s", exc)
        dados = _fallback_normalizar(relato)

    dados["texto_original"] = relato
    return dados


def _fallback_normalizar(relato: str) -> dict[str, Any]:
    """
    Retorna estrutura mínima quando a chamada ao Gemini falha.
    Preserva o relato original para que o pipeline continue funcionando.
    """
    logger.warning("Usando fallback de normalização — texto original será usado como normalizado.")
    return {
        "texto_normalizado": relato.strip(),
        "sintomas": [],
        "duracao": None,
        "intensidade": None,
        "localizacao": None,
        "fatores_moduladores": {"melhora": [], "piora": []},
        "dados_demograficos": {"idade": None, "sexo": None},
        "sinais_de_alerta_identificados": [],
    }
