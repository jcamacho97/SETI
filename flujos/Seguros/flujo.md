te explico de forma general el desarrollo que estoy realizando en fabric, actualmente se crean unos notebook de sarrollados con pypark, en el cuaderno nb_seguros.ipynb puedes validar el flujo que llevo actualmente, las tablas son cargadas a partir de unos csv del lakehouse almacenados en file en el esquema Archivos_Knime, luego de esto se cargan los datos de los csv con el codigodecarga.py, tenlo en cuenta por que mira el formato o el nombre de las columnas en el que lo convierte el codigo, luego de cargar las tablas en el esquema las leo en el notebook.

en la carpeta datos se encuentran los archivos csv cargados al lakehouse y son los datos verdaderos que contienen las tablas, el nombre del archivo csv corresponde a como esta la tabla en el lakehouse.


en el archivo esquema_tablas.md se encuentran los formatos de las columnas y el nombre de las colu8mnas en fabric de cada tabla.

en el archivo instrucciones se encuentran los nodos con sus respectivas reglas a crear en el notebook.

por ultimo en el archico seguros.svg esta el orden del flujo de los nodos.