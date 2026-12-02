# GPS - Registro de trabajo semanal (migracion KNIME a Fabric)

Registro cronologico del trabajo de la semana a traves de los distintos flujos en
migracion (Seguros, Referidos Canales Alternos, Refinanciamiento). A diferencia de los
gps.md de cada carpeta, que documentan la semana de construccion inicial de cada flujo,
este archivo lleva el dia a dia real de trabajo cuando una misma semana toca mas de un
flujo.

Los dias de semana arrancan con las reuniones fijas del equipo: Daily, Checkpoint,
Transferencia KN Reportes Productividad.

## Semana del 14 al 20 de septiembre 2026

### Lunes 14/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Revision de Seguros.knwf, Instrucciones.md, pendientestecnicos.md y
  preguntasfuncionales.md para retomar el estado del flujo antes de seguir con el mapeo.

Tarde
- Investigacion de en cual tabla real vive el campo Activa para Colocacion PAF, revisando
  el origen contra los datos reales en vez de asumir.

### Martes 15/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Seguimiento al mapeo de fuentes de Seguros contra Insumos_Seguros.xlsx: revision de que
  columnas de cada tabla nueva coinciden con lo que ya esperaba el notebook.

Tarde
- Ajustes  de nombres de columna detectados en la revision de la manana, previos a  los cambios de fondo que se hicieron el miercoles.

### Miercoles 16/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Correccion de nombres en el cruce de Cobranzas tras el cambio de fuente.
- Actualizacion de varias fuentes de Seguros a sus tablas reales en Fabric: remapeo de  Colocacion PAF, revision pendiente del Joiner del nodo 2462 y del nodo 2404.

Tarde
- Validacion contra datos reales de historico_paf: primer intento revertido al encontrar
  una inconsistencia, y resuelto despues de ajustar el criterio.
- Remapeo de la fuente de Colocacion Auto a la tabla real BASE_SEGURO_POLIZA_AUTO (antes
  ARCHIVOS_KNIME.colocacion_auto), validando los renombres comparando datos reales de  ambas tablas.

### Jueves 17/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Traslado de las tablas de salida al esquema gold.
- Cierre de la validacion de historico_paf.
- Correccion de un error de variable no definida (df_n5) en el metanodo de aperturas,
  arrastrado de una revision anterior.

Tarde
- Repaso general de correcciones pendientes y ajuste del nombre de agencia en una de las
  fuentes.
- Llamada con Augusto Carcamo sobre la logica de cierre de mes de historico_paf: el
  historico nunca debe traer el mes en curso, solo se actualiza el dia 1 de cada mes con
  el mes recien cerrado completo.
- Implementacion de la tasa de cambio dinamica USD a Lempiras, tomando la tasa mas
  reciente disponible de la tabla de tasas en vez de un valor fijo en el codigo.
- Habilitacion de la columna Activa ya real en REG_GESTIONES_COMPLETAS (antes se
  trabajaba con un bypass temporal mientras el csv no la traia).
- Confirmacion de las 3 tablas de salida en el esquema gold.
- Renombrado de columnas de historico_paf para que coincidan con los nombres que ya usa
  el resto del flujo, siguiendo la logica de cierre de mes acordada con Augusto Carcamo.

### Viernes 18/09

Manana, validacion de punta a punta de Seguros contra datos reales
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Extraccion de las hojas del Excel de pruebas de Seguros a csv individuales, sin danar
  el archivo original, para tener entradas y salidas reales del proceso viejo.
- Replica en un ambiente aparte de la logica de las tres salidas del flujo (Auto, Inxu y
  PAF) contra esos datos reales: se encuentran y corrigen varios bugs reales (limpieza
  indebida de un codigo de empleado, una columna de fecha que se generaba aparte en vez
  de reemplazar la original, un patron de fecha faltante en Colocacion PAF) y se corrige
  un analisis anterior que estaba mal sobre una regla de negocio que se creia bloqueada y
  en realidad si se estaba aplicando.

Tarde, cierre de Seguros e inicio de Referidos Canales Alternos
- Cambio de fondo en Colocacion PAF: pasa a tener su propia tabla dedicada en vez de
  compartir la tabla generica de gestiones, validado contra los datos reales de la nueva
  fuente.
- Se agrega la columna INCIDENT a nb_sales_force_reg_seguros_paf.ipynb: ya venia
  parcialmente traida hasta el paso intermedio, pero se perdia en el select final antes
  de escribirse en colocacion_tc. Se agrega ademas un filtro para conservar solo INCIDENT
  distinto de nulo o vacio, y se corrige un nombre de esquema duplicado por error de
  copiado en el codigo de ese mismo notebook.
- Diagnostico de un error en Fabric (columna Fecha Pagado sin resolver) en nb_seguros: la
  causa fue que el notebook en el workspace de Fabric estaba desactualizado respecto a
  las correcciones ya aplicadas en el archivo local.
- Arranque de Referidos Canales Alternos: mapeo de las 5 fuentes del notebook, antes
  apuntando a tablas temporales de staging, a sus tablas productivas reales en Fabric.
  Validado columna por columna contra muestras reales.
- Se confirma con el usuario que el codigo de agencia por terminal ATM viene danado en el
  origen (constante en 1) y se mapea igual porque es la columna oficial, el dato se
  corrige aparte. Tambien se confirma que la tabla de depositos en caja ya viene agregada
  por agencia y acumula historico en vez de sobrescribirse, asi que se ajusta la logica
  para sumar el conteo solo del mes de proceso.

### Sabado 19/09

Manana, cierre de Referidos e inicio de Refinanciamiento
- Se agrega el parametro de pipeline fechaProceso_p y un bloque de calculo de ancla
  (fecha de corte, con respaldo al dia habil o al corte anterior disponible) al notebook
  de Referidos. Se agrega tambien una columna de trazabilidad por corrida a las 3 tablas
  de salida, y se activa la evolucion de esquema en las escrituras. Limpieza de
  comentarios de codigo y documentacion inicial del notebook.
- Se depuran dos errores reales al correr desde el pipeline de Fabric: uno porque el
  parametro llegaba vacio en vez de nulo y el chequeo no lo cubria, y otro por un choque
  de nombres entre el modulo datetime y la clase datetime dentro del mismo notebook.
  Corregidos en los 3 notebooks que comparten el mismo patron.
- Arranque del mapeo de fuentes de Refinanciamiento: la fuente de desembolsos pasa a
  leerse desde el esquema gold, y las fuentes de liquidacion y de matriz de codigos
  resultan ser la misma tabla fisica real, con la matriz ya embebida como columna aparte.
- Ajustes de columnas validados con datos reales: se quitan 8 columnas confirmadas sin
  uso (el propio flujo original ya las descartaba antes de la salida), se reconstruye el
  numero de prestamo porque no viene como columna lista, y se identifica la columna real
  que equivale al monto en lempiras por el patron de conversion de moneda en los datos.

Tarde, sin trabajo.

### Domingo 20/09

Tarde, continua Refinanciamiento, sin cerrar
- Se aplica el mismo patron de parametro de fecha de proceso, bloque de ancla, columna de
  trazabilidad y evolucion de esquema que ya se uso en Seguros y Referidos. Limpieza de
  comentarios de codigo.
- Validacion completa contra datos reales de KNIME (las mismas hojas de entrada y la hoja
  de salida real guardada del ultimo corrido): se replico el flujo completo nodo por nodo
  en un ambiente aparte y dio cero diferencias contra la salida real, en las columnas
  monetarias y de identidad revisadas. Esto cierra el bloqueo que tenia pendiente el
  filtro de exclusion de garantias bancarias, confirmando con datos reales que la columna
  nueva de producto es el equivalente correcto de la columna vieja de tipo de prestamo.
- Hallazgo nuevo, todavia sin resolver: la columna de tipo de prestamo II no tiene
  equivalente real separado en la fuente nueva. Comparada con la de tipo de prestamo I
  usando datos reales, coinciden en el 91 por ciento de los casos, pero en el 9 por
  ciento restante hay una reclasificacion real, no un simple error de tipeo. Se dejo un
  parche temporal duplicando el valor, marcado explicitamente como algo sin confirmar,
  con la pregunta ya redactada para pasarle al negocio.
- Duda adicional: aparece una categoria de producto que no tiene precedente en los datos
  reales viejos, posible categoria nueva, sin confirmar.
- Al ejecutar en Fabric aparecio y se corrigio en el momento un error por una columna
  faltante en el mapeo. Despues aparecio un error de conexion del pipeline que no se pudo
  diagnosticar por falta de una captura de la configuracion, queda pendiente para la
  siguiente sesion.

## Notas de la semana

- El patron de parametro de fecha de proceso mas el bloque de calculo de ancla se volvio
  un estandar que ya comparten los 3 notebooks activos esta semana. Cualquier bug que
  aparezca en uno hay que revisarlo en los otros dos, porque comparten el mismo codigo
  base copiado.
- Refinanciamiento quedo con la logica de negocio probada al 100 por ciento contra un
  caso real completo, pero con el mapeo de columnas todavia sin probarse a volumen
  completo en Fabric. La corrida real de este fin de semana fue la primera prueba en
  productivo y ya saco a la luz una columna faltante que no se veia en las muestras
  chicas.
- Pendiente para la proxima semana: resolver el error de conexion del pipeline de
  Refinanciamiento, y cerrar las dos preguntas de negocio abiertas sobre las columnas de
  tipo de prestamo y la categoria nueva.

## Semana del 21 al 27 de septiembre 2026

### Lunes 21/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Cierre final del flujo de Referidos Canales Alternos.

Tarde
- Finalizacion de lo que quedaba pendiente de Refinanciamiento: se corrige el nombre real
  de la fuente de desembolsos, es desembolsos_canal y no desembolsos_productos como se
  habia asumido antes. Revalidacion completa del mapeo de columnas contra la fuente
  corregida: Numero Prestamo, Monto Lps y Tipo Prestamo I ya vienen con esos nombres
  directo en la fuente nueva, se quitan las reconstrucciones que ya no hacian falta. Se
  resuelve tambien la columna de tipo de prestamo II, que ahora si tiene una columna real
  y distinta en la fuente correcta, ya no hace falta el parche que la duplicaba desde tipo
  de prestamo I.
- Diagnostico de que la corrida completa en Fabric daba cero filas en las seis ramas de
  tipo de pago: se descarta que sea por las columnas de tipo de prestamo, se confirma que
  la causa real es el filtro de canal, que no coincide con los valores reales de la fuente
  nueva. Se aplica el unico canal confirmado con evidencia real, Banca Privada, los demas
  quedan documentados como pendientes de negocio.
- Diagnostico de una caida de la sesion de Spark en Fabric y de una celda de persistencia
  que se quedaba colgada varios minutos: la causa era un MERGE contra una tabla que ya
  habia acumulado varias corridas de prueba de la semana. Se simplifica la persistencia de
  Refinanciamiento a sobrescritura completa en cada corrida, a pedido del usuario.

### Martes 22/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Inicio del mapeo del flujo de Movimientos Banca Mas: se agrega el mismo patron de
  parametro de fecha de proceso y bloque de ancla que ya usan los otros 3 flujos,
  validando primero que la version vigente del patron en los demas notebooks siguiera
  siendo la correcta antes de copiarla.
- Primer intento de armar un laboratorio de validacion de punta a punta con el archivo de
  pruebas que ya existia: se descubre que las tres hojas del archivo no correspondian a la
  misma corrida, ninguna cuenta en comun entre entrada y salida, asi que no servia para
  validar nada todavia.

Tarde
- Se recibe una muestra real de la tabla productiva cartera_bca_mas y se hace el mapeo
  completo de columnas contra ella: se resuelve que la tabla real ya no tiene la columna
  duplicada Banca que obligaba a renombrar por posicion, y que una sola tabla reemplaza a
  las dos fuentes viejas de mes actual y mes anterior, filtrando por fecha de proceso.
- Investigacion con datos reales de cual de las dos columnas de banca de la tabla nueva
  corresponde al filtro de canal del flujo: se resuelve por evidencia estadistica, una
  viene constante y no puede ser la que filtra, la otra si varia, documentado como
  inferencia sin confirmar al 100 por ciento.
- Se revisa la tabla de respaldo de ancla para lunes y domingo y se confirma que este
  flujo no la necesita para nada, se quita en vez de dejar un pendiente que iba a tronar
  el notebook sin ningun beneficio real.
- Se simplifica la persistencia de la salida a sobrescritura completa, igual que se hizo
  en Refinanciamiento, y se traslada la tabla de salida al esquema gold.
- Se arma un excel de mapeo para que el usuario lo revise, con la evidencia completa de
  las columnas de banca y de como se resuelven mes actual y mes anterior.
- Se agrega la documentacion inicial del notebook y se deshabilitan todas las vistas
  intermedias del codigo, dejando activa solo la ultima que valida la tabla ya guardada.
  Con esto se cierra el mapeo de Movimientos Banca Mas.
- Esa misma tarde, arranque del flujo de Debitos Automaticos.

Horas extra de la noche, 6:30pm a 10:30pm
- Lectura del knwf y de Instrucciones.md de Debitos Automaticos para entender el flujo
  completo antes de escribir codigo. Arranque del notebook: celdas de imports y lectura de
  las fuentes iniciales, todavia apuntando a las tablas de staging en ARCHIVOS_KNIME.
  Replica de los primeros filtros del flujo y comparacion contra la ficha de cada nodo.

### Miercoles 23/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Continuacion del desarrollo nodo por nodo: se replican los filtros y cruces de la
  primera mitad del flujo, dejando cada celda documentada con el numero de nodo que
  reproduce, igual que en los otros notebooks. Se revisan los resultados intermedios de
  cada paso para confirmar que los datos tienen sentido antes de seguir avanzando.

Tarde
- Se avanza con la segunda mitad del flujo: los nodos de union y cruce final entre las
  distintas ramas, y el armado de la seleccion de columnas de la tabla de salida. Se deja
  una primera version completa del notebook, de principio a fin, lista para la prueba de
  validacion del jueves en la manana.

### Jueves 24/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Prueba de validacion de punta a punta de Debitos Automaticos. Queda pendiente el mapeo
  de las fuentes de produccion.

Tarde
- Se saca de la tabla cartera seguros el listado de cancelados del mes, pedido aparte del
  usuario.
- Se corrige la salida de Seguros PAF, que no estaba sacando datos: la causa era una tabla
  de cobranza apuntando al esquema equivocado en Fabric.

### Viernes 25/09

Manana
- Daily, Checkpoint, Transferencia KN Reportes Productividad.
- Avance del mapeo de las fuentes de produccion de Debitos Automaticos, el pendiente que
  habia quedado de la prueba de validacion del jueves: se identifican las tablas reales de
  Fabric que reemplazan las fuentes de prueba usadas hasta ese momento y se ajustan los
  nombres de columna donde no coinciden con lo que ya esperaba el notebook.

Tarde
- Ajuste del notebook de Debitos Automaticos con las fuentes de produccion ya aplicadas:
  revalidacion de los filtros y cruces que dependian de esas fuentes para confirmar que
  siguen dando el mismo resultado que con los datos de prueba.

### Sabado 26 y domingo 27/09, sin trabajo.

## Notas de la semana

- Se cerraron dos flujos de mapeo completo esta semana, Refinanciamiento y Movimientos
  Banca Mas, y arranco un flujo nuevo, Debitos Automaticos, que se llevo la mayor parte
  del tiempo desde el martes en la tarde.
- Refinanciamiento y Movimientos Banca Mas quedaron con la persistencia de la salida
  simplificada a sobrescritura completa, el mismo criterio que ya tenia Referidos Canales
  Alternos. Seguros sigue siendo el unico de los 4 flujos viejos que acumula con MERGE.
- El problema de Seguros de esta semana no era del codigo del notebook, era de una tabla
  fuente apuntando al esquema equivocado.
- Pendiente para la proxima semana: confirmar en una corrida real en Fabric que la salida
  de Colocacion PAF de Seguros ya trae filas con la tabla corregida, terminar de mapear
  los canales que faltan en el filtro de Refinanciamiento, cerrar el mapeo de fuentes de
  produccion de Debitos Automaticos, y seguir sin resolver el error de conexion del
  pipeline de Referidos Canales Alternos, que sigue sin la captura de pantalla necesaria
  para diagnosticarlo.
