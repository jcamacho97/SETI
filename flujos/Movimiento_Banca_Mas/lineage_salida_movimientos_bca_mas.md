# Lineage / orden de nodos para construir la salida — Movimientos Banca Más

Archivos fuente analizados: `movimientos_bca_mas.knwf`, `movimientos_bca_mas.svg` y la documentación derivada
(`inventario_nodos.csv`, `conexiones_dag.csv`, `reglas.csv`, `diccionario_columnas.csv`).

> Nota: este orden se reconstruyó a partir del DAG de conexiones y del inventario de nodos del workflow KNIME.
> Sirve como guía de implementación para el flujo **Referidos / Canales Alternos** (reutiliza la mecánica de
> Movimientos Banca Más). Antes de codificar, el equipo debe validar la configuración interna de cada nodo,
> porque varios están en estado `IDLE` y arrastran advertencias de columnas renombradas (ver sección final).

## Salida objetivo

| Salida | Nodo | Tipo / función visible |
|---|---:|---|
| Archivo final (CSV) | 1701 | CSV Writer (deprecated) |

## Idea general del flujo

El workflow cruza **dos cortes de la cartera Banca Más** por la llave `Cuenta`:

- **Mes actual** — `Salida_Cartera_Banca_Masr.csv` (File Reader `#2102`).
- **Mes anterior** — `Cartera_Banca_Mas_Mes_Anterior.csv` (File Reader `#29`), cuyas columnas se renombran con
  sufijo `_Anterior`.

Ambas ramas se filtran a la misma población: se **conservan** `Banca Mas` + `Codigo_Target = 14`, y se
**excluyen** las cuentas `TIPO_CUENTA = "PLANILLA"` (los filtros `#35/#36` están en modo *exclude*).
Los cortes se unen en el **Joiner `#1745`** (`FullOuterJoin`, `Cuenta = Cuenta_Anterior`), y una larga cadena
de **Rule Engine** hace *coalesce* campo por campo (`MISSING $col$ => $col_Anterior$` / `TRUE => $col$`) para
rellenar el mes actual con el mes anterior. Finalmente se agrupa por `Cuenta`, se calcula la diferencia de
saldo y se escribe el CSV.

## Camino principal hacia la salida (rama Mes Actual → salida)

| Orden | Nodo | Tipo / función visible | Comentario |
|---:|---:|---|---|
| 1 | 2102 | File Reader (deprecated) | Lee `Salida_Cartera_Banca_Masr.csv` (cartera **mes actual**). |
| 2 | 1715 | Column Rename (deprecated) | Normaliza nombres del mes actual (`Banca (#1)` → `Banca_2`, `?Perfil` → `Perfil`). |
| 3 | 31 | Rule-based Row Filter | **Conserva** `$Banca_2$ = "Banca Mas"`. |
| 4 | 33 | Rule-based Row Filter | **Conserva** `$Codigo_Target$ = 14`. |
| 5 | 35 | Rule-based Row Filter | **Excluye** `$TIPO_CUENTA$ = "PLANILLA"` (modo *exclude* → deja las NO planilla). |
| 6 | 1745 | Joiner (deprecated) — **puerto 1** | `FullOuterJoin`: `Cuenta` (actual) = `Cuenta_Anterior` (anterior). |
| 7 | 37 → 39 | Rule Engine (coalesce) | Rellena `Perfil`, `Nombre_Cliente`, `Banca` con su versión `_Anterior` si falta. |
| 8 | 1699 → 1720 | Rule Engine (coalesce, cadena larga) | Repite el *coalesce* para el resto de columnas (ver detalle abajo). |
| 9 | 1698 | GroupBy | Agrupa por `Cuenta`, método `First` — deduplica a una fila por cuenta. |
| 10 | 1733 | Column Filter | Selecciona el conjunto final de columnas. |
| 11 | 1734 | Math Formula | `Diferencia_Saldo_Lps = $Saldo_Total_Lps_Actual$ - $Saldo_Total_Lps_Mes_Anterior$`. |
| 12 | 1739 | Rule Engine | Agrega `Flag Aumento/Disminucion`: `$Diferencia_Saldo_Lps$ >= 0 => "Aumento"` / `TRUE => "Disminucion"`. |
| 13 | 1069 | Column Resorter | Reordena columnas para la salida. |
| 14 | 1728 | Rule-based Row Filter | **Excluye** (modo *exclude*) `$Usuario Perfil$ IN (13653, 22319, 35881, 36747)`. |
| 15 | 1701 | CSV Writer (deprecated) | Escribe `...\Banca Mas\Salidas\Salida Movimientos Saldos por Ejecutivo.csv`. |

## Rama auxiliar (Mes Anterior) que alimenta el Joiner 1745

| Orden | Nodo | Tipo / función visible | Comentario |
|---:|---:|---|---|
| A1 | 29 | File Reader (deprecated) | Lee `Cartera_Banca_Mas_Mes_Anterior.csv` (cartera **mes anterior**). |
| A2 | 30 | Column Rename (deprecated) | Renombra columnas con sufijo `_Anterior` (`Cuenta` → `Cuenta_Anterior`, `AgenciaCodigo` → `Codigo_Agencia_Anterior`, `Banca (#1)` → `Banca_2 Anterior`, etc.). |
| A3 | 1706 | String to Number | Convierte a numérico `Saldo_Total_Mes_Anterior` y `Saldo_Total_Lps_Mes_Anterior`. |
| A4 | 32 | Rule-based Row Filter | **Conserva** `$Banca_2 Anterior$ = "Banca Mas"`. |
| A5 | 34 | Rule-based Row Filter | **Conserva** `$Codigo_Target_Anterior$ = 14`. |
| A6 | 36 | Rule-based Row Filter | **Excluye** `$TIPO_CUENTA_Anterior$ = "PLANILLA"` (modo *exclude*). |
| A7 | 1730 | Rule Engine | Crea `Cuenta_2_Anterior`: `$Perfil_Anterior$ > 0 => $Cuenta_Anterior$`. |
| A8 | 1745 | Joiner (deprecated) — **puerto 2** | Se une con la rama del mes actual. |

## Detalle de la cadena de *coalesce* (Rule Engine posterior al Joiner)

Orden exacto según el DAG (cada nodo aplica el patrón `MISSING $col$ => $col_Anterior$` / `TRUE => $col$`
sobre una columna, salvo indicación):

```text
37  Perfil
38  Nombre_Cliente
39  Banca
1699 Codigo_Target
1732 Descripcion_Target
1704 Cuenta              (usa Cuenta_2_Anterior)
1717 Moneda
1719 Tipo_Producto
1714 Codigo_Categoria
1716 Descripcion_Categoria
1724 Fecha_Apertura
1743 Codigo_Agencia
1740 Nombre_Agencia
1712 EjecutivoPerfil
1736 EjecutivoNombrePerfil
1711 Saldo_Total_Actual         (MISSING => 0.00)
1722 → 1702 → 1723 → 1727 → 1725 → 1710 → 1713 → 1738 → 1741 → 1709 →
1705 → 1700 → 1731 → 1721 → 1707 → 1726 → 1708 → 1744 → 1703 → 1742 →
1735 → 1718 → 1737 → 1720   (resto de columnas _Anterior: Moneda, Tipo_Producto,
                             Categoría, Agencia, Ejecutivo, Saldos, Banca_2, TIPO_CUENTA, …)
→ 1698 GroupBy
```

## Diagrama textual simplificado

```text
File Reader #2102 (Mes Actual)
  -> #1715 Column Rename
  -> #31 Rule Filter (conserva Banca Mas)
  -> #33 Rule Filter (conserva Codigo_Target = 14)
  -> #35 Rule Filter (EXCLUYE TIPO_CUENTA = PLANILLA)
        \
         -> #1745 Joiner (puerto 1)  [FullOuterJoin: Cuenta = Cuenta_Anterior]
        /
File Reader #29 (Mes Anterior)
  -> #30 Column Rename (sufijo _Anterior)
  -> #1706 String to Number (saldos)
  -> #32 Rule Filter (conserva Banca Mas Anterior)
  -> #34 Rule Filter (conserva Codigo_Target_Anterior = 14)
  -> #36 Rule Filter (EXCLUYE TIPO_CUENTA_Anterior = PLANILLA)
  -> #1730 Rule Engine (crea Cuenta_2_Anterior)
  -> #1745 Joiner (puerto 2)

#1745 Joiner
  -> #37 … #1720  (cadena larga de Rule Engine = coalesce campo por campo)
  -> #1698 GroupBy (First, por Cuenta)
  -> #1733 Column Filter
  -> #1734 Math Formula (Diferencia_Saldo_Lps)
  -> #1739 Rule Engine (Flag Aumento/Disminucion)
  -> #1069 Column Resorter
  -> #1728 Rule-based Row Filter (EXCLUYE 4 Usuario Perfil)
  -> #1701 CSV Writer  (SALIDA)
```

## Observación crítica para el desarrollo

No basta con replicar el orden de los nodos. Para construir el código correctamente hace falta extraer la
configuración de cada nodo (fuentes: `reglas.csv`, `diccionario_columnas.csv`, `validacion_esquemas_por_nodo.csv`):

- **Rutas y esquema de los File Reader** `#29` (mes anterior) y `#2102` (mes actual): separador, encabezados,
  tipos y mapeo exacto de columnas.
- **Mapeo de renombres** en `Column Rename` `#30` (sufijo `_Anterior`) y `#1715` (`Banca (#1)` → `Banca_2`).
  El diccionario reporta reconciliaciones por BOM / caracteres invisibles (`Perfil` vs `?Perfil`).
- **Columnas convertidas** en `String to Number` `#1706` (revisar la advertencia "No columns selected").
- **Reglas de filtrado** en los `Rule-based Row Filter` `#31–#36`. ⚠️ Ojo con el modo: `#31–#34` **conservan**
  (`include`), pero `#35/#36` **excluyen** (`exclude`) las cuentas `PLANILLA`.
- **Llave, tipo de join y columnas** del `Joiner` `#1745`: `FullOuterJoin`, `Cuenta` (izq./actual) = `Cuenta_Anterior`
  (der./anterior); puerto 1 = actual, puerto 2 = anterior.
- **Reglas de *coalesce*** de toda la cadena `#37 … #1720` (patrón `MISSING $col$ => $col_Anterior$`; casos
  especiales: `#1711` rellena con `0.00`).
- **Agregación** en `GroupBy` `#1698` (agrupar por `Cuenta`, método `First` para las 38 columnas restantes).
- **Selección final** en `Column Filter` `#1733` (18 columnas) y **orden** en `Column Resorter` `#1069`.
- **Fórmula** del `Math Formula` `#1734`: `Diferencia_Saldo_Lps = Saldo_Total_Lps_Actual - Saldo_Total_Lps_Mes_Anterior`.
- **Regla final** `#1739` (marca `Flag Aumento/Disminucion`), **filtro final** `#1728` (⚠️ *exclude*:
  descarta `Usuario Perfil IN (13653, 22319, 35881, 36747)`) y **ruta de salida** del `CSV Writer` `#1701`:
  `C:\Users\lflores\Desktop\Rutas\Banca Mas\Salidas\Salida Movimientos Saldos por Ejecutivo.csv`.

> 📄 Para el detalle completo nodo por nodo (reglas, renombres, llaves y rutas extraídas de los `settings.xml`),
> ver `Instrucciones.md` en esta misma carpeta.

> ⚠️ Estado del workflow: los File Reader y renames están `CONFIGURED`, pero desde el Rule Engine `#1730`
> en adelante los nodos están en `IDLE` con advertencias del tipo *"La columna configurada para reemplazo
> '<col>_Anterior' no se encontró; se conserva como expectativa del diseño"*. Al portar el flujo hay que
> asegurar que esas columnas `_Anterior` existan realmente tras el `Column Rename` y el `Joiner`.
