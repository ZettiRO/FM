"""
Este teste reproduz exatamente o cenário do log que o usuário mandou:
res_ar_fix estava OK (valor real = 5), mas o OCR leu "0" em UM frame.

Sem o Estabilizador, esse frame único já seria suficiente pra escolher
"Normal res_ar_fix" e clicar. Com o Estabilizador, um valor só é
confirmado depois de se repetir -- então um frame isolado de "0" não
derruba um valor que já estava confirmado como 5.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models import Stat
from stabilizer import Estabilizador


def test_valor_confirmado_resiste_a_um_frame_ruidoso():
    est = Estabilizador(janela=2)

    # Duas leituras seguidas confirmam res_ar_fix = 5 (já está OK)
    est.registrar([Stat(chave="res_ar_fix", valor=5, y=812)])
    confirmados = est.registrar([Stat(chave="res_ar_fix", valor=5, y=812)])
    assert confirmados["res_ar_fix"] == 5

    # Um frame isolado lê "0" (erro de dígito do OCR) -- sozinho, não deve
    # derrubar a confirmação anterior de uma vez só.
    confirmados = est.registrar([Stat(chave="res_ar_fix", valor=0, y=812)])
    # O histórico agora é [5, 0] -- ainda não é unânime, então o valor
    # anterior (5) permanece sendo o último confirmado.
    assert confirmados.get("res_ar_fix") == 5

    # Só se o "0" se repetir de novo (padrão real, não ruído) é que o
    # valor confirmado muda de verdade.
    confirmados = est.registrar([Stat(chave="res_ar_fix", valor=0, y=812)])
    assert confirmados["res_ar_fix"] == 0


def test_atributo_ausente_na_leitura_nao_apaga_confirmacao():
    est = Estabilizador(janela=2)
    est.registrar([Stat(chave="vitalidade", valor=60, y=400)])
    confirmados = est.registrar([Stat(chave="vitalidade", valor=60, y=400)])
    assert confirmados["vitalidade"] == 60

    # Falha pontual de leitura (linha some do frame) -- não deve apagar
    # o que já foi confirmado.
    confirmados = est.registrar([])
    assert confirmados["vitalidade"] == 60


def test_reset_limpa_historico_do_atributo_clicado():
    est = Estabilizador(janela=2)
    est.registrar([Stat(chave="sabedoria", valor=20, y=500)])
    est.registrar([Stat(chave="sabedoria", valor=20, y=500)])

    est.reset("sabedoria")

    # depois do reset, precisa de novas leituras consistentes de novo
    confirmados = est.registrar([Stat(chave="sabedoria", valor=25, y=500)])
    assert "sabedoria" not in confirmados


if __name__ == "__main__":
    test_valor_confirmado_resiste_a_um_frame_ruidoso()
    test_atributo_ausente_na_leitura_nao_apaga_confirmacao()
    test_reset_limpa_historico_do_atributo_clicado()
    print("OK: todos os testes do estabilizador passaram.")
