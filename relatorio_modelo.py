# Autor(es): Célio Henrique Bacelar de Souza, Alex, Erick Carvalhal e João Vitor | Turma: DS 105039 | Data: 16/12/2026
"""Modelo compartilhado de relatórios. Apenas este módulo grava arquivos."""

from datetime import datetime
import json
import os

from config import EMPRESA


def criar_cabecalho(modulo, titulo, autores):
    """Monta os metadados comuns dos relatórios."""
    return {
        "empresa": EMPRESA,
        "modulo": modulo,
        "titulo": titulo,
        "gerado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "autores": list(autores),
    }


def _caminho_relatorio(cabecalho, extensao):
    """Cria a pasta e monta o nome padrão do arquivo."""
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "relatorios")
    os.makedirs(pasta, exist_ok=True)
    data = datetime.strptime(cabecalho["gerado_em"], "%Y-%m-%d %H:%M:%S")
    nome = f'{cabecalho["modulo"]}_{data:%Y%m%d_%H%M%S}.{extensao}'
    return os.path.join(pasta, nome)


def gerar_txt(cabecalho, secoes):
    """Grava o TXT padronizado; retorna o caminho ou None em falha de gravação."""
    try:
        caminho = _caminho_relatorio(cabecalho, "txt")
        separador = "=" * 60
        titulo = f'{cabecalho["empresa"]} - RELATÓRIO {cabecalho["modulo"]} - {cabecalho["titulo"]}'.upper()
        data = datetime.strptime(cabecalho["gerado_em"], "%Y-%m-%d %H:%M:%S")
        autores = ", ".join(cabecalho["autores"])
        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write(f"{separador}\n{titulo}\n")
            arquivo.write(f"Gerado em: {data:%d/%m/%Y %H:%M:%S}   Autor(es): {autores}\n{separador}\n")
            for numero, secao in enumerate(secoes, start=1):
                arquivo.write(f'\n[{numero}] {secao["titulo"]}\n')
                for linha in secao["linhas"]:
                    arquivo.write(f"{linha}\n")
            arquivo.write(f"\n{separador}\n")
    except OSError as erro:
        print(f"Não foi possível gravar o relatório TXT: {erro}. Verifique a pasta e tente novamente.")
        return None
    else:
        return caminho


def gerar_json(cabecalho, dados, resumo):
    """Grava o JSON padronizado; retorna o caminho ou None em falha de gravação."""
    try:
        conteudo = dict(cabecalho)
        conteudo["dados"] = dados
        conteudo["resumo"] = resumo
        texto = json.dumps(conteudo, indent=4, ensure_ascii=False, allow_nan=False)
        caminho = _caminho_relatorio(cabecalho, "json")
        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto + "\n")
    except OSError as erro:
        print(f"Não foi possível gravar o relatório JSON: {erro}. Verifique a pasta e tente novamente.")
        return None
    else:
        return caminho


def salvar_relatorio(cabecalho, secoes, dados, resumo, formato):
    """Seleciona TXT ou JSON; formato inválido gera ValueError para o setor tratar."""
    if formato == "txt":
        return gerar_txt(cabecalho, secoes)
    if formato == "json":
        return gerar_json(cabecalho, dados, resumo)
    raise ValueError("Formato inválido. Escolha txt ou json.")
