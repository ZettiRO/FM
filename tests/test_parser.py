import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import parser


def test_generico_pa_nao_colide_com_substring():
    # "esquiva pa" tem que continuar batendo na regra específica, não na
    # genérica de "pa" -- isso já funcionava. O ponto do teste é garantir
    # que o \b não quebrou o caso normal.
    assert parser.get_chave_atributo("esquiva pa") == "esquiva_ap"
    assert parser.get_chave_atributo("pa") == "ap"


def test_resistencia_fixa_vs_percentual():
    assert parser.get_chave_atributo("resistencia ar", percentual=False) == "res_ar_fix"
    assert parser.get_chave_atributo("resistencia ar", percentual=True) == "res_ar"


def test_extrai_numero_e_texto_ignora_icone():
    resultado = parser.extrair_numero_e_texto("3d 36 sabedoria")
    assert resultado is not None
    valor, texto, percentual = resultado
    assert valor == 36
    assert texto == "sabedoria"
    assert percentual is False


if __name__ == "__main__":
    test_generico_pa_nao_colide_com_substring()
    test_resistencia_fixa_vs_percentual()
    test_extrai_numero_e_texto_ignora_icone()
    print("OK: todos os testes do parser passaram.")
