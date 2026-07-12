"""
Decisão de runa.

Mesma lógica do programa original (faixas configuráveis por atributo,
etapa recalculada a cada leitura, maior peso desempata), mas com uma
mudança de contrato importante: toda função aqui recebe `confirmados`,
ou seja, valores que JÁ passaram pelo stabilizer.Estabilizador. Esta
camada nunca vê a leitura crua de um frame do OCR -- é assim que a
arquitetura torna estruturalmente impossível repetir o bug de decidir em
cima de um valor que ainda não foi confirmado.
"""

from __future__ import annotations

from domain.runas import RUNA
from models import AtributoConfig, Etapa


def meta_dict(atributos: list[AtributoConfig]) -> dict:
    """Converte a lista de atributos de uma etapa em {chave: alvo}."""
    return {a.chave: a.alvo for a in atributos}


def _baseline_satisfeito(baseline: dict, confirmados: dict) -> bool:
    return all(confirmados.get(chave, 0) >= alvo for chave, alvo in baseline.items())


def determinar_etapa(etapas: list[Etapa], confirmados: dict) -> int:
    """
    Acha a etapa (1-based) correta pro estado atual do item. O
    pré-requisito da etapa N é a meta da etapa N-1. Retorna a maior etapa
    cujo pré-requisito já foi cumprido -- pode tanto avançar quanto voltar
    várias etapas de uma vez.
    """
    if not etapas:
        return 1

    for indice in range(len(etapas), 0, -1):
        baseline = {} if indice == 1 else meta_dict(etapas[indice - 2].atributos)
        if _baseline_satisfeito(baseline, confirmados):
            return indice

    return 1


def escolher_atributo(
    atributos_etapa: list[AtributoConfig], confirmados: dict
) -> AtributoConfig | None:
    """
    Entre os atributos em falta (meta > confirmado) na etapa, retorna o
    de maior peso no catálogo. Só considera atributos com valor já
    CONFIRMADO -- se ainda não estabilizou, não entra na disputa.
    """
    melhor = None
    maior_peso = float("-inf")

    for cfg in atributos_etapa:
        if cfg.chave not in confirmados:
            continue

        falta = cfg.alvo - confirmados[cfg.chave]
        if falta <= 0:
            continue

        peso = RUNA.get(cfg.chave, {}).get("peso", 0)
        if peso > maior_peso:
            maior_peso = peso
            melhor = cfg

    return melhor


def escolher_tier(cfg: AtributoConfig, valor_atual: float) -> str:
    """Resolve o tier ("Normal"/"PA"/"RA") pelas faixas configuradas
    manualmente na interface pra esse atributo."""
    if cfg.ra_min is not None and cfg.ra_max is not None and cfg.ra_min <= valor_atual <= cfg.ra_max:
        return "RA"

    if cfg.pa_min is not None and cfg.pa_max is not None and cfg.pa_min <= valor_atual <= cfg.pa_max:
        return "PA"

    return "Normal"


def escolher_runa(atributos_etapa: list[AtributoConfig], confirmados: dict) -> str:
    """Combina as duas etapas (atributo por peso, tier por faixa) e
    retorna algo como "PA sabedoria", ou "" se não houver nada a fazer."""
    cfg = escolher_atributo(atributos_etapa, confirmados)
    if cfg is None:
        return ""

    valor_atual = confirmados.get(cfg.chave, 0)
    tier = escolher_tier(cfg, valor_atual)
    return f"{tier} {cfg.chave}"
