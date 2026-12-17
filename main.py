# Autor(es): Célio Henrique Bacelar de Souza, Alex, Erick Carvalhal e João Vitor | Turma: DS 105039 | Data: 16/12/2026
"""Ponto de entrada e integração dos setores da Carangos S/A."""

import sys

import operacional
import estoque
import financeiro
import rh
from utils import ler_opcao


def exibir_menu():
    """Exibe as opções do sistema."""
    print("\n========== CARANGOS S/A ==========")
    print("1 - Operacional")
    print("2 - Estoque")
    print("3 - Financeiro")
    print("4 - Recursos Humanos")
    print("0 - Sair")


def main():
    """Controla o menu e mantém os dados dos setores durante a execução."""
    dados_sistema = {
        "operacional": {},
        "estoque": {},
        "financeiro": {},
        "rh": {},
    }
    try:
        while True:
            exibir_menu()
            opcao = ler_opcao("Escolha uma opção: ", ("1", "2", "3", "4", "0"))
            if opcao == "0":
                print("Sistema encerrado.")
                break

            match opcao:
                case "1":
                    setor = "operacional"
                    resultado = operacional.executar(dados_sistema)
                case "2":
                    setor = "estoque"
                    resultado = estoque.executar(dados_sistema)
                case "3":
                    setor = "financeiro"
                    resultado = financeiro.executar(dados_sistema)
                case "4":
                    setor = "rh"
                    resultado = rh.executar(dados_sistema)

            # None indica que o setor saiu sem entregar novos resultados.
            if resultado is not None:
                dados_sistema[setor] = resultado
    except (KeyboardInterrupt, EOFError):
        print("\nEntrada interrompida. Encerrando o sistema com segurança.")
    finally:
        print("Obrigado por utilizar a Carangos S/A.")


if __name__ == "__main__":
    if "--gui" in sys.argv[1:]:
        from front import iniciar_frontend

        iniciar_frontend()
    else:
        main()
