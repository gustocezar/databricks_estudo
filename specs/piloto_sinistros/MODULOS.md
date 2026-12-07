# Assessment por módulo · piloto_sinistros

> Gerado por `governanca/modulos.py avaliar` em 2026-12-06 (P50), sem rede: só as evidências da pasta e o progresso de TAREFAS.md. Não edite: rode de novo.

O que já existe a partir da base: 0 fato(s), 0 dimensão(ões), 0 metric view(s), 0 job(s) ou pipeline(s), 0 painel(éis) e 0 espaço(s) Genie.

| Módulo | Estado | Evidência | Recomendação |
|---|---|---|---|
| Núcleo · acesso, bases, cenário e descoberta (`nucleo`) | feito | 9 de 9 tarefas [x] em TAREFAS.md | nada a fazer |
| Layout físico e tuning das origens (`layout`) | opcional | nenhuma tabela com mais de 32 colunas; análise física ainda não gravada | opcional: escolha do dono |
| Regras de qualidade com vigência e triagem (`regras`) | feito | 3 de 3 tarefas [x] em TAREFAS.md | nada a fazer |
| Medalhão, barreira e estrela (`medalhao`) | aplicar | nenhum fato nem dimensão a partir da base: não há camada de consumo | aplicar |
| Qualidade medida (DQX) (`qualidade`) | em_andamento | 4 de 6 tarefas [x]; falta T4A.1, T4A.4 | terminar as tarefas que faltam |
| Descrição, tags e dado pessoal (`governanca`) | aplicar | 0 de 15 colunas descritas na origem; 2 com dado pessoal | aplicar |
| Modelo de dados, chaves e teste diário de unicidade (`modelo_dados`) | aplicar | 0 de 2 bases com chave declarada; o modelo novo precisa de chave provada | aplicar |
| Ontologia, metric views e Wiki (`semantica`) | aplicar | nenhuma metric view nem ontologia a partir da base | aplicar |
| Genie por público, com avaliação (`genie`) | opcional | nenhum espaço Genie usa a base | opcional: escolha do dono |
| Painéis por público (`paineis`) | opcional | nenhum painel lê a base | opcional: escolha do dono |
| Resiliência, tags de custo e conformidade (`operacao`) | aplicar | resiliência, tags de custo e conformidade valem para todo produto que entra em produção | aplicar |
| Sustentação e agendas (`sustentacao`) | aplicar | nenhum job atualiza o dado; vem junto com o medalhão | aplicar |
| Antes × depois (`antes_depois`) | em_andamento | 1 de 2 tarefas [x]; falta T9.2 | terminar as tarefas que faltam |

**Recomendados:** medalhao, qualidade, governanca, modelo_dados, semantica, operacao, sustentacao, antes_depois. Para planejar só eles:

    python3 governanca/modulos.py planejar --pasta specs/piloto_sinistros --recomendados

Ou escolha os módulos (`--modulos regras,qualidade`) ou todos (`--todos`). O núcleo e o antes × depois entram sempre, e as dependências entram sozinhas, a não ser que já estejam feitas ou atendidas pelo que existe.
