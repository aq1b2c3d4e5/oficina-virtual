"""Genera oficina/aulas-indice.tsv con los enlaces de las aulas del bloque actual.

Toma la copia sincronizada y la hoja indicadas en oficina/config.md. Solo reconstruye
el índice si el Excel cambió. Los agentes lo consultan con Grep.
"""
import ctypes
import io
import json
import msvcrt
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "oficina" / "config.md"
INDICE = RAIZ / "oficina" / "aulas-indice.tsv"
BASE_EXCEL = "https://educcs.sharepoint.com/sites/DireccindeDesarrolloAcadmico/Documentos%20compartidos/Campus%20Virtual/Maestros%202025/Planificaci%C3%B3n%202025/"


def salir(datos, codigo=0):
    print(json.dumps(datos, ensure_ascii=False))
    sys.exit(codigo)


def leer_compartido(ruta):
    """Abre el Excel aunque esté abierto en otro programa."""
    crear = ctypes.windll.kernel32.CreateFileW
    crear.restype = ctypes.c_void_p
    manija = crear(str(ruta), 0x80000000, 7, None, 3, 0x80, None)
    if manija in (None, ctypes.c_void_p(-1).value):
        raise OSError("No se pudo abrir el Excel")
    with os.fdopen(msvcrt.open_osfhandle(manija, os.O_RDONLY), "rb") as f:
        return f.read()


def normal(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def limpio(t):
    return re.sub(r"[\t\r\n]+", " ", t or "").strip()


def carpeta_de(enlace):
    """Ruta de la carpeta dentro de la biblioteca, lista para read_resource."""
    identificador = parse_qs(urlsplit(enlace).query).get("id", [""])[0]
    ruta = unquote(identificador)
    return ruta.split("Documentos compartidos/", 1)[1] if "Documentos compartidos/" in ruta else ""


def filas_de(datos, hoja):
    z = zipfile.ZipFile(io.BytesIO(datos))
    libro = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    hojas = {h.get("name"): "xl/" + rels[h.get(f"{REL}id")].lstrip("/").replace("xl/", "") for h in libro.iter(f"{NS}sheet")}
    if hoja not in hojas:
        salir({"error": "La hoja del bloque actual no existe en el Excel.", "hojas": list(hojas)}, 1)
    comunes = ["".join(t.text or "" for t in si.iter(f"{NS}t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(f"{NS}si")]
    x = ET.fromstring(z.read(hojas[hoja]))
    relp = hojas[hoja].replace("worksheets/", "worksheets/_rels/") + ".rels"
    destinos = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read(relp))} if relp in z.namelist() else {}
    enlaces = {h.get("ref"): destinos.get(h.get(f"{REL}id"), "") for h in x.iter(f"{NS}hyperlink") if h.get(f"{REL}id")}
    celdas = {}
    for c in x.iter(f"{NS}c"):
        v = c.find(f"{NS}v")
        if v is not None:
            celdas[c.get("r")] = comunes[int(v.text)] if c.get("t") == "s" else (v.text or "")
    numeros = sorted({int(re.search(r"\d+", r)[0]) for r in celdas})
    resultado = []
    for n in numeros:
        aula = limpio(celdas.get(f"D{n}"))
        if n < 3 or not aula:
            continue
        sharepoint = urljoin(BASE_EXCEL, enlaces.get(f"A{n}", "")) if enlaces.get(f"A{n}") else ""
        resultado.append([limpio(celdas.get(f"A{n}")), aula, enlaces.get(f"D{n}", ""), enlaces.get(f"C{n}", ""), carpeta_de(sharepoint), sharepoint,
                          limpio(celdas.get(f"E{n}")), limpio(celdas.get(f"B{n}")), str(n), normal(aula)])
    return resultado


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    texto = CONFIG.read_text(encoding="utf-8-sig")
    origen = re.search(r"Copia sincronizada:\s*(.+?\.xlsx)", texto)
    hoja = re.search(r"Hoja del bloque actual:\s*`?([^`\n]+?)`?\s*$", texto, re.M)
    if not origen or not hoja or not Path(origen[1]).exists():
        salir({"error": "Falta la copia sincronizada o la hoja del bloque actual en oficina/config.md."}, 1)
    ruta = Path(origen[1])
    instante = ruta.stat().st_mtime
    marca = f"# fuente {datetime.fromtimestamp(instante):%Y-%m-%d %H:%M} | hoja {hoja[1]}"
    if "--forzar" not in sys.argv and INDICE.exists() and INDICE.read_text(encoding="utf-8").startswith(marca):
        salir({"cambios": False})
    filas = filas_de(leer_compartido(ruta), hoja[1])
    lineas = [marca, "codigo\taula\tenlace_aula\tenlace_maestro\tcarpeta_sharepoint\tenlace_sharepoint\testado\toperador\tfila_excel\tbusqueda"]
    lineas += ["\t".join(f) for f in filas]
    temporal = INDICE.with_suffix(".tmp")
    temporal.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    os.replace(temporal, INDICE)
    salir({"cambios": True, "aulas": len(filas), "con_enlace": sum(1 for f in filas if f[2]), "con_maestro": sum(1 for f in filas if f[3]), "con_sharepoint": sum(1 for f in filas if f[5])})


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as error:
        salir({"error": f"No se pudo generar el índice: {type(error).__name__}"}, 1)
