# Prompt — Documentación profunda de un workflow KNIME en Word

Prompt reutilizable para generar, a partir de un `.knwf`, el documento Word de documentación
nodo por nodo. Reemplazá lo que está entre `<...>` y pegalo.

---

## El prompt

```
Necesito la documentación profunda y legible de un workflow KNIME, en un archivo Word,
con el mismo formato que usamos en el equipo.

INSUMOS
- Workflow: <ruta al archivo .knwf>
- SVG del lienzo: <ruta al .svg>  (opcional, solo para la imagen del mapa y las etiquetas)
- Summary JSON de KNIME: <ruta al .json>  (opcional, trae los tipos de dato de cada fuente)
- Rama a documentar: <nombre de la rama, o "todo el workflow">

DE DÓNDE SACAR LA VERDAD
El .knwf es un ZIP. Descomprimilo y trabajá sobre:
- workflow.knime  -> nodos, coordenadas, conexiones y anotaciones del lienzo
- <Nodo> (#id)/settings.xml -> la configuración real de cada nodo
Esa es la fuente autoritativa. El SVG y cualquier PDF previo son apoyo visual, NO fuente.
Los metanodos tienen su propio workflow.knime adentro: hay que entrar y documentarlos.

REGLAS DE INTERPRETACIÓN (no las adivines, verificalas en el XML)
1. Rule-based Row Filter: la clave `include` decide todo.
   include=true  -> MANTIENE las filas que cumplen la regla
   include=false -> DESCARTA las filas que cumplen la regla
   Documentá siempre cuál de las dos es; es el error más caro si se lee al revés.
2. Rule Engine: si `append-column=true` crea la columna de `new-column-name`;
   si es false, reemplaza la de `replace-column-name`.
3. String Manipulation: puede traer `append_column=true` apuntando a la MISMA columna de
   origen. En ese caso reemplaza en sitio, no agrega. Verificalo comparando el conteo de
   columnas antes y después (ver punto 6).
4. GroupBy: las columnas de agrupación están en `grouByColumns/InclList`, no en
   `included_names`. Si no las leés de ahí, vas a reportar como "no usadas" columnas que sí
   definen el grano.
5. Joiner: `includeLeftUnmatchedInOutput` distingue LEFT de INNER join. Indicá también qué
   columnas aporta cada lado (`leftColumnSelectionConfig` / `rightColumnSelectionConfig`).
6. Cada nodo ejecutado guarda `port_object_summary` con "Rows: N, Cols: M" de la última
   corrida. Usalo como resumen de ejecución de cada nodo y para validar interpretaciones.

QUÉ ENTREGAR (un .docx con esta estructura exacta)
Portada
  - Título: "Documentación Profunda y Legible - Workflow KNIME"
  - Subtítulo: "<Nombre del flujo> - Lógica completa por nodo"
  - Párrafo introductorio explicando el objetivo del documento
  - Tabla Atributo | Valor: autor original, fecha de creación, última edición, versión de
    KNIME, rama documentada, nodos detectados, conexiones detectadas, tipos principales de
    nodo con su conteo
Índice automático (campo TOC)
1. Resumen ejecutivo del workflow
   Qué hace el proceso en lenguaje de negocio: qué representa una fila de la salida, de dónde
   sale la información, cómo se enriquece y qué produce. Después, un párrafo sobre en qué
   tipos de nodo se apoya.
2. Fuentes y salidas detectadas
   Tabla: Componente | Ruta o archivo | Detalle | Resumen de ejecución
3. Esquema de la salida
   Tabla: campo de salida | de qué columna de origen sale y en qué nodo se calcula
4. Mapa funcional del proceso
   Imagen del lienzo (renderizá el SVG) y tabla de secuencia en orden topológico:
   Paso | Nodo | Tipo | Función principal | Entrada desde | Salida hacia
5. Fases del proceso
   Agrupación de los nodos en bloques lógicos con su conteo
6. Detalle por nodo
   Una sección "6.N. Nodo #<id> - <Tipo>" por cada nodo, en orden de ejecución, con:
   - Tabla Campo | Detalle: carpeta/instancia KNIME, estado, entradas desde nodos, salidas
     hacia nodos, resumen de ejecución, etiqueta con la que se ve el nodo en el SVG
   - "Qué hace:" viñetas en lenguaje funcional, con las reglas y expresiones literales
   - "Configuración técnica relevante:" viñetas con los parámetros que cambian el resultado
   - "Código / lógica implementada detectada en settings.xml:" volcado plano en monoespaciado,
     con el formato  model/ruta/clave: valor
   - Si es metanodo, listá sus nodos internos con sus reglas

FORMATO DEL WORD
- Usá estilos Heading 1 y Heading 2 reales para que funcione el panel de navegación y el
  índice. No simules títulos con negrita.
- Tablas con estilo de cuadrícula y cabecera sombreada.
- El volcado de settings.xml en fuente monoespaciada, 8 pt.
- En los nodos lectores, omití el volcado de `individual_specs` y `table_transformation`
  (son cientos de líneas de specs de columnas). Dejá lo útil: ruta, delimitador, encoding,
  comillas. Marcá lo omitido para que se note que fue una decisión.

CÓMO UBICAR UN NODO EN EL SVG (incluilo en el documento)
KNIME escribe UNA sola etiqueta bajo cada nodo: la anotación si el nodo tiene una, y si no
"Node <id>". Por eso los nodos anotados no se encuentran buscando su número. Incluí en cada
sección la etiqueta real, y una tabla de referencia con los nodos que llevan anotación.

CALIDAD
- No inventes lógica de negocio que no esté en el XML. Si algo es interpretación, decilo.
- Si una regla parece un error (una fecha imposible, un promedio sobre un código, un filtro
  que deja filas huérfanas), no lo corrijas: documentalo tal cual y anotalo como duda.
- Verificá tus lecturas contra los conteos de filas y columnas de cada nodo. Si tu
  interpretación no cuadra con el conteo, la interpretación está mal.
- Al final, listá aparte las dudas funcionales y las técnicas, cada una indicando el nodo y
  la rama donde vive.
```

---

## Notas para quien lo use

**Sobre el alcance.** Si el workflow tiene ramas paralelas (dos procesos casi idénticos en el
mismo lienzo), conviene documentar una por documento. Se detectan buscando subgrafos disjuntos:
partir de cada nodo fuente y ver hasta dónde llega; si dos conjuntos solo se tocan al final, son
ramas separadas.

**Sobre la imagen del mapa.** Si no hay convertidor de SVG instalado, se puede renderizar con
Chrome en modo headless:

```
chrome --headless --disable-gpu --hide-scrollbars ^
  --screenshot=<salida.png> --window-size=<ancho>,<alto> "file:///<ruta al svg>"
```

**Sobre el JSON de summary.** Si KNIME generó un summary en JSON, ahí está el
`table_spec_config` con el **tipo de dato de cada columna** de cada fuente, que el `.knwf` no
expone. Vale la pena pedirlo cuando la documentación va a servir para migrar el flujo.

**Lo que más valor agrega** y no suele estar en la documentación automática: el resumen ejecutivo
en lenguaje de negocio, la tabla del esquema de salida campo por campo, y la lista de dudas al
final. Lo demás lo puede volcar cualquier script; eso no.
