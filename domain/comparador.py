"""
Compara a meta de uma etapa com os valores já confirmados pelo
Estabilizador (nunca com a leitura crua de um único frame).
"""


def comparar_meta(meta: dict, confirmados: dict) -> list[dict]:
    resultado = []
    for chave, valor_meta in meta.items():
        valor_atual = confirmados.get(chave, 0)
        diferenca = valor_atual - valor_meta
        status = "OK" if diferenca >= 0 else "FALTA"

        resultado.append({
            "chave": chave,
            "atual": valor_atual,
            "meta": valor_meta,
            "diferenca": diferenca,
            "status": status if status == "OK" else f"{status} {abs(diferenca)}",
        })

    return resultado


def formatar_resultado(resultado: list[dict]) -> str:
    """Formata a lista de comparação em texto legível."""
    linhas = [
        f"{item['chave']} | Atual: {item['atual']} | "
        f"Meta: {item['meta']} | {item['status']}"
        for item in resultado
    ]
    return "\n".join(linhas)


def tem_falta(resultado: list[dict]) -> bool:
    return any(item["status"].startswith("FALTA") for item in resultado)
