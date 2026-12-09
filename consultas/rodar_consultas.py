"""Roda as consultas SQL das camadas Bronze, Silver e Gold direto nos arquivos
(CSV) usando DuckDB, e salva cada resultado em consultas/resultados/.

Uso (a partir da pasta raiz do projeto):
    pip install duckdb
    python consultas/rodar_consultas.py            # roda tudo
    python consultas/rodar_consultas.py gold       # só uma camada
"""
import re
import sys
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parent.parent
PASTA_SQL = RAIZ / "consultas"
PASTA_RESULTADOS = PASTA_SQL / "resultados"
ARQUIVOS = {"bronze": "01_bronze.sql", "silver": "02_silver.sql", "gold": "03_gold.sql"}


def ler_blocos(arquivo):
    """Divide o .sql em blocos nomeados por '-- name: <nome>'."""
    texto = arquivo.read_text(encoding="utf-8")
    partes = re.split(r"^-- name:\s*(\S+)\s*$", texto, flags=re.M)
    return [(partes[i], partes[i + 1].strip()) for i in range(1, len(partes), 2)]


def main():
    camadas = sys.argv[1:] or list(ARQUIVOS)
    PASTA_RESULTADOS.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET file_search_path = '{RAIZ.as_posix()}'")
    for camada in camadas:
        print(f"\n===== {camada.upper()} =====")
        for nome, sql in ler_blocos(PASTA_SQL / ARQUIVOS[camada]):
            df = con.execute(sql).df()
            df.to_csv(PASTA_RESULTADOS / f"{nome}.csv", index=False, encoding="utf-8-sig")
            print(f"\n--- {nome} ({len(df)} linhas)")
            print(df.head(12).to_string(index=False, max_colwidth=60))


if __name__ == "__main__":
    main()
