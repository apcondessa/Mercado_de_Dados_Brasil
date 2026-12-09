"""Reproduz LOCALMENTE (DuckDB) as tabelas Gold do notebook 03 e as consultas do
notebooks/consultas_athena.sql, para os 3 anos (2023, 2024 e 2025).

Por quê: os CSVs exportados do Athena (notebooks/Athena/) só trazem 2023 com
valores, por causa de um problema de leitura da Bronze no notebook 02 (o Spark
usou só o schema de 2023). A Silver local (data/silver) tem os 3 anos corretos,
então este script recria a Gold com a MESMA lógica SQL do notebook 03 e roda as
MESMAS consultas do Athena em cima dela.

Uso (na pasta raiz do projeto):
    pip install duckdb pandas
    python consultas/reproduzir_athena_local.py
Saída: notebooks/Athena_local/Q1_P1.csv, Q1_P2.csv, ... (mesmas colunas do Athena)
"""
import re
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parent.parent
SILVER = RAIZ / "data" / "silver" / "profissionais_dados_2023_2025.csv"
ATHENA_SQL = RAIZ / "notebooks" / "consultas_athena.sql"
SAIDA = RAIZ / "notebooks" / "Athena_local"

# Mesma lógica de agregação do notebook 03_agregacao_gold (Spark SQL -> DuckDB)
GOLD = {
    "mercado_por_cargo_ano": """SELECT survey_year, cargo_atual, COUNT(*) AS profissionais
        FROM silver WHERE cargo_atual IS NOT NULL GROUP BY 1, 2""",
    "situacao_trabalho_ano": """SELECT survey_year, situacao_trabalho, COUNT(*) AS profissionais
        FROM silver GROUP BY 1, 2""",
    "senioridade_x_salario": """SELECT survey_year, nivel_senioridade, faixa_salarial, COUNT(*) AS profissionais
        FROM silver WHERE nivel_senioridade IS NOT NULL AND faixa_salarial IS NOT NULL GROUP BY 1, 2, 3""",
    "cargo_x_salario": """SELECT survey_year, cargo_atual, faixa_salarial, COUNT(*) AS profissionais
        FROM silver WHERE cargo_atual IS NOT NULL AND faixa_salarial IS NOT NULL GROUP BY 1, 2, 3""",
    "genero_x_cargo_ano": """SELECT survey_year, genero, cargo_atual, COUNT(*) AS profissionais
        FROM silver WHERE cargo_atual IS NOT NULL GROUP BY 1, 2, 3""",
    "genero_x_senioridade_ano": """SELECT survey_year, genero, nivel_senioridade, COUNT(*) AS profissionais
        FROM silver WHERE nivel_senioridade IS NOT NULL GROUP BY 1, 2, 3""",
    "adocao_tecnologias_ano": "SELECT survey_year, " + ", ".join(
        f"ROUND(AVG(flag({c})) * 100, 1) AS {c}" for c in [
            "lang_python", "lang_sql", "lang_r", "lang_java", "lang_scala", "lang_javascript",
            "cloud_aws", "cloud_azure", "cloud_gcp",
            "bi_powerbi", "bi_tableau", "bi_looker", "bi_quicksight"]) + " FROM silver GROUP BY 1",
    "ia_generativa_x_ano": """SELECT survey_year, ai_genai_prioridade, COUNT(*) AS profissionais
        FROM silver WHERE ai_genai_prioridade IS NOT NULL GROUP BY 1, 2""",
    "chatgpt_uso_x_ano": """SELECT survey_year, chatgpt_uso, COUNT(*) AS profissionais
        FROM silver WHERE chatgpt_uso IS NOT NULL GROUP BY 1, 2""",
    "regiao_x_salario_ano": """SELECT survey_year, regiao_mora, faixa_salarial, COUNT(*) AS profissionais
        FROM silver WHERE regiao_mora IS NOT NULL AND faixa_salarial IS NOT NULL GROUP BY 1, 2, 3""",
    "modelo_trabalho_x_ano": """SELECT survey_year, modelo_trabalho_atual, COUNT(*) AS profissionais
        FROM silver WHERE modelo_trabalho_atual IS NOT NULL GROUP BY 1, 2""",
    "senioridade_x_modelo_trabalho": """SELECT survey_year, nivel_senioridade, modelo_trabalho_atual, COUNT(*) AS profissionais
        FROM silver WHERE nivel_senioridade IS NOT NULL AND modelo_trabalho_atual IS NOT NULL GROUP BY 1, 2, 3""",
    "maturidade_dados_empresa": """SELECT survey_year,
            ROUND(AVG(flag(data_lake)) * 100, 1) AS pct_com_data_lake,
            ROUND(AVG(flag(data_warehouse)) * 100, 1) AS pct_com_data_warehouse,
            COUNT(*) AS respondentes
        FROM silver GROUP BY 1""",
    "tamanho_time_dados_ano": """SELECT survey_year, num_pessoas_dados_empresa, COUNT(*) AS profissionais
        FROM silver WHERE num_pessoas_dados_empresa IS NOT NULL GROUP BY 1, 2""",
}


def consultas_athena():
    """Separa o consultas_athena.sql em (pergunta, parte, sql)."""
    texto = ATHENA_SQL.read_text(encoding="utf-8")
    blocos = re.split(r"^-- (Q\d)\.", texto, flags=re.M)
    for i in range(1, len(blocos), 2):
        q = blocos[i]
        sem_comentarios = "\n".join(l for l in blocos[i + 1].splitlines()[1:] if not l.strip().startswith("--"))
        stmts = [s.strip() for s in sem_comentarios.split(";") if s.strip()]
        for p, sql in enumerate(stmts, start=1):
            yield q, p, sql


def main():
    SAIDA.mkdir(exist_ok=True)
    con = duckdb.connect()
    # As colunas sim/não vêm como True/False em alguns anos e 1.0/0.0 em outros
    # (ex.: data_lake). A macro flag() padroniza para 1/0 (NULL = não respondeu).
    con.execute("""CREATE MACRO flag(x) AS CASE
        WHEN lower(x) IN ('true', '1', '1.0') THEN 1
        WHEN lower(x) IN ('false', '0', '0.0') THEN 0 END""")
    con.execute(f"""CREATE VIEW silver AS
        SELECT * REPLACE (CAST(survey_year AS INT) AS survey_year)
        FROM read_csv_auto('{SILVER.as_posix()}', all_varchar = true)""")
    for nome, sql in GOLD.items():
        con.execute(f"CREATE TABLE gold_{nome} AS {sql}")
    for q, p, sql in consultas_athena():
        df = con.execute(sql).df()
        nome = f"{q}_P{p}"
        df.to_csv(SAIDA / f"{nome}.csv", index=False, encoding="utf-8-sig")
        anos = sorted(df["survey_year"].unique()) if "survey_year" in df else []
        print(f"{nome}: {len(df)} linhas, anos {anos}")


if __name__ == "__main__":
    main()
