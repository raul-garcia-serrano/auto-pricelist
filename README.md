# Auto-Pricelist

> **Estado: beta (0.x)** – en pruebas, pendiente de validar con más usuarios.

Aplicación de escritorio para Windows que genera automáticamente la **tarifa de precios de un cliente de B&R**
a partir de las referencias que ha comprado en un periodo:

1. **SAP** (VL06 › List Outbound Deliveries): extrae las entregas del cliente y las exporta a Excel.
2. **Análisis**: agrupa las unidades consumidas por referencia.
3. **SAP** (ZMM03): consulta de golpe el plazo de entrega estándar (días laborables) de todas las referencias.
4. **Salesforce**: crea una *Direct Quote* (Price Information) en la cuenta del cliente y abre **IQ**.
5. **IQ (CAMOS)**: crea la configuración, importa la lista de materiales, calcula precios, exporta y guarda la oferta.
6. **Tarifa final**: Excel con el logo de B&R, Referencia, Descripción, Precio de venta y plazo de entrega
   (días laborables y semanas), sin descuentos, precios mínimos ni otros datos internos.

Interfaz en **español / inglés** y dos tipos de tarifa:

| Tipo | Contenido | Orden |
|---|---|---|
| Unitaria | Referencia · Descripción · Precio unitario · Plazo (días lab.) · Plazo (semanas) | Alfabético |
| De consumo | Referencia · Descripción · Unidades · Precio unitario · Precio total · Plazo (días lab.) · Plazo (semanas) + TOTAL | Mayor facturación primero |

## Requisitos
- Windows 10/11, Python 3.12+.
- **SAP GUI** abierto con sesión iniciada y *SAP GUI Scripting* habilitado.
- **Microsoft Edge** y acceso a Salesforce (SSO corporativo).
- **CAMOS/IQ** instalado y conexión a la red de B&R (VPN).
- Excel (lo usan SAP e IQ para abrir sus exportaciones).

## Instalación (usuarios)
Descargar `Auto-Pricelist-Setup-<versión>.exe` de la última versión en
[Releases](https://github.com/raul-garcia-serrano/auto-pricelist/releases/latest) y ejecutarlo
(si SmartScreen avisa, el instalador no está firmado: *Más información › Ejecutar de todas formas*). Se instala **por usuario, sin permisos de administrador**
(`%LOCALAPPDATA%\Programs\Auto-Pricelist`), con accesos en el menú Inicio («Auto-Pricelist» y «Auto-Pricelist
(depuración)»), escritorio opcional y desinstalación desde *Configuración › Aplicaciones*.

## Generar el instalador (desarrollo)
```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```
Requiere [Inno Setup](https://jrsoftware.org/isinfo.php) 6/7 (instalable por usuario). El script crea un entorno de
compilación en `%LOCALAPPDATA%\Auto-Pricelist-build` (fuera de OneDrive: compilar en carpetas sincronizadas es muy
lento), empaqueta con PyInstaller, ejecuta un autotest del exe empaquetado (`Auto-Pricelist.exe --selftest`: importa todos
los módulos y genera ambos tipos de tarifa; si falta alguna dependencia en el paquete, la compilación se detiene) y
genera `dist\installer\Auto-Pricelist-Setup-<versión>.exe`. Toda dependencia usada en ejecución debe figurar en
`requirements.txt` (p. ej. Pillow, que openpyxl necesita para insertar el logo).
La versión se toma de `APP_VERSION` en `auto_pricelist/__init__.py`.

**Publicar una versión:** subir `APP_VERSION`, compilar, hacer commit/push y en GitHub ›
*Releases › Draft a new release* crear la etiqueta `v<versión>` y adjuntar el `.exe` de `dist\installer`
(los binarios no se suben al repositorio; `dist/` está en `.gitignore`).

## Instalación (desarrollo)
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## Uso
- **Doble clic en `Auto-Pricelist.bat`** (la primera vez prepara el entorno automáticamente).
- **`Auto-Pricelist (depuracion).bat`**: consola visible y selector «Empezar en el paso» para repetir solo una parte
  del proceso. Registros en `%LOCALAPPDATA%\B&R Industrial Automation\Auto-Pricelist\logs`.

O desde un terminal:
```powershell
.\.venv\Scripts\python -m auto_pricelist          # modo real
.\.venv\Scripts\python -m auto_pricelist --dev    # modo depuración
.\.venv\Scripts\python -m auto_pricelist --demo   # simula los pasos (para revisar la interfaz)
```
Introduzca el código de cliente (Sold-To), el periodo, el tipo de tarifa, si quiere revisar precios e incluir plazos
de entrega, y la carpeta de salida, y pulse **Generar tarifa**. Durante los pasos de IQ (2–3 min) no use el ratón ni
el teclado.

**Guía de uso:** la primera vez que se abre la app aparece una guía interactiva paso a paso (en el idioma
seleccionado). Se puede volver a ver en cualquier momento con el botón **? Ayuda** de la cabecera
(o con `--tour`).

Resultado:
```
<carpeta salida>\Tarifa_<cliente>_<desde>-<hasta>\
    Tarifa <Nombre cliente> <cliente>.xlsx
    Archivos auxiliares\   (export SAP, resumen de consumos, export IQ…)
```

## Documentación
- [ESPECIFICACIONES.md](./ESPECIFICACIONES.md): especificación técnica detallada (IDs de SAP, selectores de
  Salesforce, comandos de IQ, formato de los Excel…).
- [PLAN.md](./PLAN.md): plan de desarrollo y estado de cada paso.
- [Instrucciones-iniciales.md](./Instrucciones-iniciales.md): requisitos originales.

## Estructura
```
auto_pricelist/
    app.py          interfaz (PySide6) y ejecución en segundo plano
    pipeline.py     pasos del proceso
    sap.py          SAP GUI Scripting
    analysis.py     análisis de consumos
    browser.py      Edge controlado por CDP
    salesforce.py   automatización de Salesforce (Playwright)
    iq.py           automatización de CAMOS/IQ (pywinauto)
    pricelist.py    Excel de tarifa final
    i18n.py         textos ES/EN
    assets/         logo B&R e icono de la aplicación (app-icon.svg / .ico)
style-references/   guía de estilo (colores, logo)
```
