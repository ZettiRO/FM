"""
Carrega e salva o perfil (arquivo de meta em JSON) como Perfil tipado.

Formato do arquivo (igual ao original):
{
    "item": "Nome do item",
    "etapas": [
        {"atributos": [{"chave": "sabedoria", "alvo": 31,
                        "pa_min": 10, "pa_max": 31,
                        "ra_min": 3, "ra_max": 10}]}
    ]
}
"""

import json

from models import Perfil


def carregar_perfil(caminho: str) -> Perfil:
    with open(caminho, "r", encoding="utf-8") as arquivo:
        return Perfil.from_dict(json.load(arquivo))


def salvar_perfil(caminho: str, perfil: Perfil) -> None:
    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(perfil.to_dict(), arquivo, ensure_ascii=False, indent=2)


def novo_perfil(nome_item: str = "Novo item") -> Perfil:
    return Perfil(item=nome_item)
