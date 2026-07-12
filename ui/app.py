"""
Interface gráfica da automação (CustomTkinter).

Cada aba = uma etapa do item. Dentro de cada aba, uma tabela editável de
características. F1 liga/desliga a automação. F2 mostra o texto bruto do
OCR + a interpretação linha a linha no log (debug).

Esta camada só monta a UI e conecta os botões aos módulos de baixo nível
(perfil_io, pipeline, orchestrator) -- não tem lógica de decisão nenhuma
aqui dentro.
"""

import copy
import threading
import tkinter.messagebox as messagebox
from tkinter import filedialog

import customtkinter as ctk
import keyboard

import ocr_reader
import parser
import pipeline
from catalogo_atributos import opcoes_atributos, tiers_disponiveis
from models import AtributoConfig, Etapa, Perfil
from orchestrator import MotorAutomacao
from perfil_io import carregar_perfil, novo_perfil, salvar_perfil

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

_OPCOES = opcoes_atributos()
_LABEL_POR_CHAVE = dict(_OPCOES)
_CHAVE_POR_LABEL = {label: chave for chave, label in _OPCOES}

_COR_INICIAR = "#2b8b4a"
_COR_INICIAR_HOVER = "#37a85c"
_COR_PARAR = "#8b2b2b"
_COR_PARAR_HOVER = "#a83a3a"


class LinhaAtributo(ctk.CTkFrame):
    """Uma linha editável da tabela: Característica | Alvo | PA | RA | remover."""

    def __init__(self, master, dados: dict, ao_remover):
        super().__init__(master, fg_color="transparent")
        self.ao_remover = ao_remover

        chave_inicial = dados.get("chave") or _OPCOES[0][0]

        self.combo_atributo = ctk.CTkComboBox(
            self, values=[label for _, label in _OPCOES], width=200,
            command=lambda _: self._atualizar_disponibilidade(),
        )
        self.combo_atributo.set(_LABEL_POR_CHAVE.get(chave_inicial, chave_inicial))
        self.combo_atributo.grid(row=0, column=0, padx=4, pady=3, sticky="w")

        self.entry_alvo = ctk.CTkEntry(self, width=55, justify="center")
        self.entry_alvo.insert(0, self._fmt(dados.get("alvo")))
        self.entry_alvo.grid(row=0, column=1, padx=(14, 4), pady=3)

        self.entry_pa_min = ctk.CTkEntry(self, width=45, justify="center")
        self.entry_pa_max = ctk.CTkEntry(self, width=45, justify="center")
        self.entry_pa_min.insert(0, self._fmt(dados.get("pa_min")))
        self.entry_pa_max.insert(0, self._fmt(dados.get("pa_max")))
        self.entry_pa_min.grid(row=0, column=2, padx=(14, 2), pady=3)
        ctk.CTkLabel(self, text="-", width=8).grid(row=0, column=3)
        self.entry_pa_max.grid(row=0, column=4, padx=(2, 4), pady=3)

        self.entry_ra_min = ctk.CTkEntry(self, width=45, justify="center")
        self.entry_ra_max = ctk.CTkEntry(self, width=45, justify="center")
        self.entry_ra_min.insert(0, self._fmt(dados.get("ra_min")))
        self.entry_ra_max.insert(0, self._fmt(dados.get("ra_max")))
        self.entry_ra_min.grid(row=0, column=5, padx=(14, 2), pady=3)
        ctk.CTkLabel(self, text="-", width=8).grid(row=0, column=6)
        self.entry_ra_max.grid(row=0, column=7, padx=(2, 4), pady=3)

        self.botao_remover = ctk.CTkButton(
            self, text="✕", width=28, fg_color=_COR_PARAR, hover_color=_COR_PARAR_HOVER,
            command=lambda: self.ao_remover(self),
        )
        self.botao_remover.grid(row=0, column=8, padx=(10, 4))

        self._atualizar_disponibilidade()

    @staticmethod
    def _fmt(valor) -> str:
        return "" if valor is None else str(valor)

    def _chave_atual(self) -> str:
        label = self.combo_atributo.get()
        return _CHAVE_POR_LABEL.get(label, label)

    def _atualizar_disponibilidade(self):
        tiers = tiers_disponiveis(self._chave_atual())
        estado_pa = "normal" if tiers >= 2 else "disabled"
        estado_ra = "normal" if tiers >= 3 else "disabled"

        for campo in (self.entry_pa_min, self.entry_pa_max):
            if estado_pa == "disabled":
                campo.configure(state="normal")
                campo.delete(0, "end")
            campo.configure(state=estado_pa)

        for campo in (self.entry_ra_min, self.entry_ra_max):
            if estado_ra == "disabled":
                campo.configure(state="normal")
                campo.delete(0, "end")
            campo.configure(state=estado_ra)

    @staticmethod
    def _ler_numero(entry):
        texto = entry.get().strip()
        if not texto:
            return None
        try:
            return int(texto)
        except ValueError:
            try:
                return float(texto)
            except ValueError:
                return None

    def para_dict(self) -> dict:
        return {
            "chave": self._chave_atual(),
            "alvo": self._ler_numero(self.entry_alvo) or 0,
            "pa_min": self._ler_numero(self.entry_pa_min),
            "pa_max": self._ler_numero(self.entry_pa_max),
            "ra_min": self._ler_numero(self.entry_ra_min),
            "ra_max": self._ler_numero(self.entry_ra_max),
        }


class TabelaEtapa(ctk.CTkScrollableFrame):
    """Tabela editável de características de uma etapa."""

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.linhas: list[LinhaAtributo] = []

        cabecalho = ctk.CTkFrame(self, fg_color="transparent")
        cabecalho.pack(fill="x", pady=(0, 6))

        titulos_larguras = [
            ("Característica", 200), ("Alvo", 55),
            ("Runa PA", 45), ("", 8), ("", 45),
            ("Runa RA", 45), ("", 8), ("", 45), ("", 28),
        ]
        for indice, (titulo, largura) in enumerate(titulos_larguras):
            ctk.CTkLabel(
                cabecalho, text=titulo, width=largura, font=ctk.CTkFont(weight="bold"),
            ).grid(row=0, column=indice, padx=4)

        self.container_linhas = ctk.CTkFrame(self, fg_color="transparent")
        self.container_linhas.pack(fill="x")

        ctk.CTkButton(
            self, text="+ Adicionar característica", command=self.adicionar_linha,
        ).pack(pady=8, anchor="w")

    def adicionar_linha(self, dados: dict | None = None):
        linha = LinhaAtributo(self.container_linhas, dados or {}, self.remover_linha)
        linha.pack(fill="x", pady=2)
        self.linhas.append(linha)

    def remover_linha(self, linha: LinhaAtributo):
        linha.destroy()
        self.linhas.remove(linha)

    def carregar(self, atributos: list[AtributoConfig]):
        for linha in list(self.linhas):
            self.remover_linha(linha)
        for atributo in atributos:
            self.adicionar_linha(atributo.to_dict())

    def para_lista(self) -> list[AtributoConfig]:
        return [AtributoConfig.from_dict(linha.para_dict()) for linha in self.linhas]


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Automação de Runas")
        self.geometry("920x680")
        self.minsize(760, 560)

        self.perfil: Perfil = novo_perfil()
        self.caminho_arquivo = None
        self.parar_evento = threading.Event()
        self.executando = False
        self.tabelas: dict[str, TabelaEtapa] = {}

        self._montar_topo()
        self._montar_abas()
        self._montar_rodape()
        self._recarregar_abas()

        keyboard.add_hotkey("f1", self.alternar_automacao)
        keyboard.add_hotkey("f2", self.debug_ocr)

        self.protocol("WM_DELETE_WINDOW", self._ao_fechar)

    # ---------- topo (arquivo / etapas) ----------
    def _montar_topo(self):
        topo = ctk.CTkFrame(self)
        topo.pack(fill="x", padx=10, pady=(10, 0))

        self.entry_nome_item = ctk.CTkEntry(topo, placeholder_text="Nome do item", width=240)
        self.entry_nome_item.insert(0, self.perfil.item)
        self.entry_nome_item.pack(side="left", padx=6, pady=8)

        ctk.CTkButton(topo, text="Abrir", width=80, command=self.abrir_perfil).pack(side="left", padx=4)
        ctk.CTkButton(topo, text="Salvar", width=80, command=self.salvar_perfil).pack(side="left", padx=4)
        ctk.CTkButton(topo, text="Salvar como...", width=120, command=self.salvar_perfil_como).pack(
            side="left", padx=4
        )

        ctk.CTkButton(topo, text="Remover etapa", width=120, fg_color=_COR_PARAR,
                      hover_color=_COR_PARAR_HOVER, command=self.remover_etapa_atual).pack(
            side="right", padx=(4, 6)
        )
        ctk.CTkButton(topo, text="+ Nova etapa", width=110, command=self.adicionar_etapa).pack(
            side="right", padx=4
        )

    # ---------- abas (etapas) ----------
    def _montar_abas(self):
        self.abas = ctk.CTkTabview(self)
        self.abas.pack(fill="both", expand=True, padx=10, pady=10)

    def _nome_aba(self, indice: int) -> str:
        return f"Etapa {indice + 1}"

    def _recarregar_abas(self):
        aba_selecionada = self.abas.get() if self.tabelas else None

        for nome in list(self.tabelas.keys()):
            self.abas.delete(nome)
        self.tabelas.clear()

        for indice, etapa in enumerate(self.perfil.etapas):
            nome = self._nome_aba(indice)
            self.abas.add(nome)
            tabela = TabelaEtapa(self.abas.tab(nome))
            tabela.pack(fill="both", expand=True)
            tabela.carregar(etapa.atributos)
            self.tabelas[nome] = tabela

        if aba_selecionada and aba_selecionada in self.tabelas:
            self.abas.set(aba_selecionada)

    def adicionar_etapa(self):
        self._sincronizar_perfil()

        if self.perfil.etapas:
            atributos_iniciais = copy.deepcopy(self.perfil.etapas[-1].atributos)
        else:
            atributos_iniciais = []

        self.perfil.etapas.append(Etapa(atributos=atributos_iniciais))
        self._recarregar_abas()
        self.abas.set(self._nome_aba(len(self.perfil.etapas) - 1))

    def remover_etapa_atual(self):
        if len(self.perfil.etapas) <= 1:
            messagebox.showwarning("Aviso", "Precisa ter pelo menos 1 etapa.")
            return

        self._sincronizar_perfil()
        indice = list(self.tabelas.keys()).index(self.abas.get())
        del self.perfil.etapas[indice]
        self._recarregar_abas()

    def _sincronizar_perfil(self):
        """Lê os valores das tabelas de volta pro self.perfil."""
        for indice, nome in enumerate(self.tabelas):
            self.perfil.etapas[indice].atributos = self.tabelas[nome].para_lista()
        self.perfil.item = self.entry_nome_item.get().strip() or "Item sem nome"

    # ---------- rodapé (controle + log) ----------
    def _montar_rodape(self):
        rodape = ctk.CTkFrame(self)
        rodape.pack(fill="x", padx=10, pady=(0, 6))

        self.botao_iniciar = ctk.CTkButton(
            rodape, text="Iniciar automação (F1)", fg_color=_COR_INICIAR,
            hover_color=_COR_INICIAR_HOVER, width=200, command=self.alternar_automacao,
        )
        self.botao_iniciar.pack(side="left", padx=6, pady=8)

        ctk.CTkButton(rodape, text="Debug OCR (F2)", width=140, command=self.debug_ocr).pack(
            side="left", padx=4
        )

        self.label_status = ctk.CTkLabel(rodape, text="Parado")
        self.label_status.pack(side="left", padx=14)

        self.checkbox_exo = ctk.CTkCheckBox(rodape, text="Aplicar EXO ao concluir")
        self.checkbox_exo.pack(side="left", padx=(20, 6))

        self.combo_exo = ctk.CTkOptionMenu(
            rodape, values=["PA", "PM", "Alcance", "Invocação"], width=110,
        )
        self.combo_exo.set("PA")
        self.combo_exo.pack(side="left", padx=4)

        self.checkbox_medir_tempo = ctk.CTkCheckBox(rodape, text="Mostrar tempos (debug)")
        self.checkbox_medir_tempo.pack(side="left", padx=(20, 6))

        self.caixa_log = ctk.CTkTextbox(self, height=140)
        self.caixa_log.pack(fill="x", padx=10, pady=(0, 10))
        self.caixa_log.configure(state="disabled")

    # ---------- arquivo ----------
    def abrir_perfil(self):
        caminho = filedialog.askopenfilename(title="Abrir item", filetypes=[("JSON", "*.json")])
        if not caminho:
            return

        try:
            perfil = carregar_perfil(caminho)
        except (OSError, ValueError) as erro:
            messagebox.showerror("Erro ao abrir", str(erro))
            return

        self.perfil = perfil
        self.caminho_arquivo = caminho
        self.entry_nome_item.delete(0, "end")
        self.entry_nome_item.insert(0, self.perfil.item)
        self._recarregar_abas()
        self._log(f"Perfil carregado: {caminho}")

    def salvar_perfil(self):
        if not self.caminho_arquivo:
            self.salvar_perfil_como()
            return

        self._sincronizar_perfil()
        salvar_perfil(self.caminho_arquivo, self.perfil)
        self._log("Perfil salvo.")

    def salvar_perfil_como(self):
        caminho = filedialog.asksaveasfilename(
            title="Salvar item", defaultextension=".json", filetypes=[("JSON", "*.json")],
        )
        if not caminho:
            return

        self.caminho_arquivo = caminho
        self.salvar_perfil()

    # ---------- log / status ----------
    def _log(self, texto: str):
        def _escrever():
            self.caixa_log.configure(state="normal")
            self.caixa_log.insert("end", texto + "\n")
            self.caixa_log.see("end")
            self.caixa_log.configure(state="disabled")

        self.after(0, _escrever)

    def _atualizar_status(self, etapa=None, atual=None, resultado=None, estado=None):
        if etapa is None:
            return
        total = len(self.perfil.etapas)
        texto = f"Rodando | Etapa {etapa}/{total}"
        self.after(0, lambda: self.label_status.configure(text=texto))

    # ---------- automação ----------
    def alternar_automacao(self):
        if self.executando:
            self._log("Parando automação...")
            self.parar_evento.set()
            return

        self._sincronizar_perfil()

        if not any(etapa.atributos for etapa in self.perfil.etapas):
            messagebox.showwarning(
                "Aviso", "Configure pelo menos uma característica antes de iniciar."
            )
            return

        self.executando = True
        self.parar_evento.clear()
        self.botao_iniciar.configure(
            text="Parar automação (F1)", fg_color=_COR_PARAR, hover_color=_COR_PARAR_HOVER
        )
        self._log("Automação iniciada.")

        medir_tempo = bool(self.checkbox_medir_tempo.get())
        # Quando o debug de tempo está ligado, a leitura passa a logar seu
        # próprio detalhamento interno (captura/OCR texto/OCR dígitos/parser).
        # O orchestrator continua chamando `ler_stats()` sem argumentos --
        # ele nunca fica sabendo que existe medição de tempo acontecendo.
        ler_stats = (
            (lambda: pipeline.ler_stats(logar=self._log)) if medir_tempo else pipeline.ler_stats
        )

        motor = MotorAutomacao(
            etapas=self.perfil.etapas,
            parar_evento=self.parar_evento,
            ler_stats=ler_stats,
            logar=self._log,
            on_estado=self._atualizar_status,
            exo_habilitado=bool(self.checkbox_exo.get()),
            exo_tipo=self.combo_exo.get(),
            medir_tempo=medir_tempo,
        )

        def _rodar():
            try:
                motor.rodar()
            finally:
                self.executando = False
                self.parar_evento.clear()
                self.after(0, self._resetar_botao_iniciar)

        threading.Thread(target=_rodar, daemon=True).start()

    def _resetar_botao_iniciar(self):
        self.botao_iniciar.configure(
            text="Iniciar automação (F1)", fg_color=_COR_INICIAR, hover_color=_COR_INICIAR_HOVER
        )
        self.label_status.configure(text="Parado")

    def debug_ocr(self):
        texto = ocr_reader.ler_texto_bruto()
        self._log("--- Debug OCR (texto bruto) ---")
        self._log(texto)

        linhas = ocr_reader.ler_linhas()
        self._log("--- Debug números (valor detectado vs. atributo resolvido) ---")
        if not linhas:
            self._log("(nenhuma linha reconhecida)")
            return

        for linha in linhas:
            texto_limpo = parser.limpar_linha(linha.texto)
            resultado_extracao = parser.extrair_numero_e_texto(texto_limpo)

            if resultado_extracao is None:
                self._log(f"'{linha.texto[:35]}' | não reconhecida (sem número + nome de atributo)")
                continue

            valor, texto_atributo, percentual = resultado_extracao
            chave = parser.get_chave_atributo(texto_atributo, percentual)
            sufixo = "%" if percentual else ""

            self._log(
                f"'{linha.texto[:35]}' | valor: {valor}{sufixo} | "
                f"atributo: {texto_atributo} -> chave: {chave or '??? (não mapeada)'}"
            )

    # ---------- encerramento ----------
    def _ao_fechar(self):
        self.parar_evento.set()
        self.destroy()
