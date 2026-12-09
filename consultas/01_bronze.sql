-- =============================================================================
-- Camada BRONZE — consultas direto nos arquivos (DuckDB)
-- Tech Challenge Fase 3 — Mercado de Dados Brasil (State of Data 2023-2025)
--
-- Bronze = dado "as-is": os 3 CSVs originais, sem limpeza. Aqui o objetivo é
-- conhecer o dado bruto (volume, schema, qualidade) antes de transformar.
-- Rode a partir da pasta raiz do projeto:  python consultas/rodar_consultas.py
-- =============================================================================

-- name: b1_linhas_por_arquivo
-- Quantos respondentes chegaram em cada edição da pesquisa?
SELECT regexp_extract(filename, '(\d{4})', 1)::INT AS survey_year,
       COUNT(*)                                     AS linhas
FROM read_csv('data/bronze/state_of_data_*.csv',
              filename = true, union_by_name = true, all_varchar = true)
GROUP BY 1
ORDER BY 1;

-- name: b2_colunas_por_ano
-- Quantas colunas (perguntas/opções) cada edição tem? Mostra por que a Silver
-- precisa harmonizar o schema: os 3 anos têm tamanhos e nomes diferentes.
SELECT 2023 AS survey_year, COUNT(*) AS colunas
FROM (DESCRIBE SELECT * FROM read_csv('data/bronze/state_of_data_2023.csv', all_varchar = true))
UNION ALL
SELECT 2024, COUNT(*)
FROM (DESCRIBE SELECT * FROM read_csv('data/bronze/state_of_data_2024.csv', all_varchar = true))
UNION ALL
SELECT 2025, COUNT(*)
FROM (DESCRIBE SELECT * FROM read_csv('data/bronze/state_of_data_2025.csv', all_varchar = true))
ORDER BY 1;

-- name: b3_amostra_nomes_colunas
-- Exemplo do problema de nomenclatura: 2023 usa tuplas ('P1_a ', 'Idade'),
-- 2024/2025 usam códigos como 1.a_idade.
SELECT 2023 AS survey_year, column_name
FROM (DESCRIBE SELECT * FROM read_csv('data/bronze/state_of_data_2023.csv', all_varchar = true))
WHERE column_name ILIKE '%idade%' OR column_name ILIKE '%genero%' OR column_name ILIKE '%Cargo Atual%'
UNION ALL
SELECT 2024, column_name
FROM (DESCRIBE SELECT * FROM read_csv('data/bronze/state_of_data_2024.csv', all_varchar = true))
WHERE column_name ILIKE '1.a_%' OR column_name ILIKE '1.b_%' OR column_name ILIKE '2.f_%'
ORDER BY 1, 2;

-- name: b4_duplicidade_token_2024
-- Checagem de qualidade: há respondentes duplicados (mesmo token)?
SELECT COUNT(*) AS linhas, COUNT(DISTINCT "0.a_token") AS tokens_distintos,
       COUNT(*) - COUNT(DISTINCT "0.a_token") AS duplicados
FROM read_csv('data/bronze/state_of_data_2024.csv', all_varchar = true);
