"""
Wrapper fino em cima do Tesseract.

Responsabilidade única: transformar uma imagem em linhas de texto com
posição absoluta na tela (LinhaOcr). NÃO interpreta o que cada linha
significa (isso é trabalho do parser.py) -- separar essas duas coisas é
o que permite testar o parser inteiro sem precisar de Tesseract instalado
nem de uma tela pra tirar print.
"""

import re

import pytesseract
from PIL import Image, ImageEnhance, ImageOps
from pytesseract import Output

import config
from capture import capturar_regiao
from models import LinhaOcr
from timing import Cronometro

pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD

_ESCALA_OCR = 2
# load_system_dawg/load_freq_dawg desligam a correção por dicionário do
# Tesseract -- ela é feita pra texto em linguagem natural e só adiciona
# tempo de processamento sem ajudar em nomes de atributo de jogo.
_TESSERACT_CONFIG = "--psm 6 -c load_system_dawg=0 -c load_freq_dawg=0"
_RESAMPLE_LANCZOS = getattr(getattr(Image, "Resampling", Image), "LANCZOS")

# Segunda passada, restrita a dígitos/sinais, só pra reler números.
# Evita a confusão clássica de glifo (5/8, 0/O, 1/l) que acontece quando
# o Tesseract tenta ler número junto com texto em português no mesmo modo.
#
# Importante: todas as palavras com dígito são relidas numa ÚNICA
# chamada ao Tesseract (ver _reler_digitos_em_lote), não uma por palavra.
# Cada chamada ao Tesseract tem overhead fixo de iniciar o processo --
# medido em produção, ~80-100ms por chamada. Com ~13 palavras numéricas
# por leitura, isso sozinho era >1s do ciclo (a maior fatia, de longe).
_TESSERACT_CONFIG_DIGITOS = "--psm 6 -c tessedit_char_whitelist=0123456789+-%"
_TEM_DIGITO = re.compile(r"\d")
_MARGEM_RECORTE = 2
_ESPACO_ENTRE_RECORTES = 14


def preparar_imagem(imagem: Image.Image) -> Image.Image:
    """Aumenta contraste/tamanho pra deixar o OCR mais estável."""
    largura, altura = imagem.size
    imagem = imagem.resize((largura * _ESCALA_OCR, altura * _ESCALA_OCR), _RESAMPLE_LANCZOS)
    imagem = ImageOps.grayscale(imagem)
    imagem = ImageEnhance.Contrast(imagem).enhance(1.8)
    return imagem


def _recortar_palavra(imagem: Image.Image, dados: dict, indice: int) -> Image.Image:
    x = dados["left"][indice]
    y = dados["top"][indice]
    largura = dados["width"][indice]
    altura = dados["height"][indice]
    caixa = (
        max(x - _MARGEM_RECORTE, 0),
        max(y - _MARGEM_RECORTE, 0),
        x + largura + _MARGEM_RECORTE,
        y + altura + _MARGEM_RECORTE,
    )
    return imagem.crop(caixa)


def _montar_composto_vertical(recortes: list[Image.Image]) -> tuple[Image.Image, list[int]]:
    """
    Empilha os recortes verticalmente numa única imagem, com espaço de
    sobra entre eles pra reduzir o risco do Tesseract juntar dois
    recortes vizinhos na mesma linha detectada.

    Retorna a imagem composta e o Y de topo de cada recorte dentro dela,
    na mesma ordem de entrada -- usado depois pra casar cada linha que o
    Tesseract detectar de volta com a palavra original correspondente.
    """
    largura = max(recorte.width for recorte in recortes)
    altura_total = (
        sum(recorte.height for recorte in recortes)
        + _ESPACO_ENTRE_RECORTES * (len(recortes) - 1)
    )
    composto = Image.new("L", (largura, altura_total), color=255)

    topos = []
    y = 0
    for recorte in recortes:
        composto.paste(recorte, (0, y))
        topos.append(y)
        y += recorte.height + _ESPACO_ENTRE_RECORTES

    return composto, topos


def _reler_digitos_em_lote(
    imagem: Image.Image, dados: dict, indices: list[int]
) -> dict[int, str]:
    """
    Relê, numa ÚNICA chamada ao Tesseract, todas as palavras com dígito
    da leitura principal. `indices` são as posições em `dados["text"]`.

    Retorna {indice_original: texto_relido}, só pras palavras que o
    Tesseract conseguiu casar de volta com confiança (por proximidade de
    posição Y dentro da imagem composta) -- se o casamento for ambíguo, a
    palavra fica de fora do resultado e o chamador mantém a leitura
    original da passada principal.
    """
    if not indices:
        return {}

    recortes = [_recortar_palavra(imagem, dados, i) for i in indices]
    composto, topos = _montar_composto_vertical(recortes)

    resultado_ocr = pytesseract.image_to_data(
        composto, config=_TESSERACT_CONFIG_DIGITOS, output_type=Output.DICT,
    )

    linhas_detectadas: dict[tuple, dict] = {}
    for i, palavra in enumerate(resultado_ocr["text"]):
        palavra = palavra.strip()
        if not palavra:
            continue
        chave_linha = (
            resultado_ocr["block_num"][i], resultado_ocr["par_num"][i], resultado_ocr["line_num"][i],
        )
        linha = linhas_detectadas.setdefault(chave_linha, {"partes": [], "tops": []})
        linha["partes"].append(palavra)
        linha["tops"].append(resultado_ocr["top"][i])

    linhas = [
        (min(item["tops"]), "".join(item["partes"]))
        for item in linhas_detectadas.values()
    ]

    tolerancia = max(recorte.height for recorte in recortes) + _ESPACO_ENTRE_RECORTES
    topos_disponiveis = list(enumerate(topos))  # (posição em `indices`, topo esperado)
    resultado: dict[int, str] = {}

    for top_detectado, texto in sorted(linhas, key=lambda item: item[0]):
        if not topos_disponiveis:
            break
        melhor = min(topos_disponiveis, key=lambda item: abs(item[1] - top_detectado))
        if abs(melhor[1] - top_detectado) <= tolerancia:
            posicao, _ = melhor
            resultado[indices[posicao]] = texto
            topos_disponiveis.remove(melhor)

    return resultado


def ler_texto_bruto() -> str:
    """Texto corrido da região, sem posição -- usado só pelo debug (F2)."""
    imagem = preparar_imagem(capturar_regiao())
    return pytesseract.image_to_string(imagem, lang=config.OCR_LANG, config=_TESSERACT_CONFIG)


def ler_linhas(cronometro: Cronometro | None = None) -> list[LinhaOcr]:
    """
    Lê a região configurada e devolve as linhas reconhecidas com Y/X
    absolutos na tela, já com a segunda passada (whitelist de dígitos)
    aplicada nas palavras que contêm números.

    Se um `Cronometro` for passado, cada etapa interna (captura,
    preprocessamento, OCR do texto, OCR de cada dígito relido) é
    registrada nele -- usado só pra diagnóstico de performance, não
    afeta o resultado. Sem cronômetro, o custo extra é zero.
    """
    cronometro = cronometro or Cronometro()

    with cronometro.medir("captura"):
        imagem_bruta = capturar_regiao()

    with cronometro.medir("preprocessamento"):
        imagem = preparar_imagem(imagem_bruta)

    x1, y1, _x2, _y2 = config.OCR_REGION

    with cronometro.medir("ocr_texto"):
        dados = pytesseract.image_to_data(
            imagem, lang=config.OCR_LANG, config=_TESSERACT_CONFIG, output_type=Output.DICT,
        )

    indices_com_digito = [
        i for i, palavra in enumerate(dados["text"]) if _TEM_DIGITO.search(palavra.strip())
    ]

    with cronometro.medir("ocr_digitos"):
        relidos = _reler_digitos_em_lote(imagem, dados, indices_com_digito)

    linhas: dict[tuple, dict] = {}

    for i, palavra in enumerate(dados["text"]):
        palavra = palavra.strip()
        if not palavra:
            continue

        texto_digitos = relidos.get(i)
        if texto_digitos and _TEM_DIGITO.search(texto_digitos):
            palavra = texto_digitos

        chave_linha = (dados["block_num"][i], dados["par_num"][i], dados["line_num"][i])
        x = x1 + round(dados["left"][i] / _ESCALA_OCR)
        y = y1 + round(dados["top"][i] / _ESCALA_OCR)

        if chave_linha not in linhas:
            linhas[chave_linha] = {"partes": [], "y": y, "x": x}

        linhas[chave_linha]["partes"].append(palavra)
        linhas[chave_linha]["y"] = min(linhas[chave_linha]["y"], y)
        linhas[chave_linha]["x"] = min(linhas[chave_linha]["x"], x)

    return [
        LinhaOcr(texto=" ".join(item["partes"]), y=item["y"], x=item["x"])
        for item in sorted(linhas.values(), key=lambda item: (item["y"], item["x"]))
    ]
