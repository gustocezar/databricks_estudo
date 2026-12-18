# Deriva do deploy (N79)

Gerado por `python3 governanca/deriva_deploy.py verificar --gravar` (só leitura, pela API). Compara a cópia do workspace de cada arquivo que roda (`src/`, `resources/`, `databricks.yml` e os arquivos citados nos YAML do bundle) com o HEAD do Git, não com a cópia local, mesmo quando o commit do deploy é o de hoje (N82, N84). Falha de leitura sai como "não verificado", nunca como em dia.

| Bundle (pasta) | Commit do deploy | Situação | Arquivos com deriva |
|---|---|---|---|
| `carga_diaria` | `53d4df3` | em dia | - |
| `conformidade` | `1a94e6e` | em dia no que roda (docs ou gerador mudaram) | - |
| `dominios/piloto_credito` | `0b49283` | em dia | - |
| `dominios/piloto_sinistros` | `a0750ff` | em dia | - |
| `dqx_codigo` | `be1c664` | em dia no que roda (docs ou gerador mudaram) | - |
| `dqx_studio/painel` | `773f109` | em dia no que roda (docs ou gerador mudaram) | - |
| `finops` | `17e4afe` | em dia no que roda (docs ou gerador mudaram) | - |
| `medalhao` | `a27dd4b` | em dia | - |
| `paineis_financeiros` | `a27dd4b` | em dia | - |
| `sustentacao` | `0b49283` | em dia | - |
| `tuning` | `a27dd4b` | em dia | - |
