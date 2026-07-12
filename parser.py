"""
Parser: transforma linhas cruas do OCR em Stats tipados (atributo + valor
+ posição). Junta num módulo só o que antes ficava espalhado entre
mapa_atributos.py e tratamento.py.

Diferença importante em relação ao original: os padrões genéricos ("pa",
"pm", "critico") agora usam \\b (borda de palavra) em vez de substring
solta. No original, `re.search("pa", texto)` casava com QUALQUER texto
que contivesse "pa" em qualquer lugar -- um risco real de colisão entre
atributos diferentes que o \\b elimina.
"""

from __future__ import annotations

import re

from models import LinhaOcr, Stat

_ACENTOS = str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc")
_TAMANHO_MIN_PALAVRA_ATRIBUTO = 4

# (padrao_regex, chave_do_atributo) -- ordem importa: termos mais
# específicos vêm antes dos genéricos.
_REGRAS: list[tuple[str, str]] = [
    # Principais
    ("vitalidade", "vitalidade"),
    ("forca", "forca"),
    ("inteligencia", "inteligencia"),
    ("agilidade", "agilidade"),
    ("sorte", "sorte"),
    ("sabedoria", "sabedoria"),
    ("alcance", "alcance"),
    (r"invoca", "invocacao"),
    ("potencia", "potencia"),
    # Secundários
    ("iniciativa", "iniciativa"),
    ("prospeccao", "prospeccao"),
    ("pods", "pods"),
    (r"retirada\s+pm\b", "retirada_pm"),
    (r"retirada\s+pa\b", "retirada_ap"),
    (r"esquiva\s+pa\b", "esquiva_ap"),
    (r"esquiva\s+pm\b", "esquiva_pm"),
    ("bloqueio", "bloqueio"),
    ("fuga", "fuga"),
    (r"curas?\b", "cura"),
    # Danos (aceita singular OU plural: "dano ar" e "danos ar")
    (r"danos?\s+agua\b", "dano_agua"),
    (r"danos?\s+terra\b", "dano_terra"),
    (r"danos?\s+fogo\b", "dano_fogo"),
    (r"danos?\s+ar\b", "dano_ar"),
    (r"danos?\s+neutros?\b", "dano_neutro"),
    (r"danos?\s+criticos?\b", "dano_critico"),
    (r"danos?\s+empurrao\b", "danos_empurrao"),
    (r"danos?\s+a\s+distancia\b", "dano_distancia"),
    (r"danos?\s+feiticos?\b", "dano_feitico"),
    (r"danos?\s+armas?\b", "dano_arma"),
    (r"danos?\s+no\s+corpo\s+a\s+corpo\b", "dano_cac"),
    (r"danos?\s+reenviados?\b", "dano_reenviado"),
    (r"danos?\s+armadilha\b", "dano_armadilha"),
    (r"danos?\b", "dano"),  # catch-all, tem que ficar por último no grupo
    # Especiais (genéricos, têm que ficar por último -- e agora com \b)
    (r"\bpa\b", "ap"),
    (r"\bpm\b", "pm"),
    (r"\bcritico\b", "critico"),
]

_RESISTENCIA_ELEMENTOS = [
    # (padrao_do_elemento, chave_percentual, chave_fixa)
    (r"agua\b", "res_agua", "res_agua_fix"),
    (r"terra\b", "res_terra", "res_terra_fix"),
    (r"fogo\b", "res_fogo", "res_fogo_fix"),
    (r"\bar\b", "res_ar", "res_ar_fix"),
    (r"neutr[ao]s?\b", "res_neutro", "res_neutro_fix"),
]


def _match_resistencia(texto: str, percentual: bool) -> str:
    """Resolve res_X vs res_X_fix pelo símbolo % (não pelo plural)."""
    if "resist" not in texto:
        return ""
    for padrao, chave_percentual, chave_fixa in _RESISTENCIA_ELEMENTOS:
        if re.search(padrao, texto):
            return chave_percentual if percentual else chave_fixa
    return ""


def get_chave_atributo(texto: str, percentual: bool = False) -> str:
    """Recebe o texto normalizado do OCR e retorna a chave do atributo,
    ou "" se não reconhecer nada."""
    texto = texto.lower()

    chave_resistencia = _match_resistencia(texto, percentual)
    if chave_resistencia:
        return chave_resistencia

    for termo, chave in _REGRAS:
        if re.search(termo, texto):
            return chave

    return ""


def normalizar_texto(texto: str) -> str:
    """Remove a palavra 'de', acentos e espaços duplicados."""
    texto = re.sub(r"\bde\b\s*", "", texto)
    texto = texto.translate(_ACENTOS)
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def limpar_linha(texto: str) -> str:
    """Normalização de baixo nível de uma linha bruta do OCR (antes de
    tentar extrair número + nome do atributo)."""
    texto = texto.strip(" \r\t")
    # corrige erro comum de OCR: "O" confundido com "0" no início da linha
    texto = re.sub(r"^O(?=\s)", "0", texto)
    return texto.lower()


def extrair_numero_e_texto(linha: str) -> tuple[int, str, bool] | None:
    """
    Separa o valor numérico real do texto do atributo, ignorando lixo de
    ícone no início da linha.

    Estratégia:
    1) Acha o primeiro token com 4+ caracteres -- início do NOME do
       atributo (ícone e número são sempre curtos).
    2) O número real é o ÚLTIMO token com dígito ANTES desse ponto.

    Retorna (valor, texto_atributo, percentual) ou None.
    """
    tokens = linha.split()

    indice_ancora = next(
        (i for i, tok in enumerate(tokens) if len(tok) >= _TAMANHO_MIN_PALAVRA_ATRIBUTO),
        None,
    )
    if indice_ancora is None:
        return None

    tokens_com_digito = [
        tok for tok in tokens[:indice_ancora] if any(c.isdigit() for c in tok)
    ]
    if not tokens_com_digito:
        return None

    token_numero = tokens_com_digito[-1]
    match_digitos = re.search(r"[+-]?\d+", token_numero)
    if not match_digitos:
        return None

    valor = int(match_digitos.group().lstrip("+"))
    percentual = "%" in token_numero
    texto_atributo = normalizar_texto(" ".join(tokens[indice_ancora:]))

    return valor, texto_atributo, percentual


def interpretar_linhas(linhas: list[LinhaOcr]) -> list[Stat]:
    """
    Função principal do módulo: linhas cruas do OCR -> Stats prontos.

    Cada Stat já carrega chave + valor + posição juntos (diferente do
    original, onde o valor ia pro dict `atual` e a posição ficava só na
    lista `stats`, podendo, em tese, se desalinhar).
    """
    resultado = []

    for linha in linhas:
        texto_limpo = limpar_linha(linha.texto)
        if not texto_limpo:
            continue

        extraido = extrair_numero_e_texto(texto_limpo)
        if extraido is None:
            continue

        valor, texto_atributo, percentual = extraido
        chave = get_chave_atributo(texto_atributo, percentual)
        if not chave:
            continue

        resultado.append(Stat(chave=chave, valor=valor, y=linha.y, percentual=percentual))

    return resultado
