# Documentación Profunda y Legible — KNIME Workflow: Movimientos Banca Más
Nivel: lógica completa por nodo, reglas, joins, filtros, transformaciones y pseudocódigo funcional

Fuente analizada: `movimientos_bca_mas.knwf` + `movimientos_bca_mas.svg` (configuración interna extraída de los `settings.xml` de cada nodo)

## 1. Resumen ejecutivo del workflow

El workflow **Movimientos Banca Más** compara dos cortes de la cartera Banca Más — el **mes actual** (`Salida_Cartera_Banca_Masr.csv`) y el **mes anterior** (`Cartera_Banca_Mas_Mes_Anterior.csv`) — para producir un archivo de saldos por ejecutivo con la **diferencia de saldo mes contra mes**.

Cada corte se filtra a la misma población: se **conservan** `Banca_2 = "Banca Mas"` y `Codigo_Target = 14`, y se **excluyen** las cuentas `TIPO_CUENTA = "PLANILLA"` (los filtros `#35/#36` están en modo *exclude*). Los cortes se cruzan por la llave `Cuenta` mediante un **Joiner FullOuterJoin**, y una larga cadena de **Rule Engine** hace *coalesce* campo por campo (`MISSING $col$ => $col_Anterior$` / `TRUE => $col$`) para consolidar cada atributo tomando el valor del mes actual y, si falta, el del mes anterior. Luego se **agrupa por `Cuenta`** (método First), se calcula la **diferencia de saldo en Lps** con un Math Formula, se marca aumento/disminución, se reordena/filtra y se escribe el CSV de salida.

La lógica principal se concentra en: filtros `Rule-based Row Filter`, reglas de negocio `Rule Engine`, un `Joiner` FullOuterJoin por `Cuenta`, un `GroupBy` de deduplicación, un `Math Formula` de diferencia de saldos y renombres de columnas con sufijo `_Anterior`.

## 2. Flujo funcional de punta a punta

1) **Lectura de fuentes:** dos File Reader leen la cartera del mes actual (`#2102`) y del mes anterior (`#29`).
2) **Normalización:** el mes anterior se renombra con sufijo `_Anterior` (`#30`) y se convierten a número los saldos (`#1706`); el mes actual se renombra (`#1715`, `Banca (#1)` → `Banca_2`).
3) **Filtrado de población:** ambas ramas conservan `Banca Mas` (`#31/#32`) + `Codigo_Target = 14` (`#33/#34`) y **excluyen** `TIPO_CUENTA = PLANILLA` (`#35/#36`, en modo *exclude*).
4) **Cruce:** el Rule Engine `#1730` deriva `Cuenta_2_Anterior` y el **Joiner `#1745`** une actual (izq.) con anterior (der.) por `Cuenta = Cuenta_Anterior` (FullOuterJoin).
5) **Coalesce:** la cadena de Rule Engine `#37 … #1720` rellena cada columna con su versión `_Anterior` cuando el valor del mes actual está ausente.
6) **Consolidación:** `GroupBy #1698` deduplica por `Cuenta` (First); `Column Filter #1733` selecciona el conjunto final; `Math Formula #1734` calcula `Diferencia_Saldo_Lps`; `Rule Engine #1739` marca aumento/disminución; `Column Resorter #1069` reordena; `Rule-based Row Filter #1728` filtra y `CSV Writer #1701` exporta el resultado.

## 3. Reglas de negocio y filtros críticos extraídos

**Nodo #31 — Rule-based Row Filter**  _(CONSERVA las filas que cumplen)_  
`$Banca_2$ = "Banca Mas" => TRUE`  

**Nodo #33 — Rule-based Row Filter**  _(CONSERVA las filas que cumplen)_  
`$Codigo_Target$ = 14 => TRUE`  

**Nodo #35 — Rule-based Row Filter**  _(**EXCLUYE** las filas que cumplen)_  
`$TIPO_CUENTA$ = "PLANILLA" => TRUE`  

**Nodo #32 — Rule-based Row Filter**  _(CONSERVA las filas que cumplen)_  
`$Banca_2 Anterior$ = "Banca Mas" => TRUE`  

**Nodo #34 — Rule-based Row Filter**  _(CONSERVA las filas que cumplen)_  
`$Codigo_Target_Anterior$ = 14 => TRUE`  

**Nodo #36 — Rule-based Row Filter**  _(**EXCLUYE** las filas que cumplen)_  
`$TIPO_CUENTA_Anterior$ = "PLANILLA" => TRUE`  

**Nodo #1730 — Rule Engine**  ·  campo agregar: `Cuenta_2_Anterior`  
`$Perfil_Anterior$> 0 => $Cuenta_Anterior$`  

**Nodo #37 — Rule Engine**  ·  campo reemplazar: `Perfil`  
`MISSING $Perfil$ => $Perfil_Anterior$`  
`TRUE => $Perfil$`  

**Nodo #38 — Rule Engine**  ·  campo reemplazar: `Nombre_Cliente`  
`MISSING $Nombre_Cliente$ => $Nombre_Cliente_Anterior$`  
`TRUE => $Nombre_Cliente$`  

**Nodo #39 — Rule Engine**  ·  campo reemplazar: `Banca`  
`MISSING $Banca$ => $Banca_2$`  
`TRUE => $Banca$`  

**Nodo #1699 — Rule Engine**  ·  campo reemplazar: `Codigo_Target`  
`MISSING $Codigo_Target$=> $Codigo_Target_Anterior$`  
`TRUE => $Codigo_Target$`  

**Nodo #1732 — Rule Engine**  ·  campo reemplazar: `Descripcion_Target`  
`MISSING $Descripcion_Target$ => $Descripcion_Target_Anterior$`  
`TRUE => $Descripcion_Target$`  

**Nodo #1704 — Rule Engine**  ·  campo reemplazar: `Cuenta`  
`MISSING $Cuenta$ => $Cuenta_2_Anterior$`  
`TRUE => $Cuenta$`  

**Nodo #1717 — Rule Engine**  ·  campo reemplazar: `Moneda`  
`MISSING $Moneda$ => $Moneda_Anterior$`  
`TRUE => $Moneda$`  

**Nodo #1719 — Rule Engine**  ·  campo reemplazar: `Tipo_Producto`  
`MISSING $Tipo_Producto$ => $Tipo_Producto_Anterior$`  
`TRUE => $Tipo_Producto$`  

**Nodo #1714 — Rule Engine**  ·  campo reemplazar: `Codigo_Categoria`  
`MISSING $Codigo_Categoria$ => $Codigo_Categoria_Anterior$`  
`TRUE => $Codigo_Categoria$`  

**Nodo #1716 — Rule Engine**  ·  campo reemplazar: `Descripcion_Categoria`  
`MISSING $Descripcion_Categoria$=> $Descripcion_Categoria_Anterior$`  
`TRUE => $Descripcion_Categoria$`  

**Nodo #1724 — Rule Engine**  ·  campo reemplazar: `Fecha_Apertura`  
`MISSING $Fecha_Apertura$ => $Fecha_Apertura_Anterior$`  
`TRUE => $Fecha_Apertura$`  

**Nodo #1743 — Rule Engine**  ·  campo reemplazar: `Codigo_Agencia`  
`MISSING $Codigo_Agencia$ => $Codigo_Agencia_Anterior$`  
`TRUE => $Codigo_Agencia$`  

**Nodo #1740 — Rule Engine**  ·  campo reemplazar: `Nombre_Agencia`  
`MISSING $Nombre_Agencia$ => $Nombre_Agencia_Anterior$`  
`TRUE => $Nombre_Agencia$`  

**Nodo #1712 — Rule Engine**  ·  campo reemplazar: `EjecutivoPerfil`  
`MISSING $EjecutivoPerfil$ => $EjecutivoPerfil_Anterior$`  
`TRUE => $EjecutivoPerfil$`  

**Nodo #1736 — Rule Engine**  ·  campo reemplazar: `EjecutivoNombrePerfil`  
`MISSING $EjecutivoNombrePerfil$=> $EjecutivoNombrePerfil_Anterior$`  
`TRUE => $EjecutivoNombrePerfil$`  

**Nodo #1711 — Rule Engine**  ·  campo reemplazar: `Saldo_Total_Actual`  
`MISSING $Saldo_Total_Actual$ =>0.00`  
`TRUE => $Saldo_Total_Actual$`  

**Nodo #1722 — Rule Engine**  ·  campo reemplazar: `Saldo_Total_Lps_Actual`  
`MISSING $Saldo_Total_Lps_Actual$ => 0.00`  
`TRUE => $Saldo_Total_Lps_Actual$`  

**Nodo #1702 — Rule Engine**  ·  campo reemplazar: `Usuario Perfil`  
`MISSING $Usuario Perfil$=> $Usuario Perfil_Anterior$`  
`TRUE => $Usuario Perfil$`  

**Nodo #1723 — Rule Engine**  ·  campo reemplazar: `Banca_2`  
`MISSING $Banca_2$=> $Banca_2 Anterior$`  
`TRUE => $Banca_2$`  

**Nodo #1727 — Rule Engine**  ·  campo reemplazar: `TIPO_CUENTA`  
`MISSING $TIPO_CUENTA$ => $TIPO_CUENTA_Anterior$`  
`TRUE => $TIPO_CUENTA$`  

**Nodo #1725 — Rule Engine**  ·  campo reemplazar: `Perfil_Anterior`  
`MISSING $Perfil_Anterior$ => $Perfil$`  
`TRUE => $Perfil_Anterior$`  

**Nodo #1710 — Rule Engine**  ·  campo reemplazar: `Nombre_Cliente_Anterior`  
`MISSING $Nombre_Cliente_Anterior$ => $Nombre_Cliente$`  
`TRUE => $Nombre_Cliente_Anterior$`  

**Nodo #1713 — Rule Engine**  ·  campo reemplazar: `Banca_2`  
`MISSING $Banca_2$  =>$Banca$`  
`TRUE => $Banca_2$`  

**Nodo #1738 — Rule Engine**  ·  campo reemplazar: `Codigo_Target_Anterior`  
`MISSING $Codigo_Target_Anterior$=> $Codigo_Target$`  
`TRUE => $Codigo_Target_Anterior$`  

**Nodo #1741 — Rule Engine**  ·  campo reemplazar: `Descripcion_Target_Anterior`  
`MISSING $Descripcion_Target_Anterior$ => $Descripcion_Target$`  
`TRUE => $Descripcion_Target_Anterior$`  

**Nodo #1709 — Rule Engine**  ·  campo reemplazar: `Cuenta_2_Anterior`  
`MISSING $Cuenta_2_Anterior$ => $Cuenta$`  
`TRUE => $Cuenta_2_Anterior$`  

**Nodo #1705 — Rule Engine**  ·  campo reemplazar: `Moneda_Anterior`  
`MISSING $Moneda_Anterior$ => $Moneda$`  
`TRUE => $Moneda_Anterior$`  

**Nodo #1700 — Rule Engine**  ·  campo reemplazar: `Tipo_Producto_Anterior`  
`MISSING $Tipo_Producto_Anterior$ => $Tipo_Producto$`  
`TRUE => $Tipo_Producto_Anterior$`  

**Nodo #1731 — Rule Engine**  ·  campo reemplazar: `Codigo_Categoria_Anterior`  
`MISSING $Codigo_Categoria_Anterior$ => $Codigo_Categoria$`  
`TRUE => $Codigo_Categoria_Anterior$`  

**Nodo #1721 — Rule Engine**  ·  campo reemplazar: `Descripcion_Categoria_Anterior`  
`MISSING $Descripcion_Categoria_Anterior$=> $Descripcion_Categoria$`  
`TRUE => $Descripcion_Categoria_Anterior$`  

**Nodo #1707 — Rule Engine**  ·  campo reemplazar: `Fecha_Apertura_Anterior`  
`MISSING $Fecha_Apertura_Anterior$ => $Fecha_Apertura$`  
`TRUE => $Fecha_Apertura_Anterior$`  

**Nodo #1726 — Rule Engine**  ·  campo reemplazar: `Codigo_Agencia_Anterior`  
`MISSING $Codigo_Agencia_Anterior$ => $Codigo_Agencia$`  
`TRUE => $Codigo_Agencia_Anterior$`  

**Nodo #1708 — Rule Engine**  ·  campo reemplazar: `Nombre_Agencia_Anterior`  
`MISSING $Nombre_Agencia_Anterior$ => $Nombre_Agencia$`  
`TRUE => $Nombre_Agencia_Anterior$`  

**Nodo #1744 — Rule Engine**  ·  campo reemplazar: `EjecutivoPerfil_Anterior`  
`MISSING $EjecutivoPerfil_Anterior$ => $EjecutivoPerfil$`  
`TRUE => $EjecutivoPerfil_Anterior$`  

**Nodo #1703 — Rule Engine**  ·  campo reemplazar: `EjecutivoNombrePerfil_Anterior`  
`MISSING $EjecutivoNombrePerfil_Anterior$=> $EjecutivoNombrePerfil$`  
`TRUE => $EjecutivoNombrePerfil_Anterior$`  

**Nodo #1742 — Rule Engine**  ·  campo reemplazar: `Saldo_Total_Mes_Anterior`  
`MISSING $Saldo_Total_Mes_Anterior$ => 0.00`  
`TRUE => $Saldo_Total_Mes_Anterior$`  

**Nodo #1735 — Rule Engine**  ·  campo reemplazar: `Saldo_Total_Lps_Mes_Anterior`  
`MISSING $Saldo_Total_Lps_Mes_Anterior$ => 0.00`  
`TRUE => $Saldo_Total_Lps_Mes_Anterior$`  

**Nodo #1718 — Rule Engine**  ·  campo reemplazar: `Usuario Perfil_Anterior`  
`MISSING $Usuario Perfil_Anterior$=> $Usuario Perfil$`  
`TRUE => $Usuario Perfil_Anterior$`  

**Nodo #1737 — Rule Engine**  ·  campo reemplazar: `Banca_2 Anterior`  
`MISSING $Banca_2 Anterior$=> $Banca_2$`  
`TRUE => $Banca_2 Anterior$`  

**Nodo #1720 — Rule Engine**  ·  campo reemplazar: `TIPO_CUENTA_Anterior`  
`MISSING $TIPO_CUENTA_Anterior$ => $TIPO_CUENTA$`  
`TRUE => $TIPO_CUENTA_Anterior$`  

**Nodo #1739 — Rule Engine**  ·  campo agregar: `Flag Aumento/Disminucion`  
`$Diferencia_Saldo_Lps$ >=0 => "Aumento"`  
`TRUE => "Disminucion"`  

**Nodo #1728 — Rule-based Row Filter**  _(**EXCLUYE** las filas que cumplen)_  
`$Usuario Perfil$ IN (13653,22319,35881,36747) => TRUE`  

## 4. Detalle nodo por nodo con lógica implementada

Los nodos se listan en orden de flujo (fuentes → salida), siguiendo el DAG de conexiones.

### 4.1. Nodo #2102 — File Reader (deprecated)  ·  estado `CONFIGURED`
Entradas: — (fuente inicial / sin entrada)  
Salidas: 1715  
**Propósito:** lectura de fuente plana (CSV).  
**Ruta:** `file:/C:/Archivos%20Trabajo/Transversales/2025/VCP%20-%20Agencias/Salida_Cartera_Banca_Masr.csv`  
**Columnas configuradas (21)** con su tipo de dato:  

| # | Columna | Tipo de dato | Patrón de faltante |
|---:|---|---|---|
| 0 | `Perfil` | Entero (Int) | — |
| 1 | `Nombre_Cliente` | Texto (String) | `?` |
| 2 | `Banca` | Texto (String) | `?` |
| 3 | `Codigo_Target` | Entero (Int) | — |
| 4 | `Descripcion_Target` | Texto (String) | `?` |
| 5 | `Cuenta` | Decimal (Double) | — |
| 6 | `Moneda` | Texto (String) | `?` |
| 7 | `Tipo_Producto` | Texto (String) | `?` |
| 8 | `Codigo_Categoria` | Entero (Int) | — |
| 9 | `Descripcion_Categoria` | Texto (String) | `?` |
| 10 | `Fecha_Apertura` | Texto (String) | `?` |
| 11 | `Codigo_Agencia` | Decimal (Double) | — |
| 12 | `Nombre de Agencia` | Texto (String) | `?` |
| 13 | `EjecutivoPerfil` | Decimal (Double) | — |
| 14 | `EjecutivoNombrePerfil` | Texto (String) | `?` |
| 15 | `Saldo_Total` | Decimal (Double) | — |
| 16 | `Saldo_Total_Lps` | Decimal (Double) | — |
| 17 | `Usuario Perfil` | Entero (Int) | — |
| 18 | `Banca (#1)` | Texto (String) | `?` |
| 19 | `TIPO_CUENTA` | Texto (String) | `?` |
| 20 | `Cliente Digital` | Texto (String) | `?` |

### 4.2. Nodo #1715 — Column Rename (deprecated)  ·  estado `CONFIGURED`
Entradas: 2102 (puerto 1)  
Salidas: 31  
**Propósito:** renombrado de columnas (5 mapeos).  

| Columna original | Nuevo nombre |
|---|---|
| `?Perfil` | `Perfil` |
| `Saldo_Total` | `Saldo_Total_Actual` |
| `Saldo_Total_Lps` | `Saldo_Total_Lps_Actual` |
| `Banca (#1)` | `Banca_2` |
| `Nombre de Agencia` | `Nombre_Agencia` |

### 4.3. Nodo #31 — Rule-based Row Filter  ·  estado `CONFIGURED`
Entradas: 1715 (puerto 1)  
Salidas: 33  
**Propósito:** filtro de filas (conserva filas que cumplen).  
**Reglas:**  
- `$Banca_2$ = "Banca Mas" => TRUE`  

### 4.4. Nodo #33 — Rule-based Row Filter  ·  estado `CONFIGURED`
Entradas: 31 (puerto 1)  
Salidas: 35  
**Propósito:** filtro de filas (conserva filas que cumplen).  
**Reglas:**  
- `$Codigo_Target$ = 14 => TRUE`  

### 4.5. Nodo #35 — Rule-based Row Filter  ·  estado `CONFIGURED`
Entradas: 33 (puerto 1)  
Salidas: 1745  
**Propósito:** filtro de filas (excluye filas que cumplen).  
**Reglas:**  
- `$TIPO_CUENTA$ = "PLANILLA" => TRUE`  

### 4.6. Nodo #29 — File Reader (deprecated)  ·  estado `CONFIGURED`
Entradas: — (fuente inicial / sin entrada)  
Salidas: 30  
**Propósito:** lectura de fuente plana (CSV).  
**Ruta:** `file:/C:/Archivos%20Trabajo/Transversales/2025/VCP%20-%20Agencias/Cartera_Banca_Mas_Mes_Anterior.csv`  
**Columnas configuradas (21)** con su tipo de dato:  

| # | Columna | Tipo de dato | Patrón de faltante |
|---:|---|---|---|
| 0 | `Perfil` | Entero (Int) | — |
| 1 | `Nombre_Cliente` | Texto (String) | `?` |
| 2 | `Banca` | Texto (String) | `?` |
| 3 | `TargetCodigo` | Entero (Int) | — |
| 4 | `TargetDescripcion` | Texto (String) | `?` |
| 5 | `Cuenta` | Decimal (Double) | — |
| 6 | `Moneda` | Texto (String) | `?` |
| 7 | `TipoProducto` | Texto (String) | `?` |
| 8 | `CategoriaCodigo` | Entero (Int) | — |
| 9 | `CategoriaDescripcion` | Texto (String) | `?` |
| 10 | `FechaApertura` | Texto (String) | `?` |
| 11 | `AgenciaCodigo` | Decimal (Double) | — |
| 12 | `AgenciaNombre` | Texto (String) | `?` |
| 13 | `EjecutivoPerfil` | Decimal (Double) | — |
| 14 | `EjecutivoNombrePerfil` | Texto (String) | `?` |
| 15 | `SaldoTotal` | Decimal (Double) | — |
| 16 | `SaldoTotalLCY` | Decimal (Double) | — |
| 17 | `Usuario Perfil` | Entero (Int) | — |
| 18 | `Banca (#1)` | Texto (String) | `?` |
| 19 | `TIPO DE CUENTA` | Texto (String) | `?` |
| 20 | `Validacion Cliente Nuevo` | Texto (String) | `?` |

### 4.7. Nodo #30 — Column Rename (deprecated)  ·  estado `CONFIGURED`
Entradas: 29 (puerto 1)  
Salidas: 1706  
**Propósito:** renombrado de columnas (19 mapeos).  

| Columna original | Nuevo nombre |
|---|---|
| `Nombre_Cliente` | `Nombre_Cliente_Anterior` |
| `Cuenta` | `Cuenta_Anterior` |
| `Moneda` | `Moneda_Anterior` |
| `EjecutivoPerfil` | `EjecutivoPerfil_Anterior` |
| `EjecutivoNombrePerfil` | `EjecutivoNombrePerfil_Anterior` |
| `Banca (#1)` | `Banca_2 Anterior` |
| `Usuario Perfil` | `Usuario Perfil_Anterior` |
| `Perfil` | `Perfil_Anterior` |
| `SaldoTotal` | `Saldo_Total_Mes_Anterior` |
| `TargetCodigo` | `Codigo_Target_Anterior` |
| `TargetDescripcion` | `Descripcion_Target_Anterior` |
| `TipoProducto` | `Tipo_Producto_Anterior` |
| `CategoriaCodigo` | `Codigo_Categoria_Anterior` |
| `CategoriaDescripcion` | `Descripcion_Categoria_Anterior` |
| `FechaApertura` | `Fecha_Apertura_Anterior` |
| `AgenciaCodigo` | `Codigo_Agencia_Anterior` |
| `AgenciaNombre` | `Nombre_Agencia_Anterior` |
| `SaldoTotalLCY` | `Saldo_Total_Lps_Mes_Anterior` |
| `TIPO DE CUENTA` | `TIPO_CUENTA_Anterior` |

### 4.8. Nodo #1706 — String to Number  ·  estado `CONFIGURED`
Entradas: 30 (puerto 1)  
Salidas: 32  
**Propósito:** conversión String → Number.  
**Columnas convertidas → tipo resultante `Decimal (Double)`:** `Saldo_Total_Mes_Anterior`, `Saldo_Total_Lps_Mes_Anterior`

### 4.9. Nodo #32 — Rule-based Row Filter  ·  estado `CONFIGURED`
Entradas: 1706 (puerto 1)  
Salidas: 34  
**Propósito:** filtro de filas (conserva filas que cumplen).  
**Reglas:**  
- `$Banca_2 Anterior$ = "Banca Mas" => TRUE`  

### 4.10. Nodo #34 — Rule-based Row Filter  ·  estado `CONFIGURED`
Entradas: 32 (puerto 1)  
Salidas: 36  
**Propósito:** filtro de filas (conserva filas que cumplen).  
**Reglas:**  
- `$Codigo_Target_Anterior$ = 14 => TRUE`  

### 4.11. Nodo #36 — Rule-based Row Filter  ·  estado `CONFIGURED`
Entradas: 34 (puerto 1)  
Salidas: 1730  
**Propósito:** filtro de filas (excluye filas que cumplen).  
**Reglas:**  
- `$TIPO_CUENTA_Anterior$ = "PLANILLA" => TRUE`  

### 4.12. Nodo #1730 — Rule Engine  ·  estado `IDLE`
Entradas: 36 (puerto 1)  
Salidas: 1745  
**Propósito:** regla de negocio — agregar la columna `Cuenta_2_Anterior`.  
**Tipo resultante de `Cuenta_2_Anterior`:** Double  
**Reglas:**  
- `$Perfil_Anterior$> 0 => $Cuenta_Anterior$`  

### 4.13. Nodo #1745 — Joiner (deprecated)  ·  estado `IDLE`
Entradas: 35 (puerto 1), 1730 (puerto 2)  
Salidas: 37  
**Propósito:** unión de las dos ramas.  
**Tipo de join:** `FullOuterJoin`  ·  composición `MatchAll`  
**Llave izquierda (mes actual):** `Cuenta`  
**Llave derecha (mes anterior):** `Cuenta_Anterior`

### 4.14. Nodo #37 — Rule Engine  ·  estado `IDLE`
Entradas: 1745 (puerto 1)  
Salidas: 38  
**Propósito:** regla de negocio — reemplazar la columna `Perfil`.  
**Tipo de `Perfil`:** Int  
**Reglas:**  
- `MISSING $Perfil$ => $Perfil_Anterior$`  
- `TRUE => $Perfil$`  

### 4.15. Nodo #38 — Rule Engine  ·  estado `IDLE`
Entradas: 37 (puerto 1)  
Salidas: 39  
**Propósito:** regla de negocio — reemplazar la columna `Nombre_Cliente`.  
**Tipo de `Nombre_Cliente`:** String  
**Reglas:**  
- `MISSING $Nombre_Cliente$ => $Nombre_Cliente_Anterior$`  
- `TRUE => $Nombre_Cliente$`  

### 4.16. Nodo #39 — Rule Engine  ·  estado `IDLE`
Entradas: 38 (puerto 1)  
Salidas: 1699  
**Propósito:** regla de negocio — reemplazar la columna `Banca`.  
**Tipo de `Banca`:** String  
**Reglas:**  
- `MISSING $Banca$ => $Banca_2$`  
- `TRUE => $Banca$`  

### 4.17. Nodo #1699 — Rule Engine  ·  estado `IDLE`
Entradas: 39 (puerto 1)  
Salidas: 1732  
**Propósito:** regla de negocio — reemplazar la columna `Codigo_Target`.  
**Tipo de `Codigo_Target`:** Int  
**Reglas:**  
- `MISSING $Codigo_Target$=> $Codigo_Target_Anterior$`  
- `TRUE => $Codigo_Target$`  

### 4.18. Nodo #1732 — Rule Engine  ·  estado `IDLE`
Entradas: 1699 (puerto 1)  
Salidas: 1704  
**Propósito:** regla de negocio — reemplazar la columna `Descripcion_Target`.  
**Tipo de `Descripcion_Target`:** String  
**Reglas:**  
- `MISSING $Descripcion_Target$ => $Descripcion_Target_Anterior$`  
- `TRUE => $Descripcion_Target$`  

### 4.19. Nodo #1704 — Rule Engine  ·  estado `IDLE`
Entradas: 1732 (puerto 1)  
Salidas: 1717  
**Propósito:** regla de negocio — reemplazar la columna `Cuenta`.  
**Tipo de `Cuenta`:** Double  
**Reglas:**  
- `MISSING $Cuenta$ => $Cuenta_2_Anterior$`  
- `TRUE => $Cuenta$`  

### 4.20. Nodo #1717 — Rule Engine  ·  estado `IDLE`
Entradas: 1704 (puerto 1)  
Salidas: 1719  
**Propósito:** regla de negocio — reemplazar la columna `Moneda`.  
**Tipo de `Moneda`:** String  
**Reglas:**  
- `MISSING $Moneda$ => $Moneda_Anterior$`  
- `TRUE => $Moneda$`  

### 4.21. Nodo #1719 — Rule Engine  ·  estado `IDLE`
Entradas: 1717 (puerto 1)  
Salidas: 1714  
**Propósito:** regla de negocio — reemplazar la columna `Tipo_Producto`.  
**Tipo de `Tipo_Producto`:** String  
**Reglas:**  
- `MISSING $Tipo_Producto$ => $Tipo_Producto_Anterior$`  
- `TRUE => $Tipo_Producto$`  

### 4.22. Nodo #1714 — Rule Engine  ·  estado `IDLE`
Entradas: 1719 (puerto 1)  
Salidas: 1716  
**Propósito:** regla de negocio — reemplazar la columna `Codigo_Categoria`.  
**Tipo de `Codigo_Categoria`:** Int  
**Reglas:**  
- `MISSING $Codigo_Categoria$ => $Codigo_Categoria_Anterior$`  
- `TRUE => $Codigo_Categoria$`  

### 4.23. Nodo #1716 — Rule Engine  ·  estado `IDLE`
Entradas: 1714 (puerto 1)  
Salidas: 1724  
**Propósito:** regla de negocio — reemplazar la columna `Descripcion_Categoria`.  
**Tipo de `Descripcion_Categoria`:** String  
**Reglas:**  
- `MISSING $Descripcion_Categoria$=> $Descripcion_Categoria_Anterior$`  
- `TRUE => $Descripcion_Categoria$`  

### 4.24. Nodo #1724 — Rule Engine  ·  estado `IDLE`
Entradas: 1716 (puerto 1)  
Salidas: 1743  
**Propósito:** regla de negocio — reemplazar la columna `Fecha_Apertura`.  
**Tipo de `Fecha_Apertura`:** String  
**Reglas:**  
- `MISSING $Fecha_Apertura$ => $Fecha_Apertura_Anterior$`  
- `TRUE => $Fecha_Apertura$`  

### 4.25. Nodo #1743 — Rule Engine  ·  estado `IDLE`
Entradas: 1724 (puerto 1)  
Salidas: 1740  
**Propósito:** regla de negocio — reemplazar la columna `Codigo_Agencia`.  
**Tipo de `Codigo_Agencia`:** Double  
**Reglas:**  
- `MISSING $Codigo_Agencia$ => $Codigo_Agencia_Anterior$`  
- `TRUE => $Codigo_Agencia$`  

### 4.26. Nodo #1740 — Rule Engine  ·  estado `IDLE`
Entradas: 1743 (puerto 1)  
Salidas: 1712  
**Propósito:** regla de negocio — reemplazar la columna `Nombre_Agencia`.  
**Tipo de `Nombre_Agencia`:** String  
**Reglas:**  
- `MISSING $Nombre_Agencia$ => $Nombre_Agencia_Anterior$`  
- `TRUE => $Nombre_Agencia$`  

### 4.27. Nodo #1712 — Rule Engine  ·  estado `IDLE`
Entradas: 1740 (puerto 1)  
Salidas: 1736  
**Propósito:** regla de negocio — reemplazar la columna `EjecutivoPerfil`.  
**Tipo de `EjecutivoPerfil`:** Double, String  
**Reglas:**  
- `MISSING $EjecutivoPerfil$ => $EjecutivoPerfil_Anterior$`  
- `TRUE => $EjecutivoPerfil$`  

### 4.28. Nodo #1736 — Rule Engine  ·  estado `IDLE`
Entradas: 1712 (puerto 1)  
Salidas: 1711  
**Propósito:** regla de negocio — reemplazar la columna `EjecutivoNombrePerfil`.  
**Tipo de `EjecutivoNombrePerfil`:** String  
**Reglas:**  
- `MISSING $EjecutivoNombrePerfil$=> $EjecutivoNombrePerfil_Anterior$`  
- `TRUE => $EjecutivoNombrePerfil$`  

### 4.29. Nodo #1711 — Rule Engine  ·  estado `IDLE`
Entradas: 1736 (puerto 1)  
Salidas: 1722  
**Propósito:** regla de negocio — reemplazar la columna `Saldo_Total_Actual`.  
**Tipo de `Saldo_Total_Actual`:** Double  
**Reglas:**  
- `MISSING $Saldo_Total_Actual$ =>0.00`  
- `TRUE => $Saldo_Total_Actual$`  

### 4.30. Nodo #1722 — Rule Engine  ·  estado `IDLE`
Entradas: 1711 (puerto 1)  
Salidas: 1702  
**Propósito:** regla de negocio — reemplazar la columna `Saldo_Total_Lps_Actual`.  
**Tipo de `Saldo_Total_Lps_Actual`:** Double  
**Reglas:**  
- `MISSING $Saldo_Total_Lps_Actual$ => 0.00`  
- `TRUE => $Saldo_Total_Lps_Actual$`  

### 4.31. Nodo #1702 — Rule Engine  ·  estado `IDLE`
Entradas: 1722 (puerto 1)  
Salidas: 1723  
**Propósito:** regla de negocio — reemplazar la columna `Usuario Perfil`.  
**Tipo de `Usuario Perfil`:** Int  
**Reglas:**  
- `MISSING $Usuario Perfil$=> $Usuario Perfil_Anterior$`  
- `TRUE => $Usuario Perfil$`  

### 4.32. Nodo #1723 — Rule Engine  ·  estado `IDLE`
Entradas: 1702 (puerto 1)  
Salidas: 1727  
**Propósito:** regla de negocio — reemplazar la columna `Banca_2`.  
**Tipo de `Banca_2`:** String  
**Reglas:**  
- `MISSING $Banca_2$=> $Banca_2 Anterior$`  
- `TRUE => $Banca_2$`  

### 4.33. Nodo #1727 — Rule Engine  ·  estado `IDLE`
Entradas: 1723 (puerto 1)  
Salidas: 1725  
**Propósito:** regla de negocio — reemplazar la columna `TIPO_CUENTA`.  
**Tipo de `TIPO_CUENTA`:** String  
**Reglas:**  
- `MISSING $TIPO_CUENTA$ => $TIPO_CUENTA_Anterior$`  
- `TRUE => $TIPO_CUENTA$`  

### 4.34. Nodo #1725 — Rule Engine  ·  estado `IDLE`
Entradas: 1727 (puerto 1)  
Salidas: 1710  
**Propósito:** regla de negocio — reemplazar la columna `Perfil_Anterior`.  
**Tipo de `Perfil_Anterior`:** Derivado por Rule Engine, Int  
**Reglas:**  
- `MISSING $Perfil_Anterior$ => $Perfil$`  
- `TRUE => $Perfil_Anterior$`  

### 4.35. Nodo #1710 — Rule Engine  ·  estado `IDLE`
Entradas: 1725 (puerto 1)  
Salidas: 1713  
**Propósito:** regla de negocio — reemplazar la columna `Nombre_Cliente_Anterior`.  
**Tipo de `Nombre_Cliente_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $Nombre_Cliente_Anterior$ => $Nombre_Cliente$`  
- `TRUE => $Nombre_Cliente_Anterior$`  

### 4.36. Nodo #1713 — Rule Engine  ·  estado `IDLE`
Entradas: 1710 (puerto 1)  
Salidas: 1738  
**Propósito:** regla de negocio — reemplazar la columna `Banca_2`.  
**Tipo de `Banca_2`:** String  
**Reglas:**  
- `MISSING $Banca_2$  =>$Banca$`  
- `TRUE => $Banca_2$`  

### 4.37. Nodo #1738 — Rule Engine  ·  estado `IDLE`
Entradas: 1713 (puerto 1)  
Salidas: 1741  
**Propósito:** regla de negocio — reemplazar la columna `Codigo_Target_Anterior`.  
**Tipo de `Codigo_Target_Anterior`:** Derivado por Rule Engine, Int  
**Reglas:**  
- `MISSING $Codigo_Target_Anterior$=> $Codigo_Target$`  
- `TRUE => $Codigo_Target_Anterior$`  

### 4.38. Nodo #1741 — Rule Engine  ·  estado `IDLE`
Entradas: 1738 (puerto 1)  
Salidas: 1709  
**Propósito:** regla de negocio — reemplazar la columna `Descripcion_Target_Anterior`.  
**Tipo de `Descripcion_Target_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $Descripcion_Target_Anterior$ => $Descripcion_Target$`  
- `TRUE => $Descripcion_Target_Anterior$`  

### 4.39. Nodo #1709 — Rule Engine  ·  estado `IDLE`
Entradas: 1741 (puerto 1)  
Salidas: 1705  
**Propósito:** regla de negocio — reemplazar la columna `Cuenta_2_Anterior`.  
**Tipo de `Cuenta_2_Anterior`:** Derivado por Rule Engine, Double  
**Reglas:**  
- `MISSING $Cuenta_2_Anterior$ => $Cuenta$`  
- `TRUE => $Cuenta_2_Anterior$`  

### 4.40. Nodo #1705 — Rule Engine  ·  estado `IDLE`
Entradas: 1709 (puerto 1)  
Salidas: 1700  
**Propósito:** regla de negocio — reemplazar la columna `Moneda_Anterior`.  
**Tipo de `Moneda_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $Moneda_Anterior$ => $Moneda$`  
- `TRUE => $Moneda_Anterior$`  

### 4.41. Nodo #1700 — Rule Engine  ·  estado `IDLE`
Entradas: 1705 (puerto 1)  
Salidas: 1731  
**Propósito:** regla de negocio — reemplazar la columna `Tipo_Producto_Anterior`.  
**Tipo de `Tipo_Producto_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $Tipo_Producto_Anterior$ => $Tipo_Producto$`  
- `TRUE => $Tipo_Producto_Anterior$`  

### 4.42. Nodo #1731 — Rule Engine  ·  estado `IDLE`
Entradas: 1700 (puerto 1)  
Salidas: 1721  
**Propósito:** regla de negocio — reemplazar la columna `Codigo_Categoria_Anterior`.  
**Tipo de `Codigo_Categoria_Anterior`:** Derivado por Rule Engine, Int  
**Reglas:**  
- `MISSING $Codigo_Categoria_Anterior$ => $Codigo_Categoria$`  
- `TRUE => $Codigo_Categoria_Anterior$`  

### 4.43. Nodo #1721 — Rule Engine  ·  estado `IDLE`
Entradas: 1731 (puerto 1)  
Salidas: 1707  
**Propósito:** regla de negocio — reemplazar la columna `Descripcion_Categoria_Anterior`.  
**Tipo de `Descripcion_Categoria_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $Descripcion_Categoria_Anterior$=> $Descripcion_Categoria$`  
- `TRUE => $Descripcion_Categoria_Anterior$`  

### 4.44. Nodo #1707 — Rule Engine  ·  estado `IDLE`
Entradas: 1721 (puerto 1)  
Salidas: 1726  
**Propósito:** regla de negocio — reemplazar la columna `Fecha_Apertura_Anterior`.  
**Tipo de `Fecha_Apertura_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $Fecha_Apertura_Anterior$ => $Fecha_Apertura$`  
- `TRUE => $Fecha_Apertura_Anterior$`  

### 4.45. Nodo #1726 — Rule Engine  ·  estado `IDLE`
Entradas: 1707 (puerto 1)  
Salidas: 1708  
**Propósito:** regla de negocio — reemplazar la columna `Codigo_Agencia_Anterior`.  
**Tipo de `Codigo_Agencia_Anterior`:** Derivado por Rule Engine, Double  
**Reglas:**  
- `MISSING $Codigo_Agencia_Anterior$ => $Codigo_Agencia$`  
- `TRUE => $Codigo_Agencia_Anterior$`  

### 4.46. Nodo #1708 — Rule Engine  ·  estado `IDLE`
Entradas: 1726 (puerto 1)  
Salidas: 1744  
**Propósito:** regla de negocio — reemplazar la columna `Nombre_Agencia_Anterior`.  
**Tipo de `Nombre_Agencia_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $Nombre_Agencia_Anterior$ => $Nombre_Agencia$`  
- `TRUE => $Nombre_Agencia_Anterior$`  

### 4.47. Nodo #1744 — Rule Engine  ·  estado `IDLE`
Entradas: 1708 (puerto 1)  
Salidas: 1703  
**Propósito:** regla de negocio — reemplazar la columna `EjecutivoPerfil_Anterior`.  
**Tipo de `EjecutivoPerfil_Anterior`:** Derivado por Rule Engine, Double, String  
**Reglas:**  
- `MISSING $EjecutivoPerfil_Anterior$ => $EjecutivoPerfil$`  
- `TRUE => $EjecutivoPerfil_Anterior$`  

### 4.48. Nodo #1703 — Rule Engine  ·  estado `IDLE`
Entradas: 1744 (puerto 1)  
Salidas: 1742  
**Propósito:** regla de negocio — reemplazar la columna `EjecutivoNombrePerfil_Anterior`.  
**Tipo de `EjecutivoNombrePerfil_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $EjecutivoNombrePerfil_Anterior$=> $EjecutivoNombrePerfil$`  
- `TRUE => $EjecutivoNombrePerfil_Anterior$`  

### 4.49. Nodo #1742 — Rule Engine  ·  estado `IDLE`
Entradas: 1703 (puerto 1)  
Salidas: 1735  
**Propósito:** regla de negocio — reemplazar la columna `Saldo_Total_Mes_Anterior`.  
**Tipo de `Saldo_Total_Mes_Anterior`:** Derivado por Rule Engine, Double  
**Reglas:**  
- `MISSING $Saldo_Total_Mes_Anterior$ => 0.00`  
- `TRUE => $Saldo_Total_Mes_Anterior$`  

### 4.50. Nodo #1735 — Rule Engine  ·  estado `IDLE`
Entradas: 1742 (puerto 1)  
Salidas: 1718  
**Propósito:** regla de negocio — reemplazar la columna `Saldo_Total_Lps_Mes_Anterior`.  
**Tipo de `Saldo_Total_Lps_Mes_Anterior`:** Derivado por Rule Engine, Double  
**Reglas:**  
- `MISSING $Saldo_Total_Lps_Mes_Anterior$ => 0.00`  
- `TRUE => $Saldo_Total_Lps_Mes_Anterior$`  

### 4.51. Nodo #1718 — Rule Engine  ·  estado `IDLE`
Entradas: 1735 (puerto 1)  
Salidas: 1737  
**Propósito:** regla de negocio — reemplazar la columna `Usuario Perfil_Anterior`.  
**Tipo de `Usuario Perfil_Anterior`:** Derivado por Rule Engine, Int  
**Reglas:**  
- `MISSING $Usuario Perfil_Anterior$=> $Usuario Perfil$`  
- `TRUE => $Usuario Perfil_Anterior$`  

### 4.52. Nodo #1737 — Rule Engine  ·  estado `IDLE`
Entradas: 1718 (puerto 1)  
Salidas: 1720  
**Propósito:** regla de negocio — reemplazar la columna `Banca_2 Anterior`.  
**Tipo de `Banca_2 Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $Banca_2 Anterior$=> $Banca_2$`  
- `TRUE => $Banca_2 Anterior$`  

### 4.53. Nodo #1720 — Rule Engine  ·  estado `IDLE`
Entradas: 1737 (puerto 1)  
Salidas: 1698  
**Propósito:** regla de negocio — reemplazar la columna `TIPO_CUENTA_Anterior`.  
**Tipo de `TIPO_CUENTA_Anterior`:** Derivado por Rule Engine, String  
**Reglas:**  
- `MISSING $TIPO_CUENTA_Anterior$ => $TIPO_CUENTA$`  
- `TRUE => $TIPO_CUENTA_Anterior$`  

### 4.54. Nodo #1698 — GroupBy  ·  estado `IDLE`
Entradas: 1720 (puerto 1)  
Salidas: 1733  
**Propósito:** agrupación / deduplicación.  
**Agrupa por:** `Cuenta`  
**Política de nombres:** Keep original name(s)  
**Agregación:** 38 columnas, método(s) `First` (cada columna toma el primer valor por cuenta).

### 4.55. Nodo #1733 — Column Filter  ·  estado `IDLE`
Entradas: 1698 (puerto 1)  
Salidas: 1734  
**Propósito:** selección de columnas de salida.  
**Columnas incluidas (18):** `Cuenta`, `Perfil`, `Nombre_Cliente`, `Codigo_Target`, `Descripcion_Target`, `Moneda`, `Tipo_Producto`, `Codigo_Categoria`, `Descripcion_Categoria`, `Fecha_Apertura`, `Codigo_Agencia`, `Nombre_Agencia`, `EjecutivoPerfil`, `EjecutivoNombrePerfil`, `Saldo_Total_Lps_Actual`, `Usuario Perfil`, `TIPO_CUENTA`, `Saldo_Total_Lps_Mes_Anterior`

### 4.56. Nodo #1734 — Math Formula  ·  estado `IDLE`
Entradas: 1733 (puerto 1)  
Salidas: 1739  
**Propósito:** cálculo con Math Formula.  
**Expresión:** `$Saldo_Total_Lps_Actual$-$Saldo_Total_Lps_Mes_Anterior$`  
**Columna resultado:** `Diferencia_Saldo_Lps` (reemplaza) → tipo resultante `Decimal (Double)`

### 4.57. Nodo #1739 — Rule Engine  ·  estado `IDLE`
Entradas: 1734 (puerto 1)  
Salidas: 1069  
**Propósito:** regla de negocio — agregar la columna `Flag Aumento/Disminucion`.  
**Tipo resultante de `Flag Aumento/Disminucion`:** Texto (String)  
**Reglas:**  
- `$Diferencia_Saldo_Lps$ >=0 => "Aumento"`  
- `TRUE => "Disminucion"`  

### 4.58. Nodo #1069 — Column Resorter  ·  estado `IDLE`
Entradas: 1739 (puerto 1)  
Salidas: 1728  
**Propósito:** reordenamiento de columnas para la salida.  
**Orden final (21):** `Perfil`, `Nombre_Cliente`, `Codigo_Target`, `Descripcion_Target`, `Moneda`, `Cuenta`, `Tipo_Producto`, `Codigo_Categoria`, `Descripcion_Categoria`, `Fecha_Apertura`, `Codigo_Agencia`, `Nombre_Agencia`, `EjecutivoPerfil`, `EjecutivoNombrePerfil`, `Usuario Perfil`, `TIPO_CUENTA`, `Saldo_Total_Lps_Mes_Anterior`, `Saldo_Total_Lps_Actual`, `Diferencia_Saldo_Lps`, `Flag Aumento/Disminucion`, `<any unknown new column>`

### 4.59. Nodo #1728 — Rule-based Row Filter  ·  estado `IDLE`
Entradas: 1069 (puerto 1)  
Salidas: 1701  
**Propósito:** filtro de filas (excluye filas que cumplen).  
**Reglas:**  
- `$Usuario Perfil$ IN (13653,22319,35881,36747) => TRUE`  

### 4.60. Nodo #1701 — CSV Writer (deprecated)  ·  estado `IDLE`
Entradas: 1728 (puerto 1)  
Salidas: — (salida final / sin destino)  
**Propósito:** escritura del archivo de salida (CSV).  
**Ruta de salida:** `C:\Users\lflores\Desktop\Rutas\Banca Mas\Salidas\Salida Movimientos Saldos por Ejecutivo.csv`

### 4.61. Nodo #2266 — Rule_based Row Filter (#2266) [nodo sin configuración]
Nodo presente en el workflow pero **sin `settings.xml`** (desconectado / no configurado). No participa en el DAG de datos.

