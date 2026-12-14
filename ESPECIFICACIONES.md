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
  - Botón primario naranja «Generar tarifa →» y botón secundario «Abrir carpeta de salida».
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
1. `session.StartTransaction("VL06")` → Delivery Monitor (programa `WS_DELIVERY_MONITOR`).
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
- Se incluyen todas las categorías de posición: TAN (estándar), ZM1H (cabecera producto configurado),
  ZM1U (componentes de configurado), ZSWR (software), ZLI1 (licencias).
  **Futuro:** opción en la UI para excluir categorías.
- Pivot: `groupby(Material).sum(Actual delivery qty)`, orden desc. por unidades (empate: referencia asc.).
- Salidas:
  - `Consumos_<cliente>.xlsx`: hoja «Resumen» (Unidades, Referencia B&R) + hoja «Datos» (export SAP),
    cabeceras naranjas con texto blanco, filtros, panel inmovilizado, fechas `DD.MM.YYYY`.
  - `Lista_materiales_<cliente>.xlsx`: Col A «Unidades», Col B «Referencia B&R» (formato exacto para IQ
    por confirmar en paso 9: cabecera sí/no, separador, etc.).
- Validación: cliente <cliente>, 14.12.2025–14.12.2026 → 274 líneas, 141 referencias, 463 unidades.
- Implementación: `auto_pricelist/analysis.py`.

## 6. Salesforce – crear oferta (VALIDADO)
### Control del navegador
- Edge vía CDP: la app lanza (o reutiliza si ya responde) `msedge.exe --remote-debugging-port=9229
  --user-data-dir=%LOCALAPPDATA%\Auto-Pricelist\EdgeProfile --no-first-run --no-default-browser-check <url>`
  y Playwright conecta con `chromium.connect_over_cdp("http://127.0.0.1:9229")`.
  Ruta de Edge desde el registro (`App Paths\msedge.exe`). Implementación: `auto_pricelist/browser.py`.
- No es posible engancharse al Edge normal del usuario (no tiene puerto de depuración y Edge lo bloquea en
  el perfil por defecto). El perfil propio inicia sesión con **SSO automáticamente** (validado), sin login manual.
- URL base: `https://br-automation.lightning.force.com/` (configurable).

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
Automatización con **pywinauto**. IQ es MFC: muchos controles propios sin nombre accesible. Estrategias validadas:
(a) controles estándar por etiqueta/posición; (b) **IDs de comando de menú enviados con `WM_COMMAND`**
(más robusto que hacer clic en menús dibujados a medida); (c) coordenadas relativas al control solo cuando no hay alternativa.

1. Ventana: proceso `camosWinClient.exe`, título contiene «Offer», clase `Afx:…`.
2. **Basic info › Quote**: `Edit` en la misma fila que el `Static` «Quote:» (UIA, comparar centro vertical
   ±8 px) → `set_edit_text("PriceList <nombre cliente> <dd.mm.aaaa>")`. Nombre del cliente = 2.º `Edit` a la derecha de
   «Price agreement:». Validado: el valor se guarda (aparece en la exportación).
3. **Pestañas**: `Tab` clase `SysTabControl32`; `TabItem` con textos «Basic info », «Configuration », «Calculation »,
   «Page View » (llevan espacio final → comparar con `strip()`); `click_input()`.
4. **Configuration**: en el panel derecho de catálogo, `Text` «Industry solution» → `click_input()` (añade nodo
   «Industry solution» pos. 1) → `Text` «General configuration» → `click_input()` (añade nodo «B&R-Product» pos. 1.1).
5. **Import material list**: el árbol izquierdo es `AfxWnd140u` con `control_id 363` (dibujado a medida).
   Seleccionar «B&R-Product» con clic en `coords=(140, 72)` relativas al árbol (cabecera ~20 px, filas de 20 px,
   3.ª fila) y enviar `PostMessage(tree.handle, WM_COMMAND, 16465, 0)` → abre el diálogo «Import material list».
   (Enviar el comando a la ventana principal NO funciona. Menú contextual de referencia: Option, Create alternative,
   Accept alternative as standard, Delete alternatives, Load device, **Import material list (16465)**,
   Text-/Price position, Copy, Clip, Paste, Delete, Show Rule Violations.)
6. Diálogo «Import material list» (Win32): `Edit` id 1855 «Separator» (vacío = tabulador), editor `Scintilla`
   id 4711 con columnas **Quantity | Material number**, botones OK (12289) / Cancel (12288).
   Se copia al portapapeles el texto `cantidad<TAB>referencia\r\n…` **sin cabecera**, clic en Scintilla, `Ctrl+V`, OK.
7. Procesado: ~55 s para 141 líneas. Aparece un aviso de IQ «The material is not permitted to be sold seperately.»
   (artículos que no se venden por separado) con botón **«Yes (ALL)»** → la app debe pulsarlo siempre (aceptar todo;
   el ingeniero de ventas elimina después las líneas necesarias). Pendiente: identificar el botón por texto/ID.
8. Resultado: nodos 1.1.x bajo B&R-Product con Qty, PU, Item status (A0 normal; vistos también B0, C0).

## 10. Confirmación de precios
- Al entrar en **Calculation** IQ tarda ~30 s en calcular (141 líneas). La app pausa y pregunta al usuario si los
  precios son correctos (diálogo ya implementado en la UI: «Precios correctos, continuar» / «Cancelar proceso»);
  el usuario puede modificar la oferta en IQ antes de continuar.

## 11. Exportar precios de IQ (VALIDADO)
- Pestaña Calculation › subpestaña «Calculation table». Tabla = `AfxWnd140u` `control_id 42`.
- Menú contextual de la tabla: «Maintain volume pricing» (16488, deshabilitado), **«Export to Excel» (16489)**.
  Se ejecuta con `PostMessage(grid.handle, WM_COMMAND, 16489, 0)`.
- IQ crea `%TEMP%\Prices_<GUID>.xlsx` y lo abre en Excel → la app lo **copia** a la carpeta del trabajo como
  `IQ_Precios_<cliente>.xlsx` y cierra ese libro vía COM (sin tocar otros libros del usuario).
  Detectar el fichero nuevo: `Prices_*.xlsx` en `%TEMP%` con fecha posterior al comando.
- PDF de la oferta: **pendiente** de explorar (Page View / File).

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
- Al terminar: **guardar la oferta en IQ y cerrar IQ** (VALIDADO): `PostMessage(menubar.handle, WM_COMMAND, 16393, 0)`
  donde `menubar` = `AfxWnd140u` `control_id 8` de la ventana IQ. IQ guarda, sincroniza con Salesforce y se cierra
  (el proceso `camosWinClient.exe` termina). Validado: oferta SF <Id oferta SF> → **IQ Quote Number <n? oferta IQ>**,
  versión 001, estado «Created», nombre «PriceList <Nombre cliente> 14.12.2026».
  Menú File de IQ (barra propia, sin `GetMenu`): Save 16391 (Ctrl+S), **Save and Close 16393**, Close 16394 (ESC), Exit 16448.
  Enviar estos IDs a la ventana principal o usar `ID_FILE_SAVE` (57603) NO funciona; Alt+F tampoco abre el menú.
  La página de la oferta en SF tiene botón «Edit IQ Quote» (reabrir IQ en el futuro).

## Estrategia de robustez (sin coordenadas fijas)
Preocupación del usuario: distribución de pantalla distinta / ventana minimizada. Reglas para la app final:
- **SAP**: solo IDs de SAP GUI Scripting (`findById`), nunca posiciones. Funciona aunque SAP esté minimizado.
- **Salesforce**: solo selectores DOM por rol/nombre/atributo (`name=Price_Agreement`, `get_by_role(...)`).
  Independiente de tamaño de ventana.
- **Aviso de Edge** «Open camosCRMstart»: botón localizado por nombre en el árbol UIA (`click_input` sobre el elemento
  encontrado; su posición se calcula en cada ejecución). Requiere ventana restaurada.
- **IQ**:
  - Comandos por **ID de menú vía `WM_COMMAND`** (Import material list 16465 → árbol id 363; Export to Excel
    16489 → tabla id 42; Save and Close 16393 → barra de menú id 8). No dependen de posición ni de que la ventana sea visible.
  - Campos de texto por etiqueta (`Edit` alineado con el `Static`) + `set_edit_text` (no requiere foco).
  - Pestañas y enlaces del catálogo («Industry solution», «General configuration»): `click_input()` sobre el elemento
    encontrado por texto (posición calculada en tiempo real). `TabItem.select()` NO sirve (cambia la cabecera pero IQ
    no carga el contenido). Antes de cada clic: `ShowWindow(SW_RESTORE)` + `set_focus()` (validado tras minimizar IQ).
  - Selección del nodo «B&R-Product»: **no hacer clic en el árbol**; IQ deja seleccionado automáticamente el nodo
    recién creado tras «General configuration» → enviar 16465 inmediatamente. La navegación con teclado por el árbol
    NO es fiable (salta nodos) y el diálogo de importación se abre con cualquier nodo seleccionado → tras importar,
    **verificar** que las posiciones son `1.1.x` en la exportación (si no, error).
  - Diálogos (Import material list, Yes (ALL)): controles Win32 por texto/ID (OK 12289, Scintilla 4711).
- Usar `click_input` solo con la ventana en primer plano; la app avisará al usuario de no usar ratón/teclado
  durante los pasos de IQ (~2–3 min).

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

## 16. Empaquetado y distribución
_(pendiente)_
