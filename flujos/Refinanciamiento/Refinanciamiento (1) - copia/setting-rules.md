 nodo    tipo                     que hace
  ----------------------------------------------------------------------------------------------------
  #25     Rule_based Row Filter    conserva si Canal es alguno de (Agencias, Banca Mas, Fico Auto, Proyecto Indura, Banca Privada, CAT)
  #26     Rule_based Row Filter    descarta si Tipo Prestamo I == "Garantias Bancarias"
  #27     File Reader              lee 35 columnas de BaseDesembolsos Agencias.csv
  #40     String to Date_Time _le  FECHA_APERTURA -> FECHA_APERTURA_time (yyyyy-MM-dd)
  #41     Joiner                   CODIGO_LLAVE_PRESTAMO =Numero Prestamo  (trae todas las columnas)
  #42     Rule_based Row Filter    descarta si Canal esta vacio
  #43     Rule_based Row Filter    conserva si CODIGO_TIPO_PAGO == 8
  #44     Rule_based Row Filter    conserva si CODIGO_TIPO_PAGO == 158
  #45     Rule_based Row Filter    conserva si CODIGO_TIPO_PAGO == 9
  #46     Column Rename            VALOR_PAGO -> VALOR_PAGO_TC_FICOHSA
  #47     Rule_based Row Filter    conserva si CODIGO_TIPO_PAGO == 3
  #48     Rule_based Row Filter    conserva si CODIGO_TIPO_PAGO == 202
  #49     Column Rename            VALOR_PAGO -> CHEQUE_CAJA_TERCEROS
  #50     Column Rename            VALOR_PAGO -> CREDITO_CUENTA_LPS
  #51     Column Rename            VALOR_PAGO -> PAGO_PTAMO_LPS
  #52     Rule_based Row Filter    conserva si CODIGO_TIPO_PAGO == 170
  #54     Column Rename            VALOR_PAGO -> PAGO_PTAMO_USD
  #56     Joiner                   Numero Prestamo = CODIGO_LLAVE_PRESTAMO  (trae CHEQUE_CAJA_TERCEROS)
  #57     Value Counter            cuenta filas por NumeroPrestamo
  #61     Rule_based Row Filter    descarta si count == 1
  #66     Column Filter            elimina 2 columna(s): count, Sum(VALOR_PAGO_TC_FICOHSA)
  #78     Rule_based Row Filter    descarta si count == 1
  #81     Rule_based Row Filter    conserva si count == 1
  #87     Value Counter            cuenta filas por NumeroPrestamo
  #88     Joiner                   Numero Prestamo = Repetidos  (trae count)
  #90     Rule_based Row Filter    descarta si count == 1
  #92     Concatenate              une verticalmente las dos entradas
  #93     GroupBy                  suma CREDITO_CUENTA_USDagrupando por las otras 38 columnas
  #94     Joiner                   Numero Prestamo = CODIGO_LLAVE_PRESTAMO  (trae PAGO_PTAMO_USD)
  #95     Math Formula             Pago Ptmo Dolares Lps =$PAGO_PTAMO_USD$* 26.4491
  #100    Math Formula             Fondos Nuevos Neto = $Monto Lps$-$Pagos Ficohsa$
  #102    Column Filter            elimina 12 columna(s): Tipo Prestamo I, Cod. Opi, Nombre Empresa Opi...
  #1567   Rule Engine              PAGO_PTAMO_LPS = 0.00 si PAGO_PTAMO_LPS esta vacio
  #1568   File Reader              lee 2 columnas de Matriz Codigos Liquidacion.csv
  #1569   Joiner                   Numero Prestamo = CODIGO_LLAVE_PRESTAMO  (trae CREDITO_CUENTA_USD)
  #1570   Rule_based Row Filter    conserva si count == 1
  #1571   Column Filter            elimina 2 columna(s): count, Sum(VALOR_PAGO_TC_FICOHSA)
  #1572   Rule Engine              VALOR_PAGO_TC_FICOHSA =0.00 si VALOR_PAGO_TC_FICOHSA esta vacio
  #1573   Column Rename            VALOR_PAGO -> CREDITO_CUENTA_USD
  #1574   Column Filter            elimina 2 columna(s): count, Sum(VALOR_PAGO_TC_FICOHSA)
  #1575   Rule_based Row Filter    conserva si count == 1
  #1576   Joiner                   Numero Prestamo = CODIGO_LLAVE_PRESTAMO  (trae PAGO_PTAMO_LPS)
  #1577   Value Counter            cuenta filas por NumeroPrestamo
  #1578   RowID                    pasa el RowID a la columna Repetidos
  #1579   GroupBy                  suma VALOR_PAGO_TC_FICOHSA agrupando por las otras 34 columnas
  #1580   Joiner                   Numero Prestamo = Repetidos  (trae count)
  #1581   Rule Engine              Pago Ptmo Dolares Lps =0.00 si Pago Ptmo Dolares Lps esta vacio
  #1582   GroupBy                  suma CHEQUE_CAJA_TERCEROS agrupando por las otras 35 columnas
  #1583   File Reader              lee 7 columnas de Base Descripcion Liquidacion Desembolsos.csv
  #1584   Column Filter            elimina 2 columna(s): count, Sum(VALOR_PAGO_TC_FICOHSA)
  #1585   GroupBy                  suma CREDITO_CUENTA_LPSagrupando por las otras 36 columnas
  #1586   RowID                    pasa el RowID a la columna Repetidos
  #1587   Value Counter            cuenta filas por NumeroPrestamo
  #1588   RowID                    pasa el RowID a la columna Repetidos
  #1589   Joiner                   Numero Prestamo = Repetidos  (trae count)
  #1590   Rule_based Row Filter    conserva si count == 1
  #1591   Concatenate              une verticalmente las dos entradas
  #1592   Joiner                   Numero Prestamo = CODIGO_LLAVE_PRESTAMO  (trae VALOR_PAGO_TC_FICOHSA)
  #1593   Joiner                   CODIGO_TIPO_PAGO = Codigo  (trae DESCRIPCION)
  #1594   CSV Writer               escribe Salida Refinanciamientos 2.csv
  #1595   Rule_based Row Filter    descarta si count == 1
  #1596   Joiner                   Numero Prestamo = CODIGO_LLAVE_PRESTAMO  (trae CREDITO_CUENTA_LPS)
  #1597   RowID                    pasa el RowID a la columna Repetidos
  #1598   Joiner                   Numero Prestamo = Repetidos  (trae count)
  #1599   Math Formula             Pagos Ficohsa = $PAGO_PTAMO_LPS$+$Pago Ptmo Dolares Lps$+$VALOR_PAGO_TC_FICOHSA$
  #1600   Concatenate              une verticalmente las dos entradas
  #1601   Concatenate              une verticalmente las dos entradas
  #2049   GroupBy                  agrupa por Numero Prestamo, agrega {'First': 40, 'Mean date': 1}
  #2372   Rule Engine              Fondos Nuevos Neto = 0.00 si Fondos Nuevos Neto < 0

Detalle de uno:      python ver_nodo.py 25
Solo las reglas:     python ver_nodo.py --reglas
PS C:\Users\CAA4746\Documents\SETI\flujos> 