#PROGRAMA DE REGISTRO DE INCIDENCIAS
# Autores: Ale García, Fernanda Daniela; Aquino Salluca, Brian Antonio 
#           Condori Fernandez, Kiara Mireya; Villaca Romero, Diana Belen

import json
import tkinter as tk
from tkinter import ttk, messagebox
#CONSTANTES (prefijo g = global)
gUsuarios = { #clave y rol de cada usuario
    "jefe.lab": ("Jefe2026#Lab", "Jefe de Laboratorio"), "encargado.lab": ("Enc2026#Lab", "Encargado de Laboratorio")}
gListaEstados = ("Solucionado", "Obsearvación", "Espera")
gListaTipos = ("Equipo", "Red", "Incidencia Mayor")
gListaDiasMes = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31) #días de cada mes

gstArchivoInc = "incidencias.json" #incidencias guardadas
gstArchivoExcel = "HistorialIncidencias.xls" #historial para Excel
gstArchivoCont = "NOBORRAR_contInformes.txt" #número del próximo informe

#FUNCIONES DE VALIDACIÓN
def validarFecha(texto):
    """Valida el formato DD/MM/AAAA, con años bisiestos."""
    listaPartes = texto.split("/")
    if len(listaPartes) != 3 or len(listaPartes[2]) != 4:
        return False
    for parte in listaPartes:
        if not parte.isdigit():
            return False
    dia = int(listaPartes[0])
    mes = int(listaPartes[1])
    anio = int(listaPartes[2])
    if mes < 1 or mes > 12:
        return False
    diasMaximo = gListaDiasMes[mes - 1] #el mes 1 está en la posición 0
    if mes == 2 and anio % 4 == 0 and (anio % 100 != 0 or anio % 400 == 0): #año bisiesto
        diasMaximo = 29
    return 1 <= dia <= diasMaximo

def validarSemestre(texto):
    """Valida el formato AAAA-I o AAAA-II (Ejemplo: 2026-I)."""
    listaPartes = texto.split("-")
    if len(listaPartes) != 2:
        return False
    return len(listaPartes[0]) == 4 and listaPartes[0].isdigit() and listaPartes[1].upper() in ("I", "II")

def obtenerIniciales(nombres, apellidos):
    """Devuelve la primera letra de cada nombre y apellido en mayúscula."""
    iniciales = ""
    for palabra in (nombres + " " + apellidos).split(): #quitar los espacios repetidos
        iniciales += palabra[0].upper()
    return iniciales

#CLASES DE INCIDENCIAS (sin tkinter)

class clsIncidencia:
    """Clase base de toda incidencia."""
    mTipo = "Incidencia" #lo comparten todos los objetos
    mListaSubtipos = ("General",) #las clases hijas lo cambian

    def __init__(self, numero, semestre, fecha, ubicacion, responsable, subtipo, descripcion, estado="Espera"):
        self.__prNumero = numero #privado, no cambia desde afuera
        self.mSemestre = semestre
        self.mFecha = fecha
        self.mUbicacion = ubicacion
        self.mResponsable = responsable
        self.mSubtipo = subtipo
        self.mDescripcion = descripcion
        self.__prEstado = "Espera"
        self.mEstado = estado #pasa por el setter y se valida

    @property
    def mNumero(self): #permite leer incidencia.mNumero sin paréntesis
        return self.__prNumero

    @property
    def mEstado(self):
        return self.__prEstado
    
    @mEstado.setter
    def mEstado(self, valor):
        if valor not in gListaEstados:
            raise ValueError("Estado inválido")
        self.__prEstado = valor

    @classmethod
    def crearDesdeDiccionario(cls, datos):
        """Constructor alternativo: crea la incidencia con los datos del archivo."""
        return cls(int(datos["numero"]), datos["semestre"], datos["fecha"], datos["ubicacion"], datos["responsable"], datos["subtipo"], datos["descripcion"], datos["estado"])

    def convertirDiccionario(self):
        """Devuelve los datos en un dict para guardarlos en JSON."""
        return {"tipo": self.mTipo, "numero": self.mNumero, "semestre": self.mSemestre, "fecha": self.mFecha, "ubicacion": self.mUbicacion,
                "responsable": self.mResponsable, "subtipo": self.mSubtipo, "descripcion": self.mDescripcion, "estado": self.mEstado}

    def convertirFilaExcel(self):
        """Devuelve la fila del historial separada por tabulaciones."""
        listaDatos = [str(self.mNumero), self.mSemestre, self.mFecha, self.mUbicacion, self.mTipo, self.mSubtipo, self.mDescripcion, self.mEstado]
        return "\t".join(listaDatos) + "\n"

    def obtenerDetalle(self):
        """Texto con todos los datos (equivale a mostrar() del programa en C++)."""
        return (f"Nro               : {self.mNumero}\n"
                f"Semestre          : {self.mSemestre}\n"
                f"Fecha             : {self.mFecha}\n"
                f"Ubicación/Aula    : {self.mUbicacion}\n"
                f"Responsable       : {self.mResponsable}\n"
                f"Tipo              : {self.mTipo}\n"
                f"Subtipo           : {self.mSubtipo}\n"
                f"Descripción       : {self.mDescripcion}\n"
                f"Estado            : {self.mEstado}")

    def __str__(self): #resumen de la incidencia en una línea
        return (f"{self.mNumero}. {self.mFecha} | {self.mUbicacion} | "
                f"{self.mTipo} - {self.mSubtipo} | {self.mEstado}")

    def __eq__(self, otra): #dos incidencias son iguales si tienen el mismo número
        return self.mNumero == otra.mNumero

class clsIncidenciaEquipo(clsIncidencia): #hereda todo de clsIncidencia
    mTipo = "Equipo"
    mListaSubtipos = ("Workstation", "Monitor", "Mouse", "Teclado", "Software")

class clsIncidenciaRed(clsIncidencia):
    mTipo = "Red"
    mListaSubtipos = ("Lentitud",) #la red solo tiene este subtipo

gClases = {"Equipo": clsIncidenciaEquipo, "Red": clsIncidenciaRed} #tipo -> clase

#MODELO: LABORATORIO (lista dinámica + archivos)
class clsLaboratorio:
    """Guarda las incidencias en una lista (sin límite) y en archivos."""
    def __init__(self):
        self.mListaIncidencias = []
    @property
    def mTotal(self):
        return len(self.mListaIncidencias)
    
    @staticmethod
    def validarDatos(clase, datos):
        """Revisa los datos del formulario; avisa con raise si hay un error."""
        for campo, valor in datos.items():
            if valor.strip() == "":
                raise ValueError(f"El campo {campo} no puede quedar vacío.")
        if not validarSemestre(datos["Semestre"]):
            raise ValueError("Semestre inválido. Ejemplo: 2026-I o 2026-II.")
        if not validarFecha(datos["Fecha"]):
            raise ValueError("Fecha inválida, use el formato DD/MM/AAAA.")
        if datos["Subtipo"] not in clase.mListaSubtipos:
            raise ValueError("Subtipo inválido.")

    def agregarIncidencia(self, clase, datos):
        """Crea la incidencia con número correlativo y la agrega a la lista."""
        clsLaboratorio.validarDatos(clase, datos)
        incidencia = clase(self.mTotal + 1, datos["Semestre"].strip().upper(), datos["Fecha"].strip(), datos["Ubicación/Aula"].strip(), datos["Responsable"].strip(), datos["Subtipo"], datos["Descripción"].strip())
        self.mListaIncidencias.append(incidencia)

    def buscarIncidencia(self, numero):
        for incidencia in self.mListaIncidencias:
            if incidencia.mNumero == numero:
                return incidencia
        return None

    def cambiarEstado(self, numero, estado):
        """Devuelve la tupla (exito, mensaje)."""
        incidencia = self.buscarIncidencia(numero)
        if incidencia is None:
            return False, "Incidencia no encontrada."
        try:
            incidencia.mEstado = estado #setter, puede dar error
        except ValueError:
            return False, "Estado inválido."
        return True, "Estado actualizado correctamente."

    def cargarIncidencias(self):
        """Lee incidencias.json; devuelve la tupla (exito, mensaje)."""
        try:
            with open(gstArchivoInc, "r", encoding="utf-8") as archivo:
                listaDatos = json.load(archivo) #diccionarios
        except FileNotFoundError: #no hay nada que cargar
            return True, ""
        except ValueError: #archivo dañado
            return False, "El archivo de incidencias está dañado. Se empieza vacío."
        try:
            for datos in listaDatos:
                clase = gClases[datos["tipo"]] #equipo o red
                self.mListaIncidencias.append(clase.crearDesdeDiccionario(datos))
        except KeyError: #falta algún dato
            self.mListaIncidencias = []
            return False, "El archivo de incidencias está incompleto. Se empieza vacío."
        except ValueError: #número o estado inválido
            self.mListaIncidencias = []
            return False, "El archivo de incidencias está incompleto. Se empieza vacío."
        return True, ""

    def guardarIncidencias(self):
        """Guarda las incidencias en JSON y el historial en Excel."""
        try:
            with open(gstArchivoInc, "w", encoding="utf-8") as archivo:
                json.dump([incidencia.convertirDiccionario() for incidencia in self.mListaIncidencias], archivo, ensure_ascii=False, indent=2)
            with open(gstArchivoExcel, "w", encoding="utf-8") as archivo:
                archivo.write("N°\tSemestre\tFecha\tUbicacion/Aula\tTipo\tSubtipo\tDescripcion\tEstado\n")
                for incidencia in self.mListaIncidencias:
                    archivo.write(incidencia.convertirFilaExcel())
        except PermissionError: #pasa si el Excel está abierto
            return False, "No se pudo guardar. Cierre el archivo Excel e intente de nuevo."
        except OSError:
            return False, "No se pudo guardar el archivo de incidencias."
        return True, ""

#INFORME DE INCIDENCIA MAYOR(sin tkinter)
class clsInforme:
    """Genera el informe .doc de una incidencia mayor."""
    mListaCampos = ("Semestre", "Apellidos", "Nombres", "Cargo", "Laboratorio", "Aula", "Fecha", "Equipo", "Marca", "Modelo", "Número de Serie")

    @staticmethod
    def obtenerContador():
        """Lee el número del próximo informe; si no hay archivo, es el 1."""
        try:
            with open(gstArchivoCont, "r", encoding="utf-8") as archivo:
                return int(archivo.read().strip())
        except FileNotFoundError: #primer informe
            return 1
        except ValueError: #el archivo no tiene un número
            return 1

    @staticmethod
    def guardarContador(contador):
        """Guarda el siguiente número para que no se pierda al cerrar."""
        with open(gstArchivoCont, "w", encoding="utf-8") as archivo:
            archivo.write(str(contador))

    @staticmethod
    def validarDatos(datos):
        for campo, valor in datos.items():
            if valor.strip() == "":
                raise ValueError(f"El campo {campo} no puede quedar vacío.")
        if not validarSemestre(datos["Semestre"]):
            raise ValueError("Semestre inválido. Ejemplo: 2026-I o 2026-II.")

    @staticmethod
    def generarInforme(datos):
        """Crea el documento y devuelve su nombre."""
        clsInforme.validarDatos(datos)
        datosLimpios = {}
        for campo, valor in datos.items():
            datosLimpios[campo] = valor.strip()
        datosLimpios["Semestre"] = datosLimpios["Semestre"].upper()
        numero = clsInforme.obtenerContador()
        iniciales = obtenerIniciales(datosLimpios["Nombres"], datosLimpios["Apellidos"])
        codigo = f"{numero:02d}" #01, 02 ... 10, 11
        nombreArchivo = f"InformeNro{codigo}_{datosLimpios['Semestre']}-{iniciales}_EPIS-FAING-UPT.doc"
        ubicacionLab = f"Laboratorio {datosLimpios['Laboratorio']}, {datosLimpios['Aula']}"
       #Encabezado
        with open(nombreArchivo, "w", encoding="utf-8") as archivo:
            archivo.write(f"INFORME N°{codigo}-{datosLimpios['Semestre']}-{iniciales}/EPIS/FAING/UPT\n\n")
            archivo.write("A\t:\tIng. Elard Ricardo Rodriguez Marca\n")
            archivo.write("\t\tDirector de la Escuela Profesional de Ingeniería de Sistemas\n\n")
            archivo.write(f"DE\t:\t{datosLimpios['Nombres']} {datosLimpios['Apellidos']}\n")
            archivo.write(f"\t\t{datosLimpios['Cargo']}\n\n")
            archivo.write("ASUNTO:\tReporte de Incidencia - Falla de Máquina "
                    f"(Laboratorio {datosLimpios['Laboratorio']})\n\n")
            archivo.write(f"FECHA\t:\t{datosLimpios['Fecha']}\n\n\n\n")
            #Cuerpo
            archivo.write("Es grato dirigirme a usted para saludarle cordialmente y, a la vez, informarle sobre una incidencia detectada con una de las máquinas "
                    f"del {ubicacionLab}.\n\n")
            archivo.write(datosLimpios["Descripción"] + "\n\n")
            archivo.write("Finalmente, se recomienda derivar la máquina al área técnica correspondiente para su evaluación y determinar si procede su "
                    "reparación o reemplazo, con el fin de garantizar la operatividad adecuada del laboratorio.\n\n")
            #Datos
            archivo.write(f"Ubicación : {ubicacionLab}\n")
            archivo.write(f"Equipo    : {datosLimpios['Equipo']}\n")
            archivo.write(f"Marca     : {datosLimpios['Marca']}\n")
            archivo.write(f"Modelo    : {datosLimpios['Modelo']}\n")
            archivo.write(f"Serie     : {datosLimpios['Número de Serie']}\n" + "\n" * 4)
            #Adjunto
            archivo.write("Adjunto:\n\n")
            archivo.write("Evidencias del Equipo:" + "\n" * 20)
            archivo.write("Detalles:" + "\n" * 10)
            archivo.write(f"   Serie/Dimensión:\n   {datosLimpios['Número de Serie']}\n")
            archivo.write(f"   Marca:\n   {datosLimpios['Marca']}\n")
            archivo.write(f"   Modelo:\n   {datosLimpios['Modelo']}\n")
            #Firma
            archivo.write("\n" * 6)
            archivo.write("\t" * 6 + "____________________________________\n")
            archivo.write("\t" * 6 + datosLimpios["Nombres"] + "\n")
            archivo.write("\t" * 6 + datosLimpios["Cargo"] + "\n")

        clsInforme.guardarContador(numero + 1)
        return nombreArchivo

#VENTANAS HIJAS
class clsDialogoTipo(tk.Toplevel):
    """Pregunta el tipo de incidencia: Equipo, Red o Incidencia Mayor."""
    def __init__(self, padre, rol):
        super().__init__(padre)
        self.title("Tipo de incidencia")
        self.mResultado = None #None si se cancela
        self.mTipo = tk.StringVar(value=gListaTipos[0])
        frmMarco = ttk.Frame(self, padding=15)
        frmMarco.pack()
        ttk.Label(frmMarco, text="Tipo de incidencia:").pack(anchor="w")
        for tipo in gListaTipos: #un Radiobutton por tipo
            if tipo == "Incidencia Mayor" and rol != "Jefe de Laboratorio": #solo el jefe genera informes
                continue
            ttk.Radiobutton(frmMarco, text=tipo, value=tipo, variable=self.mTipo).pack(anchor="w", pady=2)
        ttk.Button(frmMarco, text="Aceptar", command=self.aceptarTipo).pack(side="left", pady=10)
        ttk.Button(frmMarco, text="Cancelar", command=self.destroy).pack(side="right", pady=10)
        self.bind("<Return>", lambda evento: self.aceptarTipo())
        self.bind("<Escape>", lambda evento: self.destroy())
        self.transient(padre) #queda encima del padre
        self.grab_set() #bloquea al padre

    def aceptarTipo(self):
        self.mResultado = self.mTipo.get()
        self.destroy()

class clsDialogoIncidencia(tk.Toplevel):
    """Formulario para registrar una incidencia de Equipo o Red."""
    def __init__(self, padre, clase):
        super().__init__(padre)
        self.title(f"Registrar incidencia - {clase.mTipo}")
        self.mClase = clase
        self.mResultado = None
        self.mEntradas = {} #nombre del campo -> widget
        listaCampos = ("Semestre", "Fecha", "Ubicación/Aula", "Responsable")
        listaAyudas = ("Ejemplo: 2026-I", "DD/MM/AAAA", "", "")
        for fila, campo in enumerate(listaCampos):
            ttk.Label(self, text=campo + ":").grid(row=fila, column=0, sticky="w", padx=10, pady=4)
            txtCampo = ttk.Entry(self, width=32)
            txtCampo.grid(row=fila, column=1, padx=10, pady=4)
            ttk.Label(self, text=listaAyudas[fila], foreground="gray").grid(row=fila, column=2, sticky="w", padx=10)
            self.mEntradas[campo] = txtCampo
        ttk.Label(self, text="Subtipo:").grid(row=4, column=0, sticky="w", padx=10, pady=4)
        self.cmbSubtipo = ttk.Combobox(self, values=list(clase.mListaSubtipos), state="readonly", width=29)
        self.cmbSubtipo.current(0)
        self.cmbSubtipo.grid(row=4, column=1, padx=10, pady=4)
        ttk.Label(self, text="Descripción:").grid(row=5, column=0, sticky="w", padx=10, pady=4)
        self.txtDescripcion = ttk.Entry(self, width=32)
        self.txtDescripcion.grid(row=5, column=1, padx=10, pady=4)
        ttk.Button(self, text="Guardar", command=self.guardarIncidencia).grid(row=6, column=0, pady=10)
        ttk.Button(self, text="Cancelar", command=self.destroy).grid(row=6, column=1, pady=10)
        self.mEntradas["Semestre"].focus()
        self.bind("<Return>", lambda evento: self.guardarIncidencia())
        self.bind("<Escape>", lambda evento: self.destroy())
        self.transient(padre)
        self.grab_set()

    def guardarIncidencia(self):
        datos = {}
        for campo, txtCampo in self.mEntradas.items():
            datos[campo] = txtCampo.get()
        datos["Subtipo"] = self.cmbSubtipo.get()
        datos["Descripción"] = self.txtDescripcion.get()
        try:
            clsLaboratorio.validarDatos(self.mClase, datos) #el modelo valida
        except ValueError as error:
            messagebox.showwarning("Aviso", str(error), parent=self)
            return #el formulario sigue abierto para corregir
        self.mResultado = datos
        self.destroy()

class clsDialogoEstado(tk.Toplevel):
    """Elige el nuevo estado de una incidencia."""
    def __init__(self, padre, incidencia):
        super().__init__(padre)
        self.title(f"Cambiar estado - Nro {incidencia.mNumero}")
        self.mResultado = None
        self.mEstado = tk.StringVar(value=incidencia.mEstado) #marca el estado actual
        frmMarco = ttk.Frame(self, padding=15)
        frmMarco.pack()
        ttk.Label(frmMarco, text=str(incidencia)).pack(anchor="w", pady=5)
        ttk.Label(frmMarco, text="Nuevo estado:").pack(anchor="w")
        for estado in gListaEstados:
            ttk.Radiobutton(frmMarco, text=estado, value=estado, variable=self.mEstado).pack(anchor="w", pady=2)
        ttk.Button(frmMarco, text="Aceptar", command=self.aceptarEstado).pack(side="left", pady=10)
        ttk.Button(frmMarco, text="Cancelar", command=self.destroy).pack(side="right", pady=10)
        self.bind("<Escape>", lambda evento: self.destroy())
        self.transient(padre)
        self.grab_set()

    def aceptarEstado(self):
        self.mResultado = self.mEstado.get()
        self.destroy()

class clsDialogoInforme(tk.Toplevel):
    """Formulario para generar el informe de una incidencia mayor."""
    def __init__(self, padre):
        super().__init__(padre)
        self.title("Generar informe - Incidencia Mayor")
        self.mResultado = None #nombre del archivo creado
        self.mEntradas = {}
        ttk.Label(self, text="GENERAR INFORME").grid(row=0, column=0, columnspan=2, pady=8)
        for fila, campo in enumerate(clsInforme.mListaCampos, 1): #las filas empiezan en 1
            ttk.Label(self, text=campo + ":").grid(row=fila, column=0, sticky="w", padx=10, pady=3)
            txtCampo = ttk.Entry(self, width=40)
            txtCampo.grid(row=fila, column=1, padx=10, pady=3)
            self.mEntradas[campo] = txtCampo
        filaFinal = len(clsInforme.mListaCampos) + 1
        ttk.Label(self, text="Descripción:").grid(row=filaFinal, column=0, sticky="nw", padx=10, pady=3)
        self.txtDescripcion = tk.Text(self, height=5, width=40) #varias líneas
        self.txtDescripcion.grid(row=filaFinal, column=1, padx=10, pady=3)
        ttk.Button(self, text="Generar", command=self.generarInforme).grid(row=filaFinal + 1, column=0, pady=10)
        ttk.Button(self, text="Cancelar", command=self.destroy).grid(row=filaFinal + 1, column=1, pady=10)
        self.mEntradas["Semestre"].focus()
        self.bind("<Escape>", lambda evento: self.destroy())
        self.transient(padre)
        self.grab_set()

    def generarInforme(self):
        datos = {}
        for campo, txtCampo in self.mEntradas.items():
            datos[campo] = txtCampo.get()
        datos["Descripción"] = self.txtDescripcion.get("1.0", "end") #Text se lee distinto
        try:
            self.mResultado = clsInforme.generarInforme(datos)
        except ValueError as error:
            messagebox.showwarning("Aviso", str(error), parent=self)
            return
        except OSError:
            messagebox.showerror("Error", "Error al crear el documento.", parent=self)
            return
        self.destroy()

#VENTANA PRINCIPAL
class clsAplicacion(tk.Tk):
    """Ventana única: primero el login y luego el sistema de incidencias."""
    def __init__(self):
        super().__init__()
        self.title("Sistema de Incidencias - Laboratorio")
        self.mLab = clsLaboratorio() #la vista usa al modelo
        self.mRol = ""
        self.crearLogin()

    def crearLogin(self):
        self.mUsuario = tk.StringVar()
        self.mClave = tk.StringVar()
        self.frmLogin = ttk.Frame(self, padding=20)
        self.frmLogin.pack()
        ttk.Label(self.frmLogin, text="SISTEMA DE INCIDENCIAS - LABORATORIO").pack(pady=10)
        ttk.Label(self.frmLogin, text="Usuario:").pack(anchor="w")
        txtUsuario = ttk.Entry(self.frmLogin, textvariable=self.mUsuario, width=30)
        txtUsuario.pack(fill="x")
        txtUsuario.focus()
        txtUsuario.bind("<Return>", lambda evento: self.validarLogin())
        ttk.Label(self.frmLogin, text="Contraseña:").pack(anchor="w")
        txtClave = ttk.Entry(self.frmLogin, textvariable=self.mClave, show="*")
        txtClave.pack(fill="x")
        txtClave.bind("<Return>", lambda evento: self.validarLogin())
        self.lblAvisoLogin = ttk.Label(self.frmLogin, text="")
        self.lblAvisoLogin.pack(pady=5)
        ttk.Button(self.frmLogin, text="Ingresar", command=self.validarLogin).pack(side="left", expand=True)
        ttk.Button(self.frmLogin, text="Salir", command=self.destroy).pack(side="right", expand=True)

    def validarLogin(self):
        usuario = self.mUsuario.get().strip()
        clave = self.mClave.get()
        if usuario == "" or clave == "":
            self.lblAvisoLogin.config(text="ERROR. No puede dejar campos vacíos.", foreground="red")
            return
        datosUsuario = gUsuarios.get(usuario) #da None si el usuario no existe
        if datosUsuario is None or datosUsuario[0] != clave: #[0] es la clave y [1] el rol
            self.lblAvisoLogin.config(text="Usuario o contraseña incorrectos.", foreground="red")
            self.mClave.set("")
            return
        self.mRol = datosUsuario[1]
        self.frmLogin.destroy() #quita el login y muestra el sistema
        messagebox.showinfo("Bienvenido", f"Bienvenido(a), {self.mRol}.")
        self.crearPrincipal()

#MENÚ PRINCIPAL
    def crearPrincipal(self):
        self.geometry("1100x560") #tamaño fijo para que la tabla tenga espacio
        frmMarco = ttk.Frame(self, padding=10)
        frmMarco.pack(fill="both", expand=True)
        frmMarco.columnconfigure(1, weight=1) #la lista usa el espacio libre
        frmMarco.rowconfigure(3, weight=1)

        #encabezado: usuario a la izquierda y rol a la derecha
        frmEncabezado = ttk.Frame(frmMarco)
        frmEncabezado.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Label(frmEncabezado, text=f"Usuario activo: {self.mUsuario.get().strip()}").pack(side="left")
        ttk.Label(frmEncabezado, text=f"Rol: {self.mRol}").pack(side="right")
        tk.Frame(frmMarco, height=2, bg="#c8c8c8").grid(row=1, column=0, columnspan=2, sticky="ew", pady=8) #línea gris que se estira con la ventana
        ttk.Label(frmMarco, text="SISTEMA DE REGISTRO DE INCIDENCIAS").grid(row=2, column=0, columnspan=2, pady=10)

        #apartado de opciones
        frmOpciones = ttk.Frame(frmMarco, padding=10)
        frmOpciones.grid(row=3, column=0, sticky="nw")
        ttk.Label(frmOpciones, text="OPCIONES").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Button(frmOpciones, text="Registrar incidencia", command=self.registrarIncidencia).grid(row=1, column=0, sticky="ew", pady=3)
        ttk.Button(frmOpciones, text="Listar incidencias", command=self.listarIncidencias).grid(row=2, column=0, sticky="ew", pady=3)
        ttk.Button(frmOpciones, text="Cambiar estado", command=self.cambiarEstado).grid(row=3, column=0, sticky="ew", pady=3)
        ttk.Label(frmOpciones, text="Número de incidencia:").grid(row=4, column=0, sticky="w", pady=5)
        self.mNumero = tk.StringVar()
        txtNumero = ttk.Entry(frmOpciones, textvariable=self.mNumero, width=10)
        txtNumero.grid(row=5, column=0, sticky="ew")
        txtNumero.bind("<Return>", lambda evento: self.buscarIncidencia())
        ttk.Button(frmOpciones, text="Buscar incidencia", command=self.buscarIncidencia).grid(row=6, column=0, sticky="ew", pady=3)
        ttk.Label(frmOpciones, text="Elija una fila de la lista\no escriba su número.").grid(row=7, column=0, sticky="w", pady=5)

        #apartado de incidencias registradas
        frmLista = ttk.Frame(frmMarco, padding=10)
        frmLista.grid(row=3, column=1, sticky="nsew")
        frmLista.columnconfigure(0, weight=1)
        ttk.Label(frmLista, text="INCIDENCIAS REGISTRADAS").grid(row=0, column=0, sticky="w", pady=5)
        frmLista.rowconfigure(1, weight=1)
        self.frmTabla = tk.Frame(frmLista, bg="white") #fondo blanco de la tabla
        self.frmTabla.grid(row=1, column=0, sticky="nsew")
        listaTitulos = ("N°", "Fecha", "Ubicación", "Tipo", "Subtipo", "Estado")
        listaAnchos = (4, 12, 26, 10, 12, 12) #ancho mínimo de cada columna
        for columna in range(len(listaTitulos)): #el grid alinea cada título con sus datos
            tk.Label(self.frmTabla, text=listaTitulos[columna], width=listaAnchos[columna], bg="#e5e5e5", anchor="w", padx=8, pady=3).grid(row=0, column=columna, sticky="ew")
        self.frmTabla.columnconfigure(5, weight=1) #la última columna llega al borde
        self.mListaFilas = [] #Labels de cada fila, para pintarlas
        self.mFilaElegida = -1 #-1 = ninguna fila elegida
        self.lblAviso = ttk.Label(frmLista, text="")
        self.lblAviso.grid(row=2, column=0, sticky="w", pady=5)

        ttk.Button(frmMarco, text="Salir", command=self.salirSistema).grid(row=4, column=1, sticky="e") #esquina inferior derecha

        exito, mensaje = self.mLab.cargarIncidencias() #recupera lo guardado en ejecuciones anteriores
        if not exito:
            messagebox.showwarning("Aviso", mensaje)
        self.guardarDatos() #crea o actualiza el Excel al iniciar
        self.listarIncidencias()

    def guardarDatos(self):
        exito, mensaje = self.mLab.guardarIncidencias()
        if not exito:
            messagebox.showerror("Error", mensaje)

    def obtenerNumero(self):
        """Devuelve el número escrito o el de la fila elegida; None si no hay."""
        texto = self.mNumero.get().strip()
        if texto == "":
            if self.mFilaElegida != -1:
                return self.mLab.mListaIncidencias[self.mFilaElegida].mNumero
            messagebox.showwarning("Aviso", "Ingrese el número de incidencia o elija una de la lista.")
            return None
        if not texto.isdigit():
            messagebox.showwarning("Aviso", "ERROR. Debe ingresar un número.")
            return None
        return int(texto)

#OPCIONES
    def registrarIncidencia(self):
        dlgTipo = clsDialogoTipo(self, self.mRol) #el rol decide las opciones
        self.wait_window(dlgTipo) #espera a que se cierre
        if dlgTipo.mResultado is None:
            return
        if dlgTipo.mResultado == "Incidencia Mayor":
            self.generarInforme()
            return
        clase = gClases[dlgTipo.mResultado]
        dlgIncidencia = clsDialogoIncidencia(self, clase)
        self.wait_window(dlgIncidencia)
        if dlgIncidencia.mResultado is not None: #None = Cancelar
            self.mLab.agregarIncidencia(clase, dlgIncidencia.mResultado)
            self.guardarDatos()
            self.listarIncidencias()
            messagebox.showinfo("Registro", "Incidencia registrada correctamente.")

    def generarInforme(self):
        dlgInforme = clsDialogoInforme(self)
        self.wait_window(dlgInforme)
        if dlgInforme.mResultado is not None:
            messagebox.showinfo("Informe", "INFORME GENERADO CORRECTAMENTE\n\n" + f"Nombre del archivo:\n{dlgInforme.mResultado}")

    def listarIncidencias(self):
        for listaCeldas in self.mListaFilas: #borra las filas anteriores, los títulos quedan
            for lblCelda in listaCeldas:
                lblCelda.destroy()
        self.mListaFilas = []
        self.mFilaElegida = -1
        fila = 0
        for incidencia in self.mLab.mListaIncidencias:
            listaDatos = (str(incidencia.mNumero), incidencia.mFecha, incidencia.mUbicacion, incidencia.mTipo, incidencia.mSubtipo, incidencia.mEstado)
            listaCeldas = []
            for columna in range(len(listaDatos)):
                lblCelda = tk.Label(self.frmTabla, text=listaDatos[columna], bg="white", anchor="w", padx=8, pady=2)
                lblCelda.grid(row=fila + 1, column=columna, sticky="ew")
                lblCelda.bind("<Button-1>", lambda evento, fila=fila: self.seleccionarFila(fila))
                lblCelda.bind("<Double-Button-1>", self.verDetalle)
                listaCeldas.append(lblCelda)
            self.mListaFilas.append(listaCeldas)
            fila = fila + 1
        if self.mLab.mTotal == 0:
            self.lblAviso.config(text="No existen incidencias registradas.")
        else:
            self.lblAviso.config(text=f"Total de incidencias: {self.mLab.mTotal}   (doble clic en una fila: ver detalle)")

    def seleccionarFila(self, fila):
        """Pinta de azul toda la fila elegida y las demás de blanco."""
        self.mFilaElegida = fila
        for indice in range(len(self.mListaFilas)):
            for lblCelda in self.mListaFilas[indice]:
                if indice == fila:
                    lblCelda.config(bg="#0078d7", foreground="white")
                else:
                    lblCelda.config(bg="white", foreground="black")

    def verDetalle(self, evento):
        if self.mFilaElegida != -1:
            incidencia = self.mLab.mListaIncidencias[self.mFilaElegida]
            self.mostrarDetalle(incidencia)

    def mostrarDetalle(self, incidencia):
        """Ventana con el detalle; el grid alinea los dos puntos."""
        dlgDetalle = tk.Toplevel(self)
        dlgDetalle.title(f"Incidencia Nro {incidencia.mNumero}")
        frmMarco = ttk.Frame(dlgDetalle, padding=15)
        frmMarco.pack()
        fila = 0
        for linea in incidencia.obtenerDetalle().split("\n"):
            campo, valor = linea.split(":", 1) #corta solo en el primer ":"
            ttk.Label(frmMarco, text=campo.strip()).grid(row=fila, column=0, sticky="w", padx=5)
            ttk.Label(frmMarco, text=": " + valor.strip()).grid(row=fila, column=1, sticky="w")
            fila = fila + 1
        ttk.Button(frmMarco, text="Aceptar", command=dlgDetalle.destroy).grid(row=fila, column=1, sticky="e", pady=10)
        dlgDetalle.bind("<Return>", lambda evento: dlgDetalle.destroy())
        dlgDetalle.bind("<Escape>", lambda evento: dlgDetalle.destroy())
        dlgDetalle.transient(self) #queda encima de la ventana principal
        dlgDetalle.grab_set()

    def buscarIncidencia(self):
        if self.mLab.mTotal == 0:
            messagebox.showinfo("Buscar", "No existen incidencias registradas.")
            return
        numero = self.obtenerNumero()
        if numero is None:
            return
        incidencia = self.mLab.buscarIncidencia(numero)
        if incidencia is None:
            messagebox.showinfo("Buscar", "Incidencia no encontrada.")
        else:
            self.mostrarDetalle(incidencia)

    def cambiarEstado(self):
        if self.mLab.mTotal == 0:
            messagebox.showinfo("Cambiar estado", "No existen incidencias registradas.")
            return
        numero = self.obtenerNumero()
        if numero is None:
            return
        incidencia = self.mLab.buscarIncidencia(numero)
        if incidencia is None:
            messagebox.showinfo("Cambiar estado", "Incidencia no encontrada.")
            return
        dlgEstado = clsDialogoEstado(self, incidencia)
        self.wait_window(dlgEstado)
        if dlgEstado.mResultado is None:
            return
        exito, mensaje = self.mLab.cambiarEstado(numero, dlgEstado.mResultado) #recibe la tupla
        if exito:
            self.guardarDatos()
            self.listarIncidencias()
        messagebox.showinfo("Cambiar estado", mensaje)

    def salirSistema(self):
        if messagebox.askyesno("Salir", "¿Desea salir del sistema?"):
            self.guardarDatos() #guarda antes de cerrar, igual que en C++
            self.destroy()

#PROGRAMA PRINCIPAL
clsAplicacion().mainloop()