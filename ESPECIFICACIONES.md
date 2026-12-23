# Auto-Pricelist – Especificaciones finales

Documento vivo. Contiene todo lo necesario para construir la aplicación final. Solo se añade
información **validada** (pasos marcados CONSEGUIDO en [PLAN.md](./PLAN.md)).

## 0. Objetivo
Aplicación de escritorio Windows que, dado un **código de cliente (Sold-To)**, un **intervalo de fechas**
y una **carpeta de salida**, genera una tarifa en Excel (Referencia, Descripción, Precio de venta) a partir
de las referencias compradas por el cliente en ese periodo (SAP VL06) y los precios de una oferta IQ/Salesforce.

### Premisas de ejecución
- El usuario tiene SAP GUI abierto con sesión válida (SAP GUI Scripting habilitado).
- El usuario tiene sesión válida de Salesforce en el navegador.
- Sin rutas locales ni datos de usuario codificados: todo configurable o relativo a la app
  (`%APPDATA%\Auto-Pricelist` para configuración/logs).

## 1. Interfaz y estilo
### Identidad visual (style-references)
| Color | HEX | Proporción | Uso |
|---|---|---|---|
| Blanco | `#FFFFFF` | ~70% | Fondo principal, tarjetas |
| Naranja B&R | `#FF8800` | ~20% | Acentos, botones primarios, barra de progreso, línea de cabecera |
| Negro | `#000000` | ~10% | Títulos, texto principal, cabecera de tablas |
| Gris claro (soporte) | `#F0F0F0` | — | Fondo de ventana / separadores |

- Tipografía: sans-serif limpia (Segoe UI en Windows), títulos en negrita negra, subtítulos en peso ligero.
- Estilo: minimalista, mucho espacio en blanco, acentos naranja finos (líneas, flechas, números).
- Logo: `assets/logo-bnr.svg` (B&R, naranja `#F80` + negro).

### Icono de la aplicación (VALIDADO)
- Elegido por el usuario entre 12 propuestas: «Hoja de tarifa con esquina doblada» — hoja blanca con esquina
  doblada sobre cuadrado redondeado gris oscuro `#212121`, marca B&R (letras + barra naranja, sin el lema) en la
  cabecera, filas grises con importes naranjas y sello «€» naranja.
- Ficheros: `assets/app-icon.svg` (fuente) y `assets/app-icon.ico` (16, 24, 32, 48, 64, 128, 256 px; también para
  el `.exe`). Se usa en `QApplication.setWindowIcon` y en la ventana principal.
- `SetCurrentProcessExplicitAppUserModelID("BR.AutoPricelist")` antes de crear la app: sin esto Windows agrupa la
  ventana bajo `pythonw.exe` y la barra de tareas muestra el icono de Python.
- La cabecera de la app sigue mostrando el logo B&R completo.

### Ventana principal (VALIDADA)
Implementación: `auto_pricelist/app.py`, estilos en `auto_pricelist/theme.py` (QSS), PySide6 estilo Fusion.
- **Cabecera** blanca 96 px, borde inferior naranja 3 px: logo SVG (64 px alto, `QSvgWidget`), separador
  vertical gris, título «Auto-Pricelist» (18 pt bold) + subtítulo «Generador de tarifas de cliente»
  (11 pt light gris), versión a la derecha.
- **Tarjeta izquierda «Datos de la tarifa»** (40%): acento naranja vertical junto al título.
  - Código de cliente (Sold-To): `QLineEdit`, validador `[A-Za-z0-9]{1,10}`.
  - Periodo (Plan Gds Mvmnt Date): dos `QDateEdit` con calendario, formato `dd.MM.yyyy`;
    por defecto hoy-1 año → hoy.
  - Carpeta de salida + «Examinar…»; por defecto carpeta Documentos del usuario (`QStandardPaths`).
  - Botón primario naranja «Generar tarifa →» y, a su izquierda en la misma fila, «Abrir carpeta de salida»
    (en modo depuración también el selector «Empezar en el paso»).
  - **Sin scroll** (v0.2.0): cliente y periodo en una sola fila (Desde/Hasta como tooltip); el formulario completo
    necesita ≈ 560 px y cabe en el portátil al 125 % (1536×816 lógicos → 577 px disponibles).
  - Último cliente y carpeta se recuerdan con `QSettings` (registro de Windows, sin rutas fijas).
- **Tarjeta derecha «Progreso»** (60%): lista de pasos con insignia circular numerada
  (pendiente = borde gris, en curso = naranja, completado = negro con ✓, error = rojo «!»,
  no implementado = borde naranja), barra de progreso naranja fina y registro (Consolas 9 pt) con hora.
- **Barra de estado** con el paso actual.
- Ejecución en `QThread` (`Worker`); confirmaciones al usuario desde el hilo mediante señal +
  `threading.Event` (usado en el paso «Confirmación de precios»: botones «Precios correctos, continuar» /
  «Cancelar proceso»).
- `--demo` simula todos los pasos (para revisar la UI sin SAP/Salesforce).
- Validaciones: cliente obligatorio, Desde ≤ Hasta, carpeta creable.

### Temas claro / oscuro (VALIDADO)
- Selector «Tema» (Claro / Oscuro) junto al de idioma; persistido en `QSettings("theme")`; cambio en caliente.
- `auto_pricelist/theme.py`: una `Palette` por tema (ventana, superficie, campos, texto, texto secundario, líneas,
  bordes, selección, filas alternas…). `theme.apply(app, nombre)` aplica **QPalette + hoja de estilos a toda la
  aplicación**, por lo que avisos (`QMessageBox`), diálogos de selección y calendarios usan el mismo tema, y fija
  `styleHints().setColorScheme` (barra de título nativa clara/oscura).
- Motivo: con el tema único, el aviso de revisión (sin ventana padre) heredaba el modo oscuro de Windows pero con
  texto negro forzado → ilegible. Regla: **nunca fijar colores de texto/fondo fuera de la paleta**.
- Contraste: texto principal #000 sobre #FFF (claro) y #F2F2F2 sobre #212121 (oscuro); texto secundario #5F5F5F /
  #B4B4B4 (≥ 4,5:1). Botones primarios naranja con texto blanco en ambos temas. Cabecera de tabla negra con texto blanco.
- Logo: en tema oscuro se recolorean en blanco las partes negras del SVG (el naranja se mantiene).
- Flechas de desplegables: SVG generado con el color del tema en `%TEMP%`.
- Los Excel generados **no** dependen del tema (colores corporativos fijos).

### Estructura de salida (VALIDADA)
```
<carpeta salida>\<Tarifa|Pricelist>_<cliente>_<AAAAMMDD>-<AAAAMMDD>\
    <Tarifa|Pricelist> <Nombre cliente> <nº cliente>.xlsx      ← único fichero en la raíz
    <Archivos auxiliares|Auxiliary files>\
        SAP_VL06_<cliente>.xlsx        (export SAP)
        <Resumen|Summary>_<cliente>.xlsx (pivot + datos SAP)
        IQ_import_<cliente>.txt        (texto pegado en IQ)
        IQ_<cliente>.xlsx              (export de precios IQ, contiene datos sensibles)
```
Nombre del cliente = «Name of sold-to party» del export SAP; caracteres no válidos en Windows se sustituyen.

### Idioma (ES / EN) – `auto_pricelist/i18n.py`
- Selector «Idioma / Language» en la cabecera (QComboBox), persistido en `QSettings("language")`.
  **Por defecto inglés** (`i18n.DEFAULT_LANG`): primera ejecución de cada usuario, incluida la guía interactiva.
- Cambia en caliente todos los textos de la UI y determina el idioma de **todo lo generado**: registro, nombres de
  fichero/carpeta, hoja, cabeceras, títulos y notas del Excel. Bloqueado durante una ejecución.
- Todas las cadenas en un único diccionario `{clave: {"es":…, "en":…}}` con `tr(lang, clave, **kw)`.

### Tipo de tarifa – `config.MODE_UNIT` / `config.MODE_CONSUMPTION`
- Dos tarjetas seleccionables (radio) en el formulario, persistidas en `QSettings("mode")`.
- **Unitaria**: importación IQ con cantidad **1** por referencia (lista ordenada alfabéticamente);
  tarifa con Referencia | Descripción | Precio unitario, orden alfabético, A4 vertical.
- **De consumo**: importación IQ con las unidades consumidas; tarifa con Referencia | Descripción | Unidades |
  Precio unitario | **Precio total** (= unidades × precio unitario), orden por precio total descendente
  (mayor facturación primero), fila **TOTAL** naranja con `=SUMA()` de la columna, periodo en la cabecera,
  nota «Unidades compradas en el periodo…», A4 horizontal.
  Validado: el total coincide con el «Calculated total sales price» de IQ.

### Pestaña «Datos obtenidos / Results»
- `QTabWidget` principal con pestañas «Proceso» y «Datos obtenidos» (subrayado naranja en la activa).
- Estado vacío con mensaje hasta la primera tarifa; al terminar se abre automáticamente esta pestaña.
- KPIs: nº referencias; en modo consumo además unidades compradas y facturación total.
- Buscador (filtro en todas las columnas), tabla con el contenido exacto de la tarifa (cabecera negra, filas alternas,
  orden original de la tarifa, ordenable por columna), botones «Abrir carpeta de salida» y «Abrir Excel», ruta del fichero.

### Selector «Plazos de entrega» (v0.2.0)
- Tarjetas «Incluir plazos de entrega» (por defecto) / «Sin plazos de entrega», persistido en
  `QSettings("lead_times")` → `JobParams.lead_times`. Con «Sin plazos» el paso ZMM03 se omite (no se abre la
  transacción) y la tarifa no lleva las columnas ni la nota de plazos.

### Guía interactiva (tour) – `auto_pricelist/tour.py` (v0.2.0)
- Superposición sobre la ventana que oscurece todo salvo el control explicado (recuadro naranja) y muestra una
  burbuja junto a él: «Paso i de n», puntos de progreso, título, texto, «Saltar guía» / «Anterior» /
  «Siguiente» («Empezar» en el primero, «Entendido» en el último). Teclado: ← → Intro Esc.
- 12 pasos: bienvenida (qué hace la app y requisitos), cliente, periodo, tipo de tarifa, precios de IQ, plazos de
  entrega, carpeta de salida, botón Generar (no tocar ratón/teclado en IQ), progreso, registro y recuperación de
  errores, pestaña de resultados, idioma/tema/ayuda. Cambia de pestaña y desplaza el formulario automáticamente.
- Textos en `i18n.py` (`tour_*`); si se cambia el idioma con la guía abierta se traduce al momento. Colores del
  tema activo (claro/oscuro).
- Se abre sola la primera vez (`QSettings("tour_seen")`) y siempre con el botón «? Ayuda» de la cabecera o `--tour`.

### Diálogos durante el proceso
- Confirmación (paso 6): «Precios correctos, continuar» / «Cancelar proceso».
- Selección (`choose`): `QInputDialog` con desplegable para cuenta SF / Price Agreement / OEM cuando no hay una única
  coincidencia. La ventana de la app se trae al frente antes de cada diálogo.

### Estructura de salida (versión inicial, sustituida)
`<carpeta salida>\Tarifa_<cliente>_<AAAAMMDD desde>-<AAAAMMDD hasta>\` con todos los ficheros del trabajo.

## 2. Conexión a SAP (VALIDADA)
- SAP GUI Scripting por COM con `pywin32`: `win32com.client.GetObject("SAPGUI").GetScriptingEngine`.
- Se recorre `engine.Children` (conexiones) → `.Children` (sesiones) y se usa la primera con `Busy == False`.
- Llamar `pythoncom.CoInitialize()` en el hilo trabajador antes de usar COM; todo el uso de la sesión
  ocurre en ese mismo hilo.
- Errores a mostrar: SAP no abierto / scripting deshabilitado; ninguna sesión libre.
- **Avisos de scripting** («A script is trying to attach to SAP GUI», requiere pulsar OK): la app los
  desactiva **automáticamente** antes de conectar (decisión del usuario 2026-12-14), escribiendo DWORD `0`
  en `HKCU\Software\SAP\SAPGUI Front\SAP Frontend Server\Security`:
  `WarnOnAttach` y `WarnOnConnection` (equivale a desmarcar en SAP GUI Options › Accessibility & Scripting ›
  Scripting las casillas «Notify when a script attaches to SAP GUI» / «…opens a connection»).
  No está bloqueado por política en HKLM en el entorno validado. Si el valor cambia se registra en el log
  y se indica que puede requerir reiniciar SAP GUI. Implementación: `sap.py::disable_script_warnings`.
  (No aplicado aún en el PC de desarrollo: pendiente de verificar el efecto en la primera ejecución real.)
- Entorno validado: sistema productivo de B&R (sistema y mandante según la sesión del usuario), idioma de logon **EN**
  (los textos de ventana que se comprueban están en inglés).
- Implementación: `auto_pricelist/sap.py::connect`.

## 3. Extracción VL06 (VALIDADA)
Secuencia (IDs de SAP GUI Scripting):
1. Abrir VL06 escribiendo `/nVL06` en el campo de comando (`wnd[0]/tbar[0]/okcd`) + Enter, tras cerrar con F12
   cualquier ventana emergente; verificar que existe `wnd[0]/usr/btnBUTTON6` (hasta 3 intentos). Con
   `StartTransaction` hubo un fallo ocasional («control could not be found») → `sap.py::_open_transaction`.
   Pantalla: Delivery Monitor (programa `WS_DELIVERY_MONITOR`).
2. `wnd[0]/usr/btnBUTTON6` («List Outbound Deliveries») → programa `WS_MONITOR_OUTB_DEL_FREE`, dynpro 1000.
3. Filtros:
   | Campo | ID | Valor |
   |---|---|---|
   | Sales Organization | `wnd[0]/usr/ctxtIT_VKORG-LOW` | `ES01` |
   | Pland Gds Mvmnt Date desde | `wnd[0]/usr/ctxtIT_WADAT-LOW` | `dd.mm.aaaa` (viene prellenado: sobrescribir) |
   | Pland Gds Mvmnt Date hasta | `wnd[0]/usr/ctxtIT_WADAT-HIGH` | `dd.mm.aaaa` (viene prellenado: sobrescribir) |
   | Sold-To Party | `wnd[0]/usr/ctxtIT_KUNAG-LOW` | código cliente |
   Ningún otro campo viene prellenado. Formato de fecha del usuario: `dd.mm.aaaa`.
4. Ejecutar: `wnd[0].sendVKey(8)` (F8). Resultado: título «List of Outbound Deliveries»
   (listado ALV clásico, programa `SAPMSSY0` dynpro 120). Si el título no coincide → sin resultados,
   mostrar texto de `wnd[0]/sbar`.
5. Vista por ítem: `wnd[0]/tbar[1]/btn[18]` («Item View», Shift+F6).
6. Exportar a Excel: `wnd[0]/tbar[1]/btn[43]` («Spreadsheet…», Ctrl+Shift+F7) → popup «Select Spreadsheet»:
   `wnd[1]/usr/radRB_OTHERS` + `wnd[1]/usr/cmbG_LISTBOX.key = "31"` (Excel - Office Open XML Format (XLSX))
   → `wnd[1]/tbar[0]/btn[0]`. (Si el usuario marcó «Always Use Selected Format» el popup no aparece:
   comprobar existencia con `findById(id, False)`.)
7. Diálogo de fichero: `wnd[1]/usr/ctxtDY_PATH` (directorio), `wnd[1]/usr/ctxtDY_FILENAME` (nombre),
   pulsar `wnd[1]/tbar[0]/btn[11]` («Replace», vale también si no existe). Barra de estado: «Download NN KB <ruta>».
8. SAP **abre automáticamente** el fichero en Excel → la app cierra ese libro vía COM
   (`GetActiveObject("Excel.Application")`, `wb.Close(False)`; `Quit()` si no quedan libros).
9. Volver a `SESSION_MANAGER`.
- NO usar «Local file…» (`btn[45]`): exporta texto, no Excel.
- Implementación: `auto_pricelist/sap.py::extract_deliveries`. Fichero: `SAP_VL06_<cliente>.xlsx`.

### Columnas del Excel exportado (26)
Delivery, Reference Document, Purchasing Document, Purchase Order Number, Item, **Material**,
Customer material, **Actual delivery qty**, Delivery quantity, Sales Unit, **Item category**,
Goods Issue Date, Act. Gds Mvmnt Date, Storage Location, Ship-To Party, Name of the ship-to party,
Sold-To Party, Name of sold-to party, Created By, Shipping Point/Receiving Pt, Sales Organization,
Overall WM status, Sales Group, Total Weight, Delivery Type, Delivery Priority.
- Tipos ya numéricos/fecha (no requiere parseo de formatos locales).
- En el Excel el material aparece completo (p.ej. `8GP60-190--010S1L7`), a diferencia de la vista en pantalla.

## 4–5. Análisis y lista de materiales (VALIDADO)
- Cantidad: **`Actual delivery qty`** (unidades base/piezas). Motivo: `Delivery quantity` va en unidad de
  venta (p.ej. X20TB12 en `P10` = packs de 10 → 4 vs 40 piezas).
- Categorías de posición: TAN (estándar), ZM1H (cabecera producto configurado), ZM1U (componentes de
  configurado), ZSWR (software), ZLI1 (licencias).
- **Subartículos excluidos (v0.2.0):** las líneas **ZM1U** son componentes internos de un equipo configurado
  (posición superior = la ZM1H, precio 0): el cliente compra la cabecera, no los componentes. Se descartan
  **línea a línea** antes del pivot (`config.SUBITEM_CATEGORIES`). Si la misma referencia se vendió además suelta
  como repuesto (otra categoría, p. ej. TAN), se mantiene en la tarifa contando **solo las unidades vendidas
  sueltas**. El registro indica cuántas líneas/referencias se descartan. La hoja «Datos» conserva todas las líneas.
  Validado con <cliente> (último año): 86 líneas ZM1U, 142 → 106 referencias, 36 solo subartículo, 1 mantenida
  (TAN 1 + ZM1U 5 → 1 unidad). **Pendiente:** segundo criterio de verificación (p. ej. posición superior / precio
  en el pedido) que está buscando el usuario.
- Pivot: `groupby(Material).sum(Actual delivery qty)`, orden desc. por unidades (empate: referencia asc.).
- Salidas:
  - `Consumos_<cliente>.xlsx`: hoja «Resumen» (Unidades, Referencia B&R) + hoja «Datos» (export SAP),
    cabeceras naranjas con texto blanco, filtros, panel inmovilizado, fechas `DD.MM.YYYY`.
  - `Lista_materiales_<cliente>.xlsx`: Col A «Unidades», Col B «Referencia B&R» (formato exacto para IQ
    por confirmar en paso 9: cabecera sí/no, separador, etc.).
- Validación: cliente <cliente>, 14.12.2025–14.12.2026 → 274 líneas, 141 referencias, 463 unidades.
- Implementación: `auto_pricelist/analysis.py`.

## 5b. Plazos de entrega ZMM03 (VALIDADO 22.12, v0.2.0)
- Transacción **ZMM03** («General Material Master evaluation»), abierta con `/nZMM03`.
- Consulta masiva: Material › botón selección múltiple (`btn%_SO_MATNR_%_APP_%-VALU_PUSH`) › *Delete Entire
  Selection* (`btn[16]`) › *Upload from Clipboard* (`btn[24]`, referencias separadas por CRLF) › *Copy* (`btn[8]`)
  › Execute (F8). Se desmarca «Do not evaluate lead time» (`chkPNOLEADT`). El resto de filtros (Sales Org A003,
  Plant AT01, Storage location 1050…) se dejan con los valores por defecto de SAP.
- Resultado: grid ALV `wnd[0]/usr/cntlGRID1/shellcont/shell`; columnas `MATNR` (Material) y **`LEADT`
  («LeadTime», días laborables)**. Se lee directamente del grid (desplazando `FirstVisibleRow` porque el ALV solo
  carga las filas visibles); si una referencia sale varias veces se toma la primera.
- Validación: cliente <cliente>, 22.08–22.12.2026 → 76 referencias, 76 con plazo, **10,6 s**.
- Salidas: `Archivos auxiliares/SAP_ZMM03_<cliente>.xlsx` (Referencia · días laborables · semanas). Se reutiliza
  al reanudar en modo depuración.
- Tarifa final: columnas «Plazo de entrega (días laborables)» (valor tal cual) y «Plazo de entrega (semanas)»
  (= días / 5, 1 decimal) al final, en ambos tipos de tarifa; vacías si ZMM03 no devuelve la referencia.
  Nota al pie: plazos estándar orientativos, sujetos a confirmación.
- Recuperación: si falla, «Hecho, continuar» sigue sin plazos (o con el Excel que el usuario deje en la ruta
  indicada: referencia en col. A, días en col. B).
- Implementación: `sap.lead_times()`, paso `sap_leadtime` en `pipeline.py`.

## 6. Salesforce – crear oferta (VALIDADO)
### Control del navegador
- Edge vía CDP: la app lanza (o reutiliza si ya responde) `msedge.exe --remote-debugging-port=9229
  --user-data-dir=%LOCALAPPDATA%\Auto-Pricelist\EdgeProfile --no-first-run --no-default-browser-check <url>`
  y Playwright conecta con `chromium.connect_over_cdp("http://127.0.0.1:9229")`.
  Ruta de Edge desde el registro (`App Paths\msedge.exe`). Implementación: `auto_pricelist/browser.py`.
- No es posible engancharse al Edge normal del usuario (no tiene puerto de depuración y Edge lo bloquea en
  el perfil por defecto). El perfil propio inicia sesión con **SSO automáticamente** (validado), sin login manual.
- URL base: `https://br-automation.lightning.force.com/` (configurable).
- Sesión caducada: Salesforce muestra `…my.salesforce.com` «Login» con el botón **«Log in with B&R Single Sign-on
  (SSO)»** → la app lo pulsa y espera a Lightning (máx. 4 min, aviso en el registro por si el SSO pide algo).

### Localizar la cuenta
1. Botón de búsqueda global: `get_by_role("button", name="Search")` → `get_by_role("searchbox")`, escribir el
   nº de cliente y pulsar **Enter** (la búsqueda instantánea no da resultados; hay que ir a la página de resultados).
2. En la tabla «Accounts», la fila que contiene el nº de cliente (`BR_SearchInfo` = «… - <cliente> - CU - …»);
   pulsar el primer enlace → `/lightning/r/Account/<Id>/view`. El nombre de cuenta muestra «Nombre (<cliente>)»
   en el popup, y la ficha muestra «SAP Customer Number».
   (Si hay 0 o >1 cuentas → preguntar al usuario.)

### Popup «Create Direct Quote»
- Botón: `get_by_role("button", name="Create Direct Quote")` (quick action `Account.Create_New_Offer`).
- Campos (`<select>` nativos con `name` estable):
  | Campo | Selector | Regla |
  |---|---|---|
  | Sales Org | `select[name=Sales_Org]` | Viene «ES01 - Spain» |
  | Sales Engineer on Quote | lookup | Viene prellenado con el usuario |
  | Price Agreement | `select[name=Price_Agreement]` | Opción que contiene `(<cliente>)` y «ES»; si 0 o varias → preguntar al usuario con las opciones |
  | OEM Partner Business | `select[name=OEM_Partner_Business]` | Opción que contiene `(<cliente>)`; si 0 o varias → preguntar |
  | Quote Language | — | Viene «Spanish» |
  | Currency | `select[name=Currency]` | Viene «EUR» |
  | Quote Type | `select[name=Quote_Type]` | Siempre **«Price Information»** (opciones: Service, Spare Parts, Price Information, Partner) |
  Formato de opción observado: «<Nombre cliente> (<cliente>) - ES01 - Spain».
- `get_by_role("button", name="Create Quote")` → tras ~5–10 s el popup muestra «Please continue the process in
  IQ… (VPN)» y el botón **Open IQ** (`get_by_role("button", name="Open IQ")`, botón JS sin href).

## 7. Abrir IQ (VALIDADO)
- «Open IQ» abre una pestaña `about:blank` y Edge muestra el aviso de navegador
  «This site is trying to open camosCRMstart.exe» con botones **Open / Cancel** (forma parte de la interfaz de
  Edge, no del DOM: Playwright no lo ve).
- Se pulsa con **pywinauto (UIA)**: ventana `Chrome_WidgetWin_1` del proceso Edge de la app, botón
  `control_type="Button"`, texto «Open» (o «Abrir» si Edge está en español) → **`click_input()`** (clic real).
  `invoke()` NO funciona en este diálogo (validado).
- Protocolo registrado: `camosCRMstart:` → `C:\Program Files\camos\camosCRMstart\camosCRMstart.exe "%1"`, que lanza:
  `C:\Program Files (x86)\camos\camosWinClient.exe -knb=BR_cQ_Master -ver=r -host=iq.br-automation.com
  -openConfiguration -CRMSystem=SalesForce -SAPsilent=1 -SAPActive=1 -SAPSystem=PROD -TitleText="Productive System"
  -crmaction=NEW -QuoteID=<Id oferta SF 0Q0…> -SfRunningUserId=<Id usuario SF>`
  (alternativa futura: lanzar directamente con el QuoteID y saltarse el aviso).
- Ventana IQ: título «Offer   -  Productive System», clase MFC `Afx:…`, ~20–30 s en cargar. Pestañas: Basic info,
  Configuration, Calculation, Page View. Viene relleno: SAP ID, Price agreement, OEM partner business,
  Price base «Z1 - Reference price list», moneda EUR, Offer type «Price information».
- Requiere VPN/red B&R.

## 8–9. IQ / importación (VALIDADO)
Automatización con **pywinauto** + mensajes Win32 (`auto_pricelist/iq.py`). IQ es MFC, de **32 bits**.

### Reglas obligatorias (aprendidas, no saltarse)
- **Nunca** usar funciones de pywinauto que pasen estructuras por memoria remota sobre IQ (`TabControlWrapper.texts()`,
  `get_tab_rect()`, listas/árboles comunes…): Python es de 64 bits e IQ de 32 → **IQ se cierra (ACCESS_VIOLATION
  en COMCTL32)**. Solo mensajes sin punteros (`TCM_SETCURFOCUS`, `TCM_GETCURSEL`, `BM_CLICK`, `WM_SETTEXT`,
  `WM_GETTEXT`, `MN_*`, clics por mensaje…).
- `descendants(control_id=…)` de pywinauto **ignora** el `control_id` → filtrar a mano (`_find`).
- Los IDs de comando de los menús de IQ **cambian cada vez que se construye el menú** y los textos son owner-drawn
  (no legibles). Las opciones se eligen por **posición tras comprobar la estructura del menú**
  (nº de elementos + posiciones de separadores):
  | Menú | Cómo se abre | Estructura | Índice |
  |---|---|---|---|
  | Nodo B&R-Product | clic derecho por mensaje en el árbol (fila 3) | 17 elementos, separadores 1,5,8,10,15 | 7 = Import material list |
  | Tabla Calculation | clic derecho por mensaje en una celda | 2 elementos | 1 = Export to Excel |
  | File (barra propia) | clic izquierdo por mensaje en «File» de la barra (`AfxWnd140u` id 8) | 6 elementos, separadores 1,4 | 2 = Save and Close |
  Selección: `MN_SELECTITEM` + `MN_BUTTONDOWN` + `MN_BUTTONUP` sobre la ventana `#32768`.
  Clic «por mensaje» = `PostMessage(WM_RBUTTONDOWN/UP, lParam=(y<<16)|x)` en coordenadas cliente escaladas por DPI;
  no mueve el ratón y funciona con IQ en segundo plano. Si la estructura no coincide se prueban puntos vecinos.
- `GetWindowText` no devuelve el contenido de un `Edit` de otro proceso → usar `WM_GETTEXT` (`_edit_text`).
- **Excepción validada (entrada real):** IQ solo registra lo que se introduce con teclado/ratón reales en
  (a) el campo «Quote» y (b) el diálogo «Import material list». Con mensajes (`WM_SETTEXT`, `SCI_PASTE`, `BM_CLICK`,
  `SetFocus`…) el texto se ve pero IQ lo ignora. En esos dos puntos: traer IQ al frente (verificar
  `GetForegroundWindow`), `click_input()` sobre el control encontrado en tiempo de ejecución, `type_keys` y clic real.

### Secuencia
1. Ventana: proceso `camosWinClient.exe`, título contiene «Offer». Esperar a que responda (`SendMessageTimeout WM_NULL`).
2. **Basic info › Quote** = `Edit` en la fila del `Static` «Quote:» → «PriceList <nombre cliente> <dd.mm.aaaa>»
   escrito con teclado real (clic en el campo, Ctrl+A, Supr, texto con caracteres especiales escapados, Tab) y
   verificado con `WM_GETTEXT`. Nombre del cliente = 2.º `Edit` a la derecha de «Price agreement:». VALIDADO.
3. **Pestañas**: `SysTabControl32` id 14; `SendMessage(TCM_SETCURFOCUS, índice)` (0 Basic info, 1 Configuration,
   2 Calculation, 3 Page View); se verifica por contenido (árbol id 363 / tabla id 42 / «Quote:» visibles).
   Respaldo: clic real en la cabecera. VALIDADO.
4. **Configuration**: `Static` «Industry solution» y luego «General configuration» del catálogo: `STN_CLICKED` al padre,
   o clic por mensaje, o clic real; verificación: aparece «General configuration» / «Choose configuration title:». VALIDADO.
   IQ deja la celda Qty del nuevo nodo en edición → enviar Escape al árbol antes del menú.
5. **Import material list** por menú del nodo (tabla anterior). VALIDADO: el diálogo se abre.
6. Diálogo «Import material list»: `Edit` «Separator» (vacío = tabulador), `Scintilla` (id 4711), OK / Cancel.
   Texto `cantidad<TAB>referencia\r\n…` sin cabecera ni líneas vacías, en el portapapeles.
   Se vacía el editor (`SCI_CLEARALL`), se trae el diálogo al frente, **clic real en el editor + Ctrl+V real + clic
   real en OK**. Se verifica la longitud pegada (Scintilla guarda saltos LF). VALIDADO (184 líneas).
   Si aún así aparece «Please fill in all fields!» se acepta y se reintenta una vez.
7. Durante la importación (~40 s para 184 líneas) IQ muestra avisos con botones **«OK (all)»**, OK, Cancel:
   - «The material is not permitted to be sold seperately.» (artículos que no se venden por separado)
   - «Attention! The material … doesn't exist or is not released. Should it be imported anyway?»
   → siempre «OK (all)» (`BM_CLICK`) y se anota el texto en el registro (el ingeniero de ventas revisa después).
   Mensajes `#32770` breves que se cierran solos se ignoran; los que solo tienen «OK» y siguen abiertos > 8 s se aceptan.
8. Resultado: nodos 1.1.x bajo B&R-Product.

## 10. Precios en IQ: exportar directamente o revisar (VALIDADO)
- Opción en la interfaz «Precios de IQ» (tarjetas, persistida en `QSettings("review_prices")`):
  - **Exportar con precios actuales** (por defecto): tras el cálculo se exporta sin pausa.
  - **Revisar antes de exportar**: la app deja IQ en primer plano en la pestaña Calculation y muestra un aviso
    *siempre visible* sin traer la ventana de la app al frente: «Revise los precios actuales en IQ (pestaña
    Calculation)… pulse «Continuar» para exportar a Excel y generar la tarifa» con botones **Continuar** /
    **Cancelar proceso**. El usuario puede modificar precios en IQ antes de pulsar Continuar.
- Paso 6 de la interfaz: «Precios en IQ (cálculo / revisión)». IQ tarda ~30–90 s en calcular.

## Pantallas y escalado (VALIDADO en 2 monitores: portátil 125 % principal + externo 100 % a la izquierda)
- IQ (`camosWinClient.exe`) **no es consciente del escalado** (awareness 0, `GetDpiForWindow` = 96): Windows lo
  escala como imagen. Sus coordenadas internas son siempre las de 100 %.
- La app (Qt) es *Per-Monitor v2*; `iq.py` fija también ese modo en su hilo (`SetThreadDpiAwarenessContext(-4)`)
  para que scripts de prueba y app se comporten igual.
- Clics *por mensaje* (árbol, tabla, barra de menús): coordenadas cliente de IQ, independientes del monitor y de su
  escala. Constantes a 100 % (cabecera 20 px, fila 20 px, x=120; «File» en (20,14)) × `GetDpiForWindow` (=1 con IQ).
  Si un punto no abre el menú esperado (firma de elementos/separadores) se prueban puntos vecinos y, si no, error:
  **nunca se ejecuta una opción equivocada**.
- Entrada real (campo Quote, diálogo de importación, aviso de Edge): posición del elemento leída en cada ejecución
  (`GetWindowRect`, píxeles físicos en cualquier monitor, también con coordenadas negativas) tras traer la ventana
  al frente y comprobarlo.
- Interfaz: la ventana se ajusta a la pantalla disponible (`availableGeometry`); el formulario cabe sin scroll en el
  portátil al 125 % (≈ 1536×816 px lógicos). El desplazamiento vertical solo aparece como último recurso si el
  usuario reduce la ventana por debajo de ese alto. Tamaño mínimo 1060×640.
- Pendiente de probar por el usuario: solo portátil, 3 pantallas, IQ abierto en el monitor al 100 %.

## 11. Exportar precios de IQ (VALIDADO)
- Pestaña Calculation (se abre si no lo está) › tabla `AfxWnd140u` id 42 → menú de la tabla → «Export to Excel».
- IQ crea `%TEMP%\Prices_<GUID>.xlsx` y lo abre en Excel → la app lo **copia** a «Archivos auxiliares» como
  `IQ_<cliente>.xlsx` y cierra ese libro vía COM (sin tocar otros libros del usuario).
- PDF de la oferta: no necesario (decisión del usuario).

### Formato de la exportación de IQ (hoja «Table»)
- Filas de metadatos (col A clave, col B valor): Quotation number, Quote, Company, SAP ID, Price base, Currency, Date, Author.
- Fila de cabeceras (la que contiene «Material-No.»): `[Pos] | Qty. | PU | Material-No. | Short text | RP Z1 [€] |
  DISCcalc [%] | SP [€] | SPtot [€] | NPcu [€] | Use NPvirt | NPvirt [€] | SPmin [€] | NPnew [€] | DISCcu [%] |
  DISCvirt [%] | DISCmax [%] | DISCnew [%] | SPtarget [€]` (cabeceras con salto de línea: usar la parte antes de `\n`).
- Filas de datos: Pos `1.1.x`; fila `1.1` (nodo) sin Material-No. → descartar.
- Pie: Project discount, Calculated total sales price, Total discount, Offer Amount for CRM.

## 12–15. Tarifa final (VALIDADO, pendiente aprobación del usuario)
- Se conservan solo **Material-No. → Referencia**, **Short text → Descripción**, **SP → Precio unitario (€)**.
  Todo lo demás (RP, DISC*, NP*, SPmin, SPtot, SPtarget, totales, autor) se elimina = información sensible.
- Fichero `Tarifa_<cliente>.xlsx`, hoja «Tarifa», generado con openpyxl (`auto_pricelist/pricelist.py`):
  - Sin cuadrícula. Columnas A (margen 2), B Referencia (26, negrita), C Descripción (60), D Precio (20, `#,##0.00 "€"`).
  - Cabecera: logo B&R en B2 (SVG renderizado a PNG con `QSvgRenderer`), «Tarifa de precios» (Segoe UI 18 negrita),
    razón social (12 gris), a la derecha Cliente / Fecha / Moneda; fila 6 = barra naranja `#FF8800`.
  - Tabla: cabecera fila 8 negra con texto blanco; filas alternas `#F7F7F7`, separador inferior `#E3E3E3`.
  - Nota al pie: «Precios unitarios netos en EUR, IVA no incluido…». Inmovilizar paneles, autofiltro, repetir
    cabecera al imprimir, ajuste a 1 página de ancho, pie «Página X de N» + «B&R Industrial Automation».
  - Modo «precios unitarios»: orden alfabético por referencia (implementado por defecto).
- Validación: 141 referencias, 3 páginas A4 en vertical.
- Si el fichero de salida está abierto en Excel (PermissionError), la app debe avisar: «Cierre <fichero> y reintente»
  (o guardar con sufijo `_v2`). Generar el logo PNG temporal en `%TEMP%`, no en la carpeta de salida.
- Referencias con SP = 0,00 € (componentes de configurados, p.ej. 5ACCBC02.0000-000) se **excluyen** de la tarifa
  (decisión del usuario 2026-12-14; `exclude_zero_prices=True`).
- PDF de la oferta IQ: **no necesario** (decisión del usuario).
- Al terminar: **guardar la oferta en IQ y cerrar IQ** (VALIDADO) con el menú File › Save and Close (ver tabla de
  menús). IQ guarda, sincroniza con Salesforce y el proceso termina. Si IQ muestra «Please fill following fields:»
  (campo obligatorio vacío, p.ej. «Quote»), la app la cierra, reescribe el nombre y reintenta una vez.
  La página de la oferta en SF tiene botón «Edit IQ Quote» (reabrir IQ en el futuro).

## Estrategia de robustez (sin coordenadas fijas)
Preocupación del usuario: distribución de pantalla distinta / ventana minimizada. Reglas para la app final:
- **SAP**: solo IDs de SAP GUI Scripting (`findById`), nunca posiciones. Funciona aunque SAP esté minimizado.
- **Salesforce**: solo selectores DOM por rol/nombre/atributo (`name=Price_Agreement`, `get_by_role(...)`).
  Tras cada selección esperar ~0,8 s (el formulario recarga campos); «Create Quote» se reintenta (hasta 3 veces)
  verificando los valores hasta que aparece «Open IQ». Tras «Open IQ» se cierra la pestaña `about:blank`.
- **Aviso de Edge** «Open camosCRMstart»: botón localizado por nombre en el árbol UIA (`click_input` sobre el elemento
  encontrado; su posición se calcula en cada ejecución). Requiere ventana restaurada.
- **IQ**: ver «Reglas obligatorias» en la sección 8–9. Todo por mensajes Win32 verificando el efecto; clic real solo
  como último recurso y sobre el elemento encontrado en tiempo de ejecución.
- La app avisa al usuario de no usar ratón/teclado durante los pasos de IQ.

## Recuperación de errores: Reintentar / Hecho, continuar (VALIDADO con pasos simulados)
- Un fallo ya **no termina** la ejecución: aparece un aviso siempre visible (sin tapar SAP/Salesforce/IQ con la
  ventana de la app) con el paso, el error y tres botones: **Reintentar**, **Hecho, continuar** (solo si la acción se
  puede hacer a mano) y **Cancelar proceso**. Se mantiene el contexto en memoria (oferta, IQ abierto, datos SAP…).
- Cada paso se divide en **acciones** (`JobContext.sub(clave, acción)`) que se recuerdan como hechas: al reintentar
  o continuar no se repite lo ya hecho (p.ej. no se crea otro B&R-Product ni otra oferta).
- Acciones y qué ocurre al pulsar «Hecho, continuar» (`pipeline.MANUAL`):
  | Acción | Instrucción mostrada | Al continuar |
  |---|---|---|
  | sap_extract | Exportar VL06 a mano y guardarlo con la ruta indicada | comprueba que existe el fichero |
  | sf_quote | Crear la Direct Quote y pulsar Open IQ | marca también «abrir IQ» |
  | sf_open_iq | Pulsar Open IQ y aceptar el aviso de Edge | — |
  | iq_attach | Esperar/abrir la oferta en IQ | se engancha a la ventana IQ abierta |
  | iq_name | Escribir en «Quote» el nombre exacto (mostrado) + Tab | — |
  | iq_config | Industry solution › General configuration | — |
  | iq_import_list | La lista se copia al portapapeles; clic derecho B&R-Product › Import material list › Ctrl+V › OK › «OK (all)» | — |
  | iq_calc | Abrir pestaña Calculation | — |
  | iq_export_file | Calculation › Export to Excel | recoge el `%TEMP%\Prices_*.xlsx` más reciente posterior al inicio del paso |
  | iq_save | File › Save and Close | — |
  Sin opción manual (solo Reintentar/Cancelar): conexión SAP, análisis, tarifa final (p.ej. Excel abierto).
- Si IQ se reinicia o se abre a mano, las acciones de IQ se vuelven a enganchar a la ventana de oferta abierta.
- Todo queda en el registro («Reintentando…», «Acción completada manualmente…»).

## Herramientas de prueba- `Auto-Pricelist.bat`: doble clic; crea `.venv` e instala `requirements.txt` la primera vez; lanza sin consola.
- `Auto-Pricelist (depuracion).bat`: consola visible + `--dev`: selector «Empezar en el paso». Al reanudar se reutilizan
  los ficheros de «Archivos auxiliares» de la carpeta del trabajo (mismo cliente/periodo/carpeta de salida) y, en los
  pasos de IQ, la app se engancha a la oferta IQ ya abierta (`IQ.attach_existing`).
  (No reanudar en «Importación en IQ» si la oferta ya tiene un B&R-Product: crearía otro.)
- Registro de cada ejecución: `%LOCALAPPDATA%\B&R Industrial Automation\Auto-Pricelist\logs\<fecha>_<cliente>.log`.
- Si un fichero auxiliar informativo está abierto en Excel, se avisa y se continúa.

## Opciones futuras de la interfaz (pedidas por el usuario)
- ~~Tipo de tarifa unitaria / consumo~~ → IMPLEMENTADO (ver sección 1).
- Excluir categorías de posición SAP (ZSWR, ZLI1, ZM1H/ZM1U…).

## Módulos de la aplicación
| Módulo | Responsabilidad |
|---|---|
| `app.py` | Interfaz (PySide6), `Worker` (QThread) y diálogos |
| `pipeline.py` | Pasos del trabajo, carpetas, modo demo |
| `sap.py` | SAP GUI Scripting (conexión, avisos, VL06) |
| `analysis.py` | Pivot de consumos, texto de importación IQ |
| `browser.py` / `salesforce.py` | Edge CDP + Playwright, oferta y «Open IQ» |
| `iq.py` | Automatización CAMOS/IQ (pywinauto + WM_COMMAND) |
| `pricelist.py` | Lectura export IQ y Excel final (openpyxl) |
| `excelutil.py` | Cerrar libros que abren SAP/IQ en Excel |
| `i18n.py`, `config.py`, `theme.py`, `resources.py` | Textos, constantes, estilos, recursos |
Dependencias: `requirements.txt` (PySide6, openpyxl, pandas, pywin32, playwright, pywinauto, psutil).

## 16. Empaquetado y distribución (VALIDADO)
- **PyInstaller** (modo carpeta, sin consola): `packaging/auto_pricelist.spec` + `packaging/entry.py`.
  Incluye `auto_pricelist/assets` y el driver de Playwright (`playwright/driver`, Node.js propio, ~109 MB); no se
  descargan navegadores (se usa el Edge del usuario). Icono `app-icon.ico` y recurso de versión (empresa, producto,
  versión) en el `.exe`.
- **Inno Setup 7** (`packaging/installer.iss`): instalación por usuario (`PrivilegesRequired=lowest`) en
  `{localappdata}\Programs\Auto-Pricelist`; accesos en Inicio (normal y «depuración» con `--dev`), escritorio
  opcional, español/inglés; los accesos llevan `AppUserModelID=BR.AutoPricelist` (icono correcto en la barra).
  Al actualizar se borra `{app}\_internal` y se cierran instancias abiertas.
- `packaging/build.ps1`: entorno de compilación en `%LOCALAPPDATA%\Auto-Pricelist-build` (venv propio, se reutiliza),
  **fuera de OneDrive** (compilar allí tardaba > 25 min por la sincronización/antivirus; local ≈ 5–10 min).
  Salida: `dist\installer\Auto-Pricelist-Setup-<APP_VERSION>.exe` (~77 MB). `dist/` y `build/` no se suben a git.
- En la versión congelada, el comando de relanzar y el icono de la barra apuntan al propio `.exe`.
