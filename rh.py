# Autor(es): preencher nome do integrante de RH | Turma: preencher | Data: 16/12/2026
"""Módulo 4 - Recursos Humanos e folha de pagamento da Carangos S/A.

As tabelas de INSS e IRRF são as tabelas DIDÁTICAS do enunciado.
"""

import config
import relatorio_modelo
import utils

AUTORES = ["Nome do integrante de RH"]  # Preencher com o nome real do autor.


# ---------------------------------------------------------------- validação
def normalizar_cpf(texto):
    """Remove pontos/traço e valida: precisa ter exatamente 11 dígitos numéricos."""
    cpf = texto.strip().replace(".", "").replace("-", "")
    if not cpf.isascii() or not cpf.isdigit():
        raise ValueError("o CPF deve conter apenas números (pontos e traço são aceitos)")
    if len(cpf) != config.CPF_DIGITOS:
        raise ValueError(f"o CPF deve ter exatamente {config.CPF_DIGITOS} dígitos")
    return cpf


def formatar_cpf(cpf):
    """Formata 11 dígitos como 000.000.000-00."""
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def ler_cpf():
    """Lê e valida o CPF, repetindo a pergunta se for inválido."""
    while True:
        try:
            return normalizar_cpf(input("CPF: "))
        except ValueError as erro:
            print(f"CPF inválido: {erro}. Tente novamente.")


def ler_cargo():
    """Lê o cargo e confere na tabela de valores-hora (KeyError tratado)."""
    nomes = {cargo.lower(): cargo for cargo in config.VALOR_HORA_CARGOS}
    while True:
        digitado = input(f"Cargo ({', '.join(config.VALOR_HORA_CARGOS)}): ").strip().lower()
        try:
            cargo = nomes[digitado]
            config.VALOR_HORA_CARGOS[cargo]  # garante que existe na tabela
            return cargo
        except KeyError:
            print(f"Cargo inexistente. Escolha um destes: {', '.join(config.VALOR_HORA_CARGOS)}.")


# ---------------------------------------------------------------- cadastro
def cpf_ja_cadastrado(funcionarios, cpf):
    """Retorna True se o CPF já existe na lista."""
    return any(func["cpf"] == cpf for func in funcionarios)


def cadastrar_funcionario(funcionarios):
    """Lê os dados de um funcionário e o adiciona à lista (CPF repetido: avisa e não cadastra)."""
    print("\n--- Novo funcionário ---")
    nome = utils.ler_texto("Nome: ")
    cpf = ler_cpf()
    if cpf_ja_cadastrado(funcionarios, cpf):
        print("Aviso: CPF já cadastrado. Funcionário não cadastrado.")
        return False
    funcionarios.append({
        "nome": nome,
        "cpf": cpf,
        "rg": utils.ler_texto("RG: "),
        "endereco": utils.ler_texto("Endereço: "),
        "telefone": utils.ler_texto("Telefone: "),
        "filhos": utils.ler_inteiro("Quantidade de filhos: ", minimo=0),
        "cargo": ler_cargo(),
        "horas": utils.ler_float(
            f"Horas trabalhadas no mês (0 a {config.HORAS_MAXIMAS}): ",
            minimo=0, maximo=config.HORAS_MAXIMAS),
    })
    print(f"Funcionário {nome} cadastrado com sucesso.")
    return True


def cadastrar_varios(funcionarios):
    """Repete o cadastro até haver o mínimo exigido e, depois, enquanto o usuário quiser."""
    while True:
        cadastrar_funcionario(funcionarios)
        if len(funcionarios) < config.MINIMO_FUNCIONARIOS:
            print(f"Cadastrados: {len(funcionarios)}. Faltam {config.MINIMO_FUNCIONARIOS - len(funcionarios)} para o mínimo.")
            continue
        if utils.ler_opcao("Cadastrar outro funcionário? (S/N): ", ["S", "N"]) == "N":
            return funcionarios


# ---------------------------------------------------------------- cálculos
def calcular_salario_base(valor_hora, horas):
    """Salário base = valor-hora x min(horas, 160). Abaixo de 160 h é proporcional."""
    return valor_hora * min(horas, config.HORAS_PADRAO)


def calcular_horas_extras(cargo, valor_hora, horas):
    """Horas acima de 160 com +50%, só para cargos em CARGOS_COM_HORA_EXTRA."""
    if cargo not in config.CARGOS_COM_HORA_EXTRA or horas <= config.HORAS_PADRAO:
        return 0.0
    return (horas - config.HORAS_PADRAO) * valor_hora * (1 + config.PERCENTUAL_HORA_EXTRA)


def calcular_inss(salario_bruto):
    """INSS progressivo: cada faixa incide só sobre a parte do salário dentro dela (teto R$ 917,50)."""
    base = min(salario_bruto, config.TETO_BASE_INSS)
    desconto = 0.0
    inicio_faixa = 0.0
    for limite, aliquota in config.TABELA_INSS:
        if base > inicio_faixa:
            desconto += (min(base, limite) - inicio_faixa) * aliquota
        inicio_faixa = limite
    return min(desconto, config.TETO_DESCONTO_INSS)


def calcular_irrf(salario_bruto, inss, filhos):
    """IRRF = base x alíquota - dedução; base = bruto - INSS - 190 x filhos. Nunca negativo."""
    base_ir = salario_bruto - inss - config.DEDUCAO_DEPENDENTE * filhos
    if base_ir <= 0:
        return 0.0
    for limite, aliquota, deducao in config.TABELA_IRRF:
        if limite is None or base_ir <= limite:
            return max(base_ir * aliquota - deducao, 0.0)
    return 0.0


def calcular_folha_funcionario(func):
    """Calcula toda a folha de um funcionário e retorna um dicionário com os resultados."""
    try:
        valor_hora = config.VALOR_HORA_CARGOS[func["cargo"]]
    except KeyError:
        raise ValueError(f"cargo {func.get('cargo')} inexistente na tabela de valores-hora") from None
    base = calcular_salario_base(valor_hora, func["horas"])
    extras = calcular_horas_extras(func["cargo"], valor_hora, func["horas"])
    bruto = base + extras
    inss = calcular_inss(bruto)
    irrf = calcular_irrf(bruto, inss, func["filhos"])
    return {
        "nome": func["nome"], "cargo": func["cargo"],
        "salario_base": base, "horas_extras": extras, "salario_bruto": bruto,
        "inss": inss, "irrf": irrf, "salario_liquido": bruto - inss - irrf,
        "paga_ir": "Sim" if irrf > 0 else "Não",
    }


def calcular_folha(funcionarios):
    """Calcula a folha de todos, ordenada por nome. Retorna (lista de folhas, total líquido)."""
    folhas = [calcular_folha_funcionario(f) for f in funcionarios]
    folhas.sort(key=lambda f: f["nome"].casefold())
    return folhas, sum((f["salario_liquido"] for f in folhas), 0.0)


# ---------------------------------------------------------------- exibição / relatório
def _linha_folha(f):
    """Monta uma linha da tabela de pagamento de um funcionário."""
    return " | ".join([
        f["nome"], f["cargo"],
        utils.formatar_moeda(f["salario_base"]),
        utils.formatar_moeda(f["salario_bruto"]),
        utils.formatar_moeda(f["horas_extras"]),
        utils.formatar_moeda(f["inss"]),
        utils.formatar_moeda(f["irrf"]),
        utils.formatar_moeda(f["salario_liquido"]),
        f["paga_ir"],
    ])


def montar_dados_rh(funcionarios):
    """Organiza os resultados numéricos e preserva o cadastro para nova visita."""
    folhas, total = calcular_folha(funcionarios)
    return {
        "funcionarios": [dict(func) for func in funcionarios],
        "folha": folhas,
        "quantidade_funcionarios": len(folhas),
        "total_folha_bruta": sum((f["salario_bruto"] for f in folhas), 0.0),
        "total_horas_extras": sum((f["horas_extras"] for f in folhas), 0.0),
        "total_inss": sum((f["inss"] for f in folhas), 0.0),
        "total_irrf": sum((f["irrf"] for f in folhas), 0.0),
        "total_folha_liquida": total,
    }


def montar_secoes_rh(dados):
    """Monta o conteúdo da folha em ordem alfabética para tela e relatório."""
    return [
        {"titulo": "FOLHA POR FUNCIONÁRIO (ordem alfabética)", "linhas": [
            "Nome | Cargo | Salário base | Bruto | Horas extras | INSS | IRRF | Líquido | Paga IR",
            *[_linha_folha(f) for f in dados["folha"]]
        ]},
        {"titulo": "RESUMO DA FOLHA", "linhas": [
            f"Funcionários: {dados['quantidade_funcionarios']}",
            f"Total bruto: {utils.formatar_moeda(dados['total_folha_bruta'])}",
            f"Total de horas extras (R$): {utils.formatar_moeda(dados['total_horas_extras'])}",
            f"Total de INSS: {utils.formatar_moeda(dados['total_inss'])}",
            f"Total de IRRF: {utils.formatar_moeda(dados['total_irrf'])}",
            f"Total da folha (líquido): {utils.formatar_moeda(dados['total_folha_liquida'])}",
            "Tabelas de INSS e IRRF didáticas, conforme o enunciado.",
        ]},
    ]


def exibir_folha(funcionarios):
    """Mostra a folha na tela, desde que haja o cadastro mínimo."""
    if not funcionarios:
        print("Nenhum funcionário cadastrado. Cadastre funcionários antes de ver a folha.")
        return
    if len(funcionarios) < config.MINIMO_FUNCIONARIOS:
        print(f"Cadastre pelo menos {config.MINIMO_FUNCIONARIOS} funcionários.")
        return
    dados = montar_dados_rh(funcionarios)
    print("\n=== FOLHA DE PAGAMENTO ===")
    for secao in montar_secoes_rh(dados):
        print(f"\n{secao['titulo']}")
        for linha in secao["linhas"]:
            print(linha)


def gerar_relatorio_rh(dados, formato):
    """Gera TXT/JSON pelo modelo compartilhado e devolve o caminho ou None."""
    funcionarios = dados.get("funcionarios", [])
    if not funcionarios:
        print("Nenhum funcionário cadastrado. Não há folha para gerar o relatório.")
        return None
    if len(funcionarios) < config.MINIMO_FUNCIONARIOS:
        print(f"Cadastre pelo menos {config.MINIMO_FUNCIONARIOS} funcionários.")
        return None
    try:
        resultados = montar_dados_rh(funcionarios)
        cabecalho = relatorio_modelo.criar_cabecalho("rh", "Folha de pagamento", AUTORES)
        resumo = {
            chave: valor
            for chave, valor in resultados.items()
            if chave not in ("funcionarios", "folha")
        }
        # Exporta apenas os dados necessários à folha, sem CPF, RG ou endereço.
        caminho = relatorio_modelo.salvar_relatorio(
            cabecalho, montar_secoes_rh(resultados),
            {"folha": resultados["folha"]}, resumo, formato
        )
    except ValueError as erro:
        print(f"Não foi possível gerar o relatório: {erro}")
        return None
    else:
        if caminho is not None:
            print(f"Relatório gerado em: {caminho}")
        return caminho


def criar_funcionarios_exemplo():
    """Retorna uma lista de funcionários de exemplo (dados fictícios) para demonstração."""
    return [
        {"nome": "Ana Souza", "cpf": "11111111111", "rg": "1234567-89", "endereco": "Rua das Flores, 10 - Salvador",
         "telefone": "71 99999-0001", "filhos": 1, "cargo": "Operário", "horas": 176},
        {"nome": "Bruno Lima", "cpf": "22222222222", "rg": "2345678-90", "endereco": "Av. Paralela, 200 - Salvador",
         "telefone": "71 99999-0002", "filhos": 0, "cargo": "Operário", "horas": 150},
        {"nome": "Carla Mendes", "cpf": "33333333333", "rg": "3456789-01", "endereco": "Rua do Sol, 35 - Camaçari",
         "telefone": "71 99999-0003", "filhos": 2, "cargo": "Supervisor", "horas": 170},
        {"nome": "Diego Santos", "cpf": "44444444444", "rg": "4567890-12", "endereco": "Rua do Mar, 78 - Lauro de Freitas",
         "telefone": "71 99999-0004", "filhos": 3, "cargo": "Gerente", "horas": 160},
        {"nome": "Elisa Ramos", "cpf": "55555555555", "rg": "5678901-23", "endereco": "Av. Sete, 500 - Salvador",
         "telefone": "71 99999-0005", "filhos": 0, "cargo": "Diretor", "horas": 160},
    ]


def carregar_exemplos(funcionarios):
    """Adiciona os funcionários de exemplo à lista, ignorando CPFs que já existam."""
    adicionados = 0
    for exemplo in criar_funcionarios_exemplo():
        if not cpf_ja_cadastrado(funcionarios, exemplo["cpf"]):
            funcionarios.append(exemplo)
            adicionados += 1
    print(f"{adicionados} funcionário(s) de exemplo carregado(s).")
    return funcionarios


def menu_rh(funcionarios):
    """Coordena as ações do setor, sem alterar o dicionário do menu principal."""
    while True:
        print("\n=== RECURSOS HUMANOS ===")
        print(f"Funcionários cadastrados: {len(funcionarios)} (mínimo: {config.MINIMO_FUNCIONARIOS})")
        print("1 - Cadastrar funcionários")
        print("2 - Exibir folha de pagamento")
        print("3 - Gerar relatório (1-TXT / 2-JSON)")
        print("4 - Carregar funcionários fictícios de exemplo")
        print("0 - Voltar")
        opcao = utils.ler_opcao("Escolha: ", ["0", "1", "2", "3", "4"])
        try:
            if opcao == "1":
                cadastrar_varios(funcionarios)
            elif opcao == "2":
                exibir_folha(funcionarios)
            elif opcao == "3":
                if len(funcionarios) < config.MINIMO_FUNCIONARIOS:
                    print(f"Cadastre pelo menos {config.MINIMO_FUNCIONARIOS} funcionários antes de gerar o relatório.")
                    continue
                escolha = utils.ler_opcao("Formato (1-TXT / 2-JSON): ", ["1", "2"])
                formato = "txt" if escolha == "1" else "json"
                gerar_relatorio_rh({"funcionarios": funcionarios}, formato)
            elif opcao == "4":
                carregar_exemplos(funcionarios)
            elif not funcionarios:
                return None
            elif len(funcionarios) < config.MINIMO_FUNCIONARIOS:
                print(f"Complete o mínimo de {config.MINIMO_FUNCIONARIOS} funcionários.")
            else:
                return montar_dados_rh(funcionarios)
        except ValueError as erro:
            print(f"Erro: {erro}. Confira os dados e tente novamente.")


def executar(dados_sistema):
    """Recupera os funcionários e devolve os resultados ao main.py e ao front.py."""
    anteriores = dados_sistema.get("rh", {}).get("funcionarios", [])
    funcionarios = [dict(func) for func in anteriores]
    return menu_rh(funcionarios)


if __name__ == "__main__":
    try:
        executar({})
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado pelo usuário.")
