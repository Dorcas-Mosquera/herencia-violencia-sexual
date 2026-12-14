"""Legado de violencia sexual armada (CNMH-OMC, corte 30-09-2026), corte transversal por municipio, 1985–2016.
Salida: 01_datos_procesados/cnmh_legado_mpio.csv
 - leg_casos_vs: casos 1985–2016; por presunto responsable (guerrilla, paramilitar, estado, posdesmov, otro/desconocido)
 - leg_vict_vs, leg_vict_vs_nna (0–17), leg_vict_vs_mujer
 - leg_reclut_nna: víctimas de reclutamiento de NNA 1985–2016
 - leg_casos_vs_post: casos 2017–2025 (violencia sexual armada reciente, control)"""
import os, pandas as pd
B = os.path.expanduser("~/mnt/feminista"); C = f"{B}/Data/cnmh"; O = f"{B}/ouputs/01_datos_procesados"
cod = lambda s: s.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(5)
c = pd.read_excel(f"{C}/CasosVS_202609.xlsx"); v = pd.read_excel(f"{C}/VictimasVS_202609.xlsx"); r = pd.read_excel(f"{C}/VictimasRU_202609.xlsx")
for x in (c, v, r): x["cod_dane"] = cod(x["Código DANE de Municipio"])
resp = c["Presunto Responsable"].fillna("")
c["r"] = "otro_desconocido"
c.loc[resp.str.contains("GUERRILLA"), "r"] = "guerrilla"
c.loc[resp.str.contains("PARAMILITAR"), "r"] = "paramilitar"
c.loc[resp.str.startswith("AGENTE DEL ESTADO") & ~resp.str.contains("PARAMILITAR"), "r"] = "estado"
c.loc[resp.str.contains("POSDESMOVILIZ"), "r"] = "posdesmov"
L = c[c["Año"].between(1985, 2016)]
out = L.groupby("cod_dane").size().rename("leg_casos_vs").to_frame()
out = out.join(L.pivot_table(index="cod_dane", columns="r", values="ID Caso", aggfunc="count").add_prefix("leg_casos_vs_").fillna(0))
vl = v[v["Año"].between(1985, 2016)].copy()
vl["nna"] = vl["Edad"].astype(str).str.contains("INFANCIA|ADOLESCENCIA")
out = out.join(vl.groupby("cod_dane").agg(leg_vict_vs=("ID Persona", "size"), leg_vict_vs_nna=("nna", "sum"),
                                          leg_vict_vs_mujer=("Sexo", lambda s: (s == "MUJER").sum())), how="outer")
out = out.join(r[r["Año"].between(1985, 2016)].groupby("cod_dane").size().rename("leg_reclut_nna"), how="outer")
out = out.join(c[c["Año"].between(2017, 2025)].groupby("cod_dane").size().rename("leg_casos_vs_post"), how="outer")
out = out.fillna(0).astype(int).reset_index()
out = out[out.cod_dane.str.fullmatch(r"\d{5}") & ~out.cod_dane.str.endswith("000")]
out.to_csv(f"{O}/cnmh_legado_mpio.csv", index=False)
print(out.shape); print(out.drop(columns="cod_dane").sum())
print("municipios con al menos un caso VS 1985–2016:", (out.leg_casos_vs > 0).sum())
