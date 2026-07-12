"""
Camada de atuação: mexe o mouse/teclado de verdade. Não decide nada, só
traduz uma decisão já tomada (a string da runa) em coordenada de tela e
executa o clique.

X fixo por tier:
    Normal = 1040
    PA     = 1085
    RA     = 1125

Y vem do Estabilizador (última posição confirmada daquele atributo).
"""

import ctypes
import time

import keyboard

X_POR_TIER = {"Normal": 1040, "PA": 1085, "RA": 1125}

# Coordenadas fixas da automação de EXO (pós-conclusão do item)
_COORD_ABRIR_SELECAO_EXO = (1229, 349)
_COORD_CAMPO_NOME_EXO = (1324, 217)

NOME_POR_EXO = {
    "PA": "GA PA",
    "PM": "GA PM",
    "Alcance": "AL",
    "Invocação": "Inv",
}

_MOUSEEVENTF_LEFTDOWN = 0x0002
_MOUSEEVENTF_LEFTUP = 0x0004


def separar_runa(runa: str) -> tuple[str, str]:
    """Separa textos como "PA inteligencia" em ("PA", "inteligencia")."""
    partes = runa.split(" ", 1)
    if len(partes) != 2:
        return "", ""
    return partes[0], partes[1]


def calcular_coordenada(runa: str, estabilizador) -> tuple[int, int] | None:
    """
    estabilizador precisa expor `y_de(chave) -> int | None`.
    Retorna (x, y) da runa escolhida, ou None se não encontrar.
    """
    tier, chave_atributo = separar_runa(runa)
    x = X_POR_TIER.get(tier)
    if x is None or not chave_atributo:
        return None

    y = estabilizador.y_de(chave_atributo)
    if y is None:
        return None

    return x, y


def clicar(x: int, y: int, pausa: float = 0.05) -> None:
    ctypes.windll.user32.SetCursorPos(x, y)
    time.sleep(pausa)
    ctypes.windll.user32.mouse_event(_MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(pausa)
    ctypes.windll.user32.mouse_event(_MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


def clicar_runa(runa: str, estabilizador) -> tuple[int, int] | None:
    """Calcula e clica na runa escolhida. Retorna a coordenada clicada."""
    coordenada = calcular_coordenada(runa, estabilizador)
    if coordenada is None:
        return None
    clicar(*coordenada)
    return coordenada


def aplicar_exo(tipo_exo: str, pausa: float = 0.3) -> bool:
    """Aplica o EXO escolhido num item já concluído."""
    nome = NOME_POR_EXO.get(tipo_exo)
    if not nome:
        return False

    clicar(*_COORD_ABRIR_SELECAO_EXO)
    time.sleep(pausa)
    clicar(*_COORD_CAMPO_NOME_EXO)
    time.sleep(pausa)
    keyboard.write(nome)
    return True
