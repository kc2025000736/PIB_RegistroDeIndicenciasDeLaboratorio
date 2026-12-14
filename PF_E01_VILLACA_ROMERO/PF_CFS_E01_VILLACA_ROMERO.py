#Credenciales
USER_JEFE, PASS_JEFE = "jefe.lab", "Jefe2026#Lab"
USER_ENC, PASS_ENC = "encargado.lab", "Enc2026#Lab"

fec = []
ubi = []
resp = []
tipo = []
sub = []
desc = []
est = []
subtipos = ["Workstation", "Monitor", "Mouse", "Teclado", "Software"]

#INICIO DE SESIÓN
rol = ""
while rol == "":
    print("\n===== SISTEMA DE INCIDENCIAS - LABORATORIO =====")
    user = input("Usuario: ")
    clave = input("Contraseña: ")
    if user == USER_JEFE and clave == PASS_JEFE:
        rol = "Jefe de Laboratorio"
    elif user == USER_ENC and clave == PASS_ENC:
        rol = "Encargado de Laboratorio"
    else:
        print("\nUsuario o contraseña incorrectos.")
print(f"\nBienvenido(a), {rol}.")

#MENÚ PRINCIPAL
while True:
    print("\n===== SISTEMA DE REGISTRO DE INCIDENCIAS =====")
    print("Usuario activo:", rol)
    print("1. Registrar incidencia\n2. Listar incidencias")
    print("3. Buscar incidencia\n4. Cambiar estado\n0. Salir")
    op = input("Seleccione una opción: ")

    
    if op == "1":
        print("\n1. Equipo  2. Red  3. Incidencia Mayor")
        t = input("Tipo de incidencia: ")
        if t == "3":
            print("\nInforme de Incidencia Mayor en proceso...")
            print("(Se implementará en el siguiente entregable)")
        elif t == "1" or t == "2":
            f = input("\nFecha (DD/MM/AAAA): ")
            u = input("Ubicación/Aula: ")
            r = input("Responsable del reporte: ")
            if t == "1":
                nombre = "Equipo"
                print("\n1. Workstation  2. Monitor  3. Mouse")
                print("4. Teclado      5. Software")
                o = input("Subtipo: ")
                while o != "1" and o != "2" and o != "3" and o != "4" and o != "5":
                    o = input("ERROR. Ingrese una opción del 1 al 5: ")
                st = subtipos[int(o) - 1]
            else:
                nombre = "Red"
                st = "Lentitud"
            d = input("Descripción de la incidencia: ")
            #Agregar dato a lista
            fec.append(f)
            ubi.append(u)
            resp.append(r)
            tipo.append(nombre)
            sub.append(st)
            desc.append(d)
            est.append("Espera")
            print("\nIncidencia registrada correctamente.")
        else:
            print("\nERROR: Opción no válida.")

    elif op == "2":
        if len(fec) == 0:
            print("\nNo existen incidencias registradas.")
        else:
            print("\nNro  Fecha       Aula      Tipo     Subtipo      Estado")
            for i in range(len(fec)):
                print(str(i + 1).ljust(5) + fec[i].ljust(12) + ubi[i].ljust(10)
                      + tipo[i].ljust(9) + sub[i].ljust(13) + est[i])

    elif op == "3" or op == "4":
        print("\nMódulo en proceso...")
        print("(Se implementará en el siguiente entregable)")

    elif op == "0":
        print("\nSaliendo del sistema... ¡Hasta pronto!")
        break
    else:
        print("\nOpción inválida. Seleccione una opción del menú.")