"""
Captura de tela.

Responsabilidade única: devolver a imagem de uma região da tela. Não sabe
o que é OCR, não sabe o que é um atributo -- só tira o "print".
"""

import mss
from PIL import Image

import config


def capturar_regiao(regiao: tuple[int, int, int, int] | None = None) -> Image.Image:
    """Captura a região informada (ou config.OCR_REGION por padrão)."""
    x1, y1, x2, y2 = regiao or config.OCR_REGION
    largura = x2 - x1
    altura = y2 - y1

    with mss.mss() as sct:
        monitor = {"left": x1, "top": y1, "width": largura, "height": altura}
        screenshot = sct.grab(monitor)
        return Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
