import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from domain import decisao
from models import AtributoConfig


def test_escolhe_atributo_de_maior_peso_entre_os_em_falta():
    atributos = [
        AtributoConfig(chave="vitalidade", alvo=60),   # peso 1
        AtributoConfig(chave="res_ar_fix", alvo=5),    # peso 2
    ]
    confirmados = {"vitalidade": 11, "res_ar_fix": 0}

    escolhido = decisao.escolher_atributo(atributos, confirmados)
    assert escolhido.chave == "res_ar_fix"


def test_nao_escolhe_atributo_ja_confirmado_como_ok():
    atributos = [AtributoConfig(chave="res_ar_fix", alvo=5)]
    confirmados = {"res_ar_fix": 5}  # já bateu a meta

    assert decisao.escolher_atributo(atributos, confirmados) is None


def test_nao_escolhe_atributo_ainda_nao_confirmado():
    atributos = [AtributoConfig(chave="res_ar_fix", alvo=5)]
    confirmados = {}  # ainda não passou pelo Estabilizador

    assert decisao.escolher_atributo(atributos, confirmados) is None


def test_escolher_tier_pelas_faixas_configuradas():
    cfg = AtributoConfig(chave="sabedoria", alvo=31, pa_min=10, pa_max=31, ra_min=3, ra_max=10)
    assert decisao.escolher_tier(cfg, 5) == "RA"
    assert decisao.escolher_tier(cfg, 20) == "PA"
    assert decisao.escolher_tier(cfg, 1) == "Normal"


if __name__ == "__main__":
    test_escolhe_atributo_de_maior_peso_entre_os_em_falta()
    test_nao_escolhe_atributo_ja_confirmado_como_ok()
    test_nao_escolhe_atributo_ainda_nao_confirmado()
    test_escolher_tier_pelas_faixas_configuradas()
    print("OK: todos os testes de decisão passaram.")
