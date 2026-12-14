"""SIVIGILA evento 875 (violencia de género e intrafamiliar), microdatos públicos 2015–2025.
Los microdatos públicos NO incluyen el tipo de violencia: se agregan casos por municipio de OCURRENCIA y año.
Se excluyen casos con AJUSTE = 6 (descartado) o D (error de digitación).
Uso: python3 08_sivigila.py 2023   (un año por llamada; guarda _siv_<año>.csv)
Variables: siv_total, siv_nna (<18 años), siv_0_13, siv_nna_mujer, siv_nna_gestante, siv_nna_migrante,
           siv_mujer_10_14_gestante (niñas 10–14 víctimas y embarazadas)."""
import os, sys, csv, collections
from openpyxl import load_workbook
B = os.path.expanduser("~/mnt/feminista"); D = f"{B}/Data/sivigila"; O = f"{B}/ouputs/01_datos_procesados"
cl = lambda v: str(v).replace('="', "").replace('"', "").strip() if v is not None else ""
for y in sys.argv[1:]:
    wb = load_workbook(f"{D}/Datos_{y}_875.xlsx", read_only=True); ws = wb[wb.sheetnames[0]]
    it = ws.iter_rows(values_only=True); h = {str(c): i for i, c in enumerate(next(it))}
    g = collections.defaultdict(lambda: collections.Counter()); n = excl = 0
    for r in it:
        n += 1
        if cl(r[h["AJUSTE"]]).upper() in ("6", "D"): excl += 1; continue
        cod = cl(r[h["COD_DPTO_O"]]).zfill(2) + cl(r[h["COD_MUN_O"]]).zfill(3)
        try: e = float(cl(r[h["EDAD"]]))
        except ValueError: e = None
        um = cl(r[h["UNI_MED"]])
        anios = e if um == "1" else (0 if e is not None and um in ("2", "3", "4", "5") else None)
        sexo = cl(r[h["SEXO"]]).upper()
        gest = cl(r[h["GP_GESTAN"]]) == "1"; migr = cl(r[h["GP_MIGRANT"]]) == "1"
        c = g[cod]; c["siv_total"] += 1
        if anios is not None and anios < 18:
            c["siv_nna"] += 1
            if anios <= 13: c["siv_0_13"] += 1
            if sexo == "F": c["siv_nna_mujer"] += 1
            if gest: c["siv_nna_gestante"] += 1
            if migr: c["siv_nna_migrante"] += 1
            if sexo == "F" and 10 <= anios <= 14 and gest: c["siv_mujer_10_14_gestante"] += 1
    keys = ["siv_total", "siv_nna", "siv_0_13", "siv_nna_mujer", "siv_nna_gestante", "siv_nna_migrante", "siv_mujer_10_14_gestante"]
    with open(f"{O}/_siv_{y}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["cod_dane", "anio"] + keys)
        for cod, c in sorted(g.items()): w.writerow([cod, y] + [c[k] for k in keys])
    tot = collections.Counter(); [tot.update(c) for c in g.values()]
    print(y, "| registros:", n, "| excluidos ajuste 6/D:", excl, "| NNA:", tot["siv_nna"], "| NNA gestantes:", tot["siv_nna_gestante"], "| niñas 10–14 gestantes:", tot["siv_mujer_10_14_gestante"])
