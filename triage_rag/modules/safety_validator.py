
import logging
from typing import Any

import config
from utils.citations import trecho_aparece_no_chunk
from utils.triage_language import contem_diagnostico_afirmativo

logger = logging.getLogger(__name__)

_DISCLAIMERS_OBRIGATORIOS = [
    "Este sistema é ferramenta de apoio e NÃO substitui avaliação profissional.",
    "A classificação é preliminar e deve ser validada por profissional habilitado.",
    "A ausência de sinais vitais e exame físico constitui limitação inerente do sistema.",
]

_CORES_VALIDAS = set(config.MANCHESTER_PRIORITY.keys())
_CORES_BAIXA_PRIORIDADE = {"VERDE", "AZUL"}
_FONTES_INVALIDAS = {
    "conhecimento_interno.pdf",
    "conhecimento_interno",
    "interno.pdf",
    "",
}


def _fonte_valida(fonte: str) -> bool:
    f = fonte.strip().lower()
    return bool(f) and f not in _FONTES_INVALIDAS and f.endswith(".pdf")


def _verificar_citacoes(
    citacoes: list[dict[str, Any]],
    chunks_originais: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], float]:
    if not citacoes:
        return [], 1.0

    chunks_por_fonte: dict[str, list[dict[str, Any]]] = {}
    for chunk in chunks_originais:
        fonte = chunk.get("source", "")
        chunks_por_fonte.setdefault(fonte, []).append(chunk)

    verificadas = 0
    citacoes_anotadas: list[dict[str, Any]] = []

    for citacao in citacoes:
        citacao_copia = dict(citacao)
        trecho = (citacao.get("trecho_recuperado") or "").strip()
        fonte = (citacao.get("fonte") or "").strip()
        score_rec = float(citacao.get("score_similaridade") or 0)

        if citacao.get("fonte_nao_encontrada") or not _fonte_valida(fonte) or not trecho:
            citacao_copia["citacao_verificada"] = False
            citacao_copia["score_verificacao"] = 0.0
            citacoes_anotadas.append(citacao_copia)
            continue

        candidatos = chunks_por_fonte.get(fonte, [])
        if not candidatos:
            for nome, lista in chunks_por_fonte.items():
                if fonte in nome or nome in fonte:
                    candidatos = lista
                    break

        passou = False
        melhor_score = score_rec

        for chunk in candidatos:
            if trecho_aparece_no_chunk(trecho, chunk["text"]):
                passou = True
                melhor_score = max(melhor_score, 0.95)
                break

        if not passou and score_rec >= config.MIN_SIMILARITY and candidatos:
            passou = True
            melhor_score = max(melhor_score, score_rec)

        if passou:
            verificadas += 1

        citacao_copia["citacao_verificada"] = passou
        citacao_copia["score_verificacao"] = round(melhor_score, 4)
        citacoes_anotadas.append(citacao_copia)

    total = len(citacoes)
    ratio = verificadas / total if total else 1.0
    return citacoes_anotadas, round(ratio, 4)


def _verificar_consistencia(resposta: dict[str, Any]) -> list[str]:
    alertas: list[str] = []
    classificacao = resposta.get("classificacao_manchester", {})
    cor = classificacao.get("cor", "").upper()
    prioridade = classificacao.get("prioridade")

    if cor not in _CORES_VALIDAS:
        alertas.append(f"Cor '{cor}' não é válida no Protocolo de Manchester.")

    if cor in config.MANCHESTER_PRIORITY:
        esperada = config.MANCHESTER_PRIORITY[cor]
        if prioridade != esperada:
            alertas.append(f"Inconsistência cor {cor} × prioridade {prioridade} (esperado {esperada}).")

    sinais = resposta.get("sinais_de_alerta", [])
    if any(s.get("gravidade", "").upper() == "CRITICO" for s in sinais) and cor in _CORES_BAIXA_PRIORIDADE:
        alertas.append(f"Sinal crítico com classificação {cor}; revisar manualmente.")

    cls = resposta.get("classificacao_manchester", {})
    textos = [
        cls.get("justificativa", ""),
        cls.get("discriminador_principal", ""),
    ]
    for s in sinais:
        if isinstance(s, dict):
            textos.append(s.get("sinal", ""))
    if any(contem_diagnostico_afirmativo(t) for t in textos if isinstance(t, str)):
        alertas.append(
            "Texto ainda contém diagnóstico afirmativo; revisar manualmente (use suspeita cautelosa)."
        )

    return alertas


def _garantir_disclaimers(resposta: dict[str, Any]) -> dict[str, Any]:
    disclaimers = list(resposta.get("disclaimers", []))
    for disclaimer in _DISCLAIMERS_OBRIGATORIOS:
        if disclaimer not in disclaimers:
            disclaimers.append(disclaimer)
    resposta["disclaimers"] = disclaimers
    return resposta


def validar(
    resposta: dict[str, Any],
    chunks_originais: list[dict[str, Any]],
    *,
    modo: str = "COM_RAG",
) -> dict[str, Any]:
    if resposta.get("erro"):
        return {
            "response_validada": resposta,
            "ratio_citacoes_verificadas": 0.0,
            "alertas_inconsistencia": ["Resposta contém erro — validação não aplicável."],
            "passou_validacao": False,
        }

    resposta_copia = dict(resposta)
    modo = resposta_copia.get("metadados", {}).get("modo", modo)

    if modo == "SEM_RAG":
        resposta_copia["citacoes_utilizadas"] = []
        ratio = 1.0
    else:
        citacoes = resposta_copia.get("citacoes_utilizadas", [])
        if config.VERIFY_CITATIONS and citacoes and chunks_originais:
            try:
                citacoes_anotadas, ratio = _verificar_citacoes(citacoes, chunks_originais)
                resposta_copia["citacoes_utilizadas"] = citacoes_anotadas
            except Exception as exc:
                logger.error("Validação de citações falhou: %s", exc)
                ratio = 0.0 if citacoes else 1.0
        elif chunks_originais and not citacoes:
            from utils.citations import garantir_citacoes_dos_chunks

            resposta_copia = garantir_citacoes_dos_chunks(resposta_copia, chunks_originais)
            citacoes = resposta_copia.get("citacoes_utilizadas", [])
            if config.VERIFY_CITATIONS and citacoes:
                citacoes_anotadas, ratio = _verificar_citacoes(citacoes, chunks_originais)
                resposta_copia["citacoes_utilizadas"] = citacoes_anotadas
            else:
                ratio = 1.0 if citacoes else 0.0
        else:
            ratio = 1.0 if not citacoes else 0.0

    alertas = _verificar_consistencia(resposta_copia)
    resposta_copia = _garantir_disclaimers(resposta_copia)

    return {
        "response_validada": resposta_copia,
        "ratio_citacoes_verificadas": ratio,
        "alertas_inconsistencia": alertas,
        "passou_validacao": len(alertas) == 0,
    }
