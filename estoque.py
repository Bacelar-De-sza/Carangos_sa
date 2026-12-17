
# Nome: Alex - Turma: DS - Data: 17/12/2026
# Módulo 2 - Estoque de Insumos

# Imports = puxo o que já está pronto nos outros arquivos
from config import PRODUCAO_IDEAL_DIA, DIAS_SEMANA, DIAS_MES, MESES_ANO, DIAS_ALERTA_REPOR
from utils import ler_inteiro, ler_float, ler_texto, ler_data
from relatorio_modelo import criar_cabecalho, salvar_relatorio

def cadastrar_insumo(estoque):
    print("\n--- CADASTRAR INSUMO ---")
    codigo = ler_texto("Código (ex: INS001): ").upper()
    nome = ler_texto("Nome: ")

    # For = passa por tudo para ver se já existe
    for item in estoque:
        if item["codigo"].strip().lower() == codigo.lower() or item["nome"].strip().lower() == nome.lower():
            print("Produto já cadastrado")
            return False

    data = ler_data("Data de fabricação (DD/MM/AAAA): ")
    fornecedor = ler_texto("Fornecedor: ")
    quantidade = ler_inteiro("Quantidade em estoque: ", minimo=0)
    valor_unitario = ler_float("Valor de compra unitário: ", minimo=0)
    consumo_por_veiculo = ler_inteiro("Consumo por veículo: ", minimo=1)

    item_novo = {"codigo": codigo, "nome": nome, "data_fabricacao": data, "fornecedor": fornecedor, "quantidade": quantidade, "valor_unitario": valor_unitario, "consumo_por_veiculo": consumo_por_veiculo}
    estoque.append(item_novo)
    print("Cadastrado com sucesso!")
    return True

def pesquisar(estoque):
    busca = ler_texto("Pesquisar por código ou nome: ").lower()
    achados = []
    for item in estoque:
        # Código = busca exata, Nome = busca parcial com 'in'
        if item["codigo"].strip().lower() == busca or busca in item["nome"].strip().lower():
            print("Achado!")
            print(item)
            achados.append(item)
    if len(achados) == 0:
        print("Não encontrado!")
    return achados

def calcular_estoque(estoque, producao_diaria=None):
    if producao_diaria is None:
        producao_diaria = PRODUCAO_IDEAL_DIA
        print(f"Usando capacidade ideal: {PRODUCAO_IDEAL_DIA} veículos/dia (Módulo 1 ainda não executado)")

    total_valor_estoque = 0
    total_custo_diario = 0
    custo_insumos_veiculo = 0
    print("\n--- CÁLCULO DO ESTOQUE ---")

    for item in estoque:
        valor_estoque = item["quantidade"] * item["valor_unitario"]
        total_valor_estoque += valor_estoque
        consumo_diario = item["consumo_por_veiculo"] * producao_diaria
        custo_diario = consumo_diario * item["valor_unitario"]
        custo_semanal = custo_diario * DIAS_SEMANA
        custo_mensal = custo_diario * DIAS_MES
        custo_anual = custo_mensal * MESES_ANO
        total_custo_diario += custo_diario

        # Try/except = trata consumo diário 0 sem ZeroDivisionError
        try:
            cobertura = item["quantidade"] / consumo_diario
        except ZeroDivisionError:
            cobertura = 0

        status = "REPOR" if cobertura < DIAS_ALERTA_REPOR else "OK"
        custo_insumos_veiculo += item["consumo_por_veiculo"] * item["valor_unitario"]
        print(f"{item['nome']} | Valor estoque: R$ {valor_estoque:.2f} | Custo dia: R$ {custo_diario:.2f} | Semana: R$ {custo_semanal:.2f} | Mês: R$ {custo_mensal:.2f} | Ano: R$ {custo_anual:.2f} | Cobertura: {cobertura:.2f} dias - {status}")

    print(f"\nTOTAL GERAL valor em estoque: R$ {total_valor_estoque:.2f}")
    print(f"CUSTO DE INSUMOS POR VEÍCULO: R$ {custo_insumos_veiculo:.2f}")
    return custo_insumos_veiculo

def gerar_relatorio_estoque(estoque, producao_diaria=None, formato="txt"):
    if producao_diaria is None:
        producao_diaria = PRODUCAO_IDEAL_DIA
    cabecalho = criar_cabecalho("estoque", "Relatório de Estoque", ["Alex"])
    linhas = []
    custo_total_veiculo = 0
    for item in estoque:
        valor_estoque = item["quantidade"] * item["valor_unitario"]
        consumo_diario = item["consumo_por_veiculo"] * producao_diaria
        custo_diario = consumo_diario * item["valor_unitario"]
        try:
            cobertura = item["quantidade"] / consumo_diario
        except ZeroDivisionError:
            cobertura = 0
        status = "REPOR" if cobertura < DIAS_ALERTA_REPOR else "OK"
        custo_total_veiculo += item["consumo_por_veiculo"] * item["valor_unitario"]
        linhas.append(f"{item['codigo']} - {item['nome']} - Qtd: {item['quantidade']} - Valor estoque: R$ {valor_estoque:.2f} - Custo dia: R$ {custo_diario:.2f} - Cobertura: {cobertura:.2f} dias - {status}")

    secoes = [{"titulo": "ESTOQUE", "linhas": linhas}]
    resumo = {"custo_insumos_por_veiculo": custo_total_veiculo, "producao_diaria": producao_diaria}
    return salvar_relatorio(cabecalho, secoes, estoque, resumo, formato)

if __name__ == "__main__":
    estoque_teste = []
    cadastrar_insumo(estoque_teste)
    calcular_estoque(estoque_teste, 28)

