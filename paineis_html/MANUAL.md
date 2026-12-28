# Manual do estúdio de painéis

Para quem quer um painel e não quer escrever código. Você escreve o que quer ver, escolhe um modelo, ajusta os gráficos e
leva o resultado. Detalhes técnicos: [README](README.md).

## O caminho

```mermaid
flowchart TD
    A["1 · Você escreve o pedido<br/>com as suas palavras"] --> B{"De onde vêm os dados?"}
    B -- "fictícios" --> C["Dados fictícios<br/>para conhecer a tela"]
    B -- "Databricks" --> O["Você entra no Databricks<br/>pelo navegador"]
    B -- "arquivo CSV" --> V["A conta é feita<br/>na sua máquina, sem login"]
    O -- "pela Genie" --> D["A Genie escreve a consulta"]
    O -- "por tabela" --> T["Você escolhe a tabela, o que medir<br/>e como separar"]
    T --> E
    V --> G
    D --> E["O estúdio confere a consulta<br/>só leitura, sem dado pessoal,<br/>só fontes autorizadas"]
    E --> F["O Databricks dá os números<br/>com o seu acesso"]
    C --> G["2 · Você escolhe um dos quatro modelos"]
    F --> G
    M["Opcional: marca da empresa<br/>logo, cores e regras"] -.-> G
    G --> H["3 · Você troca gráfico, tamanho e ordem"]
    H --> I["4 · Como entregar<br/>o estúdio lê o seu acesso e recomenda"]
    I --> J["Arquivo HTML"]
    I --> K["Databricks App"]
    I --> L["Painel AI/BI"]
    I --> N["React + BFF<br/>nesta máquina ou num site da empresa"]
```

## Abrir

O estúdio roda no seu computador. Ele não tem endereço na internet, e ninguém mais consegue abri-lo.

```bash
python3 paineis_html/estudio.py servir
```

No topo da tela, escolha de onde vêm os dados: **dados fictícios**, **Databricks, pela Genie**, **Databricks, por tabela** ou
**arquivo CSV** ([como funciona cada um](#de-onde-vêm-os-dados)). Trocar a origem recomeça o painel, para nunca misturar
dados. Para já abrir na Genie:

```bash
python3 paineis_html/estudio.py servir --genie
```

O comando mostra o endereço, normalmente `http://127.0.0.1:8787`. Se ele já estiver em uso, o estúdio diz por quem, usa o
próximo livre e mostra o novo endereço. Se você escolher a porta (`servir 8800`) e ela estiver ocupada, ele para e
sugere uma livre. Para fechar, use Ctrl+C.

A tela começa com uma pergunta, **O que você quer fazer?**, e seis caminhos: **Criar um painel**, **Montar uma
apresentação**, **Refazer um relatório do Power BI**, **Melhorar um relatório**, **Mudar um indicador do Power BI** e **Trazer uma base
nova**. O último é feito com um agente: a tela explica os passos e dá a frase para começar. "Voltar ao início", no alto, traz você de volta. O selo no canto diz se os dados são fictícios, do Databricks ou do arquivo.

## Trazer um relatório do Power BI

Na tela inicial, clique em **Refazer um relatório do Power BI**:

1. cole o link do relatório, escolha o arquivo (`.pbit` é o mais simples; `.pbix` pede a biblioteca `pbixray`; com mais de 300 MB, escreva o
   caminho dele em vez de enviar) ou escreva o
   caminho de uma **pasta com vários relatórios** ou de um `.zip` com eles;
2. dê um apelido e clique em **Analisar relatório**. Isso não usa o Databricks. Uma pasta abre uma lista: clique em **Abrir**
   no relatório que quer ver;
3. siga a linha **O que fazer agora**, no alto. Ela diz o que falta e leva ao passo certo.

O relatório abre em seis passos. Cada um começa dizendo o que é, o que muda, se gasta cota e como voltar atrás.

| Passo | O que você faz |
|---|---|
| 1 · Entender | lê o que o relatório tem, os riscos e de onde vêm as tabelas, e liga o relatório ao Databricks. Não gasta cota |
| 2 · Decidir | escolhe as páginas e os indicadores que continuam, acrescenta os novos, e aprova ou recusa cada melhoria, com o seu nome |
| 3 · Construir | busca os números no Databricks e vê o relatório refeito. **Usa a sua conta e a cota do dia** |
| 4 · Conferir | compara com o Power BI: pelo arquivo, digita os números; pelo link, é automático. Também mede o tempo |
| 5 · Aprovar | quem responde pelo relatório confirma, com o nome, que ele pode ser usado. Número errado não se aprova, e ressalva pede um "li e aceito". Se o relatório ou a comparação mudar, a aprovação deixa de valer |
| 6 · Usar | baixa o HTML ou tudo. Sem a aprovação, sai como rascunho |

Aprovar uma melhoria só registra a decisão: quem faz aparece em cada uma. Quando ela estiver feita, a releitura do relatório confirma.

**Dado real ou fictício?** Com acesso à origem no Databricks, use **Buscar os números no Databricks**: são os dados reais.
O fictício é opcional, para ver o relatório enquanto a origem não chega. Os dois nunca se misturam: o número inventado não vai
para a conferência, nem para **Baixar HTML** e **Baixar tudo**.

Aplicar outra escolha apaga os números já buscados, a conferência e os dados fictícios, porque valiam para a escolha anterior.

O que ficar em branco na conferência sai como **não conferido**, nunca como certo. O que for erro de tradução, peça ao
agente para corrigir, com a skill `/migrar-powerbi`. Só o dono do relatório aceita uma diferença item por item, e isso continua sendo
feito no arquivo `decisoes.yml`, não na tela.

Para voltar a um relatório outro dia, abra a mesma caixa: **Relatórios já lidos nesta máquina** traz todos, com o parecer.

Os limites e o que cada arquivo traz estão em [powerbi_migracao](../powerbi_migracao/README.md).

## Entrar no Databricks

Na origem "Databricks, pela Genie", a tela mostra com que conta você está. Se não houver nenhuma:

1. cole o endereço do seu workspace, como aparece no navegador;
2. clique em **Entrar no Databricks** e faça o login na página do Databricks que abre. O estúdio não vê a sua senha;
3. volte à tela, que continua sozinha e mostra o seu nome.

| Situação | O que acontece |
|---|---|
| O computador já tem o perfil do projeto | a tela já abre com ele; "Entrar com outra conta" troca |
| Mais de um SQL warehouse | você escolhe na tela |
| Trocar de conta ou sair | o painel recomeça, e o que a conta anterior consultou é apagado da memória |
| "Sair" | apaga só o acesso criado por este botão; o perfil do projeto fica, e volta a valer quando o estúdio reabre |
| Sem conta no workspace, ou sem acesso ao espaço da Genie | não dá para buscar dados; a tela diz a quem pedir |

É preciso ter o [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html) instalado. O acesso fica na
configuração dele, só neste computador, para você não entrar toda vez. Num computador compartilhado, use "Sair".

## Usar

1. **Escreva o pedido.** Exemplo: "carteira em aberto, atraso por faixa e saldo por produto". Com a Genie, cada assunto
   vira uma pergunta, até quatro por painel. Pergunta sem resposta volta com sugestões. Por tabela ou por arquivo, em vez
   de escrever, você escolhe o que medir e como separar, e adiciona até quatro gráficos.
2. **Escolha um modelo:** Executivo (diretoria, uma tela), Por assunto (uma aba para cada), Mosaico (tudo junto) ou
   Relatório (cada gráfico com a tabela, para ler ou imprimir).
3. **Ajuste.** Em cada gráfico, troque a forma (linha, colunas, empilhadas, barras deitadas, cartão com tendência, mapa de calor, gráficos lado a lado, tabela; aparecem só as que cabem no dado), o tamanho e a
   ordem, ou tire o gráfico. Nada disso consulta o Databricks de novo.
4. **Entregue.** "Como entregar" recomenda o caminho. "Baixar HTML", "Baixar app React" e "Baixar especificação" levam
   o resultado.

## Se a conexão cair ou demorar

Enquanto o estúdio trabalha, uma barra mostra o que está sendo feito, quanto falta e há quanto tempo. **Cancelar** para em
poucos segundos e manda o Databricks parar a consulta. O que já estava na tela continua lá.

| O que a tela diz | O que aconteceu | O que fazer |
|---|---|---|
| "O Databricks está demorando para responder" | o Databricks está lento ou ligando o warehouse | esperar ou cancelar |
| "A conexão falhou. Tentando de novo" | queda curta | nada: o estúdio tenta mais três vezes |
| "A conexão com o Databricks caiu" | a internet ou a VPN caiu | conferir a rede e clicar em **Tentar de novo** |
| "Esperando o seu login na página da Microsoft", e nenhuma página abriu | o navegador não abriu sozinho | clicar em **Abrir o login da Microsoft**, na própria tela, ou em **Cancelar**; se a empresa bloqueia o login, use o `.pbit` |
| "O seu login no Databricks venceu" | o acesso passou da validade | clicar em **Entrar no Databricks** |
| "A cota diária do Databricks acabou" | a cota do dia acabou | tentar no dia seguinte |
| "Sem contato com o estúdio" | o comando `estudio.py servir` parou | abrir de novo no mesmo endereço; a tela volta sozinha |

Ao buscar os números de um relatório do Power BI, as consultas que já terminaram ficam guardadas por meia hora. A próxima
tentativa faz só as que faltaram. Os números anteriores só são trocados quando a busca termina inteira.

## Mudar um indicador do Power BI

Clique em **Mudar um indicador do Power BI**. Para treinar sem risco, use **Treinar com o projeto de exemplo**: é uma cópia de um projeto fictício.
Para o seu relatório, envie o `.pbix` ou o `.pbit`: a tela monta um projeto à parte, mostra o que veio e o que ficou de fora, e o seu arquivo não muda.
Para um relatório seu, escreva o caminho do projeto `.pbip` (no Power BI Desktop, *Salvar como > Projeto do Power BI*).

1. **Pedir.** Mude, crie ou troque o nome de um indicador e diga o motivo. Nada muda no projeto ainda.
2. **Ler e aprovar.** A tela mostra o que muda e se algum outro número mudou junto, com dados inventados. Se algo mudou sem explicação, não dá para
   aplicar. Se uma parte não pôde ser comparada, ela pede que você confirme que leu.
3. **Pronto.** O projeto foi alterado nesta máquina, com o nome de quem aprovou. **Desfazer** devolve ao que era. Publicar no Power BI
   continua com você.

A comparação pede a biblioteca `duckdb`. Sem ela, a tela diz que nada foi comparado.

## Montar uma apresentação

Com um painel aberto, clique em **Montar apresentação** e escolha para quem é. Os números são os que já estão na tela, sem gastar cota. Meta só
entra com a fonte dela, e o seu argumento é escrito sem números. A marca enviada ainda não entra nos slides.

De um relatório migrado do Power BI, a apresentação sai por comando, e ainda não por esta tela:
[como fazer](../powerbi_migracao/README.md#do-relatório-à-apresentação).

## Marca da empresa (opcional)

Abra "Marca da empresa" e informe o que tiver: logo, cores na ordem de uso, cores proibidas, fontes e regras.

| O que você informa | O que o estúdio faz |
|---|---|
| Logo (PNG, JPG ou SVG, até 300 kB) | põe no topo do painel; pede que você confirme que o arquivo é o oficial |
| Cores | usa na ordem; se faltarem, completa com cores do projeto e avisa |
| Cores proibidas | nunca as usa nos gráficos |
| Fontes | usa a fonte se o computador de quem abre já a tiver |
| Regras escritas | guarda junto do app React baixado, para uma pessoa conferir; **não as aplica sozinho** |

Cor difícil de ler ou parecida com a vizinha gera um aviso, não uma troca. A marca fica só na memória, até você tirá-la
ou fechar o estúdio. Para valer em todos os painéis do projeto, siga [docs/marca](../docs/marca/README.md).

## Como entregar

Responda quem vai ver e se os números precisam se atualizar. O estúdio lê o seu acesso (sem mudar nada e sem gastar
cota) e recomenda a primeira opção que cabe:

| Quem vai ver | Basta a foto de agora | Sempre atual |
|---|---|---|
| Só você | HTML | página no app que já existe → app novo → React nesta máquina |
| Colegas com acesso ao Databricks | HTML | página no app que já existe → app novo → AI/BI → React externo |
| Colegas sem acesso ao Databricks | HTML | AI/BI → React externo |
| Pessoas de fora | HTML | React externo |

**Se as pessoas querem perguntar**, e não só ver, escolha "Fazer perguntas em texto, com a Genie":

| Quem vai perguntar | Opções, da melhor para a última |
|---|---|
| Só você | Genie no Databricks → app oficial no Teams |
| Colegas com acesso ao Databricks | Genie no Databricks → app oficial no Teams → Genie num site da empresa → app próprio de conversa → bot próprio. Marcando o Teams, vêm primeiro o app oficial e o bot próprio |
| Colegas sem acesso, ou pessoas de fora | conversa num site, com conta técnica (a construir) |

Algumas opções trazem "Projetos para começar": exemplos de `databrickslabs` e `databricks-solutions`. São código sem
suporte da Databricks. Leia a licença antes de copiar.

Se nada couber, a resposta é o HTML, com o aviso de que ele não se atualiza. O que a leitura não consegue provar aparece
em "Confirmar antes", com a pessoa a quem pedir.

**A recomendação não publica nada.** Publicar um app ou um site é um passo à parte, com o sim do dono. O botão "Baixar
app React" dá a camada do painel para o AppKit, usada nos dois caminhos de app. O React fora do Databricks ainda não tem
gerador: falta o servidor do site (o BFF) e o login.

## De onde vêm os dados

| Opção na tela | Para quê | O que precisa |
|---|---|---|
| Dados fictícios | conhecer a tela | nada |
| Databricks, pela Genie | perguntar em texto | login, warehouse e acesso ao espaço da Genie do projeto |
| Databricks, por tabela | usar uma tabela, visão, visão materializada ou metric view que você já conhece | login, warehouse e leitura da fonte |
| Arquivo CSV | usar dados exportados de qualquer sistema | nada: a conta é feita na sua máquina |

**Por tabela:** digite o nome completo (`catalogo.esquema.tabela`) ou clique em **Escolher numa lista**, que mostra o que a sua conta
pode ver. Abrir a lista e a fonte não gasta cota; buscar os números gasta. Numa metric view, prefira as medidas dela: já têm a
definição oficial.

Há tabelas que repetem as mesmas linhas a cada dia, como a carteira em aberto. Somar dias diferentes infla o valor, então o estúdio já
abre essas fontes no dia mais recente e recusa a soma de vários dias, a menos que você marque "Todas as datas". Chave de
ligação (`produto_sk`) não aparece: para separar por nome, use uma visão ou metric view que já traga os nomes.

**Arquivo CSV:** até 30 MB, com os nomes das colunas na primeira linha. Aceita vírgula ou ponto decimal. Ao escolher o que medir, a
tela mostra o menor e o maior valor: confira ali se o número foi lido certo. O arquivo não é gravado nem enviado. O painel
sai só em HTML, porque o app React e a especificação consultam o Databricks. Planilha do Excel: salve antes como CSV.

Nas duas opções, coluna que parece dado pessoal não aparece, e o painel mostra só totais.

### Se algo estiver bloqueado na sua empresa

| O que está bloqueado | O que usar no lugar |
|---|---|
| A Genie, ou o espaço do projeto | Databricks, por tabela |
| Ver a lista de catálogos | o nome completo da tabela, digitado |
| Abrir a tabela pelo nome (comum no `hive_metastore`) | **Ler pelo warehouse**, que aparece junto do erro e usa a cota |
| O programa do Databricks, o login ou o warehouse | Arquivo CSV |
| Criar app ou publicar painel | o painel em HTML |
| O estúdio inteiro | a skill [`/painel-html`](README.md), pelo agente de código, com SQL de leitura |

## Microsoft Teams

Há um bot pronto no código: a pessoa escreve o pedido e recebe os números, um gráfico e o link do painel. Para ver a
conversa no navegador, sem Teams e com dados fictícios:

```bash
python3 paineis_html/estudio_teams.py simular
```

Ele ainda não está ligado a um Teams de verdade: pede registro no Azure, um servidor e o admin do Teams. Os passos, e quem
vê o quê, estão em [teams/README.md](teams/README.md). Os outros caminhos estão em
[PAINEL_HTML.md, seção 9](../referencias/fabrica_agentica/PAINEL_HTML.md#9-pedir-e-receber-pelo-microsoft-teams).

## Cuidados

- O arquivo baixado com os dados do Databricks tem dado real: não envie ao Git nem a quem não pode ver os números.
- Confira a pergunta antes de usar o número numa decisão: a Genie pode entender diferente do que você quis dizer. O
  rodapé do painel mostra a consulta de cada número.
