# Atlas Viário — Power BI e análise reproduzível

[Explorar a análise interativa](https://danilogep.github.io/dashboard-sinistros-transito-powerbi/) · [Baixar o Power BI original](PBI_Sinistros.pbix)

![Explorador real com filtros, comparação e rastreabilidade](img/atlas-analise.jpg)

O projeto evoluiu de um relatório visual para uma análise que também permite conferir a origem dos indicadores. A camada web possui filtros por ano, UF e meses, comparação com o mesmo período anterior, ranking com mínimo de ocorrências, dados tabulares do gráfico e exportação CSV. Não exige Power BI para experimentar os filtros.

O pipeline Python valida identificadores, duplicatas, datas, UFs e contagens; reconcilia as agregações e identifica cada arquivo por SHA-256. Das 132.615 linhas recebidas, 132.614 foram aceitas e uma foi colocada em quarentena por identificador inválido. Registros sem BR continuam nos totais por estado. Nove testes Python e três JavaScript aprovados em dezembro de 2026.

```powershell
python -m pip install pytest
python -m pytest -q
node --test tests/analytics.test.mjs
python scripts/build_dataset.py
python -m http.server 4174 --directory docs
```

Abra `http://localhost:4174`. O CI verifica testes e reprodução exata do manifesto. Não há dependências de execução no navegador, backend, credenciais ou coleta de dados do visitante.

**Limites:** snapshot histórico de 2024 e janeiro–outubro de 2025, sem atualização automática. Mortes por 100 sinistros é uma razão de gravidade, não risco por veículo-quilômetro ou evidência causal. O PBIX original foi preservado e não consome a quarentena desta camada web; a exclusão de uma linha de 2024 pode gerar diferenças entre as duas camadas. Sem vínculo com a PRF.

## Relatório Power BI original

As telas e os achados abaixo documentam a versão original do modelo; a evolução não reprocessa o PBIX.


Painel analítico sobre sinistros em rodovias federais brasileiras (2024–2025) que responde a uma pergunta que o volume bruto esconde: **onde há mais acidente não é onde se morre mais.**

[**▶ Ver o relatório página a página**](https://danilogep.github.io/dashboard-sinistros-transito-powerbi/) · [**⬇ Baixar o arquivo-fonte (.pbix)**](PBI_Sinistros.pbix)

![Painel Geral: KPIs de sinistros, mortes, feridos e taxa de letalidade, distribuição geográfica, sazonalidade e Top 5 causas.](img/dashboard_geral.png)

---

## O que os dados mostram

Recorte: 59.459 sinistros e 4.970 mortes entre 01/01/2025 e 31/10/2025, comparados ao mesmo período de 2024.

| # | Achado | Número |
|---|---|---|
| 1 | **A madrugada concentra o risco, não o volume.** Entre 0h e 5h ocorrem 12,2% dos sinistros, mas 20,9% das mortes. A letalidade nessa faixa é de 14,4%, contra 5,9% em pleno dia. | **2,4× mais letal** |
| 2 | **Pista simples mata o dobro.** 11,9% de letalidade em pista simples contra 5,2% em pista dupla — com volumes de sinistro quase idênticos (28,6 mil × 25,1 mil). | **2,3× mais letal** |
| 3 | **Transitar na contramão é a causa mais mortal do conjunto.** Responde por 3,4% dos sinistros e por 15,6% das mortes (773 de 4.970), com letalidade de 38,2%. | **38,2% de letalidade** |
| 4 | **Colisão frontal é 6,5% dos sinistros e 30,5% das mortes.** São 1.516 mortes em 3.892 ocorrências — o tipo de acidente que mais pesa no total de óbitos. | **38,9% de letalidade** |
| 5 | **Volume e risco apontam para rodovias diferentes.** BR‑101 e BR‑116 somam 33% dos sinistros, mas têm letalidade abaixo da média (5,9% e 6,4%). A BR‑222 e a BR‑135, com menos de 500 ocorrências cada, chegam a 21,4% e 19,8%. | **3× a letalidade média** |
| 6 | **Fora do perímetro urbano, a letalidade dobra:** 10,9% em zona rural contra 5,0% em área urbana. O fim de semana segue o mesmo padrão: 31,5% dos sinistros e 37,8% das mortes. | **2,2× mais letal** |

A leitura que atravessa os seis achados é a mesma: **os fatores que elevam a letalidade (madrugada, pista simples, zona rural, colisão frontal) são de baixa frequência e alta gravidade.** Um painel que ordenasse apenas por contagem de ocorrências colocaria a BR‑101 no topo e deixaria a BR‑222 invisível — por isso a taxa de letalidade é medida de primeira classe no modelo, e não um cálculo derivado na visualização.

---

## Análise geográfica

![Página Geografia: traçado da via, tipo de pista, tipo de pavimento, condições meteorológicas e ranking de BRs e municípios.](img/dashboard_geografia.png)

A página isola as características do ambiente da via. É nela que aparece o contraste entre pista simples e dupla, o peso do traçado (declive em curva chega a 15,5% de letalidade) e o ranking de rodovias por concentração de ocorrências.

---

## Interatividade

Os filtros propagam para todos os visuais das duas páginas simultaneamente.

| Filtro por UF | Filtro por rodovia |
|---|---|
| ![Painel Geral com filtro ativo para a Paraíba: todos os KPIs e visuais recalculam para o estado selecionado.](img/filtro_uf_geral.png) | ![Página Geografia com filtro ativo para a BR-101, demonstrando a segmentação por rodovia.](img/filtro_101_geo.png) |

---

## Modelagem

Esquema em estrela, com a tabela de medidas isolada:

```
          dCalendario  ── dimensão de data (marcada como tabela de datas)
               │ 1
               │
               │ *
         datatran2025  ── fato: 1 linha por sinistro, 2024 e 2025 consolidados
                          UF · município · br · km · causa · tipo
                          fase_dia · tipo_pista · traçado_via · uso_solo
                          mortos · feridos · veículos · latitude/longitude

             _Medidas  ── tabela sem colunas, só medidas DAX
```

> O nome `datatran2025` vem do primeiro arquivo carregado; a tabela recebe os dois anos
> por *append* no Power Query, o que é o que torna possível a comparação ano a ano.

Decisões relevantes:

* **`dCalendario` como dimensão de data dedicada**, marcada como tabela de datas, para habilitar as funções de inteligência temporal (`SAMEPERIODLASTYEAR`) usadas na comparação 2024 × 2025.
* **Tabela `_Medidas` sem colunas**, agrupando todas as medidas em um único ponto — o modelo cresce sem poluir as tabelas de dados.
* **Grupos e mapeamento no Power Query** para transformar códigos pouco legíveis em rótulos de negócio (ex.: `uso_solo` "Sim/Não" → "Perímetro Urbano/Zona Rural").
* **Tratamento no Power Query**: arquivos CSV em `latin-1` com separador `;` e decimal por vírgula, normalizados na carga.

---

## Medidas DAX

As onze medidas do modelo, na tabela `_Medidas`:

```dax
-- ── Base ────────────────────────────────────────────────────────────
Total Acidentes      = COUNTROWS ( datatran2025 )
Total Mortos         = SUM ( datatran2025[mortos] )
Total Feridos        = SUM ( datatran2025[feridos] )
Acidentes com Mortes = CALCULATE ( [Total Acidentes], datatran2025[mortos] > 0 )

-- ── Indicador central do painel ─────────────────────────────────────
Indice Letalidade    = DIVIDE ( [Total Mortos], [Total Acidentes] )

-- ── Inteligência temporal (exige dCalendario marcada como tabela de datas)
Acidentes LY =
    CALCULATE ( [Total Acidentes], SAMEPERIODLASTYEAR ( dCalendario[Date] ) )

-- ── Variação sobre o mesmo período do ano anterior ───────────────────
Var % Acidentes =
    DIVIDE ( [Total Acidentes] - [Acidentes LY], [Acidentes LY] )

Var % Mortos =
VAR _LY = CALCULATE ( [Total Mortos], SAMEPERIODLASTYEAR ( dCalendario[Date] ) )
RETURN DIVIDE ( [Total Mortos] - _LY, _LY )

Var % Feridos =
VAR _LY = CALCULATE ( [Total Feridos], SAMEPERIODLASTYEAR ( dCalendario[Date] ) )
RETURN DIVIDE ( [Total Feridos] - _LY, _LY )

Var % Acid. Mortes =
VAR _LY = CALCULATE ( [Acidentes com Mortes], SAMEPERIODLASTYEAR ( dCalendario[Date] ) )
RETURN DIVIDE ( [Acidentes com Mortes] - _LY, _LY )

Var % Letalidade =
VAR _LY = CALCULATE ( [Indice Letalidade], SAMEPERIODLASTYEAR ( dCalendario[Date] ) )
RETURN DIVIDE ( [Indice Letalidade] - _LY, _LY )
```

`DIVIDE` em vez de `/` em todas as razões: evita erro de divisão por zero quando um filtro isola um recorte sem ocorrências — situação comum ao combinar UF + rodovia + município.

---

## Como abrir

1. Instale o [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (gratuito).
2. Baixe [`PBI_Sinistros.pbix`](PBI_Sinistros.pbix) e abra.
3. Os CSVs de origem estão no repositório; se o caminho da fonte não resolver, aponte-o em **Transformar dados → Configurações da fonte de dados**.

Sem Power BI instalado, a [versão navegável](https://danilogep.github.io/dashboard-sinistros-transito-powerbi/) percorre as mesmas telas.

---

## Dados

Datatran — base pública de sinistros em rodovias federais, publicada em [dados.prf.gov.br](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf).

| Arquivo | Período | Registros |
|---|---|---|
| `datatran2024.csv` | jan–dez/2024 | 73.156 |
| `datatran2025_atualizada.csv` | jan–out/2025 | 59.459 |

## Estrutura

```
PBI_Sinistros.pbix          relatório completo (modelo + medidas + visuais)
datatran2024.csv            base 2024
datatran2025_atualizada.csv base 2025
layout_background_prf.pptx  plano de fundo do relatório
docs/index.html             versão navegável publicada no GitHub Pages
img/                        capturas de tela
```

## Stack

Power BI Desktop · Power Query (M) · DAX

---

<sub>Parte do meu portfólio — mais projetos em **[github.com/danilogep](https://github.com/danilogep)** · [LinkedIn](https://linkedin.com/in/danilogep)</sub>
