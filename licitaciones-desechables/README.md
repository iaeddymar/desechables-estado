# Agente de compras de desechables · cómo usarlo

Busca en Mercado Público las compras del Estado de artículos desechables (vasos, platos, cubiertos, envases, servilletas, papel higiénico, toallas, bolsas, guantes), las ordena por prioridad, calcula el precio y prepara la cotización. **El envío lo haces tú**: el agente nunca entra a la cuenta ni envía nada.

Está adaptado de un agente de licitaciones de salud que armó Guillermo Durán. Este negocio es de Eddy como persona natural, con su propio RUT.

## Qué se reusó y qué cambió

| Pieza | Estado |
|---|---|
| `scripts/radar.py` (búsqueda por API o Excel, prioridad, informe, registro) | Igual que el de Guillermo; solo cambian los textos |
| `scripts/categorias.json` (qué busca y qué descarta) | **Nuevo**, para desechables |
| `conocimiento/api.md` y `requisitos.md` | Iguales (son de ChileCompra), con una sección de productos |
| `conocimiento/que-buscar.md` | **Nuevo**: sin datos todavía; hay que medir |
| `empresa/empresa.md` y `costos.md` | **Nuevos**, por llenar |
| `plantillas/` | Adaptadas a productos: ficha, detalle de cotización, carta, lista de revisión y calculadora (costo + despacho + margen) |
| `pruebas/prueba_radar.py` | Adaptada; corre sin internet |

## Instalarlo

**Opción 1 · En el proyecto de Claude "Desechables para el Estado"**: sube esta carpeta comprimida como skill (Configuración → Capacidades → Skills) o sube sus archivos al proyecto. Ten activada la ejecución de código. Luego: «corre el radar de desechables».

**Opción 2 · Claude Code en tu computador (Windows)**:
1. Copia la carpeta `licitaciones-desechables` dentro de `C:\Users\<tu usuario>\.claude\skills\`.
2. Guarda el ticket en la terminal (PowerShell), no en un archivo: `setx MP_TICKET "tu-ticket"` y abre una terminal nueva.
3. Abre Claude Code y escribe: «corre el radar de desechables».

## El ticket de la API (gratis)

En https://www.chilecompra.cl/api/ → «Pide tu ticket» → ClaveÚnica → formulario. Llega al correo (revisa spam). Es personal: sirve el mismo que uses para otros radares, pero ojo con la cuota diaria si corres varios.

**Sin ticket también funciona:** descarga el Excel de Compra Ágil desde https://buscador.mercadopublico.cl (Región Metropolitana, últimos 3 días) y súbelo diciendo «revisa este Excel con el radar de desechables».

## Antes de la primera cotización

- Llenar `empresa/empresa.md` y `empresa/costos.md`.
- Tener RUT de primera categoría (persona natural con giro, EIRL o SpA), factura electrónica y estar «hábil» en el Registro de Proveedores. Con boletas de honorarios no se puede competir en la primera convocatoria de Compra Ágil.

## El día a día

| Cuándo | Qué le dices |
|---|---|
| Cada mañana | «Corre el radar de desechables» |
| Si hay una alta | «Revisa la ficha de la compra 1234-56-COT26» |
| Si sale en verde | «Prepara la cotización de la 1234-56-COT26» |
| Después de enviar | Doble clic en `cotizada.bat`: código y precio con IVA |
| Los viernes | «Resume la semana» |

Comprueba que todo funciona: `python pruebas/prueba_radar.py`, y lo mismo con `prueba_sistema`, `prueba_historico`, `prueba_objetivo` y `prueba_avisar`.

## Sistema de loops (nuevo, 15-dic-2026)

- `STATE.json`, `CATALOGO_COSTOS.csv`, `SHADOW_LOG.jsonl` y `HUMAN_QUEUE.md` están en esta carpeta.
- El radar ahora mira RM, Valparaíso y O'Higgins, descarta compras bajo $100.000, sube a hospitales y jardines y marca al Hospital Gustavo Fricke como prioritario.
- `scripts/sistema.py` calza el material que pide la compra (Ley de plásticos solo si la base la exige), agrupa por ruta (RM, Costa, Sur), calcula el flete por caja según tramos de peso y calcula el precio con margen mínimo de 25%.
- Lo que te toca hacer a ti está en `HUMAN_QUEUE.md`.

## Ojo: la copia buena está en el computador de Eddy

Desde el 15-dic-2026 el agente corre en `Documentos\Desechables Estado\licitaciones-desechables` (con git; commit 5df53a3). Esa copia tiene arreglos que esta no: reintento ante el límite de velocidad (429), campos reales de la API v2 (`id_orden_compra` suelto, `rut` como código de organismo), ~25 descartes de insumos médicos, pañuelos y aseo bien clasificados, y lectura de órdenes de compra v1. Antes de cambiar el código, partir de esa copia.

## Caja y tiers (16-dic-2026)

- `scripts/cashflow_guard.py estado` muestra el capital comprometido sobre el tope de $30.000.000 y los retornos esperados; `probar 1200000 "Hospital X"` dice si cabe una oferta nueva.
- **Confirmar stock antes de aprobar:** `sistema.py cotizar CÓDIGO` deja un mensaje por proveedor en `trabajo/ofertas/CÓDIGO/confirmar-stock.md`. Lo envías tú. Con su respuesta escrita: `sistema.py stock CÓDIGO --proveedor "X" --si --nota "WhatsApp 10:15"` (`--no` en vez de `--si` si dijo que no). `aprobar` se bloquea hasta que confirmen todos, y la confirmación vence a las 24 horas o si cambian los productos, las cantidades o el precio. Si el proveedor da otro plazo por escrito, agrega `--vigencia-horas 72` (máximo 168).
- `CASHFLOW_LEDGER.csv` es el libro de caja. `sistema.py aprobar` agrega la oferta como «En_Evaluacion»; los cambios a Adjudicada, Facturada y Pagada se anotan a mano (o se le piden al agente).
- Compras de $1.500.000 a $5.000.000 son Tier 2: margen mínimo 20% con flete dedicado, y la aprobación pasa por `HUMAN_QUEUE.md`.
- El radar ahora mira también licitaciones L1 (`--sin-l1` para saltarlas) y descarta lo que pase de $5.000.000.
- Después de actualizar el código, correr una vez `python scripts/migrar_state.py`.

## Base histórica y precio objetivo (16-dic-2026)

- `scripts/historico.py` descarga los datos abiertos mensuales de ChileCompra (COT de Compra Ágil con todas las ofertas, OC y licitaciones) y guarda **todos los rubros** de RM, Valparaíso y O'Higgins en `trabajo/historico/historico.db` (no va a git).
- **Corre solo y sin Claude:** la tarea de Windows «Radar desechables diario» termina con `historico.py actualizar`, que baja lo que ChileCompra publicó o volvió a publicar y guarda las compras abiertas de todos los rubros que ve el radar, con la ficha de las de $100.000 o más que no son servicios ni insumos clínicos (hasta 60 minutos por día, porque la API es lenta). Las órdenes de compra se republican a diario; las ofertas de Compra Ágil salen una vez al mes, al comenzar el mes siguiente.
- **Consultar sin Claude:** doble clic en `consultar.bat` y escribir un producto («llave lavamanos sensor») o el código de una compra («976-70-COT26»). Muestra lo que pagó el Estado, los oferentes y la probabilidad de ganar a cada precio.
- La probabilidad es la proporción de ofertas a un precio parecido (en % del presupuesto) que ganaron, en compras parecidas y con un número similar de oferentes. No mira fichas técnicas, plazos ni reputación.
- **Aviso de otros productos:** `avisar.py` manda por Telegram, en cada pasada, hasta 8 compras de otros rubros con 4 oferentes esperados o menos y 30% o más de probabilidad ofertando al 85% del presupuesto. Deja fuera servicios, insumos clínicos y lo que no se puede revender (`NO_REVENDE` en `historico.py`), y no repite compras. `python scripts/avisar.py 0 --sin-enviar` lo muestra sin mandarlo.
- Montos: ofertas y presupuestos de Compra Ágil van con IVA; los precios unitarios de órdenes de compra son netos.
- `ENSAYOS.csv` guarda las cotizaciones de práctica; aparecen al consultar esa compra.
- Otras consultas: `rubros` (productos con menos oferentes), `organismo`, `producto`, `proveedor`, `competencia`, `compra CÓDIGO`, `seguimiento`, `resumen`. `diario.bat` corre `seguimiento` cada día.
- `scripts/objetivo.py`: oferentes esperados (base histórica → tabla del playbook → segmento), precio objetivo, piso de margen, precio sugerido y puntaje 0-100. Se ve en el borrador de cotización y en el informe del radar.

## Cuatro pasadas al día (22-dic-2026)

- **Horario:** 8:00 (tarea «Radar desechables diario», también al encender o despertar el PC) y 11:00, 14:30 y 17:30 (tarea «Radar desechables pasadas»), todos los días. `crear_tarea_diaria.bat` las vuelve a crear. Con el PC apagado no corre; al volver mira los 7 días anteriores (hasta 10 si estuvo más tiempo apagado).
- **Telegram solo si hay algo nuevo.** A las 8:00 va todo lo abierto; en las otras pasadas, solo lo nuevo. Lo avisado queda en la tabla `avisadas`.
- **Orden:** ganancia esperada = probabilidad de ganar × utilidad neta. Si cotizamos la compra completa usa nuestro precio y costo del modo sombra; si no, supone ofertar al 85% del presupuesto con 25% de margen. Sin compras parecidas, o con insumos clínicos, no hay estimación y van al final.
- **Presupuesto:** viene con IVA y nuestro precio es neto; ahora se compara precio + IVA (con flete). Las que se pasan salen del aviso y quedan listadas al final del informe.
- **Sinónimos y descripción:** los sinónimos están en `scripts/categorias.json`. Si el título es vago («insumos de cafetería») se lee la ficha: con la mitad o más de productos nuestros se avisa; con menos parte con prioridad baja.
- **Cotizaciones enviadas:** `cotizada.bat` las guarda en `COTIZACIONES_ENVIADAS.csv` y Telegram avisa si esa compra pasa a segundo llamado o se publica de nuevo con otro código (durante 30 días).
- **0 o 1 cotización:** en primer llamado Mercado Público muestra 0 hasta el cierre, así que el número solo sirve en segundo llamado. Se avisan una vez (hasta 8 por pasada) las que pasaron a segundo llamado con 0 o 1; las de otros rubros, con el mismo filtro de siempre (4 oferentes o menos, 30% o más). Por eso el radar mira 7 días hacia atrás.
