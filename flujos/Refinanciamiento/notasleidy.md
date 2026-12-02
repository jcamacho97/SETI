1. desembolso del mes es la salida de prestamo.
2. base liquidacion desembolso, esta en andromeda y sale de la siguiente query:
SELECT
FECHA_VALIDA
,COD_AGE
,COD_SUB
,NUM_PRE
,(CONVERT(varchar,[COD_AGE]) + '-' + CONVERT(varchar,[COD_SUB]) + '-' + CONVERT(varchar,[NUM_PRE]) )AS CODIGO_LLAVE_PRESTAMO
,CODIGO_TIPO_PAGO
,VALOR_PAGO
FROM [YSERA].[HNBNK_ABK].[PR_MOVIMIENTOS_DESGLOSE]
WHERE [FECHA_VALIDA] BETWEEN '2026-07-01'AND '2026-08-01'

3. es un archivo de excel que sale de un catalogo de andromeda, se los dio alguien de prestamo, es un catalogo de eivans qdonde se especifica el codigo con su definición.
(enna lopez sugenere del area)

salida: salida refinanciamiento


pregunta 2: es correcto


