"""
Sons de feedback da automação. Usa winsound (nativo do Windows); fora do
Windows cai num no-op com print, só pra não quebrar em dev/teste.
"""

try:
    import winsound
    _TEM_WINSOUND = True
except ImportError:
    _TEM_WINSOUND = False


def tocar_som_sucesso() -> None:
    if not _TEM_WINSOUND:
        print("[som] sucesso")
        return
    for frequencia in (784, 988, 1175):
        winsound.Beep(frequencia, 130)


def tocar_som_alerta() -> None:
    if not _TEM_WINSOUND:
        print("[som] alerta")
        return
    for _ in range(2):
        winsound.Beep(300, 220)
