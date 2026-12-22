# Desechables para el Estado

Proyecto de Eddy para vender al Estado de Chile por Mercado Público (Compra Ágil y licitaciones chicas, L1). Partió con desechables (vasos, platos, cubiertos, papel) y desde el 22-dic-2026 mira también cualquier producto fácil de comprar y revender. Foco: Región Metropolitana, Valparaíso y O'Higgins; hospitales y jardines infantiles.

Este README es para otra IA o persona que llega sin contexto. Copia del proyecto al 22-dic-2026.

## Por dónde empezar

1. `licitaciones-desechables/SKILL.md`: instrucciones y reglas del agente.
2. `licitaciones-desechables/README.md`: cómo corre cada día y qué hace cada script.
3. `playbook/README.md`: cómo se gana una Compra Ágil, con datos reales.
4. `licitaciones-desechables/conocimiento/que-buscar.md`: lecciones, en especial la de los presupuestos de relleno.

## Estructura

| Carpeta | Qué hay |
|---|---|
| `licitaciones-desechables/` | El sistema en uso |
| `· scripts/radar.py` | Busca compras en la API y las prioriza |
| `· scripts/sistema.py` | Calza productos con el catálogo, calcula flete y precio, arma borradores |
| `· scripts/historico.py` | Base SQLite con datos abiertos de ChileCompra: quién compró, a quién y a cuánto |
| `· scripts/objetivo.py` | Puntaje 0-100 y precio objetivo |
| `· scripts/analisis.py` | Resumen diario y costo máximo para ganar |
| `· scripts/avisar.py` | Avisos por Telegram |
| `· scripts/cashflow_guard.py` | Tope de capital comprometido |
| `· CATALOGO_COSTOS.csv`, `STATE.json` | Costos por producto y parámetros |
| `· pruebas/` | Pruebas sin internet |
| `· informes/`, `trabajo/informes/` | Análisis de proveedores, precios y márgenes |
| `· pendiente-integrar/` | Código que falta unir (ver abajo) |
| `playbook/` | Reglas, plazos, checklist y patrones de ganadores |
| `research/` | Búsqueda de otros nichos, con su propio `LEEME.md` |
| `buscador/` | Primera versión, reemplazada por `radar.py`. Solo referencia |

## Reglas que no se rompen

- La IA no entra a Mercado Público, no envía cotizaciones, no acepta órdenes de compra y no escribe a proveedores sin el sí de Eddy.
- No se inventan precios, stock, plazos ni experiencia. Lo que dice «supuesto» es supuesto.
- Precio ≥ (costo + flete) × 1,25 bajo $1.500.000, y × 1,20 entre $1.500.000 y $5.000.000. Nada bajo $100.000.
- El presupuesto de Mercado Público viene **con IVA**; los costos del catálogo son **netos**.
- Un presupuesto redondo que se repite es relleno: mirar lo que ganó antes, no el presupuesto.
- El material (plástico, papel, madera) lo decide cada compra y sus bases.
- Antes de cotizar, el proveedor confirma stock y precio por escrito.

## Cómo probarlo

Python 3, sin librerías extra para las pruebas:

```
cd licitaciones-desechables
python3 pruebas/prueba_sistema.py
```

Y lo mismo con `prueba_radar`, `prueba_historico`, `prueba_objetivo`, `prueba_analisis` y `prueba_avisar`.

Para usarlo en vivo hacen falta, como variables de entorno y nunca en archivos del repositorio: `MP_TICKET` (API de Mercado Público), `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`.

## Importante: la copia que corre está en el PC de Eddy

El radar corre cada día en su PC (Windows), en una carpeta con su propio historial de git. **Este repositorio no se sincroniza solo con ella**: un cambio hecho aquí no llega al radar hasta copiarlo al PC, y al revés. Trabaja en una rama y avisa a Eddy qué archivos cambiaste.

## Pendiente conocido

`licitaciones-desechables/pendiente-integrar/confirmar-stock/` tiene la versión del 21-dic con el paso obligatorio de confirmar stock (`sistema.py stock`, y `aprobar` bloqueado sin confirmación de menos de 24 horas). La versión principal no lo trae, porque los dos cambios se hicieron en copias distintas. Hay que pasar esas funciones al `scripts/sistema.py` actual. **No reemplazar el archivo entero**: es más antiguo y se perderían mejoras.

## Qué se dejó fuera

Claves, la base histórica (2 GB, se rehace con `historico.py cargar`), registros diarios, PDF de cotizaciones de proveedores, correos enviados, y teléfonos y nombres de contacto. Por eso algunos documentos citan archivos que aquí no están y dicen `[teléfono omitido]`.
