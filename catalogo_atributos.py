"""
Catálogo de atributos disponíveis pra configurar na interface. A fonte da
verdade de quais atributos existem, o peso e quantos tiers cada um
permite é domain.runas.RUNA -- este módulo só adiciona nomes amigáveis.
"""

from domain.runas import RUNA

_NOMES_AMIGAVEIS = {
    # Principais
    "vitalidade": "Vitalidade",
    "forca": "Força",
    "inteligencia": "Inteligência",
    "agilidade": "Agilidade",
    "sorte": "Sorte",
    "sabedoria": "Sabedoria",
    "alcance": "Alcance",
    "invocacao": "Invocação",
    "potencia": "Potência",

    # Secundários
    "iniciativa": "Iniciativa",
    "prospeccao": "Prospecção",
    "pods": "Pods",
    "retirada_pm": "Retirada de PM",
    "retirada_ap": "Retirada de PA",
    "esquiva_ap": "Esquiva de PA",
    "esquiva_pm": "Esquiva de PM",
    "bloqueio": "Bloqueio",
    "fuga": "Fuga",
    "cura": "Cura",

    # Danos
    "dano_agua": "Dano Água",
    "dano_terra": "Dano Terra",
    "dano_fogo": "Dano Fogo",
    "dano_ar": "Dano Ar",
    "dano_neutro": "Dano Neutro",
    "dano_critico": "Dano Crítico",
    "danos_empurrao": "Dano Empurrão",
    "dano_reenviado": "Dano Reenviado",
    "dano_armadilha": "Dano Armadilha",
    "dano_cac": "Dano Corpo a Corpo",
    "dano_arma": "Dano de Arma",
    "dano_feitico": "Dano de Feitiço",
    "dano_distancia": "Dano à Distância",
    "dano": "Dano (genérico)",

    # Resistência
    "res_agua": "Resistência Água (%)",
    "res_terra": "Resistência Terra (%)",
    "res_fogo": "Resistência Fogo (%)",
    "res_ar": "Resistência Ar (%)",
    "res_neutro": "Resistência Neutro (%)",
    "res_distancia": "Resistência à Distância",
    "res_cac": "Resistência Corpo a Corpo",
    "res_empurrao": "Resistência Empurrão",
    "res_agua_fix": "Resistência Água (fixa)",
    "res_terra_fix": "Resistência Terra (fixa)",
    "res_fogo_fix": "Resistência Fogo (fixa)",
    "res_ar_fix": "Resistência Ar (fixa)",
    "res_neutro_fix": "Resistência Neutro (fixa)",

    # Especiais
    "ap": "PA",
    "pm": "PM",
    "critico": "% Crítico",
}


def opcoes_atributos() -> list[tuple[str, str]]:
    """[(chave, nome_amigavel), ...] na mesma ordem de domain.runas.RUNA."""
    return [(chave, _NOMES_AMIGAVEIS.get(chave, chave)) for chave in RUNA]


def nome_amigavel(chave: str) -> str:
    return _NOMES_AMIGAVEIS.get(chave, chave)


def tiers_disponiveis(chave: str) -> int:
    """1 = só Normal, 2 = Normal+PA, 3 = Normal+PA+RA."""
    return RUNA.get(chave, {}).get("tier", 1)
