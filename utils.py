# Autor(es): Célio Henrique Bacelar de Souza, Alex, Erick Carvalhal e João Vitor | Turma: DS 105039 | Data: 16/12/2026
"""Ferramentas compartilhadas para entrada e apresentação de dados."""

from datetime import datetime, date
import math
import re


def ler_inteiro(mensagem, minimo=None, maximo=None):
    """Lê um inteiro dentro dos limites inclusivos informados."""
    while True:
        try:
            valor = int(input(mensagem))
            if minimo is not None and valor < minimo:
                raise ValueError(f"o valor deve ser maior ou igual a {minimo}")
            if maximo is not None and valor > maximo:
                raise ValueError(f"o valor deve ser menor ou igual a {maximo}")
            return valor
        except ValueError as erro:
            print(f"Entrada inválida: {erro}. Digite um número inteiro e tente novamente.")


def ler_float(mensagem, minimo=None, maximo=None):
    """Lê um decimal finito; aceita vírgula ou ponto, sem separador de milhares."""
    while True:
        try:
            valor = float(input(mensagem).strip().replace(",", "."))
            if not math.isfinite(valor):
                raise ValueError("digite um número finito")
            if minimo is not None and valor < minimo:
                raise ValueError(f"o valor deve ser maior ou igual a {minimo}")
            if maximo is not None and valor > maximo:
                raise ValueError(f"o valor deve ser menor ou igual a {maximo}")
            return valor
        except ValueError as erro:
            print(f"Entrada inválida: {erro}. Digite um número válido e tente novamente.")


def ler_texto(mensagem):
    """Lê texto não vazio e remove espaços nas extremidades."""
    while True:
        try:
            valor = input(mensagem).strip()
            if not valor:
                raise ValueError("o texto não pode estar vazio")
            return valor
        except ValueError as erro:
            print(f"Entrada inválida: {erro}. Tente novamente.")


def ler_data(mensagem):
    """Lê uma data válida não futura e retorna uma string DD/MM/AAAA."""
    while True:
        try:
            texto = input(mensagem).strip()
            if not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", texto):
                raise ValueError("use DD/MM/AAAA")
            valor = datetime.strptime(texto, "%d/%m/%Y").date()
            if valor > date.today():
                raise ValueError("a data não pode ser futura")
            return texto
        except ValueError as erro:
            print(f"Data inválida: {erro}. Tente novamente.")


def ler_opcao(mensagem, opcoes):
    """Lê uma opção e retorna a opção canônica como string."""
    permitidas = {str(opcao).strip().casefold(): str(opcao) for opcao in opcoes}
    while True:
        try:
            entrada = input(mensagem).strip().casefold()
            if entrada not in permitidas:
                raise ValueError("escolha uma das opções: " + ", ".join(permitidas.values()))
            return permitidas[entrada]
        except ValueError as erro:
            print(f"Opção inválida: {erro}. Tente novamente.")


def formatar_moeda(valor):
    """Retorna o valor monetário como texto no padrão brasileiro."""
    return "R$ " + f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def formatar_percentual(valor):
    """Formata um percentual na escala 0 a 100 com duas casas decimais."""
    return f"{valor:.2f}%".replace(".", ",")
