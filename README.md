# Carangos S/A — Projeto final de Lógica de Programação

Sistema acadêmico em Python para simular quatro setores de uma fábrica automotiva.

> **Estado atual:** estrutura inicial de desenvolvimento. O menu principal, as constantes, as funções auxiliares e o modelo de relatórios estão disponíveis. Os quatro módulos de negócio ainda devem ser implementados e testados por seus responsáveis.

## Equipe

| Integrante | Módulo | Arquivo | Apoio sugerido |
|---|---|---|---|
| Preencher (líder da integração) | Operacional | `operacional.py` | `main.py`, `config.py` |
| Preencher | Estoque | `estoque.py` | `utils.py` |
| Preencher | Financeiro | `financeiro.py` | `relatorio_modelo.py` |
| Preencher | Recursos Humanos | `rh.py` | `README.md` |

Turma: preencher. Professor: Washington. Cada integrante deve identificar a autoria no início dos arquivos em que trabalhar e realizar seus próprios commits.

## Como executar

Requer Python 3.10 ou superior (uso de `match/case`). Não exige instalar bibliotecas externas.

No terminal, dentro da pasta `carangos_sa`:

```bash
python main.py
```

Exemplo de uso planejado para a versão final: escolher `1` para cadastrar a produção de segunda a sábado; retornar ao menu; escolher `2` para cadastrar insumos e calcular seu consumo; escolher `3` para calcular os resultados financeiros; escolher `4` para calcular a folha de pagamento. Em cada setor, gerar relatório TXT ou JSON. Escolher `0` para sair.

Na base inicial, os setores exibem uma mensagem de desenvolvimento e retornam ao menu, sem inventar resultados.

## Arquitetura

- `main.py`: menu principal e dicionário `dados_sistema`.
- `config.py`: constantes e tabelas didáticas do enunciado.
- `utils.py`: leitura, validação e formatação.
- `relatorio_modelo.py`: único arquivo que grava relatórios.
- `operacional.py`, `estoque.py`, `financeiro.py`, `rh.py`: lógica dos setores.
- `docs/`: contratos, checklist e futuros fluxogramas em PDF.
- `relatorios/`: relatórios gerados durante os testes (incluir na entrega).

## Antes de começar

Leia [Contratos de integração](docs/CONTRATOS.md) para não quebrar a comunicação entre módulos. Consulte [Guia de Git](docs/GIT.md) para trabalhar na sua branch e [Checklist](docs/CHECKLIST.md) antes da entrega.

Prazo do enunciado: **17/12/2026 às 18h**. Entrega: link do repositório GitHub no Google Sala de Aula, com acesso para o professor e commits individuais. Os dados de funcionários e outros cadastros de teste devem ser fictícios; não publique informações pessoais reais.
