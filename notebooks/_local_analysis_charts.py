"""
Analise exploratoria (camada Gold) + geracao dos graficos executivos.

Le Solucao/data/silver/profissionais_dados_2023_2025.csv (gerado por
_local_prototype_etl.py), responde as 7 perguntas de negocio do Tech Challenge
e salva:
  - PNGs em Solucao/graficos/  (para o PPTX)
  - Solucao/graficos/insights.json (numeros-chave para a narrativa)

Paleta de cores segue a skill de dataviz (references/palette.md): ordem
categorica fixa e rampa sequencial azul para series ordenadas no tempo (anos).
"""
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
import pandas as pd

SOL = Path(__file__).resolve().parents[1]
SILVER = SOL / "data" / "silver" / "profissionais_dados_2023_2025.csv"
GOLD = SOL / "data" / "gold"
OUT = SOL / "graficos"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Paleta (dataviz skill / references/palette.md)
# ---------------------------------------------------------------------------
CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
SEQ_BLUE = {2023: "#6da7ec", 2024: "#2a78d6", 2025: "#184f95"}  # steps 300/450/600
SURFACE = "#fcfcfb"
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"

plt.rcParams.update({
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "text.color": INK_PRIMARY,
    "axes.edgecolor": BASELINE,
    "axes.labelcolor": INK_SECONDARY,
    "xtick.color": INK_MUTED,
    "ytick.color": INK_MUTED,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "font.size": 12,
})

insights = {}


def style_ax(ax, hide_spines=("top", "right", "left")):
    for s in hide_spines:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(BASELINE)
    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.tick_params(length=0)


def savefig(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"[chart] {name}.png")


# ---------------------------------------------------------------------------
# Carga + normalizacoes pontuais
# ---------------------------------------------------------------------------
df = pd.read_csv(SILVER)

CARGO_MAP = {
    "Engenheiro de Dados/Arquiteto de Dados/Data Engineer/Data Architect": "Engenheiro de Dados/Data Engineer",
    "Engenheiro de Dados/Data Engineer/Data Architect": "Engenheiro de Dados/Data Engineer",
    "Arquiteto de Dados/Data Architect": "Engenheiro de Dados/Data Engineer",
}
df["cargo_norm"] = df["cargo_atual"].replace(CARGO_MAP)

def salary_midpoint(label):
    if not isinstance(label, str):
        return np.nan
    nums = [float(re.sub(r"\D", "", n)) for n in re.findall(r"[\d.]+", label)]
    if not nums:
        return np.nan
    if "Acima" in label:
        return nums[0] * 1.15
    if "Menos" in label:
        return nums[0] / 2
    if len(nums) >= 2:
        lo, hi = nums[0], nums[1]
        if hi < lo:  # corrige typo tipo "25.001 a 3000"
            hi = lo + 5000
        return (lo + hi) / 2
    return nums[0]


df["salario_ponto_medio"] = df["faixa_salarial"].apply(salary_midpoint)

SENIORITY_ORDER = ["Júnior", "Pleno", "Sênior", "Especialista/Staff+"]
df["nivel_senioridade"] = df["nivel_senioridade"].astype(str).where(df["nivel_senioridade"].notna())

YEARS = [2023, 2024, 2025]


# ===========================================================================
# Q1 - Estrutura do mercado brasileiro de dados
# ===========================================================================
top_cargos = (
    df[df["survey_year"] == 2025]["cargo_norm"].value_counts(normalize=True).head(8).sort_values()
)
fig, ax = plt.subplots(figsize=(9, 5.2))
ax.barh(top_cargos.index, top_cargos.values * 100, color=CAT[0], height=0.62)
for y, v in zip(top_cargos.index, top_cargos.values * 100):
    ax.text(v + 0.4, y, f"{v:.0f}%", va="center", color=INK_PRIMARY, fontsize=11)
ax.set_xlabel("% dos respondentes (2025)")
ax.set_title("Cargos mais comuns no mercado de dados no Brasil", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
style_ax(ax)
ax.set_xlim(0, max(top_cargos.values * 100) * 1.25)
savefig(fig, "01_top_cargos_2025")

situacao = df.groupby(["survey_year", "situacao_trabalho"]).size().reset_index(name="n")
situacao["pct"] = situacao.groupby("survey_year")["n"].transform(lambda s: s / s.sum() * 100)
top_sit = situacao[situacao["situacao_trabalho"].isin(["Empregado (CLT)", "Empreendedor ou Empregado (CNPJ)",
                                                        "Freelancer", "Desempregado, buscando recolocação"])]
fig, ax = plt.subplots(figsize=(9, 5))
width = 0.2
sits = ["Empregado (CLT)", "Empreendedor ou Empregado (CNPJ)", "Freelancer", "Desempregado, buscando recolocação"]
x = np.arange(len(sits))
for i, year in enumerate(YEARS):
    vals = [top_sit[(top_sit.survey_year == year) & (top_sit.situacao_trabalho == s)]["pct"].sum() for s in sits]
    ax.bar(x + (i - 1) * width, vals, width=width, label=str(year), color=SEQ_BLUE[year])
ax.set_xticks(x)
ax.set_xticklabels(["CLT", "PJ/Empreendedor", "Freelancer", "Desempregado"])
ax.set_ylabel("% dos respondentes")
ax.set_title("Situação de trabalho — evolução 2023-2025", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
ax.legend(frameon=False, ncol=3, loc="upper right")
style_ax(ax)
savefig(fig, "02_situacao_trabalho_evolucao")

insights["top_cargos_2025"] = (top_cargos * 100).round(1).to_dict()

# ===========================================================================
# Q2 - Perfis mais valorizados (senioridade x salario)
# ===========================================================================
sal_sen = (
    df[df.survey_year == 2025]
    .dropna(subset=["nivel_senioridade", "salario_ponto_medio"])
    .groupby("nivel_senioridade")["salario_ponto_medio"].mean()
    .reindex(SENIORITY_ORDER)
    .dropna()
)
fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.bar(sal_sen.index, sal_sen.values, color=CAT[0], width=0.55)
for b, v in zip(bars, sal_sen.values):
    ax.text(b.get_x() + b.get_width() / 2, v + 400, f"R$ {v:,.0f}".replace(",", "."), ha="center", color=INK_PRIMARY, fontsize=11)
ax.set_ylabel("Salário mensal médio estimado (R$)")
ax.set_title("Remuneração por senioridade (2025)", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
style_ax(ax)
savefig(fig, "03_salario_por_senioridade_2025")

insights["salario_medio_por_senioridade_2025"] = sal_sen.round(0).to_dict()

sal_cargo = (
    df[df.survey_year == 2025]
    .dropna(subset=["salario_ponto_medio"])
    .groupby("cargo_norm")["salario_ponto_medio"]
    .agg(["mean", "count"])
)
sal_cargo = sal_cargo[sal_cargo["count"] >= 40].sort_values("mean", ascending=True).tail(8)
fig, ax = plt.subplots(figsize=(9, 5.2))
ax.barh(sal_cargo.index, sal_cargo["mean"], color=CAT[0], height=0.6)
for y, v in zip(sal_cargo.index, sal_cargo["mean"]):
    ax.text(v + 300, y, f"R$ {v:,.0f}".replace(",", "."), va="center", fontsize=10.5, color=INK_PRIMARY)
ax.set_xlabel("Salário mensal médio estimado (R$)")
ax.set_title("Cargos mais bem remunerados (2025)", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
style_ax(ax)
ax.set_xlim(0, sal_cargo["mean"].max() * 1.25)
savefig(fig, "04_salario_por_cargo_2025")

# ===========================================================================
# Q3 - Diversidade de genero
# ===========================================================================
gen_year = df.groupby(["survey_year", "genero"]).size().reset_index(name="n")
gen_year["pct"] = gen_year.groupby("survey_year")["n"].transform(lambda s: s / s.sum() * 100)
fem = gen_year[gen_year.genero == "Feminino"].set_index("survey_year")["pct"]
fig, ax = plt.subplots(figsize=(7.5, 5))
ax.bar([str(y) for y in YEARS], [fem.get(y, 0) for y in YEARS], color=[SEQ_BLUE[y] for y in YEARS], width=0.5)
for i, y in enumerate(YEARS):
    v = fem.get(y, 0)
    ax.text(i, v + 0.5, f"{v:.1f}%", ha="center", color=INK_PRIMARY, fontsize=11)
ax.set_ylabel("% mulheres entre os respondentes")
ax.set_title("Participação feminina no mercado de dados", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
style_ax(ax)
ax.set_ylim(0, max(fem.values) * 1.4)
savefig(fig, "05_participacao_feminina_evolucao")

gen_sen = df[(df.survey_year == 2025) & df.genero.isin(["Masculino", "Feminino"])]
gen_sen = gen_sen.groupby(["nivel_senioridade", "genero"]).size().reset_index(name="n")
gen_sen["pct"] = gen_sen.groupby("nivel_senioridade")["n"].transform(lambda s: s / s.sum() * 100)
pivot = gen_sen.pivot(index="nivel_senioridade", columns="genero", values="pct").reindex(SENIORITY_ORDER).dropna()
fig, ax = plt.subplots(figsize=(8.5, 5.6))
ax.bar(pivot.index, pivot["Feminino"], color=CAT[4], width=0.5, label="Feminino")
ax.bar(pivot.index, pivot["Masculino"], bottom=pivot["Feminino"], color=CAT[0], width=0.5, label="Masculino")
for i, idx in enumerate(pivot.index):
    ax.text(i, pivot["Feminino"][idx] / 2, f"{pivot['Feminino'][idx]:.0f}%", ha="center", va="center", color="white", fontsize=10.5, weight="bold")
ax.set_ylabel("% dentro de cada nível")
fig.suptitle("Diversidade de gênero por senioridade (2025)", x=0.02, ha="left", fontsize=14, weight="bold", color=INK_PRIMARY, y=0.98)
ax.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.01))
style_ax(ax)
fig.subplots_adjust(top=0.84)
savefig(fig, "06_genero_por_senioridade_2025")

insights["pct_feminino_por_ano"] = fem.round(1).to_dict()
insights["pct_feminino_por_senioridade_2025"] = pivot["Feminino"].round(1).to_dict()

# ===========================================================================
# Q4 - Tecnologias mais adotadas
# ===========================================================================
tech = pd.read_csv(GOLD / "adocao_tecnologias_ano.csv").set_index("survey_year")
langs = ["lang_python", "lang_sql", "lang_r", "lang_java", "lang_scala", "lang_javascript"]
lang_2025 = (tech.loc[2025, langs] * 100).dropna().sort_values()
label_map = {"lang_python": "Python", "lang_sql": "SQL", "lang_r": "R", "lang_java": "Java",
             "lang_scala": "Scala", "lang_javascript": "JavaScript"}
fig, ax = plt.subplots(figsize=(8.5, 5))
ax.barh([label_map[i] for i in lang_2025.index], lang_2025.values, color=CAT[0], height=0.6)
for y, v in zip([label_map[i] for i in lang_2025.index], lang_2025.values):
    ax.text(v + 1, y, f"{v:.0f}%", va="center", color=INK_PRIMARY, fontsize=11)
ax.set_xlabel("% que utiliza no trabalho (2025)")
ax.set_title("Linguagens de programação mais utilizadas", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
style_ax(ax)
ax.set_xlim(0, lang_2025.max() * 1.25)
savefig(fig, "07_linguagens_2025")

clouds = ["cloud_aws", "cloud_azure", "cloud_gcp"]
cloud_label = {"cloud_aws": "AWS", "cloud_azure": "Azure", "cloud_gcp": "Google Cloud"}
fig, ax = plt.subplots(figsize=(8.5, 5))
width = 0.22
x = np.arange(len(clouds))
for i, year in enumerate(YEARS):
    vals = (tech.loc[year, clouds] * 100).values
    ax.bar(x + (i - 1) * width, vals, width=width, color=SEQ_BLUE[year], label=str(year))
ax.set_xticks(x)
ax.set_xticklabels([cloud_label[c] for c in clouds])
ax.set_ylabel("% que utiliza no trabalho")
ax.set_title("Adoção de provedores de Cloud — evolução 2023-2025", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
ax.legend(frameon=False, ncol=3)
style_ax(ax)
savefig(fig, "08_cloud_evolucao")

bis = ["bi_powerbi", "bi_tableau", "bi_looker", "bi_quicksight"]
bi_label = {"bi_powerbi": "Power BI", "bi_tableau": "Tableau", "bi_looker": "Looker", "bi_quicksight": "Amazon QuickSight"}
bi_2025 = (tech.loc[2025, bis] * 100).sort_values()
fig, ax = plt.subplots(figsize=(8.5, 4.6))
ax.barh([bi_label[i] for i in bi_2025.index], bi_2025.values, color=CAT[0], height=0.55)
for y, v in zip([bi_label[i] for i in bi_2025.index], bi_2025.values):
    ax.text(v + 0.8, y, f"{v:.0f}%", va="center", color=INK_PRIMARY, fontsize=11)
ax.set_xlabel("% que utiliza no trabalho (2025)")
ax.set_title("Ferramentas de BI mais utilizadas", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
style_ax(ax)
ax.set_xlim(0, bi_2025.max() * 1.3)
savefig(fig, "09_bi_tools_2025")

insights["linguagens_2025_pct"] = lang_2025.round(1).to_dict()
insights["cloud_por_ano_pct"] = {str(y): (tech.loc[y, clouds] * 100).round(1).to_dict() for y in YEARS}
insights["bi_2025_pct"] = bi_2025.round(1).to_dict()

# ===========================================================================
# Q5 - Adocao de IA generativa
# ===========================================================================
def bucket_ai(v):
    if not isinstance(v, str):
        return np.nan
    if v.startswith("Sim"):
        return "Prioridade da empresa"
    if v.startswith("Mais ou menos"):
        return "Iniciativa pontual, sem foco"
    if v.startswith("Não é uma iniciativa"):
        return "Não é prioridade"
    return "Não sabe opinar"


df["ai_bucket"] = df["ai_genai_prioridade"].apply(bucket_ai)
ai_2025 = df[df.survey_year == 2025]["ai_bucket"].value_counts(normalize=True).mul(100)
order_ai = ["Prioridade da empresa", "Iniciativa pontual, sem foco", "Não é prioridade", "Não sabe opinar"]
ai_2025 = ai_2025.reindex(order_ai).dropna()
fig, ax = plt.subplots(figsize=(8.5, 5))
ax.bar(ai_2025.index, ai_2025.values, color=CAT[:len(ai_2025)], width=0.55)
for i, v in enumerate(ai_2025.values):
    ax.text(i, v + 0.7, f"{v:.0f}%", ha="center", color=INK_PRIMARY, fontsize=11)
ax.set_ylabel("% das empresas (respondentes, 2025)")
ax.set_title("IA Generativa como prioridade estratégica", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
ax.set_xticklabels(ai_2025.index, rotation=12, ha="right")
style_ax(ax)
savefig(fig, "10_ia_generativa_prioridade_2025")

def bucket_chatgpt(v):
    if not isinstance(v, str):
        return np.nan
    if "Não uso" in v:
        return "Não usa"
    if "empresa" in v.lower() and "paga" in v.lower():
        return "Usa (empresa paga)"
    if "pago" in v.lower():
        return "Usa (paga do bolso)"
    if "gratuita" in v.lower():
        return "Usa (gratuito)"
    if "copilot" in v.lower():
        return "Usa (tipo Copilot)"
    return "Outro"


df["chatgpt_bucket"] = df["chatgpt_uso"].apply(bucket_chatgpt)
chat = df[df.survey_year.isin([2024, 2025])].groupby(["survey_year", "chatgpt_bucket"]).size().reset_index(name="n")
chat["pct"] = chat.groupby("survey_year")["n"].transform(lambda s: s / s.sum() * 100)
order_chat = ["Não usa", "Usa (gratuito)", "Usa (paga do bolso)", "Usa (empresa paga)", "Usa (tipo Copilot)"]
fig, ax = plt.subplots(figsize=(9.5, 5))
width = 0.35
x = np.arange(len(order_chat))
for i, year in enumerate([2024, 2025]):
    vals = [chat[(chat.survey_year == year) & (chat.chatgpt_bucket == c)]["pct"].sum() for c in order_chat]
    ax.bar(x + (i - 0.5) * width, vals, width=width, color=SEQ_BLUE[year], label=str(year))
ax.set_xticks(x)
ax.set_xticklabels(order_chat, rotation=14, ha="right")
ax.set_ylabel("% dos profissionais")
ax.set_title("Uso pessoal de ChatGPT/LLMs no trabalho", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
ax.legend(frameon=False)
style_ax(ax)
savefig(fig, "11_uso_chatgpt_2024_2025")

insights["ia_generativa_prioridade_2025_pct"] = ai_2025.round(1).to_dict()
insights["uso_chatgpt_pct"] = {
    str(y): chat[chat.survey_year == y].set_index("chatgpt_bucket")["pct"].round(1).to_dict()
    for y in [2024, 2025]
}

# ===========================================================================
# Q6 - Diferencas regionais / senioridade / modelo de trabalho
# ===========================================================================
sal_reg = (
    df[df.survey_year == 2025]
    .dropna(subset=["salario_ponto_medio", "regiao_mora"])
    .groupby("regiao_mora")["salario_ponto_medio"].mean()
    .sort_values()
)
fig, ax = plt.subplots(figsize=(8.5, 5))
ax.barh(sal_reg.index, sal_reg.values, color=CAT[0], height=0.55)
for y, v in zip(sal_reg.index, sal_reg.values):
    ax.text(v + 200, y, f"R$ {v:,.0f}".replace(",", "."), va="center", fontsize=10.5, color=INK_PRIMARY)
ax.set_xlabel("Salário mensal médio estimado (R$)")
ax.set_title("Remuneração por região (2025)", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
style_ax(ax)
ax.set_xlim(0, sal_reg.max() * 1.25)
savefig(fig, "12_salario_por_regiao_2025")

def bucket_modelo(v):
    if not isinstance(v, str):
        return np.nan
    if "100% remoto" in v:
        return "100% remoto"
    if "100% presencial" in v:
        return "100% presencial"
    return "Híbrido"


df["modelo_bucket"] = df["modelo_trabalho_atual"].apply(bucket_modelo)
modelo = df.groupby(["survey_year", "modelo_bucket"]).size().reset_index(name="n")
modelo["pct"] = modelo.groupby("survey_year")["n"].transform(lambda s: s / s.sum() * 100)
order_modelo = ["100% remoto", "Híbrido", "100% presencial"]
fig, ax = plt.subplots(figsize=(8.5, 5))
width = 0.22
x = np.arange(len(order_modelo))
for i, year in enumerate(YEARS):
    vals = [modelo[(modelo.survey_year == year) & (modelo.modelo_bucket == m)]["pct"].sum() for m in order_modelo]
    ax.bar(x + (i - 1) * width, vals, width=width, color=SEQ_BLUE[year], label=str(year))
ax.set_xticks(x)
ax.set_xticklabels(order_modelo)
ax.set_ylabel("% dos profissionais")
ax.set_title("Modelo de trabalho — evolução 2023-2025", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
ax.legend(frameon=False, ncol=3)
style_ax(ax)
savefig(fig, "13_modelo_trabalho_evolucao")

insights["salario_medio_por_regiao_2025"] = sal_reg.round(0).to_dict()
insights["modelo_trabalho_pct_por_ano"] = {
    str(y): modelo[modelo.survey_year == y].set_index("modelo_bucket")["pct"].round(1).to_dict() for y in YEARS
}

# ===========================================================================
# Q7 - Maturidade / oportunidades para quem investe em Dados & IA
# ===========================================================================
maturidade_2025 = df[df.survey_year == 2025][["data_lake", "data_warehouse"]]
lake_num = pd.to_numeric(maturidade_2025["data_lake"], errors="coerce")
dw_num = pd.to_numeric(maturidade_2025["data_warehouse"], errors="coerce")
n_lake, n_dw = lake_num.notna().sum(), dw_num.notna().sum()
pct_lake = (lake_num == 1).sum() / n_lake * 100
pct_dw = (dw_num == 1).sum() / n_dw * 100
fig, ax = plt.subplots(figsize=(7, 5))
labels = [f"Possui\nData Lake\n(n={n_lake})", f"Possui\nData Warehouse\n(n={n_dw})"]
vals = [pct_lake, pct_dw]
ax.bar(labels, vals, color=[CAT[0], CAT[2]], width=0.45)
for i, v in enumerate(vals):
    ax.text(i, v + 1.2, f"{v:.0f}%", ha="center", color=INK_PRIMARY, fontsize=12, weight="bold")
ax.set_ylabel("% entre quem respondeu (gestores/líderes de dados, 2025)")
ax.set_title("Maturidade de infraestrutura de dados", loc="left", fontsize=14, weight="bold", color=INK_PRIMARY)
ax.set_ylim(0, max(vals) * 1.3)
style_ax(ax)
savefig(fig, "14_maturidade_dados_2025")

insights["maturidade_dados_2025_pct"] = {"data_lake": round(pct_lake, 1), "data_warehouse": round(pct_dw, 1),
                                           "n_respondentes_data_lake": int(n_lake), "n_respondentes_data_warehouse": int(n_dw)}

# ---------------------------------------------------------------------------
with open(OUT / "insights.json", "w", encoding="utf-8") as f:
    json.dump(insights, f, ensure_ascii=False, indent=2, default=str)
print("\nOK - graficos e insights.json gerados em", OUT.relative_to(SOL))
