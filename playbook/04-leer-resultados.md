# 4 · Cómo leer resultados y aprender de cada compra

## Compra Ágil

No hay resolución. El resultado está en tres lugares:

1. **Estado de la compra** (en la ficha o la API): `Publicada` → `Cerrada` (ya no recibe ofertas, en evaluación) → `Proveedor seleccionado` (hay ganador) o `Desierta` / `Cancelada`.
2. **Criterio de selección** (campo `NombreCriterio` en datos abiertos). Hay cuatro:
   - «Cotizó todos los productos y su precio total fue el más bajo» → se ganó por precio.
   - «Los productos cumplen de mejor manera con los requisitos técnicos» → el más barato no cumplía. Mirar qué ofreció el ganador.
   - «Plazos de entrega» → ganó quien entregaba antes.
   - «Otro» → el comprador lo explica en la OC.
3. **La orden de compra** (código terminado en AG). Trae proveedor, productos, cantidades, precio unitario y total. Es la única fuente del **precio por producto** del ganador. El motor la busca sola con `sistema.py ganadores` (cruza la OC con el código COT).

Datos abiertos útiles por cada oferta: monto total ofertado, si fue seleccionada, tamaño del proveedor, plazo de entrega pedido, motivo de cancelación y si la compra pide requisitos ambientales.

## Licitación L1

1. **Acta o informe de evaluación**: tabla con el puntaje de cada oferente por criterio. Ahí se ve por cuánto se perdió y en qué criterio.
2. **Ofertas inadmisibles**: el acta lista quién quedó fuera y por qué (anexo faltante, plazo, especificación). Es la mejor fuente de errores a no repetir.
3. **Resolución de adjudicación**: acto formal que adjudica. Después viene la OC (código terminado en SE o similar).
4. Si hay algo irregular, se puede reclamar en Mercado Público (reclamo al organismo) o ir al Tribunal de Contratación Pública **(plazos por confirmar)**.

## Qué anotar después de cada compra en que participamos

En `trabajo/oportunidades.csv` (o `SHADOW_LOG.jsonl` en modo sombra):

| Dato | Para qué |
|---|---|
| Nuestro precio total y unitario | Comparar |
| Precio del ganador (total y unitario de la OC) | Calibrar el precio objetivo |
| Cuántos cotizaron | Calibrar el factor por competencia |
| Criterio de selección | Saber si perdimos por precio o por cumplimiento |
| Diferencia % con el ganador | Si perdemos por menos de 5%, ajustar margen solo en esa ruta; si es más de 20%, el costo de compra está mal |
| Días hasta la OC y hasta el pago | Plazo de pago real del organismo para `STATE.json` |

## Rutina de aprendizaje (semanal, 15 minutos)

1. Correr `sistema.py auditar` (o pedírmelo) para ver ganadas, perdidas y causa.
2. Revisar las compras perdidas por «requisitos técnicos»: ¿qué ofreció el ganador?
3. Actualizar factores del precio objetivo si los datos de 4 semanas lo piden.
4. Bajar el mes nuevo de datos abiertos (`COT_AAAA-MM.zip`) cuando salga y repetir el análisis de `03-como-se-gana.md`.
