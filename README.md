# Dashboard Comercial — Cambará Madeireira e Materiais de Construção

Dashboard web interativo para acompanhamento das vendas de dezembro de 2026 e do desempenho individual da equipe comercial da **Cambará Madeireira e Materiais de Construção** (Boa Vista — RR).

- **Repositório:** `fehlyma5/ComercialCambara`
- **Publicação (GitHub Pages):** `https://fehlyma5.github.io/ComercialCambara/`
- **Base consolidada no código atual:** até o **Dia 22/12/2026** (**R$ 1.081.789,00** acumulados; **R$ 54.056,00** no Dia 22)

## Funcionalidades

- **Metas globais da loja (barras animadas):**
  - **Meta Mínima:** R$ 1.500.000,00
  - **Meta Média:** R$ 1.700.000,00
  - **Meta Alvo:** R$ 2.000.000,00
- **Simulador / contador diário:** compara o faturamento do dia de referência com a meta diária de **R$ 70.833,00** (`R$ 1.700.000,00 ÷ 24 dias úteis`), exibindo saldo (`+` / `-`), percentual e badge de status.
- **Filtro e foco individual:** seleção por dropdown, *pills* de vendedores, busca por nome e clique direto nas barras do ranking ou nas linhas da tabela.
- **Tabela de desempenho:** ranking, realizado, meta individual, barra de ritmo preenchida com **pílula colorida** (`ok`, `warn`, `bad`), falta para a meta e venda do dia de referência, com ordenação por coluna.

## Equipe comercial monitorada (13 vendedores)

| Vendedor | Meta Individual |
| :--- | ---: |
| Raiellen | R$ 225.000,00 |
| Lucas | R$ 225.000,00 |
| Eduarda | R$ 225.000,00 |
| Raquel | R$ 190.000,00 |
| Jose | R$ 190.000,00 |
| Daniele | R$ 190.000,00 |
| Nayane | R$ 135.000,00 |
| Alysson | R$ 80.000,00 |
| Carla | R$ 80.000,00 |
| Joao | R$ 80.000,00 |
| Sara | R$ 80.000,00 |
| Ygor | R$ 80.000,00 |
| Arao | R$ 80.000,00 |

## Regras visuais de ritmo

- **Verde (`>= 80%`):** dentro/próximo do fechamento da meta.
- **Âmbar (`50%` a `79,99%`):** atenção / ritmo intermediário.
- **Vermelho (`< 50%`):** abaixo do ritmo esperado.

## Estrutura do projeto

```text
ComercialCambara/
├── index.html                  # Dashboard em arquivo único (HTML, CSS e JS)
├── README.md                   # Documentação do projeto
├── .gitattributes              # Padronização de quebras de linha (LF)
├── data/                       # Opcional: dados exportados (ex.: dezembro-2026.json)
└── scripts/                    # Opcional: automação de leitura da planilha (Python)
