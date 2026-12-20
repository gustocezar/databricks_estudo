// Gerado por paineis_html/painel_html.py appkit a partir do painel.yml: não edite, gere de novo.
export type Widget = {
  tipo: string; titulo?: string; nota?: string; texto?: string; dataset?: string;
  coluna?: string; agregacao?: string; comparacao?: string; rotulo_comparacao?: string; formato?: string;
  x?: string; y?: string | string[]; serie?: string; categoria?: string; rotulo?: string;
  rotulos?: Record<string, string>; empilhada?: boolean; eixo_zero?: boolean; ordenar?: string; altura?: number; largura: number; ficha?: string;
  colunas?: { coluna: string; rotulo?: string; formato?: string }[];
  meta?: string;
  motor?: { tipo: string; colunas: { nome: string; rotulo: string; papel: string; f: { t: string; casas?: number; pre?: string } }[] };
};

// Cores de docs/marca/marca.json (paleta do projeto), na ordem fixa: a cor segue a entidade.
export const CORES: string[] = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"];

export const PAINEL: {
  titulo: string; descricao: string; pedido: string;
  paginas: { nome: string; widgets: Widget[] }[];
  datasets: { nome: string; fonte: string; sql: string }[];
} = {
  "titulo": "Carteira em aberto e recuperação",
  "descricao": "Visão mensal da carteira de parcelas pendentes, da faixa de atraso e do que foi recuperado, para a diretoria.",
  "pedido": "Quero ver como está a carteira em aberto, se o saldo está subindo, quanto já passou de 60 dias, a composição por faixa de atraso nos últimos 6 meses, a recuperação por forma de pagamento e por safra, e um quadro por produto.",
  "paginas": [
    {
      "nome": "Visão geral",
      "widgets": [
        {
          "tipo": "kpi",
          "titulo": "Saldo no último fechamento",
          "dataset": "ds_evolucao",
          "coluna": "saldo_em_aberto",
          "agregacao": "ultimo",
          "comparacao": "anterior",
          "rotulo_comparacao": "frente ao mês anterior",
          "formato": "moeda",
          "largura": 3,
          "ficha": "ficha: saldo_em_aberto · semiaditivo"
        },
        {
          "tipo": "kpi",
          "titulo": "Pendências no último fechamento",
          "dataset": "ds_evolucao",
          "coluna": "pendencias_em_aberto",
          "agregacao": "ultimo",
          "comparacao": "anterior",
          "rotulo_comparacao": "frente ao mês anterior",
          "formato": "quantidade",
          "largura": 3,
          "ficha": "ficha: pendencias_em_aberto · semiaditivo"
        },
        {
          "tipo": "kpi",
          "dataset": "ds_evolucao",
          "coluna": "pct_saldo_acima_60_dias",
          "agregacao": "ultimo",
          "comparacao": "anterior",
          "rotulo_comparacao": "frente ao mês anterior",
          "formato": "percentual",
          "largura": 3,
          "titulo": "Percentual do saldo acima de 60 dias",
          "ficha": "ficha: pct_saldo_acima_60_dias · não aditivo (razão)"
        },
        {
          "tipo": "kpi",
          "titulo": "Valor recuperado nos seis meses fechados",
          "dataset": "ds_recuperacao",
          "coluna": "valor_recuperado",
          "agregacao": "soma",
          "formato": "moeda",
          "largura": 3,
          "ficha": "ficha: valor_recuperado · aditivo"
        },
        {
          "tipo": "linha",
          "titulo": "Saldo em aberto no fechamento do mês",
          "nota": "Saldo é semiaditivo, então cada ponto é a foto do fim do mês, sem somar meses.",
          "dataset": "ds_evolucao",
          "formato": "moeda",
          "x": "mes",
          "y": "saldo_em_aberto",
          "rotulos": {
            "saldo_em_aberto": "Saldo em aberto"
          },
          "largura": 8
        },
        {
          "tipo": "linha",
          "titulo": "Parte do saldo acima do limite de atraso",
          "dataset": "ds_evolucao",
          "formato": "percentual",
          "x": "mes",
          "y": "pct_saldo_acima_60_dias",
          "rotulos": {
            "pct_saldo_acima_60_dias": "Percentual do saldo"
          },
          "largura": 4
        }
      ]
    },
    {
      "nome": "Atraso e recuperação",
      "widgets": [
        {
          "tipo": "barra",
          "titulo": "Saldo por faixa de atraso",
          "nota": "Composição do saldo no fechamento de cada mês.",
          "dataset": "ds_faixa",
          "formato": "moeda",
          "x": "mes",
          "y": "saldo_em_aberto",
          "serie": "faixa_atraso",
          "empilhada": true,
          "largura": 7
        },
        {
          "tipo": "barra_h",
          "titulo": "Taxa de recuperação por safra",
          "nota": "Safras recentes tiveram menos tempo para pagar; compare safras de mesma idade.",
          "dataset": "ds_safra",
          "formato": "percentual",
          "y": "taxa_recuperacao",
          "categoria": "safra",
          "rotulo": "Taxa de recuperação",
          "largura": 5,
          "ordenar": "nao"
        },
        {
          "tipo": "barra",
          "titulo": "Valor recuperado por forma de pagamento",
          "nota": "Só meses fechados; o mês em curso fica de fora.",
          "dataset": "ds_recuperacao",
          "formato": "moeda",
          "x": "mes",
          "y": "valor_recuperado",
          "serie": "forma_pagamento",
          "largura": 12
        }
      ]
    },
    {
      "nome": "Por produto",
      "widgets": [
        {
          "tipo": "tabela",
          "titulo": "Carteira por produto",
          "dataset": "ds_produto",
          "colunas": [
            {
              "coluna": "produto",
              "rotulo": "Produto",
              "formato": "texto"
            },
            {
              "coluna": "saldo_em_aberto",
              "rotulo": "Saldo em aberto",
              "formato": "moeda"
            },
            {
              "coluna": "pendencias_em_aberto",
              "rotulo": "Pendências",
              "formato": "quantidade"
            },
            {
              "coluna": "ticket_medio_pendencia",
              "rotulo": "Ticket médio",
              "formato": "moeda"
            }
          ],
          "largura": 12
        }
      ]
    }
  ],
  "datasets": [
    {
      "nome": "ds_evolucao",
      "fonte": "pos_venda.ontologia.mv_carteira_em_aberto",
      "sql": "SELECT `Mês de referência` AS mes,\n       MEASURE(`Saldo de fechamento`) AS saldo_em_aberto,\n       MEASURE(`Pendências em aberto no fechamento`) AS pendencias_em_aberto,\n       MEASURE(`Percentual do saldo acima de 60 dias`) AS pct_saldo_acima_60_dias\nFROM pos_venda.ontologia.mv_carteira_em_aberto\nWHERE `Fim de mês`\nGROUP BY ALL ORDER BY mes"
    },
    {
      "nome": "ds_faixa",
      "fonte": "pos_venda.ontologia.mv_carteira_em_aberto",
      "sql": "WITH f AS (\n  SELECT `Mês de referência` AS mes,\n         lower(replace(substr(`Faixa de atraso`, 4), '_', ' ')) || ' dias' AS faixa_atraso,\n         MEASURE(`Saldo de fechamento`) AS saldo_em_aberto\n  FROM pos_venda.ontologia.mv_carteira_em_aberto\n  WHERE `Fim de mês`\n  GROUP BY ALL)\nSELECT * FROM f WHERE mes > (SELECT add_months(max(mes), -6) FROM f) ORDER BY mes, faixa_atraso"
    },
    {
      "nome": "ds_recuperacao",
      "fonte": "pos_venda.ontologia.mv_recuperacao",
      "sql": "WITH r AS (\n  SELECT `Mês da baixa` AS mes, initcap(lower(replace(`Forma de pagamento`, '_', ' '))) AS forma_pagamento,\n         MEASURE(`Valor recuperado`) AS valor_recuperado\n  FROM pos_venda.ontologia.mv_recuperacao\n  GROUP BY ALL)\nSELECT * FROM r\nWHERE mes < (SELECT max(mes) FROM r) AND mes >= (SELECT add_months(max(mes), -6) FROM r)\nORDER BY mes, forma_pagamento"
    },
    {
      "nome": "ds_safra",
      "fonte": "pos_venda.ontologia.mv_safra_recuperacao",
      "sql": "SELECT `Safra de entrada` AS safra, MEASURE(`Taxa de recuperação`) AS taxa_recuperacao\nFROM pos_venda.ontologia.mv_safra_recuperacao\nWHERE `Safra de entrada` IS NOT NULL\nGROUP BY ALL ORDER BY safra"
    },
    {
      "nome": "ds_produto",
      "fonte": "pos_venda.ontologia.mv_carteira_em_aberto",
      "sql": "SELECT `Produto` AS produto,\n       MEASURE(`Saldo em aberto`) AS saldo_em_aberto,\n       MEASURE(`Pendências em aberto`) AS pendencias_em_aberto,\n       MEASURE(`Ticket médio da pendência`) AS ticket_medio_pendencia\nFROM pos_venda.ontologia.mv_carteira_em_aberto\nWHERE `Foto mais recente`\nGROUP BY ALL ORDER BY saldo_em_aberto DESC"
    }
  ]
};
