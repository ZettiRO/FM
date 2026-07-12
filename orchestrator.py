"""
Máquina de estados da automação.

    LENDO -> CONFIRMANDO -> DECIDINDO -> CLICANDO -> (volta pra LENDO)
                                       -> CONCLUIDO

A diferença chave em relação ao loop_automacao.py original: entre LENDO e
DECIDINDO agora existe sempre um passo de CONFIRMANDO (o Estabilizador).
Nenhuma decisão é tomada em cima da leitura crua de um frame -- só em
cima de valores que já se repetiram de forma consistente. É isso que
impede o bug de clicar num status que já estava OK por causa de um
dígito mal lido pelo OCR.

`ler_stats` é injetado (não importa ocr_reader/pipeline diretamente) pra
essa classe inteira poder ser testada sem tela, sem Tesseract e sem mouse
de verdade -- só passando uma função fake que devolve listas de Stat
pré-fabricadas.
"""

from __future__ import annotations

import time

import actuator
from domain import comparador, decisao
from models import Estado, Etapa, Stat
from sons import tocar_som_alerta, tocar_som_sucesso
from stabilizer import Estabilizador

TENTATIVAS_OCR = 3
TENTATIVAS_SEM_DECISAO = 5  # ciclos seguidos sem nada confirmado/decidido antes de alertar


class MotorAutomacao:
    def __init__(
        self,
        etapas: list[Etapa],
        parar_evento,
        ler_stats,
        logar=print,
        on_estado=None,
        exo_habilitado: bool = False,
        exo_tipo: str | None = None,
        janela_estabilizacao: int = 2,
        medir_tempo: bool = False,
    ):
        self.etapas = etapas
        self.parar_evento = parar_evento
        self.ler_stats = ler_stats
        self.logar = logar
        self.on_estado = on_estado or (lambda **kwargs: None)
        self.exo_habilitado = exo_habilitado
        self.exo_tipo = exo_tipo
        self.estabilizador = Estabilizador(janela=janela_estabilizacao)
        self.estado = Estado.LENDO
        self.medir_tempo = medir_tempo

    def _mudar_estado(self, novo: Estado) -> None:
        self.estado = novo
        self.on_estado(estado=novo)

    def _ler_com_tentativas(self) -> list[Stat]:
        for tentativa in range(1, TENTATIVAS_OCR + 1):
            stats = self.ler_stats()
            if stats:
                return stats
            self.logar(f"OCR não encontrou status. Tentativa {tentativa}/{TENTATIVAS_OCR}.")
            time.sleep(0.2)
        return []

    def _esperar(self, segundos: float, passo: float = 0.1) -> None:
        restante = segundos
        while restante > 0 and not self.parar_evento.is_set():
            time.sleep(min(passo, restante))
            restante -= passo

    def rodar(self) -> None:
        if not self.etapas or not any(e.atributos for e in self.etapas):
            self.logar("Nenhuma característica configurada. Nada a fazer.")
            return

        ciclos_sem_progresso = 0

        while not self.parar_evento.is_set():
            tempos_ciclo: dict[str, float] = {}
            marca = time.perf_counter()

            def _marcar(nome: str) -> None:
                nonlocal marca
                agora = time.perf_counter()
                tempos_ciclo[nome] = (agora - marca) * 1000
                marca = agora

            try:
                self._mudar_estado(Estado.LENDO)
                stats = self._ler_com_tentativas()
                _marcar("leitura")

                if not stats:
                    self.logar("OCR não leu nenhum status. Parando automação.")
                    tocar_som_alerta()
                    self._mudar_estado(Estado.ERRO)
                    break

                self._mudar_estado(Estado.CONFIRMANDO)
                confirmados = self.estabilizador.registrar(stats)
                _marcar("confirmar")

                if not confirmados:
                    self.logar("Aguardando confirmação (2ª leitura consistente) dos valores.")
                    self._esperar(0.2)
                    continue

                self._mudar_estado(Estado.DECIDINDO)
                indice_etapa = decisao.determinar_etapa(self.etapas, confirmados)
                atributos_etapa = self.etapas[indice_etapa - 1].atributos
                meta = decisao.meta_dict(atributos_etapa)
                resultado = comparador.comparar_meta(meta, confirmados)
                _marcar("decidir")

                self.logar(f"--- Etapa {indice_etapa}/{len(self.etapas)} ---")
                self.logar(comparador.formatar_resultado(resultado))
                self.on_estado(etapa=indice_etapa, atual=confirmados, resultado=resultado)

                if not comparador.tem_falta(resultado):
                    if indice_etapa >= len(self.etapas):
                        self.logar("Todas as etapas concluídas!")
                        tocar_som_sucesso()
                        self._mudar_estado(Estado.CONCLUIDO)
                        self._finalizar_com_exo()
                        break
                    ciclos_sem_progresso = 0
                    self._esperar(0.2)
                    continue

                runa = decisao.escolher_runa(atributos_etapa, confirmados)

                if not runa:
                    ciclos_sem_progresso += 1
                    self.logar(
                        "Há atributos em falta na meta, mas nenhum tem valor confirmado "
                        "em falta ainda (aguardando mais leituras)."
                    )
                    if ciclos_sem_progresso >= TENTATIVAS_SEM_DECISAO:
                        self.logar(
                            f"Sem progresso após {TENTATIVAS_SEM_DECISAO} ciclos. Parando."
                        )
                        tocar_som_alerta()
                        self._mudar_estado(Estado.ERRO)
                        break
                    self._esperar(0.3)
                    continue

                ciclos_sem_progresso = 0
                self._mudar_estado(Estado.CLICANDO)
                self.logar(f"Runa escolhida: {runa}")

                coordenada = actuator.clicar_runa(runa, self.estabilizador)
                if coordenada is None:
                    self.logar("Não foi possível achar a coordenada da runa.")
                    tocar_som_alerta()
                    self._mudar_estado(Estado.ERRO)
                    break

                x, y = coordenada
                self.logar(f"Clique em: {x}, {y}")
                _marcar("clicar")

                # O valor desse atributo vai mudar por causa do clique -- reseta
                # o histórico dele pra não comparar com leituras de antes.
                _, chave_atributo = actuator.separar_runa(runa)
                self.estabilizador.reset(chave_atributo)

                self._esperar(0.2)
            finally:
                if self.medir_tempo and tempos_ciclo:
                    partes = " | ".join(f"{nome}: {ms:.0f}ms" for nome, ms in tempos_ciclo.items())
                    total = sum(tempos_ciclo.values())
                    self.logar(f"[tempo ciclo] {partes} | TOTAL (sem espera): {total:.0f}ms")

        self.logar("Automação encerrada.")

    def _finalizar_com_exo(self) -> None:
        if not self.exo_habilitado:
            return

        if not self.exo_tipo:
            self.logar("EXO marcado, mas nenhum tipo selecionado. Pulando.")
            tocar_som_alerta()
            return

        self.logar(f"Aplicando EXO: {self.exo_tipo}")
        try:
            aplicado = actuator.aplicar_exo(self.exo_tipo)
        except Exception as erro:
            self.logar(f"Falha ao aplicar EXO: {erro}")
            tocar_som_alerta()
            return

        if aplicado:
            self.logar("EXO aplicado.")
        else:
            self.logar(f"Tipo de EXO desconhecido: {self.exo_tipo}")
            tocar_som_alerta()
