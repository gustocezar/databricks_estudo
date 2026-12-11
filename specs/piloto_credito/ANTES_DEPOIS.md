# Antes × depois do framework · Piloto C08 · carteira de crédito

> Gerado por `governanca/antes_depois.py gerar --dominio piloto_credito` em 2026-12-11 (E9, P49). Não edite: rode de
> novo. Cada número sai do arquivo citado na linha, gravado pelas etapas E0 a E8; "não medido" quer dizer que
> a etapa ainda não gravou a evidência. Só apelidos (R10).

9 de 9 dimensões medidas dos dois lados.

| Dimensão | Antes (base bruta) | Depois (com o framework) | Fontes |
|---|---|---|---|
| Base e camadas | 4 bases brutas, 881.516 linhas, sem camada de consumo | 38 ativos em 5 schemas (dq 7, gold 5, ontologia 14, regras 8, silver 4) | `specs/piloto_credito/descoberta.json` · `specs/piloto_credito/modelo_dados.json` |
| Chaves | 0 de 4 bases com chave declarada; 1 com chave única achada nos dados | 22 tabelas com chave (6 PK no Unity Catalog, 16 lógicas); 21 devem ser únicas e entram no teste diário da sonda (T7.5) | `specs/piloto_credito/descoberta.json` · `specs/piloto_credito/modelo_dados.json` |
| Relações | 3 relações sem FK declarada; 2 com órfãos (origem_b→origem_a 0.84%, origem_c→origem_b 7.81%) | 40 relacionamentos no modelo, 14 como FK no Unity Catalog | `specs/piloto_credito/descoberta.json` · `specs/piloto_credito/modelo_dados.json` |
| Descrição | 0 de 4 tabelas e 0 de 34 colunas descritas | 38 de 38 tabelas e 413 de 413 colunas descritas (100%) | `specs/piloto_credito/descoberta.json` · `specs/piloto_credito/auditoria_metadados.json` |
| Dado pessoal | 3 colunas com dado pessoal; a marcação por tag não foi lida nessa descoberta | 13 colunas com a tag dado_pessoal; 0 na ontologia | `specs/piloto_credito/descoberta.json` · `specs/piloto_credito/auditoria_metadados.json` |
| Qualidade | 3 incoerências achadas na descoberta (200.517 violações; as linhas distintas não foram medidas nessa descoberta) e 642 chaves nulas, sem regra que barre ou avise | 15 regras versionadas, com vigência e dono (9 de erro, que mandam a linha para a quarentena; 6 de aviso); medidas a cada execução: 14 de 21 checagens reprovaram linhas na execução de 2026-12-11 (7 em zero) | `specs/piloto_credito/descoberta.json` · `specs/piloto_credito/qualidade_conferencia.json` |
| Semântica | 0 entidades e 0 espaços Genie a partir das bases | 4 metric views, 36 Wikis e 6 Pages do glossário | `specs/piloto_credito/linhagem.json` · `specs/piloto_credito/modelo_dados.json` |
| Consumo | 0 espaços Genie e nenhum painel sobre as bases | 2 espaços Genie, 27 de 28 perguntas certas na avaliação (96%); 3 painéis AI/BI | `specs/piloto_credito/linhagem.json` · `specs/piloto_credito/genie/avaliacao.json` |
| Operação | nenhum job do domínio; 0 escritas registradas nas bases | job piloto_credito_medalhao com 5 execuções na linha de base, mediana de 6,21 min, meta às 07:30 e alerta de atraso | `specs/piloto_credito/descoberta.json` · `specs/piloto_credito/sustentacao_conferencia.json` |

## Como ler

- O **antes** é a base como chegou, lida pela descoberta (E1) e pela linhagem (E0), antes de qualquer objeto
  novo. O **depois** é o que está no catálogo de destino depois da E8.
- O que esta tabela não mede: custo (veja a FinOps do domínio), tempo de quem analisa e a leitura do cliente.
  Ganho de negócio entra só com o número do negócio, nunca estimado.
- Para a apresentação (P48), use esta tabela como fonte do slide de antes × depois e cite este arquivo.
