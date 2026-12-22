# API de Mercado Público (para el agente)

## Ticket

- Se pide gratis en https://www.chilecompra.cl/api/ → «Pide tu ticket» → aceptar términos → ClaveÚnica → formulario → llega por correo (revisar spam).
- Es personal (uno por persona). Se guarda como variable de entorno `MP_TICKET`, nunca en archivos ni en chats.
- Cuota diaria por ticket: al pasarla, la API responde 429 y se renueva al día siguiente.

## Compra Ágil (API v2, guía oficial de mayo de 2026)

- Base: `https://api2.mercadopublico.cl`. El ticket va en el encabezado HTTP `ticket`.
- Listado: `GET /v2/compra-agil` con `estado=publicada`, `region=13` (1 a 16), `publicado_desde=2026-12-12T00:00:00Z`, `q=palabras`, `tamano_pagina` (máximo 50), `numero_pagina`, `ordenar_por=FechaPublicacion`.
- Detalle: `GET /v2/compra-agil/{codigo}`: descripción, productos solicitados, documentos adjuntos, entrega, presupuesto, proveedores que cotizan.
- Campos del listado: `codigo`, `nombre`, `estado.glosa`, `fechas.fecha_cierre`, `montos.monto_disponible_clp`, `institucion.organismo_comprador`, `institucion.nombre_region`, `resumen.total_ofertas_recibidas`.
- El detalle completo de las cotizaciones de otros se ve recién desde el cierre del segundo llamado. Para saber si hubo orden de compra, usar `orden_compra.id_orden_compra` (el código suele venir vacío).
- Errores: 401 falta el ticket, 403 ticket inválido, 404 código inexistente, 429 cuota agotada.

## Licitaciones (API v1)

- `https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json?estado=activas&ticket=...` → licitaciones abiertas hoy (campos básicos).
- `...licitaciones.json?codigo=1509-5-L114&ticket=...` → detalle: `Comprador` (organismo, región, comuna), `Fechas` (cierre, foro, visita a terreno), `MontoEstimado` (si `VisibilidadMonto` = 1), `Items`, `Descripcion`.
- Estados: 5 publicada, 6 cerrada, 7 desierta, 8 adjudicada, 18 revocada, 19 suspendida.
- Ticket inválido: responde `{"Codigo":203,"Mensaje":"Ticket no válido."}`.

## Fichas en la web

- Compra Ágil: `https://buscador.mercadopublico.cl/ficha?code=<codigo>`
- Licitación: `https://www.mercadopublico.cl/Procurement/Modules/RFB/DetailsAcquisition.aspx?idlicitacion=<codigo>`

## Desde dónde se puede llamar

- Desde la nube de Claude no se llega (probado el 15-dic-2026: el entorno bloquea `api.mercadopublico.cl` y `api2.mercadopublico.cl`). Es una regla de red del entorno, no de ChileCompra: se puede pedir que se agreguen esos hosts en la configuración del entorno.
- Desde el computador del dueño sí, con `MP_TICKET` en una variable de entorno.
- Por verificar con el ticket: qué valores acepta `estado` además de `publicada` (el modo sombra prueba `cerrada`) y en qué campo viene el proveedor seleccionado.
