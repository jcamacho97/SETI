# Pendientes técnicos — Colocación

- [ ] Confirmar cuál de los LEFT JOIN de `base_al_cierre.sql` está produciendo el fan-out
  (candidatos: `TASA_CAMBIO_COMPRA` por fecha, `AGENCIAS` por `CODIGO_AGENCIA`, `ASESORES` por
  `COD_OFICIAL` — ver Instrucciones.md §3). Correr la query sin `DISTINCT` agrupando por
  `T1.CUEID` con `COUNT(*) > 1` para verlo directo contra el origen.
- [ ] Reescribir `base_al_cierre.sql` con `ROW_NUMBER()` (o equivalente) para garantizar una
  fila por `(CUENTA, FECHA_INICIO_PROCESO, FECHA_FIN_PROCESO)`.
- [ ] Decidir y documentar el criterio de desempate cuando haya más de una fila candidata por
  cuenta (¿la tasa de cambio más reciente? ¿el asesor más reciente?) — esto es una pregunta
  funcional, no técnica; pasar a `preguntasfuncionales.md` si no hay dueño claro del criterio.
- [ ] Completar `fuentes/segundos_aportes.sql` y `fuentes/comisiones.sql` con la query real que
  usa cada Copy activity (hoy están vacíos).
- [ ] Verificar si SEGUNDOS_APORTES y COMISIONES tienen el mismo riesgo de fan-out una vez se
  documenten sus queries.
- [ ] Una vez validado el punto anterior, cambiar el Source del copy de cada `*_HISTORICO` para
  que lea desde la tabla "actual" (`ARCHIVOS_KNIME.BASE_AL_CIERRE`, etc.) en vez de repetir la
  query contra el origen.
- [ ] Revisar el error concreto detrás del estado "Failed" de `SEGUNDOS_APORTES_HISTORICO`
  (botón "More" de la captura) para confirmar que es el mismo `multiple source rows matched`
  de Delta.
