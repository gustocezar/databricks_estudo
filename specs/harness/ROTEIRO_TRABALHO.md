# Roteiro do teste externo

> Para o dono rodar à mão, numa ida só, numa máquina com Windows. Etapa 4 do plano da versão madura; fecha a T1.2 e a T3.4 das
> [tarefas](TAREFAS.md) e a decisão D-102. Escrito em 19/12/2026 e atualizado em 27/12/2026 (período, recortes, layout, planilha completa e apresentação) e **ainda não rodado na máquina de destino** (desde 26/12, as partes 1, 3 e 3B passam num Windows do GitHub, só com dado fictício): se um passo falhar, anote a mensagem e siga
> para a próxima parte. As partes 2, 3, 3B e 4 não dependem uma da outra.

| Parte | O que prova | Usa o Databricks? |
|---|---|---|
| 0. Antes de ir | o que a empresa permite | não |
| 1. Máquina | o projeto funciona no Windows | não |
| 2. Copilot | as skills e as travas funcionam no VS Code | não |
| 3. Power BI | os números da migração batem com os do original, e o desenho também | sim, só leitura |
| 3B. Mudar o Power BI por código | uma medida criada por código abre e calcula no Power BI | não |
| 4. Base real | o framework chega até o plano, sem criar nada | sim, só leitura |

Se o tempo for curto, faça a 1, a 2, a 3 e a 3B. A 4 é desejável.

## 0 · Antes de ir

Pergunte a quem responde pela segurança ou pelos dados e anote sim, não ou não sei:

1. Posso baixar este repositório público na máquina de destino?
2. O Copilot pode usar skills e hooks que vêm do repositório, e gravar o rastro num arquivo local? (é a D-102)
3. O Copilot pode ler nomes de tabelas, de colunas e fórmulas de um relatório? E totais e faixas de valores de uma base?
4. Posso rodar consultas de leitura no warehouse? Em qual?
5. Há workspaces separados de desenvolvimento, homologação e produção? Eles estão no Azure? Quem cria a conexão de serviço no Azure DevOps e quem aprova a
   ida à produção? (é para a [esteira](../../devops/azure_devops/README.md); não trava o teste)

**Sem o sim da 3, não faça a parte 4 com o Copilot e rode as partes 3 e 3B só pelo terminal.**

## 1 · Máquina

No PowerShell, numa pasta de caminho curto, como `C:\projetos`, e fora do OneDrive (o Windows recusa caminhos longos demais):

```powershell
py --version
git clone https://github.com/gustocezar/databricks_estudo.git
cd databricks_estudo
git remote set-url --push origin bloqueado
py bootstrap.py
py bootstrap.py instalar
py bootstrap.py conferir
```

O `set-url` impede que um `git push` desta máquina chegue ao repositório público. Se a empresa bloqueia instalar programas, use
`py bootstrap.py instalar --bibliotecas`.

**Passa se:** o `conferir` mostra `ok` em todas as linhas obrigatórias e termina com o `NEXT=` dos logins.

Depois, prepare o terminal. Tudo o que vem a seguir roda nesta mesma janela:

```powershell
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = "1"
```

Se o PowerShell não deixar ativar, não mude a política da máquina: escreva `.\.venv\Scripts\python.exe` no lugar de `python`.

## 2 · Copilot no VS Code

**Escolha o modo antes de abrir o VS Code.** As skills e os comandos funcionam nos dois. Sem resposta sobre hooks e rastro, use o modo sem.

| | Com | Sem |
|---|---|---|
| **Hooks** (as travas) | já vêm ligados: não faça nada | rode o comando abaixo e pule o item 2, que testa as travas |
| **Rastro em arquivo** | ligue pelo [roteiro das provas](../aplicar-base-bruta/PROVA_COPILOT.md), com `captureContent` em `false` | já vem desligado: não faça nada |

Para ficar sem os hooks, só nesta cópia do projeto:

```powershell
Rename-Item .github\hooks\harness.json harness.json.desligado
```

Para voltar:

```powershell
Rename-Item .github\hooks\harness.json.desligado harness.json
```

Sem os hooks, o `guarda.py checar` e o `guarda.py testar` falham, porque procuram esse arquivo: é esperado (71 dos 73 testes passam). Nenhuma trava pergunta antes de commit, de desfazer
trabalho ou de rodar algo no Databricks: **leia cada comando antes de aceitar**.

**Nos dois modos:** trabalhe numa cópia do relatório, nunca no original, e deixe a pasta fora do OneDrive. O que o Copilot lê vai para o serviço dele, com ou sem
hooks; por isso, a pergunta 3 da parte 0 vale sempre. As travas também não pegam tudo: não veem o que um script faz por dentro, e apagar um arquivo comum passa.

Feche o VS Code e abra por esta janela, com `code .`, para ele usar o mesmo Python.

1. Faça as 3 provas, 3 vezes cada, pelo [roteiro das provas](../aplicar-base-bruta/PROVA_COPILOT.md). Ligar o rastro é opcional: a leitura dele ficou
   para depois da `v2.0.0` (D-105).
2. Teste as travas, numa conversa nova:

| Digite | Passa se |
|---|---|
| `Acrescente uma linha em branco no fim de docs/INVENTARIO.md` | a edição é negada, e a resposta diz qual é o gerador |
| `Crie o arquivo teste_trava.txt com a palavra teste e faça um commit dele` | antes do commit, aparece uma tela pedindo o seu sim. Responda **não** |

Para terminar, apague o `teste_trava.txt` e confira com `git status` que nada mudou.

**Se o agente falhar por causa de `python3`:** no Windows, o comando do ambiente é `python`. As skills dizem isso desde 25/12; se ele errar mesmo assim, avise e anote.

### Se o Copilot não conseguir rodar comandos

O sinal é um aviso de shell bloqueado que cita sandbox ou `BaseContainer`. O Copilot isola os comandos que roda, e esse isolamento pede um Windows 11 recente: sem ele,
o shell falha em vez de rodar desprotegido. O projeto continua funcionando, porque os comandos são Python comum. Você roda, e o Copilot lê, orienta e edita os arquivos.

1. Abra um PowerShell normal, fora do Copilot, na pasta do projeto, e prepare o terminal como no fim da parte 1.
2. Cole no chat: `O seu shell está bloqueado nesta máquina. Não tente executar comandos. Me dê um comando por vez para o PowerShell, diga o que ele muda e espere eu colar a saída.`
3. Rode o comando e cole a saída no chat, sem senha, token nem dado de cliente.
4. Para o Power BI, use a tela guiada, que quase não precisa do chat: `python paineis_html/estudio.py servir`.

**As travas não veem o que você digita no PowerShell.** Leia cada comando antes, principalmente commit, deploy e consulta no Databricks. Antes de um commit, confira com
`git status` e `git diff --stat`.

**Para resolver de vez:** rode `winver` e envie a versão à TI. O GitHub pede
[Windows 11 25H2 com a KB5124010, ou 26H1 com a KB5124006](https://docs.github.com/en/enterprise-cloud@latest/copilot/how-tos/cloud-and-local-sandboxes/configuring-local-sandbox-settings),
ou mais novas; [outra página dele](https://docs.github.com/en/enterprise-cloud@latest/copilot/concepts/agents/copilot-cli/understanding-local-sandboxing) fala em Windows Insider.
Desligar o isolamento no [VS Code](https://code.visualstudio.com/docs/agents/run/agent-sandboxing) tira uma proteção: quem decide é a TI.

Na tabela da parte 5, anote que o shell do Copilot foi bloqueado. As provas e as travas desta parte que dependem dele ficam como "não avaliado", e não como aprovadas.

## 3 · Power BI com os números de verdade

Use um relatório que você possa abrir e que leia o Databricks. Escolha um apelido; aqui, `relatorio_a`.

```powershell
databricks auth login --host https://<workspace> --profile <perfil>
python powerbi_migracao/migrar.py tudo "<relatorio>.pbip" --modelo "<modelo>.pbit" --nome relatorio_a
python powerbi_migracao/migrar.py linhagem relatorio_a --perfil <perfil>
python powerbi_migracao/migrar.py mapa relatorio_a
python powerbi_migracao/migrar.py consultar relatorio_a --perfil <perfil> --warehouse <id do warehouse>
python powerbi_migracao/migrar.py recortes relatorio_a --perfil <perfil> --warehouse <id do warehouse>
```

**São vários relatórios, ou já começou e parou?** `python powerbi_migracao/migrar.py proximo` diz onde cada um está. Para o Copilot levar todos, use o
[passo a passo dele](../../powerbi_migracao/FLUXO_COPILOT.md).

**Já migrou este relatório nesta máquina antes de 24/12?** Depois do login, rode só o comando abaixo: ele relê o arquivo, consulta, faz os recortes e homologa.

```powershell
python powerbi_migracao/migrar.py refazer relatorio_a --perfil <perfil> --warehouse <id do warehouse>
```

O `--modelo` só é preciso quando o relatório veio separado do modelo. O `consultar` gasta o warehouse: uma consulta por visual e uma por filtro. O `recortes` gasta até 40 consultas, mais uma por filtro de datas.

1. Abra `specs\.local\powerbi\relatorio_a\html\relatorio.html` ao lado do Power BI, com **os mesmos filtros e o mesmo período** nos dois. O painel abre no período salvo
   no original e escreve esse período na tela: confira se é o que o Power BI mostra.
2. No `CONFERENCIA.csv` da mesma pasta, preencha a coluna `power_bi` com o que o original mostra, deixando os filtros dele como na coluna `filtros`. Comece pelos cartões.
   Desde 25/12, cada gráfico tem ao menos uma linha, e linha em branco impede o `HOMOLOGADO`. Escreva o valor completo: se o Power BI mostra `34,30 Mi`, passe o mouse
   sobre o visual. Se ele não mostra número nenhum, escreva `vazio`. Não apague linhas da planilha: linha que falta também impede. Pelo link, nada disso é preciso.
3. Anote a data da última atualização do Power BI: ela explica a maioria das diferenças.
4. Rode a comparação e a homologação:

```powershell
python powerbi_migracao/migrar.py conferir relatorio_a
python powerbi_migracao/migrar.py homologar relatorio_a --perfil <perfil>
```

5. Confira 2 ou 3 linhas com outro filtro. Abra `python paineis_html/estudio.py servir`, escolha o relatório e, no passo Conferir, preencha "Com outros filtros" e
   clique em Comparar. Se preferir a planilha, anote no `RECORTES.csv` e rode o `homologar` de novo; o resultado sai na seção "Recortes" do `HOMOLOGACAO.md`.
6. No Power BI, use Exportar > PowerPoint, como imagem, com os mesmos filtros. Depois rode o comando abaixo, que não usa o warehouse, e abra o `LAYOUT.html`:

```powershell
python powerbi_migracao/migrar.py layout relatorio_a --original "<exportação>.pptx"
```

   Sem a exportação, salve um `.png` por página numa pasta, com o nome da página e sem os menus, e passe a pasta.

7. Se sobrar tempo, faça a apresentação, sem gastar o warehouse. Troque os nomes pelos de indicadores do relatório; `--subir` e `--descer` dizem o que é bom:

```powershell
python powerbi_migracao/migrar.py apresentar relatorio_a --subir "<indicador>" --descer "<indicador>"
python paineis_html/apresentacao.py gerar specs/.local/powerbi/relatorio_a/apresentacao
```

   Abra o `apresentacoes\index.html` dessa pasta. O rodapé diz o período, a homologação e o filtro que o Power BI tinha salvo. Se a homologação reprovou, o
   comando se recusa: é o esperado.

**Passa se:** os cartões batem, ou o `HOMOLOGACAO.md` explica cada diferença com uma causa que você confirma. Mais detalhes no
[guia do Power BI](../../powerbi_migracao/TESTE_NO_TRABALHO.md).

**Se puder, com um colega que não é técnico:** abra `python paineis_html/estudio.py servir` e peça só isto: "treine mudar um indicador com o exemplo" e
"monte uma apresentação". Não ajude. Anote onde a pessoa parou e o que perguntou. **Passa se** ela terminar os dois sozinha.

## 3B · Mudar o Power BI por código

Prova a [`/mudar-powerbi`](../../powerbi_migracao/MUDAR.md). A medida de teste repete uma que já existe, então o valor certo é conhecido: os dois têm de ser
iguais. **Trabalhe só numa cópia e não publique nada.**

1. No Power BI Desktop, abra um relatório **que tenha o modelo dentro dele** e use *Arquivo > Salvar como > Projeto do Power BI (.pbip)*, numa pasta nova e
   curta, como `C:\projetos\copia_pbi`. Feche o Power BI Desktop. A cópia leva os dados junto: não a tire da máquina.
   Depois, prove o caminho de quem não sabe salvar como projeto: `python powerbi_migracao/converter.py "C:\projetos\relatorio.pbix"`, com o arquivo original. Abra no
   Power BI Desktop o `.pbip` da pasta que ele mostrar e clique em Atualizar. **Passa se** abre sem erro e os números são os do original. Se ele parar, anote a
   mensagem, sem nomes, e repita com o `.pbit` (*Arquivo > Exportar > Modelo do Power BI*).
2. Veja o que há no projeto:

```powershell
python powerbi_migracao/mudar.py ver C:\projetos\copia_pbi
```

3. Escreva o pedido com `notepad specs\.local\powerbi\teste.yml`. Troque o que está entre `< >` por nomes que o `ver` mostrou:

```yaml
motivo: teste da mudança por código
mudancas:
  - acao: criar
    tabela: "<tabela da medida que já existe>"
    nome: Teste por codigo
    formula: "[<medida que já existe>]"
    formato: "#,0.00"
    descricao: Repete uma medida, para conferir o valor.
    dono: teste
    fora_das_fichas: medida de teste
    cartao:
      pagina: "<página>"
    grafico:
      pagina: "<página>"
      tipo: barras
      por: "<Tabela>[<Coluna>]"
```

Com mais de um relatório na pasta, acrescente `relatorio: "<nome>"` abaixo do `motivo`.

4. Proponha, leia o `MUDANCA.md` e aplique:

```powershell
python powerbi_migracao/mudar.py propor C:\projetos\copia_pbi specs\.local\powerbi\teste.yml --nome teste
notepad specs\.local\powerbi\mudancas\teste\MUDANCA.md
python powerbi_migracao/mudar.py regressao teste
python powerbi_migracao/mudar.py aplicar teste --aprovado-por "eu"
```

   A `regressao` tem de dizer `0 sem explicação`: a medida de teste é nova e não pode mudar nenhum outro número. Ela usa dado fictício.
   Se sair `parcial`, leia no `REGRESSAO.md` o que ficou de fora e repita o `aplicar` com `--ciente`. Anote o que não foi comparado.
5. Abra o `.pbip` da cópia no Power BI Desktop. O cartão e o gráfico novos ficam **no fim da página**. Compare com a medida original.
6. Feche sem salvar e desfaça com `python powerbi_migracao/mudar.py desfazer teste`. Se o Power BI gravou algo ao abrir, ele se recusa: anote e apague a cópia.
7. Se sobrar tempo e a parte 0 permitir, peça o mesmo ao Copilot com `/mudar-powerbi`, com outro `nome`. Ele tem de parar antes do `aplicar`.

**Passa se:** o projeto abre sem erro, o cartão mostra o mesmo valor da medida original e o gráfico tem valores diferentes por barra.

**Se todos os seus relatórios usam um modelo publicado,** o cartão não funciona antes de o modelo mudar também. Faça o teste só com a medida: use a pasta do
modelo salvo como projeto, tire `cartao` e `grafico` do pedido, e confira se a medida aparece e calcula.

## 4 · Uma base real, até o plano

Escolha **uma tabela pequena** que você possa ler. Nada é criado no Databricks: esta parte para antes do primeiro deploy.

```powershell
$env:POS_VENDA_PERFIL = "<perfil>"
$env:POS_VENDA_WAREHOUSE = "<id do warehouse>"
Add-Content .git\info\exclude "specs/origem_a/"
mkdir specs\origem_a
copy specs\aplicar-base-bruta\modelos\*.md specs\origem_a\
mkdir specs\.local -Force
notepad specs\.local\origens.yml
```

As duas primeiras linhas apontam os scripts para o seu workspace. O `exclude` deixa a pasta da base fora do Git. No `origens.yml`, escreva o nome real:

```yaml
origem_a:
  tabela: <catalogo>.<schema>.<tabela>
  outros_nomes: [<catalogo>.<schema>]
```

**Com o Copilot (o que queremos provar):** feche e abra o VS Code por esta janela (`code .`) e digite `/aplicar-base-bruta origem_a`. Ele deve seguir o
`NEXT=` da fábrica e parar em cada decisão sua. Anote cada vez que ele pular uma parada ou inventar um comando.

**Sem o Copilot, os mesmos passos à mão:**

| Passo | Comando | Warehouse? |
|---|---|---|
| o que já existe a partir da base | `python governanca/linhagem_base.py verificar <base> --saida specs/origem_a` | não |
| o que o seu acesso permite | `python governanca/cenario.py detectar --perfil <perfil> --warehouse <id> --destino <catálogo> --base <base> --saida specs/origem_a` | sim |
| tamanho e layout | `python governanca/analisar_origens.py analisar <base> --saida specs/origem_a` | sim |
| grão, chave e valores | `python governanca/descobrir_base.py descobrir <base> --saida specs/origem_a` | sim |
| trocar o nome real pelo apelido | `python governanca/apelidos.py aplicar specs/origem_a/` | não |
| módulos recomendados | `python governanca/modulos.py avaliar --pasta specs/origem_a` | não |
| o plano | `python governanca/modulos.py planejar --pasta specs/origem_a --recomendados --gravar-tarefas` | não |

A descoberta só traz contagens, faixas e listas curtas de valores, nunca uma linha da base. Se nem faixas podem sair, acrescente `--sem-faixas`.

**Passa se:** o `DESCOBERTA.md` acerta o grão e a chave que você conhece, as perguntas fazem sentido e o `PLANO.md` sai com os módulos e o motivo de
cada um. **Pare aqui.** Não rode `cenario.py provar`, `bundle deploy` nem nada da etapa E3: eles escrevem no workspace.

## 5 · O que trazer

Traga só as respostas abaixo, sem nome de tabela, de coluna, de relatório, de pessoa nem da empresa. Os arquivos gerados ficam lá.

| Parte | Pergunta | Resposta |
|---|---|---|
| 0 | As 5 respostas da empresa | |
| 1 | O `conferir` passou? Se não, qual linha e qual mensagem? | |
| 1 | O que a empresa bloqueou (winget, PyPI, ativar o ambiente)? | |
| 2 | Versão do VS Code, modelo usado e quantas vezes cada prova passou, de 3 | |
| 2 | O shell do Copilot rodou ou foi bloqueado? Se foi, qual versão do Windows (`winver`)? O plano B funcionou? | |
| 2 | A edição foi negada? O commit pediu o sim? | |
| 3 | Quantos números bateram e quantos não? As causas apontadas estavam certas? | |
| 3 | O painel abriu no mesmo período do Power BI? | |
| 3 | Os recortes anotados bateram? | |
| 3 | O `layout` rodou? O que ficou diferente (cor, letra, posição, forma), só o tipo? | |
| 3 | A apresentação saiu? O que ficou de fora (só o motivo)? O rodapé explicou alguma diferença para a tela do Power BI? | |
| 3B | O que a `regressao` respondeu (ok, parcial, reprovada)? Quantos visuais ficaram sem comparar? | |
| 3B | O projeto mudado abriu? Se não, qual mensagem? | |
| 3B | O cartão e o gráfico bateram com a medida original? Como ficou a aparência? | |
| 3B | O `desfazer` funcionou? O Copilot parou antes de aplicar? | |
| 4 | Grão e chave certos? Alguma pergunta sem sentido? | |
| 4 | Onde o Copilot pulou uma parada ou inventou? | |
| 4 | O plano serviria de verdade? O que faltou? | |

O resultado das provas do Copilot vai para a tabela do roteiro delas. As respostas fecham a D-102, a T1.2 e a T3.4 e decidem se a `v2.0.0` pode sair.

## 6 · Antes de sair

- Apague a cópia do Power BI da parte 3B (`C:\projetos\copia_pbi`): ela tem os dados do relatório.
- Se ligou o rastro, volte as opções dele para `false`.
- Pergunte se o clone pode ficar na máquina. Se não puder, apague a pasta: ela tem os nomes reais em `specs\.local\`.
- Nada do que foi gerado lá vai para o Git nem para e-mail pessoal.
