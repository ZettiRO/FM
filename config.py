"""
Configurações centrais do bot.

Ajuste TESSERACT_CMD e OCR_REGION conforme sua máquina/monitor.
"""

# Caminho do executável do Tesseract instalado no Windows.
# Baixe em: https://github.com/UB-Mannheim/tesseract/wiki
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Idioma usado no OCR
OCR_LANG = "por"

# Região da tela onde o status do item aparece: (x1, y1, x2, y2)
OCR_REGION = (730, 328, 960, 888)

# Quantas leituras seguidas e IDÊNTICAS um valor precisa ter pra ser
# considerado "confirmado" e liberado pra camada de decisão. É isso que
# resolve o bug de clicar num status que já estava OK por causa de um
# frame de OCR que leu um dígito errado.
JANELA_ESTABILIZACAO = 2
