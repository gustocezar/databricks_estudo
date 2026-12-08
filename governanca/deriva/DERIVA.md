# Deriva do deploy (N79)

Gerado por `python3 governanca/deriva_deploy.py verificar --gravar` (só leitura, pela API). Compara a cópia do workspace de cada arquivo que roda (`src/`, `resources/`, `databricks.yml` e os arquivos citados nos YAML do bundle) com o Git, mesmo quando o commit do deploy é o de hoje (N82, N84). Falha de leitura sai como "não verificado", nunca como em dia.

| Bundle (pasta) | Commit do deploy | Situação | Arquivos com deriva |
|---|---|---|---|
| `carga_diaria` | `631618e` | em dia no que roda (docs ou gerador mudaram) | - |
| `conformidade` | `9eabd31` | em dia no que roda (docs ou gerador mudaram) | - |
| `dominios/piloto_credito` | `a0750ff` | em dia | - |
| `dominios/piloto_sinistros` | `a0750ff` | em dia | - |
| `dqx_codigo` | `a7191d5` | em dia no que roda (docs ou gerador mudaram) | - |
| `dqx_studio/painel` | `d1f925d` | em dia no que roda (docs ou gerador mudaram) | - |
| `medalhao` | `5519b76` | em dia | - |
| `paineis_financeiros` | `a5a89ff` | em dia no que roda (docs ou gerador mudaram) | - |
| `sustentacao` | `52c9625` | em dia no que roda (docs ou gerador mudaram) | - |
| `tuning` | `5237d58` | em dia | - |
