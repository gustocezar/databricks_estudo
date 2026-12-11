# Antes × depois do framework · Piloto de sinistros · só regras e qualidade (P50)

> Gerado por `governanca/antes_depois.py gerar --dominio piloto_sinistros` em 2026-12-11 (E9, P49). Não edite: rode de
> novo. Cada número sai do arquivo citado na linha, gravado pelas etapas E0 a E8; "não medido" quer dizer que
> a etapa ainda não gravou a evidência. Só apelidos (R10).

1 de 9 dimensões medidas dos dois lados; 8 fora do plano por módulos (`plano.json`, P50).

| Dimensão | Antes (base bruta) | Depois (com o framework) | Fontes |
|---|---|---|---|
| Base e camadas | 2 bases brutas, 65.081 linhas, sem camada de consumo | fora do plano (P50) | `specs/piloto_sinistros/descoberta.json` · `specs/piloto_sinistros/plano.json` |
| Chaves | 0 de 2 bases com chave declarada; 0 com chave única achada nos dados | fora do plano (P50) | `specs/piloto_sinistros/descoberta.json` · `specs/piloto_sinistros/plano.json` |
| Relações | 1 relações sem FK declarada; 1 com órfãos (origem_f→origem_e 0.37%) | fora do plano (P50) | `specs/piloto_sinistros/descoberta.json` · `specs/piloto_sinistros/plano.json` |
| Descrição | 0 de 2 tabelas e 0 de 15 colunas descritas | fora do plano (P50) | `specs/piloto_sinistros/descoberta.json` · `specs/piloto_sinistros/plano.json` |
| Dado pessoal | 2 colunas com dado pessoal; a marcação por tag não foi lida nessa descoberta | fora do plano (P50) | `specs/piloto_sinistros/descoberta.json` · `specs/piloto_sinistros/plano.json` |
| Qualidade | 3 incoerências achadas na descoberta (59 violações; as linhas distintas não foram medidas nessa descoberta) e 0 chaves nulas, sem regra que barre ou avise | 12 regras versionadas, com vigência e dono (5 de erro, que mandam a linha para a quarentena; 7 de aviso); medidas a cada execução: 10 de 12 checagens reprovaram linhas na execução de 2026-12-07 (2 em zero) | `specs/piloto_sinistros/descoberta.json` · `specs/piloto_sinistros/qualidade_conferencia.json` |
| Semântica | 0 entidades e 0 espaços Genie a partir das bases | fora do plano (P50) | `specs/piloto_sinistros/linhagem.json` · `specs/piloto_sinistros/plano.json` |
| Consumo | 0 espaços Genie e nenhum painel sobre as bases | fora do plano (P50) | `specs/piloto_sinistros/linhagem.json` · `specs/piloto_sinistros/plano.json` |
| Operação | nenhum job do domínio; 0 escritas registradas nas bases | fora do plano (P50) | `specs/piloto_sinistros/descoberta.json` · `specs/piloto_sinistros/plano.json` |

## Como ler

- O **antes** é a base como chegou, lida pela descoberta (E1) e pela linhagem (E0), antes de qualquer objeto
  novo. O **depois** é o que está no catálogo de destino depois da E8.
- O que esta tabela não mede: custo (veja a FinOps do domínio), tempo de quem analisa e a leitura do cliente.
  Ganho de negócio entra só com o número do negócio, nunca estimado.
- Para a apresentação (P48), use esta tabela como fonte do slide de antes × depois e cite este arquivo.
