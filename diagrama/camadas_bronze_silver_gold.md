# Arquitetura Medalhão — Mercado de Dados Brasil

Versão em Mermaid (renderiza direto no GitHub). Imagem: `camadas_bronze_silver_gold.png`.

```mermaid
flowchart LR
    subgraph RAW["RAW / Fonte"]
        R1["state_of_data_2023.csv"]
        R2["state_of_data_2024.csv"]
        R3["state_of_data_2025.csv"]
    end

    subgraph BRONZE["BRONZE · ingestão as-is"]
        B["bronze/state_of_data/<br/>Parquet particionado por survey_year<br/>399 / 403 / 388 colunas"]
    end

    subgraph SILVER["SILVER · limpeza e harmonização"]
        S["silver_profissionais_dados<br/>schema único de 38 colunas<br/>1 linha por respondente (14.005)"]
    end

    subgraph GOLD["GOLD · agregados por pergunta"]
        G1["Q1 mercado_por_cargo_ano<br/>situacao_trabalho_ano"]
        G2["Q2 senioridade_x_salario<br/>cargo_x_salario"]
        G3["Q3 genero_x_senioridade_ano<br/>genero_x_cargo_ano"]
        G4["Q4 adocao_tecnologias_ano"]
        G5["Q5 ia_generativa_x_ano<br/>chatgpt_uso_x_ano"]
        G6["Q6 regiao_x_salario_ano<br/>modelo_trabalho_x_ano<br/>senioridade_x_modelo_trabalho"]
        G7["Q7 maturidade_dados_empresa<br/>tamanho_time_dados_ano"]
    end

    subgraph CONSUMO["CONSUMO"]
        A["Amazon Athena"]
        D["DuckDB local<br/>(SQL nos arquivos)"]
        P["Apresentação executiva"]
    end

    R1 & R2 & R3 -->|"Notebook 01<br/>ingestão"| B
    B -->|"Notebook 02<br/>padronização"| S
    S -->|"Notebook 03<br/>agregação"| G1 & G2 & G3 & G4 & G5 & G6 & G7
    GOLD -->|"Glue Data Catalog"| A
    GOLD --> D
    A & D --> P

    classDef bronze fill:#C8834F,color:#fff,stroke:#8A5226
    classDef silver fill:#9C9A94,color:#fff,stroke:#5F5D58
    classDef gold fill:#E2A31B,color:#fff,stroke:#9A6C08
    class B bronze
    class S silver
    class G1,G2,G3,G4,G5,G6,G7 gold
```

| Camada | O que tem | Onde fica | Quem gera | Consultas |
|---|---|---|---|---|
| Raw | 3 CSVs originais da pesquisa | `data/raw/` · `s3://…/raw/` | upload manual | — |
| Bronze | mesmo conteúdo, sem limpeza (+ `survey_year`, `ingestion_ts`) | `data/bronze/` · `s3://…/bronze/` | `01_ingestao_bronze.ipynb` | `consultas/01_bronze.sql` |
| Silver | 1 linha por respondente, 38 colunas padronizadas | `data/silver/` · `s3://…/silver/` | `02_transformacao_silver.ipynb` | `consultas/02_silver.sql` |
| Gold | 13 tabelas agregadas, uma por pergunta de negócio | `data/gold/` · `s3://…/gold/` | `03_agregacao_gold.ipynb` | `consultas/03_gold.sql` e `notebooks/consultas_athena.sql` |
