-- GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite, mude o gerador e rode `gerar`.
-- {catalogo_piloto} e {origem_a} a {origem_d} são apelidos (R10): o nome real entra só na execução.

CREATE SCHEMA IF NOT EXISTS {catalogo_piloto}.silver COMMENT 'Piloto C08: dados limpos pela barreira das regras de erro, deduplicados (E3)';

CREATE SCHEMA IF NOT EXISTS {catalogo_piloto}.gold COMMENT 'Piloto C08: estrela do desenho 3, fatos de posição e de pagamento com dimensões conformadas (E3)';

CREATE SCHEMA IF NOT EXISTS {catalogo_piloto}.dq COMMENT 'Piloto C08: quarentena da barreira e métricas de qualidade das regras (E3, E4A)';
