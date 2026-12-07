# Testes de reaplicação do framework

Estes ensaios usam duas bases fictícias, locação de equipamentos e consumo de energia, e tabelas locais para testar o comportamento esperado de um projeto consumidor. As pastas dos projetos são temporárias. Da raiz do repositório, use um ambiente Python 3.12 ou superior com PyYAML e DuckDB. A rodada de 07/12 usou PyYAML 6.0.3 e DuckDB 1.4.4.

```sh
python3 -m pip install 'PyYAML==6.0.3' 'duckdb==1.4.4'
python3 -B analise_independente/teste_reaplicacao/testar_planos.py
python3 -B analise_independente/teste_reaplicacao/testar_qualidade.py
python3 -B analise_independente/teste_reaplicacao/testar_observabilidade.py
```

| Comando | O que confere | Resultado em `b0baff1` |
|---|---|---|
| `testar_planos.py` | Mede as mesmas 12 linhas com o gerador de descoberta e entrega os dois perfis à CLI. Exercita `modulos.py avaliar` e `planejar` pela CLI. Compara as tarefas com o catálogo, marca progresso e verifica o efeito de repetir, ampliar ou reduzir o escopo. | 3 de 6 passaram. A ampliação, a preservação dos arquivos após uma recusa e a repetição idêntica falharam. |
| `testar_qualidade.py` | Valida dois catálogos, gera os arquivos DQX, executa seus filtros e expressões em SQLite e calcula a nota diária com a função da P51. Os gabaritos por registro e por dia estão no teste. | 24 de 24 julgamentos e 6 de 6 notas corretos. A troca dos arquivos entre os domínios também foi detectada. |
| `testar_observabilidade.py` | Executa o corpo das consultas geradas em DuckDB. Testa também os critérios de maturidade contra um catálogo com P0 e um relatório parcial. | Os 4 critérios de aceitação falharam. A saída identifica o valor obtido e o esperado em cada caso. |

Os testes de aceitação retornam código 1 quando o comportamento difere do esperado. Após uma correção, repita os mesmos comandos e confira o caso que mudou. Os três programas são independentes do job `verificacoes` do CI. [Análise e critérios de correção](../rodada_2026-12-07/README.md)
