# Lineage / orden de nodos para construir la salida 1080

Archivo fuente analizado: `seguros.svg`.

> Nota: este orden se extrajo visualmente del diagrama SVG. Sirve como guía de implementación, pero el equipo debe validar la configuración interna de cada nodo en KNIME antes de codificar reglas, joins y mapeos.

## Salida objetivo

| Salida | Nodo | Tipo / función visible |
|---|---:|---|
| Archivo/hoja final | 1080 | XLS Sheet Appender |

## Camino principal hacia la salida 1080

| Orden | Nodo | Tipo / función visible | Comentario |
|---:|---:|---|---|
| 1 | Fuente | File Reader - `ID` | Insumo de entrada para la concatenación. |
| 2 | Fuente | File Reader - `Colocacion Auto` | Insumo de entrada para la concatenación. |
| 3 | 2416 | Concatenate | Une los insumos `ID` y `Colocacion Auto`. |
| 4 | 2394 | Rule Engine | Aplica reglas condicionales iniciales. |
| 5 | 2395 | String Manipulation | Transforma cadenas / campos texto. |
| 6 | 2393 | String to Number | Convierte campos texto a numéricos. |
| 7 | 2396 | Column Rename | Renombra columnas antes del join. |
| 8 | 2071 | Joiner (deprecated) | Cruza el flujo principal con el maestro de empleados. |
| 9 | 2398 | Rule Engine | Aplica reglas posteriores al join. |
| 10 | 2397 | String to Date/Time (legacy) | Convierte campos de fecha/hora. |
| 11 | 1080 | XLS Sheet Appender (deprecated) | Genera/agrega la salida final. |

## Rama auxiliar que alimenta el Joiner 2071

| Orden | Nodo | Tipo / función visible | Comentario |
|---:|---:|---|---|
| A1 | Fuente | File Reader - `Maestro Empleados` | Insumo maestro para enriquecer el flujo principal. |
| A2 | 1342 | Column Rename (deprecated) | Normaliza nombres de columnas del maestro. |
| A3 | 2071 | Joiner (deprecated) | Se une con el flujo principal. |

## Diagrama textual simplificado

```text
File Reader ID
        \
         -> Node 2416 Concatenate
        /
File Reader Colocacion Auto
         -> Node 2394 Rule Engine
         -> Node 2395 String Manipulation
         -> Node 2393 String to Number
         -> Node 2396 Column Rename
         -> Node 2071 Joiner
                ^
                |
        File Reader Maestro Empleados
         -> Node 1342 Column Rename
         -> Node 2071 Joiner
         -> Node 2398 Rule Engine
         -> Node 2397 String to Date/Time
         -> Node 1080 XLS Sheet Appender
```

## Observación crítica para el desarrollo

No basta con replicar el orden de los nodos. Para construir el código correctamente, hace falta extraer la configuración de cada nodo:

- reglas del `Rule Engine` 2394 y 2398;
- expresiones del `String Manipulation` 2395;
- columnas convertidas en `String to Number` 2393;
- mapeo de renombres en `Column Rename` 2396 y 1342;
- llaves, tipo de join y columnas seleccionadas en `Joiner` 2071;
- campos convertidos en `String to Date/Time` 2397;
- nombre de hoja/ruta de salida del `XLS Sheet Appender` 1080.
