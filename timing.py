"""
Utilitário de cronometragem, usado só pra diagnosticar onde o ciclo da
automação está gastando tempo. Custo de medir é desprezível
(time.perf_counter() puro) -- o overhead real só existe se alguém decidir
LOGAR o resultado a cada ciclo.

Uso típico:

    cronometro = Cronometro()
    with cronometro.medir("captura"):
        imagem = capturar_regiao()
    with cronometro.medir("ocr_texto"):
        dados = pytesseract.image_to_data(...)
    logar(cronometro.formatar())
    # -> "[tempo] captura: 12ms | ocr_texto: 180ms | TOTAL: 192ms"
"""

from __future__ import annotations

import time
from contextlib import contextmanager


class Cronometro:
    def __init__(self):
        self._tempos_ms: dict[str, float] = {}
        self._contagens: dict[str, int] = {}

    @contextmanager
    def medir(self, nome: str):
        """Mede um bloco `with` e ACUMULA no total daquele nome (útil
        quando o mesmo bloco roda várias vezes dentro de um loop, como o
        reread de dígitos, uma vez por palavra)."""
        inicio = time.perf_counter()
        try:
            yield
        finally:
            self.somar(nome, (time.perf_counter() - inicio) * 1000)

    def somar(self, nome: str, duracao_ms: float) -> None:
        self._tempos_ms[nome] = self._tempos_ms.get(nome, 0.0) + duracao_ms
        self._contagens[nome] = self._contagens.get(nome, 0) + 1

    def total_ms(self) -> float:
        return sum(self._tempos_ms.values())

    def formatar(self, prefixo: str = "[tempo]") -> str:
        partes = []
        for nome, duracao in self._tempos_ms.items():
            contagem = self._contagens[nome]
            sufixo_contagem = f" ({contagem}x)" if contagem > 1 else ""
            partes.append(f"{nome}{sufixo_contagem}: {duracao:.0f}ms")
        return f"{prefixo} " + " | ".join(partes) + f" | TOTAL: {self.total_ms():.0f}ms"
