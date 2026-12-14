"""Agregación Fiscalía V3 por municipio (cod_dane_hecho) y año del hecho, 2010–2025.
Salidas en 01_datos_procesados:
 - fiscalia_vs_mpio_anio.csv : víctimas de delitos sexuales (total, NNA, 0–13, mujeres NNA, venezolanas NNA,
   agravante 211 N.8 control social, agravante embarazo) y desenlaces procesales para NNA.
 - fiscalia_impunidad_mpio_anio.csv : por título de delito y población (NNA / adultos), conteos de casos
   archivados en indagación y casos que llegaron a juicio o ejecución de penas.
Definiciones:
 archivado_indag = estado 'Inactivo' y etapa 'Indagación' (cerrado sin pasar de la etapa inicial)
 avanza          = etapa 'Juicio' o 'Ejecución De Penas'"""
import os, pandas as pd
B = os.path.expanduser("~/mnt/feminista"); F = f"{B}/Data/fiscalia"; O = f"{B}/ouputs/01_datos_procesados"
d = pd.read_csv(f"{F}/fiscalia_v3_victimas_delitos_sexuales.csv", dtype=str)
d = d[d.a_o_hecho.str.fullmatch(r"\d{4}") & d.cod_dane_hecho.str.fullmatch(r"\d{4,5}")].copy()
d["anio"] = d.a_o_hecho.astype(int); d = d[d.anio.between(2010, 2025)]
d["cod_dane"] = d.cod_dane_hecho.str.zfill(5)
d["nna"] = d.victima_nna.eq("Si"); d["m0_13"] = d.grupo_etario.str.startswith("Niño")
d["mujer"] = d.sexo.eq("Mujer"); d["ven"] = d.pais_nacimiento.eq("Venezuela")
d["ctrl_social"] = d.delito.str.contains("Control Social", case=False, na=False)
d["embarazo"] = d.delito.str.contains("Embarazo", case=False, na=False)
d["archivado_indag"] = d.estado.eq("Inactivo") & d.etapa.eq("Indagación")
d["avanza"] = d.etapa.isin(["Juicio", "Ejecución De Penas"])
g = d.groupby(["cod_dane", "anio"])
vs = pd.DataFrame({
  "vs_total": g.size(),
  "vs_nna": g.nna.sum(), "vs_0_13": g.m0_13.sum(),
  "vs_nna_mujer": g.apply(lambda x: (x.nna & x.mujer).sum()),
  "vs_nna_venezolana": g.apply(lambda x: (x.nna & x.ven).sum()),
  "vs_ctrl_social": g.ctrl_social.sum(), "vs_embarazo": g.embarazo.sum(),
  "vs_nna_archivado_indag": g.apply(lambda x: (x.nna & x.archivado_indag).sum()),
  "vs_nna_avanza": g.apply(lambda x: (x.nna & x.avanza).sum()),
}).reset_index()
vs.to_csv(f"{O}/fiscalia_vs_mpio_anio.csv", index=False)
print("vs:", vs.shape, "| total víctimas 2010–2025:", vs.vs_total.sum(), "| NNA:", vs.vs_nna.sum(), "| ctrl social:", vs.vs_ctrl_social.sum())

a = pd.read_csv(f"{F}/fiscalia_v3_agregado_impunidad_4titulos.csv", dtype={"cod_dane_hecho": str, "a_o_hecho": str})
a = a[a.a_o_hecho.str.fullmatch(r"\d{4}") & a.cod_dane_hecho.str.fullmatch(r"\d{4,5}")].copy()
a["anio"] = a.a_o_hecho.astype(int); a = a[a.anio.between(2010, 2025)]
a["cod_dane"] = a.cod_dane_hecho.str.zfill(5)
a["titulo"] = a.titulo_delito.map({"Delitos Contra La Libertad, Integridad Y Formacion Sexuales": "sexual",
   "Delitos Contra La Vida Y La Integridad Personal": "vida", "Delitos Contra La Familia": "familia",
   "Delitos Contra El Patrimonio Economico": "patrimonio"})
a["poblacion"] = a.victima_nna.map({"Si": "nna", "No": "adulto"}).fillna("sin_info")
a["archivado_indag"] = a.n.where(a.estado.eq("Inactivo") & a.etapa.eq("Indagación"), 0)
a["avanza"] = a.n.where(a.etapa.isin(["Juicio", "Ejecución De Penas"]), 0)
imp = a.groupby(["cod_dane", "anio", "titulo", "poblacion"])[["n", "archivado_indag", "avanza"]].sum().reset_index()
imp.to_csv(f"{O}/fiscalia_impunidad_mpio_anio.csv", index=False)
tot = imp.groupby(["titulo","poblacion"])[["n","archivado_indag","avanza"]].sum()
tot["pct_archivado"] = (tot.archivado_indag/tot.n*100).round(1); tot["pct_avanza"] = (tot.avanza/tot.n*100).round(1)
print(tot)
