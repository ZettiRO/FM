"""
Modelos de dados do programa.

No código antigo, quase tudo era dict solto (etapa["atributos"],
stat["y"], etc.). Funciona, mas não dá pra saber sem ler a função inteira
o que cada dict "deveria" ter. Aqui a forma dos dados fica explícita, e o
autocomplete/typing passam a pegar erro de campo errado antes de rodar.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


@dataclass(frozen=True)
class LinhaOcr:
    """Uma linha crua devolvida pelo OCR, com posição absoluta na tela.
    Não sabe nada sobre "o que é" essa linha -- isso é trabalho do parser."""

    texto: str
    y: int
    x: int = 0


@dataclass(frozen=True)
class Stat:
    """Uma linha já interpretada pelo parser: atributo reconhecido, valor
    lido e onde fica na tela (pra eventualmente clicar ali)."""

    chave: str
    valor: int
    y: int
    percentual: bool = False


@dataclass(frozen=True)
class AtributoConfig:
    """Configuração de UM atributo dentro de uma etapa (o que a interface
    edita): meta a bater e as faixas de PA/RA."""

    chave: str
    alvo: float
    pa_min: float | None = None
    pa_max: float | None = None
    ra_min: float | None = None
    ra_max: float | None = None

    @classmethod
    def from_dict(cls, dados: dict) -> "AtributoConfig":
        return cls(
            chave=dados["chave"],
            alvo=dados.get("alvo", 0),
            pa_min=dados.get("pa_min"),
            pa_max=dados.get("pa_max"),
            ra_min=dados.get("ra_min"),
            ra_max=dados.get("ra_max"),
        )

    def to_dict(self) -> dict:
        return {
            "chave": self.chave,
            "alvo": self.alvo,
            "pa_min": self.pa_min,
            "pa_max": self.pa_max,
            "ra_min": self.ra_min,
            "ra_max": self.ra_max,
        }


@dataclass
class Etapa:
    atributos: list[AtributoConfig] = field(default_factory=list)

    @classmethod
    def from_dict(cls, dados: dict) -> "Etapa":
        return cls(
            atributos=[AtributoConfig.from_dict(a) for a in dados.get("atributos", [])]
        )

    def to_dict(self) -> dict:
        return {"atributos": [a.to_dict() for a in self.atributos]}


@dataclass
class Perfil:
    item: str = "Novo item"
    etapas: list[Etapa] = field(default_factory=lambda: [Etapa()])

    @classmethod
    def from_dict(cls, dados: dict) -> "Perfil":
        etapas_dados = dados.get("etapas") or [{"atributos": []}]
        return cls(
            item=dados.get("item", "Novo item"),
            etapas=[Etapa.from_dict(e) for e in etapas_dados],
        )

    def to_dict(self) -> dict:
        return {"item": self.item, "etapas": [e.to_dict() for e in self.etapas]}


class Estado(Enum):
    """Estados explícitos do loop -- antes isso vivia implícito dentro de
    um único método gigante com vários `continue`/`break`."""

    LENDO = "lendo"
    CONFIRMANDO = "confirmando"
    DECIDINDO = "decidindo"
    CLICANDO = "clicando"
    CONCLUIDO = "concluido"
    ERRO = "erro"
