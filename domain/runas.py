"""
Catálogo de runas: peso (importância pra decisão), effect (efeito base no
tier 1) e tier (quantos tiers a runa possui). Fonte da verdade sobre quais
atributos existem no jogo.
"""

RUNA = {
    # Principais
    "vitalidade": {"peso": 1, "effect": 5, "tier": 3},
    "forca": {"peso": 1, "effect": 1, "tier": 3},
    "inteligencia": {"peso": 1, "effect": 1, "tier": 3},
    "agilidade": {"peso": 1, "effect": 1, "tier": 3},
    "sorte": {"peso": 1, "effect": 1, "tier": 3},
    "sabedoria": {"peso": 3, "effect": 1, "tier": 3},
    "alcance": {"peso": 51, "effect": 1, "tier": 1},
    "invocacao": {"peso": 30, "effect": 1, "tier": 1},
    "potencia": {"peso": 2, "effect": 1, "tier": 3},

    # Secundários
    "iniciativa": {"peso": 1, "effect": 10, "tier": 3},
    "prospeccao": {"peso": 3, "effect": 1, "tier": 3},
    "pods": {"peso": 2.5, "effect": 1, "tier": 3},
    "retirada_pm": {"peso": 7, "effect": 1, "tier": 2},
    "retirada_ap": {"peso": 7, "effect": 1, "tier": 2},
    "esquiva_ap": {"peso": 7, "effect": 1, "tier": 2},
    "esquiva_pm": {"peso": 7, "effect": 1, "tier": 2},
    "bloqueio": {"peso": 4, "effect": 1, "tier": 2},
    "fuga": {"peso": 4, "effect": 1, "tier": 2},
    "cura": {"peso": 10, "effect": 1, "tier": 2},

    # Danos
    "dano_agua": {"peso": 5, "effect": 1, "tier": 2},
    "dano_terra": {"peso": 5, "effect": 1, "tier": 2},
    "dano_fogo": {"peso": 5, "effect": 1, "tier": 2},
    "dano_ar": {"peso": 5, "effect": 1, "tier": 2},
    "dano_neutro": {"peso": 5, "effect": 1, "tier": 2},
    "dano_critico": {"peso": 5, "effect": 1, "tier": 2},
    "danos_empurrao": {"peso": 5, "effect": 1, "tier": 2},
    "dano_reenviado": {"peso": 5, "effect": 1, "tier": 2},
    "dano_armadilha": {"peso": 5, "effect": 1, "tier": 2},
    "dano_cac": {"peso": 15, "effect": 1, "tier": 1},
    "dano_arma": {"peso": 15, "effect": 1, "tier": 1},
    "dano_feitico": {"peso": 15, "effect": 1, "tier": 1},
    "dano_distancia": {"peso": 15, "effect": 1, "tier": 1},
    "dano": {"peso": 20, "effect": 1, "tier": 1},

    # Resistência
    "res_agua": {"peso": 6, "effect": 1, "tier": 1},
    "res_terra": {"peso": 6, "effect": 1, "tier": 1},
    "res_fogo": {"peso": 6, "effect": 1, "tier": 1},
    "res_ar": {"peso": 6, "effect": 1, "tier": 1},
    "res_neutro": {"peso": 6, "effect": 1, "tier": 1},
    "res_distancia": {"peso": 10, "effect": 1, "tier": 1},
    "res_cac": {"peso": 10, "effect": 1, "tier": 1},
    "res_empurrao": {"peso": 2, "effect": 1, "tier": 3},
    "res_agua_fix": {"peso": 2, "effect": 1, "tier": 3},
    "res_terra_fix": {"peso": 2, "effect": 1, "tier": 3},
    "res_fogo_fix": {"peso": 2, "effect": 1, "tier": 3},
    "res_ar_fix": {"peso": 2, "effect": 1, "tier": 3},
    "res_neutro_fix": {"peso": 2, "effect": 1, "tier": 3},

    # Especiais
    "ap": {"peso": 100, "effect": 1, "tier": 1},
    "pm": {"peso": 90, "effect": 1, "tier": 1},
    "critico": {"peso": 10, "effect": 1, "tier": 1},
}

# Multiplicadores padrão do Dofus por tier (normal, pa, ra)
_MULTIPLICADORES = [1, 3, 10]
_NOMES_TIER = ["normal", "pa", "ra"]


def get_runa_tiers(base: dict) -> list[dict]:
    """Retorna os tiers de uma runa (name/effect/weight por tier)."""
    tiers = []
    for i in range(base["tier"]):
        multiplicador = _MULTIPLICADORES[i]
        tiers.append({
            "name": _NOMES_TIER[i],
            "effect": base["effect"] * multiplicador,
            "weight": base["peso"] * multiplicador,
        })
    return tiers
