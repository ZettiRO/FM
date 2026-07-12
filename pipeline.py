"""
Pipeline de leitura: tela -> OCR -> parser -> Stats.

Fica isolado num módulo próprio pra que o orchestrator nunca precise
saber que Tesseract ou mss existem -- ele só recebe uma função
`ler_stats() -> list[Stat]` injetada, o que torna trivial testar a
máquina de estados inteira com uma função fake no lugar desta.
"""

from models import Stat
from ocr_reader import ler_linhas
from parser import interpretar_linhas
from timing import Cronometro


def ler_stats(logar=None) -> list[Stat]:
    """
    `logar`, se passado, recebe UMA linha por chamada com o detalhamento
    de tempo do ciclo de leitura inteiro (captura, preprocessamento,
    OCR do texto, OCR de dígitos relidos, parser). Sem `logar`, roda
    exatamente como antes, sem overhead nenhum de logging.
    """
    cronometro = Cronometro() if logar else None

    linhas = ler_linhas(cronometro)

    if cronometro:
        with cronometro.medir("parser"):
            stats = interpretar_linhas(linhas)
        logar(cronometro.formatar(prefixo="[tempo leitura]"))
        return stats

    return interpretar_linhas(linhas)
