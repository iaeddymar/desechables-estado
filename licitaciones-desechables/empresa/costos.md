# Costos para cotizar

> El costo de cada producto vive en `CATALOGO_COSTOS.csv` (columna `costo_neto_unitario`, con `estado_costo` = confirmado y la fecha). El flete por ruta vive en `STATE.json` → `parametros.flete`. Este archivo explica las reglas y guarda el historial de precios ganadores.

## Reglas duras

- **Precio mínimo por unidad = (costo neto del proveedor + flete prorrateado) × 1,25.** El margen nunca baja de 25% sobre el costo puesto en destino.
- **Ticket mínimo:** solo compras con monto disponible de $100.000 o más.
- **Flete prorrateado:** el costo del viaje de la ruta (base + parada adicional) se reparte entre las órdenes que van en el mismo viaje, según su peso (o su costo si falta el peso).
- En vivo solo se cotiza con costos **confirmados** por el proveedor. Las referencias web sirven solo para el modo sombra.

## Referencias de mercado (doc del 15-dic-2026, sin confirmar)

| Producto | Mayorista web | Lo que paga el Estado en Compra Ágil |
|---|---|---|
| Cubiertos | $10 a $15 c/u (caja de 1.000) | ~$53 |
| Vasos | ~$20 c/u (material no indicado) | $44 a $116 |
| Platos | sin precio confiable | $35 a $103 |
| Contenedores de comida | ~$185 (bisagra, otro material) | $38 a $119 |

## Por llenar

| Concepto | Valor | Nota |
|---|---|---|
| Costo financiero de esperar el pago | [por llenar] % | el Estado suele pagar a 30 días desde la recepción conforme |
| Acreditación del Registro de Proveedores | [por llenar] $ al año | |

## Historial de precios ganadores (lo completa el agente)

| Fecha | Compra | Qué era | Presupuesto | Precio ganador | Cuántos cotizaron |
|---|---|---|---|---|---|
