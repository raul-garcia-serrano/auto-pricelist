# Auto-Pricelist

> **Estado: beta (0.x)** – en pruebas, pendiente de validar con más usuarios.
> Descarga: [última versión](https://github.com/raul-garcia-serrano/auto-pricelist/releases/latest)

Aplicación de escritorio para Windows que genera automáticamente la **tarifa de precios de un cliente de B&R** a partir
de las referencias que ha comprado en un periodo. Todo el trabajo entre SAP, Salesforce, IQ y Excel se hace
**en unos 4 minutos y sin intervención**: se introduce el cliente y el periodo, se pulsa un botón y se obtiene un Excel
con la imagen de B&R, listo para enviar al cliente.

![Ventana principal durante un proceso](docs/img/01-proceso.png)

## Contenido
- [Qué hace](#qué-hace)
- [Cómo se usa](#cómo-se-usa)
- [La tarifa generada](#la-tarifa-generada)
- [Si algo falla](#si-algo-falla)
- [Ficheros que genera](#ficheros-que-genera)
- [Requisitos e instalación](#requisitos-e-instalación)
- [Preguntas frecuentes](#preguntas-frecuentes)
- [Desarrollo](#desarrollo)

## Qué hace

```mermaid
flowchart LR
    A[SAP VL06<br/>entregas del cliente] --> B[Análisis<br/>unidades por referencia]
    B --> C[SAP ZMM03<br/>plazos de entrega]
    C --> D[Salesforce<br/>Direct Quote]
    D --> E[IQ<br/>importar y calcular precios]
    E --> F[Excel<br/>tarifa final]
```

| # | Paso | Qué hace la aplicación |
|---|---|---|
| 1 | **Conexión a SAP** | Se conecta a la sesión de SAP GUI que ya tiene abierta el usuario. |
| 2 | **Extracción VL06** | *List Outbound Deliveries* del cliente (Sold-To) en el periodo indicado, vista por posición, exportada a Excel. |
| 3 | **Análisis de consumos** | Suma las unidades entregadas por referencia. **Descarta los subartículos internos de equipos configurados** (ver más abajo). |
| 4 | **Plazos de entrega** | Consulta en **ZMM03**, en una sola ejecución, el plazo de entrega estándar de todas las referencias (opcional). |
| 5 | **Oferta en Salesforce** | Abre la cuenta del cliente, crea una *Direct Quote* de tipo *Price Information* y abre IQ. |
| 6 | **Importación en IQ** | Pone nombre a la oferta, crea la configuración *B&R-Product* e importa la lista de materiales. |
| 7 | **Precios en IQ** | Calcula los precios. Opcionalmente se detiene para que el usuario los revise o ajuste. |
| 8 | **Exportación y cierre de IQ** | Exporta los precios a Excel, guarda la oferta y cierra IQ (la oferta queda en Salesforce). |
| 9 | **Tarifa final** | Genera el Excel para el cliente, **sin datos internos** (descuentos, precios mínimos, márgenes…). |

### Subartículos de equipos configurados
Un equipo configurado (p. ej. un Power Panel `5QBC…`) aparece en SAP como una **cabecera** (categoría de posición
`ZM1H`, con el precio) y varios **componentes internos** (`ZM1U`, sin precio). El cliente compra el equipo, no sus
componentes, así que las líneas `ZM1U` **no se incluyen** en la tarifa. Si un componente se ha vendido además **suelto
como repuesto**, sí aparece, contando **solo las unidades vendidas sueltas**. El registro indica cuántas líneas y
referencias se han descartado.

## Cómo se usa

1. Abra **SAP GUI** e inicie sesión (Salesforce e IQ se abren solos).
2. Abra **Auto-Pricelist** y rellene el formulario:

   | Campo | Opciones |
   |---|---|
   | **Código de cliente** | Número de cliente SAP (*Sold-To*). Se usa en SAP y para buscar la cuenta en Salesforce. |
   | **Periodo** | Fechas de salida de mercancía a analizar (por defecto, el último año). |
   | **Tipo de tarifa** | **Unitaria**: precio por referencia, orden alfabético. **De consumo**: añade unidades compradas e importe total, ordenada por facturación. |
   | **Precios de IQ** | **Exportar con precios actuales** (todo automático) o **Revisar antes de exportar** (pausa en IQ › Calculation hasta pulsar «Continuar»). |
   | **Plazos de entrega** | **Incluir** (columnas en días laborables y semanas) o **Sin plazos** (no se consulta ZMM03). |
   | **Carpeta de salida** | Dónde se guarda la tarifa. Se recuerda la última usada. |

3. Pulse **Generar tarifa**. Siga el avance en el panel *Progreso*.
   **Mientras la app trabaja en IQ (2–3 min) no use el ratón ni el teclado**: la app los necesita para escribir en IQ.
4. Si hace falta una decisión (varias cuentas, *Price Agreement*, *OEM Partner*…), aparece una ventana para elegir.
5. Al terminar, la pestaña **Datos obtenidos** muestra el resumen y la tabla de la tarifa, con buscador y botón para
   abrir el Excel.

![Pestaña de resultados](docs/img/02-resultados.png)

### Guía interactiva
La primera vez que se abre la aplicación aparece una **guía paso a paso** que resalta cada control y explica para qué
sirve. Se puede repetir en cualquier momento con el botón **? Ayuda**. Se navega con los botones o con las flechas del
teclado; Esc la cierra.

![Guía interactiva](docs/img/03-guia.png)

### Idioma y tema
- **English / Español**: cambia la interfaz **y el idioma de la tarifa generada** (títulos, columnas, notas y nombres de
  fichero). Por defecto inglés (también la guía de la primera ejecución); la elección se recuerda.
- **Tema claro / oscuro**, con contraste adecuado en ambos (incluidas las ventanas emergentes).

![Tema oscuro en inglés](docs/img/04-modo-oscuro-en.png)

## La tarifa generada

![Tarifa de consumo en Excel](docs/img/06-tarifa-excel.png)

| Tipo | Columnas | Orden |
|---|---|---|
| Unitaria | Referencia · Descripción · Precio unitario · Plazo (días laborables) · Plazo (semanas) | Alfabético |
| De consumo | Referencia · Descripción · Unidades · Precio unitario · Precio total · Plazos + fila **TOTAL** | Mayor facturación primero |

- Cabecera con el logo de B&R, cliente, fecha, moneda y (en la de consumo) el periodo analizado.
- **Precios**: precio de venta (*SP*) calculado por IQ con las condiciones del cliente. Las referencias con precio 0 €
  se excluyen.
- **Plazos de entrega**: valor estándar de SAP en días laborables y su equivalente en semanas (días / 5). Si ZMM03 no
  devuelve una referencia, queda en blanco. Nota al pie: plazos orientativos sujetos a confirmación.
- Preparada para imprimir (A4, ajustada al ancho, cabecera repetida en cada página), con filtros y paneles inmovilizados.

## Si algo falla
Ningún error obliga a empezar de cero. Si un paso falla, la aplicación muestra qué ha pasado y permite:
- **Reintentar** el paso.
- **Hecho, continuar**: hacerlo a mano siguiendo las instrucciones que se muestran (p. ej. la lista de materiales ya
  queda copiada en el portapapeles para pegarla en IQ) y seguir desde ese punto.
- **Cancelar proceso**.

![Ventana de recuperación de errores](docs/img/05-recuperacion.png)

Cada ejecución guarda un registro en `%LOCALAPPDATA%\B&R Industrial Automation\Auto-Pricelist\logs`.
El acceso **«Auto-Pricelist (depuración)»** permite además empezar en cualquier paso reutilizando los ficheros de una
ejecución anterior.

## Ficheros que genera
```
<carpeta de salida>\Tarifa_<cliente>_<desde>-<hasta>\
    Tarifa <Nombre cliente> <cliente>.xlsx        ← tarifa para el cliente
    Archivos auxiliares\
        SAP_VL06_<cliente>.xlsx                    export de entregas de SAP
        Resumen_<cliente>.xlsx                     unidades por referencia + datos de SAP
        SAP_ZMM03_<cliente>.xlsx                   plazos de entrega
        IQ_import_<cliente>.txt                    lista importada en IQ
        IQ_<cliente>.xlsx                          export de precios de IQ (datos internos: no enviar)
```
En inglés: `Pricelist_…` y `Auxiliary files`.

## Requisitos e instalación

**Requisitos**
- Windows 10/11.
- **SAP GUI** abierto con sesión iniciada y *SAP GUI Scripting* habilitado (la app desactiva los avisos de scripting
  del usuario).
- **Microsoft Edge** y acceso a Salesforce con el SSO de B&R.
- **CAMOS/IQ** instalado y conexión a la red de B&R (VPN).
- Excel.

**Instalación**
1. Descargue `Auto-Pricelist-Setup-<versión>.exe` de la
   [última versión](https://github.com/raul-garcia-serrano/auto-pricelist/releases/latest).
2. Ejecútelo. Si Windows SmartScreen avisa (el instalador no está firmado): *Más información › Ejecutar de todas formas*.

Se instala **por usuario, sin permisos de administrador** (`%LOCALAPPDATA%\Programs\Auto-Pricelist`), con accesos en
el menú Inicio («Auto-Pricelist» y «Auto-Pricelist (depuración)»), acceso opcional en el escritorio y desinstalación
desde *Configuración › Aplicaciones*. Para actualizar basta con instalar la versión nueva encima.

## Preguntas frecuentes

**¿Cuánto tarda?** Unos 4 minutos para un cliente de ~75 referencias; la mayor parte es el trabajo en IQ.

**¿Puedo usar el ordenador mientras tanto?** Durante los pasos de SAP y Salesforce, sí. Durante los de IQ (2–3 min),
no: la app usa el ratón y el teclado para escribir en IQ.

**¿Qué queda en Salesforce?** Una *Direct Quote* de tipo *Price Information* en la cuenta del cliente, con la oferta
de IQ guardada («PriceList <nombre del cliente> <fecha>»).

**¿Funciona con varias pantallas o con el portátil solo?** La app detecta la escala de cada pantalla. Está validada
con portátil al 125 % + monitor externo al 100 %. La ventana cabe sin desplazamiento en un portátil al 125 %.

**¿Puedo revisar o cambiar precios antes de que se genere la tarifa?** Sí: elija *Revisar antes de exportar*. La app
se detiene en IQ › Calculation hasta que pulse «Continuar».

**Salesforce pide iniciar sesión.** La app pulsa el botón de SSO de B&R automáticamente; si se pide algo más
(p. ej. MFA), complételo en la ventana de Edge y el proceso continúa.

## Desarrollo

### Entorno
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```
- **Doble clic en `Auto-Pricelist.bat`** (la primera vez prepara el entorno automáticamente).
- **`Auto-Pricelist (depuracion).bat`**: consola visible y selector «Empezar en el paso».

```powershell
.\.venv\Scripts\python -m auto_pricelist          # modo real
.\.venv\Scripts\python -m auto_pricelist --dev    # modo depuración (empezar en cualquier paso)
.\.venv\Scripts\python -m auto_pricelist --demo   # simula los pasos (para revisar la interfaz)
.\.venv\Scripts\python -m auto_pricelist --tour   # abre la guía interactiva al arrancar
```

### Generar el instalador
```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```
Requiere [Inno Setup](https://jrsoftware.org/isinfo.php) 6/7 (instalable por usuario). El script crea un entorno de
compilación en `%LOCALAPPDATA%\Auto-Pricelist-build` (fuera de OneDrive: compilar en carpetas sincronizadas es muy
lento), empaqueta con PyInstaller, ejecuta un autotest del exe empaquetado (`Auto-Pricelist.exe --selftest`: importa
todos los módulos y genera ambos tipos de tarifa; si falta alguna dependencia en el paquete, la compilación se
detiene) y genera `dist\installer\Auto-Pricelist-Setup-<versión>.exe`. Toda dependencia usada en ejecución debe
figurar en `requirements.txt` (p. ej. Pillow, que openpyxl necesita para insertar el logo).

**Publicar una versión:** subir `APP_VERSION` en `auto_pricelist/__init__.py`, compilar, hacer commit/push y en GitHub ›
*Releases › Draft a new release* crear la etiqueta `v<versión>` y adjuntar el `.exe` de `dist\installer`
(los binarios no se suben al repositorio; `dist/` está en `.gitignore`).

**Capturas del README:** `.\.venv\Scripts\python tools\readme_screenshots.py` las regenera en `docs/img` a partir del
modo demo, con datos ficticios (requiere Excel para la imagen de la tarifa).

### Estructura
```
auto_pricelist/
    app.py          interfaz (PySide6) y ejecución en segundo plano
    pipeline.py     pasos del proceso y recuperación de errores
    sap.py          SAP GUI Scripting (VL06, ZMM03)
    analysis.py     análisis de consumos (incl. filtro de subartículos)
    browser.py      Edge controlado por CDP
    salesforce.py   automatización de Salesforce (Playwright)
    iq.py           automatización de CAMOS/IQ (pywinauto)
    pricelist.py    Excel de tarifa final
    tour.py         guía interactiva
    theme.py        temas claro/oscuro
    i18n.py         textos ES/EN
    config.py       constantes (organización de ventas, categorías de subartículo…)
    assets/         logo B&R e icono de la aplicación
packaging/          PyInstaller + Inno Setup + build.ps1
tools/              utilidades de desarrollo (capturas del README)
docs/img/           capturas del README
style-references/   guía de estilo (colores, logo)
```

### Documentación
- [ESPECIFICACIONES.md](./ESPECIFICACIONES.md): especificación técnica detallada (IDs de SAP, selectores de
  Salesforce, comandos de IQ, formato de los Excel…).
- [PLAN.md](./PLAN.md): plan de desarrollo y estado de cada paso.
- [Instrucciones-iniciales.md](./Instrucciones-iniciales.md): requisitos originales.
