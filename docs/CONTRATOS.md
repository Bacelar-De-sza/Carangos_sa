# Contratos de integração

Este documento estabelece os acordos iniciais da equipe. Nomes internos de funções e variáveis podem ser escolhidos pelo responsável de cada módulo; as interfaces abaixo devem permanecer estáveis ou ser alteradas em comum acordo.

## 1. Entrada e saída dos setores

Todos os setores expõem `executar(dados_sistema)`, chamado pelo `main.py`.

- Entrada: `dict`, contendo as chaves `operacional`, `estoque`, `financeiro`, `rh`, cada uma inicialmente associada a `{}`.
- Saída: `dict` com resultados do setor (inclusive dados que precisam ser recuperados em nova visita) ou `None` se não houver novos resultados. Ao atualizar o resultado, preservar os dados anteriores necessários, pois o main substitui o dicionário do setor.
- Não usar `global`, não modificar diretamente o dicionário central nem importar outros setores. Os dados circulam pelo main.
- Ao iniciar o setor, recuperar os resultados anteriores com `dados_sistema.get("nome_do_setor", {})`, quando necessário.
- Cada setor tem seu menu, inclusive a opção de gerar relatório TXT/JSON, e retorna ao main ao sair do menu interno.

## 2. Dados compartilhados obrigatórios

| Origem | Chave exata no retorno | Tipo | Destino |
|---|---|---|---|
| Operacional | `producao_diaria_media` | `float` | Estoque |
| Operacional | `producao_mensal_real` | `float` | Financeiro |
| Estoque | `custo_insumos_veiculo` | `float` | Financeiro |

RH não é dependência obrigatória do Financeiro. A despesa de salários é solicitada pelo Financeiro.

Exemplo de retorno do Operacional (variáveis calculadas dentro de `executar`):

```python
return {
    "producao_diaria_media": media_diaria,
    "producao_mensal_real": projecao_mensal,
    # acrescentar os demais resultados necessários para o relatório e o menu
}
```

Exemplo de leitura no Estoque:

```python
from config import CAPACIDADE_TOTAL_DIARIA

producao_diaria = dados_sistema.get("operacional", {}).get("producao_diaria_media")
if producao_diaria is None:
    producao_diaria = CAPACIDADE_TOTAL_DIARIA
    # Informar na tela e no relatório que a base é a capacidade ideal.
```

O Financeiro recupera `dados_sistema.get("operacional", {}).get("producao_mensal_real")` e `dados_sistema.get("estoque", {}).get("custo_insumos_veiculo")`. Se algum for `None`, solicitar manualmente. Zero é um valor válido, diferente de `None`; tratar divisão por zero conforme o enunciado.

Não retornar números como texto, com `R$`, porcentagem ou arredondamento antecipado. Contagens cadastradas são inteiros; médias, projeções, custos e percentuais são floats. CPF, RG e telefone são strings. Em relatórios JSON, usar estruturas serializáveis (listas, dicionários, números finitos, strings, booleanos ou `None`).

## 3. Configurações compartilhadas

Consulte `config.py` para os nomes exatos. Exemplos:

- `DIAS_SEMANA`, `DIAS_MES`, `MESES_ANO`, `DIAS_ANO`, `DIAS_OPERACAO`, `TURNOS`.
- `CAPACIDADE_DOIS_TURNOS`, `PERCENTUAL_TERCEIRO_TURNO`, `CAPACIDADE_MENSAL_POR_TURNO`, `CAPACIDADE_TOTAL_MENSAL`, `CAPACIDADE_TOTAL_DIARIA`.
- `EFICIENCIA_EXCELENTE`, `EFICIENCIA_ADEQUADA`, `COBERTURA_MINIMA_DIAS`, `MINIMO_INSUMOS`, `PERCENTUAL_LUCRO`.
- `MINIMO_FUNCIONARIOS`, `HORAS_PADRAO`, `HORAS_MAXIMAS`, `CPF_DIGITOS`, `PERCENTUAL_HORA_EXTRA`, `VALOR_HORA_CARGOS`, `CARGOS_COM_HORA_EXTRA`, `DEDUCAO_DEPENDENTE`, `TABELA_INSS`, `TABELA_IRRF`, `TETO_BASE_INSS`, `TETO_DESCONTO_INSS`.

As capacidades de manhã, tarde e noite em `config.py` são mensais. Calcular capacidade diária dividindo por `DIAS_MES`, semanal multiplicando a diária por `DIAS_SEMANA` e anual multiplicando a mensal por `MESES_ANO`. As alíquotas de impostos, lucro e hora extra estão em frações; os limites de eficiência estão na escala 0–100.

## 4. Ferramentas disponíveis em utils.py

| Função | Retorno | Regra |
|---|---|---|
| `ler_inteiro(mensagem, minimo=None, maximo=None)` | `int` | Limites inclusivos |
| `ler_float(mensagem, minimo=None, maximo=None)` | `float` | Limites inclusivos; ponto ou vírgula decimal, sem milhares |
| `ler_texto(mensagem)` | `str` | Texto não vazio |
| `ler_data(mensagem)` | `str` | DD/MM/AAAA, data existente e não futura |
| `ler_opcao(mensagem, opcoes)` | `str` | Retorna a opção válida, ex.: `"S"` ou `"1"` |
| `formatar_moeda(valor)` | `str` | Ex.: `R$ 1.234,56` |
| `formatar_percentual(valor)` | `str` | Ex.: `92,26%`, valor de entrada na escala 0–100 |

Regras de negócio específicas (duplicidade, confirmação de excesso, valor unitário estritamente positivo, CPF etc.) continuam a cargo dos setores. `minimo=0` permite zero; não basta para exigir valor maior que zero.

## 5. Relatórios

Funções compartilhadas:

```python
criar_cabecalho(modulo, titulo, autores)
gerar_txt(cabecalho, secoes)
gerar_json(cabecalho, dados, resumo)
salvar_relatorio(cabecalho, secoes, dados, resumo, formato)
```

Cada setor mantém `gerar_relatorio_<modulo>(dados, formato)`. Exemplo de uso do modelo (somente uma demonstração, não relatório final):

```python
from relatorio_modelo import criar_cabecalho, salvar_relatorio

cabecalho = criar_cabecalho("operacional", "Produção semanal", ["Nome do autor"])
secoes = [{"titulo": "RESUMO", "linhas": ["Exemplo de texto"]}]
formato = "txt"  # ou "json", converter a opção de menu 1/2 antes
try:
    caminho = salvar_relatorio(cabecalho, secoes, {}, {}, formato)
    if caminho is not None:
        print(f"Relatório salvo: {caminho}")
except ValueError as erro:
    print(f"Não foi possível gerar o relatório: {erro}")
```

Somente o modelo escreve arquivos. Ele devolve o caminho (`str`) quando grava e `None` em falha de gravação (`OSError`). Formato inválido levanta `ValueError`; o setor deve tratar. O conteúdo de cada relatório deve atender às funcionalidades do próprio módulo.

## 6. Testes individuais

Executar `python operacional.py`, `python estoque.py`, `python financeiro.py` ou `python rh.py` para testar o respectivo setor isoladamente. Cada arquivo tem um bloco `if __name__ == "__main__":`. Para testar Financeiro com dados simulados, use um dicionário de teste nesse bloco; não use esses dados na execução oficial do `main.py`.

Na integração, testar a ordem Operacional → Estoque → Financeiro, a ordem inversa, produção zero e nova execução dos setores. Se a produção mudar depois do Estoque, recalcular os indicadores dependentes antes de emitir os relatórios finais.
