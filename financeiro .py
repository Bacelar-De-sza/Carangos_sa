# Autor(es): preencher nome do integrante de Financeiro | Turma: preencher | Data: 16/12/2026
"""Módulo 3 - Custos e lucratividade da Carangos S/A."""

import math
from copy import deepcopy
import config
import utils
import relatorio_modelo
from utils import formatar_moeda as moeda

AUTORES = ["Nome do integrante de Financeiro"]  # Preencher com o nome real do autor.

# Nomes dos meses são rótulos de apresentação. As regras numéricas
# (capacidade, acréscimo de lucro e quantidade de meses) vêm de config.py.
MESES_NOMES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)


def selecionar_mes():
    """Exibe os meses do ano e retorna o nome do mês escolhido."""
    print("\n--- SELECIONE O MÊS DE REFERÊNCIA ---")
    meses = {str(num): nome for num, nome in enumerate(MESES_NOMES, 1)}
    for num, nome in meses.items():
        print(f"{num:>2} - {nome}")
    escolha = utils.ler_opcao("Número do mês (1 a 12): ", list(meses))
    print(f"Mês selecionado: {meses[escolha]}")
    return meses[escolha]


def obter_dado_integrado(dados_sistema, setor, chave, rotulo, pergunta, em_reais=False):
    """Obtém o retorno de outro setor ou solicita o valor manualmente."""
    valor = dados_sistema.get(setor, {}).get(chave)
    # None significa dado indisponível; zero é um dado válido.
    if (
        isinstance(valor, (int, float))
        and not isinstance(valor, bool)
        and math.isfinite(valor)
        and valor >= 0
    ):
        exibicao = moeda(valor) if em_reais else f"{valor:.2f} veículos/mês"
        print(f"\n{rotulo} recebido do sistema: {exibicao}")
        return float(valor)

    print(f"\n{rotulo} não está disponível. Informe manualmente.")
    return utils.ler_float(pergunta, minimo=0.0)


def obter_salarios(dados_sistema):
    """Solicita salários mensais; permite usar, opcionalmente, a folha bruta do RH."""
    folha_bruta = dados_sistema.get("rh", {}).get("total_folha_bruta")
    if (
        isinstance(folha_bruta, (int, float))
        and not isinstance(folha_bruta, bool)
        and math.isfinite(folha_bruta)
        and folha_bruta >= 0
    ):
        print(f"Folha bruta informada pelo RH: {moeda(folha_bruta)}.")
        print("Use esse valor apenas se ele representar a despesa salarial deste mês.")
        if utils.ler_opcao("Usar a folha bruta do RH? (S/N): ", ["S", "N"]) == "S":
            return float(folha_bruta)
    return utils.ler_float("Despesa mensal com Salários (R$): ", minimo=0.0)


def ler_dados_financeiros(dados_sistema):
    """Solicita despesas fixas e recebe os dados de Operacional e Estoque."""
    mes = selecionar_mes()
    print(f"\n--- DESPESAS FIXAS E IMPOSTOS ({mes.upper()}) ---")
    agua = utils.ler_float("Despesa mensal com Água (R$): ", minimo=0.0)
    luz = utils.ler_float("Despesa mensal com Luz (R$): ", minimo=0.0)
    salarios = obter_salarios(dados_sistema)
    impostos = utils.ler_float("Despesa mensal com Impostos (R$): ", minimo=0.0)

    print("\n--- INTEGRAÇÃO COM OPERACIONAL E ESTOQUE ---")
    insumos = obter_dado_integrado(
        dados_sistema, "estoque", "custo_insumos_veiculo",
        "Custo de insumos/veículo (Estoque)", "Custo de insumos por veículo (R$): ",
        em_reais=True,
    )
    producao = obter_dado_integrado(
        dados_sistema, "operacional", "producao_mensal_real",
        "Produção mensal real (Operacional)", "Produção mensal real (veículos/mês): ",
    )
    return {
        "mes_referencia": mes,
        "agua": agua,
        "luz": luz,
        "salarios": salarios,
        "impostos": impostos,
        "custo_insumos_veiculo": insumos,
        "producao_mensal_real": producao,
    }


def alterar_dados_financeiros(entradas, dados_sistema):
    """Permite editar entradas e atualizar os dados integrados sem redigitar tudo."""
    entradas = dict(entradas)
    campos = {
        "2": ("agua", "Água (R$): "),
        "3": ("luz", "Luz (R$): "),
        "5": ("impostos", "Impostos (R$): "),
    }
    while True:
        print(f"\n1 - Mês: {entradas['mes_referencia']}")
        print(f"2 - Água: {moeda(entradas['agua'])}")
        print(f"3 - Luz: {moeda(entradas['luz'])}")
        print(f"4 - Salários: {moeda(entradas['salarios'])}")
        print(f"5 - Impostos: {moeda(entradas['impostos'])}")
        print(f"6 - Insumos/veículo: {moeda(entradas['custo_insumos_veiculo'])}")
        print(f"7 - Produção mensal: {entradas['producao_mensal_real']:.2f} veículos")
        print("0 - Concluir")
        opcao = utils.ler_opcao("Qual campo alterar? ", ["0", "1", "2", "3", "4", "5", "6", "7"])
        if opcao == "0":
            return entradas
        if opcao == "1":
            entradas["mes_referencia"] = selecionar_mes()
        elif opcao == "4":
            entradas["salarios"] = obter_salarios(dados_sistema)
        elif opcao == "6":
            entradas["custo_insumos_veiculo"] = obter_dado_integrado(
                dados_sistema, "estoque", "custo_insumos_veiculo",
                "Custo de insumos/veículo (Estoque)", "Insumos/veículo (R$): ", True,
            )
        elif opcao == "7":
            entradas["producao_mensal_real"] = obter_dado_integrado(
                dados_sistema, "operacional", "producao_mensal_real",
                "Produção mensal real (Operacional)", "Produção mensal (veículos): ",
            )
        else:
            chave, pergunta = campos[opcao]
            entradas[chave] = utils.ler_float(pergunta, minimo=0.0)


def calcular_financeiro(entradas):
    """Calcula custos, preço de venda, lucro, projeções e ponto de equilíbrio."""
    # Validação adicional para chamadas diretas das funções.
    campos_numericos = (
        "agua", "luz", "salarios", "impostos",
        "custo_insumos_veiculo", "producao_mensal_real",
    )
    for campo in campos_numericos:
        valor = entradas[campo]
        if not isinstance(valor, (int, float)) or not math.isfinite(valor) or valor < 0:
            raise ValueError(f"{campo} deve ser um número finito maior ou igual a zero")

    margem = config.PERCENTUAL_LUCRO
    capacidade = config.CAPACIDADE_TOTAL_MENSAL
    fixas = float(entradas["agua"] + entradas["luz"] + entradas["salarios"] + entradas["impostos"])
    insumos = float(entradas["custo_insumos_veiculo"])
    producao = float(entradas["producao_mensal_real"])

    # Custo fixo por veículo na capacidade ideal + insumos por veículo.
    try:
        custo_ideal = fixas / capacidade + insumos
    except ZeroDivisionError:
        raise ValueError("a capacidade mensal ideal não pode ser zero; verifique config.py") from None
    # O enunciado exige acréscimo de 50% sobre o custo, não margem sobre a receita.
    preco_venda = custo_ideal * (1 + margem)

    # Quando a produção é zero, o custo unitário real é indefinido, não R$ 0.
    try:
        custo_real = fixas / producao + insumos
        diferenca = custo_real - custo_ideal
    except ZeroDivisionError:
        custo_real = None
        diferenca = None

    receita_mes = preco_venda * producao
    custo_mes = fixas + insumos * producao
    lucro_mes = receita_mes - custo_mes

    # Quantidade mínima inteira para cobrir as despesas fixas.
    contribuicao = preco_venda - insumos
    if fixas == 0:
        ponto_eq = 0
    else:
        try:
            ponto_eq = math.ceil(fixas / contribuicao) if contribuicao > 0 else None
        except ZeroDivisionError:
            ponto_eq = None

    ociosidade = max(0.0, (capacidade - producao) / capacidade * 100.0)
    status = "PREJUÍZO" if lucro_mes < 0 else ("LUCRO" if lucro_mes > 0 else "EQUILÍBRIO")
    return {
        "mes_referencia": entradas["mes_referencia"],
        "margem_aplicada": margem,
        "acrescimo_percentual": margem * 100,
        "capacidade_ideal_mensal": capacidade,
        "despesas_fixas": fixas,
        "custo_insumos_veiculo": insumos,
        "producao_mensal_real": producao,
        "custo_unit_ideal": custo_ideal,
        "preco_venda": preco_venda,
        "custo_unit_real": custo_real,
        "encarecimento_unitario": diferenca,
        "receita_mensal": receita_mes,
        "custo_total_mensal": custo_mes,
        "lucro_mensal": lucro_mes,
        "receita_anual": receita_mes * config.MESES_ANO,
        "custo_total_anual": custo_mes * config.MESES_ANO,
        "lucro_anual": lucro_mes * config.MESES_ANO,
        "status": status,
        "ponto_equilibrio": ponto_eq,
        "ociosidade_pct": ociosidade,
        "margem_seguranca_un": producao - ponto_eq if ponto_eq is not None else None,
    }


def linhas_custos(res):
    """Formata custos unitários, impacto da produção e ponto de equilíbrio."""
    linhas = [
        f"Capacidade ideal: {res['capacidade_ideal_mensal']:.0f} veículos/mês",
        f"Produção mensal real: {res['producao_mensal_real']:.2f} veículos",
        f"Custo unitário ideal: {moeda(res['custo_unit_ideal'])}",
        f"Preço de venda (+{utils.formatar_percentual(res['acrescimo_percentual'])}): {moeda(res['preco_venda'])}",
    ]
    if res["custo_unit_real"] is None:
        linhas.append("Produção igual a zero: custo unitário real e encarecimento indisponíveis.")
    else:
        diferenca = res["encarecimento_unitario"]
        linhas.append(f"Custo unitário real: {moeda(res['custo_unit_real'])}")
        if diferenca > 0:
            linhas.append(f"Impacto da baixa produção: encarece {moeda(diferenca)} por veículo.")
        elif diferenca < 0:
            linhas.append(f"Ganho de escala: reduz {moeda(abs(diferenca))} por veículo.")
        else:
            linhas.append("Encarecimento por veículo: R$ 0,00")

    if res["ponto_equilibrio"] is None:
        linhas.append("Ponto de equilíbrio indisponível: margem de contribuição insuficiente.")
    else:
        linhas.append(f"Ponto de equilíbrio: {res['ponto_equilibrio']} veículos/mês")
        linhas.append(f"Margem de segurança: {res['margem_seguranca_un']:+.2f} veículos")
    linhas.append(f"Ociosidade: {utils.formatar_percentual(res['ociosidade_pct'])}")
    return linhas


def linhas_resultado(res):
    """Formata receita, custo e lucro mensal e anual para tela e relatório."""
    return [
        f"Receita mensal: {moeda(res['receita_mensal'])}",
        f"Custo total mensal: {moeda(res['custo_total_mensal'])}",
        f"Lucro bruto mensal ({res['status']}): {moeda(res['lucro_mensal'])}",
        f"Receita anual projetada: {moeda(res['receita_anual'])}",
        f"Custo total anual projetado: {moeda(res['custo_total_anual'])}",
        f"Lucro bruto anual projetado ({res['status']}): {moeda(res['lucro_anual'])}",
    ]


def montar_secoes_financeiro(entradas, resultados):
    """Organiza os dados de entrada e indicadores no layout padronizado."""
    return [
        {"titulo": "DESPESAS FIXAS E INSUMOS", "linhas": [
            f"Mês de referência: {entradas['mes_referencia']}",
            f"Água: {moeda(entradas['agua'])}",
            f"Luz: {moeda(entradas['luz'])}",
            f"Salários: {moeda(entradas['salarios'])}",
            f"Impostos: {moeda(entradas['impostos'])}",
            f"Total de despesas fixas: {moeda(resultados['despesas_fixas'])}",
            f"Insumos por veículo: {moeda(resultados['custo_insumos_veiculo'])}",
        ]},
        {"titulo": "CUSTOS UNITÁRIOS E PREÇO DE VENDA", "linhas": linhas_custos(resultados)},
        {"titulo": "RESULTADO MENSAL E PROJEÇÃO ANUAL", "linhas": linhas_resultado(resultados)},
    ]


def exibir_resumo_financeiro(res, entradas=None):
    """Exibe os indicadores financeiros no terminal."""
    print(f"\n--- RESUMO FINANCEIRO ({res['mes_referencia'].upper()}) ---")
    if entradas is not None:
        secoes = montar_secoes_financeiro(entradas, res)
    else:
        secoes = [
            {"titulo": "DESPESAS FIXAS", "linhas": [f"Total: {moeda(res['despesas_fixas'])}"]},
            {"titulo": "CUSTOS UNITÁRIOS", "linhas": linhas_custos(res)},
            {"titulo": "RESULTADOS", "linhas": linhas_resultado(res)},
        ]
    for secao in secoes:
        print(f"\n{secao['titulo']}")
        for linha in secao["linhas"]:
            print(linha)


def exibir_historico_anual(dados_financeiro):
    """Consolida apenas os meses cadastrados, sem confundir com a projeção anual."""
    historico = dados_financeiro.get("historico_financeiro", {})
    if not historico:
        print("\nNenhum mês registrado ainda. Use a opção 1 primeiro.")
        return

    print("\n=== FECHAMENTO ANUAL CONSOLIDADO (JANEIRO A DEZEMBRO) ===")
    receita = custo = lucro = 0.0
    quantidade = 0
    for mes in MESES_NOMES:
        if mes in historico:
            r = historico[mes]["resultados"]
            receita += r["receita_mensal"]
            custo += r["custo_total_mensal"]
            lucro += r["lucro_mensal"]
            quantidade += 1
            print(f"{mes:<10} | {r['producao_mensal_real']:>8.2f} un. | {r['status']:<10} | {moeda(r['lucro_mensal'])}")
        else:
            print(f"{mes:<10} | [Não lançado]")
    status = "PREJUÍZO" if lucro < 0 else ("LUCRO" if lucro > 0 else "EQUILÍBRIO")
    print("-" * 60)
    print(f"Meses lançados: {quantidade}/{config.MESES_ANO}")
    print(f"Receita acumulada: {moeda(receita)}")
    print(f"Custo acumulado: {moeda(custo)}")
    print(f"Saldo acumulado ({status}): {moeda(lucro)}")


def gerar_relatorio_financeiro(dados, formato):
    """Usa somente o modelo compartilhado para exportar TXT ou JSON."""
    if not dados or not dados.get("resultados"):
        print("Calcule os resultados financeiros antes de gerar o relatório.")
        return None
    entradas = dados["entradas"]
    resultados = dados["resultados"]
    cabecalho = relatorio_modelo.criar_cabecalho(
        "financeiro", f"Custos e lucratividade - {entradas['mes_referencia']}", AUTORES
    )
    try:
        # JSON mantém números como números, sem R$ nem arredondamento prévio.
        # None representa custo unitário indisponível (null no JSON).
        caminho = relatorio_modelo.salvar_relatorio(
            cabecalho, montar_secoes_financeiro(entradas, resultados),
            entradas, resultados, formato
        )
    except ValueError as erro:
        print(f"Não foi possível gerar o relatório: {erro}")
        return None
    else:
        if caminho is not None:
            print(f"Relatório exportado em: {caminho}")
        return caminho


def salvar_no_setor(dados_financeiro, entradas, resultados):
    """Monta o retorno do Financeiro e atualiza seu histórico local em memória."""
    historico = dict(dados_financeiro.get("historico_financeiro", {}))
    mes = entradas["mes_referencia"]
    if mes in historico:
        print(f"Lançamento de {mes} atualizado.")
    historico[mes] = {"entradas": dict(entradas), "resultados": dict(resultados)}
    return {
        "entradas": dict(entradas),
        "resultados": dict(resultados),
        "historico_financeiro": historico,
        # Chaves de acesso direto para os indicadores do painel front.py.
        "preco_venda_veiculo": resultados["preco_venda"],
        "lucro_mensal": resultados["lucro_mensal"],
        "lucro_anual": resultados["lucro_anual"],
        "ponto_equilibrio": resultados["ponto_equilibrio"],
        "custo_insumos_veiculo": resultados["custo_insumos_veiculo"],
        "producao_mensal_real": resultados["producao_mensal_real"],
    }


def menu_financeiro(dados_sistema):
    """Coordena o menu e guarda os resultados localmente até voltar ao main."""
    dados = deepcopy(dados_sistema.get("financeiro", {}))

    while True:
        print("\n=== CARANGOS S/A - MÓDULO 3: FINANCEIRO ===")
        print("1 - Calcular custos e lucro mensal")
        print("2 - Exibir último resumo financeiro")
        print("3 - Alterar algum valor cadastrado")
        print("4 - Exibir fechamento anual consolidado (Janeiro a Dezembro)")
        print("5 - Gerar relatório (1-TXT / 2-JSON)")
        print("0 - Voltar / Sair")
        opcao = utils.ler_opcao("Escolha uma opção: ", ["0", "1", "2", "3", "4", "5"])

        try:
            if opcao == "1":
                entradas = ler_dados_financeiros(dados_sistema)
                resultados = calcular_financeiro(entradas)
                dados = salvar_no_setor(dados, entradas, resultados)
                exibir_resumo_financeiro(resultados, entradas)
            elif opcao == "2":
                if dados.get("resultados"):
                    exibir_resumo_financeiro(dados["resultados"], dados["entradas"])
                else:
                    print("Use a opção 1 primeiro.")
            elif opcao == "3":
                if not dados.get("entradas"):
                    print("Use a opção 1 primeiro.")
                    continue
                antigo = dados["entradas"]["mes_referencia"]
                entradas = alterar_dados_financeiros(dados["entradas"], dados_sistema)
                resultados = calcular_financeiro(entradas)
                novo_mes = entradas["mes_referencia"]
                if novo_mes != antigo:
                    historico = dados.get("historico_financeiro", {})
                    if novo_mes in historico:
                        print(f"Já existe um lançamento em {novo_mes}.")
                        if utils.ler_opcao("Substituir esse lançamento? (S/N): ", ["S", "N"]) == "N":
                            print("Alteração cancelada; os lançamentos foram preservados.")
                            continue
                    historico.pop(antigo, None)
                dados = salvar_no_setor(dados, entradas, resultados)
                exibir_resumo_financeiro(resultados, entradas)
            elif opcao == "4":
                exibir_historico_anual(dados)
            elif opcao == "5":
                if not dados.get("resultados"):
                    print("Faça o cálculo financeiro (opção 1) antes de gerar o relatório.")
                    continue
                escolha = utils.ler_opcao("Formato (1-TXT / 2-JSON): ", ["1", "2"])
                formato = "txt" if escolha == "1" else "json"
                gerar_relatorio_financeiro(dados, formato)
            else:
                print("Retornando ao menu principal...")
                return dados if dados else None
        except ValueError as erro:
            print(f"Operação não concluída: {erro}. Confira os dados e tente novamente.")


def executar(dados_sistema):
    """Recebe os dados dos demais setores e devolve o Financeiro ao main.py."""
    return menu_financeiro(dados_sistema)


if __name__ == "__main__":
    try:
        executar({})
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado pelo usuário.")
