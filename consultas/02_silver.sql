-- =============================================================================
-- Camada SILVER — consultas direto nos arquivos (DuckDB)
-- Silver = 1 linha por respondente, schema único de 38 colunas para 2023-2025.
-- Aqui validamos a harmonização (nada de ano "vazio") e a qualidade do dado.
-- =============================================================================

-- name: s1_linhas_por_ano
-- A Silver precisa ter o mesmo volume da Bronze (nenhum respondente perdido).
SELECT survey_year, COUNT(*) AS respondentes
FROM read_csv_auto('data/silver/profissionais_dados_2023_2025.csv')
GROUP BY 1
ORDER BY 1;

-- name: s2_preenchimento_campos_chave
-- % de preenchimento das colunas principais por ano. Se algum ano vier 0%,
-- o mapeamento de colunas daquele ano falhou.
SELECT survey_year,
       ROUND(100.0 * COUNT(cargo_atual)        / COUNT(*), 1) AS pct_cargo,
       ROUND(100.0 * COUNT(nivel_senioridade)  / COUNT(*), 1) AS pct_senioridade,
       ROUND(100.0 * COUNT(faixa_salarial)     / COUNT(*), 1) AS pct_faixa_salarial,
       ROUND(100.0 * COUNT(genero)             / COUNT(*), 1) AS pct_genero,
       ROUND(100.0 * COUNT(regiao_mora)        / COUNT(*), 1) AS pct_regiao,
       ROUND(100.0 * COUNT(lang_python)        / COUNT(*), 1) AS pct_lang_python,
       ROUND(100.0 * COUNT(data_lake)          / COUNT(*), 1) AS pct_data_lake
FROM read_csv_auto('data/silver/profissionais_dados_2023_2025.csv')
GROUP BY 1
ORDER BY 1;

-- name: s3_dominio_senioridade
-- Os valores categóricos ficaram padronizados entre os anos?
SELECT nivel_senioridade,
       COUNT(*) FILTER (WHERE survey_year = 2023) AS a2023,
       COUNT(*) FILTER (WHERE survey_year = 2024) AS a2024,
       COUNT(*) FILTER (WHERE survey_year = 2025) AS a2025
FROM read_csv_auto('data/silver/profissionais_dados_2023_2025.csv')
GROUP BY 1
ORDER BY a2025 DESC NULLS LAST;

-- name: s4_idade_fora_do_intervalo
-- Checagem de outliers: idades improváveis.
SELECT survey_year,
       MIN(idade) AS idade_min, MAX(idade) AS idade_max,
       COUNT(*) FILTER (WHERE idade < 16 OR idade > 80) AS fora_do_intervalo
FROM read_csv_auto('data/silver/profissionais_dados_2023_2025.csv')
GROUP BY 1
ORDER BY 1;

-- name: s5_salario_medio_estimado_por_senioridade
-- Exemplo de análise direto na Silver: salário médio estimado pelo ponto médio
-- da faixa salarial (a pesquisa coleta faixas, não valores exatos).
WITH faixas AS (
    SELECT survey_year, nivel_senioridade, faixa_salarial,
           list_transform(
               regexp_extract_all(replace(faixa_salarial, '.', ''), '(\d+)'),
               lambda x: x::DOUBLE) AS valores
    FROM read_csv_auto('data/silver/profissionais_dados_2023_2025.csv')
    WHERE faixa_salarial IS NOT NULL AND nivel_senioridade IS NOT NULL
)
SELECT survey_year, nivel_senioridade,
       COUNT(*) AS profissionais,
       ROUND(AVG(CASE WHEN len(valores) >= 2 THEN (valores[1] + valores[2]) / 2
                      ELSE valores[1] END), 0) AS salario_medio_estimado
FROM faixas
GROUP BY 1, 2
ORDER BY 1 DESC, salario_medio_estimado;
