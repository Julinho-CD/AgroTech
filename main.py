"""Entrada de conveniencia para executar o site AgroTech.

O prototipo antigo com chave de API hardcoded foi removido. Use este arquivo
apenas para iniciar a aplicacao Flask refatorada.
"""

from SITE.main import app


if __name__ == "__main__":
    app.run(debug=True)

