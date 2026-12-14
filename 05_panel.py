"""Une todas las fuentes en el panel municipal del estudio.
Salidas (01_datos_procesados):
 - panel_mpio_anio.csv / .parquet : municipio × año, 2010–2025 (análisis principal 2017–2025)
 - legado_mpio.csv                : corte transversal (legado 1985–2016 + controles fijos)
Universo: municipios de las proyecciones DANE (base CNPV 2018). Ningún municipio se excluye.
Tasas por 100.000 de la población correspondiente."""
import os, pandas as pd, numpy as np
B = os.path.expanduser("~/mnt/feminista"); O = f"{B}/ouputs/01_datos_procesados"
r = lambda f: pd.read_csv(f"{O}/{f}", dtype={"cod_dane": str})
pob = r("poblacion_mpio_anio.csv")
mpios = pob[pob.anio == 2025].cod_dane.unique()
base = pd.MultiIndex.from_product([mpios, range(2010, 2026)], names=["cod_dane", "anio"]).to_frame(index=False)
p = base.merge(pob, on=["cod_dane", "anio"], how="left")

vs = r("fiscalia_vs_mpio_anio.csv")
p = p.merge(vs, on=["cod_dane", "anio"], how="left")
vcols = [c for c in vs.columns if c.startswith("vs_")]; p[vcols] = p[vcols].fillna(0).astype(int)

imp = r("fiscalia_impunidad_mpio_anio.csv")
imp = imp[imp.poblacion.isin(["nna", "adulto"])]
iw = imp.pivot_table(index=["cod_dane", "anio"], columns=["titulo", "poblacion"], values=["n", "archivado_indag", "avanza"], aggfunc="sum", fill_value=0)
iw.columns = [f"imp_{t}_{po}_{v}" for v, t, po in iw.columns]
p = p.merge(iw.reset_index(), on=["cod_dane", "anio"], how="left")
icols = [c for c in p.columns if c.startswith("imp_")]; p[icols] = p[icols].fillna(0).astype(int)

p = p.merge(r("terridata_mpio_anio.csv"), on=["cod_dane", "anio"], how="left")

# Nacimientos DANE (municipio de residencia de la madre), 2008–2025
nac = r("nacimientos_mpio_anio.csv").drop(columns=["sin_info_mpio"], errors="ignore")
p = p.merge(nac, on=["cod_dane", "anio"], how="left")
hay_nac = p.anio.between(2008, 2025)
for c in ["nac_total", "nac_madre_10_14"]: p.loc[hay_nac, c] = p.loc[hay_nac, c].fillna(0)   # municipio ausente del cuadro = 0 nacimientos

# SIVIGILA 875 (municipio de ocurrencia), 2015–2025
import glob as _g
siv = pd.concat([pd.read_csv(f, dtype={"cod_dane": str}) for f in sorted(_g.glob(f"{O}/_siv_*.csv"))])
siv.to_csv(f"{O}/sivigila_mpio_anio.csv", index=False)
p = p.merge(siv, on=["cod_dane", "anio"], how="left")
scols = [c for c in siv.columns if c.startswith("siv_")]
hay_siv = p.anio.between(2015, 2025)
p.loc[hay_siv, scols] = p.loc[hay_siv, scols].fillna(0)
p = p.merge(r("controles_mpio_anio.csv"), on=["cod_dane", "anio"], how="left")
for c in ["ucdp_eventos", "ucdp_muertes", "ucdp_eventos_civiles"]: p[c] = p[c].fillna(0)

# Tasas
t = lambda num, den: np.where(p[den] > 0, p[num] / p[den] * 1e5, np.nan)
p["tasa_vs_nna"] = t("vs_nna", "pob_0_17"); p["tasa_vs_0_13"] = t("vs_0_13", "pob_0_13")
p["tasa_vs_nna_mujer"] = t("vs_nna_mujer", "muj_0_17"); p["tasa_vs_total"] = t("vs_total", "pob_total")
p["tasa_homicidios"] = t("homicidios", "pob_total")
p["fecund_10_14"] = np.where(p.muj_10_14 > 0, p.nac_madre_10_14 / p.muj_10_14 * 1e3, np.nan)   # por 1.000 niñas 10–14 (propia, sin vacíos)
p["pct_nac_madre_10_14"] = np.where(p.nac_total > 0, p.nac_madre_10_14 / p.nac_total * 100, np.nan)
p["tasa_siv_nna"] = t("siv_nna", "pob_0_17"); p["tasa_siv_0_13"] = t("siv_0_13", "pob_0_13")
p["tasa_siv_nna_mujer"] = t("siv_nna_mujer", "muj_0_17")
p["tasa_siv_nina_10_14_gestante"] = t("siv_mujer_10_14_gestante", "muj_10_14")
# Brecha de registro: casos en salud por cada caso denunciado en Fiscalía (NNA). >1 = más casos en salud que en justicia
p["ratio_salud_justicia_nna"] = np.where(p.vs_nna > 0, p.siv_nna / p.vs_nna, np.nan)
# Impunidad: % archivado en indagación y % que avanza, por delito
for tit in ["sexual_nna", "sexual_adulto", "patrimonio_adulto", "vida_adulto", "familia_nna", "familia_adulto", "vida_nna"]:
    n = p[f"imp_{tit}_n"]
    p[f"pct_archiv_{tit}"] = np.where(n > 0, p[f"imp_{tit}_archivado_indag"] / n * 100, np.nan)
    p[f"pct_avanza_{tit}"] = np.where(n > 0, p[f"imp_{tit}_avanza"] / n * 100, np.nan)
p["periodo_principal"] = p.anio.between(2017, 2025).astype(int)
p["anio_incompleto"] = (p.anio == 2026).astype(int)

# Corte transversal: legado + controles fijos
leg = r("cnmh_legado_mpio.csv"); ctl = r("controles_mpio.csv")
pm = pob[pob.anio.between(1985, 2016)].groupby("cod_dane")[["pob_total", "pob_0_17"]].mean().add_suffix("_prom_8516")
L = pd.DataFrame({"cod_dane": mpios}).merge(pm.reset_index(), on="cod_dane", how="left").merge(leg, on="cod_dane", how="left").merge(ctl, on="cod_dane", how="left")
lc = [c for c in leg.columns if c.startswith("leg_")]; L[lc] = L[lc].fillna(0).astype(int)
L["tasa_leg_casos_vs"] = L.leg_casos_vs / L.pob_total_prom_8516 * 1e5
L["tasa_leg_vict_vs_nna"] = L.leg_vict_vs_nna / L.pob_0_17_prom_8516 * 1e5
for a in ["guerrilla", "paramilitar", "estado", "posdesmov"]:
    L[f"tasa_leg_vs_{a}"] = L[f"leg_casos_vs_{a}"] / L.pob_total_prom_8516 * 1e5
L["legado_vs_dummy"] = (L.leg_casos_vs > 0).astype(int)
pob25 = pob[pob.anio == 2025].set_index("cod_dane").pob_total
L["pob_2025"] = L.cod_dane.map(pob25); L["mpio_pequeno_menos5000"] = (L.pob_2025 < 5000).astype(int)
L.to_csv(f"{O}/legado_mpio.csv", index=False)

p = p.merge(L.drop(columns=["pob_total_prom_8516", "pob_0_17_prom_8516"]), on="cod_dane", how="left")
p.to_csv(f"{O}/panel_mpio_anio.csv", index=False); p.to_parquet(f"{O}/panel_mpio_anio.parquet", index=False)
print("panel:", p.shape, "| municipios:", p.cod_dane.nunique(), "| años:", p.anio.min(), "-", p.anio.max())
print("legado:", L.shape, "| con legado VS:", L.legado_vs_dummy.sum(), "| pequeños (<5.000 hab):", L.mpio_pequeno_menos5000.sum())
