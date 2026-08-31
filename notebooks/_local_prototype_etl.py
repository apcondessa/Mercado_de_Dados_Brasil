"""
Prototipo LOCAL (pandas) do pipeline Bronze -> Silver -> Gold.

Este script roda fora da AWS apenas para validar a logica de harmonizacao
das 3 pesquisas (2023, 2024, 2025-2026) antes de portar para PySpark/Glue.
A logica aqui e espelhada nos notebooks 01/02/03 em Solucao/notebooks/,
que sao a versao "oficial" para rodar no Glue Studio Notebook (Spark).

Saidas:
  Solucao/data/bronze/  -> CSVs originais copiados (ingestao "as-is")
  Solucao/data/silver/  -> schema harmonizado, 1 linha por respondente, colunas padronizadas
  Solucao/data/gold/    -> tabelas agregadas prontas para consumo analitico (Athena/BI)
"""
import ast
import re
import shutil
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[2]  # .../Tech Challenge
SOL = BASE / "Solucao"
BRONZE = SOL / "data" / "bronze"
SILVER = SOL / "data" / "silver"
GOLD = SOL / "data" / "gold"

RAW_FILES = {
    2023: BASE / "State_of_data_BR_2023_Kaggle - df_survey_2023.csv",
    2024: BASE / "Final Dataset - State of Data 2024 - Kaggle - df_survey_2024.csv",
    2025: BASE / "Final Dataset - State of Data 2025-2026 - Kaggle.csv",
}


# ---------------------------------------------------------------------------
# 1) BRONZE - ingestao "as-is" (equivalente a copiar o objeto para s3://bronze/)
# ---------------------------------------------------------------------------
def ingest_bronze():
    BRONZE.mkdir(parents=True, exist_ok=True)
    for year, path in RAW_FILES.items():
        dest = BRONZE / f"state_of_data_{year}.csv"
        shutil.copyfile(path, dest)
        print(f"[bronze] {year}: {path.name} -> {dest.relative_to(SOL)}")


# ---------------------------------------------------------------------------
# 2) SILVER - harmonizacao de schema entre anos
# ---------------------------------------------------------------------------
def _parse_2023_columns(columns):
    """As colunas de 2023 vem como string de tupla: "('P1_b ', 'Genero')"."""
    code_to_col = {}
    label_to_col = {}
    for c in columns:
        try:
            code, label = ast.literal_eval(c)
        except (ValueError, SyntaxError):
            continue
        code = code.strip()
        label = label.strip()
        code_to_col[code] = c
        label_to_col[label] = c
    return code_to_col, label_to_col


def _parse_dotcode_columns(columns):
    """Colunas de 2024/2025 vem como 'N.letra[.n]_slug' ou 'N.letra[.n] Label'."""
    code_to_col = {}
    label_to_col = {}
    for c in columns:
        m = re.match(r"^(\d+(?:\.[a-z0-9]+)*)[_ ](.*)$", c)
        if not m:
            code_to_col[c] = c
            continue
        code, label = m.group(1), m.group(2)
        code_to_col[code] = c
        label_to_col[label.strip()] = c
    return code_to_col, label_to_col


def _find_by_prefix(code_to_col, prefix):
    matches = [col for code, col in code_to_col.items() if code == prefix]
    if matches:
        return matches[0]
    matches = [col for code, col in code_to_col.items() if code.startswith(prefix)]
    return matches[0] if matches else None


def _find_by_exact_label(label_to_col, label):
    return label_to_col.get(label)


def _flag_series(df, col):
    """Converte uma coluna de multipla-escolha (dummy 1.0/0.0/NaN) em booleano.

    Se a opcao nao existir naquele ano (col is None), retorna NaN (nao perguntado)
    em vez de False, para nao confundir "nao perguntado" com "0% de adocao".
    """
    if col is None or col not in df.columns:
        return pd.Series(pd.NA, index=df.index, dtype="boolean")
    return (pd.to_numeric(df[col], errors="coerce") == 1).astype("boolean")


LANG_LABELS = ["Python", "SQL", "R", "Java", "Scala", "JavaScript"]
CLOUD_LABELS = {
    "aws": "Amazon Web Services (AWS)",
    "azure": "Azure (Microsoft)",
    "gcp": "Google Cloud (GCP)",
}
BI_LABELS = {
    "powerbi": "Microsoft PowerBI",
    "tableau": "Tableau",
    "looker": "Looker",
    "quicksight": "Amazon Quicksight",
}


def _standardize_year(year, path):
    df = pd.read_csv(path, encoding="utf-8", low_memory=False)

    if year == 2023:
        code_to_col, label_to_col = _parse_2023_columns(df.columns)
        p = {
            "idade": "P1_a", "faixa_idade": "P1_a_1", "genero": "P1_b",
            "cor_raca": "P1_c", "regiao_mora": "P1_i_2", "uf_mora": "P1_i_1",
            "regiao_origem": "P1_k", "nivel_ensino": "P1_l", "area_formacao": "P1_m",
            "situacao_trabalho": "P2_a", "setor": "P2_b", "num_funcionarios": "P2_c",
            "atua_gestor": "P2_d", "cargo_atual": "P2_f", "nivel_senioridade": "P2_g",
            "faixa_salarial": "P2_h", "tempo_exp_dados": "P2_i", "tempo_exp_ti": "P2_j",
            "modelo_trabalho_atual": "P2_r", "num_pessoas_dados_empresa": "P3_a",
            "ai_genai_prioridade": "P3_e", "chatgpt_uso": "P4_m",
            "data_lake": "P6_c", "data_warehouse": "P6_e",
        }
        cols = {k: _find_by_prefix(code_to_col, v) for k, v in p.items()}
        out = pd.DataFrame({k: df[v] if v else None for k, v in cols.items()})
        for lang in LANG_LABELS:
            out[f"lang_{lang.lower()}"] = _flag_series(df, _find_by_exact_label(label_to_col, lang))
        for key, label in CLOUD_LABELS.items():
            out[f"cloud_{key}"] = _flag_series(df, _find_by_exact_label(label_to_col, label))
        for key, label in BI_LABELS.items():
            out[f"bi_{key}"] = _flag_series(df, _find_by_exact_label(label_to_col, label))

    else:  # 2024 / 2025 - schema muito semelhante (numeracao ponto)
        code_to_col, label_to_col = _parse_dotcode_columns(df.columns)
        p = {
            "idade": "1.a", "faixa_idade": "1.a.1", "genero": "1.b",
            "cor_raca": "1.c", "regiao_mora": "1.i.2", "uf_mora": "1.i.1",
            "regiao_origem": "1.k.2", "nivel_ensino": "1.l", "area_formacao": "1.m",
            "situacao_trabalho": "2.a", "setor": "2.b", "num_funcionarios": "2.c",
            "atua_gestor": "2.d", "cargo_atual": "2.f", "nivel_senioridade": "2.g",
            "faixa_salarial": "2.h", "tempo_exp_dados": "2.i", "tempo_exp_ti": "2.j",
            "modelo_trabalho_atual": "2.r", "num_pessoas_dados_empresa": "3.a",
            "ai_genai_prioridade": "3.e",
            "data_lake": "6.c", "data_warehouse": "6.e",
        }
        cols = {k: _find_by_prefix(code_to_col, v) for k, v in p.items()}
        out = pd.DataFrame({k: df[v] if v else None for k, v in cols.items()})

        chatgpt_col = next((col for code, col in code_to_col.items()
                             if re.match(r"^4\.[a-z]$", code) and "chatgpt" in col.lower()), None)
        out["chatgpt_uso"] = df[chatgpt_col] if chatgpt_col else None

        for lang in LANG_LABELS:
            out[f"lang_{lang.lower()}"] = _flag_series(df, _find_by_exact_label(label_to_col, lang))
        for key, label in CLOUD_LABELS.items():
            out[f"cloud_{key}"] = _flag_series(df, _find_by_exact_label(label_to_col, label))
        for key, label in BI_LABELS.items():
            out[f"bi_{key}"] = _flag_series(df, _find_by_exact_label(label_to_col, label))

    out.insert(0, "survey_year", year)
    return out


def build_silver():
    SILVER.mkdir(parents=True, exist_ok=True)
    frames = []
    for year, path in RAW_FILES.items():
        std = _standardize_year(year, path)
        frames.append(std)
        std.to_csv(SILVER / f"profissionais_dados_{year}.csv", index=False, encoding="utf-8")
        print(f"[silver] {year}: {std.shape[0]} linhas x {std.shape[1]} colunas padronizadas")

    full = pd.concat(frames, ignore_index=True)
    full.to_csv(SILVER / "profissionais_dados_2023_2025.csv", index=False, encoding="utf-8")
    print(f"[silver] consolidado: {full.shape[0]} linhas")
    return full


# ---------------------------------------------------------------------------
# 3) GOLD - tabelas agregadas para as perguntas de negocio
# ---------------------------------------------------------------------------
def build_gold(full: pd.DataFrame):
    GOLD.mkdir(parents=True, exist_ok=True)

    def save(name, frame):
        frame.to_csv(GOLD / f"{name}.csv", index=False, encoding="utf-8")
        print(f"[gold] {name}: {frame.shape[0]} linhas")

    # Q1 - estrutura do mercado (cargo x ano)
    save("mercado_por_cargo_ano",
         full.groupby(["survey_year", "cargo_atual"]).size()
             .reset_index(name="profissionais").sort_values(["survey_year", "profissionais"], ascending=[True, False]))

    # Q2 - perfis mais valorizados (senioridade x faixa salarial)
    save("senioridade_x_salario",
         full.groupby(["survey_year", "nivel_senioridade", "faixa_salarial"]).size()
             .reset_index(name="profissionais"))

    # Q3 - diversidade de genero (genero x cargo x ano)
    save("genero_x_cargo_ano",
         full.groupby(["survey_year", "genero", "cargo_atual"]).size()
             .reset_index(name="profissionais"))
    save("genero_x_senioridade_ano",
         full.groupby(["survey_year", "genero", "nivel_senioridade"]).size()
             .reset_index(name="profissionais"))

    # Q4 - tecnologias mais adotadas (linguagens, cloud, BI) por ano
    lang_cols = [c for c in full.columns if c.startswith("lang_")]
    cloud_cols = [c for c in full.columns if c.startswith("cloud_")]
    bi_cols = [c for c in full.columns if c.startswith("bi_")]
    tech_adoption = (
        full.groupby("survey_year")[lang_cols + cloud_cols + bi_cols]
        .mean()
        .reset_index()
    )
    save("adocao_tecnologias_ano", tech_adoption)

    # Q5 - adocao de IA generativa
    save("ia_generativa_x_ano",
         full.groupby(["survey_year", "ai_genai_prioridade"]).size()
             .reset_index(name="profissionais"))
    save("chatgpt_uso_x_ano",
         full.groupby(["survey_year", "chatgpt_uso"]).size()
             .reset_index(name="profissionais"))

    # Q6 - diferencas regionais / senioridade / modelo de trabalho
    save("regiao_x_salario_ano",
         full.groupby(["survey_year", "regiao_mora", "faixa_salarial"]).size()
             .reset_index(name="profissionais"))
    save("modelo_trabalho_x_ano",
         full.groupby(["survey_year", "modelo_trabalho_atual"]).size()
             .reset_index(name="profissionais"))
    save("senioridade_x_modelo_trabalho",
         full.groupby(["survey_year", "nivel_senioridade", "modelo_trabalho_atual"]).size()
             .reset_index(name="profissionais"))

    # Q7 - maturidade de dados na empresa (data lake / warehouse / tamanho do time)
    save("maturidade_dados_empresa",
         full.groupby(["survey_year", "data_lake", "data_warehouse"]).size()
             .reset_index(name="empresas_respondentes"))
    save("tamanho_time_dados_ano",
         full.groupby(["survey_year", "num_pessoas_dados_empresa"]).size()
             .reset_index(name="profissionais"))


if __name__ == "__main__":
    ingest_bronze()
    full = build_silver()
    build_gold(full)
    print("OK - pipeline local concluido.")
