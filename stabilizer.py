"""
Estabilizador de leituras do OCR.

Problema que resolve: uma leitura isolada do OCR pode errar um dígito
(ex: ler "0" onde a tela mostra "5"). Se a camada de decisão agir em cima
de uma leitura única, um erro de OCR de um frame só já basta pra gerar
uma decisão errada -- foi exatamente isso que causou o bug de clicar num
status que já estava OK no programa antigo.

Este módulo é a barreira: nenhum valor chega pra decisão sem ter se
repetido de forma idêntica em `janela` leituras seguidas. A posição (Y)
de cada atributo, por outro lado, é sempre a mais recente -- não precisa
de confirmação, porque clicar num Y levemente desatualizado não causa
dano (o clique só acontece quando o VALOR já foi confirmado).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from models import Stat


@dataclass
class Estabilizador:
    janela: int = 2
    _historico: dict[str, list[int]] = field(default_factory=dict)
    _confirmados: dict[str, int] = field(default_factory=dict)
    _ultimo_y: dict[str, int] = field(default_factory=dict)

    def registrar(self, stats: list[Stat]) -> dict[str, int]:
        """
        Registra uma nova leitura e devolve os valores CONFIRMADOS até
        agora.

        Um valor só troca de confirmado pra outro quando as últimas
        `janela` leituras daquele atributo forem todas idênticas entre
        si. Um frame isolado com ruído (ex: "0" onde deveria ser "5") não
        é suficiente sozinho pra derrubar uma confirmação anterior --
        ele só entra no histórico e aguarda se repetir ou não.

        Atributos que não aparecem nessa leitura (falha pontual do OCR
        pra aquela linha específica) simplesmente não avançam; o valor
        confirmado anteriormente continua sendo devolvido.
        """
        for stat in stats:
            self._ultimo_y[stat.chave] = stat.y
            historico = self._historico.setdefault(stat.chave, [])
            historico.append(stat.valor)
            if len(historico) > self.janela:
                historico.pop(0)

            if len(historico) >= self.janela and len(set(historico[-self.janela:])) == 1:
                self._confirmados[stat.chave] = historico[-1]

        return dict(self._confirmados)

    def y_de(self, chave: str) -> int | None:
        """Última posição Y conhecida desse atributo na tela."""
        return self._ultimo_y.get(chave)

    def reset(self, chave: str | None = None) -> None:
        """
        Limpa o histórico (tudo, ou só uma chave).

        Chamado depois de um clique bem-sucedido: o valor real daquele
        atributo vai mudar no jogo, então não faz sentido continuar
        comparando a próxima leitura com o histórico de antes do clique
        -- isso só atrasaria a confirmação do novo valor sem necessidade.
        """
        if chave is None:
            self._historico.clear()
            self._confirmados.clear()
            self._ultimo_y.clear()
        else:
            self._historico.pop(chave, None)
            self._confirmados.pop(chave, None)
