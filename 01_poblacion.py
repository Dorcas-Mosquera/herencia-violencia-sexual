"""Población municipal DANE (base CNPV 2018), 1985–2042, desde edades simples.
Salida: 01_datos_procesados/poblacion_mpio_anio.csv
Variables: pob_total, pob_mujeres, pob_0_17, pob_0_13, muj_0_17, muj_10_14 (área = Total)."""
import re, csv, os
from openpyxl import load_workbook
BASE = os.path.expanduser("~/mnt/feminista")
D = f"{BASE}/Data/dane_poblacion"
FILES = [("DCD-area-sexo-edad-proypoblacion-Mun-1985-1994.xlsx", None),
         ("DCD-area-sexo-edad-proypoblacion-Mun-1995-2004.xlsx", None),
         ("DCD-area-sexo-edad-proypoblacion-Mun-2005-2017_VP.xlsx", None),
         ("PPED-AreaSexoEdadMun-2018-2042_VP.xlsx", "PobMunicipalxÁreaSexoEdad")]
import sys
sel = sys.argv[1:]
out = {}
for fname, sheet in FILES:
    if sel and not any(k in fname for k in sel): continue
    wb = load_workbook(f"{D}/{fname}", read_only=True)
    ws = wb[sheet] if sheet else wb[wb.sheetnames[0]]
    hdr = None; idx = {}
    for row in ws.iter_rows(values_only=True):
        if hdr is None:
            cells = [str(c).strip() if c is not None else "" for c in row]
            if "MPIO" in [c.upper() for c in cells] or "DPMP" in [c.upper() for c in cells]:
                hdr = cells
                up = [c.upper() for c in cells]
                def find(*names):
                    for n in names:
                        for i, c in enumerate(up):
                            if c == n: return i
                    return None
                idx["cod"] = find("MPIO") if any(re.fullmatch(r"\d{4,5}", str(x)) for x in []) else None
                idx["mpio"] = find("MPIO"); idx["dpmp"] = find("DPMP")
                idx["anio"] = find("AÑO", "ANO", "AÑO ")
                idx["area"] = [i for i, c in enumerate(up) if "ÁREA" in c or "AREA" in c][0]
                ages = {}
                for i, c in enumerate(cells):
                    m = re.match(r"(?i)(hombres?|mujer(es)?)[ _]*(\d+)", c)
                    if m: ages[i] = ("M" if m.group(1).lower().startswith("muj") else "H", int(m.group(3)))
                idx["ages"] = ages
                print(fname, "| header ok | edades:", len(ages), "| ejemplo:", cells[:7])
            continue
        if not idx["ages"]:   # encabezado en dos filas (archivo 2018–2042): edades en la fila siguiente
            for i, c in enumerate(row):
                m = re.match(r"(?i)(hombres?|mujer(es)?)[ _]*(\d+)", str(c or ""))
                if m: idx["ages"][i] = ("M" if m.group(1).lower().startswith("muj") else "H", int(m.group(3)))
            print("  edades leídas de la segunda fila:", len(idx["ages"]))
            continue
        if row is None or row[idx["anio"]] is None: continue
        if "TOTAL" not in str(row[idx["area"]]).upper(): continue
        # código DANE: la columna de 5 dígitos (MPIO o DPMP según archivo)
        cod = None
        for j in (idx["mpio"], idx["dpmp"]):
            if j is not None and re.fullmatch(r"\d{4,5}", str(row[j]).strip()):
                cod = str(row[j]).strip().zfill(5); break
        if cod is None: continue
        anio = int(row[idx["anio"]])
        v = {"pob_total": 0, "pob_mujeres": 0, "pob_0_17": 0, "pob_0_13": 0, "muj_0_17": 0, "muj_10_14": 0}
        for i, (s, a) in idx["ages"].items():
            x = row[i] or 0
            v["pob_total"] += x
            if s == "M": v["pob_mujeres"] += x
            if a <= 17: v["pob_0_17"] += x
            if a <= 13: v["pob_0_13"] += x
            if s == "M" and a <= 17: v["muj_0_17"] += x
            if s == "M" and 10 <= a <= 14: v["muj_10_14"] += x
        out[(cod, anio)] = v
    wb.close()
    print(fname, "listo | acumulado:", len(out))
os.makedirs(f"{BASE}/ouputs/01_datos_procesados", exist_ok=True)
tag = "_".join(sel) if sel else "todo"
with open(f"{BASE}/ouputs/01_datos_procesados/_pob_{tag}.csv", "w", newline="") as f:
    w = csv.writer(f); keys = ["pob_total","pob_mujeres","pob_0_17","pob_0_13","muj_0_17","muj_10_14"]
    w.writerow(["cod_dane","anio"] + keys)
    for (c, a), v in sorted(out.items()): w.writerow([c, a] + [round(v[k]) for k in keys])
print("FIN", len(out), "filas")
