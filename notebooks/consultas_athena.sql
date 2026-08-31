-- =============================================================================
-- Consultas analíticas — Amazon Athena
-- Tech Challenge Fase 3 — Data Hackers / State of Data Brasil (2023-2025)
--
-- Pré-requisito: rodar os notebooks 01, 02 e 03 no Glue Studio Notebook, que
-- catalogam o banco `datahackers_lakehouse` e as tabelas `gold_*` usadas aqui.
-- Basta colar cada bloco no editor de consultas do Athena (Query editor),
-- selecionando o Data source "AwsDataCatalog" e o Database
-- "datahackers_lakehouse".
-- =============================================================================


-- -----------------------------------------------------------------------------
-- Q1. Como está estruturado o mercado brasileiro de Dados?
-- -----------------------------------------------------------------------------
SELECT survey_year, cargo_atual, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year), 1) AS pct_do_ano
FROM gold_mercado_por_cargo_ano
ORDER BY survey_year DESC, profissionais DESC;

SELECT survey_year, situacao_trabalho, profissionais
FROM gold_situacao_trabalho_ano
ORDER BY survey_year DESC, profissionais DESC;


-- -----------------------------------------------------------------------------
-- Q2. Quais perfis profissionais são mais valorizados pelo mercado?
--     (aproximação via faixa salarial predominante por senioridade/cargo)
-- -----------------------------------------------------------------------------
SELECT survey_year, nivel_senioridade, faixa_salarial, profissionais
FROM gold_senioridade_x_salario
WHERE survey_year = 2025
ORDER BY nivel_senioridade, profissionais DESC;

SELECT survey_year, cargo_atual, faixa_salarial, profissionais
FROM gold_cargo_x_salario
WHERE survey_year = 2025
ORDER BY cargo_atual, profissionais DESC;


-- -----------------------------------------------------------------------------
-- Q3. Qual é o cenário de diversidade de gênero nas carreiras de dados?
-- -----------------------------------------------------------------------------
SELECT survey_year, genero, nivel_senioridade, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year, nivel_senioridade), 1) AS pct_no_nivel
FROM gold_genero_x_senioridade_ano
ORDER BY survey_year DESC, nivel_senioridade, genero;

SELECT survey_year, genero, cargo_atual, profissionais
FROM gold_genero_x_cargo_ano
ORDER BY survey_year DESC, cargo_atual, profissionais DESC;


-- -----------------------------------------------------------------------------
-- Q4. Quais tecnologias apresentam maior adoção entre os profissionais?
--     (percentuais já calculados na camada Gold; cada coluna é 0-100)
-- -----------------------------------------------------------------------------
SELECT survey_year,
       lang_python, lang_sql, lang_r, lang_java, lang_scala, lang_javascript,
       cloud_aws, cloud_azure, cloud_gcp,
       bi_powerbi, bi_tableau, bi_looker, bi_quicksight
FROM gold_adocao_tecnologias_ano
ORDER BY survey_year;


-- -----------------------------------------------------------------------------
-- Q5. Qual é o índice de adoção de Inteligência Artificial e seu impacto?
-- -----------------------------------------------------------------------------
SELECT survey_year, ai_genai_prioridade, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year), 1) AS pct_do_ano
FROM gold_ia_generativa_x_ano
ORDER BY survey_year DESC, profissionais DESC;

SELECT survey_year, chatgpt_uso, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year), 1) AS pct_do_ano
FROM gold_chatgpt_uso_x_ano
ORDER BY survey_year DESC, profissionais DESC;


-- -----------------------------------------------------------------------------
-- Q6. Existem diferenças relevantes entre regiões, senioridades ou modelos
--     de trabalho?
-- -----------------------------------------------------------------------------
SELECT survey_year, regiao_mora, faixa_salarial, profissionais
FROM gold_regiao_x_salario_ano
WHERE survey_year = 2025
ORDER BY regiao_mora, profissionais DESC;

SELECT survey_year, modelo_trabalho_atual, profissionais,
       ROUND(100.0 * profissionais / SUM(profissionais) OVER (PARTITION BY survey_year), 1) AS pct_do_ano
FROM gold_modelo_trabalho_x_ano
ORDER BY survey_year, profissionais DESC;

SELECT survey_year, nivel_senioridade, modelo_trabalho_atual, profissionais
FROM gold_senioridade_x_modelo_trabalho
WHERE survey_year = 2025
ORDER BY nivel_senioridade, profissionais DESC;


-- -----------------------------------------------------------------------------
-- Q7. Quais oportunidades e desafios podem ser identificados para empresas
--     que desejam investir em Dados e Inteligência Artificial?
--     (maturidade de infraestrutura de dados + tamanho dos times)
-- -----------------------------------------------------------------------------
SELECT survey_year, pct_com_data_lake, pct_com_data_warehouse, respondentes
FROM gold_maturidade_dados_empresa
ORDER BY survey_year;

SELECT survey_year, num_pessoas_dados_empresa, profissionais
FROM gold_tamanho_time_dados_ano
WHERE survey_year = 2025
ORDER BY profissionais DESC;
