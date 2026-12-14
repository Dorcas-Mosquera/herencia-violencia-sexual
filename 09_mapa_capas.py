"""Mapas en dos versiones (presentación y documento), fondo blanco.
Mapa en capas: (fondo) fecundidad 10–14 años 2017–2025 suavizada (Bayes empírico global de Marshall)
+ (encima) número de grupos armados con eventos UCDP 2017–2025 por municipio.
Figura 2: presencia por tipo de grupo (4 paneles).
Paleta fija del proyecto. Salidas en ouputs/03_mapas (PNG 300 dpi + PDF vectorial)."""
import os, re, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
B = os.path.expanduser("~/mnt/feminista"); D = f"{B}/Data"; O = f"{B}/ouputs"
BLANCO, SEC, MED, MALTA, ALTA, MAX, ACENTO = "#ffffff", "#97ebdb", "#00c2c7", "#0086ad", "#005582", "#00304a", "#ff8a7a"
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none", "savefig.dpi": 600, "font.family": "DejaVu Sans", "text.color": MAX, "axes.edgecolor": MAX})

# --- Geometría municipal (MAGNA-SIRGAS Origen Nacional), San Andrés en recuadro aparte
m = gpd.read_file(f"{D}/shapefiles_dane/MGN_ADM_MPIO_GRAFICO.shp")[["mpio_cdpmp", "geometry"]].rename(columns={"mpio_cdpmp": "cod_dane"})
m = m.to_crs(9377); m["geometry"] = m.geometry.simplify(50)   # tolerancia 50 m: imperceptible a escala nacional
sai = m[m.cod_dane.str.startswith("88")]; cont = m[~m.cod_dane.str.startswith("88")]

# --- Fecundidad 10–14 agrupada 2017–2025 + Bayes empírico (Marshall, global)
p = pd.read_parquet(f"{O}/01_datos_procesados/panel_mpio_anio.parquet")
q = p[p.anio.between(2017, 2025)].groupby("cod_dane").agg(y=("nac_madre_10_14", "sum"), n=("muj_10_14", "sum")).reset_index()
q = q[q.n > 0]; r = q.y / q.n; mbar = q.y.sum() / q.n.sum()
s2 = max((q.n * (r - mbar) ** 2).sum() / q.n.sum() - mbar / q.n.mean(), 1e-12)
w = s2 / (s2 + mbar / q.n); q["fec_eb"] = (w * r + (1 - w) * mbar) * 1000
print(f"Fecundidad 10–14 nacional 2017–2025: {mbar*1000:.2f} por 1.000 | EB rango {q.fec_eb.min():.2f}–{q.fec_eb.max():.2f}")

# --- Grupos armados (UCDP GED 26.1, 2017–2025, precisión ≤ municipal)
def grupo(a):
    a = a.strip()
    if a in ("Government of Colombia", "Civilians", "Government of Venezuela", ""): return None
    if a == "EGC": return "Clan del Golfo (EGC)"
    if a == "ELN": return "ELN"
    if re.search(r"FARC|EMBF|Oliver Sinisterra|Comandos de la Frontera", a): return "Disidencias FARC"
    return "Otros grupos"
u = pd.read_csv(f"{D}/ucdp/GEDEvent_v26_1.csv", low_memory=False, usecols=["country", "year", "side_a", "side_b", "latitude", "longitude", "where_prec"])
u = u[(u.country == "Colombia") & u.year.between(2017, 2025) & (u.where_prec <= 3)]
pts = gpd.GeoDataFrame(u, geometry=gpd.points_from_xy(u.longitude, u.latitude), crs=4326).to_crs(9377)
j = gpd.sjoin(pts, m[["cod_dane", "geometry"]], predicate="within")
rows = [(c, grupo(x)) for c, a, b in zip(j.cod_dane, j.side_a, j.side_b) for s in (a, b) for x in str(s).split(",")]
g = pd.DataFrame(rows, columns=["cod_dane", "grupo"]).dropna().drop_duplicates()
ng = g.groupby("cod_dane").grupo.nunique().rename("n_grupos")
g.to_csv(f"{O}/01_datos_procesados/grupos_armados_ucdp_2017_2025.csv", index=False)
print("Municipios con al menos un grupo:", ng.size, "| con 2+:", (ng >= 2).sum(), "|", g.grupo.value_counts().to_dict())


mm = m.merge(q[["cod_dane", "fec_eb"]], on="cod_dane", how="left").merge(ng, on="cod_dane", how="left")
mm["n_grupos"] = mm.n_grupos.fillna(0).astype(int)
bins = [0, 0.75, 1.5, 2.5, 4, np.inf]; cols = [SEC, MED, MALTA, ALTA, MAX]
cmap = ListedColormap(cols); norm = BoundaryNorm(bins, cmap.N)
etq = ["< 0,75", "0,75 – 1,5", "1,5 – 2,5", "2,5 – 4", "≥ 4"]
mc = mm[~mm.cod_dane.str.startswith("88")]; msa = mm[mm.cod_dane.str.startswith("88")]
cen = mc[mc.n_grupos > 0].copy(); cen["geometry"] = cen.representative_point()
PRES, DOC = f"{O}/03_mapas/presentacion", f"{O}/03_mapas/documento"

def base(ax, gdf):
    gdf.plot(ax=ax, column="fec_eb", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.08, missing_kwds={"color": "#e6e6e6"})
    ax.set_axis_off()

def circulos(ax, size):
    for z, k in enumerate((3, 2, 1)):   # grandes primero, pequeños encima: ninguno queda oculto
        sel = cen[(cen.n_grupos == k) if k < 3 else (cen.n_grupos >= 3)]
        ax.scatter(sel.geometry.x, sel.geometry.y, s=size[k], color=ACENTO, edgecolor=MAX, linewidth=0.5, alpha=1.0, zorder=5 + z)

def recuadro_sa(fig, rect, fs):
    axi = fig.add_axes(rect); base(axi, msa); axi.set_axis_on(); axi.set_facecolor(BLANCO); axi.set_xticks([]); axi.set_yticks([])
    for sp in axi.spines.values(): sp.set_color(ALTA); sp.set_linewidth(0.5)
    axi.set_title("San Andrés y\nProvidencia", fontsize=fs, color=ALTA)

def guardar(fig, carpeta, nombre, **kw):
    for ext in ("png", "pdf", "svg"): fig.savefig(f"{carpeta}/{nombre}.{ext}", dpi=600, facecolor=BLANCO, **kw)
    plt.close(fig)

# ================= FIGURA 1 · PRESENTACIÓN
size = {1: 9, 2: 34, 3: 85}
fig = plt.figure(figsize=(12, 11), facecolor=BLANCO); ax = fig.add_axes([0.0, 0.06, 0.70, 0.84])
base(ax, mc); circulos(ax, size)
fig.text(0.04, 0.945, "Embarazo en niñas y presencia de grupos armados", fontsize=20, fontweight="bold", color=MAX)
fig.text(0.04, 0.918, "Colombia, municipios, 2017–2025", fontsize=13, color=ALTA)
fig.legend(handles=[Patch(facecolor=c, edgecolor="white", label=l) for c, l in zip(cols, etq)],
           title="Nacimientos de madres de 10–14 años\npor 1.000 niñas de 10–14\n(tasa suavizada)", loc="upper left",
           bbox_to_anchor=(0.70, 0.80), frameon=False, fontsize=10, title_fontsize=10.5, alignment="left")
fig.legend(handles=[Line2D([0], [0], marker="o", ls="", markerfacecolor=ACENTO, markeredgecolor=MAX, markersize=np.sqrt(size[k]), label=t)
                    for k, t in [(1, "1 grupo"), (2, "2 grupos"), (3, "3 o más grupos")]],
           title="Grupos armados distintos con\neventos registrados (UCDP)", loc="upper left", bbox_to_anchor=(0.70, 0.52),
           frameon=False, fontsize=10, title_fontsize=10.5, labelspacing=1.2, alignment="left")
fig.text(0.715, 0.30, f"{ng.size} municipios con al menos un grupo\n{(ng >= 2).sum()} con dos o más grupos a la vez", fontsize=10.5, color=ALTA, va="top")
recuadro_sa(fig, [0.05, 0.70, 0.09, 0.12], 7.5)
fig.text(0.04, 0.025, "Fuentes: DANE, estadísticas vitales y proyecciones de población (CNPV 2018); UCDP GED 26.1 (eventos con precisión municipal o mayor).\n"
         "Tasas suavizadas con Bayes empírico para estabilizar municipios pequeños. Grupos: Clan del Golfo, ELN, disidencias FARC, otros.", fontsize=7.5, color=ALTA)
guardar(fig, PRES, "Mapa 1 presentacion - Embarazo en niñas y grupos armados 2017-2025")

# ================= FIGURA 1 · DOCUMENTO (sin título ni fuente; leyendas fijas en zonas vacías del mapa)
size_d = {1: 5, 2: 20, 3: 52}
fig = plt.figure(figsize=(7.2, 8.6), facecolor=BLANCO); ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
base(ax, mc); circulos(ax, size_d)
ax.legend(handles=[Patch(facecolor=c, edgecolor="none", label=l) for c, l in zip(cols, etq)],
          title="Fecundidad 10–14 años\n(por 1.000 niñas, suavizada)", loc="lower left", bbox_to_anchor=(0.02, 0.03),
          frameon=False, fontsize=7.5, title_fontsize=7.5, alignment="left", handlelength=1.6)
leg_g = [Line2D([0], [0], marker="o", ls="", markerfacecolor=ACENTO, markeredgecolor=MAX, markersize=np.sqrt(size_d[k]), label=t)
         for k, t in [(1, "1"), (2, "2"), (3, "3 o más")]]
lg = ax.legend(handles=leg_g, title="Grupos armados\ncon eventos registrados", loc="upper right", bbox_to_anchor=(0.99, 0.98),
               frameon=False, fontsize=7.5, title_fontsize=7.5, alignment="left", labelspacing=0.9)
ax.add_artist(lg)
ax.legend(handles=[Patch(facecolor=c, edgecolor="none", label=l) for c, l in zip(cols, etq)],
          title="Fecundidad 10–14 años\n(por 1.000 niñas, suavizada)", loc="lower left", bbox_to_anchor=(0.02, 0.03),
          frameon=False, fontsize=7.5, title_fontsize=7.5, alignment="left", handlelength=1.6)
recuadro_sa(fig, [0.04, 0.80, 0.08, 0.11], 6)
guardar(fig, DOC, "Figura 1 - Fecundidad en niñas de 10 a 14 años y grupos armados por municipio 2017-2025")

# ================= FIGURA 2 · por tipo de grupo
G = ["Clan del Golfo (EGC)", "ELN", "Disidencias FARC", "Otros grupos"]
def panel_grupos(fig, axs, fs, con_n=True, letras=False):
    for k, (ax, gr) in enumerate(zip(axs, G)):
        pres = set(g[g.grupo == gr].cod_dane)
        mc.plot(ax=ax, color=SEC, edgecolor="white", linewidth=0.08)
        mc[mc.cod_dane.isin(pres)].plot(ax=ax, color=ACENTO, edgecolor=MAX, linewidth=0.15)
        t = (f"({'abcd'[k]}) " if letras else "") + gr + (f"\n{len(pres)} municipios" if con_n else f" (n = {len(pres)})")
        if letras: ax.text(0.0, 1.0, t, transform=ax.transAxes, ha="left", va="top", fontsize=fs, color=MAX)
        else: ax.set_title(t, fontsize=fs, color=MAX, fontweight="bold")
        ax.set_axis_off()
fig, axs = plt.subplots(1, 4, figsize=(15, 5.4), facecolor=BLANCO, gridspec_kw={"wspace": 0.02})
panel_grupos(fig, axs, 12)
fig.suptitle("¿Dónde operan? Municipios con eventos de violencia registrados por grupo armado, 2017–2025", fontsize=14, color=MAX, fontweight="bold", y=1.0)
fig.text(0.125, 0.04, "Fuente: UCDP GED 26.1. Un municipio puede tener varios grupos. 'Disidencias FARC' agrupa EMC, Segunda Marquetalia, EMBF, Frente Oliver Sinisterra y Comandos de la Frontera.", fontsize=8, color=ALTA)
guardar(fig, PRES, "Mapa 2 presentacion - Donde operan los grupos armados 2017-2025", bbox_inches="tight")
fig, axs = plt.subplots(2, 2, figsize=(7.2, 8.4), facecolor=BLANCO, gridspec_kw={"wspace": 0.0, "hspace": 0.08})
panel_grupos(fig, axs.ravel(), 9, con_n=False, letras=True)
guardar(fig, DOC, "Figura 2 - Municipios con eventos de violencia por grupo armado 2017-2025", bbox_inches="tight")
print("mapas guardados")
