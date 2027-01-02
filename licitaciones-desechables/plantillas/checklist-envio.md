# Antes de enviar · {código}

- [ ] Estoy «hábil» en el Registro de Proveedores como persona natural con giro.
- [ ] Es Compra Ágil, de RM, Valparaíso u O'Higgins, y el monto disponible es de $100.000 o más.
- [ ] Faltan más de 2 horas para el cierre (el sitio a veces está lento).
- [ ] Leí todos los adjuntos de la compra, incluidas las respuestas del foro.
- [ ] El detalle responde cada producto de la compra, en su orden, con medida y cantidad exactas.
- [ ] Todo lo ofrecido es de madera, papel o cartón (si es plástico certificado: solo para llevar y con certificado adjunto).
- [ ] **Stock confirmado (obligatorio):** cada proveedor de la oferta respondió por escrito, hace menos de 24 horas (o dentro del plazo que dio por escrito), que tiene stock de cada producto y cantidad, y a qué precio (mensaje en `trabajo/ofertas/{código}/confirmar-stock.md`, plantilla `plantillas/confirmar-stock.md`). Quedó anotado con `python3 scripts/sistema.py stock {código} --proveedor "…" --si --nota "…"`.
- [ ] El precio confirmado es igual al del catálogo (si cambió, recalculé) y el plazo de entrega se puede cumplir.
- [ ] El precio cumple: (costo del proveedor + flete prorrateado de la ruta) × 1,25 o más, y se ingresa como valor neto.
- [ ] Ningún documento menciona otra empresa: todo va a mi nombre y RUT.
- [ ] Están los adjuntos que piden, con nombres claros (por ejemplo «Detalle de cotización - {código}.pdf»).
- [ ] Aprobé el borrador (`python3 scripts/sistema.py aprobar {código}`).
- [ ] Envío la cotización desde mi cuenta y guardo el comprobante.
- [ ] Anoto «cotizada» en `trabajo/oportunidades.csv`, con el precio enviado.
