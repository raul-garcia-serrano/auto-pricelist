objetivo final: crear una pplicación de escritorio en Windows para automatizar la extracción de una tarifa para clientes en base a un código de cliente y a las referencias compradas durante un periodo de tiempo determinado.

Pasos a grandes rasgos:
Con el código de cliente consultar en la transacción de SAP - **VL06**
- Opcion: **List Outbound Deliveries**
- Filtros:
  - Sales Organization: `ES01`
  - Time Data: **Plan Gds Mvmnt Date** (periodo)
  - Partner Data: **Sold-To Party** (cliente)
- View by ITEM
Extraer un excel.

Ordenar esta información en una tabla
Resumirla con un Pivot table
Ordenar por referencia más consumida a menos.

Con esta lista, abrir IQ para generar una oferta nueva desde Salesforce, 
Importar la lista de  materiales
Generar la oferta en PDF y Extraer la información en Excel
Como en el excel aparece información sensible como descuentos, precios mínimos etc, reducir la información en este excel de l aoferta simplemente a la referencia, descripción y prevcio de Venta (SP - Sales price).

Premisas: 
El usuario tendrá abierto en el PC donde se vaya a ejecutar la aplicación una sesión de SAP abierta con credenciales válidas (para que la aplicación creada pueda interactuar).
El usuario tendrá abierta la sesión en Salesforce en el navegador de internet con credenciales válidas para que la aplicación pueda interactuar y generar la oferta.
En la interfaz visual se pedirá el código de cliente, el intervalo de fechas a consultar y la carpeta donde se quiere almacenar los archivos generados.

Como este es un proceso muy complejo, que implica interacciones con apps de terceros etc, quiero que hagas un plan para lo siguiente:
Vas a ir generando tu mismo las especificaciones de la aplicacion conforme lo hagamos la primera vez manualmente.
Ahora vas a generar un plan para ir paso a paso y validando cada uno de ellos.

Por ejemplos, para ocnectarse a SAP no se como tendrá que hacerse, pues haremos pruebas y cuando lo consigas, apuntas CONSEGUIDO en esta parte del plan y escribes en el fichero de espeficiaciones finales todo lo que necesites para después hacer la pp final con toda esa ifnroamción. Se todo lo detallado que necesites en la redacción de especificaciones ya que será tu base para construir la futura app.

En lineas generales los pasos han de ser:
1) Generar interfaz visual con base en los documentos de la carpeta style-references de este directorio
2) conexión a SAP 
3) Extraación de datos de SAP en un Excel de consumos de referencias 
4) Analisis de ese excel en pivot table
5) Organizr referencias más consumidas. En la columna A debe estar el número de unidades y en la columna B la referencia de B&R
6) Abrir una oferta nueva en Salesforce (esto implicará interactuación con el navegador y la página de Salesforce)
7) Abrir la oferta en IQ
8) Interación con la aplicación IQ para generación de orfertas
9) Importar la lista de materiales  extraida en el punto 5)
10) En este punto preguntarle al usuairo si los precios son correctos o se quiere hacr alguna modificación antes de continuar
10) Generar excel con precios
11) Abrir el excel con precios de venta descargados.
12) Eliminar la información sensible
13) Darle formato según la carpeta style-references al documento excel final de la tarifa.
14) Incluir el logo de B&R tanto en la app como en el excel final generado.

Con estos pasos hazte un plan para ir explorando punto a punto y generando las especs para después poder hacer la app final.

Dale a la aplicación la estructura y apariencia más profesional que pueda y lo más autoreferencial posible, en el sentido de que la idea es que una vez terminada, mediante un archivo .exe otros compañeros se la puedan instalar, por lo que no hagas referencia sa rutas locales, cosas de este usuario etc. 


