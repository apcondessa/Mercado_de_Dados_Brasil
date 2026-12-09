# Consultas SQL direto nos arquivos (Bronze → Silver → Gold)

Consultas em SQL que leem os arquivos CSV de `data/` direto, sem banco de dados e sem AWS, usando **DuckDB**. É o mesmo raciocínio do Athena (SQL sobre arquivos no S3), só que rodando no computador.

| Arquivo | Camada | O que responde |
|---|---|---|
| `01_bronze.sql` | Bronze | volume por arquivo, nº de colunas por ano, nomes de colunas diferentes entre anos, tokens duplicados |
| `02_silver.sql` | Silver | linhas por ano, % de preenchimento das colunas-chave, domínio de senioridade, outliers de idade, salário médio estimado por senioridade |
| `03_gold.sql` | Gold | as 7 perguntas de negócio (Q1 a Q7) sobre as tabelas agregadas |

## Como rodar

Na pasta raiz do projeto (`tech challenge_fase3`):

```bash
pip install duckdb pandas        # DuckDB 1.3 ou mais novo
python consultas/rodar_consultas.py           # todas as camadas
python consultas/rodar_consultas.py gold      # só uma camada
```

Cada consulta é salva em `consultas/resultados/<nome>.csv`. Também dá para abrir qualquer `.sql` no DBeaver ou no CLI do DuckDB (`duckdb` → `.read consultas/03_gold.sql`), rodando a partir da pasta raiz.

## Destaques dos resultados

- **Bronze**: 5.293 / 5.217 / 3.495 respondentes e 399 / 403 / 388 colunas em 2023 / 2024 / 2025, com nomes diferentes por ano. É por isso que a Silver precisa harmonizar o schema. Em 2024 há 2 tokens de respondente duplicados.
- **Silver**: nenhum respondente perdido (mesmo volume da Bronze), cargo e senioridade preenchidos em ~72% das linhas (o restante não trabalha na área ou não respondeu), idades entre 18 e 74 anos.
- **Salário médio estimado (2025)**: Júnior R$ 4.169 · Pleno R$ 8.289 · Sênior R$ 14.319 · Especialista/Staff+ R$ 19.685.
- **Gold**: Analista de Dados segue como cargo mais comum (24% em 2025); mulheres são 28% no nível Júnior e 20% em Especialista/Staff+; o modelo híbrido (flexível + dias fixos) chegou a 56% em 2025; ~83% dos gestores dizem ter Data Lake e Data Warehouse.

## Reprodução local das consultas do Athena

`python consultas/reproduzir_athena_local.py` recria as tabelas `gold_*` com a mesma lógica SQL do notebook 03 e roda as consultas de `notebooks/consultas_athena.sql` sobre a Silver local. Gera `notebooks/Athena_local/Q1_P1.csv`, `Q1_P2.csv` e assim por diante, com os 3 anos (2023, 2024 e 2025). Os resultados exportados do Athena original só têm 2023 preenchido (ver "Limitações" no README principal). Para 2023, Q1, Q3, Q5, Q6 e Q7 batem exatamente com o Athena. Em Q4 o Athena calculou o % só sobre quem marcou alguma opção, e a versão local usa todos os respondentes (mesmo critério da apresentação).
