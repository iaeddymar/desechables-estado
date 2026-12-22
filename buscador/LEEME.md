# Buscador de desechables en Mercado Público

Busca cada día licitaciones activas con palabras de desechables (vasos, platos, cubiertos, envases, contenedores, servilletas) y deja un CSV y un resumen en la carpeta `salida/`.

## Qué necesitas
1. Ticket de la API: se pide con tu Clave Única en el sitio de API de Mercado Público. Es personal: no lo compartas ni lo subas a ningún repositorio.
2. Python 3 en tu computador.

## Cómo usarlo
```
export MP_TICKET="tu-ticket"
python3 buscador_desechables.py --detalle
```
Por defecto muestra solo Metropolitana, Valparaíso y O'Higgins, y solo compras de $100.000 o más (las que no publican monto se mantienen).
- Todo Chile: `--regiones ""`
- Sin piso de monto: `--monto-minimo 0`

## Correrlo cada mañana (cron, 7:30)
```
30 7 * * * cd /ruta/al/buscador && MP_TICKET="tu-ticket" python3 buscador_desechables.py --detalle
```

## Notas
- Las Compras Ágiles no salen en esta API: los avisos llegan por correo si cargas tus rubros en Mercado Público (Administración > Administrar rubros).
- Para sumar o quitar palabras, edita la lista NICHOS al inicio del script.
- Probado solo con datos de ejemplo; falta probarlo con tu ticket.
