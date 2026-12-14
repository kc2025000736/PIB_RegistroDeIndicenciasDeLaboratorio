#SISTEMA DE REGISTRO DE INCIDENCIAS - ENTREGABLE 02
USUARIOS = { #clave y rol de cada usuario
    "jefe.lab": ("Jefe2026#Lab", "Jefe de Laboratorio"),
    "encargado.lab": ("Enc2026#Lab", "Encargado de Laboratorio"),
}
SUBTIPOS = ("Workstation", "Monitor", "Mouse", "Teclado", "Software")
ESTADOS = ("Solucionado", "Observación", "Espera")
TIPOS = ("Equipo", "Red")
DIAS_MES = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31) #días de cada mes

#FUNCIONES DE ENTRADA
def leer_texto(mensaje):
    """Pide un texto y no permite dejarlo vacío."""
    texto = input(mensaje).strip()
    while texto == "":
        print("ERROR. No puede dejar el campo vacío.")
        texto = input(mensaje).strip()
    return texto

def leer_entero(mensaje):
    """Pide un entero y no permite letras."""
    texto = input(mensaje).strip()
    while not texto.isdigit():
        print("ERROR. Debe ingresar un número.")
        texto = input(mensaje).strip()
    return int(texto) #se pasa a número


def leer_opcion(mensaje, minimo, maximo):
    """Pide un entero dentro de un rango."""
    opcion = leer_entero(mensaje)
    while opcion < minimo or opcion > maximo:
        print(f"ERROR. Ingrese una opción del {minimo} al {maximo}.")
        opcion = leer_entero(mensaje)
    return opcion

#CLASES
class Incidencia:
    """Clase base de toda incidencia."""
    tipo = "Incidencia" #lo comparten todos los objetos

    def __init__(self, numero, fecha, ubicacion, responsable, subtipo, descripcion):
        self.__numero = numero #privado, no cambia desde afuera
        self.fecha = fecha
        self.ubicacion = ubicacion
        self.responsable = responsable
        self.subtipo = subtipo
        self.descripcion = descripcion
        self.__estado = "Espera"

    @property
    def numero(self): #permite leer inc.numero sin paréntesis
        return self.__numero

    @property
    def estado(self):
        return self.__estado

    @estado.setter
    def estado(self, valor): #se ejecuta al hacer inc.estado = "..."
        if valor not in ESTADOS:
            raise ValueError("Estado inválido")
        self.__estado = valor

    @staticmethod
    def fecha_valida(texto): #no usa self, solo revisa el texto
        """Valida el formato DD/MM/AAAA, con años bisiestos."""
        partes = texto.split("/") #"20/11/2026" -> ["20", "11", "2026"]
        if len(partes) != 3 or len(partes[2]) != 4:
            return False
        for p in partes:
            if not p.isdigit():
                return False
        d, m, a = int(partes[0]), int(partes[1]), int(partes[2])
        if m < 1 or m > 12:
            return False
        maximo = DIAS_MES[m - 1] #el mes 1 está en la posición 0
        if m == 2 and a % 4 == 0 and (a % 100 != 0 or a % 400 == 0): #año bisiesto
            maximo = 29
        return 1 <= d <= maximo

    @staticmethod
    def pedir_subtipo():
        return "General" #las clases hijas lo cambian

    def mostrar(self):
        print("\n=========================================")
        print(f"Nro            : {self.numero}")
        print(f"Fecha          : {self.fecha}")
        print(f"Ubicación/Aula : {self.ubicacion}")
        print(f"Responsable    : {self.responsable}")
        print(f"Tipo           : {self.tipo}")
        print(f"Subtipo        : {self.subtipo}")
        print(f"Descripción    : {self.descripcion}")
        print(f"Estado         : {self.estado}")

    def __str__(self): #es lo que sale al hacer print(inc)
        return (f"{self.numero:<5}{self.fecha:<12}{self.ubicacion:<10}" #<5 ocupa 5 espacios alineado a la izquierda
                f"{self.tipo:<9}{self.subtipo:<13}{self.estado}")

    def __eq__(self, otra): #define cuándo dos incidencias son iguales (==)
        return self.numero == otra.numero

class IncidenciaEquipo(Incidencia): #hereda todo de Incidencia
    tipo = "Equipo"

    @staticmethod
    def pedir_subtipo(): #cambia el de la clase base
        print("\n1. Workstation  2. Monitor  3. Mouse")
        print("4. Teclado      5. Software")
        opcion = leer_opcion("Subtipo: ", 1, 5)
        return SUBTIPOS[opcion - 1] #la opción 1 está en la posición 0

class IncidenciaRed(Incidencia):
    tipo = "Red"

    @staticmethod
    def pedir_subtipo():
        return "Lentitud"

class Laboratorio:
    """Guarda las incidencias."""

    def __init__(self):
        self.incidencias = []

    @property
    def total(self):
        return len(self.incidencias)

    def agregar(self, clase, fecha, ubicacion, responsable, subtipo, descripcion):
        incidencia = clase(self.total + 1, fecha, ubicacion, responsable, subtipo, descripcion) #el número es total + 1, clase puede ser Equipo o Red
        self.incidencias.append(incidencia)

    def buscar(self, numero):
        for inc in self.incidencias:
            if inc.numero == numero:
                return inc
        return None

    def cambiar_estado(self, numero, estado):
        """Devuelve la tupla (exito, mensaje)."""
        inc = self.buscar(numero)
        if inc is None:
            return False, "Incidencia no encontrada."
        try:
            inc.estado = estado #aquí actúa el setter y puede dar error
        except ValueError:
            return False, "Estado inválido."
        return True, "Estado actualizado correctamente."

    def matriz_resumen(self):
        """Matriz con tipos en las filas y estados en las columnas."""
        matriz = [[0] * len(ESTADOS) for _ in TIPOS] #tabla de ceros de 2 filas por 3 columnas
        for inc in self.incidencias:
            matriz[TIPOS.index(inc.tipo)][ESTADOS.index(inc.estado)] += 1 #index da la posición en la tupla
        return matriz

    def conteo_subtipos(self):
        conteo = {}
        for inc in self.incidencias:
            conteo[inc.subtipo] = conteo.get(inc.subtipo, 0) + 1 #get da 0 si todavía no existe
        return conteo

#FUNCIONES DE MENÚ
def iniciar_sesion():
    """Repite el login hasta que sea correcto y devuelve el rol."""
    while True:
        print("\n===== SISTEMA DE INCIDENCIAS - LABORATORIO =====")
        user = input("Usuario: ")
        clave = input("Contraseña: ")
        datos = USUARIOS.get(user) #da None si el usuario no existe
        if datos is not None and datos[0] == clave: #datos[0] es la clave y datos[1] el rol
            return datos[1]
        print("\nUsuario o contraseña incorrectos.")

def mostrar_menu(rol):
    print("\n===== SISTEMA DE REGISTRO DE INCIDENCIAS =====")
    print("Usuario activo:", rol)
    print("1. Registrar incidencia\n2. Listar incidencias")
    print("3. Buscar incidencia\n4. Cambiar estado")
    print("5. Resumen por tipo y estado\n0. Salir")

def registrar_incidencia(lab):
    print("\n1. Equipo  2. Red")
    tipo = leer_opcion("Tipo de incidencia: ", 1, 2)
    clase = IncidenciaEquipo if tipo == 1 else IncidenciaRed #elige qué clase usar
    fecha = input("\nFecha (DD/MM/AAAA): ").strip()
    while not Incidencia.fecha_valida(fecha):
        print("ERROR. Fecha inválida, use el formato DD/MM/AAAA.")
        fecha = input("Fecha (DD/MM/AAAA): ").strip()
    ubicacion = leer_texto("Ubicación/Aula: ")
    responsable = leer_texto("Responsable del reporte: ")
    subtipo = clase.pedir_subtipo() #Equipo pregunta y Red lo asigna solo
    descripcion = leer_texto("Descripción de la incidencia: ")
    lab.agregar(clase, fecha, ubicacion, responsable, subtipo, descripcion)
    print("\nIncidencia registrada correctamente.")

def listar_incidencias(lab):
    if lab.total == 0:
        print("\nNo existen incidencias registradas.")
        return
    print("\nNro  Fecha       Aula      Tipo     Subtipo      Estado")
    for inc in lab.incidencias:
        print(inc) #usa el __str__ de la clase


def buscar_incidencia(lab):
    if lab.total == 0:
        print("\nNo existen incidencias registradas.")
        return
    inc = lab.buscar(leer_entero("\nIngrese el número de incidencia: "))
    if inc is None:
        print("\nIncidencia no encontrada.")
    else:
        inc.mostrar()

def cambiar_estado(lab):
    if lab.total == 0:
        print("\nNo existen incidencias registradas.")
        return
    numero = leer_entero("\nIngrese el número de incidencia: ")
    if lab.buscar(numero) is None:
        print("\nIncidencia no encontrada.")
        return
    print("\nNuevo estado:\n1. Solucionado\n2. Observación\n3. Espera")
    opcion = leer_opcion("Seleccione: ", 1, 3)
    exito, mensaje = lab.cambiar_estado(numero, ESTADOS[opcion - 1]) #recibe los dos valores de la tupla
    print("\n" + mensaje)


def mostrar_resumen(lab):
    matriz = lab.matriz_resumen()
    print()
    for i in range(len(TIPOS)):
        linea = f"{TIPOS[i]}:"
        for j in range(len(ESTADOS)): #recorre los estados de ese tipo
            linea += f" {ESTADOS[j]} {matriz[i][j]} |"
        print(linea + f" Total {sum(matriz[i])}") #sum da el total de la fila
    print("Por subtipo:", lab.conteo_subtipos())

#PROGRAMA PRINCIPAL
lab = Laboratorio()
rol = iniciar_sesion()
print(f"\nBienvenido(a), {rol}.")

op = -1 #valor para entrar al while
while op != 0:
    mostrar_menu(rol)
    op = leer_opcion("Seleccione una opción: ", 0, 5)
    if op == 1:
        registrar_incidencia(lab)
    elif op == 2:
        listar_incidencias(lab)
    elif op == 3:
        buscar_incidencia(lab)
    elif op == 4:
        cambiar_estado(lab)
    elif op == 5:
        mostrar_resumen(lab)
print("\nSaliendo del sistema...")