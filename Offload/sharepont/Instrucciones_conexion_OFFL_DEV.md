# Instrucciones — Conexion a SharePoint (sitio OFFL_DEV)

Documento de continuidad para que cualquier agente pueda conectarse a este sitio de SharePoint
sin depender del historial de una conversacion anterior. Reusa el script y el patron de
autenticacion que ya se probo contra otro sitio del mismo tenant (`Mapeos-SHAREPOINT/sp_conexion.py`,
usado originalmente contra `/sites/PCAD-DEVQA/CAD-DEV`, lista `CONSOLIDATED_AGENCY`).

## 1. Que es esto

Conexion de solo lectura (por defecto) a listas de SharePoint via Microsoft Graph API, sin
Selenium ni scraping de la pagina web. El link que origino este pedido:

```
https://ficohsa0.sharepoint.com/sites/PCAD-DEVQA/OFFL_DEV/_layouts/15/viewlsts.aspx?view=14
```

Esa URL es la pagina de "contenido del sitio" (todas las listas de `OFFL_DEV`), no una lista
puntual. Antes de poder leer o exportar datos hace falta identificar el nombre interno de la
lista especifica dentro de ese sitio (ver paso 3).

## 2. Datos de conexion

| Variable | Valor |
|---|---|
| Host | `ficohsa0.sharepoint.com` |
| Sitio | `/sites/PCAD-DEVQA/OFFL_DEV` |
| Lista | Por confirmar — ver paso 3 para listar las disponibles |
| Script | `Mapeos-SHAREPOINT/sp_conexion.py` |
| Client ID (app registrada) | `14d82eec-204b-4c2f-b7e8-296a70dab67e` |
| Autenticacion | MSAL, device code flow (login interactivo de una persona, no credenciales guardadas) |
| Cache de token | `~/.sp_ficohsa/msal_cache.bin` (cifrado, persiste entre corridas) |
| Permisos | `Sites.Read.All` (lectura, default) o `Sites.ReadWrite.All` (escritura, opcional) |

## 3. Pasos

### 3.1 Login (una sola vez, o cuando el token expire)

```
python sp_conexion.py login
```

Imprime un link y un codigo de 9 caracteres. Una persona con acceso al sitio tiene que abrir ese
link en el navegador y pegar el codigo para autorizar. Despues:

```
python sp_conexion.py esperar
```

Confirma que el login quedo guardado (usuario conectado y permisos obtenidos).

### 3.2 Adaptar el script a este sitio

Editar `Mapeos-SHAREPOINT/sp_conexion.py`, cambiar las dos constantes:

```python
SITIO = "/sites/PCAD-DEVQA/OFFL_DEV"
LISTA = "<nombre interno de la lista, confirmar con el paso 3.3>"
```

`HOST` no cambia, es el mismo tenant (`ficohsa0.sharepoint.com`).

### 3.3 Descubrir las listas disponibles en el sitio

Antes de fijar `LISTA`, correr esto para ver que listas hay en `OFFL_DEV` (usa las funciones ya
definidas en el script, sin necesidad de modificarlo todavia):

```python
from sp_conexion import token, get, GRAPH

tk = token()
site = get(f"{GRAPH}/sites/ficohsa0.sharepoint.com:/sites/PCAD-DEVQA/OFFL_DEV", tk)
listas = get(f"{GRAPH}/sites/{site['id']}/lists", tk, {"$select": "id,name,displayName"})["value"]
for l in listas:
    print(l["name"], "->", l["displayName"])
```

Con el nombre interno (`name`) de la lista que corresponda, completar `LISTA` en el paso 3.2.

### 3.4 Probar la conexion

```
python sp_conexion.py probar
```

Imprime: usuario conectado, URL del sitio, nombre e id de la lista, columnas (nombre interno →
nombre visible) y cantidad de items. Sirve para confirmar que `SITIO`/`LISTA` quedaron bien
configurados antes de exportar nada.

### 3.5 Exportar la lista completa a CSV

```
python sp_conexion.py exportar nombre_archivo.csv
```

Genera un CSV con separador `;`, encoding `utf-8-sig`, una columna por cada columna visible de la
lista.

## 4. Si hace falta escribir en la lista (no solo leer)

El script ya trae `actualizar_campos()` para hacer `PATCH` por lotes contra items de SharePoint,
pero requiere el permiso de escritura:

```
python sp_conexion.py login escritura
python sp_conexion.py esperar
```

Usarlo solo si el pedido puntual requiere modificar datos en SharePoint, no para lectura/export.

## 5. Dependencias

El script necesita `msal`, `msal_extensions` y `requests` instalados en el entorno de Python que
se use para correrlo.
