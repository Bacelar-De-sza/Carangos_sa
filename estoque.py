# Autor(es): Alex | Turma: DS 105039 | Data: 16/12/2026
"""Módulo 2 - Estoque de Insumos da Carangos S/A."""

from config import (
    CAPACIDADE_TOTAL_DIARIA,
    DIAS_SEMANA,
    DIAS_MES,
    MESES_ANO,
    COBERTURA_MINIMA_DIAS,
    MINIMO_INSUMOS,
)
from utils import (
    ler_inteiro,
    ler_float,
    ler_texto,
    ler_data,
    ler_opcao,
    formatar_moeda,
)
from relatorio_modelo import criar_cabecalho, salvar_relatorio


def normalizar_texto(texto):
    """Ignora maiúsculas, minúsculas e espaços extras nas comparações."""
    return " ".join(texto.split()).casefold()


def cadastrar_insumo(estoque):
    """Cadastra um insumo válido e não duplicado na lista de estoque."""
    print("\n--- CADASTRAR INSUMO ---")
    codigo = " ".join(ler_texto("Código (ex: INS001): ").split()).upper()
    nome = " ".join(ler_texto("Nome: ").split())

    # Código OU nome repetido impede um novo cadastro.
    for item in estoque:
        if (
            normalizar_texto(item["codigo"]) == normalizar_texto(codigo)
            or normalizar_texto(item["nome"]) == normalizar_texto(nome)
        ):
            print("Produto já cadastrado")
            return False

    data = ler_data("Data de fabricação (DD/MM/AAAA): ")
    fornecedor = ler_texto("Fornecedor: ")
    quantidade = ler_inteiro("Quantidade em estoque: ", minimo=0)

    # ler_float valida a entrada numérica; o enunciado exige valor > 0.
    while True:
        valor_unitario = ler_float("Valor de compra unitário (R$): ", minimo=0)
        try:
            if valor_unitario <= 0:
                raise ValueError("o valor de compra deve ser maior que zero")
        except ValueError as erro:
            print(f"Valor inválido: {erro}. Tente novamente.")
        else:
            break

    consumo_por_veiculo = ler_inteiro("Consumo por veículo: ", minimo=1)

    item_novo = {
        "codigo": codigo,
        "nome": nome,
        "data_fabricacao": data,
        "fornecedor": fornecedor,
        "quantidade": quantidade,
        "valor_unitario": valor_unitario,
        "consumo_por_veiculo": consumo_por_veiculo,
    }
    estoque.append(item_novo)
    print("Cadastrado com sucesso!")
    return True


def cadastrar_insumos(estoque):
    """Usa um laço para atingir o mínimo e permite cadastrar mais insumos."""
    while len(estoque) < MINIMO_INSUMOS:
        print(f"\nCadastrados: {len(estoque)}/{MINIMO_INSUMOS} insumos obrigatórios.")
        cadastrar_insumo(estoque)

    print(f"\nTotal cadastrado: {len(estoque)} insumos.")
    while ler_opcao("Cadastrar mais um insumo? (S/N): ", ("S", "N")) == "S":
        cadastrar_insumo(estoque)
        print(f"Total cadastrado: {len(estoque)} insumos.")


def pesquisar(estoque):
    """Pesquisa código exato ou nome parcial e retorna a lista de encontrados."""
    busca = normalizar_texto(ler_texto("Pesquisar por código ou nome: "))
    achados = []
    for item in estoque:
        # Código: igualdade; nome: busca parcial com in.
        if (
            normalizar_texto(item["codigo"]) == busca
            or busca in normalizar_texto(item["nome"])
        ):
            achados.append(item)
            print(
                f"\n{item['codigo']} - {item['nome']}\n"
                f"Fabricação: {item['data_fabricacao']} | Fornecedor: {item['fornecedor']}\n"
                f"Quantidade: {item['quantidade']} | "
                f"Valor unitário: {formatar_moeda(item['valor_unitario'])} | "
                f"Consumo por veículo: {item['consumo_por_veiculo']}"
            )

    if not achados:
        print("Produto não encontrado.")
    return achados


def calcular_insumo(item, producao_diaria):
    """Calcula os indicadores de um insumo sem arredondar os resultados."""
    valor_estoque = item["quantidade"] * item["valor_unitario"]
    consumo_diario = item["consumo_por_veiculo"] * producao_diaria

    # Custos por período: produção média diária x consumo x valor unitário.
    custo_diario = consumo_diario * item["valor_unitario"]
    custo_semanal = custo_diario * DIAS_SEMANA
    custo_mensal = custo_diario * DIAS_MES
    custo_anual = custo_mensal * MESES_ANO

    # Cobertura = quantidade disponível / quantidade consumida por dia.
    try:
        cobertura_dias = item["quantidade"] / consumo_diario
    except ZeroDivisionError:
        # Sem consumo, não é possível estimar os dias de cobertura.
        # None será exibido como N/A e gravado como null no JSON.
        cobertura_dias = None

    if cobertura_dias is None:
        status = "SEM CONSUMO"
    elif cobertura_dias < COBERTURA_MINIMA_DIAS:
        status = "REPOR"
    else:
        status = "OK"

    custo_por_veiculo = item["consumo_por_veiculo"] * item["valor_unitario"]

    # Retorna um NOVO dicionário para não alterar os dados originais do cadastro.
    return {
        **item,
        "valor_estoque": valor_estoque,
        "consumo_diario": consumo_diario,
        "custo_diario": custo_diario,
        "custo_semanal": custo_semanal,
        "custo_mensal": custo_mensal,
        "custo_anual": custo_anual,
        "cobertura_dias": cobertura_dias,
        "status": status,
        "custo_por_veiculo": custo_por_veiculo,
    }


def calcular_estoque(estoque, producao_diaria=None):
    """Calcula os indicadores individuais e os totais do módulo."""
    # None significa que o módulo Operacional ainda não informou a média.
    # Uma média real igual a zero continua sendo válida.
    if producao_diaria is None:
        producao_diaria = CAPACIDADE_TOTAL_DIARIA
        fonte_producao = "Capacidade ideal (Módulo 1 ainda não executado)"
    else:
        fonte_producao = "Produção diária média real do Módulo 1"
    producao_diaria = float(producao_diaria)

    indicadores = []
    for item in estoque:
        indicadores.append(calcular_insumo(item, producao_diaria))

    return {
        "insumos": [dict(item) for item in estoque],
        "indicadores": indicadores,
        "producao_diaria": producao_diaria,
        "fonte_producao": fonte_producao,
        "total_insumos": len(estoque),
        "total_valor_estoque": sum((item["valor_estoque"] for item in indicadores), 0.0),
        "total_custo_diario": sum((item["custo_diario"] for item in indicadores), 0.0),
        "total_custo_semanal": sum((item["custo_semanal"] for item in indicadores), 0.0),
        "total_custo_mensal": sum((item["custo_mensal"] for item in indicadores), 0.0),
        "total_custo_anual": sum((item["custo_anual"] for item in indicadores), 0.0),
        "custo_insumos_veiculo": sum(
            (item["custo_por_veiculo"] for item in indicadores), 0.0
        ),
    }


def formatar_decimal(valor):
    """Exibe duas casas decimais sem alterar o valor armazenado."""
    return f"{valor:.2f}".replace(".", ",")


def texto_cobertura(item):
    """Formata a cobertura e a situação para a tela e relatório TXT."""
    if item["cobertura_dias"] is None:
        return "N/A (consumo diário igual a zero) - SEM CONSUMO"
    return f"{formatar_decimal(item['cobertura_dias'])} dias - {item['status']}"


def montar_secoes_estoque(dados):
    """Organiza as seções compartilhadas pela tela e pelo relatório TXT."""
    secoes = [
        {
            "titulo": "BASE DE PRODUÇÃO",
            "linhas": [
                f"Fonte: {dados['fonte_producao']}",
                f"Produção diária: {formatar_decimal(dados['producao_diaria'])} veículos/dia",
                f"Insumos cadastrados: {dados['total_insumos']}",
                f"Reposição: cobertura menor que {COBERTURA_MINIMA_DIAS} dias",
            ],
        }
    ]

    linhas = []
    for item in dados["indicadores"]:
        linhas.extend([
            "",
            f"{item['codigo']} - {item['nome']}",
            f"Fabricação: {item['data_fabricacao']} | Fornecedor: {item['fornecedor']}",
            f"Quantidade em estoque: {item['quantidade']}",
            f"Valor de compra unitário: {formatar_moeda(item['valor_unitario'])}",
            f"Consumo por veículo: {item['consumo_por_veiculo']}",
            f"Valor em estoque: {formatar_moeda(item['valor_estoque'])}",
            f"Consumo por dia: {formatar_decimal(item['consumo_diario'])} unidades",
            f"Custo diário: {formatar_moeda(item['custo_diario'])}",
            f"Custo semanal: {formatar_moeda(item['custo_semanal'])}",
            f"Custo mensal: {formatar_moeda(item['custo_mensal'])}",
            f"Custo anual: {formatar_moeda(item['custo_anual'])}",
            f"Cobertura: {texto_cobertura(item)}",
            f"Custo por veículo: {formatar_moeda(item['custo_por_veiculo'])}",
        ])

    secoes.append({"titulo": "INSUMOS E INDICADORES", "linhas": linhas})
    secoes.append({
        "titulo": "TOTAIS GERAIS",
        "linhas": [
            f"Valor total em estoque: {formatar_moeda(dados['total_valor_estoque'])}",
            f"Custo total diário: {formatar_moeda(dados['total_custo_diario'])}",
            f"Custo total semanal: {formatar_moeda(dados['total_custo_semanal'])}",
            f"Custo total mensal: {formatar_moeda(dados['total_custo_mensal'])}",
            f"Custo total anual: {formatar_moeda(dados['total_custo_anual'])}",
            f"Custo de insumos por veículo: {formatar_moeda(dados['custo_insumos_veiculo'])}",
        ],
    })
    return secoes


def exibir_resultados(dados):
    """Apresenta os resultados no terminal com valores monetários em reais."""
    print("\n--- CÁLCULOS DO ESTOQUE ---")
    for secao in montar_secoes_estoque(dados):
        print(f"\n{secao['titulo']}")
        for linha in secao["linhas"]:
            print(linha)


def gerar_relatorio_estoque(dados, formato):
    """Gera relatório TXT/JSON pelo modelo compartilhado e retorna seu caminho."""
    cabecalho = criar_cabecalho("estoque", "Estoque de Insumos", ["Alex"])
    secoes = montar_secoes_estoque(dados)

    # O JSON contém os dados completos por insumo e os totais numéricos.
    resumo = {
        chave: valor
        for chave, valor in dados.items()
        if chave not in ("insumos", "indicadores")
    }
    resumo["cobertura_minima_dias"] = COBERTURA_MINIMA_DIAS

    try:
        caminho = salvar_relatorio(
            cabecalho, secoes, {"insumos": dados["indicadores"]}, resumo, formato
        )
    except ValueError as erro:
        print(f"Não foi possível gerar o relatório: {erro}")
        return None
    else:
        if caminho is not None:
            print(f"Relatório salvo: {caminho}")
        return caminho


def executar(dados_sistema):
    """Coordena o setor e retorna seus resultados ao main.py."""
    # Recupera o cadastro anterior sem modificar diretamente dados_sistema.
    dados_anteriores = dados_sistema.get("estoque", {})
    estoque = [dict(item) for item in dados_anteriores.get("insumos", [])]

    # Integração com o Operacional: usa a média real quando disponível.
    producao_diaria = dados_sistema.get("operacional", {}).get("producao_diaria_media")

    while True:
        print("\n========== ESTOQUE DE INSUMOS ==========")
        print(f"Insumos cadastrados: {len(estoque)} (mínimo: {MINIMO_INSUMOS})")
        if producao_diaria is None:
            print(f"Base: capacidade ideal ({CAPACIDADE_TOTAL_DIARIA:.2f} veículos/dia).")
        else:
            print(f"Base: produção diária média real ({producao_diaria:.2f} veículos/dia).")
        print("1 - Cadastrar insumos")
        print("2 - Pesquisar insumo por código ou nome")
        print("3 - Exibir custos, valores e cobertura")
        print("4 - Gerar relatório (1-TXT / 2-JSON)")
        print("0 - Voltar ao menu principal")
        opcao = ler_opcao("Escolha uma opção: ", ("1", "2", "3", "4", "0"))

        if opcao == "0":
            if not estoque:
                return None
            if len(estoque) < MINIMO_INSUMOS:
                print(f"Complete o mínimo de {MINIMO_INSUMOS} insumos antes de retornar.")
                continue
            # O main recebe todos os dados e o Financeiro usa custo_insumos_veiculo.
            dados = calcular_estoque(estoque, producao_diaria)
            print(f"Custo de insumos por veículo: {formatar_moeda(dados['custo_insumos_veiculo'])}")
            return dados

        if opcao == "1":
            cadastrar_insumos(estoque)
        elif opcao == "2":
            pesquisar(estoque)
        elif opcao in ("3", "4"):
            if len(estoque) < MINIMO_INSUMOS:
                print(f"Cadastre pelo menos {MINIMO_INSUMOS} insumos primeiro.")
                continue
            dados = calcular_estoque(estoque, producao_diaria)
            if opcao == "3":
                exibir_resultados(dados)
            else:
                escolha = ler_opcao("Formato (1-TXT / 2-JSON): ", ("1", "2"))
                formato = "txt" if escolha == "1" else "json"
                gerar_relatorio_estoque(dados, formato)


if __name__ == "__main__":
    # Teste individual, sem depender do menu principal.
    try:
        executar({})
    except (KeyboardInterrupt, EOFError):
        print("\nExecução do estoque interrompida.")
