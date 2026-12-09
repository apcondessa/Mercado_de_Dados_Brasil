-- =============================================================================
-- Camada GOLD — consultas de negócio direto nos arquivos (DuckDB)
-- Gold = tabelas agregadas, uma por pergunta de negócio (Q1 a Q7).
-- Mesma lógica do consultas_athena.sql, mas lendo os CSVs de data/gold/
-- (roda sem AWS). Na AWS, troque read_csv_auto('data/gold/X.csv') por gold_X.
-- =============================================================================

-- name: q1_mercado_por_cargo
-- Q1. Como está estruturado o mercado brasileiro de Dados?
SELECT survey_year, cargo_atual, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year), 1) AS pct_do_ano
FROM read_csv_auto('data/gold/mercado_por_cargo_ano.csv')
QUALIFY ROW_NUMBER() OVER (PARTITION BY survey_year ORDER BY profissionais DESC) <= 5
ORDER BY survey_year DESC, profissionais DESC;

-- name: q2_faixa_salarial_mais_comum_por_senioridade
-- Q2. Quais perfis são mais valorizados? Faixa salarial predominante por nível (2025).
SELECT nivel_senioridade, faixa_salarial, profissionais
FROM read_csv_auto('data/gold/senioridade_x_salario.csv')
WHERE survey_year = 2025
QUALIFY ROW_NUMBER() OVER (PARTITION BY nivel_senioridade ORDER BY profissionais DESC) = 1
ORDER BY profissionais DESC;

-- name: q3_mulheres_por_senioridade
-- Q3. Diversidade de gênero: % de mulheres em cada nível, por ano.
SELECT survey_year, nivel_senioridade,
       ROUND(100.0 * SUM(profissionais) FILTER (WHERE genero = 'Feminino') / SUM(profissionais), 1) AS pct_mulheres,
       SUM(profissionais) AS total_nivel
FROM read_csv_auto('data/gold/genero_x_senioridade_ano.csv')
GROUP BY 1, 2
ORDER BY 2, 1;

-- name: q4_adocao_tecnologias
-- Q4. Tecnologias mais adotadas (% dos profissionais). Formato longo, fácil de plotar.
SELECT survey_year, tecnologia, ROUND(100 * adocao, 1) AS pct_adocao
FROM (
    UNPIVOT read_csv_auto('data/gold/adocao_tecnologias_ano.csv')
    ON COLUMNS(* EXCLUDE (survey_year))
    INTO NAME tecnologia VALUE adocao
)
ORDER BY tecnologia, survey_year;

-- name: q5_ia_generativa_prioridade
-- Q5. Adoção de IA: como as empresas priorizam IA generativa.
SELECT survey_year, ai_genai_prioridade, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year), 1) AS pct_do_ano
FROM read_csv_auto('data/gold/ia_generativa_x_ano.csv')
ORDER BY survey_year DESC, profissionais DESC;

-- name: q5b_uso_chatgpt
-- Q5. Uso de ferramentas de IA generativa no dia a dia (top 3 respostas por ano).
SELECT survey_year, chatgpt_uso, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year), 1) AS pct_do_ano
FROM read_csv_auto('data/gold/chatgpt_uso_x_ano.csv')
QUALIFY ROW_NUMBER() OVER (PARTITION BY survey_year ORDER BY profissionais DESC) <= 3
ORDER BY survey_year DESC, profissionais DESC;

-- name: q6_modelo_trabalho
-- Q6. Modelo de trabalho ao longo dos anos.
SELECT survey_year, modelo_trabalho_atual, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year), 1) AS pct_do_ano
FROM read_csv_auto('data/gold/modelo_trabalho_x_ano.csv')
ORDER BY survey_year, profissionais DESC;

-- name: q6b_regiao_faixa_mais_comum
-- Q6. Faixa salarial mais comum por região (2025).
SELECT regiao_mora, faixa_salarial, profissionais,
       SUM(profissionais) OVER (PARTITION BY regiao_mora) AS total_regiao
FROM read_csv_auto('data/gold/regiao_x_salario_ano.csv')
WHERE survey_year = 2025
QUALIFY ROW_NUMBER() OVER (PARTITION BY regiao_mora ORDER BY profissionais DESC) = 1
ORDER BY total_regiao DESC;

-- name: q7_maturidade_dados
-- Q7. Maturidade: % de empresas (respostas de gestores) com Data Lake e Data Warehouse.
SELECT survey_year,
       ROUND(100.0 * SUM(empresas_respondentes) FILTER (WHERE data_lake = 1)      / SUM(empresas_respondentes), 1) AS pct_com_data_lake,
       ROUND(100.0 * SUM(empresas_respondentes) FILTER (WHERE data_warehouse = 1) / SUM(empresas_respondentes), 1) AS pct_com_data_warehouse,
       SUM(empresas_respondentes) AS respondentes
FROM read_csv_auto('data/gold/maturidade_dados_empresa.csv')
GROUP BY 1
ORDER BY 1;

-- name: q7b_tamanho_time_dados
-- Q7. Tamanho dos times de dados (2025).
SELECT num_pessoas_dados_empresa, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (), 1) AS pct
FROM read_csv_auto('data/gold/tamanho_time_dados_ano.csv')
WHERE survey_year = 2025
ORDER BY profissionais DESC;
