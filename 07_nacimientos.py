"""Nacimientos DANE (EEVV) por municipio de residencia de la madre y año, 2008–2025.
Fuente: Cuadro 7 (nacimientos por grupo de edad de la madre). 2008–2018: una hoja por departamento;
2019–2025: hoja 'Cuadro7' del archivo unificado (2019–2023 protegidos con la clave estándar de Excel de solo lectura).
Salida: 01_datos_procesados/nacimientos_mpio_anio.csv con nac_total y nac_madre_10_14."""
import os, re, io, glob, msoffcrypto, pandas as pd
B = os.path.expanduser("~/mnt/feminista"); D = f"{B}/Data/dane_nacimientos"; O = f"{B}/ouputs/01_datos_procesados"
def abrir(f):
    raw = open(f, "rb").read(); o = msoffcrypto.OfficeFile(io.BytesIO(raw))
    try:
        if o.is_encrypted():
            o.load_key(password="VelvetSweatshop"); buf = io.BytesIO(); o.decrypt(buf); return pd.ExcelFile(io.BytesIO(buf.getvalue()))
    except Exception: pass
    return pd.ExcelFile(io.BytesIO(raw))
rows = []
for f in sorted(glob.glob(f"{D}/nacimientos_dane_*")):
    y = int(re.search(r"_(\d{4})\.", f).group(1)); x = abrir(f)
    sheets = ["Cuadro7"] if "Cuadro7" in x.sheet_names else [s for s in x.sheet_names if s.lower() not in ("indice", "índice", "listas")]
    n0 = len(rows)
    for s in sheets:
        d = pd.read_excel(x, sheet_name=s, header=None, dtype=object)
        c1014 = ctot = None
        for i in range(min(len(d), 40)):
            vals = [str(v) for v in d.iloc[i].tolist()]
            for j, v in enumerate(vals):
                if re.search(r"10\s*-\s*14", v): c1014 = j
            if c1014 is not None:
                break
        if c1014 is None: continue
        for i in range(len(d)):
            r = d.iloc[i].tolist()
            cod = None; ccod = None
            for j in range(min(4, len(r))):
                if not isinstance(r[j], str): continue          # los números no son códigos
                m = re.match(r"^\s*(\d{5})\b", r[j])
                if m: cod, ccod = m.group(1), j; break
            # Bogotá (hoja '11', 2008–2018): solo trae fila 'Total' -> código 11001
            if cod is None and s == "11" and str(r[0]).strip().lower() == "total":
                cod, ccod = "11001", 0
            if cod is None: continue
            if cod.endswith("000"): continue   # totales nacional/departamental
            # total = primera celda numérica después de la del código/nombre
            nums = [(j, r[j]) for j in range(ccod + 1, len(r)) if isinstance(r[j], (int, float)) and not pd.isna(r[j])]
            tot = nums[0][1] if nums else None
            v1014 = r[c1014] if c1014 < len(r) else None
            v1014 = 0 if (v1014 is None or (isinstance(v1014, float) and pd.isna(v1014)) or str(v1014).strip() in ("", "-")) else v1014
            rows.append({"cod_dane": cod, "anio": y, "nac_total": tot, "nac_madre_10_14": float(v1014)})
    print(y, "| hojas:", len(sheets), "| municipios:", len(rows) - n0)
n = pd.DataFrame(rows).drop_duplicates(["cod_dane", "anio"])
n["sin_info_mpio"] = n.cod_dane.str.endswith("999").astype(int)   # residencia sin municipio
n.to_csv(f"{O}/nacimientos_mpio_anio.csv", index=False)
print(n.groupby("anio")[["nac_total", "nac_madre_10_14"]].sum().astype(int))
