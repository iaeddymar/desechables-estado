# Qué nos conviene buscar

## Ojo antes de partir (lección del agente de salud)

El análisis que hizo Guillermo en el rubro salud puso los **insumos** en prioridad baja por dos razones que aplican igual a los desechables:
- **Hay que comprar antes de cobrar:** el Estado paga contra factura, en general a 30 días desde la recepción conforme. Necesitas caja para el proveedor y el despacho.
- **La competencia es grande:** muchos distribuidores cotizan lo mismo y se gana por precio.

Por eso, antes de cotizar en serio, **mide con el radar 2 a 4 semanas**: cuántas compras calzan, de qué monto y cuántos cotizan en cada una.

## Lo que el radar prioriza

El radar suma puntos y deja cada compra en **alta**, **revisar** o **baja**:
- Rubro: desechables de alimentación, papel y bolsas valen más; guantes y mascarillas, medio (cuidado con los de uso clínico); artículos de aseo en general, poco.
- Competencia: 0 a 2 cotizaciones suma mucho; 6 o más, nada.
- Monto: desde $1.000.000 suma.
- Plazo: si cierra en menos de 20 horas, resta.

## Lo que se aprendió mirando compras adjudicadas (de Guillermo, rubro salud, noviembre de 2026)

- Las compras con poca competencia se adjudicaron casi al presupuesto.
- **Se pierde por papeles, no por precio:** la oferta más barata quedó inadmisible por no cumplir las bases.
- Leer las bases y adjuntar exactamente lo que piden ya es ventaja.

En desechables hay que **verificar con datos propios** si estas lecciones se repiten. Anota en `empresa/costos.md` cada precio ganador que veas.

## ⚠️ Lección importante: el presupuesto puede ser de relleno (Fricke, 22-12-2026)

**Antes de calcular un precio con el presupuesto, mira cuánto se pagó las veces anteriores.**

- **El caso.** El Hospital Gustavo Fricke compra casi todos los meses los mismos 6.000 vasos plásticos de 120 cc (su código 2200206), en la compra 608-7725-COT26 y las anteriores. Siempre pone **$1.000.000 "estimado"**. Pero siempre gana alguien a **$85.680 con IVA ($12 por vaso)**: el precio real es el 8,6 % del presupuesto. Cotizan de 10 a 34 proveedores y siempre ganan los mismos dos.
- **El peligro.** La receta de precio (presupuesto × factor) habría apuntado a $700.000. Eso es 8 veces lo que gana. El tope de mercado lo bajó a $116.400, pero ni así alcanzaba.
- **Cómo reconocerlo.** El presupuesto es un número redondo ($1.000.000, $500.000…). El organismo repite el mismo producto o el mismo código interno. Las compras anteriores se adjudicaron muy por debajo del presupuesto.
- **Qué hacer.**
  1. Corre `historico.py organismo "<organismo>"` y `producto "<producto>"`. Busca la misma compra repetida: el precio que ganó antes es la meta real, no el presupuesto.
  2. Calcula el precio por unidad que gana y compáralo con nuestro costo más flete por unidad.
  3. Si el piso (costo + flete) × 1,25 queda sobre ese precio, **se pasa**, aunque el presupuesto parezca enorme.
- **El radar también se engaña.** Suma puntos cuando el monto es de $1.000.000 o más. Un presupuesto de relleno puede subir una compra a "alta" sin que lo merezca.
- **Lo bueno.** Una compra que se repite todos los meses es una oportunidad fija si algún día conseguimos el producto bajo el precio que gana. En los vasos del Fricke, eso es un costo de **$9,5 por vaso o menos, puesto en Viña**.

## Lo que hay que mirar en cada compra de productos

- Producto exacto, medida, material y cantidad. ¿Aceptan "o equivalente"?
- Lugar y plazo de entrega. Varias direcciones encarecen el despacho.
- Si piden muestra, ficha técnica o certificado.
- Si es entrega única o parcializada.

## Fuera siempre

Servicios de aseo y limpieza, alimentos, obras, transporte, arriendos, mantención, medicamentos y productos quirúrgicos. La lista completa está en `scripts/categorias.json` («descartar»).
