"""Spanish / English texts for the UI, the log and the generated documents."""
from __future__ import annotations

LANGUAGES = {"es": "Español", "en": "English"}
DEFAULT_LANG = "en"  # first run (no saved preference); the user can switch and the choice is remembered

_STRINGS: dict[str, dict[str, str]] = {
    # --- UI ---
    "app_subtitle": {"es": "Generador de tarifas de cliente", "en": "Customer price list generator"},
    "tab_process": {"es": "Proceso", "en": "Process"},
    "tab_results": {"es": "Datos obtenidos", "en": "Results"},
    "card_form": {"es": "Datos de la tarifa", "en": "Price list data"},
    "card_form_hint": {"es": "Introduzca el cliente y el periodo de consumo a analizar.",
                       "en": "Enter the customer and the consumption period to analyse."},
    "customer": {"es": "Código de cliente (Sold-To)", "en": "Customer number (Sold-To)"},
    "customer_ph": {"es": "Ej. 1000123", "en": "e.g. 1000123"},
    "period": {"es": "Periodo (Plan Gds Mvmnt Date)", "en": "Period (Plan Gds Mvmnt Date)"},
    "from": {"es": "Desde", "en": "From"},
    "to": {"es": "Hasta", "en": "To"},
    "mode": {"es": "Tipo de tarifa", "en": "Price list type"},
    "mode_unit": {"es": "Unitaria", "en": "Unit prices"},
    "mode_unit_hint": {"es": "1 unidad por referencia · orden alfabético",
                       "en": "1 unit per item · alphabetical order"},
    "mode_consumption": {"es": "De consumo", "en": "Consumption"},
    "mode_consumption_hint": {"es": "Unidades y total · por facturación",
                              "en": "Units and total · by revenue"},
    "review": {"es": "Precios de IQ", "en": "IQ prices"},
    "review_no": {"es": "Exportar con precios actuales", "en": "Export with current prices"},
    "review_no_hint": {"es": "Sin pausa: exporta directamente", "en": "No pause: export directly"},
    "review_yes": {"es": "Revisar antes de exportar", "en": "Review before export"},
    "review_yes_hint": {"es": "Pausa en IQ › Calculation", "en": "Pause in IQ › Calculation"},
    "leadtime": {"es": "Plazos de entrega", "en": "Lead times"},
    "leadtime_yes": {"es": "Incluir plazos de entrega", "en": "Include lead times"},
    "leadtime_yes_hint": {"es": "SAP ZMM03 · días laborables y semanas", "en": "SAP ZMM03 · working days and weeks"},
    "leadtime_no": {"es": "Sin plazos de entrega", "en": "No lead times"},
    "leadtime_no_hint": {"es": "No se consulta ZMM03", "en": "ZMM03 is not queried"},
    "help": {"es": "?  Ayuda", "en": "?  Help"},
    "help_tip": {"es": "Guía rápida de uso", "en": "Quick guide"},
    # guided tour
    "tour_counter": {"es": "Paso {i} de {n}", "en": "Step {i} of {n}"},
    "tour_skip": {"es": "Saltar guía", "en": "Skip tour"},
    "tour_prev": {"es": "Anterior", "en": "Back"},
    "tour_next": {"es": "Siguiente", "en": "Next"},
    "tour_start": {"es": "Empezar", "en": "Start"},
    "tour_finish": {"es": "Entendido", "en": "Got it"},
    "tour_welcome_title": {"es": "Bienvenido a Auto-Pricelist", "en": "Welcome to Auto-Pricelist"},
    "tour_welcome_text": {
        "es": "En 1 minuto le enseñamos a generar la tarifa de un cliente. La app lo hace todo por usted: consulta "
              "SAP, crea la oferta en Salesforce, calcula los precios en IQ y le entrega un Excel listo para "
              "enviar.<br><br><b>Antes de empezar:</b> abra SAP GUI con su sesión iniciada. Salesforce e IQ se "
              "abren solos.<br><br><i>Use las flechas ← → del teclado o los botones. Esc cierra la guía.</i>",
        "en": "In 1 minute we show you how to build a customer price list. The app does everything for you: it "
              "queries SAP, creates the quote in Salesforce, calculates prices in IQ and delivers an Excel file "
              "ready to send.<br><br><b>Before you start:</b> open SAP GUI and log in. Salesforce and IQ open by "
              "themselves.<br><br><i>Use the ← → keys or the buttons. Esc closes the tour.</i>"},
    "tour_customer_title": {"es": "¿Para qué cliente?", "en": "Which customer?"},
    "tour_customer_text": {
        "es": "Escriba el número de cliente de SAP (<b>Sold-To</b>), p. ej. 1000123. Se usa para buscar sus "
              "entregas en SAP y su cuenta en Salesforce.",
        "en": "Type the SAP customer number (<b>Sold-To</b>), e.g. 1000123. It is used to find the deliveries in "
              "SAP and the account in Salesforce."},
    "tour_period_title": {"es": "¿Qué periodo?", "en": "Which period?"},
    "tour_period_text": {
        "es": "La tarifa incluye las referencias que el cliente compró entre estas dos fechas (fecha de salida de "
              "mercancía). Por defecto, el último año.",
        "en": "The price list contains the items the customer bought between these two dates (goods issue date). "
              "By default, the last year."},
    "tour_mode_title": {"es": "Tipo de tarifa", "en": "Price list type"},
    "tour_mode_text": {
        "es": "<b>Unitaria:</b> precio de cada referencia, en orden alfabético.<br><b>De consumo:</b> añade las "
              "unidades compradas y el importe total, ordenada por facturación. Útil para negociar.",
        "en": "<b>Unit prices:</b> price of each item, in alphabetical order.<br><b>Consumption:</b> adds the "
              "units bought and the total amount, sorted by revenue. Useful for negotiations."},
    "tour_review_title": {"es": "¿Revisar precios?", "en": "Review prices?"},
    "tour_review_text": {
        "es": "<b>Exportar con precios actuales:</b> todo automático.<br><b>Revisar antes de exportar:</b> la app "
              "se detiene en IQ › Calculation para que revise o ajuste precios, y sigue cuando pulse "
              "«Continuar».",
        "en": "<b>Export with current prices:</b> fully automatic.<br><b>Review before export:</b> the app stops "
              "at IQ › Calculation so you can check or adjust prices, and goes on when you press 'Continue'."},
    "tour_leadtime_title": {"es": "Plazos de entrega", "en": "Lead times"},
    "tour_leadtime_text": {
        "es": "Añade a la tarifa el plazo de entrega estándar de cada referencia (SAP ZMM03), en días laborables "
              "y en semanas. Si no lo necesita, elija «Sin plazos de entrega».",
        "en": "Adds the standard lead time of each item (SAP ZMM03) to the price list, in working days and in "
              "weeks. If you don't need it, choose 'No lead times'."},
    "tour_output_title": {"es": "¿Dónde se guarda?", "en": "Where is it saved?"},
    "tour_output_text": {
        "es": "Aquí se crea una carpeta por tarifa con el Excel final y una subcarpeta «Archivos auxiliares» con "
              "los ficheros intermedios. La app recuerda la última carpeta usada.",
        "en": "A folder per price list is created here, with the final Excel file and an 'Auxiliary files' "
              "subfolder with the intermediate files. The app remembers the last folder used."},
    "tour_run_title": {"es": "¡A generar!", "en": "Generate!"},
    "tour_run_text": {
        "es": "Pulse este botón para empezar. El proceso dura unos minutos.<br><br><b>Importante:</b> mientras la "
              "app trabaja en IQ, <b>no use el ratón ni el teclado</b>; los necesita para escribir en IQ.",
        "en": "Press this button to start. The process takes a few minutes.<br><br><b>Important:</b> while the "
              "app works in IQ, <b>do not use the mouse or keyboard</b>; it needs them to type in IQ."},
    "tour_progress_title": {"es": "Siga el progreso", "en": "Follow the progress"},
    "tour_progress_text": {
        "es": "Cada paso se marca al completarse. Si hace falta su decisión (p. ej. elegir el Price Agreement), "
              "aparecerá una ventana para que elija.",
        "en": "Each step is ticked when completed. If a decision is needed (e.g. choosing the Price Agreement), a "
              "window will ask you."},
    "tour_recovery_title": {"es": "Si algo falla, no se pierde nada", "en": "If something fails, nothing is lost"},
    "tour_recovery_text": {
        "es": "Aquí verá qué ocurre en cada momento. Si un paso falla, podrá elegir <b>Reintentar</b>, o hacerlo "
              "usted a mano siguiendo las instrucciones y pulsar <b>Hecho, continuar</b>: la app sigue desde ese "
              "punto. El registro se guarda automáticamente.",
        "en": "Here you see what is happening at any time. If a step fails you can <b>Retry</b>, or do it by hand "
              "following the instructions and press <b>Done, continue</b>: the app resumes from there. The log is "
              "saved automatically."},
    "tour_results_title": {"es": "Su tarifa, de un vistazo", "en": "Your price list at a glance"},
    "tour_results_text": {
        "es": "Al terminar, en «Datos obtenidos» verá el resumen y la tabla de la tarifa: busque referencias, "
              "ordene pulsando en las columnas y abra el Excel con un clic.",
        "en": "When finished, 'Results' shows the summary and the price list table: search items, sort by "
              "clicking the columns and open the Excel file with one click."},
    "tour_settings_title": {"es": "Idioma, tema y ayuda", "en": "Language, theme and help"},
    "tour_settings_text": {
        "es": "El idioma elegido también se usa en la tarifa generada. Puede cambiar a tema claro u oscuro y "
              "volver a ver esta guía cuando quiera con <b>Ayuda</b>.",
        "en": "The selected language is also used in the generated price list. You can switch between light and "
              "dark theme and see this tour again at any time with <b>Help</b>."},
    "output_dir": {"es": "Carpeta de salida", "en": "Output folder"},
    "browse": {"es": "Examinar…", "en": "Browse…"},
    "run": {"es": "Generar tarifa  →", "en": "Generate price list  →"},
    "running": {"es": "Procesando…", "en": "Processing…"},
    "open_folder": {"es": "Abrir carpeta de salida", "en": "Open output folder"},
    "card_progress": {"es": "Progreso", "en": "Progress"},
    "card_progress_hint": {"es": "Cada paso se ejecuta automáticamente sobre SAP, Salesforce e IQ.",
                           "en": "Each step runs automatically on SAP, Salesforce and IQ."},
    "log": {"es": "Registro", "en": "Log"},
    "ready": {"es": "Listo. Requiere SAP GUI y Salesforce con sesión iniciada.",
              "en": "Ready. SAP GUI and Salesforce sessions are required."},
    "demo": {"es": "MODO DEMO: los pasos se simulan.", "en": "DEMO MODE: steps are simulated."},
    "language": {"es": "Idioma", "en": "Language"},
    "theme": {"es": "Tema", "en": "Theme"},
    "theme_light": {"es": "Claro", "en": "Light"},
    "theme_dark": {"es": "Oscuro", "en": "Dark"},
    "st_running": {"es": "En curso…", "en": "Running…"},
    "st_done": {"es": "Completado", "en": "Done"},
    "st_error": {"es": "Error", "en": "Error"},
    "st_todo": {"es": "Pendiente de implementar", "en": "Not implemented yet"},
    "err_customer": {"es": "Indique el código de cliente.", "en": "Enter the customer number."},
    "err_dates": {"es": "La fecha «Desde» debe ser anterior o igual a «Hasta».",
                  "en": "'From' must be earlier than or equal to 'To'."},
    "err_folder": {"es": "Seleccione una carpeta de salida.", "en": "Select an output folder."},
    "err_folder_use": {"es": "No se puede usar la carpeta de salida: {err}",
                       "en": "The output folder cannot be used: {err}"},
    "busy_exit": {"es": "Hay un proceso en curso. ¿Salir igualmente?",
                  "en": "A process is running. Exit anyway?"},
    "confirm_ok": {"es": "Continuar", "en": "Continue"},
    "confirm_cancel": {"es": "Cancelar proceso", "en": "Cancel process"},
    "choose_ok": {"es": "Seleccionar", "en": "Select"},
    "finished_ok": {"es": "Tarifa generada correctamente.", "en": "Price list generated successfully."},
    "finished_todo": {"es": "Proceso detenido: paso pendiente de implementar.",
                      "en": "Process stopped: step not implemented yet."},
    "finished_error": {"es": "Error en «{step}»: {err}", "en": "Error in '{step}': {err}"},
    "cancelled": {"es": "Proceso cancelado por el usuario.", "en": "Process cancelled by the user."},
    # results tab
    "res_empty": {"es": "Aún no hay datos. Genere una tarifa para ver aquí el resultado.",
                  "en": "No data yet. Generate a price list to see the result here."},
    "res_items": {"es": "Referencias", "en": "Items"},
    "res_units": {"es": "Unidades compradas", "en": "Units purchased"},
    "res_total": {"es": "Facturación (precio actual)", "en": "Revenue (current price)"},
    "res_file": {"es": "Fichero", "en": "File"},
    "res_open": {"es": "Abrir Excel", "en": "Open Excel"},
    "res_search": {"es": "Buscar referencia o descripción…", "en": "Search item or description…"},
    # steps
    "step_sap_connect": {"es": "Conexión a SAP", "en": "SAP connection"},
    "step_sap_extract": {"es": "Extracción VL06 (entregas)", "en": "VL06 extraction (deliveries)"},
    "step_analyze": {"es": "Análisis de consumos", "en": "Consumption analysis"},
    "step_sap_leadtime": {"es": "Plazos de entrega ZMM03", "en": "ZMM03 lead times"},
    "step_sf_quote": {"es": "Oferta nueva en Salesforce", "en": "New quote in Salesforce"},
    "step_iq_import": {"es": "Importación de materiales en IQ", "en": "Material import in IQ"},
    "step_confirm_prices": {"es": "Precios en IQ (cálculo / revisión)", "en": "IQ prices (calculation / review)"},
    "step_iq_export": {"es": "Exportación de precios y cierre de IQ", "en": "Price export and IQ close"},
    "step_pricelist": {"es": "Generación de tarifa final", "en": "Final price list"},
    # log / dialogs
    "log_job": {"es": "Cliente {customer} · {d_from} – {d_to} · Tarifa {mode} · Salida: {out}",
                "en": "Customer {customer} · {d_from} – {d_to} · {mode} price list · Output: {out}"},
    "log_sap_warn_off": {"es": "Avisos de scripting de SAP GUI desactivados (si aún aparecen, reinicie SAP GUI).",
                         "en": "SAP GUI scripting warnings disabled (restart SAP GUI if they still appear)."},
    "log_sap_warn_fail": {"es": "No se pudieron desactivar los avisos de scripting de SAP GUI: {err}",
                          "en": "Could not disable SAP GUI scripting warnings: {err}"},
    "log_sap_connected": {"es": "Conectado a SAP {system} (mandante {client}, usuario {user}).",
                          "en": "Connected to SAP {system} (client {client}, user {user})."},
    "log_vl06": {"es": "Consultando VL06 › List Outbound Deliveries…", "en": "Querying VL06 › List Outbound Deliveries…"},
    "log_exported": {"es": "Exportado: {name}", "en": "Exported: {name}"},
    "log_summary": {"es": "{refs} referencias, {units} unidades en total.", "en": "{refs} items, {units} units in total."},
    "log_subitems": {
        "es": "Descartadas {lines} líneas de subartículos de equipos configurados ({cats}): {refs} referencias solo "
              "aparecían como subartículo; {kept} se mantienen porque también se vendieron sueltas (solo cuentan "
              "esas unidades).",
        "en": "Discarded {lines} lines of configured-product sub-items ({cats}): {refs} items only appeared as "
              "sub-items; {kept} are kept because they were also sold separately (only those units count)."},
    "log_zmm03": {"es": "Consultando plazos de entrega en ZMM03 ({n} referencias)…",
                  "en": "Querying lead times in ZMM03 ({n} items)…"},
    "log_zmm03_skipped": {"es": "Plazos de entrega no incluidos (opción seleccionada): no se consulta ZMM03.",
                          "en": "Lead times not included (selected option): ZMM03 is not queried."},
    "log_zmm03_done": {"es": "Plazos de entrega obtenidos: {n} de {total} referencias.",
                       "en": "Lead times retrieved: {n} of {total} items."},
    "log_zmm03_missing": {"es": "Sin plazo de entrega en ZMM03 (quedarán en blanco): {refs}",
                          "en": "No lead time in ZMM03 (left blank): {refs}"},
    "err_no_deliveries": {"es": "El cliente no tiene entregas en el periodo indicado.",
                          "en": "The customer has no deliveries in the selected period."},
    "log_sf_open": {"es": "Abriendo Salesforce en Edge…", "en": "Opening Salesforce in Edge…"},
    "log_sf_login": {"es": "Sesión de Salesforce caducada: iniciando sesión con el SSO de B&R (complete el inicio de "
                           "sesión en Edge si se le pide)…",
                     "en": "Salesforce session expired: signing in with B&R SSO (complete the sign-in in Edge if "
                           "asked)…"},
    "log_sf_account": {"es": "Cuenta encontrada: {name}", "en": "Account found: {name}"},
    "log_sf_quote": {"es": "Oferta creada en Salesforce. Abriendo IQ…", "en": "Quote created in Salesforce. Opening IQ…"},
    "choose_pa_title": {"es": "Price Agreement", "en": "Price Agreement"},
    "choose_pa_text": {"es": "Seleccione el Price Agreement para la oferta:",
                       "en": "Select the Price Agreement for the quote:"},
    "choose_oem_title": {"es": "OEM Partner Business", "en": "OEM Partner Business"},
    "choose_oem_text": {"es": "Seleccione el OEM Partner Business para la oferta:",
                        "en": "Select the OEM Partner Business for the quote:"},
    "choose_account_title": {"es": "Cuenta de Salesforce", "en": "Salesforce account"},
    "choose_account_text": {"es": "Se han encontrado varias cuentas. Seleccione la correcta:",
                            "en": "Several accounts were found. Select the right one:"},
    "err_no_account": {"es": "No se encontró la cuenta {customer} en Salesforce.",
                       "en": "Account {customer} was not found in Salesforce."},
    "log_iq_wait": {"es": "Esperando a que IQ cargue la oferta (no use ratón ni teclado durante los pasos de IQ)…",
                    "en": "Waiting for IQ to load the quote (do not use mouse or keyboard during the IQ steps)…"},
    "log_iq_config": {"es": "Creando configuración en IQ…", "en": "Creating configuration in IQ…"},
    "log_iq_import": {"es": "Importando {n} referencias en IQ…", "en": "Importing {n} items into IQ…"},
    "log_iq_yes_all": {"es": "Aviso de IQ aceptado con «OK (all)»: {text}", "en": "IQ warning accepted with 'OK (all)': {text}"},
    "log_iq_manual": {"es": "IQ muestra un aviso que no se puede aceptar automáticamente: respóndalo en IQ para continuar.",
                      "en": "IQ shows a message that cannot be accepted automatically: answer it in IQ to continue."},
    "dev_start": {"es": "Empezar en el paso (depuración)", "en": "Start at step (debug)"},
    "dev_mode": {"es": "MODO DEPURACIÓN: se puede empezar en cualquier paso reutilizando la carpeta del trabajo.",
                 "en": "DEBUG MODE: you can start at any step reusing the job folder."},
    "log_resume": {"es": "Reanudando en «{step}» con los ficheros de {folder}",
                   "en": "Resuming at '{step}' with the files in {folder}"},
    "err_resume_missing": {"es": "Falta el fichero necesario para reanudar: {name}",
                           "en": "File needed to resume is missing: {name}"},
    "log_file": {"es": "Registro guardado en: {path}", "en": "Log saved to: {path}"},
    # recovery
    "err_title": {"es": "Se ha producido un problema", "en": "Something went wrong"},
    "err_text": {"es": "Paso: {step}\nError: {err}", "en": "Step: {step}\nError: {err}"},
    "err_manual_intro": {"es": "Puede reintentarlo o hacerlo usted manualmente y pulsar «Hecho, continuar»:",
                         "en": "You can retry, or do it yourself and press 'Done, continue':"},
    "btn_retry": {"es": "Reintentar", "en": "Retry"},
    "btn_manual": {"es": "Hecho, continuar", "en": "Done, continue"},
    "log_retry": {"es": "Reintentando «{step}»…", "en": "Retrying '{step}'…"},
    "log_manual_done": {"es": "Acción completada manualmente por el usuario: {action}.",
                        "en": "Action completed manually by the user: {action}."},
    "err_manual_file": {"es": "No se encuentra el fichero: {name}", "en": "File not found: {name}"},
    "err_iq_positions": {"es": "La exportación de IQ no tiene las posiciones esperadas (1.1.x): la lista no se "
                                "importó bajo B&R-Product.",
                         "en": "The IQ export does not have the expected positions (1.1.x): the list was not "
                               "imported under B&R-Product."},
    "action_sap_extract": {"es": "exportación VL06", "en": "VL06 export"},
    "action_sap_leadtime": {"es": "plazos de entrega ZMM03", "en": "ZMM03 lead times"},
    "action_sf_quote": {"es": "oferta en Salesforce", "en": "Salesforce quote"},
    "action_sf_open_iq": {"es": "abrir IQ", "en": "open IQ"},
    "action_iq_attach": {"es": "abrir IQ", "en": "open IQ"},
    "action_iq_name": {"es": "nombre de la oferta", "en": "quote name"},
    "action_iq_config": {"es": "configuración B&R-Product", "en": "B&R-Product configuration"},
    "action_iq_import_list": {"es": "importación de la lista de materiales", "en": "material list import"},
    "action_iq_calc": {"es": "cálculo de precios", "en": "price calculation"},
    "action_iq_export_file": {"es": "exportación de precios", "en": "price export"},
    "action_iq_save": {"es": "guardar y cerrar IQ", "en": "save and close IQ"},
    "manual_sap_extract": {
        "es": "En SAP: VL06 › List Outbound Deliveries (filtros de la tarifa) › Item View › Spreadsheet (XLSX) y "
              "guárdelo como:\n{path}",
        "en": "In SAP: VL06 › List Outbound Deliveries (price list filters) › Item View › Spreadsheet (XLSX) and "
              "save it as:\n{path}"},
    "manual_sap_leadtime": {
        "es": "Si pulsa «Hecho, continuar» la tarifa se genera sin plazos de entrega (columnas vacías), salvo que "
              "guarde antes un Excel con la referencia en la columna A y los días laborables en la columna B en:\n"
              "{path}",
        "en": "If you press 'Done, continue' the price list is built without lead times (empty columns), unless you "
              "first save an Excel file with the item in column A and the working days in column B as:\n{path}"},
    "manual_sf_quote": {
        "es": "En Salesforce: cuenta del cliente › Create Direct Quote (Quote Type «Price Information») › Create "
              "Quote › Open IQ. Pulse «Hecho» cuando IQ esté abierto con la oferta.",
        "en": "In Salesforce: customer account › Create Direct Quote (Quote Type 'Price Information') › Create "
              "Quote › Open IQ. Press 'Done' when IQ shows the quote."},
    "manual_sf_open_iq": {
        "es": "Pulse «Open IQ» en Salesforce y acepte el aviso de Edge. Pulse «Hecho» cuando IQ esté abierto.",
        "en": "Press 'Open IQ' in Salesforce and accept the Edge prompt. Press 'Done' when IQ is open."},
    "manual_iq_attach": {
        "es": "Espere a que IQ muestre la oferta (o ábrala desde Salesforce con «Edit IQ Quote») y pulse «Hecho».",
        "en": "Wait until IQ shows the quote (or open it from Salesforce with 'Edit IQ Quote') and press 'Done'."},
    "manual_iq_name": {
        "es": "En IQ › Basic info, escriba en «Quote»:\n{name}\ny pulse Tab.",
        "en": "In IQ › Basic info, type in 'Quote':\n{name}\nand press Tab."},
    "manual_iq_config": {
        "es": "En IQ › Configuration, pulse «Industry solution» y después «General configuration» (se crea "
              "B&R-Product).",
        "en": "In IQ › Configuration, click 'Industry solution' and then 'General configuration' (B&R-Product "
              "is created)."},
    "manual_iq_import": {
        "es": "La lista ({n} referencias) ya está en el portapapeles. En IQ › Configuration: clic derecho en "
              "«B&R-Product» › Import material list › clic en el cuadro › Ctrl+V › OK, y acepte los avisos con "
              "«OK (all)». Pulse «Hecho» cuando termine la importación.",
        "en": "The list ({n} items) is in the clipboard. In IQ › Configuration: right-click 'B&R-Product' › "
              "Import material list › click the box › Ctrl+V › OK, and accept the warnings with 'OK (all)'. "
              "Press 'Done' when the import has finished."},
    "manual_iq_calc": {
        "es": "Abra la pestaña «Calculation» de IQ y espere a que se calculen los precios.",
        "en": "Open the IQ 'Calculation' tab and wait for the prices to be calculated."},
    "manual_iq_export": {
        "es": "En IQ › Calculation: clic derecho en la tabla › Export to Excel. La app recogerá el fichero "
              "exportado al pulsar «Hecho».",
        "en": "In IQ › Calculation: right-click the table › Export to Excel. The app picks up the exported file "
              "when you press 'Done'."},
    "manual_iq_save": {
        "es": "En IQ: File › Save and Close (si pide campos obligatorios, rellénelos).",
        "en": "In IQ: File › Save and Close (fill in any mandatory fields it asks for)."},
    "log_file_skipped": {"es": "«{name}» está abierto en Excel; no se ha actualizado (no afecta a la tarifa).",
                         "en": "'{name}' is open in Excel; it was not updated (the price list is not affected)."},
    "log_iq_imported": {"es": "Importación completada.", "en": "Import completed."},
    "log_iq_calc": {"es": "Calculando precios en IQ…", "en": "Calculating prices in IQ…"},
    "log_export_current": {"es": "Exportando con los precios actuales (sin revisión).",
                           "en": "Exporting with the current prices (no review)."},
    "log_review_wait": {"es": "Esperando a que revise los precios en IQ › Calculation y pulse «Continuar»…",
                        "en": "Waiting for you to review the prices in IQ › Calculation and press 'Continue'…"},
    "confirm_title": {"es": "Revisión de precios", "en": "Price review"},
    "confirm_text": {"es": "Revise los precios actuales en IQ (pestaña Calculation) y modifíquelos si es necesario.\n\n"
                           "Cuando termine, pulse «Continuar» para exportar a Excel y generar la tarifa.",
                     "en": "Review the current prices in IQ (Calculation tab) and adjust them if necessary.\n\n"
                           "When you are done, press 'Continue' to export to Excel and build the price list."},
    "log_iq_exported": {"es": "Precios exportados desde IQ: {name}", "en": "Prices exported from IQ: {name}"},
    "log_iq_saved": {"es": "Oferta guardada en IQ y cerrada.", "en": "Quote saved in IQ and closed."},
    "log_pricelist": {"es": "Tarifa generada: {name} ({n} referencias).", "en": "Price list generated: {name} ({n} items)."},
    "err_file_locked": {"es": "No se puede escribir «{name}». Ciérrelo en Excel y vuelva a intentarlo.",
                        "en": "Cannot write '{name}'. Close it in Excel and try again."},
    # documents
    "doc_prefix": {"es": "Tarifa", "en": "Pricelist"},
    "doc_aux_folder": {"es": "Archivos auxiliares", "en": "Auxiliary files"},
    "doc_title": {"es": "Tarifa de precios", "en": "Price list"},
    "doc_title_consumption": {"es": "Tarifa de consumo", "en": "Consumption price list"},
    "doc_customer": {"es": "Cliente", "en": "Customer"},
    "doc_date": {"es": "Fecha", "en": "Date"},
    "doc_currency": {"es": "Moneda", "en": "Currency"},
    "doc_period": {"es": "Periodo", "en": "Period"},
    "doc_sheet": {"es": "Tarifa", "en": "Pricelist"},
    "col_ref": {"es": "Referencia", "en": "Item"},
    "col_desc": {"es": "Descripción", "en": "Description"},
    "col_units": {"es": "Unidades", "en": "Units"},
    "col_price": {"es": "Precio unitario (€)", "en": "Unit price (€)"},
    "col_total": {"es": "Precio total (€)", "en": "Total price (€)"},
    "col_lead_days": {"es": "Plazo de entrega (días laborables)", "en": "Lead time (working days)"},
    "col_lead_weeks": {"es": "Plazo de entrega (semanas)", "en": "Lead time (weeks)"},
    "row_total": {"es": "TOTAL", "en": "TOTAL"},
    "doc_note": {"es": "Precios unitarios netos en EUR, IVA no incluido. Tarifa sujeta a las condiciones generales "
                       "de venta de B&R.",
                 "en": "Net unit prices in EUR, VAT not included. Subject to B&R general terms and conditions of sale."},
    "doc_note_consumption": {"es": "Unidades compradas en el periodo indicado. Importes calculados con los precios "
                                   "unitarios actuales.",
                             "en": "Units purchased in the stated period. Amounts calculated with current unit prices."},
    "doc_note_leadtime": {"es": "Plazos de entrega estándar orientativos (1 semana = 5 días laborables), sujetos a "
                                "confirmación en cada pedido.",
                          "en": "Indicative standard lead times (1 week = 5 working days), subject to confirmation "
                                "on each order."},
    "doc_page": {"es": "Página &P de &N", "en": "Page &P of &N"},
    "consumption_sheet_summary": {"es": "Resumen", "en": "Summary"},
    "consumption_sheet_data": {"es": "Datos SAP", "en": "SAP data"},
    "consumption_units": {"es": "Unidades", "en": "Units"},
    "consumption_ref": {"es": "Referencia B&R", "en": "B&R item"},
}


def tr(lang: str, key: str, **kwargs) -> str:
    entry = _STRINGS[key]
    text = entry.get(lang) or entry[DEFAULT_LANG]
    return text.format(**kwargs) if kwargs else text
