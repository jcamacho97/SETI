# Preguntas funcionales — Movimientos Banca Más

Preguntas de negocio surgidas al reconstruir el flujo KNIME `movimientos_bca_mas` en el notebook de Spark.
Ordenadas por impacto. Cada una incluye lo que **hoy hace el código** (réplica fiel del KNIME) para que puedas
confirmar o corregir.

## 1. Población objetivo (filtros de entrada)
El flujo conserva `Banca Mas` + `Codigo_Target = 14` y **excluye `TIPO_CUENTA = PLANILLA`**.
- ¿Se confirma que la salida es de cuentas **NO PLANILLA** (los filtros #35/#36 están en modo *exclude*)?
- `Codigo_Target = 14` corresponde a "BANCA MAS ASIGNADO"; en los datos también hay 7 y 13 que se descartan.
  ¿Correcto quedarse solo con 14?

## 2. Baja coincidencia entre meses
En las fuentes de muestra, los dos cortes comparten solo **222 cuentas en crudo** (y 115 tras los filtros).
El join es *full outer*, así que la mayoría de filas existen en un solo mes.
- ¿Es esperable esta baja coincidencia (muestras parciales), o los dos archivos deberían traer prácticamente
  la misma base de cuentas mes contra mes?
- Esto define el sentido de `Diferencia_Saldo_Lps`: hoy, una cuenta que solo existe este mes aparece con
  `Saldo_Mes_Anterior = 0` → toda su saldo cuenta como "Aumento"; una cuenta que solo existía el mes pasado
  aparece con `Saldo_Actual = 0` → "Disminucion". **¿Ese es el significado de negocio deseado?**

## 3. Marca Aumento/Disminución (nodo #1739)
Regla actual: `Diferencia_Saldo_Lps >= 0 => "Aumento"`, si no `"Disminucion"`.
- El valor exactamente **0 se marca como "Aumento"**. ¿Debería existir una categoría "Sin cambio" para 0?

## 4. Usuarios excluidos al final (nodo #1728)
Se excluyen los `Usuario Perfil` **13653, 22319, 35881, 36747**.
- ¿Qué representan esos códigos (usuarios robot / pruebas / genéricos)?
- ¿La lista es fija o debe mantenerse/parametrizarse por fuera del notebook?

## 5. Columna `Banca` duplicada en la fuente
Ambos CSV traen **dos columnas llamadas `Banca`**: la primera con valor "BANCA MAS" (mayúsculas) y la segunda
con "Banca Mas". El filtro de negocio usa la **segunda** (`Banca_2 = "Banca Mas"`).
- ¿Es intencional exportar dos columnas Banca? ¿Confirmamos que el filtro debe usar la segunda?

## 6. Caracteres corruptos (mojibake) en el archivo del mes actual
`Cartera_Banca_Mas.csv` trae ~357 filas con acentos corruptos (ej. `PEREIRA NUÃ‘EZ` en vez de `NÚÑEZ`).
El archivo del mes anterior **no** tiene el problema.
- ¿El sistema origen está exportando con codificación equivocada? ¿Quieres que el notebook intente corregirlo
  (re-decodificar), o se corrige aguas arriba en la extracción?
- No afecta filtros ni joins, pero sí cómo se ven los nombres de cliente/agencia en la salida.

## 7. Salida (carga incremental)
KNIME escribía `Salida Movimientos Saldos por Ejecutivo.csv`. En Fabric se guarda con **upsert** en la tabla
`ARCHIVOS_KNIME.salida_movimientos_saldos_por_ejecutivo` (actualiza modificados + inserta nuevos, llave `Cuenta`).
- ¿Confirmas el nombre de la tabla destino?
- La llave de negocio es `Cuenta`: un mismo cliente/cuenta se **actualiza** en cada corrida. ¿Es correcto que
  el histórico se **sobrescriba por cuenta** (una fila por cuenta, siempre el último estado), o necesitas
  conservar el historial mes a mes (entonces la llave debería incluir el período)?

## 8. Fecha_Apertura como texto
La fuente entrega `Fecha_Apertura` como **texto** (`2014-09-04`) y así se conserva en la salida.
- ¿Debe convertirse a tipo fecha en la salida, o se deja como texto?
