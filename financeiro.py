# Aluno: [Seu Nome]
# Turma: [Sua Turma]
# Data: 16/12/2026

import json
import math
import os
import config
import utils
import relatorio_modelo
from utils import formatar_reais as moeda

AUTORES = ["[Seu Nome]"]


def para_float(dado):
    """Converte número ou texto formatado ('R$ 1.234,56') em float."""
    if isinstance(dado, (int, float)):
        return float(dado)
    txt = str(dado).replace("R$", "").replace("r$", "").strip()
    if "," in txt and "." in txt:
        txt = txt.replace(".", "").replace(",", ".")
    elif "," in txt:
        txt = txt.replace(",", ".")
    return float(txt)


def selecionar_mes():
    """Exibe os meses de 1 a 12 (Janeiro a Dezembro) e retorna o mês escolhido."""
    meses = config.MESES_NOMES
    print("\n--- SELECIONE O MÊS DE REFERÊNCIA ---")
    for num, nome in meses.items():
        print(f"{num:>2} - {nome}")
    escolha = utils.ler_opcao("Número do mês (1 a 12): ", list(meses.keys()))
    print(f"   -> Mês selecionado: {meses[escolha]}")
    return meses[escolha]


def carregar_dados_externos(dados_sistema):
    """Importa dados de outros módulos via JSON em relatorios/ caso existam."""
    if not os.path.exists("relatorios"):
        return

    mapa = {
        "operacional": ("producao_mensal_real", ["projecao_mensal", "producao_mensal_real"]),
        "estoque": ("custo_insumos_veiculo", ["custo_insumos_veiculo", "custo_unitario"]),
        "rh": ("salarios_rh", ["total_folha", "salarios"])
    }

    for nome in sorted(os.listdir("relatorios")):
        if not nome.endswith(".json") or nome.startswith("financeiro_"):
            continue
        try:
            with open(os.path.join("relatorios", nome), "r", encoding="utf-8") as arq:
                conteudo = json.load(arq)
            mod = conteudo.get("modulo", "")
            if mod in mapa:
                destino, campos = mapa[mod]
                for campo in campos:
                    val = conteudo.get("resumo", {}).get(campo, conteudo.get("dados", {}).get(campo))
                    if val is not None:
                        dados_sistema[destino] = para_float(val)
                        break
        except (OSError, json.JSONDecodeError, ValueError) as erro:
            print(f"Aviso ao ler '{nome}': {erro}.")


def obter_dado_integrado(dados_sistema, chave, rotulo, pergunta, em_reais=False):
    """Pergunta se deseja usar o dado do sistema (S/N) ou digitar manualmente."""
    try:
        valor = float(dados_sistema[chave])
        if valor < 0:
            raise ValueError("valor negativo")
        exibicao = moeda(valor) if em_reais else f"{valor:g} veículos/mês"
        print(f"\n-> {rotulo} encontrado no sistema: {exibicao}")
        if utils.ler_opcao("Deseja usar esse valor do sistema? (S/N): ", ["S", "N"]) == "S":
            return valor
        return utils.ler_float(pergunta, minimo=0.0, em_reais=em_reais)
    except (KeyError, TypeError, ValueError):
        print(f"\n[Aviso] {rotulo} ainda não está disponível no sistema.")
        if utils.ler_opcao("Deseja digitar esse valor manualmente agora? (S/N): ", ["S", "N"]) == "S":
            return utils.ler_float(pergunta, minimo=0.0, em_reais=em_reais)
        raise ValueError(f"{rotulo} não informado")


def ler_dados_financeiros(dados_sistema):
    """Solicita despesas fixas mensais e obtém insumos e produção."""
    carregar_dados_externos(dados_sistema)
    mes = selecionar_mes()
    print(f"\n--- DESPESAS FIXAS E IMPOSTOS ({mes.upper()}) ---")
    agua = utils.ler_float("Despesa mensal com Água (R$): ", minimo=0.0, em_reais=True)
    luz = utils.ler_float("Despesa mensal com Luz (R$): ", minimo=0.0, em_reais=True)
    if "salarios_rh" in dados_sistema:
        salarios = obter_dado_integrado(dados_sistema, "salarios_rh", "Folha salarial (RH)", "Despesa mensal com Salários (R$): ", True)
    else:
        salarios = utils.ler_float("Despesa mensal com Salários (R$): ", minimo=0.0, em_reais=True)
    impostos = utils.ler_float("Despesa mensal com Impostos (R$): ", minimo=0.0, em_reais=True)

    print("\n--- INTEGRAÇÃO COM OPERACIONAL E ESTOQUE ---")
    insumos = obter_dado_integrado(dados_sistema, "custo_insumos_veiculo", "Custo de insumos/veículo (Estoque)", "Custo de insumos por veículo (R$): ", True)
    prod = obter_dado_integrado(dados_sistema, "producao_mensal_real", "Produção mensal real (Operacional)", "Produção mensal real (veículos/mês): ", False)

    return {
        "mes_referencia": mes, "agua": agua, "luz": luz,
        "salarios": salarios, "impostos": impostos,
        "custo_insumos_veiculo": insumos, "producao_mensal_real": prod
    }


def alterar_dados_financeiros(entradas):
    """Permite editar qualquer dado cadastrado sem redigitar tudo."""
    campos = {
        "1": ("mes_referencia", "", "mes"), "2": ("agua", "Água (R$): ", "reais"),
        "3": ("luz", "Luz (R$): ", "reais"), "4": ("salarios", "Salários (R$): ", "reais"),
        "5": ("impostos", "Impostos (R$): ", "reais"), "6": ("custo_insumos_veiculo", "Insumos/veículo (R$): ", "reais"),
        "7": ("producao_mensal_real", "Produção mensal (veículos): ", "num")
    }
    while True:
        print(f"\n1-Mês:{entradas['mes_referencia']} | 2-Água:{moeda(entradas['agua'])} | 3-Luz:{moeda(entradas['luz'])} | 4-Salários:{moeda(entradas['salarios'])}")
        print(f"5-Impostos:{moeda(entradas['impostos'])} | 6-Insumos:{moeda(entradas['custo_insumos_veiculo'])} | 7-Prod:{entradas['producao_mensal_real']:g} | 0-Concluir")
        op = utils.ler_opcao("Qual campo alterar? ", list(campos.keys()) + ["0"])
        if op == "0":
            return entradas
        chave, perg, tipo = campos[op]
        entradas[chave] = selecionar_mes() if tipo == "mes" else utils.ler_float(perg, minimo=0.0, em_reais=(tipo == "reais"))


def calcular_financeiro(entradas):
    """Calcula custos unitários, preço de venda, lucro mensal/anual e ponto de equilíbrio."""
    margem = config.MARGEM_LUCRO_PADRAO
    fixas = entradas["agua"] + entradas["luz"] + entradas["salarios"] + entradas["impostos"]
    insumos = entradas["custo_insumos_veiculo"]
    prod = entradas["producao_mensal_real"]

    custo_ideal = (fixas / config.CAPACIDADE_IDEAL_MENSAL) + insumos
    preco_venda = custo_ideal * (1.0 + margem)

    try:
        custo_real = (fixas / prod) + insumos
        diferenca = custo_real - custo_ideal
    except ZeroDivisionError:
        print("\n[Aviso] Produção igual a zero: custo unitário real não calculado (divisão por zero tratada).")
        custo_real = diferenca = 0.0

    receita_mes = preco_venda * prod
    custo_mes = fixas + (insumos * prod)
    lucro_mes = receita_mes - custo_mes

    try:
        if preco_venda - insumos <= 0:
            raise ZeroDivisionError
        ponto_eq = math.ceil(fixas / (preco_venda - insumos))
    except ZeroDivisionError:
        print("[Aviso] Margem de contribuição insuficiente para calcular ponto de equilíbrio.")
        ponto_eq = 0

    ociosidade = max(0.0, ((config.CAPACIDADE_IDEAL_MENSAL - prod) / config.CAPACIDADE_IDEAL_MENSAL) * 100.0)

    return {
        "mes_referencia": entradas["mes_referencia"], "margem_aplicada": margem,
        "despesas_fixas": fixas, "custo_insumos_veiculo": insumos, "producao_mensal_real": prod,
        "custo_unit_ideal": custo_ideal, "preco_venda": preco_venda, "custo_unit_real": custo_real,
        "encarecimento_unitario": diferenca, "receita_mensal": receita_mes, "custo_total_mensal": custo_mes,
        "lucro_mensal": lucro_mes, "receita_anual": receita_mes * config.MESES_ANO,
        "custo_total_anual": custo_mes * config.MESES_ANO, "lucro_anual": lucro_mes * config.MESES_ANO,
        "status": "PREJUÍZO" if lucro_mes < 0 else "LUCRO", "ponto_equilibrio": ponto_eq,
        "ociosidade_pct": ociosidade, "margem_seguranca_un": prod - ponto_eq
    }


def exibir_resumo_financeiro(res):
    """Exibe os indicadores financeiros calculados e o diagnóstico de produção."""
    margem_pct = f"{res['margem_aplicada'] * 100:.2f}%".replace(".", ",")
    ocio_pct = f"{res['ociosidade_pct']:.2f}%".replace(".", ",")
    print(f"\n--- RESUMO FINANCEIRO ({res['mes_referencia'].upper()}) ---")
    print(f"Total de Despesas Fixas: {moeda(res['despesas_fixas'])}")
    print(f"Custo Unitário Ideal ({int(config.CAPACIDADE_IDEAL_MENSAL)} un.): {moeda(res['custo_unit_ideal'])}")
    print(f"Preço de Venda (+{margem_pct}): {moeda(res['preco_venda'])}")
    if res["producao_mensal_real"] > 0:
        diff = res["encarecimento_unitario"]
        print(f"Custo Unitário Real ({res['producao_mensal_real']:g} un.): {moeda(res['custo_unit_real'])}")
        if diff > 0:
            print(f"Impacto da baixa produção: encarece {moeda(diff)} por veículo.")
        elif diff < 0:
            print(f"Ganho de escala: reduz {moeda(abs(diff))} por veículo.")
    print(f"Receita Mensal: {moeda(res['receita_mensal'])} | Custo Total Mensal: {moeda(res['custo_total_mensal'])}")
    print(f"Lucro Bruto Mensal ({res['status']}): {moeda(res['lucro_mensal'])} | Anual: {moeda(res['lucro_anual'])}")
    print(f"Ponto de Equilíbrio: {res['ponto_equilibrio']} veíc./mês | Ociosidade: {ocio_pct} | Margem Seg.: {res['margem_seguranca_un']:+g} un.")


def exibir_historico_anual(dados_sistema):
    """Exibe a consolidação de Janeiro a Dezembro com os meses lançados."""
    hist = dados_sistema.get("historico_financeiro", {})
    if not hist:
        print("\nNenhum mês registrado ainda. Use a opção 1 primeiro.")
        return
    print("\n=== FECHAMENTO ANUAL CONSOLIDADO (JANEIRO A DEZEMBRO) ===")
    rec = custo = lucro = 0.0
    qtd = 0
    for num in range(1, config.MESES_ANO + 1):
        mes = config.MESES_NOMES[str(num)]
        if mes in hist:
            r = hist[mes]["resultados"]
            rec += r["receita_mensal"]
            custo += r["custo_total_mensal"]
            lucro += r["lucro_mensal"]
            qtd += 1
            print(f"{mes:<10} | {r['producao_mensal_real']:>6g} un. | {r['status']:<8} | {moeda(r['lucro_mensal'])}")
        else:
            print(f"{mes:<10} | [Não lançado]")
    print("-" * 55)
    print(f"Lançados: {qtd}/{config.MESES_ANO} | Receita: {moeda(rec)} | Custo: {moeda(custo)} | Saldo ({'LUCRO' if lucro >= 0 else 'PREJUÍZO'}): {moeda(lucro)}")


def gerar_relatorio_financeiro(dados, formato):
    """Monta as seções e exporta o relatório TXT ou JSON via relatorio_modelo."""
    ent, res = dados["entradas"], dados["resultados"]
    cab = relatorio_modelo.criar_cabecalho("financeiro", f"Custos e lucratividade - {ent['mes_referencia']}", AUTORES)
    secoes = [
        {"titulo": "Despesas fixas e insumos", "linhas": [
            f"Mês: {ent['mes_referencia']} | Água: {moeda(ent['agua'])} | Luz: {moeda(ent['luz'])} | Salários: {moeda(ent['salarios'])} | Impostos: {moeda(ent['impostos'])}",
            f"Total Despesas Fixas: {moeda(res['despesas_fixas'])} | Insumos/Veículo: {moeda(res['custo_insumos_veiculo'])}"
        ]},
        {"titulo": "Custos unitários, precificação e saúde financeira", "linhas": [
            f"Custo Ideal: {moeda(res['custo_unit_ideal'])} | Custo Real: {moeda(res['custo_unit_real'])} | Preço Venda (+{res['margem_aplicada'] * 100:.2f}%): {moeda(res['preco_venda'])}",
            f"Ponto de Equilíbrio: {res['ponto_equilibrio']} veíc./mês | Ociosidade: {res['ociosidade_pct']:.2f}% | Margem Seg.: {res['margem_seguranca_un']:+g} un."
        ]},
        {"titulo": "Resumo mensal e projeção anual", "linhas": [
            f"Receita Mensal: {moeda(res['receita_mensal'])} | Custo Total Mensal: {moeda(res['custo_total_mensal'])}",
            f"Resultado Mensal ({res['status']}): {moeda(res['lucro_mensal'])} | Projeção Anual: {moeda(res['lucro_anual'])}"
        ]}
    ]

    texto_puro = {"mes_referencia", "producao_mensal_real", "status", "ponto_equilibrio", "margem_seguranca_un"}
    dados_json = {}
    for k, v in ent.items():
        dados_json[k] = round(v, 2) if isinstance(v, float) and k in texto_puro else (v if k in texto_puro else moeda(v))

    resumo_json = {}
    for k, v in res.items():
        if k in {"margem_aplicada", "ociosidade_pct"}:
            resumo_json[k] = f"{v:.2f}%".replace(".", ",")
        elif k in texto_puro:
            resumo_json[k] = round(v, 2) if isinstance(v, float) else v
        else:
            resumo_json[k] = moeda(v)

    return relatorio_modelo.salvar_relatorio(cab, secoes, dados_json, resumo_json, formato)


def salvar_no_sistema(dados_sistema, entradas, resultados):
    """Atualiza dados_sistema para integração com main.py e outros módulos."""
    dados_sistema["financeiro"] = {"entradas": entradas, "resultados": resultados}
    dados_sistema["preco_venda_veiculo"] = resultados["preco_venda"]
    dados_sistema["lucro_mensal"] = resultados["lucro_mensal"]
    dados_sistema["lucro_anual"] = resultados["lucro_anual"]
    dados_sistema["ponto_equilibrio"] = resultados["ponto_equilibrio"]
    if "historico_financeiro" not in dados_sistema:
        dados_sistema["historico_financeiro"] = {}
    dados_sistema["historico_financeiro"][entradas["mes_referencia"]] = {"entradas": dict(entradas), "resultados": dict(resultados)}


def menu_financeiro(dados_sistema=None):
    """Menu exclusivo do Setor Financeiro (Módulo 3)."""
    if dados_sistema is None:
        dados_sistema = {}

    while True:
        print("\n=== CARANGOS S/A - MÓDULO 3: FINANCEIRO ===")
        print("1 - Calcular custos e lucro mensal")
        print("2 - Exibir último resumo financeiro")
        print("3 - Alterar algum valor cadastrado")
        print("4 - Exibir fechamento anual consolidado (Janeiro a Dezembro)")
        print("5 - Gerar relatório (1-TXT / 2-JSON)")
        print("0 - Voltar / Sair")
        opcao = utils.ler_opcao("Escolha uma opção: ", ["0", "1", "2", "3", "4", "5"])

        if opcao == "1":
            try:
                ent = ler_dados_financeiros(dados_sistema)
                res = calcular_financeiro(ent)
                exibir_resumo_financeiro(res)
                salvar_no_sistema(dados_sistema, ent, res)
            except ValueError as erro:
                print(f"Cálculo cancelado: {erro}.")
        elif opcao == "2":
            if "financeiro" in dados_sistema:
                exibir_resumo_financeiro(dados_sistema["financeiro"]["resultados"])
            else:
                print("Use a opção 1 primeiro.")
        elif opcao == "3":
            if "financeiro" in dados_sistema:
                antigo = dados_sistema["financeiro"]["entradas"]["mes_referencia"]
                ent = alterar_dados_financeiros(dados_sistema["financeiro"]["entradas"])
                if ent["mes_referencia"] != antigo:
                    dados_sistema.get("historico_financeiro", {}).pop(antigo, None)
                res = calcular_financeiro(ent)
                exibir_resumo_financeiro(res)
                salvar_no_sistema(dados_sistema, ent, res)
            else:
                print("Use a opção 1 primeiro.")
        elif opcao == "4":
            exibir_historico_anual(dados_sistema)
        elif opcao == "5":
            try:
                if "financeiro" not in dados_sistema:
                    raise ValueError("faça o cálculo financeiro (opção 1) antes de gerar o relatório")
                fmt = "txt" if utils.ler_opcao("Gerar relatório (1-TXT / 2-JSON): ", ["1", "2"]) == "1" else "json"
                caminho = gerar_relatorio_financeiro(dados_sistema["financeiro"], fmt)
            except (ValueError, OSError) as erro:
                print(f"Não foi possível gerar o relatório: {erro}.")
            else:
                print(f"Relatório exportado com sucesso em: {caminho}")
            finally:
                print("Retornando ao menu...")
        elif opcao == "0":
            print("Saindo do módulo financeiro...")
            break
    return dados_sistema


if __name__ == "__main__":
    try:
        menu_financeiro()
    except KeyboardInterrupt:
        print("\nPrograma encerrado pelo usuário.")