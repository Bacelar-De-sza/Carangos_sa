import config
import relatorio_modelo
import utils

AUTORES = ["Nome do Aluno"]  # TODO: trocar pelo(s) seu(s) nome(s)


# ---------------------------------------------------------------- validação
def normalizar_cpf(texto):
    """Remove pontos/traço e valida: precisa ter exatamente 11 dígitos numéricos."""
    cpf = texto.strip().replace(".", "").replace("-", "")
    if not cpf.isdigit():
        raise ValueError("o CPF deve conter apenas números (pontos e traço são aceitos)")
    if len(cpf) != 11:
        raise ValueError("o CPF deve ter exatamente 11 dígitos")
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
    nomes = {cargo.lower(): cargo for cargo in config.VALOR_HORA}
    while True:
        digitado = input(f"Cargo ({', '.join(config.VALOR_HORA)}): ").strip().lower()
        try:
            cargo = nomes[digitado]
            config.VALOR_HORA[cargo]  # garante que existe na tabela
            return cargo
        except KeyError:
            print(f"Cargo inexistente. Escolha um destes: {', '.join(config.VALOR_HORA)}.")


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
            f"Horas trabalhadas no mês (0 a {config.HORAS_MAXIMAS_MES}): ",
            minimo=0, maximo=config.HORAS_MAXIMAS_MES),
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
    return valor_hora * min(horas, config.CARGA_HORARIA_PADRAO)


def calcular_horas_extras(cargo, valor_hora, horas):
    """Horas acima de 160 com +50%, só para cargos em CARGOS_COM_HORA_EXTRA."""
    if cargo not in config.CARGOS_COM_HORA_EXTRA or horas <= config.CARGA_HORARIA_PADRAO:
        return 0.0
    return (horas - config.CARGA_HORARIA_PADRAO) * valor_hora * (1 + config.ACRESCIMO_HORA_EXTRA)


def calcular_inss(salario_bruto):
    """INSS progressivo: cada faixa incide só sobre a parte do salário dentro dela (teto R$ 917,50)."""
    base = min(salario_bruto, config.INSS_TETO_SALARIO)
    desconto = 0.0
    inicio_faixa = 0.0
    for limite, aliquota in config.INSS_FAIXAS:
        if base > inicio_faixa:
            desconto += (min(base, limite) - inicio_faixa) * aliquota
        inicio_faixa = limite
    return min(desconto, config.INSS_TETO_DESCONTO)


def calcular_irrf(salario_bruto, inss, filhos):
    """IRRF = base x alíquota - dedução; base = bruto - INSS - 190 x filhos. Nunca negativo."""
    base_ir = salario_bruto - inss - config.DEDUCAO_POR_FILHO * filhos
    if base_ir <= 0:
        return 0.0
    for limite, aliquota, deducao in config.IRRF_FAIXAS:
        if base_ir <= limite:
            return max(base_ir * aliquota - deducao, 0.0)
    return 0.0


def calcular_folha_funcionario(func):
    """Calcula toda a folha de um funcionário e retorna um dicionário com os resultados."""
    try:
        valor_hora = config.VALOR_HORA[func["cargo"]]
    except KeyError:
        raise ValueError(f"cargo '{func['cargo']}' inexistente na tabela de valores-hora")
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
    folhas.sort(key=lambda f: f["nome"].lower())
    return folhas, sum(f["salario_liquido"] for f in folhas)


# ---------------------------------------------------------------- exibição / relatório
def _linha_folha(f):
    """Monta uma linha de texto da folha de um funcionário."""
    return (f"{f['nome']} | {f['cargo']} | Bruto {utils.formatar_moeda(f['salario_bruto'])} | "
            f"H.Extras {utils.formatar_moeda(f['horas_extras'])} | INSS {utils.formatar_moeda(f['inss'])} | "
            f"IRRF {utils.formatar_moeda(f['irrf'])} | Líquido {utils.formatar_moeda(f['salario_liquido'])} | "
            f"Paga IR: {f['paga_ir']}")


def exibir_folha(funcionarios):
    """Mostra a folha na tela. Sem funcionários: apenas informa."""
    if not funcionarios:
        print("Nenhum funcionário cadastrado. Cadastre ao menos um antes de ver a folha.")
        return
    folhas, total = calcular_folha(funcionarios)
    print("\n=== FOLHA DE PAGAMENTO ===")
    for f in folhas:
        print(_linha_folha(f))
    print(f"TOTAL DA FOLHA (líquido): {utils.formatar_moeda(total)}")


def gerar_relatorio_rh(funcionarios, formato):
    """Gera o relatório de RH (txt/json) via relatorio_modelo. Retorna o caminho ou None."""
    if not funcionarios:
        print("Nenhum funcionário cadastrado. Não há folha para gerar o relatório.")
        return None
    folhas, total = calcular_folha(funcionarios)
    cabecalho = relatorio_modelo.criar_cabecalho("rh", "Folha de pagamento", AUTORES)
    secoes = [
        {"titulo": "FOLHA POR FUNCIONÁRIO (ordem alfabética)", "linhas": [_linha_folha(f) for f in folhas]},
        {"titulo": "RESUMO", "linhas": [
            f"Funcionários: {len(folhas)} | Total da folha (líquido): {utils.formatar_moeda(total)}"]},
    ]
    resumo = {"quantidade_funcionarios": len(folhas), "total_folha_liquida": round(total, 2)}
    return relatorio_modelo.salvar_relatorio(cabecalho, secoes, {"folha": folhas}, resumo, formato)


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
    """Menu do módulo. Recebe e RETORNA a lista de funcionários (sem usar global)."""
    while True:
        print("\n=== RECURSOS HUMANOS ===")
        print("1 - Cadastrar funcionários\n2 - Exibir folha de pagamento\n3 - Gerar relatório (1-TXT / 2-JSON)\n4 - Carregar funcionários de exemplo\n0 - Voltar")
        opcao = utils.ler_opcao("Escolha: ", ["0", "1", "2", "3", "4"])
        try:
            if opcao == "1":
                cadastrar_varios(funcionarios)
            elif opcao == "2":
                exibir_folha(funcionarios)
            elif opcao == "3":
                formato = {"1": "txt", "2": "json"}[utils.ler_opcao("Formato (1-TXT / 2-JSON): ", ["1", "2"])]
                caminho = gerar_relatorio_rh(funcionarios, formato)
                if caminho:
                    print(f"Relatório gerado em: {caminho}")
            elif opcao == "4":
                carregar_exemplos(funcionarios)
            else:
                return funcionarios
        except ValueError as erro:
            print(f"Erro: {erro}.")
        else:
            pass
        finally:
            if opcao == "0":
                print("Retornando ao menu...")


if __name__ == "__main__":
    try:
        menu_rh(criar_funcionarios_exemplo())
    except KeyboardInterrupt:
        print("\nPrograma encerrado pelo usuário.")
