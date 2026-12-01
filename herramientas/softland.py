"""Ayudas para cargar alumnos en Softland.

  python -I herramientas/softland.py curso "NOMBRE Sec: 452 (CODIGO B4 09 2-2026)"
  python -I herramientas/softland.py csv LISTA.xlsx SALIDA.csv
  python -I herramientas/softland.py comparar SUBIDO.csv LISTA_DEL_CURSO FALTANTES.csv

Los resultados informan cantidades y filas, sin datos personales.
"""
import csv
import io
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
CORREO = re.compile(r"[^\s@,;<>\"']+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
INTERNO = "@softlandtraining.cl"
CABECERA = ["nombre", "apellido", "correo", "telefono"]


def indice_columna(ref):
    n = 0
    for letra in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(letra) - 64
    return n - 1


def leer_xlsx(ruta):
    z = zipfile.ZipFile(ruta)
    comunes = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(f"{NS}si"):
            comunes.append("".join(t.text or "" for t in si.iter(f"{NS}t")))
    hoja = sorted(n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))[0]
    filas = []
    for row in ET.fromstring(z.read(hoja)).iter(f"{NS}row"):
        fila = []
        for c in row.findall(f"{NS}c"):
            pos = indice_columna(c.get("r")) if c.get("r") else len(fila)
            fila.extend([""] * (pos + 1 - len(fila)))
            v = c.find(f"{NS}v")
            if c.get("t") == "s" and v is not None:
                fila[pos] = comunes[int(v.text)]
            elif c.get("t") == "inlineStr":
                fila[pos] = "".join(t.text or "" for t in c.iter(f"{NS}t"))
            elif v is not None:
                fila[pos] = v.text or ""
        filas.append(fila)
    return filas


def leer_csv(ruta):
    datos = Path(ruta).read_bytes()
    try:
        texto = datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = datos.decode("cp1252")
    primera = texto.splitlines()[0] if texto else ""
    separador = max(",;\t", key=primera.count)
    return list(csv.reader(io.StringIO(texto, newline=""), delimiter=separador))


def leer_tabla(ruta):
    return leer_xlsx(ruta) if str(ruta).lower().endswith((".xlsx", ".xlsm")) else leer_csv(ruta)


def normal(texto):
    t = unicodedata.normalize("NFD", (texto or "").strip().lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def columnas(fila):
    nombres = [normal(c) for c in fila]
    correo = [i for i, c in enumerate(nombres) if "correo" in c or "mail" in c]
    nombre = [i for i, c in enumerate(nombres) if c in ("nombre", "nombres", "primer nombre", "segundo nombre")]
    apellido = [i for i, c in enumerate(nombres) if c.startswith("apellido")]
    return correo, nombre, apellido, any("nombre completo" in c or "datos del alumno" in c for c in nombres)


def salir(datos, codigo=0):
    print(json.dumps(datos, ensure_ascii=False))
    sys.exit(codigo)


def cmd_curso(aula):
    m = re.fullmatch(r"\s*(.+?)\s*\(([^()]+)\)\s*", aula)
    if not m:
        salir({"error": "El nombre del aula no termina con un código entre paréntesis."}, 1)
    salir({"nombre": m[1], "codigo": m[2].strip(), "codigo_sin_espacios": re.sub(r"\s+", "", m[2])})


def escribir(ruta, filas):
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.writer(f, lineterminator="\r\n")
        escritor.writerow(CABECERA)
        escritor.writerows(filas)


def cmd_csv(origen, salida):
    tabla = leer_tabla(origen)
    for n, fila in enumerate(tabla[:8]):
        correo, nombre, apellido, completo = columnas(fila)
        if correo and nombre and apellido:
            break
        if correo and completo:
            salir({"error": "La lista trae el nombre completo en una sola columna; no se puede separar nombre y apellido con seguridad."}, 1)
    else:
        salir({"error": "No se encontraron las columnas de nombre, apellido y correo."}, 1)
    filas, vistos, incompletas, invalidas, duplicadas = [], set(), [], [], []
    tomar = lambda f, cols: " ".join((f[i].strip() for i in cols if i < len(f) and f[i].strip()))
    for numero, fila in enumerate(tabla[n + 1:], n + 2):
        if not any(c.strip() for c in fila):
            continue
        a, b, c = tomar(fila, nombre), tomar(fila, apellido), tomar(fila, correo)
        if not (a and b and c):
            incompletas.append(numero)
        elif not CORREO.fullmatch(c):
            invalidas.append(numero)
        elif c.lower() in vistos:
            duplicadas.append(numero)
        else:
            vistos.add(c.lower())
            filas.append([a, b, c, "null"])
    escribir(salida, filas)
    salir({"listos": len(filas), "filas_incompletas": incompletas, "filas_correo_invalido": invalidas, "filas_duplicadas": duplicadas, "salida": str(salida)})


def cmd_comparar(subido, lista, salida):
    filas = leer_csv(subido)
    if [normal(c) for c in filas[0]][:4] != CABECERA:
        salir({"error": "El CSV subido no tiene la cabecera nombre,apellido,correo,telefono."}, 1)
    en_curso = set()
    for fila in leer_tabla(lista):
        for celda in fila:
            en_curso.update(c.lower() for c in CORREO.findall(celda) if not c.lower().endswith(INTERNO))
    esperados = [f for f in filas[1:] if len(f) >= 3 and f[2].strip()]
    correos = {f[2].strip().lower() for f in esperados}
    faltan = [f for f in esperados if f[2].strip().lower() not in en_curso]
    escribir(salida, faltan)
    salir({"esperados": len(esperados), "encontrados_en_curso": len(correos & en_curso), "faltan": len(faltan), "en_curso_fuera_del_csv": len(en_curso - correos), "salida": str(salida)})


def main():
    args = sys.argv[1:]
    sys.stdout.reconfigure(encoding="utf-8")
    comandos = {"curso": (cmd_curso, 1), "csv": (cmd_csv, 2), "comparar": (cmd_comparar, 3)}
    if not args or args[0] not in comandos or len(args) - 1 != comandos[args[0]][1]:
        salir({"error": "Uso: curso AULA | csv LISTA SALIDA | comparar SUBIDO LISTA_CURSO FALTANTES"}, 2)
    try:
        comandos[args[0]][0](*args[1:])
    except (OSError, IndexError, zipfile.BadZipFile, ET.ParseError) as error:
        salir({"error": f"No se pudo leer el archivo: {type(error).__name__}"}, 1)


if __name__ == "__main__":
    main()
