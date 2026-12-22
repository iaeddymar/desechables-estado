# HUMAN_QUEUE · lo que solo puede hacer Eddy

Actualizado: 16-dic-2026. Ticket de la API: listo (guardado en tu PC). Orden recomendado: 1, 3 y 4 se pueden hacer hoy en paralelo.

---

## 1. Trámite personal previo

Lo ve Eddy fuera de este repositorio.

---

## 2. Inicio de actividades, factura electrónica y Registro de Proveedores

**a) Inicio de actividades** en sii.cl → Servicios online → RUT e Inicio de Actividades → Inicio de actividades (con clave tributaria o ClaveÚnica).
- Tipo: persona natural, **primera categoría**.
- Código de actividad sugerido: **464909 · Venta al por mayor de otros enseres domésticos n.c.p.** (afecto a IVA, primera categoría, se puede hacer por internet).
- Alternativa: **469000 · Venta al por mayor no especializada** (también primera categoría, pero el SII lo pide en forma presencial o asistida).
- Antes de enviar, confirma en el buscador de códigos del SII que la descripción calza con desechables: https://www.sii.cl/destacados/codigos_actividades/
- Domicilio: el tuyo. Capital inicial: lo que vayas a poner para la primera compra al proveedor.

**b) Factura electrónica:** sii.cl → Factura electrónica → Sistema de facturación gratuito del SII → postular/inscribirse. Prueba emitiendo una factura de ejemplo para tenerlo listo.

**c) Registro de Proveedores:** en https://www.mercadopublico.cl → Regístrate como proveedor (persona natural) con ClaveÚnica → completa datos → paga la acreditación (tarifa para empresas de menor tamaño) → espera el estado **«hábil»**. Detalles en `conocimiento/requisitos.md`.

**Cuando termines:** escribe tu nombre, RUT, códigos y estado en `empresa/empresa.md` (o pásamelos y lo lleno).

---

## 3. ~~Ticket de la API de Mercado Público~~ · HECHO el 15-dic

1. Abre https://www.chilecompra.cl/api/ → «Pide tu ticket».
2. Acepta los términos → entra con **ClaveÚnica** → llena el formulario (uso: «monitoreo de compras de desechables»).
3. Llega por correo (revisa spam).
4. **No me lo pegues en el chat.** Guárdalo en tu computador, en PowerShell: `setx MP_TICKET "tu-ticket"` y abre una terminal nueva.

No necesita inicio de actividades: es personal, con tu ClaveÚnica.

**Ojo:** desde la nube de Claude la API está bloqueada por la red del entorno. Elige una:
- **A (recomendada):** el modo sombra corre en tu computador cada mañana (`python scripts/sistema.py shadow --fuente api`). Te armo una tarea programada de Windows cuando tengas el ticket.
- **B:** agregar `api.mercadopublico.cl` y `api2.mercadopublico.cl` a los hosts permitidos del entorno de Claude, y guardar el ticket como secreto del entorno. Así corre todo desde aquí.

---

## 4. Pedir precios a CEA y Europack · 5 minutos

Correo listo en `plantillas/correo-proveedores.md`. Solo cambia `{nombre completo}` y `{teléfono}` y envíalo a cada uno por separado (busca el correo de ventas en sus sitios). Si quieres, lo dejo como borrador en tu Gmail.

**Cuando respondan:** reenvíame la lista o pégala aquí y la cargo en `CATALOGO_COSTOS.csv` con estado «confirmado».

16-dic: respondieron Calas (toldo $36.126 neto, confirmado), COMAAC (cotiza a pedido, contado), Comcer (pide ficha de alta de cliente con RUT y giro: decide Eddy), Kastfire (precio web, sin crédito). Detalle en trabajo/correos_enviados.md de la nube.

---

## 5. Tarifa real de despacho · 5 minutos

Pregúntale a quien vaya a despachar cuánto cobra por:
- un viaje dentro de Santiago, y cada parada adicional;
- Santiago → Viña del Mar / Valparaíso ida y vuelta, y cada parada adicional;
- Santiago → Rancagua ida y vuelta, y cada parada adicional.

Hoy `STATE.json` usa supuestos ($15.000 RM, $60.000 Costa, $50.000 Sur, más $5.000 a $8.000 por parada) que solo sirven para simular.

---

## 6. Avisos de Compra Ágil por correo · 3 minutos (después del Registro)

En Mercado Público → Administración → Administrar rubros: carga desechables, vasos, platos, cubiertos, envases, contenedores de comida, servilletas, papel higiénico. Elige regiones Metropolitana, Valparaíso y O'Higgins.

---

## 7. Plazos de pago reales (cuando empieces a facturar)

El motor calcula cuándo vuelve la caja con 30 días de plazo de pago **supuesto** para todos los organismos, porque no tengo datos reales. Cada vez que un organismo te pague, anota en `CASHFLOW_LEDGER.csv` la fecha de pago (o dímela) y el sistema aprende su plazo real.

---

## Ofertas Tier 2 para aprobar

Ninguna por ahora. Aquí aparecen solas las compras de $1,5 a $5 millones listas para cotizar, con el capital que inmovilizan.
