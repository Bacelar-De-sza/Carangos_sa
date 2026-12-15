# Checklist da avaliação

Baseado no enunciado do projeto final. Marcar apenas após implementar e testar.

## Operacional — operacional.py
- [ ] Cadastrar 18 lançamentos (6 dias × 3 turnos) em dicionário de listas; inteiro >= 0; confirmar S/N quando exceder capacidade diária.
- [ ] Calcular totais semanais, médias diárias, projeções mensais e anuais (geral e por turno).
- [ ] Calcular capacidade ideal, diferença, eficiência e classificação (geral e por turno).
- [ ] Simular dois e três turnos: 500 vs. 700/mês, ganho de 200 (+40%).
- [ ] Retornar `producao_diaria_media` e `producao_mensal_real` como floats.
- [ ] Gerar relatório com tabela semanal, projeções, comparação, eficiência, classificação e simulação.
- [ ] Testar: texto "dez", -3, 15 no turno noite (confirmar), formato inválido.
- [ ] Conferir exemplo do enunciado: total 155, média 25,83, projeção 645,83/mês e 7.750/ano, eficiência 92,26% (Adequada).

## Estoque — estoque.py
- [ ] Cadastrar ao menos 10 insumos em lista de dicionários com todos os campos do enunciado (código, nome, fabricação, fornecedor, quantidade, valor unitário, consumo por veículo).
- [ ] Bloquear código ou nome duplicado (normalizar espaços extras e maiúsculas/minúsculas); pesquisar código exato e nome parcial.
- [ ] Calcular valor em estoque individual e geral, consumo e custo diário/semanal/mensal/anual, cobertura em dias e status REPOR (<6 dias).
- [ ] Usar média real do Operacional; sem ela, usar capacidade ideal e informar a origem na tela e relatório.
- [ ] Retornar `custo_insumos_veiculo` como float; gerar relatório.
- [ ] Testar data inválida/futura, valor "abc"/0, duplicidade, pesquisa inexistente, consumo diário 0 sem divisão por zero.
- [ ] Conferir pneu do exemplo: 1.000 unidades, R$ 450,00, consumo 5 por veículo, produção 28/dia; cobertura 7,14 dias, custo/dia R$ 63.000,00.

## Financeiro — financeiro.py
- [ ] Cadastrar despesas fixas de água, luz, salários e impostos; calcular total.
- [ ] Obter custo de insumos e produção mensal real dos módulos anteriores ou solicitar manualmente se ausentes.
- [ ] Calcular custo unitário ideal, preço de venda com acréscimo de 50%, custo unitário real e diferença.
- [ ] Calcular receita, custo total, lucro bruto mensal/anual, sinalizar PREJUÍZO, ponto de equilíbrio com math.ceil.
- [ ] Gerar relatório.
- [ ] Testar despesa negativa/texto, produção 0 e execução antes dos demais módulos.
- [ ] Conferir exemplo: despesas R$ 490.000,00, insumos R$ 35.000,00/veículo, preço R$ 53.550,00 e equilíbrio 27 veículos/mês.

## RH — rh.py
- [ ] Cadastrar ao menos 5 funcionários com nome, CPF de 11 dígitos (com/sem pontuação, sem duplicidade), RG, endereço, telefone, filhos, cargo e horas (0–300).
- [ ] Calcular base proporcional até 160 horas, extras +50% somente para Operário/Supervisor.
- [ ] Calcular INSS progressivo, IRRF com dedução por filho e salário líquido.
- [ ] Relatório ordenado por nome com nome, cargo, bruto, extras, INSS, IRRF, líquido, paga IR (Sim/Não) e total da folha.
- [ ] Testar CPF com letras/tamanho errado/repetido, cargo inexistente, horas negativas ou 350, relatório sem funcionários.
- [ ] Conferir exemplo: operário, 176 h, 1 filho → bruto R$ 3.680,00, INSS R$ 329,10, IRRF R$ 49,57, líquido R$ 3.301,33.

## Requisitos gerais e entrega
- [ ] Menu principal no main.py e importação dos setores; cada setor testável isoladamente.
- [ ] Constantes e tabelas em config.py; validações reutilizadas de utils.py; sem global; funções com responsabilidade única e docstrings.
- [ ] Tratamento de exceções específicas, incluindo ValueError, ZeroDivisionError, KeyError/IndexError quando aplicável, falhas de gravação e Ctrl+C no main; sem except genérico vazio ou pass silencioso. Usar else e finally ao menos uma vez no projeto.
- [ ] Autores, turma e data no início de cada arquivo Python; comentários das regras de cálculo, nomes descritivos em português e snake_case.
- [ ] Cálculos em float sem arredondar antecipadamente; moeda brasileira e percentuais de duas casas na exibição.
- [ ] Modelo de relatório único; opção de relatório em cada menu de setor; arquivos UTF-8 com nome módulo_AAAAMMDD_HHMMSS.
- [ ] Pasta relatorios/ com pelo menos um relatório de cada setor; conjunto com ao menos um TXT e um JSON.
- [ ] Quatro fluxogramas feitos no Draw.io, exportados em PDF para docs/.
- [ ] README com nomes e responsabilidades reais, instrução python main.py e exemplo de uso.
- [ ] Testes integrados e histórico de commits dos quatro integrantes no GitHub.
- [ ] Professor com acesso ao repositório; link entregue no Google Sala de Aula até 17/12/2026 às 18h.

Os exemplos são referências didáticas do enunciado, não dados reais da empresa. Não gerar relatórios fictícios apenas para preencher a pasta: usar a execução dos módulos implementados, com dados de teste.
