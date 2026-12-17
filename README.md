# Carangos S/A — Sistema de gestão industrial
Projeto final de Lógica de Programação · SENAI · Turma DS 105039

## Integrantes
| Integrante | Módulo | Arquivo principal |
|---|---|---|
| Célio Henrique Bacelar de Souza | Operacional e integração / frontend | `operacional.py` |
| Alex | Estoque de Insumos | `estoque.py` |
| Erick Carvalhal | Financeiro | `financeiro.py` |
| João Vitor | Recursos Humanos | `rh.py` |

Os arquivos compartilhados são mantidos pela equipe. Confirmem os nomes completos (especialmente o sobrenome de Alex, se ainda não estiver informado), os créditos e a identificação de cada colaborador antes da entrega. Cada integrante deve fazer seus próprios commits.

## Como executar
Requisito: **Python 3.10 ou superior**; apenas biblioteca padrão. Não há necessidade de `pip install`.

Abra o terminal na pasta que contém `main.py`:

```sh
python main.py
```

Para abrir a interface empresarial local no navegador:

```sh
python main.py --gui
```

Alternativa: `python front.py`. O endereço é mostrado no terminal. Ctrl+C encerra o servidor. No Windows, caso o comando `python` não seja reconhecido, teste `py -3 --version` e use `py -3 main.py --gui` ou `py -3 main.py`.

## Exemplo de uso
1. Operacional: cadastre a semana de produção pelos três turnos. Gere um relatório e volte ao menu.
2. Estoque: cadastre no mínimo 10 insumos. O sistema calcula consumo, custos e cobertura usando a produção média real. Gere relatório e volte ao menu.
3. Financeiro: escolha o mês e informe as despesas fixas. O sistema recebe custo de insumos e produção do Operacional/Estoque, ou solicita manualmente se faltarem. Gere relatório e volte ao menu.
4. RH: cadastre pelo menos 5 funcionários fictícios (ou carregue os exemplos), calcule a folha e gere relatório.
5. Ao retornar de cada setor, seus dados ficam disponíveis na sessão atual.

Siga [o roteiro de demonstração](docs/DEMONSTRACAO.md) para reproduzir os exemplos da nota. Se a produção ou os insumos mudarem, recalcule Estoque/Financeiro e emita relatórios atualizados. RH é independente; o Financeiro permite optar pela folha bruta informada por RH. A aplicação não persiste cadastros automaticamente: os relatórios são arquivos, não um banco de dados.

## Estrutura
- `main.py`: menu central e entrada para GUI com `--gui`.
- `config.py`: constantes, capacidade de produção e tabelas tributárias didáticas.
- `utils.py`: leitura validada e formatação.
- `relatorio_modelo.py`: grava os relatórios TXT e JSON em UTF-8.
- `operacional.py`, `estoque.py`, `financeiro.py`, `rh.py`: regras de negócio.
- `front.py`: interface local HTML/CSS/JS embutidos, reutiliza as funções dos setores.
- `docs/`: contratos, roteiro, checklist e quatro fluxogramas editáveis (`.drawio`) com PDFs.
- `relatorios/`: relatórios gerados pela execução dos módulos com dados acadêmicos fictícios.
- `tests/`: testes automatizados usando biblioteca padrão.

## Testes
```sh
python -m unittest discover -s tests -v
```

Os testes usam entradas simuladas e diretórios temporários para não modificar os relatórios existentes. Para testar cada módulo isoladamente: `python operacional.py`, `python estoque.py`, `python financeiro.py` ou `python rh.py`.

## Antes de entregar
- Revisar os [contratos de integração](docs/CONTRATOS.md) e o [checklist](docs/CHECKLIST.md).
- Abrir os quatro `.drawio` no Draw.io / diagrams.net e exportar novamente os PDFs pelo próprio aplicativo, se for necessário comprovar a exportação nativa. Os PDFs incluídos representam os mesmos diagramas.
- Conferir os nomes dos autores, relatórios e commits individuais. Não publicar CPF/endereço/telefone reais.
- Usar o repositório existente, [Carangos_sa](https://github.com/Bacelar-De-sza/Carangos_sa), e enviar o link no Google Sala de Aula. Prazo no enunciado: **17/12/2026 às 18h**.
- O ZIP não contém a pasta `.git`. Não reinicie o histórico do repositório atual.
 
> O sistema é acadêmico. Os valores de INSS e IRRF são exclusivamente as tabelas didáticas do enunciado, não tabelas legais vigentes.
