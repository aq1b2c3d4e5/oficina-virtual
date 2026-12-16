"""Moodle por API (web services) para los agentes de la oficina.

Lectura (todos):
  curso ID                         datos del curso
  buscar TEXTO                     cursos que coinciden
  contenido ID                     secciones y actividades
  verificar ID "NOMBRE"            actividades cuyo nombre contiene NOMBRE (visibilidad y enlace)
Alumnos:
  usuario RUT|CORREO               datos de la cuenta
  matriculados CURSO               cantidad por rol
  cargar ARCHIVO CURSO [--rol estudiante|profesor|ayudante] [--clave rut4|generar] [--confirmar]
  crear RUT "NOMBRES" "APELLIDOS" CORREO [--clave rut4|generar] [--confirmar]
  matricular RUT CURSO [--rol ...] [--confirmar]
  reactivar RUT [--confirmar]
  restablecer RUT [--confirmar]    clave = 4 primeros dígitos del RUT y obliga a cambiarla
Clonación:
  clonar ORIGEN --nombre "NOMBRE" --corto "CORTO" [--categoria ID] [--confirmar]
  importar ORIGEN DESTINO [--visibles] [--confirmar]
  comparar ORIGEN DESTINO

Sin --confirmar, los comandos que cambian algo solo muestran la vista previa.
Nunca borra: solo se pueden usar las funciones de la lista PERMITIDAS.
El token se lee de la variable de entorno de usuario MOODLE_TOKEN.
"""
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from softland import leer_tabla, normal  # noqa: E402  (mismo lector de Excel/CSV)

CONFIG = AQUI.parent / "oficina" / "config.md"
PERMITIDAS = {
    "core_webservice_get_site_info",
    "core_course_get_courses_by_field",
    "core_course_search_courses",
    "core_course_get_contents",
    "core_user_get_users_by_field",
    "core_enrol_get_enrolled_users",
    "core_user_create_users",
    "core_user_update_users",
    "enrol_manual_enrol_users",
    "core_course_duplicate_course",
    "core_course_import_course",
    "core_course_edit_module",  # solo con action=hide (ver ocultar)
}
ROLES = {"estudiante": (5, "student"), "profesor": (3, "editingteacher"), "ayudante": (4, "teacher")}
CORREO = re.compile(r"[^\s@,;<>\"']+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
LENTAS = {"core_course_duplicate_course", "core_course_import_course"}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def salir(mensaje):
    print(f"ERROR: {mensaje}")
    sys.exit(1)


def leer_token():
    token = os.environ.get("MOODLE_TOKEN", "").strip()
    if not token and sys.platform == "win32":
        import winreg  # Una terminal abierta antes de crear la variable no la hereda.
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                token = str(winreg.QueryValueEx(k, "MOODLE_TOKEN")[0]).strip()
        except OSError:
            pass
    return token or salir("falta la variable de entorno MOODLE_TOKEN")


def url_moodle():
    m = re.search(r"^## Moodle\s*\n- URL:\s*(\S+)", CONFIG.read_text(encoding="utf-8"), re.M)
    return m[1].rstrip("/") if m else salir("falta la URL de Moodle en oficina/config.md")


def aplanar(prefijo, valor, salida):
    if isinstance(valor, dict):
        for k, v in valor.items():
            aplanar(f"{prefijo}[{k}]" if prefijo else k, v, salida)
    elif isinstance(valor, (list, tuple)):
        for i, v in enumerate(valor):
            aplanar(f"{prefijo}[{i}]", v, salida)
    else:
        salida.append((prefijo, int(valor) if isinstance(valor, bool) else valor))
    return salida


def ws(funcion, **params):
    if funcion not in PERMITIDAS:
        salir(f"la función {funcion} no está permitida")
    datos = aplanar("", params, [("wstoken", leer_token()), ("wsfunction", funcion), ("moodlewsrestformat", "json")])
    req = urllib.request.Request(f"{url_moodle()}/webservice/rest/server.php", data=urllib.parse.urlencode(datos).encode())
    try:
        with urllib.request.urlopen(req, timeout=900 if funcion in LENTAS else 120) as r:
            texto = r.read().decode("utf-8")
    except urllib.error.URLError as e:
        salir(f"sin respuesta de Moodle en {funcion}: {getattr(e, 'reason', e)}")
    except TimeoutError:
        salir(f"Moodle no respondió a tiempo en {funcion}; puede seguir procesando: revisa antes de repetir")
    r = json.loads(texto) if texto.strip() else None
    if isinstance(r, dict) and r.get("exception"):
        salir(f"Moodle rechazó {funcion}: {r.get('errorcode')} - {r.get('message')}")
    return r


def opcion(args, nombre, defecto=None):
    if nombre in args:
        i = args.index(nombre)
        if i + 1 >= len(args):
            salir(f"falta el valor de {nombre}")
        return args[i + 1]
    return defecto


def entero(valor, que):
    if not str(valor).isdigit():
        salir(f"{que} debe ser un número (ID de Moodle)")
    return int(valor)


def enlace(curso_id):
    return f"{url_moodle()}/course/view.php?id={curso_id}"


def curso(curso_id):
    r = ws("core_course_get_courses_by_field", field="id", value=entero(curso_id, "el curso"))
    return r["courses"][0] if r.get("courses") else salir(f"no existe el curso {curso_id}")


def ficha(c):
    return {"id": c["id"], "nombre": c["fullname"], "corto": c["shortname"], "categoria": c.get("categoryid"),
            "visible": bool(c.get("visible")), "enlace": enlace(c["id"])}


def contenido(curso_id):
    secciones = ws("core_course_get_contents", courseid=entero(curso_id, "el curso"),
                   options=[{"name": "excludecontents", "value": 1}])
    return [{"seccion": s.get("section"), "nombre": s.get("name"), "visible": bool(s.get("visible", 1)),
             "actividades": [{"cmid": m["id"], "tipo": m["modname"], "nombre": m["name"], "visible": bool(m.get("visible")),
                              "enlace": m.get("url")} for m in s.get("modules", [])]} for s in secciones]


def imprimir(dato):
    print(json.dumps(dato, ensure_ascii=False))


# --- Lectura -------------------------------------------------------------------------------------

def cmd_curso(a):
    imprimir(ficha(curso(a[0])))


def cmd_buscar(a):
    r = ws("core_course_search_courses", criterianame="search", criteriavalue=" ".join(a), perpage=30)
    print(f"{r.get('total', 0)} cursos (máximo 30 mostrados)")
    for c in r.get("courses", []):
        imprimir(ficha(c))


def cmd_contenido(a):
    secciones = contenido(a[0])
    total = sum(len(s["actividades"]) for s in secciones)
    print(f"curso {a[0]}: {len(secciones)} secciones, {total} actividades")
    for s in secciones:
        imprimir(s)


def sin_acentos(t):
    return normal(t)


def cmd_verificar(a):
    buscado = sin_acentos(" ".join(a[1:]))
    if not buscado:
        salir('uso: verificar ID "nombre de la actividad"')
    hallados = [dict(m, seccion=s["seccion"], seccion_nombre=s["nombre"]) for s in contenido(a[0])
                for m in s["actividades"] if buscado in sin_acentos(m["nombre"])]
    print(f"{len(hallados)} actividades del curso {a[0]} contienen \"{' '.join(a[1:])}\"")
    for m in hallados:
        imprimir(m)


# --- Alumnos -------------------------------------------------------------------------------------

def rut(texto):
    return re.sub(r"[\s.\-]", "", str(texto or "")).lower()


def clave_rut4(usuario):
    digitos = re.sub(r"\D", "", usuario)
    return digitos[:4] if len(digitos) >= 4 else salir("el RUT no tiene 4 dígitos para la clave")


def buscar_usuarios(campo, valores):
    salida = []
    valores = list(valores)
    for i in range(0, len(valores), 100):
        salida += ws("core_user_get_users_by_field", field=campo, values=valores[i:i + 100]) or []
    return salida


def un_usuario(valor):
    campo = "email" if "@" in valor else "username"
    r = buscar_usuarios(campo, [valor.strip().lower() if campo == "email" else rut(valor)])
    if len(r) != 1:
        salir(f"{'no existe' if not r else 'hay varias cuentas con'} {campo} {valor}")
    return r[0]


def preferencia(u, nombre):
    return next((str(p.get("value")) for p in u.get("preferences", []) if p.get("name") == nombre), None)


def cmd_usuario(a):
    u = un_usuario(a[0])
    imprimir({"id": u["id"], "usuario": u["username"], "nombre": u.get("firstname"), "apellido": u.get("lastname"),
              "correo": u.get("email"), "suspendido": bool(u.get("suspended")), "autenticacion": u.get("auth"),
              "debe_cambiar_clave": preferencia(u, "auth_forcepasswordchange") == "1",
              "ultimo_acceso": u.get("lastaccess")})


def matriculas(curso_id):
    r = ws("core_enrol_get_enrolled_users", courseid=curso_id,
           options=[{"name": "userfields", "value": "id,username,roles"}])
    return {u["id"]: {x["shortname"] for x in u.get("roles", [])} for u in r or []}


def cmd_matriculados(a):
    c = curso(a[0])
    m = matriculas(c["id"])
    por_rol = {}
    for roles in m.values():
        for x in roles or {"sin rol"}:
            por_rol[x] = por_rol.get(x, 0) + 1
    imprimir({"curso": c["id"], "nombre": c["fullname"], "matriculados": len(m), "por_rol": por_rol})


def rol(args):
    nombre = opcion(args, "--rol", "estudiante")
    return ROLES.get(nombre) or salir(f"rol desconocido {nombre}; usa {', '.join(ROLES)}")


def leer_lista(ruta):
    tabla = leer_tabla(ruta)
    for n, fila in enumerate(tabla[:8]):
        h = [normal(c) for c in fila]
        col_u = [i for i, c in enumerate(h) if c in ("rut", "run", "usuario", "username", "nombre de usuario") or c.startswith("rut")]
        col_n = [i for i, c in enumerate(h) if c in ("nombre", "nombres", "firstname", "primer nombre", "segundo nombre")]
        col_a = [i for i, c in enumerate(h) if c.startswith("apellido") or c == "lastname"]
        col_c = [i for i, c in enumerate(h) if "correo" in c or "mail" in c]
        if col_u and col_n and col_a and col_c:
            break
    else:
        salir("no se encontraron las columnas RUT o usuario, nombre, apellido y correo en las primeras filas")
    tomar = lambda f, cols: " ".join(f[i].strip() for i in cols if i < len(f) and f[i].strip())
    filas, errores, vistos_u, vistos_c = [], {"incompletas": [], "correo_invalido": [], "duplicadas": []}, set(), set()
    for numero, f in enumerate(tabla[n + 1:], n + 2):
        if not any(str(c).strip() for c in f):
            continue
        u, nom, ape, cor = rut(tomar(f, col_u[:1])), tomar(f, col_n), tomar(f, col_a), tomar(f, col_c[:1]).lower()
        if not (u and nom and ape and cor):
            errores["incompletas"].append(numero)
        elif not CORREO.fullmatch(cor):
            errores["correo_invalido"].append(numero)
        elif u in vistos_u or cor in vistos_c:
            errores["duplicadas"].append(numero)
        else:
            vistos_u.add(u)
            vistos_c.add(cor)
            filas.append({"fila": numero, "username": u, "firstname": nom, "lastname": ape, "email": cor})
    return filas, errores


def matricular(curso_id, ids, roleid):
    for i in range(0, len(ids), 100):
        ws("enrol_manual_enrol_users", enrolments=[{"roleid": roleid, "userid": x, "courseid": curso_id} for x in ids[i:i + 100]])


def cmd_cargar(a):
    if len(a) < 2:
        salir("uso: cargar ARCHIVO CURSO [--rol ...] [--clave rut4|generar] [--confirmar]")
    filas, errores = leer_lista(a[0])
    c = curso(a[1])
    roleid, rol_corto = rol(a)
    clave = opcion(a, "--clave", "rut4")
    existentes = {u["username"]: u for u in buscar_usuarios("username", [f["username"] for f in filas])}
    por_correo = {}
    for u in buscar_usuarios("email", [f["email"] for f in filas if f["username"] not in existentes]):
        por_correo.setdefault(u["email"].lower(), []).append(u)
    nuevos = [f for f in filas if f["username"] not in existentes and f["email"] not in por_correo]
    conflicto = [f["fila"] for f in filas if f["username"] not in existentes and f["email"] in por_correo]
    ya = matriculas(c["id"])
    sin_matricula = [existentes[f["username"]]["id"] for f in filas if f["username"] in existentes and existentes[f["username"]]["id"] not in ya]
    suspendidos = [f["fila"] for f in filas if f["username"] in existentes and existentes[f["username"]].get("suspended")]
    vista = {"curso": c["id"], "nombre_curso": c["fullname"], "rol": rol_corto, "filas_validas": len(filas),
             "cuentas_existentes": len(filas) - len(nuevos) - len(conflicto), "cuentas_a_crear": len(nuevos),
             "a_matricular": len(nuevos) + len(sin_matricula),
             "ya_matriculados": len(filas) - len(nuevos) - len(conflicto) - len(sin_matricula),
             "filas_correo_de_otra_cuenta": conflicto, "filas_cuenta_suspendida": suspendidos,
             **{f"filas_{k}": v for k, v in errores.items()}}
    imprimir(vista)
    problemas = conflicto or any(errores.values())
    if "--confirmar" not in a:
        print("VISTA PREVIA: no se cambió nada." + (" Hay filas con problemas: corrígelas antes de confirmar." if problemas else ""))
        return
    if problemas:
        salir("hay filas con problemas (ver arriba); no se cargó nada")
    if nuevos and clave not in ("rut4", "generar"):
        salir("hay cuentas por crear: indica --clave rut4 o --clave generar")
    creados = []
    for i in range(0, len(nuevos), 50):
        lote = []
        for f in nuevos[i:i + 50]:
            u = {k: f[k] for k in ("username", "firstname", "lastname", "email")}
            u["auth"] = "manual"
            if clave == "rut4":
                u["password"] = clave_rut4(f["username"])
                u["preferences"] = [{"type": "auth_forcepasswordchange", "value": "1"}]
            else:
                u["createpassword"] = 1
            lote.append(u)
        creados += ws("core_user_create_users", users=lote) or []
    ids = [u["id"] for u in creados] + sin_matricula
    matricular(c["id"], ids, roleid)
    despues = matriculas(c["id"])
    faltan = [x for x in ids if x not in despues]
    otro_rol = [x for x in ids if x in despues and rol_corto not in despues[x]]
    imprimir({"creados": len(creados), "matriculados": len(ids) - len(faltan), "no_quedaron_matriculados": len(faltan),
              "con_otro_rol": len(otro_rol), "total_en_curso": len(despues)})
    print("OK carga verificada" if not faltan and not otro_rol and len(creados) == len(nuevos) else "ERROR: la verificación encontró diferencias (ver arriba)")


def cmd_crear(a):
    usuario, nom, ape, cor = rut(a[0]), a[1].strip(), a[2].strip(), a[3].strip().lower()
    if not (usuario and nom and ape) or not CORREO.fullmatch(cor):
        salir('uso: crear RUT "NOMBRES" "APELLIDOS" CORREO [--clave rut4|generar] [--confirmar]')
    if buscar_usuarios("username", [usuario]):
        salir(f"ya existe la cuenta {usuario}; no se crea otra")
    if buscar_usuarios("email", [cor]):
        salir("ese correo ya pertenece a otra cuenta; no se crea")
    clave = opcion(a, "--clave", "rut4")
    if "--confirmar" not in a:
        print(f"VISTA PREVIA: se crearía la cuenta {usuario}")
        return
    if clave not in ("rut4", "generar"):
        salir("indica --clave rut4 o --clave generar")
    u = {"username": usuario, "firstname": nom, "lastname": ape, "email": cor, "auth": "manual"}
    if clave == "rut4":
        u.update(password=clave_rut4(usuario), preferences=[{"type": "auth_forcepasswordchange", "value": "1"}])
    else:
        u["createpassword"] = 1
    ws("core_user_create_users", users=[u])
    print(f"OK cuenta {un_usuario(usuario)['username']} creada")


def cmd_matricular(a):
    u = un_usuario(a[0])
    c = curso(a[1])
    roleid, rol_corto = rol(a)
    ya = matriculas(c["id"])
    if u["id"] in ya and rol_corto in ya[u["id"]]:
        print(f"OK el usuario {u['username']} ya está matriculado en {c['id']} como {rol_corto}; sin cambios")
        return
    if "--confirmar" not in a:
        print(f"VISTA PREVIA: se matricularía {u['username']} en el curso {c['id']} ({c['fullname']}) como {rol_corto}")
        return
    matricular(c["id"], [u["id"]], roleid)
    quedo = rol_corto in matriculas(c["id"]).get(u["id"], set())
    print(f"OK {u['username']} matriculado en {c['id']} como {rol_corto}" if quedo else "ERROR: no quedó matriculado")


def actualizar_usuario(a, cambios, que):
    u = un_usuario(a[0])
    if "--confirmar" not in a:
        print(f"VISTA PREVIA: se {que} la cuenta {u['username']} (id {u['id']}, suspendida: {bool(u.get('suspended'))})")
        return None
    ws("core_user_update_users", users=[dict(cambios(u), id=u["id"])])
    return un_usuario(u["username"])


def cmd_reactivar(a):
    u = actualizar_usuario(a, lambda u: {"suspended": 0}, "reactivaría")
    if u:
        print(f"OK cuenta {u['username']} activa" if not u.get("suspended") else "ERROR: la cuenta sigue suspendida")


def cmd_restablecer(a):
    u = actualizar_usuario(a, lambda u: {"password": clave_rut4(u["username"]),
                                         "preferences": [{"type": "auth_forcepasswordchange", "value": "1"}]},
                           "restablecería la clave de")
    if u:
        print(f"OK clave de {u['username']} restablecida; debe cambiarla al entrar"
              if preferencia(u, "auth_forcepasswordchange") == "1" else "ERROR: no quedó marcado el cambio obligatorio de clave")


# --- Clonación -----------------------------------------------------------------------------------

def resumen_contenido(curso_id):
    secciones = contenido(curso_id)
    acts = [m for s in secciones for m in s["actividades"]]
    return secciones, acts


def cmd_clonar(a):
    origen = curso(a[0])
    nombre, corto = opcion(a, "--nombre"), opcion(a, "--corto")
    if not nombre or not corto:
        salir('uso: clonar ORIGEN --nombre "NOMBRE" --corto "CORTO" [--categoria ID] [--confirmar]')
    categoria = entero(opcion(a, "--categoria", origen["categoryid"]), "la categoría")
    if ws("core_course_get_courses_by_field", field="shortname", value=corto).get("courses"):
        salir(f"ya existe un curso con nombre corto {corto}; puede ser una copia anterior: revisa antes de repetir")
    secciones, acts = resumen_contenido(origen["id"])
    print(f"Origen {origen['id']} ({origen['fullname']}): {len(secciones)} secciones, {len(acts)} actividades")
    if "--confirmar" not in a:
        print(f"VISTA PREVIA: se crearía \"{nombre}\" ({corto}) en la categoría {categoria}, oculto y sin datos de usuarios")
        return
    r = ws("core_course_duplicate_course", courseid=origen["id"], fullname=nombre, shortname=corto, categoryid=categoria,
           visible=0, options=[{"name": "users", "value": 0}])
    print(f"Destino creado: {r['id']} {enlace(r['id'])}")
    cmd_comparar([origen["id"], r["id"]])


def ocultar(cmid):
    ws("core_course_edit_module", action="hide", id=cmid)


def cmd_importar(a):
    origen, destino = curso(a[0]), curso(a[1])
    if origen["id"] == destino["id"]:
        salir("origen y destino son el mismo curso")
    _, acts_o = resumen_contenido(origen["id"])
    _, antes = resumen_contenido(destino["id"])
    print(f"Origen {origen['id']}: {len(acts_o)} actividades. Destino {destino['id']} ({destino['fullname']}): {len(antes)} actividades, visible: {bool(destino['visible'])}")
    if "--confirmar" not in a:
        print("VISTA PREVIA: se agregaría el contenido del origen al destino, sin borrar nada ni datos de usuarios"
              + ("" if "--visibles" in a else ", con las actividades nuevas ocultas"))
        return
    ws("core_course_import_course", importfrom=origen["id"], importto=destino["id"], deletecontent=0)
    previas = {m["cmid"] for m in antes}
    _, despues = resumen_contenido(destino["id"])
    nuevas = [m for m in despues if m["cmid"] not in previas]
    if "--visibles" not in a:
        for m in nuevas:
            if m["visible"]:
                ocultar(m["cmid"])
        _, despues = resumen_contenido(destino["id"])
    perdidas = previas - {m["cmid"] for m in despues}
    visibles = [m["cmid"] for m in despues if m["cmid"] not in previas and m["visible"]]
    imprimir({"destino": destino["id"], "actividades_antes": len(antes), "agregadas": len(nuevas),
              "actividades_ahora": len(despues), "previas_que_ya_no_estan": len(perdidas),
              "nuevas_visibles": len(visibles), "enlace": enlace(destino["id"])})
    ok = not perdidas and (("--visibles" in a) or not visibles)
    print("OK importación verificada" if ok else "ERROR: la verificación encontró diferencias (ver arriba)")


def cmd_comparar(a):
    so, ao = resumen_contenido(a[0])
    sd, ad = resumen_contenido(a[1])
    cuenta = lambda acts: {(m["tipo"], sin_acentos(m["nombre"])) for m in acts}
    faltan = sorted(cuenta(ao) - cuenta(ad))
    imprimir({"origen": int(a[0]), "secciones_origen": len(so), "actividades_origen": len(ao),
              "destino": int(a[1]), "secciones_destino": len(sd), "actividades_destino": len(ad),
              "faltan_en_destino": [f"{t}: {n}" for t, n in faltan][:50]})
    print("OK el destino tiene todo lo del origen" if not faltan and len(ad) >= len(ao) else "DIFERENCIAS: revisar lo que falta")


COMANDOS = {
    "curso": (cmd_curso, 1), "buscar": (cmd_buscar, 1), "contenido": (cmd_contenido, 1), "verificar": (cmd_verificar, 2),
    "usuario": (cmd_usuario, 1), "matriculados": (cmd_matriculados, 1), "cargar": (cmd_cargar, 2),
    "crear": (cmd_crear, 4), "matricular": (cmd_matricular, 2), "reactivar": (cmd_reactivar, 1), "restablecer": (cmd_restablecer, 1),
    "clonar": (cmd_clonar, 1), "importar": (cmd_importar, 2), "comparar": (cmd_comparar, 2),
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMANDOS or len(sys.argv) - 2 < COMANDOS[sys.argv[1]][1]:
        print(__doc__)
        sys.exit(1)
    try:
        COMANDOS[sys.argv[1]][0](sys.argv[2:])
    except (OSError, KeyError, IndexError, ValueError) as e:
        salir(f"{type(e).__name__}: {e}")
