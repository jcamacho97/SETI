# Pendientes tecnicos - Declinaciones Debitos Automaticos

- [ ] Confirmar los nombres reales de las tablas fuente en Fabric para los tres File Reader del
  KNIME:
  - `Mes Anterior - DAU.csv`
  - `Declinaciones II.csv`
  - `RPS.csv`
- [ ] Confirmar si la tabla destino debe quedar como
  `lh_canales_productividadAgencia_gold.RE_NAP_THU_G.declinaciones_debitos_automaticos` o si
  negocio/arquitectura espera otro schema/nombre.
- [ ] Confirmar si `Peso` debe conservar el missing de KNIME como `"?"` en la salida o si en Delta
  debe quedar como `NULL`. El notebook replica el Excel de KNIME con `PRESERVAR_MISSING_KNIME =
  True`.
- [ ] Ejecutar en Fabric con fuentes reales y comparar conteo final contra la corrida KNIME de
  referencia. La validacion local contra `Declinacion_DAU.xlsx` dio 646 filas, todas con
  `Penalizar = "Dejar"`; las diferencias restantes observadas en pandas fueron de representacion
  de `Peso` (`0`/`0.0`/`?`), no de cruce de llaves.
