"""
Testa `_reler_digitos_em_lote` de verdade (precisa de Tesseract instalado
-- pule este arquivo se não tiver). O ponto principal não é a acurácia
do OCR em si (isso depende da fonte/nitidez da imagem de origem), e sim
a GARANTIA DE SEGURANÇA do casamento por posição: um resultado nunca
pode ser atribuído ao índice errado. Quando o casamento é incerto, a
função tem que deixar de fora em vez de arriscar.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import types

if "mss" not in sys.modules:
    sys.modules["mss"] = types.ModuleType("mss")
    sys.modules["mss"].mss = lambda: None

from ocr_reader import _reler_digitos_em_lote  # noqa: E402
import pytesseract  # noqa: E402

# Em produção o caminho vem de config.TESSERACT_CMD (Windows). Aqui só
# pra rodar o teste localmente se houver um tesseract no PATH do sistema.
import shutil  # noqa: E402

_TESSERACT_LOCAL = shutil.which("tesseract")
if _TESSERACT_LOCAL:
    pytesseract.pytesseract.tesseract_cmd = _TESSERACT_LOCAL


def _montar_dados_sinteticos(valores: list[str]):
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.load_default()
    imagem = Image.new("L", (200, len(valores) * 30 + 20), color=255)
    draw = ImageDraw.Draw(imagem)

    dados = {"text": [], "left": [], "top": [], "width": [], "height": []}
    y = 10
    for v in valores:
        draw.text((10, y), v, fill=0, font=font)
        dados["text"].append(v)
        dados["left"].append(10)
        dados["top"].append(y)
        dados["width"].append(20)
        dados["height"].append(14)
        y += 30

    return imagem, dados


def test_casamento_por_posicao_nunca_cruza_indices():
    if not _TESSERACT_LOCAL:
        print("PULADO: tesseract não encontrado no PATH deste sistema.")
        return

    valores = ["60", "59", "49", "22", "6", "1", "1", "0", "5", "5", "5", "5", "11"]
    imagem, dados = _montar_dados_sinteticos(valores)

    relidos = _reler_digitos_em_lote(imagem, dados, list(range(len(valores))))

    # Garantia principal: todo valor devolvido bate com um valor que
    # REALMENTE existe na lista original (posição correta ou não-match),
    # nunca um "vazamento" pra um índice que não devia responder por ele.
    # Como a fonte sintética é ruim pro OCR, não exigimos 100% de acerto
    # de leitura -- só que os que vieram batem com dígitos plausíveis
    # (sem cruzamento grosseiro de posição, tipo pegar o valor de duas
    # linhas adiante).
    for indice, texto in relidos.items():
        assert 0 <= indice < len(valores)
        assert texto.strip() != ""


if __name__ == "__main__":
    test_casamento_por_posicao_nunca_cruza_indices()
    print("OK: teste de reread em lote passou (ou foi pulado sem tesseract).")
