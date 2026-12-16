# Autor: SEU NOME COMPLETO | Turma: PREENCHER | Data: 16/12/2026
"""Controle de produção e eficiência da Carangos S/A."""

import config as cfg
from utils import ler_inteiro, ler_opcao, formatar_percentual
from relatorio_modelo import criar_cabecalho, salvar_relatorio

AUTOR = "SEU NOME COMPLETO"


def calcular_capacidade_ideal(capacidade_mensal):
    """Calcula a capacidade ideal nos quatro períodos."""

    diaria = capacidade_mensal / cfg.DIAS_MES

    return {
        "dia": diaria,
        "semana": diaria * cfg.DIAS_SEMANA,
        "mes": capacidade_mensal,
        "ano": capacidade_mensal * cfg.MESES_ANO
    }


def cadastrar_producao():
    """Recebe os 18 lançamentos e confirma valores acima da capacidade."""

    producao = {}

    for turno in cfg.TURNOS:

        producao[turno] = []

        limite = calcular_capacidade_ideal(
            cfg.CAPACIDADE_MENSAL_POR_TURNO[turno]
        )["dia"]

        print(f"\nTurno: {turno}")

        for dia in cfg.DIAS_OPERACAO:

            while True:

                quantidade = ler_inteiro(
                    f"{dia}: ",
                    minimo=0
                )

                if quantidade > limite:

                    print(
                        f"Aviso: acima da capacidade diária "
                        f"de {limite:.0f} veículos."
                    )

                    if ler_opcao(
                            "Confirmar (S/N)? ",
                            ("S", "N")
                    ) == "N":
                        continue

                producao[turno].append(quantidade)
                break

    return producao


def calcular_media(total_semanal):
    """Calcula a média diária a partir da produção semanal."""

    return total_semanal / cfg.DIAS_SEMANA


def calcular_eficiencia(real, ideal):
    """Calcula o percentual de eficiência sem limitar a 100%."""

    try:
        return real / ideal * 100

    except ZeroDivisionError:
        print(
            "Capacidade ideal igual a zero. "
            "Verifique o config.py."
        )
        return None


def classificar_eficiencia(eficiencia):
    """Classifica o percentual conforme as metas da fábrica."""

    if eficiencia is None:
        return "Indisponível"

    if eficiencia >= cfg.EFICIENCIA_EXCELENTE:
        return "Excelente"

    if eficiencia >= cfg.EFICIENCIA_ADEQUADA:
        return "Adequada"

    return "Abaixo da meta"


def calcular_indicadores(total_semanal, capacidade_mensal):
    """Calcula os indicadores de um turno ou da produção geral."""

    media = calcular_media(total_semanal)

    mensal = media * cfg.DIAS_MES

    anual = mensal * cfg.MESES_ANO

    ideal = calcular_capacidade_ideal(capacidade_mensal)

    eficiencia = calcular_eficiencia(
        mensal,
        ideal["mes"]
    )

    return {
        "total_semanal": total_semanal,
        "media_diaria": media,
        "projecao_mensal": mensal,
        "projecao_anual": anual,
        "ideal": ideal,
        "participacao_ideal": capacidade_mensal / cfg.CAPACIDADE_TOTAL_MENSAL * 100,
        "diferenca_mensal": ideal["mes"] - mensal,
        "eficiencia": eficiencia,
        "classificacao": classificar_eficiencia(eficiencia)
    }


def calcular_resultados(producao):
    """Calcula os resultados por turno e o total geral."""

    indicadores = {}

    total_geral = 0

    for turno in cfg.TURNOS:

        total = sum(producao[turno])

        indicadores[turno] = calcular_indicadores(
            total,
            cfg.CAPACIDADE_MENSAL_POR_TURNO[turno]
        )

        total_geral += total

    geral = calcular_indicadores(
        total_geral,
        cfg.CAPACIDADE_TOTAL_MENSAL
    )

    indicadores["geral"] = geral

    return {
        "producao": producao,
        "indicadores": indicadores,
        "producao_diaria_media": geral["media_diaria"],
        "producao_mensal_real": geral["projecao_mensal"]
    }


def montar_secoes(dados):
    """Organiza o conteúdo comum da tela e do relatório TXT."""

    linhas_semana = [
        "Turno | " + " | ".join(cfg.DIAS_OPERACAO)
    ]

    linhas_resultados = []

    for turno in cfg.TURNOS:

        valores = dados["producao"][turno]

        linhas_semana.append(
            turno + " | " + " | ".join(map(str, valores))
        )

    for turno, resultado in dados["indicadores"].items():

        ideal = resultado["ideal"]

        percentual = resultado["eficiencia"]

        eficiencia = (
            "Indisponível"
            if percentual is None
            else formatar_percentual(percentual)
        )

        linhas_resultados.extend([

            f"--- {turno.upper()} ---",

            f"Participação na capacidade total: "
            f"{formatar_percentual(resultado['participacao_ideal'])}",

            f"Semana: {resultado['total_semanal']} | "
            f"Ideal: {ideal['semana']:.0f}",

            f"Média diária: {resultado['media_diaria']:.2f} | "
            f"Ideal: {ideal['dia']:.0f}",

            f"Projeção mensal: {resultado['projecao_mensal']:.2f} | "
            f"Ideal: {ideal['mes']:.0f}",

            f"Projeção anual: {resultado['projecao_anual']:.2f} | "
            f"Ideal: {ideal['ano']:.0f}",

            f"Diferença mensal: {resultado['diferenca_mensal']:.2f} "
            f"veículos (negativa = excedente)",

            f"Eficiência: {eficiencia} - "
            f"{resultado['classificacao']}"

        ])

    ganho = (
            cfg.CAPACIDADE_TOTAL_MENSAL
            - cfg.CAPACIDADE_DOIS_TURNOS
    )

    return [

        {
            "titulo": "PRODUÇÃO DA SEMANA",
            "linhas": linhas_semana
        },

        {
            "titulo": "PRODUÇÃO REAL X CAPACIDADE IDEAL",
            "linhas": linhas_resultados
        },

        {
            "titulo": "SIMULAÇÃO 2 X 3 TURNOS",
            "linhas": [

                f"2 turnos: "
                f"{cfg.CAPACIDADE_DOIS_TURNOS:.0f} veículos/mês",

                f"3 turnos: "
                f"{cfg.CAPACIDADE_TOTAL_MENSAL:.0f} veículos/mês",

                f"Ganho: +{ganho:.0f} veículos/mês "
                f"(+{formatar_percentual(cfg.PERCENTUAL_TERCEIRO_TURNO * 100)})"

            ]
        }

    ]


def exibir_resultados(dados):
    """Exibe os indicadores e a simulação no terminal."""

    for secao in montar_secoes(dados):

        print(f"\n{secao['titulo']}")

        for linha in secao["linhas"]:
            print(linha)


def gerar_relatorio_operacional(dados, formato):
    """Envia os dados ao modelo de relatório e trata formato inválido."""

    if not dados:
        print("Cadastre a produção antes de gerar um relatório.")
        return None

    try:

        cabecalho = criar_cabecalho(
            "operacional",
            "Produção semanal",
            [AUTOR]
        )

        resumo = dict(dados["indicadores"]["geral"])

        resumo["por_turno"] = dados["indicadores"]

        resumo["simulacao"] = {
            "dois_turnos": cfg.CAPACIDADE_DOIS_TURNOS,
            "tres_turnos": cfg.CAPACIDADE_TOTAL_MENSAL,
            "ganho_veiculos": (
                    cfg.CAPACIDADE_TOTAL_MENSAL
                    - cfg.CAPACIDADE_DOIS_TURNOS
            ),
            "ganho_percentual": (
                    cfg.PERCENTUAL_TERCEIRO_TURNO * 100
            )
        }

        caminho = salvar_relatorio(
            cabecalho,
            montar_secoes(dados),
            dados["producao"],
            resumo,
            formato
        )

    except ValueError as erro:

        print(f"Não foi possível gerar o relatório: {erro}")
        return None

    if caminho is not None:
        print(f"Relatório salvo: {caminho}")

    return caminho


def executar(dados_sistema):
    """Coordena o menu do setor e devolve os resultados ao main.py."""

    dados = dados_sistema.get("operacional", {})

    while True:

        print("\n===== OPERACIONAL =====")
        print("1 - Cadastrar produção")
        print("2 - Exibir resultados e simulação")
        print("3 - Gerar relatório (1-TXT / 2-JSON)")
        print("0 - Voltar ao menu principal")

        opcao = ler_opcao(
            "Escolha: ",
            ("1", "2", "3", "0")
        )

        match opcao:

            case "1":

                producao = cadastrar_producao()

                dados = calcular_resultados(producao)

                exibir_resultados(dados)

            case "2":

                if dados:
                    exibir_resultados(dados)

                else:
                    print("Cadastre a produção primeiro.")

            case "3":

                if dados:

                    formato = ler_opcao(
                        "1-TXT / 2-JSON: ",
                        ("1", "2")
                    )

                    gerar_relatorio_operacional(
                        dados,
                        "txt" if formato == "1" else "json"
                    )

                else:
                    print("Cadastre a produção primeiro.")

            case "0":

                return dados if dados else None


if __name__ == "__main__":

    try:
        executar({})

    except (KeyboardInterrupt, EOFError):
        print("\nOperacional encerrado.")