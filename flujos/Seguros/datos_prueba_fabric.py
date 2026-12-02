# Datos de prueba para insertar en las tablas de Fabric
#
# Esto NO es parte del flujo (no se corre en nb_seguros.ipynb). Es un script aparte para
# correr manualmente, celda por celda, en un notebook de Fabric cuando se necesite verificar
# que las reglas ya implementadas (2416, 2393, 2071, 2405, 2408, 2409, 2398...) funcionan
# con datos reales de punta a punta.
#
# Todos los valores son sinteticos (nombres, identidades y codigos que no corresponden a
# ninguna persona real) y facilmente identificables para poder borrarlos despues:
# - codigo de empleado 990001
# - identidades que empiezan en "1234..." o "0234..."
# - numero de gestion "GESTION-99000001"
# - cuenta "9990000001" / "9990000002"
# - certificado 9990001
#
# Los tipos y nombres de columna ya estan confirmados contra el esquema real de Fabric
# (correr dump_esquemas_fabric.py y ver esquemas.md). Dos cosas que salieron distintas de
# lo que decia la documentacion vieja de KNIME:
# - CODIGODELJEFEINMEDIATO y CODIGO_ASESOR_VASA en maestro_consolidado, y CODIGOAGENCIAT24,
#   no son los tipos que indicaba la ficha del XLS Reader original (esa ficha describe el
#   KNIME viejo, no lo que "codigodecarga.py" termino infiriendo al cargar el csv a Fabric).
# - la columna de cuenta en colocacion_paf es "Info_Cuenta_Numero_de_Cuenta_2" (CON guion
#   bajo antes del 2), no "Info_Cuenta_Numero_de_Cuenta2" como se habia simulado antes.
#   Esto tambien se corrigio en nb_seguros.ipynb (nodos 2405 y 2470).
#
# El script sigue sin declarar el schema a mano: lee el schema real de cada tabla con
# spark.table(...).schema y convierte cada valor al tipo real de su columna (_coerce),
# porque pyspark es estricto (no acepta 990.0 float en una columna Long ni 1 int en una
# columna Double solo porque el valor "calzaria" sin decimales). Asi que aunque el tipo de
# alguna columna cambie mas adelante, este script no deberia volver a romperse por eso.
#
# Aun asi hace falta que los NOMBRES de columna que uso abajo (CODIGOEMPLEADO, LEGAL_ID,
# etc.) existan tal cual en la tabla real -- si alguno no matchea, queda en None (no revienta,
# pero la fila de prueba no sirve para probar esa columna). Revisar el print final de cada
# bloque para confirmar que no quedo nada inesperado en None.
#
# Despues de probar, borrar estas filas (por CODIGOEMPLEADO=990001 / LEGAL_ID que empieza
# en "1234199001234" u "0234199005678" / Numero_de_Gestion="GESTION-99000001") para no
# dejar basura en las tablas compartidas.


from pyspark.sql.types import IntegerType, LongType, ShortType, DoubleType, FloatType, StringType


def _coerce(valor, tipo):
    """Convierte el valor de prueba al tipo real de la columna (pyspark es estricto: no
    convierte 990.0 float a Long ni 1 int a Double solo porque el valor 'calzaria').
    """
    if valor is None:
        return None
    if isinstance(tipo, (IntegerType, LongType, ShortType)):
        return int(valor)
    if isinstance(tipo, (DoubleType, FloatType)):
        return float(valor)
    if isinstance(tipo, StringType):
        return str(valor)
    return valor


def insertar_fila_prueba(table_name, valores):
    """Arma una fila de prueba con el schema REAL de la tabla (leido en vivo) y la agrega.
    valores: dict con los campos que nos interesa poblar; el resto queda en None.
    """
    schema_real = spark.table(table_name).schema
    fila = {f.name: _coerce(valores.get(f.name), f.dataType) for f in schema_real.fields}
    faltantes = [k for k in valores if k not in schema_real.fieldNames()]
    if faltantes:
        print(f"AVISO [{table_name}]: estas columnas no existen en la tabla real y se ignoraron: {faltantes}")
    df = spark.createDataFrame([fila], schema=schema_real)
    df.write.mode("append").saveAsTable(table_name)
    print(f"OK [{table_name}]: fila insertada. Columnas en None: {[f.name for f in schema_real.fields if fila[f.name] is None]}")


# ---------------------------------------------------------------------------
# 1) Maestro_Consolidado -- empleado de prueba
#    Necesario para que crucen los nodos 2393 (flujo 2) y 2409 (flujo 3)
# ---------------------------------------------------------------------------
insertar_fila_prueba("ARCHIVOS_KNIME.maestro_consolidado", {
    "CODIGOEMPLEADO": 990001,
    "USUARIORED": "pruebalab",
    "NOMBRE_COMPLETO": "EMPLEADO PRUEBA LABORATORIO",
    "PUESTO": "PRUEBA",
    "CODIGOAGENCIAT24": 990.0,
    "NOMBRE_AGENCIA": "AGENCIA PRUEBA LABORATORIO",
    "ZONA": "ZONA PRUEBA",
    "COMENTARIO": "fila de prueba de laboratorio -- borrar despues",
})


# ---------------------------------------------------------------------------
# 2) id_t24 -- dos clientes de prueba
#    Cliente Uno: identidad SIN cero inicial -> deberia cruzar bien (caso sano)
#    Cliente Dos: identidad CON cero inicial -> demuestra en vivo el problema de
#                 NUMERO_IDENTIDAD (long, pierde el cero) vs LEGAL_ID (string, lo conserva)
#                 que esta anotado en preguntasfuncionales.md pregunta 3
# ---------------------------------------------------------------------------
insertar_fila_prueba("ARCHIVOS_KNIME.id_t24", {
    "CUSTOMER_ID": 9900001,
    "LEGAL_ID": "1234199001234",
    "NAME": "CLIENTE PRUEBA LABORATORIO UNO",
    "TARGET": "1",
    "GENDER": "1",
    "FECHA_PERFIL": "1/1/2020",
})

insertar_fila_prueba("ARCHIVOS_KNIME.id_t24", {
    "CUSTOMER_ID": 9900002,
    "LEGAL_ID": "0234199005678",
    "NAME": "CLIENTE PRUEBA LABORATORIO DOS CERO INICIAL",
    "TARGET": "1",
    "GENDER": "2",
    "FECHA_PERFIL": "1/1/2020",
})


# ---------------------------------------------------------------------------
# 3) colocacion_auto -- dos polizas de prueba, una por cada cliente de arriba
#    Fila A: NUMERO_IDENTIDAD = 1234199001234 (mismo valor que Cliente Uno) -> nodo 2071
#            deberia cruzar y traer TARGET/GENDER
#    Fila B: NUMERO_IDENTIDAD = 234199005678 (Cliente Dos SIN el cero -- asi es como queda
#            guardado un long al escribirlo, es el mismo fenomeno que le pasa al dato real)
#            -> nodo 2071 NO va a cruzar contra LEGAL_ID="0234199005678", queda en null
#    USUARIO = "HN990001" en ambas -> despues de la limpieza del nodo 2394 queda "990001",
#    que cruza contra CODIGOEMPLEADO=990001 del maestro (nodo 2393)
# ---------------------------------------------------------------------------
insertar_fila_prueba("ARCHIVOS_KNIME.colocacion_auto", {
    "ANIO": 2026, "MES": 7, "CODMONEDA": "L", "NOMBRE_RAMO": "AUTOMOVILES",
    "POLIZA": "AU01-9990001", "INICIO_ENDOSO": "7/1/2026", "COD_CLIENTE": 9900001,
    "NUMERO_IDENTIDAD": 1234199001234, "NOMBRE_CLIENTE": "CLIENTE PRUEBA LABORATORIO UNO",
    "VALOR_PRIMA": 1000.00, "VENDEDOR": "VENDEDOR PRUEBA LABORATORIO", "USUARIO": "HN990001",
})

insertar_fila_prueba("ARCHIVOS_KNIME.colocacion_auto", {
    "ANIO": 2026, "MES": 7, "CODMONEDA": "L", "NOMBRE_RAMO": "AUTOMOVILES",
    "POLIZA": "AU01-9990002", "INICIO_ENDOSO": "7/1/2026", "COD_CLIENTE": 9900002,
    "NUMERO_IDENTIDAD": 234199005678, "NOMBRE_CLIENTE": "CLIENTE PRUEBA LABORATORIO DOS CERO INICIAL",
    "VALOR_PRIMA": 1500.00, "VENDEDOR": "VENDEDOR PRUEBA LABORATORIO", "USUARIO": "HN990001",
})


# ---------------------------------------------------------------------------
# 4) colocacion_paf + cobranza_paf -- una gestion de prueba para el flujo 3
#    Propietario_Nombre_completo coincide con NOMBRE_COMPLETO del maestro (en mayusculas,
#    como lo deja el nodo 2406) -> nodo 2409 deberia cruzar
#    IDENTIDAD = "1234199001234" (Cliente Uno, sin cero inicial) -> nodo 2408 deberia cruzar
#
# ---------------------------------------------------------------------------
insertar_fila_prueba("lh_canales_productividadAgencia_silver.ARCHIVOS_KNIME.colocacion_paf", {
    "Numero_de_Gestion": "GESTION-99000001",
    "Nombre_de_Gestion": "PRUEBA LABORATORIO",
    "Fecha_Completado": "7/1/2026 10:00",
    "Creado_por_Nombre_completo": "PRUEBA LABORATORIO",
    "Propietario_Nombre_completo": "Empleado Prueba Laboratorio",
    "Area": "AGENCIAS",
    "SubProducto_Cargo_Recurrente_Valor": "PAF - Prueba",
    "Info_Cuenta_Numero_de_Cuenta": "AFILIACION-99000001",
    "Info_Cuenta_Numero_de_Cuenta_2": 9990000001,
    "Producto_Cargo_Recurrente_Valor": "Debito Automatico",
    "Tipo_Valor": "Seguro",
    "Activa": 1,
})

insertar_fila_prueba("lh_canales_productividadAgencia_silver.ARCHIVOS_KNIME.cobranza_paf", {
    "NUMCUENTA": 9990000001,
    "MONTO_LPS": 250.0,
    "IDENTIDAD": "1234199001234",
    "ESTADO": 10,
    "CARTERA": 1,
})


# ---------------------------------------------------------------------------
# 5) cobranzas + Aperturas1 -- una fila de prueba para el flujo 1079 (Camino A / df_2035)
#    Los bloques 1-4 no tocan estas dos tablas, por eso df_2035 sigue vacio aunque ya se
#    hayan insertado las filas de arriba.
#
#    Con datos reales df_2035 da 0 filas siempre (ver laboratorio_seguros.md / pregunta
#    funcional 11): la regla 2368 fuerza a "CON DOCUMENTO" cualquier fila de dynamo.hn.ws
#    antes de que llegue al filtro SIN DOCUMENTO del nodo 1297, y "robot.hn.ws" nunca
#    aparece en los datos reales. Esta fila usa "robot.hn.ws" (que ninguna regla toca) y
#    Producto="SEGURO DE VIDA FICOHSA" (no "PPT", para no caer en la regla 2385) para
#    poder atravesar toda la cadena sin que ninguna correccion la intercepte:
#      Certificado/NUMEROCERTIFICADO = 9990001 en ambas -> cruzan en el nodo 1066
#      Producto/DESCRIPCIONPRODUCTO = "SEGURO DE VIDA FICOHSA" en ambas -> misma condicion
#      VALIDACION_PRIMA = "PRIMA PAGADA" -> pasa el filtro del nodo 1563
#      codigoEmpleado = 990001 -> limpia a "990001" en el nodo 1073 y cruza con
#        CODIGOEMPLEADO=990001 del maestro en el nodo 2037 (Camino A completo, no solo 2035)
# ---------------------------------------------------------------------------
insertar_fila_prueba("ARCHIVOS_KNIME.cobranzas", {
    "FECHAULTIMOPAGO": "7/1/2026",
    "PRIMAANUALIZADA": 12000,
    "ESTADOCERTIFICADO": "ACTIVO",
    "FECHAVENTA": "7/1/2026",
    "NUMEROIDENTIFICACION": "1234199001234",
    "NUMEROCUENTA": 9990000002,
    "SUCURSAL": "SUCURSAL PRUEBA",
    "EMPLEADO": "990001",
    "DESCRIPCIONPRODUCTO": "SEGURO DE VIDA FICOHSA",
    "NUMEROCERTIFICADO": 9990001,
    "DESCRIPCIONPLAN": "PLAN PRUEBA",
    "MONEDAPOLIZA": "LEMPIRA",
    "DESCRIESTADOCERT": "ACTIVO",
    "NOMBREEMPLEADO": "EMPLEADO PRUEBA LABORATORIO",
    "NOMBRESCLIENTE": "CLIENTE PRUEBA LABORATORIO UNO",
    "APELLIDO1CLIENTE": "PRUEBA",
    "APELLIDO2CLIENTE": "LABORATORIO",
    "NOMBRE_CLIENTE_COMPLETO": "CLIENTE PRUEBA LABORATORIO UNO",
    "FECHAPRIMERPAGO": "7/1/2026",
    "VALIDACION_PRIMA": "PRIMA PAGADA",
})

insertar_fila_prueba("ARCHIVOS_KNIME.aperturas1", {
    "Moneda": "LEMPIRA",
    "Region": "REGION PRUEBA",
    "Codigo_Agencia": 990,
    "Agencia": "AGENCIA PRUEBA LABORATORIO",
    "Producto": "SEGURO DE VIDA FICOHSA",
    "Poliza": "POL-9990001",
    "Certificado": 9990001,
    "Tipo_de_Cuenta": "CUENTA AHORRO",
    "Plan": "PLAN PRUEBA",
    "Identidad": "1234199001234",
    "Cliente": "CLIENTE PRUEBA LABORATORIO UNO",
    "Sexo": "M",
    "Edad": 30,
    "Suma_Aseg": "100000",
    "Prima_Cuota": "1000",
    "Fec_Emision": "7/1/2026",
    "Prima_Anualizada": "12000",
    "numeroCuenta": "9990000002",
    "fechaInicioVigenciaCert": "7/1/2026",
    "fechaInicioCobroCert": "7/1/2026",
    "ultimoPago": "7/1/2026",
    "descriEstadoCert": "ACTIVO",
    "fechaNacimiento": "1/1/1996",
    "edadVentaCert": 30,
    "edadActual": 30,
    "telefono": "99999999",
    "codigoEmpleado": 990001,
    "nombreEmpleado": "Empleado Prueba Laboratorio",
    "puestoEmpleado": "PRUEBA",
    "codigoEmpleadoActivacion": 990001,
    "nombreEmpleadoActivacion": "Empleado Prueba Laboratorio",
    "puestoEmpleadoActivacion": "PRUEBA",
    "fechaIngresoCert": "7/1/2026",
    "usuarioIngresoCert": "robot.hn.ws",
    "usuarioUltMod": "robot.hn.ws",
    "detalleDocumentos": "SIN DOCUMENTO",
    "tipoSucursal": "AGENCIA",
    "codigoPlan": 1,
    "codigoPoliza": 1,
})

print("listo. Volver a correr nb_seguros.ipynb desde las fuentes para verlas.")
