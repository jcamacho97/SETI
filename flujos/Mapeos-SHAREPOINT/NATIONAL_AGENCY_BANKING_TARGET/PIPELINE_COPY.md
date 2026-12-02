# Copy activity — SharePoint `NATIONAL_AGENCY_BANKING_TARGET` → Lakehouse

Destino: `lh_canales_productividadAgencia_silver.ARCHIVOS_KNIME.national_agency_banking_target`
Volumen: 67 items, 20 columnas.

## ¿El Copy detecta los campos solo?

Detecta **los del origen**, no el mapeo completo. En concreto:

| Qué | ¿Automático? |
|---|---|
| Leer las columnas de la lista de SharePoint | Sí — botón **Import schemas** en la pestaña Mapping |
| Listar las columnas de la tabla destino | Sí — sale del DDL que ya corriste |
| **Emparejar origen ↔ destino** | **No.** Los nombres no coinciden, hay que pararlos uno por uno |
| Descartar los campos de sistema de SharePoint | No. Hay que borrarlos de la lista a mano |

El automapping por nombre no sirve acá: SharePoint no entrega `Nombre agencia`, entrega el
**nombre interno** del campo (`Nombre_x0020_agencia`, o `field_3` si la lista se creó importando
un Excel). Por eso el mapeo va explícito.

Para ver el nombre interno real de una columna: **Configuración de la lista → clic en la columna →
mirar el parámetro `Field=` de la URL**. O simplemente dale **Import schemas** y lee lo que traiga.

## Pasos

### 1. Crear la tabla

Dos formas, la que te quede mejor:

- **Notebook PySpark**: pegar `crear_tabla_national_agency_banking_target.py` en una celda y correr.
- **New Spark SQL query** del lakehouse, o una celda `%%sql` de notebook: pegar
  `DDL_NATIONAL_AGENCY_BANKING_TARGET.sql`.

En cualquiera de las dos, el lakehouse `lh_canales_productividadAgencia_silver` tiene que estar
adjunto/seleccionado: por eso el DDL usa `ARCHIVOS_KNIME.tabla` y no el nombre de tres partes.

Ojo con dos cosas que hacen fallar el paste:

- `%%sql` es un magic **de notebook**. En "New Spark SQL query" no existe y tira
  `[PARSE_SYNTAX_ERROR] Syntax error at or near '%'`.
- Spark ejecuta **una sentencia a la vez**. Pegar varias juntas tira
  `[PARSE_SYNTAX_ERROR] extra input 'CREATE'`.

El SQL analytics endpoint del lakehouse es de solo lectura: ahí el CREATE TABLE no funciona,
tiene que ser Spark.

### 2. Crear la conexión a SharePoint

El conector **SharePoint Online List** solo admite autenticación por **Service Principal**, no
por usuario. Antes de crear la conexión hay que tener:

- App registrada en Entra ID (Application ID + Secret + Tenant ID)
- Permiso concedido sobre el sitio de SharePoint (`Sites.Read.All`, o app-only vía
  `/_layouts/15/appinv.aspx` sobre el sitio específico)

Site URL: `https://<tenant>.sharepoint.com/sites/<sitio>` — **sin** `/Lists/...` al final.

Si ya creaste la conexión para `NATIONAL_AGENCY_TARGET`, reutilizá esa.

### 3. Source

- Connection: la del paso 2
- List name: `NATIONAL_AGENCY_BANKING_TARGET`
- Query (opcional): filtro OData si algún día querés incremental,
  ej. `Modified ge datetime'2026-01-01T00:00:00Z'`

### 4. Destination

- Connection: el lakehouse `lh_canales_productividadAgencia_silver`
- Root folder: **Tables**
- Schema: `ARCHIVOS_KNIME` · Table: `national_agency_banking_target`
- **Table action: Overwrite** — con 67 filas el refresh completo es lo más simple y evita el
  problema de que SharePoint no reporta borrados

### 5. Mapping

Dale **Import schemas**, borrá los campos de sistema que trae SharePoint (`Attachments`, `GUID`,
`ContentTypeId`, `ComplianceAssetId`, `OData__UIVersionString`, `FileSystemObjectType`,
`ServerRedirectedEmbedUri`, …) y emparejá las 20 que importan:

| Columna en SharePoint | Columna destino | Tipo destino |
|---|---|---|
| ID | `ID` | INT |
| Código de empleado | `CODIGO_DE_EMPLEADO` | STRING |
| Nombre del colaborador | `NOMBRE_DEL_COLABORADOR` | STRING |
| Nombre agencia | `NOMBRE_AGENCIA` | STRING |
| Usuario T24 | `USUARIO_T24` | STRING |
| Usuario ABANKS | `USUARIO_ABANKS` | STRING |
| Zona | `ZONA` | STRING |
| Puesto | `PUESTO` | STRING |
| Meta saldos apertura cliente nuevo | `META_SALDOS_APERTURA_CLIENTE_NUEVO` | DECIMAL(18,2) |
| Meta saldos apertura neta cliente existente | `META_SALDOS_APERTURA_NETA_CLIENTE_EXISTENTE` | DECIMAL(18,2) |
| Total cash | `TOTAL_CASH` | DECIMAL(18,2) |
| Tc | `TC` | DECIMAL(10,2) |
| Clientes nuevos segmento banca+ | `CLIENTES_NUEVOS_SEGMENTO_BANCA_MAS` | DECIMAL(10,2) |
| Meta prima de seguros | `META_PRIMA_DE_SEGUROS` | DECIMAL(18,2) |
| Meta apertura pensiones | `META_APERTURA_PENSIONES` | DECIMAL(18,2) |
| Crecimiento ahorro/ Cks y Cds cartera individual | `CRECIMIENTO_AHORRO_CKS_CDS_CARTERA_INDIVIDUAL` | DECIMAL(18,2) |
| Modificado | `MODIFICADO` | TIMESTAMP |
| Creado | `CREADO` | TIMESTAMP |
| Creado por | `CREADO_POR` | STRING |
| Modificado por | `MODIFICADO_POR` | STRING |

### 6. Validar

```sql
SELECT COUNT(*) FROM ARCHIVOS_KNIME.national_agency_banking_target;
-- esperado: 67

SELECT COUNT(*) FROM ARCHIVOS_KNIME.national_agency_banking_target WHERE TOTAL_CASH IS NULL;
-- esperado: 0. Si da > 0, el mapeo de esa columna quedó suelto

SELECT COUNT(*) FROM ARCHIVOS_KNIME.national_agency_banking_target WHERE CODIGO_DE_EMPLEADO = 'NA';
-- esperado: 4 (las plazas VACANTE)
```

## Cosas que se van a atravesar

1. **`Creado por` / `Modificado por` son campos lookup.** Sin `$expand=Author,Editor` el conector
   trae el Id numérico del usuario, no `Julian Dario Bravo Tuay`. Si no lo vas a expandir, cambiá
   esas dos columnas a `INT` en el DDL.
2. **`Creado` y `Modificado` llegan en UTC** desde la API REST. El export CSV los mostraba en hora
   local (`18/08/2026 16:20`), así que no los compares directo contra lo que ya validamos.
3. **Moneda llega como Double.** El Copy la convierte a DECIMAL sin configuración extra. Si el
   pipeline reclama, habilitá *Type conversion* en el sink.
4. **`TC` y `CLIENTES_NUEVOS_SEGMENTO_BANCA_MAS`**: el export no permite saber si en la lista son
   Texto o Número con 0 decimales. `DECIMAL(10,2)` aguanta los dos casos porque todos los valores
   son numéricos, pero confirmalo en *Import schemas*.
5. **`CODIGO_DE_EMPLEADO` no es clave.** Hay 4 filas con el literal `'NA'` (plazas VACANTE). La
   clave real es `ID`. Si en SharePoint esa columna quedó como Número, el `'NA'` no cabría — o sea
   que es Texto, y hay que mantenerla como STRING.
