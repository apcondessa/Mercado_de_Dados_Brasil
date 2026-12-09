# Tech Challenge — Fase 3: Big Data & Analytics

**O Mercado de Dados e IA no Brasil** — panorama 2023-2025 a partir da pesquisa *State of Data Brasil* (Data Hackers), construído com uma arquitetura de Data Lake em camadas na AWS (S3 + Glue + Athena).

> Projeto da Fase 3 (Big Data & Analytics) da Pós Tech em Data Analytics — FIAP.

## Integrantes

- Ana Paula Machado Condessa — RM373492
- Jhennifer Aparecida Oliveira Freitas — RM370853
- Lucas Henrique da Silva Cruz — RM374131
- Pedro Paulo Goes Alves — RM370771
- João Vicente da Rosa da Silveira — RM372552

**Minha participação (Ana):** participei de todas as etapas, da ingestão no S3 à apresentação executiva: notebooks PySpark das camadas Bronze, Silver e Gold no AWS Glue, consultas no Athena, protótipo local e gráficos, análise dos resultados e publicação no GitHub.

---

## 1. Contexto do desafio

Uma Instituição Financeira de grande porte, cliente de uma consultoria estratégica em dados, quer expandir sua área de Dados, Analytics e Inteligência Artificial — mas precisa primeiro entender o mercado brasileiro de profissionais de dados para calibrar suas estratégias de **contratação, capacitação e investimento em tecnologia**.

Para isso, utilizamos a pesquisa **State of Data Brasil** (comunidade Data Hackers, em parceria com a Bain), usando as **3 edições mais recentes disponíveis**: 2023, 2024 e 2025-2026, respondendo a 7 perguntas de negócio sobre estrutura do mercado, perfis mais valorizados, diversidade de gênero, tecnologias adotadas, adoção de IA, diferenças regionais/senioridade/modelo de trabalho, e oportunidades para quem quer investir em Dados & IA.

O projeto cobre o ciclo de vida completo dos dados — ingestão, organização em camadas, transformação, catalogação, consulta analítica e apresentação executiva — simulando uma arquitetura moderna de Big Data em ambiente Cloud (AWS Academy Lab).

## 2. Arquitetura da solução

![Arquitetura da solução](diagrama/arquitetura_aws_preview.png)

**Fluxo:** Data Hackers/Kaggle (fonte) → upload → **Amazon S3** (`raw/`) → **AWS Glue** (PySpark, via Glue Studio Notebook) organiza os dados em camadas **Bronze → Silver → Gold** dentro do S3 → **AWS Glue Data Catalog** cataloga as tabelas Silver/Gold → **Amazon Athena** consulta via SQL → consumo final (material executivo, BI opcional, análise ad-hoc).

- **Bronze**: ingestão "as-is" dos 3 CSVs originais, convertidos para Parquet particionado por ano no S3 — sem nenhuma limpeza de conteúdo. (Na cópia local em `data/bronze/`, os arquivos ficam em CSV.)
- **Silver**: harmonização de schema entre os 3 anos (cada edição da pesquisa usa uma nomenclatura de colunas diferente) em um schema único, 1 linha por respondente, com ~38 colunas padronizadas (idade, gênero, região, senioridade, faixa salarial, linguagens/cloud/BI utilizados, uso de IA, etc.).
- **Gold**: ~12 tabelas agregadas, uma por pergunta de negócio, prontas para consumo analítico via Athena/BI.

O diagrama editável está em [`diagrama/arquitetura_aws.drawio`](diagrama/arquitetura_aws.drawio) (abra em [app.diagrams.net](https://app.diagrams.net)).

## 3. Estrutura do repositório

```
Mercado_de_Dados_Brasil/
├── README.md                          <- este arquivo
├── data/
│   ├── raw/                           <- os 3 CSVs originais (2023/2024/2025), prontos p/ upload no S3
│   ├── bronze/                        <- saída local da camada Bronze (cópia "as-is" em CSV)
│   ├── silver/                        <- saída da camada Silver (schema padronizado, por ano e consolidado)
│   └── gold/                          <- saída da camada Gold (tabelas agregadas por pergunta)
├── notebooks/
│   ├── 01_ingestao_bronze.ipynb       <- PySpark, roda no Glue Studio Notebook
│   ├── 02_transformacao_silver.ipynb  <- PySpark, harmonização de schema
│   ├── 03_agregacao_gold.ipynb        <- PySpark + Spark SQL, tabelas Gold
│   ├── consultas_athena.sql           <- 1 consulta SQL por pergunta de negócio
│   ├── Athena/                        <- resultados exportados do Athena (ver limitação na seção 6)
│   ├── Athena_local/                  <- as mesmas consultas reproduzidas localmente, com os 3 anos
│   ├── _local_prototype_etl.py        <- protótipo local (pandas) do pipeline Bronze → Silver → Gold
│   └── _local_analysis_charts.py      <- análise + geração dos gráficos executivos
├── consultas/                         <- SQL por camada (DuckDB) + scripts e resultados em CSV
├── graficos/                          <- PNGs dos gráficos + insights.json (números-chave)
├── diagrama/                          <- arquitetura AWS (.drawio + PNG) e diagrama das camadas
└── apresentacao/                      <- material executivo final (.pptx e .pdf)
```

## 4. Como reproduzir

### 4.1. Localmente (sem AWS — validação rápida)

Requer Python 3 com `pandas`, `matplotlib`, `numpy`.

```bash
python notebooks/_local_prototype_etl.py              # gera bronze/silver/gold localmente
python notebooks/_local_analysis_charts.py          # gera os gráficos + insights.json
```

Esses dois scripts replicam, em pandas, exatamente a mesma lógica dos notebooks PySpark — foram usados para validar a harmonização de schema e as agregações antes de portar para o Glue.

### 4.2. Na AWS (pipeline oficial)

Pipeline completo já validado em ambiente real do **AWS Academy Learner Lab**: S3 (raw/bronze/silver/gold) → Glue Studio Notebook (01 → 02 → 03) → Glue Data Catalog → Athena.

Passo a passo:
1. Criar bucket S3 com pastas `raw/`, `bronze/`, `silver/`, `gold/` e subir os 3 CSVs de `data/raw/` em `raw/`.
2. Criar um Glue Studio Notebook por upload de cada `.ipynb` (`01` → `02` → `03`, nessa ordem), ajustando a variável `BUCKET` em cada um para o nome do bucket criado.
3. Configurar o Athena (query result location no S3) e rodar as consultas de `notebooks/consultas_athena.sql`.

### 4.3. Consultas direto nos arquivos (DuckDB) e reprodução local do Athena

- `consultas/01_bronze.sql`, `02_silver.sql` e `03_gold.sql`: consultas SQL por camada que leem os CSVs de `data/` direto (DuckDB, sem AWS). Rode com `python consultas/rodar_consultas.py`; os resultados ficam em `consultas/resultados/`.
- `consultas/reproduzir_athena_local.py`: recria as tabelas Gold com a mesma lógica do notebook 03 e roda as mesmas consultas de `consultas_athena.sql` sobre a Silver local, gerando `notebooks/Athena_local/Q*_P*.csv` com os **3 anos** (ver limitação abaixo).
- Diagrama das camadas: `diagrama/camadas_bronze_silver_gold.png` (e versão Mermaid em `.md`).

## 5. Principais achados

- **Estrutura do mercado**: Analista de Dados é o cargo mais comum (24% em 2025), seguido por Engenheiro de Dados (17,2%) e Cientista de Dados (17,0%). CLT continua o vínculo dominante (~65-73%).
- **Remuneração**: sobe ~4,8x de Júnior (R$ 4.153) para Especialista/Staff+ (R$ 20.098); Engenharia de Dados, Ciência de Dados e ML concentram os cargos mais bem pagos.
- **Diversidade de gênero**: participação feminina caiu de 24,4% (2023) para 22,0% (2025), com queda mais acentuada no topo da carreira (28% dos Júniors vs. 20% dos Especialistas/Staff+).
- **Tecnologias**: Python (55%) e SQL (51%) dominam; a AWS ultrapassou a Azure como cloud mais usada a partir de 2024; o Power BI domina as ferramentas de BI (36%) enquanto o Amazon QuickSight, nativo da própria AWS, é usado por só 4%.
- **IA generativa**: 61% das empresas já tratam IA generativa como prioridade estratégica; o uso pago pela empresa saltou de 19% (2024) para 42% (2025), com queda do uso gratuito individual — sinal de formalização/governança de IA.
- **Regional e modelo de trabalho**: profissionais do Sudeste ganham ~31% mais que os do Nordeste; o modelo híbrido passou a ser majoritário em 2025 (56%).
- **Maturidade**: entre gestores/líderes de dados respondentes, 82% já têm Data Lake e 83% já têm Data Warehouse — a oportunidade está em modernizar e conectar IA à infraestrutura já existente, não em construir do zero.

| Remuneração por senioridade (2025) | Participação feminina por senioridade (2025) |
|---|---|
| ![Salário por senioridade](graficos/03_salario_por_senioridade_2025.png) | ![Gênero por senioridade](graficos/06_genero_por_senioridade_2025.png) |

| IA generativa como prioridade (2025) | Ferramentas de BI (2025) |
|---|---|
| ![IA generativa](graficos/10_ia_generativa_prioridade_2025.png) | ![Ferramentas de BI](graficos/09_bi_tools_2025.png) |

Os 14 gráficos estão em [`graficos/`](graficos/). Detalhamento completo e recomendações estratégicas no material executivo: [PDF](apresentacao/Tech_Challenge_Fase3_Mercado_de_Dados_Brasil.pdf) · [PPTX](apresentacao/Tech_Challenge_Fase3_Mercado_de_Dados_Brasil.pptx).

## 6. Limitações dos dados

- **Resultados exportados do Athena (`notebooks/Athena/`) só trazem 2023 com valores.** No notebook 02 da execução na AWS, a Bronze foi lida com `spark.read.parquet` sobre todas as partições de uma vez; como cada edição tem colunas diferentes, o Spark adotou o schema de 2023 e as colunas de 2024/2025 ficaram nulas. O notebook 02 já foi corrigido (lê cada partição `survey_year=AAAA` com o seu próprio schema), mas o ambiente do AWS Academy Lab não estava mais disponível para reprocessar. Os números da análise e da apresentação vêm da Silver local (validada com os 3 anos) e as consultas do Athena foram reproduzidas localmente em `notebooks/Athena_local/` (para 2023, Q1, Q3, Q5, Q6 e Q7 batem exatamente com o Athena; em Q4 o Athena calculou o % só sobre quem marcou alguma opção, enquanto a versão local usa todos os respondentes, mesmo critério da apresentação).
- Amostra voluntária/auto-selecionada (comunidade Data Hackers), não probabilística.
- Faixas salariais são coletadas em intervalos (buckets); valores "médios" usados na análise são estimativas a partir do ponto médio de cada faixa.
- Tamanho da amostra caiu de 5.217 (2024) para 3.495 (2025-2026) — parte das variações ano a ano pode refletir mudança de composição da amostra.
- Perguntas sobre maturidade de dados (Data Lake/Data Warehouse) só foram respondidas por um subconjunto de gestores/líderes de dados (n≈550-560).
- Algumas opções de resposta (ex.: linguagens Java/JavaScript) saíram do questionário em 2025-2026, impedindo comparação direta com anos anteriores para esses itens.

## 7. Stack utilizada

`AWS S3` · `AWS Glue (PySpark / Spark SQL)` · `AWS Glue Data Catalog` · `Amazon Athena` · `Python (pandas, matplotlib)` · `draw.io` · `python-pptx`
