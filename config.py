# Autor(es): Célio Henrique Bacelar de Souza, Alex, Erick Carvalhal e João Vitor | Turma: DS 105039 | Data: 16/12/2026
"""Constantes e regras didáticas da fábrica Carangos S/A."""

EMPRESA = "Carangos S/A"
DIAS_SEMANA = 6
DIAS_MES = 25
MESES_ANO = 12
DIAS_ANO = DIAS_MES * MESES_ANO
DIAS_OPERACAO = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado")
TURNOS = ("manha", "tarde", "noite")

CAPACIDADE_DOIS_TURNOS = 500.0  # veículos/mês
PERCENTUAL_TERCEIRO_TURNO = 0.40
CAPACIDADE_MANHA = CAPACIDADE_DOIS_TURNOS / 2
CAPACIDADE_TARDE = CAPACIDADE_DOIS_TURNOS / 2
CAPACIDADE_NOITE = CAPACIDADE_DOIS_TURNOS * PERCENTUAL_TERCEIRO_TURNO
CAPACIDADE_MENSAL_POR_TURNO = {
    "manha": CAPACIDADE_MANHA,
    "tarde": CAPACIDADE_TARDE,
    "noite": CAPACIDADE_NOITE,
}
CAPACIDADE_TOTAL_MENSAL = sum(CAPACIDADE_MENSAL_POR_TURNO.values())
CAPACIDADE_TRES_TURNOS = CAPACIDADE_TOTAL_MENSAL
CAPACIDADE_TOTAL_DIARIA = CAPACIDADE_TOTAL_MENSAL / DIAS_MES
EFICIENCIA_EXCELENTE = 95.0  # escala de 0 a 100
EFICIENCIA_ADEQUADA = 85.0

MINIMO_INSUMOS = 10
COBERTURA_MINIMA_DIAS = DIAS_SEMANA
PERCENTUAL_LUCRO = 0.50  # acréscimo sobre o custo ideal

MINIMO_FUNCIONARIOS = 5
HORAS_PADRAO = 160
HORAS_MAXIMAS = 300
CPF_DIGITOS = 11
PERCENTUAL_HORA_EXTRA = 0.50
VALOR_HORA_CARGOS = {
    "Operário": 20.0,
    "Supervisor": 45.0,
    "Gerente": 70.0,
    "Diretor": 100.0,
}
CARGOS_COM_HORA_EXTRA = ("Operário", "Supervisor")
DEDUCAO_DEPENDENTE = 190.0

# Tabelas didáticas do enunciado, não tabelas oficiais de tributos.
# INSS: (limite superior da faixa, alíquota sobre a parcela da faixa).
TABELA_INSS = (
    (1500.0, 0.075),
    (3000.0, 0.09),
    (4500.0, 0.12),
    (8000.0, 0.14),
)
TETO_BASE_INSS = TABELA_INSS[-1][0]
TETO_DESCONTO_INSS = 917.50
# IRRF: (limite superior da base, alíquota, parcela a deduzir).
# None representa a última faixa, sem limite superior.
TABELA_IRRF = (
    (2500.0, 0.0, 0.0),
    (3500.0, 0.075, 187.50),
    (4500.0, 0.15, 450.0),
    (5500.0, 0.225, 787.50),
    (None, 0.275, 1062.50),
)
