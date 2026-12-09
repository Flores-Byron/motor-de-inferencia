"""
3er PARCIAL - Encadenamiento hacia ADELANTE y hacia ATRÁS.

Reutiliza el motor del 2do parcial (analizador de lenguaje natural y árbol de
fórmulas). IMPORTANTE: copia tu archivo del 2do parcial a esta carpeta con el
nombre «tablero_semantico.py» (o cambia el import de abajo).

Idea: cada fórmula se traduce a
    - HECHO:  un literal (p  o  ¬p)
    - REGLA:  premisas (literales unidos con «y»)  ->  conclusión (un literal)
Un literal se representa como (letra, True/False).  Ej.: ('a', False) es ¬a.
"""
import copy

from tablero_semantico import analizar, a_texto  # <- motor del 2do parcial


# ----------------------------------------------------------------------------
# 1. LITERALES Y TEXTO
# ----------------------------------------------------------------------------
def comp(lit):
    """Literal complementario: a <-> ¬a."""
    return (lit[0], not lit[1])


def lit_texto(lit):
    return lit[0] if lit[1] else "¬" + lit[0]


def frase(lit, sig):
    t = sig[lit[0]]
    t = t[0].lower() + t[1:]
    return t if lit[1] else "no " + t


def desc(lit, sig):
    return f"{lit_texto(lit)} («{frase(lit, sig)}»)"


def valor(lit):
    return f"{lit[0]} es {'V' if lit[1] else 'F'}"


def asigna(lit):
    return f"{lit[0]} = {'V' if lit[1] else 'F'}"


def regla_texto(r):
    return " ∧ ".join(lit_texto(p) for p in r["premisas"]) + " → " + lit_texto(r["conclusion"])


# ----------------------------------------------------------------------------
# 2. DE FÓRMULAS A HECHOS Y REGLAS
# ----------------------------------------------------------------------------
def _aplanar(f, tipo):
    if f[0] == tipo:
        return _aplanar(f[1], tipo) + _aplanar(f[2], tipo)
    return [f]


def _a_literal(f):
    while f[0] == "no" and f[1][0] == "no":  # ¬¬p = p
        f = f[1][1]
    if f[0] == "atomo":
        return (f[1], True)
    if f[0] == "no" and f[1][0] == "atomo":
        return (f[1][1], False)
    return None


def conj_literales(f):
    """Lista de literales si f es una conjunción de literales; si no, None."""
    res = []
    for p in _aplanar(f, "y"):
        lit = _a_literal(p)
        if lit is None:
            return None
        res.append(lit)
    return res


def _alternativas(f):
    """Antecedente como lista de conjunciones: (A o B) -> dos alternativas."""
    opciones = []
    for p in _aplanar(f, "o"):
        c = conj_literales(p)
        if c is None:
            return None
        opciones.append(c)
    return opciones


def _a_clausulas(f):
    """Lista de (premisas, conclusión) o None si la fórmula no es de este tipo."""
    c = conj_literales(f)
    if c is not None:  # hechos
        return [((), lit) for lit in c]
    if f[0] == "si":
        ants, cons = _alternativas(f[1]), conj_literales(f[2])
        if ants is None or cons is None:
            return None
        return [(tuple(a), k) for a in ants for k in cons]
    if f[0] == "sii":
        r1, r2 = _a_clausulas(("si", f[1], f[2])), _a_clausulas(("si", f[2], f[1]))
        if r1 is None or r2 is None:
            return None
        return r1 + r2
    return None


def extraer_base(formulas):
    """Devuelve (hechos, reglas, ignoradas).
    hechos: [(etiqueta, literal)]   reglas: [{'id','premisas','conclusion'}]
    ignoradas: [(etiqueta, fórmula)] que no se pueden usar para encadenar."""
    hechos, reglas, ignoradas = [], [], []
    for i, f in enumerate(formulas, 1):
        pares = _a_clausulas(f)
        if pares is None:
            ignoradas.append((f"R{i}", f))
            continue
        for k, (prem, concl) in enumerate(pares):
            etq = f"R{i}" if len(pares) == 1 else f"R{i}.{k + 1}"
            if not prem:
                hechos.append((etq, concl))
            else:
                reglas.append({"id": etq, "premisas": list(prem), "conclusion": concl})
    return hechos, reglas, ignoradas


def _seccion_base(sig, hechos, reglas, ignoradas):
    L = ["Hechos:"]
    L += [f"  {e}: {desc(l, sig)}" for e, l in hechos] or ["  (ninguno)"]
    L += ["", "Reglas:"]
    L += [f"  {r['id']}: {regla_texto(r)}" for r in reglas] or ["  (ninguna)"]
    if ignoradas:
        L += ["", "⚠ Reglas que no se pueden usar para encadenar (no son de la forma "
                  "«premisas → conclusión» con literales):"]
        L += [f"  {e}: {a_texto(f)}" for e, f in ignoradas]
    return L


# ----------------------------------------------------------------------------
# 3. ENCADENAMIENTO HACIA ADELANTE
# ----------------------------------------------------------------------------
def encadenar_adelante(hechos, reglas):
    """Dispara reglas hasta que no haya nada nuevo.
    Devuelve (conocido, pasos, disparadas)."""
    conocido = {}  # literal -> etiqueta de donde salió
    for etq, lit in hechos:
        conocido.setdefault(lit, etq)

    pasos, disparadas = [], set()
    while True:
        for r in reglas:
            if r["id"] in disparadas:
                continue
            if all(p in conocido for p in r["premisas"]):
                concl = r["conclusion"]
                nuevo = concl not in conocido
                pasos.append({"regla": r, "nuevo": nuevo,
                              "conflicto": comp(concl) in conocido})
                disparadas.add(r["id"])
                if nuevo:
                    conocido[concl] = r["id"]
                break  # volver a empezar desde la primera regla
        else:
            break  # ninguna regla nueva se pudo disparar
    return conocido, pasos, disparadas


def informe_adelante(sig, hechos, reglas, ignoradas):
    conocido, pasos, disparadas = encadenar_adelante(hechos, reglas)
    L = ["=== ENCADENAMIENTO HACIA ADELANTE ===", ""]
    L += _seccion_base(sig, hechos, reglas, ignoradas)
    L += ["", "--- Ejecución (orden en que se dispara cada regla) ---"]

    if not pasos:
        L.append("Ninguna regla se pudo disparar con los hechos dados.")
    for n, p in enumerate(pasos, 1):
        r = p["regla"]
        porque = " y ".join(valor(x) for x in r["premisas"])
        L.append(f"Paso {n}. {r['id']} se dispara porque {porque} → {asigna(r['conclusion'])}")
        L.append(f"        ({r['id']}: {regla_texto(r)})")
        L.append(f"        Significa: si {' y '.join(frase(x, sig) for x in r['premisas'])}, "
                 f"entonces {frase(r['conclusion'], sig)}.")
        if p["conflicto"]:
            L.append(f"        ⚠ CONTRADICCIÓN: ya se sabía que {desc(comp(r['conclusion']), sig)}.")
        elif not p["nuevo"]:
            L.append("        (esto ya se sabía; no aporta nada nuevo)")

    pendientes = [r for r in reglas if r["id"] not in disparadas]
    if pendientes:
        L += ["", "--- Reglas que nunca se dispararon ---"]
        for r in pendientes:
            faltan = [p for p in r["premisas"] if p not in conocido]
            L.append(f"  {r['id']}: falta saber que " + ", ".join(valor(x) for x in faltan))

    L += ["", "--- Conclusiones finales ---"]
    for lit, origen in conocido.items():
        tipo = "hecho" if origen in {e for e, _ in hechos} else "deducido"
        L.append(f"  {asigna(lit)}  «{frase(lit, sig)}»  [{tipo}, {origen}]")
    sin_valor = [l for l in sig if (l, True) not in conocido and (l, False) not in conocido]
    if sin_valor:
        L.append("  Sin valor determinado: " + ", ".join(sin_valor))
    contradict = [l for l in sig if (l, True) in conocido and (l, False) in conocido]
    if contradict:
        L.append("  ⚠ La base es INCONSISTENTE: se obtuvo " + ", ".join(
            f"{l} y ¬{l}" for l in contradict) + ".")
    return "\n".join(L)


# ----------------------------------------------------------------------------
# 4. ENCADENAMIENTO HACIA ATRÁS
# ----------------------------------------------------------------------------
class Demostrador:
    def __init__(self, hechos, reglas, sig):
        self.hechos = {}
        for etq, lit in hechos:
            self.hechos.setdefault(lit, etq)
        self.reglas = reglas
        self.sig = sig

    def probar(self, meta, pila=frozenset(), nivel=0, traza=None):
        """Devuelve un árbol de prueba o None. Anota la búsqueda en traza."""
        traza = [] if traza is None else traza
        pad = "    " * nivel
        s = self.sig

        if meta in self.hechos:
            traza.append(f"{pad}✓ {lit_texto(meta)} es un hecho ({self.hechos[meta]})")
            return {"meta": meta, "via": self.hechos[meta], "regla": None, "hijos": []}
        if meta in pila:
            traza.append(f"{pad}✕ {lit_texto(meta)} ya se está intentando probar (ciclo), se descarta")
            return None

        candidatas = [r for r in self.reglas if r["conclusion"] == meta]
        if not candidatas:
            traza.append(f"{pad}✕ {lit_texto(meta)}: no es un hecho y ninguna regla lo concluye")
            return None

        for r in candidatas:
            traza.append(f"{pad}→ Para probar {lit_texto(meta)} se intenta {r['id']}: {regla_texto(r)}")
            hijos, ok = [], True
            for p in r["premisas"]:
                traza.append(f"{pad}    submeta: ¿{desc(p, s)}?")
                sub = self.probar(p, pila | {meta}, nivel + 2, traza)
                if sub is None:
                    ok = False
                    break
                hijos.append(sub)
            if ok:
                traza.append(f"{pad}✓ {lit_texto(meta)} queda probado con {r['id']}")
                return {"meta": meta, "via": r["id"], "regla": r, "hijos": hijos}
            traza.append(f"{pad}✕ {r['id']} no sirve (falló una submeta)")
        traza.append(f"{pad}✕ {lit_texto(meta)} no se pudo demostrar")
        return None


def _cadena(prueba, salida, vistos):
    """Pasos de la demostración, de los hechos hacia la meta."""
    for h in prueba["hijos"]:
        _cadena(h, salida, vistos)
    if prueba["meta"] not in vistos:
        vistos.add(prueba["meta"])
        salida.append(prueba)


def parsear_meta(texto, atomos):
    """Convierte la pregunta en literales. No modifica la tabla de átomos real.
    Devuelve (literales, significado_extendido)."""
    tmp = copy.deepcopy(atomos)
    f = analizar(texto, tmp)  # limpiar() ya quita ¿ ? . etc.
    lits = conj_literales(f)
    if lits is None:
        raise ValueError("La meta debe ser una proposición (puede llevar «no» o varias unidas con «y»).")
    return lits, tmp.significado


def informe_atras(texto_meta, atomos, hechos, reglas, ignoradas):
    metas, sig = parsear_meta(texto_meta, atomos)
    dem = Demostrador(hechos, reglas, sig)
    L = ["=== ENCADENAMIENTO HACIA ATRÁS ===", ""]
    L += [f"Meta: ¿{texto_meta.strip().strip('¿?').strip()}?  →  " + " ∧ ".join(desc(m, sig) for m in metas), ""]
    L += _seccion_base(sig, hechos, reglas, ignoradas)
    L += ["", "--- Búsqueda (submetas) ---"]

    pruebas, todo_ok = [], True
    for m in metas:
        if m[0] not in atomos.significado:
            L.append(f"✕ «{frase(m, sig)}» no aparece en la base de conocimiento.")
            todo_ok = False
            continue
        traza = []
        pr = dem.probar(m, traza=traza)
        L += traza
        if pr is None:
            todo_ok = False
        else:
            pruebas.append(pr)

    L += ["", "=== RESULTADO ==="]
    if todo_ok:
        L.append("SÍ se puede demostrar la meta.")
        L += ["", "Cadena de razonamiento (de los hechos a la meta):"]
        pasos, vistos = [], set()
        for pr in pruebas:
            _cadena(pr, pasos, vistos)
        for i, p in enumerate(pasos, 1):
            if p["regla"] is None:
                L.append(f"  {i}. {desc(p['meta'], sig)} es un hecho ({p['via']}).")
            else:
                r = p["regla"]
                prem = ", ".join(lit_texto(x) for x in r["premisas"])
                L.append(f"  {i}. {desc(p['meta'], sig)} se concluye por {r['id']} "
                         f"({regla_texto(r)}) porque ya se tiene: {prem}.")
    else:
        L.append("NO se puede demostrar la meta con esta base.")
        for m in metas:
            if m[0] in atomos.significado and dem.probar(comp(m)) is not None:
                L.append(f"Pero sí se puede demostrar lo contrario: {desc(comp(m), sig)}.")
    return "\n".join(L)


# ----------------------------------------------------------------------------
# 5. MODO INTERACTIVO (estilo Akinator)
# ----------------------------------------------------------------------------
# Las funciones de esta sección son GENERADORES. Cada vez que necesitan un dato
# que no está en la base hacen:   respuesta = yield ("pregunta", "¿Llueve?")
# y la interfaz les contesta con generador.send(True / False / None).
# Al terminar hacen:               yield ("fin", "texto del resultado")
# Todo lo que "piensa" el sistema se va anotando en la lista `traza`.
RESPUESTA = "tu respuesta"
RESP_TXT = {True: "Sí", False: "No", None: "No sé"}


def pregunta_texto(letra, sig):
    return f"¿{sig[letra]}?"


def _origen(o, etq_hechos):
    if o == RESPUESTA:
        return "tu respuesta"
    return f"hecho {o}" if o in etq_hechos else f"deducido por {o}"


# ---------- hacia adelante, con preguntas ----------
def _disparar_todo(conocido, reglas, disparadas, traza):
    """Dispara (anotándolo en la traza) todas las reglas que ya se puedan."""
    while True:
        for r in reglas:
            if r["id"] in disparadas:
                continue
            if all(p in conocido for p in r["premisas"]):
                concl = r["conclusion"]
                nuevo, conflicto = concl not in conocido, comp(concl) in conocido
                disparadas.add(r["id"])
                porque = " y ".join(valor(x) for x in r["premisas"])
                traza.append(f"Paso {len(disparadas)}. {r['id']} se dispara porque {porque} → {asigna(concl)}")
                traza.append(f"        ({r['id']}: {regla_texto(r)})")
                if conflicto:
                    traza.append(f"        ⚠ CONTRADICCIÓN: ya se sabía que {lit_texto(comp(concl))}.")
                elif not nuevo:
                    traza.append("        (esto ya se sabía)")
                if nuevo:
                    conocido[concl] = r["id"]
                break  # reiniciar el recorrido desde la primera regla
        else:
            return


def _alcanzables(conocido, reglas, preguntables, no_se):
    """Literales que todavía podrían llegar a ser verdaderos."""
    alc = set(conocido)
    for a in preguntables:
        if a in no_se:
            continue
        for lit in ((a, True), (a, False)):
            if comp(lit) not in conocido:
                alc.add(lit)
    cambio = True
    while cambio:
        cambio = False
        for r in reglas:
            if r["conclusion"] not in alc and all(p in alc for p in r["premisas"]):
                alc.add(r["conclusion"])
                cambio = True
    return alc


def _elegir_pregunta(conocido, reglas, disparadas, preguntables, no_se):
    """Pregunta más útil: la que más reglas (y más cercanas a dispararse) destraba."""
    alc = _alcanzables(conocido, reglas, preguntables, no_se)
    puntos = {}
    for r in reglas:
        if r["id"] in disparadas or r["conclusion"] in conocido:
            continue
        if not all(p in alc for p in r["premisas"]):
            continue  # regla imposible de cumplir: no vale la pena preguntar por ella
        faltan = [p for p in r["premisas"] if p not in conocido]
        for p in faltan:
            a = p[0]
            if (a in preguntables and a not in no_se
                    and (a, True) not in conocido and (a, False) not in conocido):
                puntos[a] = puntos.get(a, 0) + 1 / len(faltan)
    return max(puntos, key=puntos.get) if puntos else None


def adelante_interactivo(sig, hechos, reglas, ignoradas, traza):
    conocido = {}
    for etq, lit in hechos:
        conocido.setdefault(lit, etq)
    etq_hechos = {e for e, _ in hechos}
    concluidos = {r["conclusion"][0] for r in reglas}
    preguntables = {a for a in sig if a not in concluidos}  # datos que solo el usuario sabe
    disparadas, no_se = set(), set()

    traza.append("=== ENCADENAMIENTO HACIA ADELANTE (con preguntas) ===")
    if hechos:
        traza.append("Hechos que ya trae la base: " + ", ".join(asigna(l) for _, l in hechos))
    if ignoradas:
        traza.append("⚠ Reglas ignoradas (no son «premisas → conclusión»): "
                     + "; ".join(f"{e}: {a_texto(f)}" for e, f in ignoradas))
    traza.append("")

    while True:
        _disparar_todo(conocido, reglas, disparadas, traza)
        a = _elegir_pregunta(conocido, reglas, disparadas, preguntables, no_se)
        if a is None:
            break
        texto = pregunta_texto(a, sig)
        resp = yield ("pregunta", texto)
        traza.append(f"❓ {texto} → {RESP_TXT[resp]}")
        if resp is None:
            no_se.add(a)
        else:
            conocido[(a, resp)] = RESPUESTA

    L = ["=== RESULTADO ===", "Lo que se pudo concluir:"]
    for lit, o in conocido.items():
        L.append(f"  {asigna(lit)}  «{frase(lit, sig)}»  [{_origen(o, etq_hechos)}]")
    if not conocido:
        L.append("  (nada)")
    sin = [a for a in sig if (a, True) not in conocido and (a, False) not in conocido]
    if sin:
        L.append("No se pudo determinar: " + ", ".join(f"{a} («{sig[a]}»)" for a in sin))
    pend = [r for r in reglas if r["id"] not in disparadas]
    if pend:
        L.append("Reglas que no se dispararon: " + ", ".join(r["id"] for r in pend))
    contr = [a for a in sig if (a, True) in conocido and (a, False) in conocido]
    if contr:
        L.append("⚠ La base es INCONSISTENTE con esas respuestas: se obtuvo "
                 + ", ".join(f"{a} y ¬{a}" for a in contr) + ".")
    yield ("fin", "\n".join(L))


# ---------- hacia atrás, con preguntas ----------
class DemostradorInteractivo:
    def __init__(self, hechos, reglas, sig, preguntables, traza):
        self.hechos = {}
        for etq, lit in hechos:
            self.hechos.setdefault(lit, etq)
        self.reglas, self.sig = reglas, sig
        self.preguntables, self.traza = preguntables, traza
        self.no_se = set()

    def probar(self, meta, pila=frozenset(), nivel=0):
        """Generador: devuelve el árbol de prueba (o None); pregunta lo que no sepa."""
        traza, pad, s = self.traza, "    " * nivel, self.sig

        if meta in self.hechos:
            traza.append(f"{pad}✓ {lit_texto(meta)} ya se sabe ({self.hechos[meta]})")
            return {"meta": meta, "via": self.hechos[meta], "regla": None, "hijos": []}
        if comp(meta) in self.hechos:
            traza.append(f"{pad}✕ {lit_texto(meta)} es falso: ya se sabe {lit_texto(comp(meta))} "
                         f"({self.hechos[comp(meta)]})")
            return None

        if meta[0] in self.preguntables:  # ninguna regla lo concluye: solo el usuario lo sabe
            if meta[0] in self.no_se:
                traza.append(f"{pad}✕ {lit_texto(meta)}: dijiste que no sabes esto")
                return None
            texto = pregunta_texto(meta[0], s)
            resp = yield ("pregunta", texto)
            traza.append(f"{pad}❓ {texto} → {RESP_TXT[resp]}")
            if resp is None:
                self.no_se.add(meta[0])
                return None
            self.hechos[(meta[0], resp)] = RESPUESTA
            if (meta[0], resp) == meta:
                traza.append(f"{pad}✓ {lit_texto(meta)} confirmado por {RESPUESTA}")
                return {"meta": meta, "via": RESPUESTA, "regla": None, "hijos": []}
            traza.append(f"{pad}✕ {lit_texto(meta)} no se cumple")
            return None

        if meta in pila:
            traza.append(f"{pad}✕ {lit_texto(meta)} ya se está intentando probar (ciclo), se descarta")
            return None
        candidatas = [r for r in self.reglas if r["conclusion"] == meta]
        if not candidatas:
            traza.append(f"{pad}✕ {lit_texto(meta)}: ninguna regla lo concluye")
            return None

        for r in candidatas:
            traza.append(f"{pad}→ Para probar {lit_texto(meta)} se intenta {r['id']}: {regla_texto(r)}")
            hijos, ok = [], True
            for p in r["premisas"]:
                traza.append(f"{pad}    submeta: ¿{desc(p, s)}?")
                sub = yield from self.probar(p, pila | {meta}, nivel + 2)
                if sub is None:
                    ok = False
                    break
                hijos.append(sub)
            if ok:
                traza.append(f"{pad}✓ {lit_texto(meta)} queda probado con {r['id']}")
                return {"meta": meta, "via": r["id"], "regla": r, "hijos": hijos}
            traza.append(f"{pad}✕ {r['id']} no sirve (falló una submeta)")
        traza.append(f"{pad}✕ {lit_texto(meta)} no se pudo demostrar")
        return None


def _texto_cadena(pruebas, sig):
    pasos, vistos, L = [], set(), []
    for pr in pruebas:
        _cadena(pr, pasos, vistos)
    for i, p in enumerate(pasos, 1):
        if p["regla"] is None:
            L.append(f"  {i}. {desc(p['meta'], sig)} es un hecho ({p['via']}).")
        else:
            r = p["regla"]
            prem = ", ".join(lit_texto(x) for x in r["premisas"])
            L.append(f"  {i}. {desc(p['meta'], sig)} se concluye por {r['id']} "
                     f"({regla_texto(r)}) porque ya se tiene: {prem}.")
    return L


def atras_interactivo(texto_meta, atomos, hechos, reglas, ignoradas, traza):
    metas, sig = parsear_meta(texto_meta, atomos)
    concluidos = {r["conclusion"][0] for r in reglas}
    preguntables = {a for a in atomos.significado if a not in concluidos}
    dem = DemostradorInteractivo(hechos, reglas, sig, preguntables, traza)

    traza.append("=== ENCADENAMIENTO HACIA ATRÁS (con preguntas) ===")
    traza.append("Meta: " + " ∧ ".join(desc(m, sig) for m in metas))
    if ignoradas:
        traza.append("⚠ Reglas ignoradas (no son «premisas → conclusión»): "
                     + "; ".join(f"{e}: {a_texto(f)}" for e, f in ignoradas))
    traza.append("")

    pruebas, fallidas = [], []
    for m in metas:
        if m[0] not in atomos.significado:
            traza.append(f"✕ «{frase(m, sig)}» no aparece en la base de conocimiento.")
            continue
        pr = yield from dem.probar(m)
        (pruebas if pr else fallidas).append(pr or m)

    contrarios = []
    for m in fallidas:
        traza.append("")
        traza.append(f"No se pudo demostrar {lit_texto(m)}; se intenta demostrar lo contrario ({lit_texto(comp(m))}):")
        pr = yield from dem.probar(comp(m))
        if pr:
            contrarios.append(pr)

    L = ["=== RESULTADO ==="]
    if len(pruebas) == len(metas):
        L += ["SÍ se puede demostrar la meta.", "", "Cadena de razonamiento (de los hechos a la meta):"]
        L += _texto_cadena(pruebas, sig)
    else:
        L.append("NO se puede demostrar la meta con la información disponible.")
        if contrarios:
            L += ["Pero sí se puede demostrar lo contrario:"] + _texto_cadena(contrarios, sig)
    yield ("fin", "\n".join(L))
