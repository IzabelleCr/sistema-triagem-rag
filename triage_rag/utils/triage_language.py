

from __future__ import annotations

import re
from typing import Any

# Exames e prescrição (fora do escopo da triagem)
_PADRAO_CONDUTA_MEDICA = re.compile(
    r"\b("
    r"prescrev|antibi[oó]tic|dipirona|paracetamol|medicament|"
    r"hemograma|urina tipo|urocultura|tomograf|raio[\s-]?x|ultrassom|ecg\b"
    r")\b",
    re.IGNORECASE,
)

# Diagnóstico afirmativo (não permitido)
_PADRAO_DIAGNOSTICO_AFIRMATIVO = re.compile(
    r"(?:"
    r"diagn[oó]stico\s+de|diagnosticad[oa]\s+com|confirmad[oa]|"
    r"trata-se\s+de|é\s+(?:um[a]?\s+)?|paciente\s+com\s+"
    r")",
    re.IGNORECASE,
)

_PADRAO_AFIRMACAO_CLINICA = re.compile(
    r"\b(?:compat[ií]vel\s+com|quadro\s+de|caso\s+de)\b",
    re.IGNORECASE,
)

# Termos de doença (só problemáticos se usados como certeza, sem ressalva de suspeita)
_TERMOS_DOENCA = re.compile(
    r"\b("
    r"pielonefrite|apendicite|meningite|sepse|s[eé]psis|"
    r"infarto|pneumonia|gesta[cç][aã]o\s+ect[oó]pica|"
    r"infec[cç][aã]o\s+do\s+trato\s+urin[aá]rio|itu\b|urosepsis"
    r")\b",
    re.IGNORECASE,
)

# Ressalvas que tornam menção a doença aceitável na triagem
_RESSALVA_SUSPEITA = re.compile(
    r"\b("
    r"suspeita(?:\s+cl[ií]nica)?(?:\s+de)?|poss[ií]vel|pode\s+ser|"
    r"a\s+confirmar|a\s+investigar|a\s+esclarecer|hip[oó]tese|"
    r"preocupa[cç][aã]o\s+com|levanta\s+suspeita"
    r")\b",
    re.IGNORECASE,
)

_SUBSTITUICOES_DEFINITIVAS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"compat[ií]vel\s+com\s+([^.,;]+)", re.I),
        r"suspeita clínica de \1 (a confirmar na consulta médica)",
    ),
    (
        re.compile(r"quadro\s+de\s+([^.,;]+)", re.I),
        r"suspeita de \1 (hipótese a esclarecer pelo médico)",
    ),
    (
        re.compile(r"diagn[oó]stico\s+de\s+([^.,;]+)", re.I),
        r"suspeita de \1 (sem confirmação na triagem)",
    ),
    (
        re.compile(r"é\s+(?:um[a]?\s+)?([^.,;]+)", re.I),
        r"possível \1 (a investigar na consulta)",
    ),
]

_JUSTIFICATIVA_FALLBACK = (
    "Classificação de risco com base nas queixas e sinais do relato, "
    "conforme Protocolo de Manchester na UPA. "
    "Hipóteses clínicas e conduta definitiva cabem à avaliação médica."
)


def _frase_tem_ressalva(frase: str) -> bool:
    return bool(_RESSALVA_SUSPEITA.search(frase))


def contem_diagnostico_afirmativo(texto: str) -> bool:
    """True se o texto afirma diagnóstico ou conduta médica (não suspeita cautelosa)."""
    if not texto or not texto.strip():
        return False
    if _PADRAO_CONDUTA_MEDICA.search(texto):
        return True
    if _PADRAO_DIAGNOSTICO_AFIRMATIVO.search(texto):
        return True

    for frase in re.split(r"(?<=[.!?])\s+", texto):
        f = frase.strip()
        if not f:
            continue
        if _PADRAO_CONDUTA_MEDICA.search(f):
            return True
        if _PADRAO_AFIRMACAO_CLINICA.search(f) and not _frase_tem_ressalva(f):
            return True
        if _TERMOS_DOENCA.search(f) and not _frase_tem_ressalva(f):
            if _PADRAO_DIAGNOSTICO_AFIRMATIVO.search(f):
                return True
            if re.search(r"\b(?:é|caso de|paciente com)\b", f, re.I):
                return True
    return False


# Alias usado pelo validador
def contem_linguagem_diagnostica(texto: str) -> bool:
    return contem_diagnostico_afirmativo(texto)


def _reformular_para_suspeita(texto: str) -> tuple[str, bool]:
    if not texto or not texto.strip():
        return texto, False

    t = texto
    mudou = False
    for padrao, subst in _SUBSTITUICOES_DEFINITIVAS:
        novo, n = padrao.subn(subst, t)
        if n:
            t = novo
            mudou = True

    if contem_diagnostico_afirmativo(t):
        frases = re.split(r"(?<=[.!?])\s+", t)
        frases_ok: list[str] = []
        for frase in frases:
            f = frase.strip()
            if not f:
                continue
            if contem_diagnostico_afirmativo(f):
                if _TERMOS_DOENCA.search(f):
                    doenca = _TERMOS_DOENCA.search(f)
                    termo = doenca.group(0) if doenca else "quadro clínico"
                    frases_ok.append(
                        f"Suspeita clínica de {termo}, a confirmar na avaliação médica."
                    )
                    mudou = True
                continue
            frases_ok.append(f)
        if frases_ok:
            t = " ".join(frases_ok).strip()
        elif mudou:
            pass
        else:
            return _JUSTIFICATIVA_FALLBACK, True

    return t, mudou or t != texto


def aplicar_escopo_triagem(resultado: dict[str, Any]) -> dict[str, Any]:
    """Reformula diagnósticos afirmativos em suspeita cautelosa; remove conduta médica."""
    if resultado.get("erro"):
        return resultado

    ajustou = False
    cls = resultado.get("classificacao_manchester")
    if isinstance(cls, dict):
        for campo in ("justificativa", "discriminador_principal"):
            valor = cls.get(campo)
            if isinstance(valor, str) and contem_diagnostico_afirmativo(valor):
                novo, mudou = _reformular_para_suspeita(valor)
                cls[campo] = novo
                if mudou:
                    ajustou = True

    sinais = resultado.get("sinais_de_alerta", [])
    if isinstance(sinais, list):
        for sinal in sinais:
            if not isinstance(sinal, dict):
                continue
            txt = sinal.get("sinal", "")
            if isinstance(txt, str) and contem_diagnostico_afirmativo(txt):
                novo, mudou = _reformular_para_suspeita(txt)
                sinal["sinal"] = novo if novo else "Sinal relatado no acolhimento"
                if mudou:
                    ajustou = True

    for citacao in resultado.get("citacoes_utilizadas", []) or []:
        if not isinstance(citacao, dict):
            continue
        af = citacao.get("afirmacao", "")
        if isinstance(af, str) and contem_diagnostico_afirmativo(af):
            novo, mudou = _reformular_para_suspeita(af)
            citacao["afirmacao"] = novo
            if mudou:
                ajustou = True

    if ajustou:
        meta = resultado.setdefault("metadados", {})
        meta["linguagem_triagem_ajustada"] = True

    return resultado
