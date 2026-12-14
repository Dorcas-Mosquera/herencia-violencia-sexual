"""Figura 4: LISA bivariado. (a) legado (x) vs embarazo 10–14 en vecinos (Wy); (b) embarazo (x) vs denuncias en vecinos (Wy).
Pesos de contigüidad tipo reina, estandarizados por fila; municipios sin vecinos (islas) enlazados a su vecino más cercano.
Variables en log de tasas suavizadas (EB). 999 permutaciones, p < 0,05.
Salidas: 01_datos_procesados/lisa_mpio.csv; 05_tablas/moran_global.csv; 03_mapas (presentación y documento)."""
import os, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from libpysal.weights import Queen, KNN, w_union
from esda.moran import Moran, Moran_BV, Moran_Local_BV
B = os.path.expanduser("~/mnt/feminista"); D = f"{B}/Data"; O = f"{B}/ouputs"
BL, SEC, MED, MALTA, ALTA, MAX, ACENTO, NS = "#ffffff", "#97ebdb", "#00c2c7", "#0086ad", "#005582", "#00304a", "#ff8a7a", "#eeeeee"
plt.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "none", "font.family": "DejaVu Sans", "text.color": MAX})
x = pd.read_csv(f"{O}/01_datos_procesados/indicadores_eb_mpio.csv", dtype={"cod_dane": str})
m = gpd.read_file(f"{D}/shapefiles_dane/MGN_ADM_MPIO_GRAFICO.shp")[["mpio_cdpmp", "geometry"]].rename(columns={"mpio_cdpmp": "cod_dane"}).to_crs(9377)
m = m[~m.cod_dane.str.startswith("88")].merge(x, on="cod_dane", how="inner").reset_index(drop=True)
wq = Queen.from_dataframe(m, use_index=False); wk = KNN.from_dataframe(m, k=1)
w = w_union(wq, wk); w.transform = "r"
print("municipios:", w.n, "| islas en reina:", len(wq.islands))
for v in ["leg_eb", "fec_eb", "den_eb"]: m[f"l_{v}"] = np.log(m[v])
np.random.seed(20270526)
glob = []
for v in ["l_leg_eb", "l_fec_eb", "l_den_eb"]:
    mi = Moran(m[v], w, permutations=999); glob.append({"indicador": v[2:], "I_Moran": round(mi.I, 3), "p_sim": mi.p_sim})
for a, b in [("l_leg_eb", "l_fec_eb"), ("l_fec_eb", "l_den_eb"), ("l_leg_eb", "l_den_eb")]:
    mb = Moran_BV(m[a], m[b], w, permutations=999); glob.append({"indicador": f"{a[2:]} x W·{b[2:]}", "I_Moran": round(mb.I, 3), "p_sim": mb.p_sim})
g = pd.DataFrame(glob); os.makedirs(f"{O}/05_tablas", exist_ok=True); g.to_csv(f"{O}/05_tablas/moran_global.csv", index=False); print(g.to_string(index=False))
def lisa(a, b, nombre):
    lb = Moran_Local_BV(m[a], m[b], w, permutations=999, seed=20270526)
    q = pd.Series(lb.q).map({1: "Alto-Alto", 2: "Bajo-Alto", 3: "Bajo-Bajo", 4: "Alto-Bajo"})
    m[nombre] = np.where(lb.p_sim < 0.05, q, "No significativo")
lisa("l_leg_eb", "l_fec_eb", "lisa_legado_embarazo")
lisa("l_fec_eb", "l_den_eb", "lisa_embarazo_denuncia")
m[["cod_dane", "lisa_legado_embarazo", "lisa_embarazo_denuncia"]].to_csv(f"{O}/01_datos_procesados/lisa_mpio.csv", index=False)
for c in ["lisa_legado_embarazo", "lisa_embarazo_denuncia"]: print(c, m[c].value_counts().to_dict())
m["geometry"] = m.geometry.simplify(50)
CA = {"Alto-Alto": MAX, "Bajo-Bajo": SEC, "Alto-Bajo": MALTA, "Bajo-Alto": MED, "No significativo": NS}
CB = {"Alto-Bajo": ACENTO, "Alto-Alto": MAX, "Bajo-Bajo": SEC, "Bajo-Alto": MED, "No significativo": NS}
EA = [("Alto-Alto", "Alto legado, vecinos con alto embarazo"), ("Alto-Bajo", "Alto legado, vecinos con bajo embarazo"),
      ("Bajo-Alto", "Bajo legado, vecinos con alto embarazo"), ("Bajo-Bajo", "Bajo legado, vecinos con bajo embarazo"), ("No significativo", "No significativo")]
EB_ = [("Alto-Bajo", "Foco oculto: alto embarazo, vecinos con baja denuncia"), ("Alto-Alto", "Alto embarazo, vecinos con alta denuncia"),
       ("Bajo-Alto", "Bajo embarazo, vecinos con alta denuncia"), ("Bajo-Bajo", "Bajo embarazo, vecinos con baja denuncia"), ("No significativo", "No significativo")]
def pinta(ax, col, cmap):
    for k, c in cmap.items(): m[m[col] == k].plot(ax=ax, color=c, edgecolor="white", linewidth=0.06)
    ax.set_axis_off()
def leyenda(ax, cmap, etq, fs, loc, anchor, n=None):
    h = [Patch(facecolor=cmap[k], edgecolor="none", label=f"{t} ({(m[n] == k).sum()})" if n else t) for k, t in etq]
    ax.legend(handles=h, loc=loc, bbox_to_anchor=anchor, frameon=False, fontsize=fs, handlelength=1.3, labelspacing=0.45)
def guardar(fig, carpeta, nombre, **kw):
    for ext in ("png", "pdf", "svg"): fig.savefig(f"{carpeta}/{nombre}.{ext}", dpi=600, facecolor=BL, **kw)
    plt.close(fig)
# Documento: 1 × 2, leyendas debajo
fig, axs = plt.subplots(1, 2, figsize=(7.2, 5.6), facecolor=BL, gridspec_kw={"wspace": 0.03})
for k, (ax, col, cm, et) in enumerate(zip(axs, ["lisa_legado_embarazo", "lisa_embarazo_denuncia"], [CA, CB], [EA, EB_])):
    pinta(ax, col, cm); ax.text(0.0, 1.0, f"({'ab'[k]})", transform=ax.transAxes, ha="left", va="top", fontsize=8.5)
    leyenda(ax, cm, et, 6, "upper center", (0.5, 0.0), n=col)
guardar(fig, f"{O}/03_mapas/documento", "Figura 4 - Agrupamientos espaciales bivariados legado-embarazo y embarazo-denuncia por municipio", bbox_inches="tight")
# Presentación 16:9
fig = plt.figure(figsize=(16, 9), facecolor=BL)
TT = ["¿La guerra dejó huella?\nLegado de violencia sexual armada y embarazo en niñas", "Focos ocultos\nAlto embarazo en niñas rodeado de baja denuncia"]
for k, (col, cm, et, tt) in enumerate(zip(["lisa_legado_embarazo", "lisa_embarazo_denuncia"], [CA, CB], [EA, EB_], TT)):
    ax = fig.add_axes([0.03 + k * 0.49, 0.20, 0.45, 0.60]); pinta(ax, col, cm)
    fig.text(0.03 + k * 0.49 + 0.225, 0.815, tt, ha="center", va="bottom", fontsize=14, fontweight="bold", linespacing=1.2)
    leyenda(ax, cm, et, 10.5, "upper center", (0.5, 0.0), n=col)
nf = (m.lisa_embarazo_denuncia == "Alto-Bajo").sum(); nh = (m.lisa_legado_embarazo == "Alto-Alto").sum()
fig.text(0.03, 0.955, "Dónde la violencia se hereda y dónde se calla", fontsize=22, fontweight="bold", ha="left")
fig.text(0.03, 0.915, f"{nh} municipios forman núcleos de alto legado y alto embarazo infantil; {nf} son focos ocultos", fontsize=13.5, color=ALTA, ha="left")
fig.text(0.03, 0.025, "LISA bivariado (Moran local), contigüidad tipo reina, 999 permutaciones, p < 0,05; tasas suavizadas (Bayes empírico) en logaritmo. "
         "Fuentes: CNMH-OMC; DANE; Fiscalía General de la Nación.", fontsize=9, color=ALTA, ha="left")
guardar(fig, f"{O}/03_mapas/presentacion", "Mapa 4 presentacion - Donde la violencia se hereda y donde se calla")
print("ok")
