# Auto-Pricelist – Plan de exploración y validación

Metodología: cada paso se explora/prueba con el usuario. Cuando funciona se marca **CONSEGUIDO**
y todo lo necesario para reproducirlo se vuelca en [ESPECIFICACIONES.md](./ESPECIFICACIONES.md).

Estados: `PENDIENTE` · `EN CURSO` · `CONSEGUIDO` · `BLOQUEADO`

## Stack técnico propuesto
| Área | Tecnología | Motivo |
|---|---|---|
| Lenguaje | Python 3.12+ | Ecosistema de automatización (SAP, Excel, navegador) |
| Interfaz | PySide6 (Qt 6) | Aspecto profesional, soporte SVG nativo, empaquetable |
| SAP | SAP GUI Scripting vía COM (`pywin32`) | Se engancha a la sesión SAP ya abierta del usuario |
| Excel | `openpyxl` + `pandas` | Lectura/pivot/formato sin depender de Excel instalado |
| Salesforce / IQ | Playwright (Edge/Chrome) | Automatización del navegador reutilizando sesión |
| Empaquetado | PyInstaller (+ Inno Setup opcional) | `.exe` instalable por compañeros |

## Pasos

| # | Paso | Estado | Validación |
|---|---|---|---|
| 1 | Interfaz visual según `style-references` (logo B&R, naranja/blanco/negro) | **CONSEGUIDO** | Aprobada por el usuario 2026-12-14 |
| 2 | Conexión a SAP GUI (sesión abierta) | **CONSEGUIDO** | `GetObject("SAPGUI")` → sesión productiva |
| 3 | VL06 → List Outbound Deliveries → filtros (ES01, Plan Gds Mvmnt Date, Sold-To) → View by ITEM → exportar Excel | **CONSEGUIDO** | Export XLSX directo (Spreadsheet…), 274 líneas cliente <cliente> |
| 4 | Análisis: tabla + pivot (suma de cantidades por material) | **CONSEGUIDO** | `Consumos_<cliente>.xlsx` (Resumen + Datos) |
| 5 | Lista ordenada desc. Col A = unidades, Col B = referencia B&R | **CONSEGUIDO** | Formato IQ: `cantidad<TAB>referencia`, sin cabecera, vía portapapeles |
| 6 | Salesforce: crear oferta nueva (navegador) | **CONSEGUIDO** | Oferta <Id oferta SF> creada para <cliente> |
| 7 | Abrir la oferta en IQ | **CONSEGUIDO** | «Open IQ» + aviso de Edge pulsado por UIA → CAMOS/IQ abierto |
| 8 | Interacción con IQ | **CONSEGUIDO** | Quote, Industry solution › General configuration › B&R-Product |
| 9 | Importar lista de materiales (paso 5) en IQ | **CONSEGUIDO** (15.12) | 184 líneas importadas; avisos aceptados con «OK (all)» |
| 10 | Pausa: preguntar al usuario si los precios son correctos / modificar | **CONSEGUIDO** (15.12, opcional) | Opción «Exportar con precios actuales» / «Revisar antes de exportar» |
| 11 | Generar PDF de oferta y exportar Excel de precios | **CONSEGUIDO** (PDF descartado por el usuario) | `IQ_Precios_<cliente>.xlsx` |
| 12 | Abrir el Excel descargado | **CONSEGUIDO** | Columnas Material-No., Short text, SP identificadas |
| 13 | Eliminar información sensible (descuentos, precios mínimos…) | **CONSEGUIDO** | Solo Referencia, Descripción, Precio unitario |
| 14 | Formato del Excel final según style-references | **CONSEGUIDO** (pendiente de validar en uso real) | Modos unitaria/consumo, ES/EN |
| 15 | Logo B&R en app y Excel final | **CONSEGUIDO** | Logo en cabecera de app y de la tarifa |
| 16 | Guardar oferta en IQ y cerrar | **CONSEGUIDO** | IQ Quote <n? oferta IQ> visible en Salesforce |
| 17 | Integración del flujo completo en la app (idioma, modos, pestaña resultados, auxiliares) | **CONSEGUIDO** (15.12) – ejecución completa SAP→tarifa sin intervención (~4 min, script con el mismo pipeline) | Falta repetirlo desde la interfaz por el usuario |
| 18 | Lanzador y modo depuración | **CONSEGUIDO** | `Auto-Pricelist.bat`, `Auto-Pricelist (depuracion).bat` |
| 19 | Empaquetado `.exe` + instalador | **CONSEGUIDO** (15.12, primer instalador; numeración corregida a beta 0.x el 23.12) | Instalación/arranque/desinstalación silenciosa probada; falta ejecución real completa desde la versión instalada |
| 20 | **v0.2.0 (beta)** (desarrollada en la rama `Version2`, fusionada en `main` el 23.12): plazo de entrega estándar por referencia (SAP ZMM03) en la tarifa | **CONSEGUIDO** (22.12) – prueba real del usuario OK | Selector «Plazos de entrega» (sí/no) y guía interactiva de uso añadidos |
| 21 | Excluir subartículos de equipos configurados (Item category ZM1U); repuestos vendidos sueltos se mantienen con sus unidades | **CONSEGUIDO** (23.12) – validado con datos reales | Pendiente 2º criterio de verificación (usuario buscando filtro SAP) |

## Bitácora
- 2026-12-14: Plan creado. Inicio del paso 1.
- 2026-12-14: Paso 1 aprobado. Pasos 2–5 validados con cliente <cliente> (14.12.2025–14.12.2026):
  141 referencias / 463 unidades. Decisiones: incluir todas las categorías de posición
  (exclusión configurable en el futuro), cantidad = `Actual delivery qty`.
- Pendientes futuros: opción en la UI para excluir categorías de posición (ZSWR, ZLI1, ZM1H/ZM1U…).
- 2026-12-14: Aviso de SAP «un script intenta conectarse»: la app lo desactiva automáticamente
  (registro HKCU `WarnOnAttach`/`WarnOnConnection` = 0). Verificar en la primera ejecución real.
- 2026-12-14: Paso 6 – Edge vía CDP (perfil propio de la app + puerto 9229). Flujo SF: Cuenta (buscar nº
  cliente) › «Create Direct quote» › Price agreement (priorizar «ES», si duda preguntar) › OEM Partner
  business (mismo código que la cuenta) › Quote Type «Price Information» › «Create Quote» › «Open IQ»
  (lanza CAMOS/IQ, **app de escritorio** → pasos 8–9 con UI Automation/pywinauto).
- 2026-12-14 (tarde): primeras pruebas reales del usuario desde la app (cliente de prueba 2). Problemas y correcciones:
  - Salesforce: el clic en «Create Quote» a veces se perdía → ahora se espera tras cada selección, se verifica
    que los valores siguen puestos y se reintenta hasta que aparece «Open IQ». **Validado** (3 ejecuciones OK).
  - IQ no cambiaba a «Configuration» → el filtro por `control_id` de pywinauto no funciona (se filtra a mano) y la
    pestaña se cambia por mensaje `TCM_SETCURFOCUS`. **Validado.**
  - IQ «Import material list» no se abría → los IDs de comando de los menús de IQ **cambian cada vez**; ahora se
    abre el menú con clic derecho *enviado por mensaje* y se elige la opción por la estructura del menú. **Validado.**
    Igual para «Export to Excel» y «File › Save and Close». **Validados.**
  - Nombre de la oferta no se guardaba («Please fill following fields: Quote» al guardar) → IQ solo guarda un campo
    al perder el foco: foco → texto → foco fuera. **Validado.**
  - Aviso «not permitted to be sold separately»: el botón es **«OK (all)»** (no «Yes (ALL)»). Pulsado por mensaje. **Validado.**
  - Un script de diagnóstico mío **cerró IQ** (ACCESS_VIOLATION): IQ es de 32 bits y Python de 64; las funciones de
    pywinauto que pasan estructuras por memoria (p.ej. `tab.texts()`) son peligrosas. Prohibidas (ver especificación).
  - Las copias `IQ_import_<cliente>.txt` tenían líneas vacías (`\r\r\n` al guardar en modo texto) → corregido
    (`newline=""`). Afectaba solo al fichero auxiliar, no al texto que la app pega en IQ.
- Nuevas herramientas: `Auto-Pricelist.bat` (doble clic), `Auto-Pricelist (depuracion).bat` (consola + selector
  «Empezar en el paso» que reutiliza la carpeta del trabajo y se engancha a un IQ ya abierto), registro de cada
  ejecución en `%LOCALAPPDATA%\B&R Industrial Automation\Auto-Pricelist\logs`.

## Estado al cierre 14.12 – resuelto el 15.12
**Bloqueo del 14.12 resuelto.** Resultado de las pruebas con el texto correcto (sin líneas vacías):
| Variante en «Import material list» | Resultado |
|---|---|
| Pegado por mensaje + OK por mensaje (con o sin cambios de foco) | Rechazado |
| Pegado por mensaje + clic real en el editor + OK por mensaje | Rechazado |
| Ctrl+V real + OK por mensaje | Rechazado |
| Pegado por mensaje + clic real en OK | Rechazado |
| **Clic real en el editor + Ctrl+V real + clic real en OK** | **Aceptado** (repetible) |
Mismo comportamiento con el nombre de la oferta: con `WM_SETTEXT` el campo muestra el texto pero IQ no lo registra
y no deja guardar («Please fill following fields: Quote»); **escrito con teclado real + Tab** sí se guarda.
→ Excepción documentada: en esos dos puntos se usa entrada real sobre los elementos localizados en tiempo de
ejecución, tras traer IQ al frente (si no se consigue, error claro). El resto sigue siendo por mensajes.

Otros cambios del 15.12:
- Salesforce: si la sesión ha caducado aparece la página de login → la app pulsa «Log in with B&R Single Sign-on
  (SSO)» y espera (hasta 4 min) a la página de inicio; mensaje en el registro.
- SAP: VL06 se abre con `/nVL06` cerrando antes ventanas emergentes y verificando que existe el botón; hasta 3
  reintentos (una ejecución falló porque la sesión no estaba en la pantalla esperada).
- Nuevo aviso de IQ durante la importación: «material … doesn't exist or is not released. Should it be imported
  anyway?» → también se acepta con «OK (all)» y queda en el registro.
- Validación final: ejecución completa SAP → Salesforce → IQ → tarifa sin intervención (cliente de prueba 2,
  184 referencias importadas, 175 en la tarifa, oferta guardada en IQ y cerrada).

Pendiente: prueba del usuario desde la interfaz (`Auto-Pricelist.bat`); revisar en Salesforce que las ofertas
quedan con número IQ; borrar ofertas de prueba; empaquetado `.exe`.

15.12 (2): nueva opción «Precios de IQ»: exportar con precios actuales / revisar antes de exportar (aviso siempre
visible con «Continuar»). Comprobado que IQ no gestiona el escalado (coordenadas a 96 DPI) y fijado el modo
Per-Monitor v2 en `iq.py`; ejecución completa validada en las condiciones de la app. Interfaz con desplazamiento y
tamaño ajustado a la pantalla. Pendiente de probar otras distribuciones de pantallas (ver ESPECIFICACIONES).

### Notas del 14.12 (histórico)
**Bloqueo:** al pulsar OK en «Import material list», IQ respondía «Please fill in all fields!».
contiene la lista (verificado con `SCI_GETLENGTH`) y el separador está vacío. Probado sin éxito:
1. `SCI_PASTE` por mensaje + foco editor→OK (AttachThreadInput+SetFocus) + `BM_CLICK`.
2. Igual + tecla End / carácter escrito y borrado por mensaje (`WM_CHAR`).
3. Ctrl+V por mensaje con el estado de teclado forzado (`SetKeyboardState`) → pega, pero OK rechazado.
4. Texto pegado por mensaje + **clic real** en OK → rechazado.
5. (Interrumpido, sin resultado) todo real: clic en el editor + Ctrl+V real + clic real en OK.
   ⚠ En las pruebas 3–5 se pegó el `.txt` con líneas vacías (bug ya corregido): **repetir 1, 4 y 5 con el texto
   correcto**; las líneas vacías podrían ser la causa del rechazo en esas pruebas.
Hipótesis a comprobar: IQ actualiza su variable interna con un evento que solo produce la entrada real
(p.ej. foco por clic de ratón en el editor). En la exploración inicial funcionó con clic real en el editor +
Ctrl+V real + clic real en OK. Si es necesario, usar entrada real **solo en este diálogo** (ventana traída al frente
y elementos localizados en tiempo de ejecución) y documentarlo como excepción.

Estado de IQ al cerrar la sesión: queda abierta la oferta de la última prueba con el diálogo de importación abierto;
puede cerrarse sin guardar. Ofertas de prueba creadas hoy en Salesforce para el cliente de prueba 2: varias (borrar
las que no se necesiten).
