import json
import logging
from datetime import datetime, timezone
from typing import Any

import config
from utils import vertex_client
from utils.citations import garantir_citacoes_dos_chunks
from utils.triage_language import aplicar_escopo_triagem

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """Você é um sistema de apoio à TRIAGEM de risco em Unidades de Pronto Atendimento (UPA) no Brasil,
seguindo o Protocolo de Manchester.

Sua função é classificar o risco do paciente na triagem — NÃO é consulta médica, NÃO é diagnóstico, NÃO é plano terapêutico.

PAPEL: enfermeiro(a) de triagem na UPA (Protocolo de Manchester). Você NÃO fecha diagnóstico; pode registrar suspeita clínica cautelosa.

REGRAS OBRIGATÓRIAS (valem para COM_RAG e SEM_RAG):
- Contexto exclusivo: UPA brasileira (acolhimento, classificação de risco, priorização na fila, reavaliação pela enfermagem/médico da UPA).
- encaminhamento.destino: destino compatível com UPA (ex.: "consultório médico na UPA", "observação na UPA", "acolhimento prioritário na UPA").
  Não use "sala de emergência hospitalar", "UTI" ou "internação" salvo discriminador VERMELHO com instabilidade grave explícita no relato.
- encaminhamento.urgencia: IMEDIATA | BREVE | ELETIVA conforme Manchester na UPA.
- acoes_imediatas: apenas ações de TRIAGEM na UPA (priorizar atendimento, sinais vitais, acolhimento, reavaliação). Sem prescrições, sem solicitar exames.
- NÃO solicite exames laboratoriais ou de imagem — isso é responsabilidade do médico após a consulta, não da triagem.
- Classificação de cor estritamente Manchester: VERMELHO, LARANJA, AMARELO, VERDE ou AZUL.
- discriminador_principal: nome curto no estilo Manchester (queixa/sinal do fluxograma), sem afirmar doença como certeza.
- justificativa: 2 a 4 frases com COR, sinais e discriminadores. PERMITIDO suspeita cautelosa ("suspeita de...", "possível...", "a confirmar na consulta médica"). PROIBIDO diagnóstico fechado ("é pielonefrite", "diagnóstico de", "confirmado", "compatível com" sem ressalva).
- sinais_de_alerta: sinais/queixas do relato; pode incluir "suspeita de X a investigar" se couber, sem afirmar certeza.
- PROIBIDO prescrever medicamentos, solicitar exames ou definir tratamento.
- Sempre inclua os 3 disclaimers de segurança no JSON.
- Responda APENAS com JSON válido, sem markdown.

QUANDO HOUVER TRECHOS DE PROTOCOLO NO PROMPT:
- Fundamente a classificação nos trechos fornecidos e nos discriminadores Manchester citados neles.
- Use a cor indicada pelos trechos quando houver correspondência clara (ex.: "gestante com dor abdominal" = AMARELO).
- Não eleve a cor apenas por suspeita clínica ou raciocínio diagnóstico; só use cor mais urgente se o relato trouxer discriminador explícito de maior risco.
- OBRIGATÓRIO: preencha citacoes_utilizadas com pelo menos uma entrada para CADA trecho numerado [TRECHO N].
- Cada citação deve ter: afirmacao (como o trecho sustenta cor/discriminador), fonte (nome exato do PDF), pagina, trecho_recuperado (cópia fiel de 1 a 3 frases do trecho).
- score_similaridade deve refletir o Score do trecho correspondente.
- Nunca retorne citacoes_utilizadas vazia [] quando existirem trechos de protocolo no prompt.

QUANDO NÃO HOUVER TRECHOS DE PROTOCOLO:
- Classifique apenas com base no relato e no Protocolo de Manchester (conhecimento geral de triagem).
- Mesmas regras de suspeita cautelosa (sem diagnóstico fechado) e sem prescrição.
- citacoes_utilizadas DEVE ser lista vazia [].
- Não invente PDF, página ou trecho. nivel_confianca no máximo "MEDIO".

FORMATO JSON:
{
  "classificacao_manchester": {
    "cor": "VERMELHO | LARANJA | AMARELO | VERDE | AZUL",
    "prioridade": 1,
    "discriminador_principal": "string",
    "justificativa": "string",
    "nivel_confianca": "ALTO | MEDIO | BAIXO"
  },
  "sinais_de_alerta": [{"sinal": "string", "gravidade": "CRITICO | MODERADO | LEVE"}],
  "acoes_imediatas": ["string"],
  "encaminhamento": {"destino": "string", "urgencia": "IMEDIATA | BREVE | ELETIVA"},
  "citacoes_utilizadas": [
    {"afirmacao": "string", "fonte": "arquivo.pdf", "pagina": 0, "trecho_recuperado": "string",
     "score_similaridade": 0.0, "fonte_nao_encontrada": false}
  ],
  "disclaimers": [
    "Este sistema é ferramenta de apoio e NÃO substitui avaliação profissional.",
    "A classificação é preliminar e deve ser validada por profissional habilitado.",
    "A ausência de sinais vitais e exame físico constitui limitação inerente do sistema."
  ],
  "metadados": {"modo": "COM_RAG | SEM_RAG", "chunks_recuperados": 0, "timestamp": "ISO8601"}
}"""

_RESPOSTA_ERRO: dict[str, Any] = {
    "erro": True,
    "mensagem": "Falha ao gerar classificação. Tente novamente.",
    "classificacao_manchester": {
        "cor": "INDEFINIDO",
        "prioridade": -1,
        "discriminador_principal": "Erro no processamento",
        "justificativa": "Não foi possível gerar a classificação.",
        "nivel_confianca": "BAIXO",
    },
    "sinais_de_alerta": [],
    "acoes_imediatas": ["Encaminhar para avaliação presencial na UPA."],
    "encaminhamento": {
        "destino": "Avaliação presencial na UPA",
        "urgencia": "IMEDIATA",
    },
    "citacoes_utilizadas": [],
    "disclaimers": [
        "Este sistema é ferramenta de apoio e NÃO substitui avaliação profissional.",
        "A classificação é preliminar e deve ser validada por profissional habilitado.",
        "A ausência de sinais vitais e exame físico constitui limitação inerente do sistema.",
    ],
    "metadados": {"modo": "ERRO", "chunks_recuperados": 0, "timestamp": ""},
}


def _montar_prompt_usuario(
    relato_normalizado: str,
    chunks: list[dict[str, Any]],
    modo: str,
) -> str:
    """Monta o prompt do usuário — idêntico exceto pela seção de trechos."""
    partes = [f"RELATO NORMALIZADO:\n{relato_normalizado}\n"]

    if chunks:
        linhas = []
        for i, chunk in enumerate(chunks, start=1):
            linhas.append(
                f"[TRECHO {i}] Fonte: {chunk['source']} | Página: {chunk['page']} | "
                f"Score: {chunk['score']:.2f}\n{chunk['text']}"
            )
        n = len(chunks)
        partes.append(
            f"\n--- TRECHOS DOS PROTOCOLOS (base obrigatória: inclua {n} citação(ões) em citacoes_utilizadas) ---\n\n"
            + "\n\n".join(linhas)
        )
        partes.append(
            f"\nLembrete: citacoes_utilizadas deve ter no mínimo {n} item(ns), "
            f"um por trecho [TRECHO 1] a [TRECHO {n}], com trecho_recuperado copiado do texto acima.\n"
        )
    else:
        partes.append(
            "\nNenhum trecho de protocolo foi fornecido para esta análise.\n"
            "Retorne citacoes_utilizadas como lista vazia [].\n"
        )

    partes.append(
        f"\nModo: {modo}\n"
        f"Chunks recuperados: {len(chunks)}\n"
        f"Timestamp: {datetime.now(timezone.utc).isoformat()}\n\n"
        "Produza a classificação Manchester em JSON conforme o formato do system prompt."
    )
    return "".join(partes)


def _ajustar_resposta_triagem(resultado: dict[str, Any]) -> dict[str, Any]:
    """Garante que a saída reflita apenas triagem (sem exames nem diagnóstico)."""
    enc = resultado.get("encaminhamento")
    if isinstance(enc, dict):
        enc.pop("exames_sugeridos", None)
    acoes = resultado.get("acoes_imediatas", [])
    resultado["acoes_imediatas"] = [
        a for a in acoes
        if a and not any(
            x in a.lower()
            for x in ("exame", "hemograma", "laborat", "raio", "tomograf", "ultrassom", "ecg")
        )
    ]
    return aplicar_escopo_triagem(resultado)


def _sanitizar_sem_rag(resultado: dict[str, Any]) -> dict[str, Any]:
    """Remove citações inventadas no modo SEM RAG."""
    resultado["citacoes_utilizadas"] = []
    for sinal in resultado.get("sinais_de_alerta", []):
        if isinstance(sinal, dict) and "citacao" in sinal:
            del sinal["citacao"]
    classificacao = resultado.get("classificacao_manchester", {})
    if classificacao.get("nivel_confianca") == "ALTO":
        classificacao["nivel_confianca"] = "MEDIO"
    return _ajustar_resposta_triagem(resultado)


def _chamar_gemini(prompt: str) -> dict[str, Any]:
    try:
        modelo = vertex_client.criar_modelo(system_instruction=_SYSTEM_PROMPT)
        resposta = modelo.generate_content(
            contents=prompt,
            generation_config={
                "temperature": config.GEMINI_TEMPERATURE,
                "response_mime_type": "application/json",
            },
        )
        texto = resposta.text.strip()
        if texto.startswith("```"):
            partes = texto.split("```")
            texto = partes[1] if len(partes) > 1 else texto
            if texto.startswith("json"):
                texto = texto[4:].strip()
        return json.loads(texto)
    except json.JSONDecodeError as exc:
        logger.error("Falha ao parsear JSON do Gemini: %s", exc)
        return dict(_RESPOSTA_ERRO)
    except Exception as exc:
        logger.error("Erro na chamada ao Gemini: %s", exc)
        return dict(_RESPOSTA_ERRO)


def gerar_com_rag(relato_normalizado: str, chunks: list[dict[str, Any]]) -> dict[str, Any]:
    try:
        vertex_client.inicializar_vertexai()
    except Exception as exc:
        erro = dict(_RESPOSTA_ERRO)
        erro["mensagem"] = f"Falha de autenticação Vertex AI: {exc}"
        return erro

    prompt = _montar_prompt_usuario(relato_normalizado, chunks, "COM_RAG")
    resultado = _chamar_gemini(prompt)
    resultado = garantir_citacoes_dos_chunks(resultado, chunks)
    resultado.setdefault("metadados", {})
    resultado["metadados"]["modo"] = "COM_RAG"
    resultado["metadados"]["chunks_recuperados"] = len(chunks)
    resultado["metadados"].setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    return _ajustar_resposta_triagem(resultado)


def gerar_sem_rag(relato_normalizado: str) -> dict[str, Any]:
    try:
        vertex_client.inicializar_vertexai()
    except Exception as exc:
        erro = dict(_RESPOSTA_ERRO)
        erro["mensagem"] = f"Falha de autenticação Vertex AI: {exc}"
        return erro

    prompt = _montar_prompt_usuario(relato_normalizado, [], "SEM_RAG")
    resultado = _chamar_gemini(prompt)
    resultado = _sanitizar_sem_rag(resultado)
    resultado.setdefault("metadados", {})
    resultado["metadados"]["modo"] = "SEM_RAG"
    resultado["metadados"]["chunks_recuperados"] = 0
    resultado["metadados"].setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    return resultado


def testar_conexao() -> dict[str, Any]:
    return vertex_client.testar_conexao()
