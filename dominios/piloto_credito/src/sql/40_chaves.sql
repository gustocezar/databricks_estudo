-- GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite, mude o gerador e rode `gerar`.
-- {catalogo_piloto} e {origem_a} a {origem_d} são apelidos (R10): o nome real entra só na execução.

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela DROP CONSTRAINT IF EXISTS fk_fact_posicao_parcela_data_sk;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela DROP CONSTRAINT IF EXISTS fk_fact_posicao_parcela_vencimento_sk;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela DROP CONSTRAINT IF EXISTS fk_fact_posicao_parcela_contrato_sk;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela DROP CONSTRAINT IF EXISTS fk_fact_posicao_parcela_cliente_sk;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento DROP CONSTRAINT IF EXISTS fk_fact_pagamento_data_sk;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento DROP CONSTRAINT IF EXISTS fk_fact_pagamento_contrato_sk;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento DROP CONSTRAINT IF EXISTS fk_fact_pagamento_cliente_sk;

ALTER TABLE {catalogo_piloto}.gold.dim_cliente DROP CONSTRAINT IF EXISTS pk_dim_cliente;

ALTER TABLE {catalogo_piloto}.gold.dim_contrato DROP CONSTRAINT IF EXISTS pk_dim_contrato;

ALTER TABLE {catalogo_piloto}.gold.dim_data DROP CONSTRAINT IF EXISTS pk_dim_data;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela DROP CONSTRAINT IF EXISTS pk_fact_posicao_parcela;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento DROP CONSTRAINT IF EXISTS pk_fact_pagamento;

ALTER TABLE {catalogo_piloto}.gold.dim_cliente ALTER COLUMN cliente_sk SET NOT NULL;

ALTER TABLE {catalogo_piloto}.gold.dim_cliente ADD CONSTRAINT pk_dim_cliente PRIMARY KEY (cliente_sk) RELY;

ALTER TABLE {catalogo_piloto}.gold.dim_contrato ALTER COLUMN contrato_sk SET NOT NULL;

ALTER TABLE {catalogo_piloto}.gold.dim_contrato ADD CONSTRAINT pk_dim_contrato PRIMARY KEY (contrato_sk) RELY;

ALTER TABLE {catalogo_piloto}.gold.dim_data ALTER COLUMN data_sk SET NOT NULL;

ALTER TABLE {catalogo_piloto}.gold.dim_data ADD CONSTRAINT pk_dim_data PRIMARY KEY (data_sk) RELY;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela ALTER COLUMN data_base SET NOT NULL;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela ALTER COLUMN contrato_id SET NOT NULL;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela ADD CONSTRAINT pk_fact_posicao_parcela PRIMARY KEY (data_base, contrato_id) RELY;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento ALTER COLUMN pagamento_id SET NOT NULL;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento ADD CONSTRAINT pk_fact_pagamento PRIMARY KEY (pagamento_id) RELY;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela ADD CONSTRAINT fk_fact_posicao_parcela_data_sk FOREIGN KEY (data_sk) REFERENCES {catalogo_piloto}.gold.dim_data;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela ADD CONSTRAINT fk_fact_posicao_parcela_vencimento_sk FOREIGN KEY (vencimento_sk) REFERENCES {catalogo_piloto}.gold.dim_data;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela ADD CONSTRAINT fk_fact_posicao_parcela_contrato_sk FOREIGN KEY (contrato_sk) REFERENCES {catalogo_piloto}.gold.dim_contrato;

ALTER TABLE {catalogo_piloto}.gold.fact_posicao_parcela ADD CONSTRAINT fk_fact_posicao_parcela_cliente_sk FOREIGN KEY (cliente_sk) REFERENCES {catalogo_piloto}.gold.dim_cliente;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento ADD CONSTRAINT fk_fact_pagamento_data_sk FOREIGN KEY (data_sk) REFERENCES {catalogo_piloto}.gold.dim_data;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento ADD CONSTRAINT fk_fact_pagamento_contrato_sk FOREIGN KEY (contrato_sk) REFERENCES {catalogo_piloto}.gold.dim_contrato;

ALTER TABLE {catalogo_piloto}.gold.fact_pagamento ADD CONSTRAINT fk_fact_pagamento_cliente_sk FOREIGN KEY (cliente_sk) REFERENCES {catalogo_piloto}.gold.dim_cliente;
