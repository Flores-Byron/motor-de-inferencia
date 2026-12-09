"""
3er PARCIAL - Interfaz: tablero semántico (2do parcial) + encadenamiento con preguntas.
Ejecutar:  python main_3er_parcial.py
Requiere en esta carpeta: tablero_semantico.py (tu código del 2do parcial) y encadenamiento.py
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

from tablero_semantico import (TablaAtomos, analizar, separar_reglas, a_texto,
                               Tablero, figura_arbol, informe_texto)
from encadenamiento import extraer_base, adelante_interactivo, atras_interactivo

EJEMPLO = (
    "Si es de día y no llueve entonces voy a trabajar\n"
    "Si llueve entonces no voy a trabajar\n"
    "Si voy a trabajar entonces gano dinero\n"
    "Si gano dinero entonces pago la renta\n"
    "Si tengo tiempo entonces estudio"
)


class PanelPreguntas(ttk.Frame):
    """Pestaña estilo Akinator: muestra la pregunta y los botones Sí / No / No sé."""

    def __init__(self, parent, crear_sesion, con_meta=False, meta_defecto=""):
        super().__init__(parent)
        self.crear_sesion = crear_sesion  # f(meta) -> (generador, traza) o None
        self.con_meta = con_meta
        self.gen, self.traza, self.vistas = None, [], 0

        arriba = ttk.Frame(self)
        arriba.pack(fill="x", padx=6, pady=6)
        self.meta = None
        if con_meta:
            ttk.Label(arriba, text="Meta:").pack(side="left")
            self.meta = ttk.Entry(arriba, width=50)
            self.meta.pack(side="left", padx=6)
            self.meta.insert(0, meta_defecto)
            self.meta.bind("<Return>", lambda e: self.iniciar())
        ttk.Button(arriba, text="Iniciar / Reiniciar", command=self.iniciar).pack(side="left", padx=6)

        self.log = scrolledtext.ScrolledText(self, height=18, font=("Consolas", 10))
        self.log.pack(fill="both", expand=True, padx=6)

        self.lbl = ttk.Label(self, text="Pulsa «Iniciar» para comenzar.",
                             font=("Arial", 15, "bold"), wraplength=1100)
        self.lbl.pack(pady=8)
        fila = ttk.Frame(self)
        fila.pack(pady=(0, 10))
        self.botones = []
        for texto, valor in (("Sí", True), ("No", False), ("No sé", None)):
            b = ttk.Button(fila, text=texto, width=12, state="disabled",
                           command=lambda v=valor: self._avanzar(v))
            b.pack(side="left", padx=6)
            self.botones.append(b)

    def _estado_botones(self, activo):
        for b in self.botones:
            b.config(state="normal" if activo else "disabled")

    def _volcar(self):
        for linea in self.traza[self.vistas:]:
            self.log.insert("end", linea + "\n")
        self.vistas = len(self.traza)
        self.log.see("end")

    def iniciar(self):
        meta = None
        if self.con_meta:
            meta = self.meta.get().strip()
            if not meta:
                messagebox.showwarning("Meta vacía", "Escribe la meta que quieres demostrar.")
                return
        sesion = self.crear_sesion(meta)
        if sesion is None:
            return
        self.gen, self.traza = sesion
        self.vistas = 0
        self.log.delete("1.0", "end")
        self._avanzar(None, primero=True)

    def _avanzar(self, resp, primero=False):
        try:
            evento = next(self.gen) if primero else self.gen.send(resp)
        except StopIteration:
            evento = ("fin", "")
        except Exception as e:
            self._estado_botones(False)
            self._volcar()
            messagebox.showerror("Error", str(e))
            return
        self._volcar()
        if evento[0] == "pregunta":
            self.lbl.config(text=evento[1])
            self._estado_botones(True)
        else:
            self._estado_botones(False)
            self.lbl.config(text="Listo. Pulsa «Iniciar» para repetir.")
            if evento[1]:
                self.log.insert("end", "\n" + evento[1] + "\n")
                self.log.see("end")


class Aplicacion:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de reglas: tablero semántico y encadenamiento")
        self.root.geometry("1200x850")
        self.atomos = self.formulas = self.tablero = None
        self.hechos = self.reglas = self.ignoradas = None

        sup = ttk.Frame(root)
        sup.pack(fill="x", padx=10, pady=10)
        ttk.Label(sup, text="Base de conocimiento: escribe las reglas, una por línea "
                            "(los hechos los preguntará el sistema)").pack(anchor="w")
        self.entrada = scrolledtext.ScrolledText(sup, height=8)
        self.entrada.pack(fill="x")
        self.entrada.insert("1.0", EJEMPLO)

        botones = ttk.Frame(sup)
        botones.pack(pady=5)
        ttk.Button(botones, text="Analizar base (tablero)", command=self.analizar_base).pack(side="left", padx=4)
        ttk.Button(botones, text="Ver árbol (Plotly)", command=self.ver_arbol).pack(side="left", padx=4)

        nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True)
        self.t_atomos = self._pestana(nb, "Átomos")
        self.t_formulas = self._pestana(nb, "Fórmulas")
        self.t_tablero = self._pestana(nb, "Tablero")

        self.p_adelante = PanelPreguntas(nb, self._sesion_adelante)
        nb.add(self.p_adelante, text="Encadenamiento adelante (preguntas)")
        self.p_atras = PanelPreguntas(nb, self._sesion_atras, con_meta=True, meta_defecto="¿Pago la renta?")
        nb.add(self.p_atras, text="Encadenamiento atrás (preguntas)")

    def _pestana(self, nb, titulo):
        marco = ttk.Frame(nb)
        nb.add(marco, text=titulo)
        t = scrolledtext.ScrolledText(marco, font=("Consolas", 10))
        t.pack(fill="both", expand=True)
        return t

    @staticmethod
    def _poner(widget, texto):
        widget.delete("1.0", "end")
        widget.insert("end", texto)

    def _preparar(self):
        """Lee la base del cuadro de texto. Devuelve True si todo salió bien."""
        try:
            reglas_txt = separar_reglas(self.entrada.get("1.0", "end"))
            if not reglas_txt:
                raise ValueError("Escribe al menos una regla.")
            atomos = TablaAtomos()
            formulas = [analizar(r, atomos) for r in reglas_txt]
            tablero = Tablero(formulas)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return False
        self.atomos, self.formulas, self.tablero = atomos, formulas, tablero
        self.hechos, self.reglas, self.ignoradas = extraer_base(formulas)
        self._refrescar()
        return True

    def _refrescar(self):
        self._poner(self.t_atomos, "\n".join(f"{k} → {v}" for k, v in self.atomos.significado.items()))
        self._poner(self.t_formulas, "\n".join(f"R{i}: {a_texto(f)}" for i, f in enumerate(self.formulas, 1)))
        self._poner(self.t_tablero, informe_texto(self.atomos, self.tablero))

    def analizar_base(self):
        self._preparar()

    def ver_arbol(self):
        if self._preparar():
            figura_arbol(self.tablero).show()

    # --- sesiones de preguntas (cada "Iniciar" relee la base) -------------
    def _sesion_adelante(self, _meta):
        if not self._preparar():
            return None
        traza = []
        return adelante_interactivo(self.atomos.significado, self.hechos, self.reglas,
                                    self.ignoradas, traza), traza

    def _sesion_atras(self, meta):
        if not self._preparar():
            return None
        traza = []
        return atras_interactivo(meta, self.atomos, self.hechos, self.reglas,
                                 self.ignoradas, traza), traza


def main():
    root = tk.Tk()
    Aplicacion(root)
    root.mainloop()


if __name__ == "__main__":
    main()
