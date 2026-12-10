# 3er Parcial – Encadenamiento hacia adelante y hacia atrás

Extensión del motor del 2do parcial (tablero semántico). El usuario escribe una
base de **reglas en español** y el sistema razona sobre ellas de dos formas,
**haciéndole preguntas** (estilo Akinator) para obtener los hechos:

- **Encadenamiento hacia adelante:** a partir de lo que el usuario responde, deduce todo lo que se pueda concluir y muestra el orden en que se dispara cada regla.
- **Encadenamiento hacia atrás:** el usuario da una **meta** y el sistema dice si se puede demostrar, mostrando la cadena de reglas y submetas que la justifican.

Además conserva lo del 2do parcial: análisis del lenguaje natural, tablero
semántico, árbol de Plotly y detección de consistencia.

---

## Estructura de la carpeta

```
3er-parcial/
├── tablero_semantico.py     # Motor del 2do parcial (analizador + tablero + árbol)
├── encadenamiento.py        # NUEVO: encadenamiento adelante/atrás (con preguntas)
├── main_3er_parcial.py      # NUEVO: interfaz gráfica (Tkinter)
└── README.md
```

> `tablero_semantico.py` es el código del 2do parcial, sin modificar. Si tu
> archivo tiene otro nombre, cambia el `import` en la parte superior de
> `encadenamiento.py` y de `main_3er_parcial.py`.

---

## Instalación

### Requisitos
- **Python 3.8 o superior**
- **Tkinter** (interfaz gráfica). Viene incluido con Python en Windows y macOS.
  En Linux, instálalo con:
  ```bash
  sudo apt install python3-tk
  ```
- **Plotly** (solo para dibujar el árbol del tablero semántico).

### Pasos
1. Clona el repositorio y entra a la carpeta del tercer parcial:
   ```bash
   git clone <URL-DE-TU-REPOSITORIO>
   cd <tu-repositorio>/3er-parcial
   ```
2. (Opcional) Crea un entorno virtual:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux / macOS:
   source venv/bin/activate
   ```
3. Instala la dependencia:
   ```bash
   pip install plotly
   ```
4. Ejecuta el programa:
   ```bash
   python main_3er_parcial.py
   ```

---

## Cómo escribir la base de conocimiento

En el cuadro de texto superior escribe **una regla por línea**, en español.
Solo hacen falta las **reglas**: los hechos los pregunta el sistema. (Si
escribes un hecho, por ejemplo `Es de día`, el sistema lo toma como conocido y
no lo pregunta.)

| Tipo | Ejemplo |
|---|---|
| Implicación | `Si llueve entonces no voy a trabajar` |
| Varias premisas | `Si es de día y no llueve entonces voy a trabajar` |
| Alternativas | `Si hace frío o llueve entonces uso chamarra` |
| Equivalencia | `Voy a trabajar si y solo si es de día` |
| Hecho (opcional) | `Es de día` / `No llueve` |

**Importante:**
- Escribe cada proposición **igual** cada vez. Se ignoran mayúsculas, acentos y puntuación, pero `voy a trabajar` e `iré a trabajar` son proposiciones distintas.
- Redáctalas como afirmaciones que suenen bien como pregunta (`Llueve`, `Tengo tiempo`), porque el sistema las convierte en `¿Llueve?`.
- Se pueden separar reglas con salto de línea, `;` o punto.

### Base de ejemplo (la que trae el programa)
```
Si es de día y no llueve entonces voy a trabajar
Si llueve entonces no voy a trabajar
Si voy a trabajar entonces gano dinero
Si gano dinero entonces pago la renta
Si tengo tiempo entonces estudio
```

Internamente el sistema le asigna una letra a cada proposición
(`a` = es de día, `b` = llueve, `c` = voy a trabajar, `d` = gano dinero,
`e` = pago la renta, `f` = tengo tiempo, `g` = estudio) y las reglas quedan así:

```
R1: a ∧ ¬b → c        R4: d → e
R2: b → ¬c            R5: f → g
R3: c → d
```

---

## Cómo usar el encadenamiento hacia ADELANTE

1. Escribe las reglas en el cuadro de texto.
2. Abre la pestaña **"Encadenamiento adelante (preguntas)"** y pulsa **Iniciar**.
3. Responde cada pregunta con **Sí**, **No** o **No sé**.
4. Tras cada respuesta, el sistema dispara todas las reglas que ya se pueden aplicar y lo anota en el historial.

**Qué muestra:**
- El orden de disparo: `Paso 2. R3 se dispara porque c es V → d = V`
- Una advertencia `⚠ CONTRADICCIÓN` si algo que se deduce choca con lo ya sabido.
- Al final: lo que se pudo concluir (y de dónde salió: tu respuesta o la regla que lo dedujo), lo que no se pudo determinar y las reglas que nunca se dispararon.

**Cómo elige las preguntas:** pregunta primero el dato que más reglas ayuda a
disparar y deja de preguntar por lo que ya no sirve. Por ejemplo, si respondes
que **sí llueve**, ya no pregunta si es de día, porque R1 dejó de ser posible.

**Ejemplo** (respuestas: ¿Llueve? **No**, ¿Es de día? **Sí**, ¿Tengo tiempo? **No sé**):
```
Paso 1. R1 se dispara porque a es V y b es F → c = V
Paso 2. R3 se dispara porque c es V → d = V
Paso 3. R4 se dispara porque d es V → e = V
```
Resultado: se concluye que voy a trabajar, gano dinero y pago la renta. No se pudo determinar si estudio.

---

## Cómo usar el encadenamiento hacia ATRÁS

1. Escribe las reglas en el cuadro de texto.
2. Abre la pestaña **"Encadenamiento atrás (preguntas)"**.
3. Escribe la **meta** en el campo superior, por ejemplo `¿Pago la renta?` (también acepta `Pago la renta`, `No voy a trabajar` o varias metas unidas con «y»).
4. Pulsa **Iniciar** (o Enter) y responde **Sí / No / No sé** a lo que pregunte.

**Qué hace:** busca las reglas que concluyen la meta y convierte sus premisas en
submetas, de forma recursiva. Solo pregunta los datos que ninguna regla puede
deducir.

**Qué muestra:**
- La búsqueda paso a paso: `→` regla que se intenta, `submeta`, `❓` pregunta, `✓` éxito, `✕` fallo.
- El resultado: **SÍ / NO se puede demostrar**.
- Si se puede, la **cadena de razonamiento** desde los hechos hasta la meta.
- Si no se puede, intenta demostrar **lo contrario** y lo informa.

**Ejemplo** (meta `¿Pago la renta?`, respuestas: ¿Es de día? **Sí**, ¿Llueve? **No**):
```
→ Para probar e se intenta R4: d → e
    submeta: ¿d?
    → Para probar d se intenta R3: c → d
        submeta: ¿c?
        → Para probar c se intenta R1: a ∧ ¬b → c
            ❓ ¿Es de día? → Sí
            ❓ ¿Llueve? → No
...
SÍ se puede demostrar la meta.
  1. a es un hecho (tu respuesta).
  2. ¬b es un hecho (tu respuesta).
  3. c se concluye por R1 (a ∧ ¬b → c) ...
  4. d se concluye por R3 ...
  5. e se concluye por R4 ...
```

---

## Otras funciones

- **Analizar base (tablero):** muestra los átomos, las fórmulas y el resultado del tablero semántico (si la base es consistente o inconsistente).
- **Ver árbol (Plotly):** abre el árbol del tablero en el navegador.
- Cada vez que pulsas **Iniciar**, el programa vuelve a leer la base, así que puedes editar las reglas y repetir sin reiniciar.

---

## Limitaciones

- El encadenamiento solo usa reglas de la forma *literales unidos con «y» → literal*. Un «o» en las premisas se divide en varias reglas, y un «si y solo si» se convierte en dos implicaciones.
- Las reglas con «o» en la conclusión (`Si llueve entonces me mojo o uso paraguas`) no se usan para encadenar; el programa las lista con una advertencia. El tablero semántico sí las considera.
- No se usa la contrapositiva (de `a → b` no se deduce `¬b → ¬a`).
- Solo se pregunta por proposiciones que ninguna regla concluye. Lo que alguna regla puede deducir, el sistema lo deduce y no lo pregunta.
