6.24. Nodo #2416 - Rule Engine [Regla de negocio]
Propósito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio.
Entradas desde nodos: 2067
Salidas hacia nodos: 2394
Código / lógica implementada:
append-column=false; replace-column-name=USUARIO; new-column-name=prediction
Reglas de negocio:
  $POLIZA$ = "AU01-1104095" => "HN05556"
  $POLIZA$ = "AU01-1104248" => "HN24157"
  $POLIZA$ = "AU01-1104401" => "HN33368"
  $POLIZA$ = "AU01-1104402" => "HN36455"
  TRUE => $USUARIO$


6.30. Nodo #2394 - String Manipulation [Transformación texto]
Propósito funcional: Modifica valores de texto mediante expresiones KNIME.
Entradas desde nodos: 2416
Salidas hacia nodos: 2395
Código / lógica implementada:
Expresión: substr($USUARIO$, 2)
Columna reemplazada/creada: new column; append_column=false; return_type=java.lang.String

6.35. Nodo #2395 - String to Number [Conversión tipo dato]
Propósito funcional: Convierte tipos de dato para permitir cálculos, joins o validaciones.
Entradas desde nodos: 2394
Salidas hacia nodos: 2393
Código / lógica implementada:
Convierte columnas configuradas desde texto a tipo numérico.


6.41. Nodo #2393 - Joiner (deprecated) [Join / enriquecimiento]
Propósito funcional: Enriquece la tabla principal cruzándola con otra fuente por llaves configuradas.
Entradas desde nodos: 2395, 2587
Salidas hacia nodos: 2396
Código / lógica implementada:
Tipo de join: LeftOuterJoin
Condición de cruce: left.new column = right.CODIGOEMPLEADO
Columnas join de derecha removidas: true; columnas join izquierda removidas: false
Columnas agregadas desde tabla derecha: CODIGOEMPLEADO, NOMBRE COMPLETO, CODIGOAGENCIAT24, NOMBRE AGENCIA


6.46. Nodo #2396 - Column Rename (deprecated) [Renombrado de columnas]
Propósito funcional: Estandariza nombres de columnas para salida o cruces posteriores.
Entradas desde nodos: 2393
Salidas hacia nodos: 2071
Código / lógica implementada:
INICIO_ENDOSO -> FECHA_APERTURA
new column -> COD_EMPLEADO
CODIGOAGENCIAT24 -> COD_AGENCIA
VENDEDOR -> NOMBRE_COLABORADOR
CODMONEDA -> MONEDA


6.53. Nodo #2071 - Joiner (deprecated) [Join / enriquecimiento]
Propósito funcional: Enriquece la tabla principal cruzándola con otra fuente por llaves configuradas.
Entradas desde nodos: 2068, 2396
Salidas hacia nodos: 2398
Código / lógica implementada:
Tipo de join: LeftOuterJoin
Condición de cruce: left.NUMERO_IDENTIDAD = right.LEGAL_ID
Columnas join de derecha removidas: true; columnas join izquierda removidas: false
Columnas agregadas desde tabla derecha: TARGET, GENDER


6.59. Nodo #2398 - Rule Engine [Regla de negocio]
Propósito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio.
Entradas desde nodos: 2071
Salidas hacia nodos: 2397
Código / lógica implementada:
append-column=true; replace-column-name=GENDER; new-column-name=Genero
Reglas de negocio:
  $GENDER$ = 1 => "Masculino"
  $GENDER$ = 2 => "Femenino"
  TRUE => "No Aplica"


6.67. Nodo #2397 - String to Date/Time (legacy) [Conversión fecha]
Propósito funcional: Convierte campos de texto a fecha/hora.
Entradas desde nodos: 2398
Salidas hacia nodos: 1080
Código / lógica implementada:
selected-column: FECHA_APERTURA
new-column-name: FECHA_APERTURA_time
replace-time-column: true
date-format: yyyy-MM-dd


6.72. Nodo #1080 - XLS Sheet Appender (deprecated) [Salida / escritura]
Propósito funcional: Escribe la salida procesada en el archivo Excel final.
Entradas desde nodos: 2397
Salidas hacia nodos: Salida final o rama terminal
Código / lógica implementada:
filename: C:\Users\lflores\Desktop\Rutas2020\Salidas\Seguros_Varios_(3).xlsx
sheetname: AUTO
do_not_overwrite_sheet: false
file_must_exist: false
open_file: false


6.20. Nodo #2404 - Rule-based Row Filter [Filtro de filas]
Propósito funcional: Filtra registros que cumplen condiciones específicas.
Entradas desde nodos: 2403
Salidas hacia nodos: 2413
Código / lógica implementada:
append-column=true; replace-column-name=; new-column-name=
Reglas de filtrado:
  $Activa$ = 1 => TRUE



6.28. Nodo #2413 - Cell Splitter [Separación de campos]
Propósito funcional: Divide un campo de texto en varias partes según un delimitador.
Entradas desde nodos: 2404
Salidas hacia nodos: 2405
Código / lógica implementada:
colName: Número de Gestión
delimiter: 
numberOfCols: 6
outputAsColumns: true
removeInputColumn: false
removeWhitespaces: true



6.36. Nodo #2405 - Joiner (deprecated) [Join / enriquecimiento]
Propósito funcional: Enriquece la tabla principal cruzándola con otra fuente por llaves configuradas.
Entradas desde nodos: 2401, 2413
Salidas hacia nodos: 2406
Código / lógica implementada:
Tipo de join: LeftOuterJoin
Condición de cruce: left.Info_Cuenta: Número de Cuenta(2) = right.%%65279NUMCUENTA
Columnas join de derecha removidas: true; columnas join izquierda removidas: false
Columnas agregadas desde tabla derecha: %%65279NUMCUENTA, MONTO_LPS, ESTADO, CARTERA



6.40. Nodo #2406 - String Manipulation [Transformación texto]
Propósito funcional: Modifica valores de texto mediante expresiones KNIME.
Entradas desde nodos: 2405
Salidas hacia nodos: 2407
Código / lógica implementada:
Expresión: upperCase($Propietario: Nombre completo$)
Columna reemplazada/creada: Propietario: Nombre completo; append_column=true; return_type=java.lang.String


6.48. Nodo #2407 - Rule-based Row Filter [Filtro de filas]
Propósito funcional: Filtra registros que cumplen condiciones específicas.
Entradas desde nodos: 2406
Salidas hacia nodos: 2408
Código / lógica implementada:
append-column=true; replace-column-name=; new-column-name=
Reglas de filtrado:
  MISSING $MONTO_LPS$ => TRUE



6.54. Nodo #2408 - Joiner (deprecated) [Join / enriquecimiento]
Propósito funcional: Enriquece la tabla principal cruzándola con otra fuente por llaves configuradas.
Entradas desde nodos: 2068, 2407
Salidas hacia nodos: 2409
Código / lógica implementada:
Tipo de join: LeftOuterJoin
Condición de cruce: left.IDENTIDAD = right.LEGAL_ID
Columnas join de derecha removidas: true; columnas join izquierda removidas: false
Columnas agregadas desde tabla derecha: %%65279CUSTOMER_ID, NAME, TARGET, GENDER


6.62. Nodo #2409 - Joiner (deprecated) [Join / enriquecimiento]
Propósito funcional: Enriquece la tabla principal cruzándola con otra fuente por llaves configuradas.
Entradas desde nodos: 2408, 2587
Salidas hacia nodos: 2471
Código / lógica implementada:
Tipo de join: LeftOuterJoin
Condición de cruce: left.Propietario: Nombre completo = right.NOMBRE COMPLETO
Columnas join de derecha removidas: true; columnas join izquierda removidas: false
Columnas agregadas desde tabla derecha: CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

6.66. Nodo #2471 - Column Filter [Selección de columnas]
Propósito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas.
Entradas desde nodos: 2409
Salidas hacia nodos: 2476
Código / lógica implementada:
Columnas incluidas: Fecha Completado, Propietario: Nombre completo, SubProducto Cargo Recurrente: Valor, Info_Cuenta: 
Número de Cuenta(2), Número de Gestión_Arr[1], MONTO_LPS, IDENTIDAD, ESTADO, CARTERA, %%65279CUSTOMER_ID, NAME, TARGET, 
GENDER, CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA
Columnas excluidas: Número de Gestión, Nombre de Gestión, Creado por: Nombre completo, Área, Info_Cuenta: Número de Cuenta, 
Producto Cargo Recurrente: Valor, Tipo: Valor, Activa, Número de Gestión_Arr[0]
Opción de enforcement: EnforceExclusion


6.69. Nodo #2476 - String to Date/Time (legacy) [Conversión fecha]
Propósito funcional: Convierte campos de texto a fecha/hora.
Entradas desde nodos: 2471
Salidas hacia nodos: 2470
Código / lógica implementada:
selected-column: Fecha Completado
new-column-name: Fecha Completado_time
replace-time-column: true
date-format: dd/MM/yyyy


6.73. Nodo #2470 - Column Rename (deprecated) [Renombrado de columnas]
Propósito funcional: Estandariza nombres de columnas para salida o cruces posteriores.
Entradas desde nodos: 2476
Salidas hacia nodos: 2474
Código / lógica implementada:
Info_Cuenta: Número de Cuenta(2) -> Número de Cuenta
Propietario: Nombre completo -> Propietario del caso
Número de Gestión_Arr[1] -> Numero de Gestion
SubProducto Cargo Recurrente: Valor -> SubProducto

















