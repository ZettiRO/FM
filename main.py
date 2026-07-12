"""
Ponto de entrada. A montagem da interface e o fiar dos módulos
(perfil, pipeline de OCR, orchestrator) fica em ui/app.py.
"""

from ui.app import App


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
