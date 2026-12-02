DocumentaciÃ³n Profunda y Legible KNIME Workflow: Seguros
Nivel: lÃ³gica completa por nodo, reglas, joins, filtros, transformaciones y pseudocÃ³digo funcional
Fuente analizada: Seguros.knwf + seguros.svg

1.	Resumen ejecutivo del workflow
El workflow Seguros consolida y normaliza informaciÃ³n relacionada con seguros, cobranzas, colocaciones, PAF, autos, originaciÃ³n, histÃ³rico y maestro de empleados. El proceso integra mÃºltiples fuentes planas y de Excel, aplica reglas de depuraciÃ³n y validaciÃ³n documental, corrige usuarios/cÃ³digos, calcula primas mensuales y factores de mediciÃ³n, cruza informaciÃ³n de frecuencia de pago y empleados, filtra registros por condiciones operativas, y finalmente escribe resultados en un archivo Excel de salida con hojas diferenciadas.
La lÃ³gica principal se concentra en reglas de negocio Rule Engine, filtros de filas Rule-based Row Filter, joins tipo LeftOuterJoin, renombres de columnas, conversiones de tipos, cÃ¡lculos de prima y consolidaciones verticales mediante Concatenate.


2.	Flujo funcional de punta a punta
1)	Lectura de fuentes: el flujo lee archivos de apertura de seguros, cobranzas, identificaciÃ³n, INXU, frecuencia de pago de prima, colocaciones auto/PAF, histÃ³ricos, originaciÃ³n, tipo PAF, rezago seguro auto y maestro de empleados.
2)	DepuraciÃ³n inicial: se calculan primas mensuales, se seleccionan columnas de trabajo, se convierten fechas y nÃºmeros, y se estandarizan nombres de columnas.
3)	Enriquecimiento: se realizan mÃºltiples joins LeftOuterJoin para incorporar frecuencia de pago, informaciÃ³n de empleados, datos T24, origen, histÃ³ricos y validaciones de cobranza/colocaciÃ³n.
4)	Reglas de negocio: se corrigen usuarios y certificados, se clasifica el tipo de cuenta de cobro de prima, se define factor de mediciÃ³n y nÃºmero de colocaciÃ³n, se reemplazan valores faltantes de prima y se normalizan detalles documentales.
5)	SegmentaciÃ³n y validaciÃ³n: se filtran registros por prima pagada, documentos faltantes, usuarios robot/dynamo, moneda dÃ³lar, activos, seguros existentes, montos faltantes, agencia T24 faltante y fechas de pago/completado.
6)	ConsolidaciÃ³n final: se concatenan ramas, se agrupan registros cuando aplica, se ordenan/filtran columnas finales y se exportan tres hojas: SEGUROS_INXU, AUTO y PAF.


3.	Reglas de negocio y filtros crÃ­ticos extraÃ­dos
Nodo #2404 - Rule-based Row Filter
$Activa$ = 1 => TRUE

Nodo #2416 - Rule Engine
Campo afectado: USUARIO

$POLIZA$ = "AU01-1104095" => "HN05556"

$POLIZA$ = "AU01-1104248" => "HN24157"

$POLIZA$ = "AU01-1104401" => "HN33368"

$POLIZA$ = "AU01-1104402" => "HN36455" TRUE => $USUARIO$
Nodo #2385 - Rule Engine
Campo afectado: detalleDocumentos

$Producto$ = "PPT" => "CON DOCUMENTO"

TRUE => $detalleDocumentos$

Nodo #2388 - Rule-based Row Filter
$MONEDAPOLIZA$ = "DOLAR" => TRUE

Nodo #2387 - Rule-based Row Filter
$MONEDAPOLIZA$ = "DOLAR" => TRUE

Nodo #2463 - Rule-based Row Filter
$Seguro Existente$ = 1 => TRUE

Nodo #2592 - Rule Engine (Correccion Con Documento)
Campo afectado: detalleDocumentos

$Certificado$ IN (274933) => "CON DOCUMENTO" TRUE => $detalleDocumentos$
Nodo #2390 - Rule Engine
Campo afectado: Prima Mensual

$NUMEROCERTIFICADO$ > 0 => $new column$ TRUE => $Prima Mensual$
Nodo #1941 - Rule Engine (Correccion Documento)
Campo afectado: Certificado

$Certificado$ = 89714 AND $Cliente$ = "WENDY XIOMARA PEREIRA SANCHEZ" => 897141

TRUE => $Certificado$

Nodo #2368 - Rule Engine
Campo afectado: detalleDocumentos

$usuarioIngresoCert$ = "dynamo.hn.ws" => "CON DOCUMENTO" TRUE => $detalleDocumentos$
Nodo #2407 - Rule-based Row Filter
MISSING $MONTO_LPS$ => TRUE

Nodo #2559 - Rule Engine (Correccion)
Campo afectado: NUMEROCERTIFICADO

$NUMEROCERTIFICADO$ = 89714 AND $NOMBRESCLIENTE$ = "WENDY XIOMARA" => 897141 TRUE => $NUMEROCERTIFICADO$
Nodo #2560 - Rule Engine (Correccion)
Campo afectado: Codigo Agencia

$Certificado$ IN (262705,88554) => 70 TRUE => $Codigo Agencia$
Nodo #2575 - Rule Engine (Correccion)
Campo afectado: usuarioIngresoCert

$Certificado$ = 262705 => "hn24554"

$Certificado$ = 88554 => "hn24554" TRUE => $usuarioIngresoCert$
Nodo #2398 - Rule Engine
Campo afectado: GENDER

$GENDER$ = 1 => "Masculino"

$GENDER$ = 2 => "Femenino" TRUE => "No Aplica"
Nodo #2466 - Rule-based Row Filter
MISSING $MONTO_LPS$ => TRUE

Nodo #1297 - Rule-based Row Filter
$detalleDocumentos$ = "SIN DOCUMENTO" => TRUE

Nodo #1209 - Rule Engine (Correccion Usuario)
Campo afectado: usuarioIngresoCert

$usuarioIngresoCert$ = "hn06122" => "embenitez"

$usuarioIngresoCert$ = "hn06163" => "dmmatute"

$usuarioIngresoCert$ = "hn13669" => "fibaca" TRUE =>$usuarioIngresoCert$
Nodo #2597 - Rule Engine
Campo afectado: Prima Mensual

$FRECUENCIA_PAGO$ = "ANUAL" => $PRIMAANUALIZADA$

TRUE => $Prima Mensual$

Nodo #1563 - Rule-based Row Filter
$Validacion Prima$ ="PRIMA PAGADA" => TRUE

Nodo #2473 - Rule-based Row Filter
MISSING $CODIGOAGENCIAT24$ => TRUE

Nodo #2427 - Rule-based Row Filter
MISSING $Fecha Pagado$ => TRUE

Nodo #2035 - Rule-based Row Filter
$usuarioIngresoCert$ IN ("robot.hn.ws","dynamo.hn.ws") => TRUE

Nodo #2034 - Rule-based Row Filter
$usuarioIngresoCert$ = "robot.hn.ws" => TRUE

Nodo #2039 - Rule Engine
Campo afectado: CodigoEmpleado_2

$CodigoEmpleado_2$>0 => $CodigoEmpleado_2$

Nodo #2520 - Rule Engine
Campo afectado: CODIGOEMPLEADO

$Numero Certificado$ > 0 => "Digital"

Nodo #2521 - Rule Engine
Campo afectado: CODIGOEMPLEADO

$Numero Certificado$ > 0 => "Manual"

Nodo #2410 - Rule-based Row Filter
MISSING $CODIGOAGENCIAT24$ => TRUE

Nodo #2411 - Rule Engine
Campo afectado: NOMBRE AGENCIA

$GENDER$ = 1 => "Masculino"

$GENDER$ = 2 => "Femenino"

Nodo #2044 - Rule-based Row Filter
MISSING $CODIGOAGENCIAT24$ => TRUE

Nodo #2043 - Rule-based Row Filter
MISSING $CODIGOAGENCIAT24$ => TRUE

Nodo #1160 - Rule-based Row Filter
MISSING $Moneda$ => TRUE

Nodo #2515 - Rule Engine
Campo afectado: Numero Certificado

$usuarioIngresoCert$ = "hn28464" AND $Numero Certificado$ = 26062 => 260621 TRUE => $Numero Certificado$
Nodo #2050 - Rule Engine
Campo afectado: detalleDocumento

$Tipo de Cuenta$ = "CUENTA NUM" => "Tarjeta de Credito" TRUE => "Cuenta Pasivos"
Nodo #2062 - Rule Engine
Campo afectado: Tipo Cuenta Cobro Prima

$Tipo Cuenta Cobro Prima$ = "Cuenta Pasivos"	AND $FRECUENCIA_PAGO$ = "MENSUAL" => 1

$Tipo Cuenta Cobro Prima$ = "Cuenta Pasivos"	AND $FRECUENCIA_PAGO$ = "ANUAL " => 1

$Tipo Cuenta Cobro Prima$ = "Tarjeta de Credito" AND $FRECUENCIA_PAGO$ = "MENSUAL" => 1

$Tipo Cuenta Cobro Prima$ = "Tarjeta de Credito" AND $FRECUENCIA_PAGO$ = "ANUAL " => 1 TRUE => ""
Nodo #2064 - Rule Engine
Campo afectado: Factor_Medicion

$CODIGOEMPLEADO$ > 0 => 1

Nodo #2258 - Rule Engine
Campo afectado: Valor Prima a Considerar

MISSING $Valor Prima a Considerar$ => $Valor Prima$ TRUE => $Valor Prima a Considerar$

4.	Detalle nodo por nodo con lÃ³gica implementada
Los nodos estÃ¡n ordenados por coordenadas del workflow (izquierda a derecha y de arriba hacia abajo), lo que facilita seguir las ramas del flujo.


4.1.	Nodo #2573 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Rezago Seguro Auto

PropÃ³sito funcional: Rezago Seguro Auto. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2574 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Colocacion%20Seguros%20Auto%20Rezago.csv Cantidad de columnas configuradas: 12
Columnas leÃ­das: %%65279ANIO, MES, CODMONEDA, NOMBRE_RAMO, POLIZA, INICIO_ENDOSO, COD_CLIENTE, NUMERO_IDENTIDAD, NOMBRE_CLIENTE, VALOR_PRIMA, VENDEDOR, USUARIO



4.2.	Nodo #1064 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Cobranzas

PropÃ³sito funcional: Cobranzas. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 1334, 2555 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Cobranzas_Inxu_II.csv Cantidad de columnas configuradas: 20

Columnas leÃ­das: %%65279FECHAULTIMOPAGO, PRIMAANUALIZADA, ESTADOCERTIFICADO, FECHAVENTA, NUMEROIDENTIFICACION, NUMEROCUENTA, SUCURSAL, EMPLEADO, DESCRIPCIONPRODUCTO, NUMEROCERTIFICADO, DESCRIPCIONPLAN, MONEDAPOLIZA, DESCRIESTADOCERT, NOMBREEMPLEADO, NOMBRESCLIENTE, APELLIDO1CLIENTE, APELLIDO2CLIENTE, NOMBRE_CLIENTE_COMPLETO, FECHAPRIMERPAGO, VALIDACION_PRIMA



4.3.	Nodo #2554 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: CobranzaII

PropÃ³sito funcional: CobranzaII. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2555 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Cobranzas_Inxu_II_Rezago.csv Cantidad de columnas configuradas: 20
Columnas leÃ­das: FECHAULTIMOPAGO, PRIMAANUALIZADA, ESTADOCERTIFICADO, FECHAVENTA, NUMEROIDENTIFICACION, NUMEROCUENTA, SUCURSAL, EMPLEADO, DESCRIPCIONPRODUCTO, NUMEROCERTIFICADO, DESCRIPCIONPLAN, MONEDAPOLIZA, DESCRIESTADOCERT, NOMBREEMPLEADO, NOMBRESCLIENTE, APELLIDO1CLIENTE, APELLIDO2CLIENTE, NOMBRE_CLIENTE_COMPLETO, FECHAPRIMERPAGO, VALIDACION_PRIMA


4.4.	Nodo #2425 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Historico Paf

PropÃ³sito funcional: Historico Paf. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2426 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Historico%20PAF.csv Cantidad de columnas configuradas: 15
Columnas leÃ­das: Fecha Completado, Propietario: Nombre completo, SubProducto Cargo Recurrente: Valor, Info_Cuenta: NÃºmero de Cuenta(2), NÃºmero de GestiÃ³n_Arr[1], MONTO_LPS, IDENTIDAD, ?CUSTOMER_ID, NAME, TARGET, CODIGOEMPLEADO, CODIGOAGENCIAT24,
NOMBRE AGENCIA, Genero, Fecha Pagado



4.5.	Nodo #1061 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Aperturas 1

PropÃ³sito funcional: Aperturas 1. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2061 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Aperturas_Seguros.csv Cantidad de columnas configuradas: 40
Columnas leÃ­das: Moneda, Region, Codigo Agencia, Agencia, Producto, Poliza, Certificado, Tipo de Cuenta, Plan, Identidad, Cliente, Sexo, Edad, Suma Aseg., Prima/Cuota, Fec. Emision, Prima Anualizada, numeroCuenta, fechaInicioVigenciaCert, fechaInicioCobroCert, ultimoPago, descriEstadoCert, fechaNacimiento, edadVentaCert, edadActual, telefono, codigoEmpleado,

nombreEmpleado, puestoEmpleado, codigoEmpleadoActivacion, nombreEmpleadoActivacion, puestoEmpleadoActivacion, fechaIngresoCert, usuarioIngresoCert, usuarioCancelacion, usuarioUltMod, detalleDocumentos, tipoSucursal, codigoPlan, codigoPoliza



4.6.	Nodo #2060 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Frecuencia Pago Prima

PropÃ³sito funcional: Frecuencia Pago Prima. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2061 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Colocacion%20Seguros%20Frecuenta%20Pago%20Prima.csv Cantidad de columnas configuradas: 11
Columnas leÃ­das: %%65279IDENTIFICACION, NOMBRE_CLIENTE, CODCLIENTE, DESCPRODUCTOINXXU, NUMEROCUENTA, POLIZA, PLAN, CERTIFICADO, PRIMA_ANUAL, ESTADO, FRECUENCIA_PAGO



4.7.	Nodo #2587 - XLS Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Maestro Empleados%%00013%%00010

PropÃ³sito funcional: Maestro Empleados%%00013%%00010. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2393, 2409, 2468, 1945 CÃ³digo / lÃ³gica implementada:
XLS_DataTableSpec/number_columns: 20 XLS_DataTableSpec/column_spec_0/column_name: CODIGOEMPLEADO
XLS_DataTableSpec/column_spec_0/column_type/cell_class: org.knime.core.data.def.IntCell XLS_DataTableSpec/column_spec_1/column_name: USUARIORED XLS_DataTableSpec/column_spec_1/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_2/column_name: USUARIOABANKS XLS_DataTableSpec/column_spec_2/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_3/column_name: USUARIOABANKSSEGUROS XLS_DataTableSpec/column_spec_3/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_4/column_name: USUARIORED_2 XLS_DataTableSpec/column_spec_4/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_5/column_name: USUARIOT24 XLS_DataTableSpec/column_spec_5/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_6/column_name: NOMBRE COMPLETO XLS_DataTableSpec/column_spec_6/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_7/column_name: PUESTO
XLS_DataTableSpec/column_spec_7/column_type/cell_class: org.knime.core.data.def.StringCell

XLS_DataTableSpec/column_spec_8/column_name: CODIGODELJEFEINMEDIATO XLS_DataTableSpec/column_spec_8/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_9/column_name: CODIGOAGENCIAABANKS XLS_DataTableSpec/column_spec_9/column_type/cell_class: org.knime.core.data.def.IntCell XLS_DataTableSpec/column_spec_10/column_name: CODIGOAGENCIAT24 XLS_DataTableSpec/column_spec_10/column_type/cell_class: org.knime.core.data.def.DoubleCell XLS_DataTableSpec/column_spec_11/column_name: NOMBRE AGENCIA XLS_DataTableSpec/column_spec_11/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_12/column_name: ZONA XLS_DataTableSpec/column_spec_12/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_13/column_name: CORREOELECTRONICO INDIVIDUAL XLS_DataTableSpec/column_spec_13/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_14/column_name: CODIGO_ASESOR_VASA XLS_DataTableSpec/column_spec_14/column_type/cell_class: org.knime.core.data.def.IntCell XLS_DataTableSpec/column_spec_15/column_name: USUARIO OMNICANAL XLS_DataTableSpec/column_spec_15/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_16/column_name: CANAL XLS_DataTableSpec/column_spec_16/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_17/column_name: FECHA XLS_DataTableSpec/column_spec_17/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_18/column_name: COMENTARIO XLS_DataTableSpec/column_spec_18/column_type/cell_class: org.knime.core.data.def.StringCell XLS_DataTableSpec/column_spec_19/column_name: CATEGORIA XLS_DataTableSpec/column_spec_19/column_type/cell_class: org.knime.core.data.def.StringCell

4.8.	Nodo #2458 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Base Originacion

PropÃ³sito funcional: Base Originacion. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2460 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/PAF%20Originacion.csv Cantidad de columnas configuradas: 4
Columnas leÃ­das: GestiÃ³n: NÃºmero de GestiÃ³n, Etapa de GestiÃ³n: Nombre de Etapa de GestiÃ³n, Seguro Existente, Tiene seguro de deuda

4.9.	Nodo #2485 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Colocacion

PropÃ³sito funcional: Colocacion . Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2486 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Base%20Colocacion%20TC%20Tableau.csv Cantidad de columnas configuradas: 20
Columnas leÃ­das: %%65279NÃºmero de GestiÃ³n, Fecha Completado, Fecha de CreaciÃ³n, IdentificaciÃ³n, NÃºmero de Cuenta, Cliente (Account): Nombre de la cliente, Propietario del caso, Correo electrÃ³nico Propietario, Creado Por, Correo electrÃ³nico Creado Por, Estado, Etapa, Origen, LOGO, Estado de Producto, LÃ­mite de CrÃ©dito Aprobado, Producto, Canal de Venta, TIPO CUENTA, CampaÃ±a anÃ¡lisis de crÃ©dito


4.10.	Nodo #1561 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Inxu

PropÃ³sito funcional: Inxu. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 1553 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Listado%20de%20agencias%20-%20INXU.csv Cantidad de columnas configuradas: 5
Columnas leÃ­das: CÃ³digo INXU, COD_AGENCIA_T24_INXU, NOMBRE_ AGENCIA_INXU, ZONA, CODIGO DE AGENCIA



4.11.	Nodo #1340 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: ID

PropÃ³sito funcional: ID. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 1342 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/ID.csv Cantidad de columnas configuradas: 6
Columnas leÃ­das: %%65279CUSTOMER_ID, LEGAL_ID, NAME, TARGET, GENDER, FECHA_PERFIL



4.12.	Nodo #2067 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Colocacion Auto
PropÃ³sito funcional: Colocacion Auto. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa

Salidas hacia nodos: 2574, 2416 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Colocacion%20Seguros%20Auto.csv Cantidad de columnas configuradas: 12
Columnas leÃ­das: %%65279ANIO, MES, CODMONEDA, NOMBRE_RAMO, POLIZA, INICIO_ENDOSO, COD_CLIENTE, NUMERO_IDENTIDAD, NOMBRE_CLIENTE, VALOR_PRIMA, VENDEDOR, USUARIO



4.13.	Nodo #2068 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: ID T24

PropÃ³sito funcional: ID T24. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2408, 2469, 2071 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/ID.csv Cantidad de columnas configuradas: 6
Columnas leÃ­das: %%65279CUSTOMER_ID, LEGAL_ID, NAME, TARGET, GENDER, FECHA_PERFIL



4.14.	Nodo #2403 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Colocacion PAF

PropÃ³sito funcional: Colocacion PAF. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2404 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Colocacion%20PAF_Prueba.csv Cantidad de columnas configuradas: 12
Columnas leÃ­das: NÃºmero de GestiÃ³n, Nombre de GestiÃ³n, Fecha Completado, Creado por: Nombre completo, Propietario: Nombre completo, Ãrea, SubProducto Cargo Recurrente: Valor, Info_Cuenta: NÃºmero de Cuenta, Info_Cuenta: NÃºmero de Cuenta(2), Producto Cargo Recurrente: Valor, Tipo: Valor, Activa


4.15.	Nodo #2401 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Cobranza PAF

PropÃ³sito funcional: Cobranza PAF. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2405, 2465 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Cobranzas%20PAF.csv

Cantidad de columnas configuradas: 5

Columnas leÃ­das: %%65279NUMCUENTA, MONTO_LPS, IDENTIDAD, ESTADO, CARTERA



4.16.	Nodo #2555 - Concatenate [UniÃ³n vertical]
PropÃ³sito funcional: Consolida varias tablas con estructura compatible en una sola salida. Entradas desde nodos: 1064, 2554
Salidas hacia nodos: Salida final o rama terminal CÃ³digo / lÃ³gica implementada:
UniÃ³n vertical de tablas de entrada. intersection_of_columns=false



4.17.	Nodo #2460 - Cell Splitter [SeparaciÃ³n de campos]
PropÃ³sito funcional: Divide un campo de texto en varias partes segÃºn un delimitador. Entradas desde nodos: 2458
Salidas hacia nodos: 2461 CÃ³digo / lÃ³gica implementada:
colName: GestiÃ³n: NÃºmero de GestiÃ³n delimiter: -
numberOfCols: 6 outputAsColumns: true removeInputColumn: false removeWhitespaces: true

4.18.	Nodo #1334 - Math Formula [CÃ¡lculo numÃ©rico]
PropÃ³sito funcional: Calcula o reemplaza valores numÃ©ricos a partir de fÃ³rmulas. Entradas desde nodos: 1064
Salidas hacia nodos: 2388, 2387 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: $PRIMAANUALIZADA$/12

Columna reemplazada/creada: Prima Mensual; append_column=false



4.19.	Nodo #2574 - Concatenate [UniÃ³n vertical]
PropÃ³sito funcional: Consolida varias tablas con estructura compatible en una sola salida. Entradas desde nodos: 2067, 2573
Salidas hacia nodos: Salida final o rama terminal CÃ³digo / lÃ³gica implementada:
UniÃ³n vertical de tablas de entrada. intersection_of_columns=false

4.20.	Nodo #2404 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2403
Salidas hacia nodos: 2413 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
$Activa$ = 1 => TRUE



4.21.	Nodo #2486 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 2485
Salidas hacia nodos: 2462 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: upperCase($Propietario del caso$)

Columna reemplazada/creada: Propietario del caso; append_column=true; return_type=java.lang.String



4.22.	Nodo #2481 - File Reader (deprecated) [Fuente / lectura]
Etiqueta / anotaciÃ³n KNIME: Tipo PAF

PropÃ³sito funcional: Tipo PAF. Lee un archivo externo como fuente de datos del flujo. Entradas desde nodos: Fuente inicial / sin entrada directa
Salidas hacia nodos: 2483 CÃ³digo / lÃ³gica implementada:
Ruta de entrada: file:/C:/Users/lflores/Desktop/Rutas2020/Entradas/Tipo%20PAF.csv Cantidad de columnas configuradas: 4
Columnas leÃ­das: %%65279NUMCUENTA, IDENTIDAD, FECHA_ALTA, SubProducto



4.23.	Nodo #2061 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 1061, 2060
Salidas hacia nodos: 2385 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.Certificado = right.CERTIFICADO

Columnas join de derecha removidas: true; columnas join izquierda removidas: false

Columnas agregadas desde tabla derecha: FRECUENCIA_PAGO



4.24.	Nodo #2416 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2067
Salidas hacia nodos: 2394 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=USUARIO; new-column-name=prediction Reglas de negocio:
$POLIZA$ = "AU01-1104095" => "HN05556"

$POLIZA$ = "AU01-1104248" => "HN24157"

$POLIZA$ = "AU01-1104401" => "HN33368"

$POLIZA$ = "AU01-1104402" => "HN36455" TRUE => $USUARIO$

4.25.	Nodo #1553 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 1561
Salidas hacia nodos: 1078 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: CÃ³digo INXU, CÃ“DIGO DE AGENCIA, NOMBRE AGENCIA, ZONA, CÃ“DIGO DE AGENCIA(2)

Columnas excluidas: Col5, Col6, Col7, Col8 OpciÃ³n de enforcement: EnforceExclusion

4.26.	Nodo #2461 - Column Rename (deprecated) [Renombrado de columnas]
PropÃ³sito funcional: Estandariza nombres de columnas para salida o cruces posteriores. Entradas desde nodos: 2460
Salidas hacia nodos: 2463 CÃ³digo / lÃ³gica implementada:
GestiÃ³n: NÃºmero de GestiÃ³n_Arr[1] -> Numero de Gestion



4.27.	Nodo #2385 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2061
Salidas hacia nodos: 2592

CÃ³digo / lÃ³gica implementada:

append-column=false; replace-column-name=detalleDocumentos; new-column-name=prediction Reglas de negocio:
$Producto$ = "PPT" => "CON DOCUMENTO"

TRUE => $detalleDocumentos$



4.28.	Nodo #2413 - Cell Splitter [SeparaciÃ³n de campos]
PropÃ³sito funcional: Divide un campo de texto en varias partes segÃºn un delimitador. Entradas desde nodos: 2404
Salidas hacia nodos: 2405 CÃ³digo / lÃ³gica implementada:
colName: NÃºmero de GestiÃ³n delimiter: - numberOfCols: 6 outputAsColumns: true removeInputColumn: false removeWhitespaces: true

4.29.	Nodo #2388 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 1334
Salidas hacia nodos: 2389 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
$MONEDAPOLIZA$ = "DOLAR" => TRUE



4.30.	Nodo #2394 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 2416
Salidas hacia nodos: 2395 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: substr($USUARIO$, 2)

Columna reemplazada/creada: new column; append_column=false; return_type=java.lang.String



4.31.	Nodo #2387 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas.

Entradas desde nodos: 1334 Salidas hacia nodos: 2392 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
$MONEDAPOLIZA$ = "DOLAR" => TRUE



4.32.	Nodo #2463 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2461
Salidas hacia nodos: 2482 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
$Seguro Existente$ = 1 => TRUE



4.33.	Nodo #2592 - Rule Engine [Regla de negocio]
Etiqueta / anotaciÃ³n KNIME: Correccion Con Documento

PropÃ³sito funcional: Correccion Con Documento. Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2385
Salidas hacia nodos: 1941 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=detalleDocumentos; new-column-name=prediction Reglas de negocio:
$Certificado$ IN (274933) => "CON DOCUMENTO" TRUE => $detalleDocumentos$

4.34.	Nodo #2389 - Math Formula [CÃ¡lculo numÃ©rico]
PropÃ³sito funcional: Calcula o reemplaza valores numÃ©ricos a partir de fÃ³rmulas. Entradas desde nodos: 2388
Salidas hacia nodos: 2390 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: $Prima Mensual$*26.5631

Columna reemplazada/creada: new column; append_column=false

4.35.	Nodo #2395 - String to Number [ConversiÃ³n tipo dato]
PropÃ³sito funcional: Convierte tipos de dato para permitir cÃ¡lculos, joins o validaciones. Entradas desde nodos: 2394
Salidas hacia nodos: 2393 CÃ³digo / lÃ³gica implementada:
Convierte columnas configuradas desde texto a tipo numÃ©rico.



4.36.	Nodo #2405 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2401, 2413
Salidas hacia nodos: 2406 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.Info_Cuenta: NÃºmero de Cuenta(2) = right.%%65279NUMCUENTA Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: %%65279NUMCUENTA, MONTO_LPS, ESTADO, CARTERA

4.37.	Nodo #2482 - String to Number [ConversiÃ³n tipo dato]
PropÃ³sito funcional: Convierte tipos de dato para permitir cÃ¡lculos, joins o validaciones. Entradas desde nodos: 2463
Salidas hacia nodos: 2462 CÃ³digo / lÃ³gica implementada:
Convierte columnas configuradas desde texto a tipo numÃ©rico.



4.38.	Nodo #2390 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2389
Salidas hacia nodos: 2391 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=Prima Mensual; new-column-name=prediction Reglas de negocio:
$NUMEROCERTIFICADO$ > 0 => $new column$ TRUE => $Prima Mensual$

4.39.	Nodo #1941 - Rule Engine [Regla de negocio]
Etiqueta / anotaciÃ³n KNIME: Correccion Documento

PropÃ³sito funcional: Correccion Documento. Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2592
Salidas hacia nodos: 2368 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=Certificado; new-column-name=prediction Reglas de negocio:
$Certificado$ = 89714 AND $Cliente$ = "WENDY XIOMARA PEREIRA SANCHEZ" => 897141

TRUE => $Certificado$



4.40.	Nodo #2406 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 2405
Salidas hacia nodos: 2407 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: upperCase($Propietario: Nombre completo$)

Columna reemplazada/creada: Propietario: Nombre completo; append_column=true; return_type=java.lang.String



4.41.	Nodo #2393 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2395, 2587
Salidas hacia nodos: 2396 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.new column = right.CODIGOEMPLEADO

Columnas join de derecha removidas: true; columnas join izquierda removidas: false

Columnas agregadas desde tabla derecha: CODIGOEMPLEADO, NOMBRE COMPLETO, CODIGOAGENCIAT24, NOMBRE AGENCIA



4.42.	Nodo #2391 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2390
Salidas hacia nodos: 2392 CÃ³digo / lÃ³gica implementada:

Columnas incluidas: Ã¯Â»Â¿FECHAULTIMOPAGO, PRIMAANUALIZADA, ESTADOCERTIFICADO, FECHAVENTA, NUMEROIDENTIFICACION, NUMEROCUENTA, SUCURSAL, EMPLEADO, DESCRIPCIONPRODUCTO, NUMEROCERTIFICADO, DESCRIPCIONPLAN, MONEDAPOLIZA, DESCRIESTADOCERT, NOMBREEMPLEADO, NOMBRESCLIENTE, APELLIDO1CLIENTE, APELLIDO2CLIENTE, FECHAPRIMERPAGO, VALIDACION_PRIMA, Prima Mensual

Columnas excluidas: new column

OpciÃ³n de enforcement: EnforceExclusion



4.43.	Nodo #2462 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2482, 2486
Salidas hacia nodos: 2464 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.Numero de Gestion = right.%%65279NÃºmero de GestiÃ³n Columnas join de derecha removidas: true; columnas join izquierda removidas: false
Columnas agregadas desde tabla derecha: Fecha Completado, NÃºmero de Cuenta, Propietario del caso



4.44.	Nodo #2392 - Concatenate [UniÃ³n vertical]
PropÃ³sito funcional: Consolida varias tablas con estructura compatible en una sola salida. Entradas desde nodos: 2387, 2391
Salidas hacia nodos: 2559 CÃ³digo / lÃ³gica implementada:
UniÃ³n vertical de tablas de entrada. intersection_of_columns=false



4.45.	Nodo #2368 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 1941
Salidas hacia nodos: 2560 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=detalleDocumentos; new-column-name=prediction Reglas de negocio:
$usuarioIngresoCert$ = "dynamo.hn.ws" => "CON DOCUMENTO" TRUE => $detalleDocumentos$

4.46.	Nodo #2396 - Column Rename (deprecated) [Renombrado de columnas]
PropÃ³sito funcional: Estandariza nombres de columnas para salida o cruces posteriores. Entradas desde nodos: 2393
Salidas hacia nodos: 2071

CÃ³digo / lÃ³gica implementada:

INICIO_ENDOSO -> FECHA_APERTURA

new column -> COD_EMPLEADO CODIGOAGENCIAT24 -> COD_AGENCIA VENDEDOR -> NOMBRE_COLABORADOR CODMONEDA -> MONEDA

4.47.	Nodo #2464 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2462
Salidas hacia nodos: 2483 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Seguro Existente, GestiÃ³n: Numero de Gestion, Fecha Completado, NÃºmero de Cuenta, Propietario del caso

Columnas excluidas: GestiÃ³n: NÃºmero de GestiÃ³n, Etapa de GestiÃ³n: Nombre de Etapa de GestiÃ³n, Tiene seguro de deuda, GestiÃ³n: NÃºmero de GestiÃ³n_Arr[0], Cliente (Account): Nombre de la cliente

OpciÃ³n de enforcement: EnforceExclusion



4.48.	Nodo #2407 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2406
Salidas hacia nodos: 2408 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
MISSING $MONTO_LPS$ => TRUE



4.49.	Nodo #2559 - Rule Engine [Regla de negocio]
Etiqueta / anotaciÃ³n KNIME: Correccion

PropÃ³sito funcional: Correccion. Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2392
Salidas hacia nodos: 1065 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=NUMEROCERTIFICADO; new-column-name=prediction Reglas de negocio:
$NUMEROCERTIFICADO$ = 89714 AND $NOMBRESCLIENTE$ = "WENDY XIOMARA" => 897141 TRUE => $NUMEROCERTIFICADO$

4.50.	Nodo #2560 - Rule Engine [Regla de negocio]
Etiqueta / anotaciÃ³n KNIME: Correccion

PropÃ³sito funcional: Correccion. Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2368
Salidas hacia nodos: 2575 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=Codigo Agencia; new-column-name=prediction Reglas de negocio:
$Certificado$ IN (262705,88554) => 70 TRUE => $Codigo Agencia$

4.51.	Nodo #2483 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2464, 2481
Salidas hacia nodos: 2465 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.NÃºmero de Cuenta = right.%%65279NUMCUENTA

Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: SubProducto

4.52.	Nodo #1342 - Column Rename (deprecated) [Renombrado de columnas]
PropÃ³sito funcional: Estandariza nombres de columnas para salida o cruces posteriores. Entradas desde nodos: 1340
Salidas hacia nodos: 1550 CÃ³digo / lÃ³gica implementada:
%%65279CUSTOMER_ID -> Perfil

TARGET -> Target



4.53.	Nodo #2071 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2068, 2396
Salidas hacia nodos: 2398 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: trim(left.NUMERO_IDENTIDAD) = trim(right.LEGAL_ID). En KNIME, NUMERO_IDENTIDAD viene como StringCell desde los File Reader #2067/#2573; no debe tiparse como numero.

Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: TARGET, GENDER

4.54.	Nodo #2408 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2068, 2407
Salidas hacia nodos: 2409 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.IDENTIDAD = right.LEGAL_ID

Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: %%65279CUSTOMER_ID, NAME, TARGET, GENDER

4.55.	Nodo #1065 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2559
Salidas hacia nodos: 1066 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: %%65279FECHAULTIMOPAGO, PRIMAANUALIZADA, NUMEROIDENTIFICACION, DESCRIPCIONPRODUCTO, NUMEROCERTIFICADO, NOMBRE_CLIENTE_COMPLETO, FECHAPRIMERPAGO, VALIDACION_PRIMA, Prima Mensual

Columnas excluidas: ESTADOCERTIFICADO, FECHAVENTA, NUMEROCUENTA, SUCURSAL, EMPLEADO, DESCRIPCIONPLAN, MONEDAPOLIZA, DESCRIESTADOCERT, NOMBREEMPLEADO, NOMBRESCLIENTE, APELLIDO1CLIENTE, APELLIDO2CLIENTE, FECHAULTIMOPAGO, Cliente, Col25

OpciÃ³n de enforcement: EnforceExclusion



4.56.	Nodo #2465 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2401, 2483
Salidas hacia nodos: 2466 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.NÃºmero de Cuenta = right.%%65279NUMCUENTA

Columnas join de derecha removidas: true; columnas join izquierda removidas: false

Columnas agregadas desde tabla derecha: %%65279NUMCUENTA, MONTO_LPS, IDENTIDAD, ESTADO, CARTERA



4.57.	Nodo #2575 - Rule Engine [Regla de negocio]
Etiqueta / anotaciÃ³n KNIME: Correccion

PropÃ³sito funcional: Correccion. Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2560
Salidas hacia nodos: 1297 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=usuarioIngresoCert; new-column-name=prediction Reglas de negocio:
$Certificado$ = 262705 => "hn24554"

$Certificado$ = 88554 => "hn24554" TRUE => $usuarioIngresoCert$

4.58.	Nodo #1066 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 1065, 1297
Salidas hacia nodos: 1209 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.NUMEROCERTIFICADO = right.Certificado AND left.DESCRIPCIONPRODUCTO = right.Producto Columnas join de derecha removidas: true; columnas join izquierda removidas: false
Columnas agregadas desde tabla derecha: Moneda, Region, Agencia, Producto, Poliza, Certificado, Tipo de Cuenta, Plan, Identidad, Cliente, Sexo, Edad, Suma Aseg., Prima/Cuota, Fec. Emision, Prima Anualizada, numeroCuenta, fechaInicioVigenciaCert, fechaInicioCobroCert, ultimoPago, descriEstadoCert, fechaNacimiento, edadVentaCert, edadActual, telefono, nombreEmpleado, nombreEmpleadoActivacion, fechaIngresoCert, usuarioIngresoCert, usuarioCancelacion, usuarioUltMod, detalleDocumento



4.59.	Nodo #2398 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2071
Salidas hacia nodos: 2397 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=GENDER; new-column-name=Genero Reglas de negocio:
$GENDER$ = 1 => "Masculino"

$GENDER$ = 2 => "Femenino" TRUE => "No Aplica"

4.60.	Nodo #2466 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas.

Entradas desde nodos: 2465

Salidas hacia nodos: 2467 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
MISSING $MONTO_LPS$ => TRUE



4.61.	Nodo #1297 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2575
Salidas hacia nodos: 1066 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
$detalleDocumentos$ = "SIN DOCUMENTO" => TRUE



4.62.	Nodo #2409 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2408, 2587
Salidas hacia nodos: 2471 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.Propietario: Nombre completo = right.NOMBRE COMPLETO Columnas join de derecha removidas: true; columnas join izquierda removidas: false
Columnas agregadas desde tabla derecha: CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA



4.63.	Nodo #1209 - Rule Engine [Regla de negocio]
Etiqueta / anotaciÃ³n KNIME: Correccion Usuario

PropÃ³sito funcional: Correccion Usuario. Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 1066
Salidas hacia nodos: 2597 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=usuarioIngresoCert; new-column-name=prediction Reglas de negocio:
$usuarioIngresoCert$ = "hn06122" => "embenitez"

$usuarioIngresoCert$ = "hn06163" => "dmmatute"

$usuarioIngresoCert$ = "hn13669" => "fibaca"

TRUE =>$usuarioIngresoCert$



4.64.	Nodo #2467 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 2466
Salidas hacia nodos: 2468 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: upperCase($Propietario del caso$)

Columna reemplazada/creada: Propietario del caso; append_column=true; return_type=java.lang.String



4.65.	Nodo #1945 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 2587
Salidas hacia nodos: 1948, 2046, 2037 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: lowerCase($USUARIORED$)

Columna reemplazada/creada: USUARIORED; append_column=true; return_type=java.lang.String



4.66.	Nodo #2471 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2409
Salidas hacia nodos: 2476 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Fecha Completado, Propietario: Nombre completo, SubProducto Cargo Recurrente: Valor, Info_Cuenta: NÃºmero de Cuenta(2), NÃºmero de GestiÃ³n_Arr[1], MONTO_LPS, IDENTIDAD, ESTADO, CARTERA, %%65279CUSTOMER_ID, NAME, TARGET, GENDER, CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

Columnas excluidas: NÃºmero de GestiÃ³n, Nombre de GestiÃ³n, Creado por: Nombre completo, Ãrea, Info_Cuenta: NÃºmero de Cuenta, Producto Cargo Recurrente: Valor, Tipo: Valor, Activa, NÃºmero de GestiÃ³n_Arr[0]

OpciÃ³n de enforcement: EnforceExclusion



4.67.	Nodo #2397 - String to Date/Time (legacy) [ConversiÃ³n fecha]
PropÃ³sito funcional: Convierte campos de texto a fecha/hora. Entradas desde nodos: 2398
Salidas hacia nodos: 1080 CÃ³digo / lÃ³gica implementada:
selected-column: FECHA_APERTURA

new-column-name: FECHA_APERTURA_time

replace-time-column: true date-format: yyyy-MM-dd

4.68.	Nodo #2597 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 1209
Salidas hacia nodos: 1067 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=Prima Mensual; new-column-name=prediction Reglas de negocio:
$FRECUENCIA_PAGO$ = "ANUAL" => $PRIMAANUALIZADA$

TRUE => $Prima Mensual$



4.69.	Nodo #2476 - String to Date/Time (legacy) [ConversiÃ³n fecha]
PropÃ³sito funcional: Convierte campos de texto a fecha/hora. Entradas desde nodos: 2471
Salidas hacia nodos: 2470 CÃ³digo / lÃ³gica implementada:
selected-column: Fecha Completado

new-column-name: Fecha Completado_time replace-time-column: true
date-format: dd/MM/yyyy



4.70.	Nodo #2468 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2467, 2587
Salidas hacia nodos: 2469 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.Propietario del caso = right.NOMBRE COMPLETO

Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

4.71.	Nodo #1067 - String to Date/Time (legacy) [ConversiÃ³n fecha]
PropÃ³sito funcional: Convierte campos de texto a fecha/hora.

Entradas desde nodos: 2597

Salidas hacia nodos: 1068 CÃ³digo / lÃ³gica implementada:
selected-column: FECHAPRIMERPAGO

new-column-name: FECHAPRIMERPAGO_time replace-time-column: true
date-format: yyyyy-MM-dd



4.72.	Nodo #1080 - XLS Sheet Appender (deprecated) [Salida / escritura]
PropÃ³sito funcional: Escribe la salida procesada en el archivo Excel final. Entradas desde nodos: 2397
Salidas hacia nodos: Salida final o rama terminal CÃ³digo / lÃ³gica implementada:
filename: C:\Users\lflores\Desktop\Rutas2020\Salidas\Seguros_Varios_(3).xlsx sheetname: AUTO
do_not_overwrite_sheet: false file_must_exist: false open_file: false

4.73.	Nodo #2470 - Column Rename (deprecated) [Renombrado de columnas]
PropÃ³sito funcional: Estandariza nombres de columnas para salida o cruces posteriores. Entradas desde nodos: 2476
Salidas hacia nodos: 2474 CÃ³digo / lÃ³gica implementada:
Info_Cuenta: NÃºmero de Cuenta(2) -> NÃºmero de Cuenta Propietario: Nombre completo -> Propietario del caso NÃºmero de GestiÃ³n_Arr[1] -> Numero de Gestion SubProducto Cargo Recurrente: Valor -> SubProducto

4.74.	Nodo #2469 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2068, 2468
Salidas hacia nodos: 2472 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.IDENTIDAD = right.LEGAL_ID

Columnas join de derecha removidas: true; columnas join izquierda removidas: false

Columnas agregadas desde tabla derecha: %%65279CUSTOMER_ID, NAME, TARGET, GENDER



4.75.	Nodo #1068 - Column Rename (deprecated) [Renombrado de columnas]
PropÃ³sito funcional: Estandariza nombres de columnas para salida o cruces posteriores. Entradas desde nodos: 1067
Salidas hacia nodos: 1563 CÃ³digo / lÃ³gica implementada:
DESCRIPCIONPRODUCTO -> descripcion Producto Plan -> Descripcion Plan
FECHAPRIMERPAGO -> Fecha

NUMEROIDENTIFICACION -> Numero Identidad VALIDACION_PRIMA -> Validacion Prima NUMEROCERTIFICADO -> Numero Certificado Prima Mensual -> Valor Prima

4.76.	Nodo #2472 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2469
Salidas hacia nodos: 2473 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Numero de Gestion, NÃºmero de Cuenta, Propietario del caso, Fecha_Entrega, SubProducto, MONTO_LPS, IDENTIDAD, ESTADO, CARTERA, CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA, %%65279CUSTOMER_ID, NAME, TARGET, GENDER

Columnas excluidas: Seguro Existente, IdentificaciÃ³n OpciÃ³n de enforcement: EnforceExclusion

4.77.	Nodo #1563 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 1068
Salidas hacia nodos: 1070 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
$Validacion Prima$ ="PRIMA PAGADA" => TRUE



4.78.	Nodo #2473 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas.

Entradas desde nodos: 2472 Salidas hacia nodos: 2477 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
MISSING $CODIGOAGENCIAT24$ => TRUE



4.79.	Nodo #1070 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 1563
Salidas hacia nodos: 1072 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Numero Identidad, descripcion Producto, Numero Certificado, Fecha, Validacion Prima, Valor Prima, Moneda, Region, Codigo Agencia, Agencia, Poliza, Tipo de Cuenta, Descripcion Plan, Cliente, Sexo, Edad, Suma Aseg., Prima/Cuota, Fec. Emision, Prima Anualizada, numeroCuenta, fechaInicioVigenciaCert, fechaInicioCobroCert, ultimoPago, descriEstadoCert, fechaNacimiento, edadVentaCert, edadActual, telefono, codigoEmpleado, nombreEmpleado, puestoEmpleado, codigoEmpleadoActivacion, nombreEmpleadoActivacion, puestoEmpleadoActivacion, fechaIngresoCert, usuarioIngresoCert, usuarioCancelacion, usuarioUltMod, detalleDocumentos, tipoSucursal, codigoPlan, codigoPoliza, FRECUENCIA_PAGO

Columnas excluidas: Col19, Col20, Col21, Col22, Col23, Col24, Identidad, FECHAULTIMOPAGO, PRIMAANUALIZADA, ESTADOCERTIFICADO, SUCURSAL, EMPLEADO, NOMBREEMPLEADO, NOMBRESCLIENTE, APELLIDO1CLIENTE, APELLIDO2CLIENTE, DIRECCIONCLIENTE, DEPARTAMENTOCLIENTE, MUNICIPIOCLIENTE, CIUDADCLIENTE, CORREOCLIENTE, ENTIDAD1, ENTIDAD2

OpciÃ³n de enforcement: EnforceExclusion



4.80.	Nodo #2477 - String to Date/Time (legacy) [ConversiÃ³n fecha]
PropÃ³sito funcional: Convierte campos de texto a fecha/hora. Entradas desde nodos: 2473
Salidas hacia nodos: 2474 CÃ³digo / lÃ³gica implementada:
selected-column: Fecha Completado

new-column-name: Fecha Completado_time replace-time-column: true
date-format: yyyy-MM-dd



4.81.	Nodo #1072 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 1070
Salidas hacia nodos: 1920 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: replace($codigoEmpleado$,"hn" ,"" )

Columna reemplazada/creada: CodigoEmpleado_2; append_column=false; return_type=java.lang.String



4.82.	Nodo #1920 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 1072
Salidas hacia nodos: 1073 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: replace($CodigoEmpleado_2$,"HN" ,"" )

Columna reemplazada/creada: CodigoEmpleado_2; append_column=true; return_type=java.lang.String



4.83.	Nodo #2474 - Concatenate [UniÃ³n vertical]
PropÃ³sito funcional: Consolida varias tablas con estructura compatible en una sola salida. Entradas desde nodos: 2470, 2477
Salidas hacia nodos: 2426 CÃ³digo / lÃ³gica implementada:
UniÃ³n vertical de tablas de entrada. intersection_of_columns=false



4.84.	Nodo #1073 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 1920
Salidas hacia nodos: 1921 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: replace($CodigoEmpleado_2$,"SINCOD" ,"" )

Columna reemplazada/creada: CodigoEmpleado_2; append_column=true; return_type=java.lang.String



4.85.	Nodo #2426 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 2425, 2474
Salidas hacia nodos: 2427 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.NÃºmero de Cuenta = right.Info_Cuenta: NÃºmero de Cuenta(2) Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: Fecha Pagado

4.86.	Nodo #1921 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 1073
Salidas hacia nodos: 2035, 2034 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: upperCase($nombreEmpleado$)

Columna reemplazada/creada: nombreEmpleado; append_column=true; return_type=java.lang.String



4.87.	Nodo #2427 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2426
Salidas hacia nodos: 2428 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
MISSING $Fecha Pagado$ => TRUE



4.88.	Nodo #2035 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 1921
Salidas hacia nodos: 2036 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
$usuarioIngresoCert$ IN ("robot.hn.ws","dynamo.hn.ws") => TRUE



4.89.	Nodo #2034 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 1921
Salidas hacia nodos: 1948 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
$usuarioIngresoCert$ = "robot.hn.ws" => TRUE

4.90.	Nodo #2428 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2427
Salidas hacia nodos: 2475 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: NÃºmero de GestiÃ³n, Nombre de GestiÃ³n, Fecha Completado, Creado por: Nombre completo, Propietario: Nombre completo, Ãrea, SubProducto Cargo Recurrente: Valor, Info_Cuenta: NÃºmero de Cuenta, Info_Cuenta: NÃºmero de Cuenta(2), Producto Cargo Recurrente: Valor, Tipo: Valor, Activa, NÃºmero de GestiÃ³n_Arr[0], NÃºmero de GestiÃ³n_Arr[1], MONTO_LPS, IDENTIDAD, ESTADO, CARTERA, %%65279CUSTOMER_ID, NAME, TARGET, GENDER, CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

Columnas excluidas: Fecha Pagado

OpciÃ³n de enforcement: EnforceExclusion



4.91.	Nodo #2036 - String to Number [ConversiÃ³n tipo dato]
PropÃ³sito funcional: Convierte tipos de dato para permitir cÃ¡lculos, joins o validaciones. Entradas desde nodos: 2035
Salidas hacia nodos: 2039 CÃ³digo / lÃ³gica implementada:
Convierte columnas configuradas desde texto a tipo numÃ©rico.



4.92.	Nodo #1948 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 1945, 2034
Salidas hacia nodos: 2041 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.usuarioIngresoCert = right.USUARIORED

Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

4.93.	Nodo #2039 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2036
Salidas hacia nodos: 2520 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=CodigoEmpleado_2; new-column-name=CODIGOEMPLEADO Reglas de negocio:

$CodigoEmpleado_2$>0 => $CodigoEmpleado_2$



4.94.	Nodo #2041 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 1948
Salidas hacia nodos: 2521 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Ã¯Â»Â¿FECHAULTIMOPAGO, Numero Identidad, descripcion Producto, Numero Certificado, Fecha, Validacion Prima, Valor Prima, Moneda, Region, Codigo Agencia, Agencia, Poliza, Tipo de Cuenta, Descripcion Plan, Cliente, Sexo, Edad, Suma Aseg., Prima/Cuota, Fec. Emision, Prima Anualizada, numeroCuenta, fechaInicioVigenciaCert, fechaInicioCobroCert, ultimoPago, descriEstadoCert, fechaNacimiento, edadVentaCert, edadActual, telefono, codigoEmpleado, nombreEmpleado, codigoEmpleadoActivacion, nombreEmpleadoActivacion, fechaIngresoCert, usuarioIngresoCert, usuarioCancelacion, usuarioUltMod, detalleDocumento, CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

Columnas excluidas: CodigoEmpleado_2 OpciÃ³n de enforcement: EnforceExclusion

4.95.	Nodo #2475 - GroupBy [AgregaciÃ³n]
PropÃ³sito funcional: Agrupa registros y calcula valores agregados. Entradas desde nodos: 2428
Salidas hacia nodos: 2410 CÃ³digo / lÃ³gica implementada:
columnNamePolicy: Keep original name(s) grouByColumns_Internals/SettingsModelID: SMID_filterString grouByColumns_Internals/EnabledStatus: true grouByColumns/keep_all_columns_selected: false grouByColumns/InclList/0: Numero de Gestion grouByColumns/ExclList/0: Fecha Completado grouByColumns/ExclList/1: Propietario del caso grouByColumns/ExclList/2: SubProducto grouByColumns/ExclList/3: NÃºmero de Cuenta grouByColumns/ExclList/4: MONTO_LPS grouByColumns/ExclList/5: IDENTIDAD grouByColumns/ExclList/6: ESTADO
grouByColumns/ExclList/7: CARTERA grouByColumns/ExclList/8: %%65279CUSTOMER_ID grouByColumns/ExclList/9: NAME grouByColumns/ExclList/10: TARGET grouByColumns/ExclList/11: GENDER grouByColumns/ExclList/12: CODIGOEMPLEADO

grouByColumns/ExclList/13: CODIGOAGENCIAT24 grouByColumns/ExclList/14: NOMBRE AGENCIA aggregationColumn/columnNames/0: Propietario del caso aggregationColumn/columnNames/1: MONTO_LPS aggregationColumn/columnNames/2: IDENTIDAD aggregationColumn/columnNames/3: ESTADO aggregationColumn/columnNames/4: CARTERA aggregationColumn/columnNames/5: %%65279CUSTOMER_ID aggregationColumn/columnNames/6: NAME aggregationColumn/columnNames/7: TARGET aggregationColumn/columnNames/8: GENDER aggregationColumn/columnNames/9: CODIGOEMPLEADO aggregationColumn/columnNames/10: CODIGOAGENCIAT24 aggregationColumn/columnNames/11: NOMBRE AGENCIA aggregationColumn/columnNames/12: NÃºmero de Cuenta aggregationColumn/columnNames/13: Fecha Completado aggregationColumn/columnNames/14: SubProducto
aggregationColumn/columnTypes/0/cell_class: org.knime.core.data.def.StringCell aggregationColumn/columnTypes/0/is_null: false aggregationColumn/columnTypes/1/cell_class: org.knime.core.data.def.DoubleCell aggregationColumn/columnTypes/1/is_null: false aggregationColumn/columnTypes/2/cell_class: org.knime.core.data.def.StringCell aggregationColumn/columnTypes/2/is_null: false aggregationColumn/columnTypes/3/cell_class: org.knime.core.data.def.IntCell aggregationColumn/columnTypes/3/is_null: false aggregationColumn/columnTypes/4/cell_class: org.knime.core.data.def.IntCell aggregationColumn/columnTypes/4/is_null: false aggregationColumn/columnTypes/5/cell_class: org.knime.core.data.def.IntCell aggregationColumn/columnTypes/5/is_null: false aggregationColumn/columnTypes/6/cell_class: org.knime.core.data.def.StringCell aggregationColumn/columnTypes/6/is_null: false aggregationColumn/columnTypes/7/cell_class: org.knime.core.data.def.IntCell aggregationColumn/columnTypes/7/is_null: false aggregationColumn/columnTypes/8/cell_class: org.knime.core.data.def.IntCell aggregationColumn/columnTypes/8/is_null: false aggregationColumn/columnTypes/9/cell_class: org.knime.core.data.def.IntCell aggregationColumn/columnTypes/9/is_null: false
aggregationColumn/columnTypes/10/cell_class: org.knime.core.data.def.DoubleCell

aggregationColumn/columnTypes/10/is_null: false aggregationColumn/columnTypes/11/cell_class: org.knime.core.data.def.StringCell aggregationColumn/columnTypes/11/is_null: false aggregationColumn/columnTypes/12/cell_class: org.knime.core.data.def.StringCell

4.96.	Nodo #2520 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2039
Salidas hacia nodos: 2037 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=CODIGOEMPLEADO; new-column-name=Forma_Ingreso_Seguro Reglas de negocio:
$Numero Certificado$ > 0 => "Digital"



4.97.	Nodo #2521 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2041
Salidas hacia nodos: 2042 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=CODIGOEMPLEADO; new-column-name=Forma_Ingreso_Seguro Reglas de negocio:
$Numero Certificado$ > 0 => "Manual"



4.98.	Nodo #2410 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2475
Salidas hacia nodos: 2411 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
MISSING $CODIGOAGENCIAT24$ => TRUE



4.99.	Nodo #2037 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 1945, 2520
Salidas hacia nodos: 2040

CÃ³digo / lÃ³gica implementada:

Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.CodigoEmpleado_2 = right.CODIGOEMPLEADO

Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

4.100.	Nodo #2411 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2410
Salidas hacia nodos: 2412 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=NOMBRE AGENCIA; new-column-name=Genero Reglas de negocio:
$GENDER$ = 1 => "Masculino"

$GENDER$ = 2 => "Femenino"



4.101.	Nodo #2040 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2037
Salidas hacia nodos: 2042 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Ã¯Â»Â¿FECHAULTIMOPAGO, Numero Identidad, descripcion Producto, Numero Certificado, Fecha, Validacion Prima, Valor Prima, Moneda, Region, Codigo Agencia, Agencia, Poliza, Tipo de Cuenta, Descripcion Plan, Cliente, Sexo, Edad, Suma Aseg., Prima/Cuota, Fec. Emision, Prima Anualizada, numeroCuenta, fechaInicioVigenciaCert, fechaInicioCobroCert, ultimoPago, descriEstadoCert, fechaNacimiento, edadVentaCert, edadActual, telefono, codigoEmpleado, nombreEmpleado, codigoEmpleadoActivacion, nombreEmpleadoActivacion, fechaIngresoCert, usuarioIngresoCert, usuarioCancelacion, usuarioUltMod, detalleDocumento, CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

Columnas excluidas: CodigoEmpleado_2 OpciÃ³n de enforcement: EnforceExclusion

4.102.	Nodo #2042 - Concatenate [UniÃ³n vertical]
PropÃ³sito funcional: Consolida varias tablas con estructura compatible en una sola salida. Entradas desde nodos: 2040, 2521
Salidas hacia nodos: 2043, 2044 CÃ³digo / lÃ³gica implementada:
UniÃ³n vertical de tablas de entrada. intersection_of_columns=false



4.103.	Nodo #2412 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas.

Entradas desde nodos: 2411 Salidas hacia nodos: 2414 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Fecha Completado, Propietario: Nombre completo, SubProducto Cargo Recurrente: Valor, Info_Cuenta: NÃºmero de Cuenta(2), NÃºmero de GestiÃ³n_Arr[1], MONTO_LPS, IDENTIDAD, %%65279CUSTOMER_ID, NAME, TARGET, CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA, Genero

Columnas excluidas: NÃºmero de GestiÃ³n, Nombre de GestiÃ³n, Creado por: Nombre completo, Ãrea, Info_Cuenta: NÃºmero de Cuenta, Producto Cargo Recurrente: Valor, Tipo: Valor, Activa, NÃºmero de GestiÃ³n_Arr[0], ESTADO, CARTERA, GENDER

OpciÃ³n de enforcement: EnforceExclusion



4.104.	Nodo #2044 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2042
Salidas hacia nodos: 2045 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
MISSING $CODIGOAGENCIAT24$ => TRUE



4.105.	Nodo #2043 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2042
Salidas hacia nodos: 2047 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
MISSING $CODIGOAGENCIAT24$ => TRUE



4.106.	Nodo #2045 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2044
Salidas hacia nodos: 2046 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Ã¯Â»Â¿FECHAULTIMOPAGO, Numero Identidad, descripcion Producto, Numero Certificado, Fecha, Validacion Prima, Valor Prima, Moneda, Region, Codigo Agencia, Agencia, Poliza, Tipo de Cuenta, Descripcion Plan, Cliente, Sexo, Edad, Suma Aseg., Prima/Cuota, Fec. Emision, Prima Anualizada, numeroCuenta, fechaInicioVigenciaCert, fechaInicioCobroCert, ultimoPago, descriEstadoCert, fechaNacimiento, edadVentaCert, edadActual, telefono, codigoEmpleado, nombreEmpleado, codigoEmpleadoActivacion, nombreEmpleadoActivacion, fechaIngresoCert, usuarioIngresoCert, usuarioCancelacion, usuarioUltMod, detalleDocumento

Columnas excluidas: CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

OpciÃ³n de enforcement: EnforceExclusion



4.107.	Nodo #2414 - XLS Sheet Appender (deprecated) [Salida / escritura]
PropÃ³sito funcional: Escribe la salida procesada en el archivo Excel final. Entradas desde nodos: 2412
Salidas hacia nodos: Salida final o rama terminal CÃ³digo / lÃ³gica implementada:
filename: C:\Users\lflores\Desktop\Rutas2020\Salidas\Seguros_Varios_(3).xlsx sheetname: PAF
do_not_overwrite_sheet: false file_must_exist: false open_file: false

4.108.	Nodo #2046 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 1945, 2045
Salidas hacia nodos: 2047 CÃ³digo / lÃ³gica implementada:
Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.nombreEmpleado = right.NOMBRE COMPLETO

Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: CODIGOEMPLEADO, CODIGOAGENCIAT24, NOMBRE AGENCIA

4.109.	Nodo #2047 - Concatenate [UniÃ³n vertical]
PropÃ³sito funcional: Consolida varias tablas con estructura compatible en una sola salida. Entradas desde nodos: 2043, 2046
Salidas hacia nodos: 1160 CÃ³digo / lÃ³gica implementada:
UniÃ³n vertical de tablas de entrada. intersection_of_columns=false



4.110. Nodo #2429 - Eliminado [Ajuste de flujo]
Propósito funcional: Se elimina la fuente Historico Seguros del flujo SEGUROS_INXU. Los nodos 2430 y 2431 ya no consumen esta fuente; el tramo queda conectado directamente desde 1550 hacia 2050.


4.111. Nodo #1160 - Rule-based Row Filter [Filtro de filas]
PropÃ³sito funcional: Filtra registros que cumplen condiciones especÃ­ficas. Entradas desde nodos: 2047
Salidas hacia nodos: 2515 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=; new-column-name= Reglas de filtrado:
MISSING $Moneda$ => TRUE



4.112.	Nodo #2515 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 1160
Salidas hacia nodos: 2522 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=Numero Certificado; new-column-name=prediction Reglas de negocio:
$usuarioIngresoCert$ = "hn28464" AND $Numero Certificado$ = 26062 => 260621 TRUE => $Numero Certificado$

4.113.	Nodo #2522 - GroupBy [AgregaciÃ³n]
PropÃ³sito funcional: Agrupa registros y calcula valores agregados. Entradas desde nodos: 2515
Salidas hacia nodos: 1078 CÃ³digo / lÃ³gica implementada:
columnNamePolicy: Keep original name(s) grouByColumns_Internals/SettingsModelID: SMID_filterString grouByColumns_Internals/EnabledStatus: true grouByColumns/keep_all_columns_selected: false grouByColumns/InclList/0: Numero Certificado grouByColumns/InclList/1: Cliente

grouByColumns/ExclList/0: Numero Identidad grouByColumns/ExclList/1: descripcion Producto grouByColumns/ExclList/2: Fecha grouByColumns/ExclList/3: Validacion Prima grouByColumns/ExclList/4: Valor Prima grouByColumns/ExclList/5: Moneda grouByColumns/ExclList/6: Region grouByColumns/ExclList/7: Codigo Agencia grouByColumns/ExclList/8: Agencia grouByColumns/ExclList/9: Poliza grouByColumns/ExclList/10: Tipo de Cuenta grouByColumns/ExclList/11: Descripcion Plan grouByColumns/ExclList/12: Sexo grouByColumns/ExclList/13: Edad grouByColumns/ExclList/14: Suma Aseg. grouByColumns/ExclList/15: Prima/Cuota grouByColumns/ExclList/16: Fec. Emision grouByColumns/ExclList/17: Prima Anualizada grouByColumns/ExclList/18: numeroCuenta grouByColumns/ExclList/19: fechaInicioVigenciaCert grouByColumns/ExclList/20: fechaInicioCobroCert grouByColumns/ExclList/21: ultimoPago grouByColumns/ExclList/22: descriEstadoCert grouByColumns/ExclList/23: fechaNacimiento grouByColumns/ExclList/24: edadVentaCert grouByColumns/ExclList/25: edadActual grouByColumns/ExclList/26: telefono grouByColumns/ExclList/27: codigoEmpleado grouByColumns/ExclList/28: nombreEmpleado grouByColumns/ExclList/29: puestoEmpleado grouByColumns/ExclList/30: codigoEmpleadoActivacion grouByColumns/ExclList/31: nombreEmpleadoActivacion grouByColumns/ExclList/32: puestoEmpleadoActivacion grouByColumns/ExclList/33: fechaIngresoCert grouByColumns/ExclList/34: usuarioIngresoCert grouByColumns/ExclList/35: usuarioCancelacion grouByColumns/ExclList/36: usuarioUltMod
grouByColumns/ExclList/37: detalleDocumentos

grouByColumns/ExclList/38: tipoSucursal grouByColumns/ExclList/39: codigoPlan grouByColumns/ExclList/40: codigoPoliza grouByColumns/ExclList/41: FRECUENCIA_PAGO grouByColumns/ExclList/42: CODIGOEMPLEADO grouByColumns/ExclList/43: Forma_Ingreso_Seguro grouByColumns/ExclList/44: CODIGOAGENCIAT24 grouByColumns/ExclList/45: NOMBRE AGENCIA aggregationColumn/columnNames/0: Numero Identidad aggregationColumn/columnNames/1: descripcion Producto aggregationColumn/columnNames/2: Fecha aggregationColumn/columnNames/3: Validacion Prima aggregationColumn/columnNames/4: Valor Prima aggregationColumn/columnNames/5: Moneda aggregationColumn/columnNames/6: Region aggregationColumn/columnNames/7: Codigo Agencia

4.114.	Nodo #1078 - Metanode [Metanodo]
PropÃ³sito funcional: Ejecuta operaciÃ³n KNIME de tipo Metanode. Entradas desde nodos: 1553, 2522
Salidas hacia nodos: 1928

CÃ³digo / lÃ³gica implementada: sin parÃ¡metros relevantes extraÃ­bles desde settings.xml o lÃ³gica contenida en componente interno.


4.115.	Nodo #1928 - String Manipulation [TransformaciÃ³n texto]
PropÃ³sito funcional: Modifica valores de texto mediante expresiones KNIME. Entradas desde nodos: 1078
Salidas hacia nodos: 1550 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: lowerCase($usuarioIngresoCert$)

Columna reemplazada/creada: usuarioIngresoCert; append_column=true; return_type=java.lang.String



4.116.	Nodo #1550 - Joiner (deprecated) [Join / enriquecimiento]
PropÃ³sito funcional: Enriquece la tabla principal cruzÃ¡ndola con otra fuente por llaves configuradas. Entradas desde nodos: 1342, 1928
Salidas hacia nodos: 2050 CÃ³digo / lÃ³gica implementada:

Tipo de join: LeftOuterJoin

CondiciÃ³n de cruce: left.Numero Identidad = right.LEGAL_ID

Columnas join de derecha removidas: true; columnas join izquierda removidas: false Columnas agregadas desde tabla derecha: Perfil, Target
Columnas conservadas de tabla izquierda: Numero Certificado, Numero Identidad, descripcion Producto, Fecha, Validacion Prima, Valor Prima, Moneda, Region, Codigo Agencia, Agencia, Poliza, Tipo de Cuenta, Descripcion Plan, Cliente, Sexo, Edad, Suma Aseg., Fec. Emision, Prima Anualizada, numeroCuenta, fechaInicioVigenciaCert, fechaInicioCobroCert, ultimoPago, descriEstadoCert, fechaNacimiento, edadVentaCert, edadActual, nombreEmpleado, nombreEmpleadoActivacion, fechaIngresoCert, usuarioIngresoCert, usuarioCancelacion, usuarioUltMod, CODIGOEMPLEADO, FRECUENCIA_PAGO, Forma_Ingreso_Seguro, NOMBRE AGENCIA, COD_AGENCIA



4.117. Nodos #2430 y #2431 - Eliminados [Ajuste de flujo]
Propósito funcional: Se elimina el cruce contra Historico Seguros y el filtro por Validacion nula. El nodo 1550 alimenta directamente al nodo 2050.


4.119. Nodo #2050 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 1550
Salidas hacia nodos: 2062 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=detalleDocumento; new-column-name=Tipo Cuenta Cobro Prima Reglas de negocio:
$Tipo de Cuenta$ = "CUENTA NUM" => "Tarjeta de Credito"

TRUE => "Cuenta Pasivos"

4.120.	Nodo #2062 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2050
Salidas hacia nodos: 2063 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=Tipo Cuenta Cobro Prima; new-column-name=Factor_Medicion Reglas de negocio:
$Tipo Cuenta Cobro Prima$ = "Cuenta Pasivos"	AND $FRECUENCIA_PAGO$ = "MENSUAL" => 1

$Tipo Cuenta Cobro Prima$ = "Cuenta Pasivos"	AND $FRECUENCIA_PAGO$ = "ANUAL " => 1

$Tipo Cuenta Cobro Prima$ = "Tarjeta de Credito" AND $FRECUENCIA_PAGO$ = "MENSUAL" => 1

$Tipo Cuenta Cobro Prima$ = "Tarjeta de Credito" AND $FRECUENCIA_PAGO$ = "ANUAL " => 1 TRUE => ""

4.121.	Nodo #2063 - String to Number [ConversiÃ³n tipo dato]
PropÃ³sito funcional: Convierte tipos de dato para permitir cÃ¡lculos, joins o validaciones. Entradas desde nodos: 2062
Salidas hacia nodos: 2064 CÃ³digo / lÃ³gica implementada:
Convierte columnas configuradas desde texto a tipo numÃ©rico.



4.122.	Nodo #2064 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2063
Salidas hacia nodos: 2065 CÃ³digo / lÃ³gica implementada:
append-column=true; replace-column-name=Factor_Medicion; new-column-name=Numero Colocacion Reglas de negocio:
$CODIGOEMPLEADO$ > 0 => 1



4.123.	Nodo #2065 - Math Formula [CÃ¡lculo numÃ©rico]
PropÃ³sito funcional: Calcula o reemplaza valores numÃ©ricos a partir de fÃ³rmulas. Entradas desde nodos: 2064
Salidas hacia nodos: 2258 CÃ³digo / lÃ³gica implementada:
ExpresiÃ³n: $Valor Prima$*$Factor_Medicion$

Columna reemplazada/creada: Valor Prima a Considerar; append_column=false



4.124.	Nodo #2258 - Rule Engine [Regla de negocio]
PropÃ³sito funcional: Aplica reglas condicionales para crear o reemplazar campos de negocio. Entradas desde nodos: 2065
Salidas hacia nodos: 2066 CÃ³digo / lÃ³gica implementada:
append-column=false; replace-column-name=Valor Prima a Considerar; new-column-name=prediction Reglas de negocio:
MISSING $Valor Prima a Considerar$ => $Valor Prima$ TRUE => $Valor Prima a Considerar$

4.125.	Nodo #2066 - Column Filter [SelecciÃ³n de columnas]
PropÃ³sito funcional: Reduce o normaliza el dataset dejando/excluyendo columnas configuradas. Entradas desde nodos: 2258
Salidas hacia nodos: 1161 CÃ³digo / lÃ³gica implementada:
Columnas incluidas: Numero Certificado, Numero Identidad, descripcion Producto, Fecha, Validacion Prima, Valor Prima, Moneda, Region, Codigo Agencia, Agencia, Poliza, Tipo de Cuenta, Descripcion Plan, Cliente, Sexo, Edad, Suma Aseg., Prima/Cuota, Fec. Emision, Prima Anualizada, numeroCuenta, fechaInicioVigenciaCert, fechaInicioCobroCert, ultimoPago, descriEstadoCert, fechaNacimiento, edadVentaCert, edadActual, nombreEmpleado, nombreEmpleadoActivacion, fechaIngresoCert, usuarioIngresoCert, usuarioCancelacion, usuarioUltMod, CODIGOEMPLEADO, FRECUENCIA_PAGO, NOMBRE AGENCIA, COD_AGENCIA, Perfil, Target, Tipo Cuenta Cobro Prima, Factor_Medicion, Valor Prima a Considerar

Columnas excluidas: Validacion, Numero Colocacion OpciÃ³n de enforcement: EnforceExclusion

4.126.	Nodo #1161 - Column Resorter [Orden de columnas]
PropÃ³sito funcional: Ejecuta operaciÃ³n KNIME de tipo Column Resorter. Entradas desde nodos: 2066
Salidas hacia nodos: 1079 CÃ³digo / lÃ³gica implementada:
ColumnOrder/0: descripcion Producto ColumnOrder/1: Numero Certificado ColumnOrder/2: Fecha
ColumnOrder/3: Moneda ColumnOrder/4: Numero Identidad ColumnOrder/5: Region ColumnOrder/6: Agencia
ColumnOrder/7: Poliza

ColumnOrder/8: Tipo de Cuenta ColumnOrder/9: Descripcion Plan ColumnOrder/10: Cliente ColumnOrder/11: Sexo ColumnOrder/12: Edad ColumnOrder/13: Suma Aseg.
ColumnOrder/14: Fec. Emision ColumnOrder/15: Prima Anualizada ColumnOrder/16: numeroCuenta ColumnOrder/17: fechaInicioVigenciaCert ColumnOrder/18: fechaInicioCobroCert ColumnOrder/19: descriEstadoCert ColumnOrder/20: fechaNacimiento ColumnOrder/21: edadVentaCert ColumnOrder/22: edadActual ColumnOrder/23: nombreEmpleado ColumnOrder/24: nombreEmpleadoActivacion ColumnOrder/25: fechaIngresoCert ColumnOrder/26: usuarioIngresoCert ColumnOrder/27: usuarioCancelacion ColumnOrder/28: usuarioUltMod ColumnOrder/29: COD_AGENCIA ColumnOrder/30: NOMBRE AGENCIA ColumnOrder/31: Valor Prima ColumnOrder/32: Validacion Prima ColumnOrder/33: CODIGOEMPLEADO ColumnOrder/34: Perfil
ColumnOrder/35: Target ColumnOrder/36: Codigo Agencia
ColumnOrder/37: Tipo Cuenta Cobro Prima ColumnOrder/38: ultimoPago ColumnOrder/39: FRECUENCIA_PAGO ColumnOrder/40: Factor_Medicion ColumnOrder/41: Valor Prima a Considerar ColumnOrder/42: Forma_Ingreso_Seguro ColumnOrder/43: <any unknown new column>

4.127.	Nodo #1079 - XLS Sheet Appender (deprecated) [Salida / escritura]
PropÃ³sito funcional: Escribe la salida procesada en el archivo Excel final. Entradas desde nodos: 1161
Salidas hacia nodos: Salida final o rama terminal CÃ³digo / lÃ³gica implementada:
filename: C:\Users\lflores\Desktop\Rutas2020\Salidas\Seguros_Varios_(3).xlsx sheetname: SEGUROS_INXU
do_not_overwrite_sheet: false file_must_exist: false open_file: false

5.	PseudocÃ³digo funcional completo del workflow
INICIO WORKFLOW SEGUROS

LEER fuentes de seguros, cobranzas, empleados, T24, PAF, autos, originaciÃ³n, histÃ³ricos y rezagos. CALCULAR Prima Mensual = PRIMAANUALIZADA / 12 cuando aplique.
FILTRAR columnas operativas necesarias para seguros, primas, certificados, clientes, empleados y pagos. CONVERTIR fechas de primer pago, apertura y completado a tipo fecha/hora.
NORMALIZAR cÃ³digos de empleado y usuarios eliminando prefijos o sustituyendo usuarios especÃ­ficos. UNIR datos de apertura de seguros con frecuencia de pago por certificado.
CLASIFICAR tipo de cuenta de cobro de prima: si Tipo de Cuenta = CUENTA NUM entonces Tarjeta de Credito, de lo contrario Cuenta Pasivos.

DEFINIR Factor_Medicion segÃºn Tipo Cuenta Cobro Prima y FRECUENCIA_PAGO. DEFINIR Numero Colocacion = 1 cuando CODIGOEMPLEADO > 0.
REEMPLAZAR Valor Prima a Considerar con Valor Prima cuando venga faltante. CORREGIR certificados/documentos y detalleDocumentos para casos particulares.
FILTRAR registros de prima pagada, registros sin documento, usuarios robot/dynamo y condiciones de calidad de datos.

ENRIQUECER con maestro de empleados y datos de agencias/cÃ³digos T24. CONCATENAR ramas de seguros, auto y PAF para preparar salidas especÃ­ficas.
AGRUPAR cuando aplique para resumir registros por campos funcionales configurados. EXPORTAR resultados al archivo Seguros_Varios_(3).xlsx en hojas SEGUROS_INXU, AUTO y PAF. FIN WORKFLOW SEGUROS

6.	Puntos de validaciÃ³n y trazabilidad recomendados
Validar disponibilidad y rutas de todos los archivos de entrada bajo C:/Users/lflores/Desktop/Rutas2020/Entradas o las rutas parametrizadas equivalentes.

Validar que los nombres de columnas leÃ­das no cambien, especialmente certificados, cliente, identificaciÃ³n, prima, frecuencia de pago, usuarioIngresoCert y cÃ³digo de empleado.
Validar que los joins LeftOuterJoin no multipliquen filas por duplicidad en llaves de la tabla derecha.

Validar que los filtros Rule-based Row Filter no descarten registros esperados por nulos o cambios de valores codificados. Validar reglas manuales de correcciÃ³n de usuario, certificado y detalleDocumentos porque son reglas hardcodeadas.
Validar que la salida Excel Seguros_Varios_(3).xlsx genere correctamente las hojas SEGUROS_INXU, AUTO y PAF.

Validar conteos antes/despuÃ©s de Concatenate, Joiner y Rule-based Row Filter para detectar pÃ©rdida o duplicaciÃ³n de registros. Validar las conversiones de tipo fecha y nÃºmero antes de cÃ¡lculos de prima o agrupaciones.




