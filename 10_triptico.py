"""Figura 3: (a) legado de violencia sexual armada 1985–2016, (b) fecundidad 10–14 años 2017–2025,
(c) víctimas NNA de delitos sexuales denunciadas en Fiscalía 2017–2025. Todas tasas suavizadas (Bayes empírico global).
Guarda también 01_datos_procesados/indicadores_eb_mpio.csv (insumo de LISA y modelos)."""
import os, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
B = os.path.expanduser("~/mnt/feminista"); D = f"{B}/Data"; O = f"{B}/ouputs"
BL, SEC, MED, MALTA, ALTA, MAX, ACENTO = "#ffffff", "#97ebdb", "#00c2c7", "#0086ad", "#005582", "#00304a", "#ff8a7a"
plt.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "none", "font.family": "DejaVu Sans", "text.color": MAX})
def eb(y, n):
    y, n = np.asarray(y, float), np.asarray(n, float); r = y / n; m = y.sum() / n.sum()
    s2 = max((n * (r - m) ** 2).sum() / n.sum() - m / n.mean(), 1e-15); w = s2 / (s2 + m / n); return w * r + (1 - w) * m
p = pd.read_parquet(f"{O}/01_datos_procesados/panel_mpio_anio.parquet")
L = pd.read_csv(f"{O}/01_datos_procesados/legado_mpio.csv", dtype={"cod_dane": str})
pob = pd.read_csv(f"{O}/01_datos_procesados/poblacion_mpio_anio.csv", dtype={"cod_dane": str})
pa = pob[pob.anio.between(1985, 2016)].groupby("cod_dane").pob_total.sum().rename("pob_anios_8516")
q = p[p.anio.between(2017, 2025)].groupby("cod_dane").agg(nac=("nac_madre_10_14", "sum"), mj=("muj_10_14", "sum"), vs=("vs_nna", "sum"), pob017=("pob_0_17", "sum"))
x = q.join(L.set_index("cod_dane")[["leg_casos_vs"]]).join(pa).dropna(subset=["pob_anios_8516"])
x = x[(x.mj > 0) & (x.pob017 > 0)]
x["leg_eb"] = eb(x.leg_casos_vs, x.pob_anios_8516) * 1e5
x["fec_eb"] = eb(x.nac, x.mj) * 1e3
x["den_eb"] = eb(x.vs, x.pob017) * 1e5
x.reset_index().to_csv(f"{O}/01_datos_procesados/indicadores_eb_mpio.csv", index=False)
print(x[["leg_eb", "fec_eb", "den_eb"]].describe().round(2))
m = gpd.read_file(f"{D}/shapefiles_dane/MGN_ADM_MPIO_GRAFICO.shp")[["mpio_cdpmp", "geometry"]].rename(columns={"mpio_cdpmp": "cod_dane"}).to_crs(9377)
m["geometry"] = m.geometry.simplify(50); m = m[~m.cod_dane.str.startswith("88")].merge(x.reset_index(), on="cod_dane", how="left")
cols = [SEC, MED, MALTA, ALTA, MAX]
def clases(v):
    qs = np.nanquantile(v, [0.2, 0.4, 0.6, 0.8]); return [-np.inf, *qs, np.inf]
P = [("leg_eb", "Violencia sexual armada, 1985–2016", "Casos por 100.000 personas-año", 2),
     ("fec_eb", "Embarazo en niñas, 2017–2025", "Nacimientos por 1.000 niñas de 10–14", 2),
     ("den_eb", "Denuncias de violencia sexual contra NNA, 2017–2025", "Víctimas por 100.000 personas-año de 0–17", 1)]
def fmt(v, d): return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def panel(ax, var, d):
    b = clases(m[var]); cmap = ListedColormap(cols); norm = BoundaryNorm(b, 5)
    m.plot(ax=ax, column=var, cmap=cmap, norm=norm, edgecolor="white", linewidth=0.06, missing_kwds={"color": "#e6e6e6"}); ax.set_axis_off()
    return [f"< {fmt(b[1], d)}"] + [f"{fmt(b[i], d)} – {fmt(b[i+1], d)}" for i in range(1, 4)] + [f"≥ {fmt(b[4], d)}"]
def guardar(fig, carpeta, nombre):
    os.makedirs(carpeta, exist_ok=True)
    for ext in ("png", "pdf", "svg"): fig.savefig(f"{carpeta}/{nombre}.{ext}", dpi=600, facecolor=BL, bbox_inches="tight")
    plt.close(fig)
fig, axs = plt.subplots(1, 3, figsize=(7.2, 4.1), facecolor=BL, gridspec_kw={"wspace": 0.04})
for k, (ax, (var, tit, und, d)) in enumerate(zip(axs, P)):
    et = panel(ax, var, d)
    ax.text(0.0, 1.0, f"({'abc'[k]})", transform=ax.transAxes, ha="left", va="top", fontsize=8, color=MAX)
    ax.legend(handles=[Patch(facecolor=c, edgecolor="none", label=l) for c, l in zip(cols, et)], title=und, loc="upper center",
              bbox_to_anchor=(0.5, -0.01), frameon=False, fontsize=5.6, title_fontsize=5.8, handlelength=1.2, handleheight=0.8, labelspacing=0.25)
guardar(fig, f"{O}/03_mapas/documento", "Figura 3 - Violencia sexual armada 1985-2016 embarazo en niñas y denuncias 2017-2025 por municipio")
fig = plt.figure(figsize=(16, 9), facecolor=BL)
TT = ["Violencia sexual armada\n1985–2016", "Embarazo en niñas de 10–14 años\n2017–2025", "Denuncias de violencia sexual\ncontra NNA, 2017–2025"]
for k, ((var, tit, und, d), tt) in enumerate(zip(P, TT)):
    ax = fig.add_axes([0.02 + k * 0.325, 0.17, 0.31, 0.62])
    et = panel(ax, var, d)
    fig.text(0.02 + k * 0.325 + 0.155, 0.81, tt, ha="center", va="bottom", fontsize=14, fontweight="bold", color=MAX, linespacing=1.15)
    ax.legend(handles=[Patch(facecolor=c, edgecolor="none", label=l) for c, l in zip(cols, et)], title=und, loc="upper center",
              bbox_to_anchor=(0.5, -0.01), frameon=False, fontsize=10, title_fontsize=10.5, ncol=3, handlelength=1.4, columnspacing=1.0)
fig.text(0.02, 0.955, "La guerra que se hereda: legado, embarazo en niñas y silencio", fontsize=22, fontweight="bold", color=MAX, ha="left")
fig.text(0.02, 0.915, "Los municipios con más violencia sexual armada coinciden hoy con más niñas madres y menos denuncias", fontsize=13.5, color=ALTA, ha="left")
fig.text(0.02, 0.025, "Fuentes: CNMH-OMC (corte 09/2026); DANE, estadísticas vitales y proyecciones CNPV 2018; Fiscalía General de la Nación, Víctimas V3. "
         "Tasas suavizadas con Bayes empírico; clases por quintiles.", fontsize=9, color=ALTA, ha="left")
os.makedirs(f"{O}/03_mapas/presentacion", exist_ok=True)
for ext in ("png", "pdf", "svg"): fig.savefig(f"{O}/03_mapas/presentacion/Mapa 3 presentacion - La guerra que se hereda legado embarazo y silencio.{ext}", dpi=600, facecolor=BL)
plt.close(fig)
print("ok")
