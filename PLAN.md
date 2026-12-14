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
| 9 | Importar lista de materiales (paso 5) en IQ | **CONSEGUIDO** (pendiente: aviso «not permitted to be sold separately») | 141/141 líneas importadas |
| 10 | Pausa: preguntar al usuario si los precios son correctos / modificar | PENDIENTE (diálogo ya en la UI, falta integrar) | Diálogo en la app; flujo continúa tras confirmación |
| 11 | Generar PDF de oferta y exportar Excel de precios | **CONSEGUIDO** (PDF descartado por el usuario) | `IQ_Precios_<cliente>.xlsx` |
| 12 | Abrir el Excel descargado | **CONSEGUIDO** | Columnas Material-No., Short text, SP identificadas |
| 13 | Eliminar información sensible (descuentos, precios mínimos…) | **CONSEGUIDO** | Solo Referencia, Descripción, Precio unitario |
| 14 | Formato del Excel final según style-references | **CONSEGUIDO** (pendiente de validar en uso real) | Modos unitaria/consumo, ES/EN |
| 15 | Logo B&R en app y Excel final | **CONSEGUIDO** | Logo en cabecera de app y de la tarifa |
| 16 | Guardar oferta en IQ y cerrar | **CONSEGUIDO** | IQ Quote <n? oferta IQ> visible en Salesforce |
| 17 | Integración del flujo completo en la app (idioma, modos, pestaña resultados, auxiliares) | EN CURSO – código integrado, falta ejecución real completa | Ejecución de extremo a extremo desde la app |
| 18 | Empaquetado `.exe` | PENDIENTE | Instalación en un PC limpio |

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
