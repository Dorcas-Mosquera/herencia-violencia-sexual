"""Controles y resultados complementarios por municipio.
Salidas (01_datos_procesados):
 - terridata_mpio_anio.csv : fecundidad 10–14 (x1.000), % nacidos de madres <14, tasas Medicina Legal (2018–2021)
 - controles_mpio.csv      : corte transversal (IPM 2018, IPM rural, IPM jefatura femenina, ruralidad, área, altura,
                              distancia a capital, PDET, ZOMAC, intensidad del conflicto CEDE 1985–2016)
 - controles_mpio_anio.csv : panel CEDE (homicidios, desplazamiento, coca, gasto per cápita, desempeño fiscal, MDM)
                              + eventos UCDP (conteo y muertes) asignados por coordenadas al polígono MGN"""
import os, pandas as pd, numpy as np, geopandas as gpd
B = os.path.expanduser("~/mnt/feminista"); D = f"{B}/Data"; O = f"{B}/ouputs/01_datos_procesados"
cod = lambda s: s.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(5)

# --- TerriData
t = pd.read_csv(f"{O}/_terridata_filtrado.txt", sep="|", dtype=str)
t = t[t["Código Entidad"].str.fullmatch(r"\d{5}")]
t["v"] = pd.to_numeric(t["Dato Numérico"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce")
ren = {"Tasa de fecundidad específica en mujeres de 10 a 14 años": "td_fecund_10_14",
       "Porcentaje de nacidos vivos hijos de mujeres menores de 14 años": "td_pct_nac_madre_menor14",
       "Tasa de exámenes médico legales por presunto delito sexual contra adolescentes": "td_ml_sexual_adolesc",
       "Tasa de exámenes médico legales por presunto delito sexual contra niños y niñas de 0 a 5 años": "td_ml_sexual_0_5",
       "Tasa de exámenes médico legales por presunto delito sexual contra niños y nñas de 6 a 11 años": "td_ml_sexual_6_11",
       "Tasa de violencia intrafamiliar en niños y niñas de 0 a 5 años": "td_vif_0_5",
       "Tasa de violencia intrafamiliar en niños y niñas de 6 a 11 años": "td_vif_6_11"}
tp = t[t.Indicador.isin(ren)].assign(var=lambda x: x.Indicador.map(ren), anio=lambda x: x["Año"].astype(int))
tp = tp.pivot_table(index=["Código Entidad", "anio"], columns="var", values="v", aggfunc="first").reset_index().rename(columns={"Código Entidad": "cod_dane"})
tp.to_csv(f"{O}/terridata_mpio_anio.csv", index=False); print("terridata", tp.shape)
ipm = {"indice de pobreza multidimensional - IPM (Censo)": "ipm_2018", "IPM - Centros poblados y rural disperso (Censo)": "ipm_rural_2018",
       "IPM - Jefatura del hogar femenina (Censo)": "ipm_jef_fem_2018"}
ti = t[t.Indicador.isin(ipm) & t["Año"].eq("2018")].assign(var=lambda x: x.Indicador.map(ipm))
ti = ti.pivot_table(index="Código Entidad", columns="var", values="v", aggfunc="first")
ti.index.name = "cod_dane"

# --- CEDE
cg = pd.read_stata(f"{D}/Microdatos/PANEL_CARACTERISTICAS_GENERALES(2024).dta", columns=["codmpio","ano","indrural","areaoficialkm2","altura","discapital","gpc"])
cg["cod_dane"] = cod(cg.codmpio)
cs = cg.sort_values("ano").groupby("cod_dane").agg(indrural=("indrural", lambda s: s.dropna().iloc[-1] if s.notna().any() else np.nan),
      areaoficialkm2=("areaoficialkm2","last"), altura=("altura","last"), discapital=("discapital","last"))
cvars = ["homi_FARC","homi_ELN","homi_AUC","homip_FARC","homip_ELN","homip_AUC","tpobc_FARC","tpobc_ELN","tpobc_AUC",
         "desplazados_expulsion","homicidios","coca"]
cv = pd.read_stata(f"{D}/Microdatos/PANEL_CONFLICTO_Y_VIOLENCIA(2024).dta", columns=["codmpio","ano"] + cvars)
cv["cod_dane"] = cod(cv.codmpio); cv["ano"] = cv.ano.astype(int)
L = cv[cv.ano.between(1985, 2016)].groupby("cod_dane")
leg = pd.DataFrame({
  "cede_acc_farc_8516": L[["homi_FARC","homip_FARC","tpobc_FARC"]].sum().sum(axis=1),
  "cede_acc_eln_8516": L[["homi_ELN","homip_ELN","tpobc_ELN"]].sum().sum(axis=1),
  "cede_acc_auc_8516": L[["homi_AUC","homip_AUC","tpobc_AUC"]].sum().sum(axis=1),
  "cede_desplaz_expul_8516": L.desplazados_expulsion.sum(),
  "cede_anios_coca_8516": L.coca.sum()})
bg = pd.read_stata(f"{D}/Microdatos/PANEL_BUEN_GOBIERNO(2024).dta", columns=["codmpio","ano","DF_desemp_fisc","MDM_g_puntaje"])
bg["cod_dane"] = cod(bg.codmpio); bg["ano"] = bg.ano.astype(int)
pa = cv[["cod_dane","ano","homicidios","desplazados_expulsion","coca"]].merge(cg[["cod_dane","ano","gpc"]].assign(ano=lambda x: x.ano.astype(int)), on=["cod_dane","ano"], how="outer")
pa = pa.merge(bg[["cod_dane","ano","DF_desemp_fisc","MDM_g_puntaje"]], on=["cod_dane","ano"], how="outer").rename(columns={"ano": "anio"})
pa = pa[pa.anio.between(2005, 2025)]

# --- UCDP: puntos -> polígonos MGN
m = gpd.read_file(f"{D}/shapefiles_dane/MGN_ADM_MPIO_GRAFICO.shp")[["mpio_cdpmp","geometry"]].to_crs(4326)
u = pd.read_csv(f"{D}/ucdp/GEDEvent_v26_1.csv", usecols=["country","year","latitude","longitude","best","where_prec","type_of_violence"], low_memory=False)
u = u[(u.country == "Colombia") & u.year.between(2005, 2025) & (u.where_prec <= 3)]
pts = gpd.GeoDataFrame(u, geometry=gpd.points_from_xy(u.longitude, u.latitude), crs=4326)
j = gpd.sjoin(pts, m, how="inner", predicate="within")
uc = j.groupby(["mpio_cdpmp","year"]).agg(ucdp_eventos=("best","size"), ucdp_muertes=("best","sum"),
        ucdp_eventos_civiles=("type_of_violence", lambda s: (s == 3).sum())).reset_index().rename(columns={"mpio_cdpmp":"cod_dane","year":"anio"})
print("UCDP Colombia 2005–2025 precisión municipal:", len(u), "| asignados:", len(j))
pa = pa.merge(uc, on=["cod_dane","anio"], how="outer")
for c in ["ucdp_eventos","ucdp_muertes","ucdp_eventos_civiles"]: pa[c] = pa[c].fillna(0)
pa.to_csv(f"{O}/controles_mpio_anio.csv", index=False); print("panel controles", pa.shape)

# --- Corte transversal
pdet = set(cod(pd.read_csv(f"{D}/listas/pdet_codigos_terridata.csv", dtype=str).codmpio))
zomac = set(cod(pd.read_csv(f"{D}/listas/zomac_decreto_1650_2017_anexo2.csv", dtype=str).codmpio))
x = cs.join(ti, how="outer").join(leg, how="outer").reset_index()
x["pdet"] = x.cod_dane.isin(pdet).astype(int); x["zomac"] = x.cod_dane.isin(zomac).astype(int)
x = x[x.cod_dane.str.fullmatch(r"\d{5}") & ~x.cod_dane.str.endswith("000")]
x.to_csv(f"{O}/controles_mpio.csv", index=False)
print("corte transversal", x.shape, "| PDET:", x.pdet.sum(), "| ZOMAC:", x.zomac.sum())
