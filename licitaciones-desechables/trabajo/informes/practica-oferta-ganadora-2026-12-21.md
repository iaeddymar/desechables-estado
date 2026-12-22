# Práctica: cómo armar una oferta ganadora en Compra Ágil · 21-12-2026

Es una simulación: Eddy todavía no está inscrito y no se envió nada a Mercado Público ni a los proveedores.

**Fuente:** base histórica `trabajo/historico/historico.db`, con las Compras Ágiles de jun a nov 2026 en RM, V y VI: todas las ofertas por compra y la orden de compra del ganador. Los montos de las ofertas y del presupuesto **incluyen IVA**. Los precios unitarios de la OC van **netos**.

## Resumen en 6 líneas

1. Revisé 26 compras cerradas con proveedor seleccionado. **Calzan 17. Habríamos ganado 1** (cucharas de madera para el Instituto Nacional de Rehabilitación, con 38% de margen).
2. Con una receta mejor habríamos ganado 2 más: unas servilletas para un hospital, donde nuestro piso le ganaba al ganador y nos hundió el factor, y un papel higiénico de 300 m en Quillota, que perdimos por 0,9%.
3. **El problema principal no es la receta, es el costo.** En vasos de polipapel, higiénico de 500 m y toalla de 250 m, el ganador vende al Estado bajo nuestro costo o casi a ese nivel.
4. Lo que sí compite: **cubiertos de madera, servilletas y el higiénico de 300 m de DIPISA**.
5. 9 de 26 compras (35%) no calzan. Piden doble hoja, traen otro producto que no vendemos (dispensador, sabanilla, tablas) o la medida es distinta.
6. Hoy no hay ninguna Compra Ágil abierta que sea 100% de nuestros productos. Para la práctica elegí la **670-67-COT26** (SEREMI Bienes Nacionales V, $1.073.065). Oferta de práctica: **$954.679 con IVA**. Probabilidad estimada de ganar: **~20%**.

---

## Parte 1 · Backtest con 26 compras cerradas

**Receta usada (la del encargo):**
- Piso por ítem = (costo + flete) × 1,25.
- Objetivo = presupuesto × factor según el número de oferentes: 1-2 → 0,97; 3 → 0,93; 4-9 → 0,85; 10+ → 0,75.
- Nuestra oferta = la mayor entre piso y objetivo, y nunca sobre el presupuesto.
- "Ganábamos" = cumplir y quedar más barato que el ganador.

**Costos:** los confirmados del encargo. En RM el flete es 0. En V/VI, Esquina Blanca y Junaplas van por Blue Express según tramo de peso (supuesto 12 kg cada 1.000 vasos de 4 oz, 20 kg de 8 oz, 25 kg de 12 oz). DIPISA llega a la V sin flete y en la VI suma $8.300.

| Código | Organismo | Región | Presupuesto | Ofertas | Ganó con (÷ presup.) | Nuestra oferta | ¿Ganábamos? | Margen s/costo | Causa |
|---|---|---|---|---|---|---|---|---|---|
| 1480067-96 | Muni Vitacura · vaso 4oz ×24.000 | RM | $450.000 | 7 | $428.400 (0,95) | $780.045 | No | 25% | costo (piso sobre presupuesto) |
| 2374-144 | Muni Recoleta · vaso 4oz ×5.000 | RM | $110.000 | 8 | $89.250 (0,81) | $162.509 | No | 25% | costo (piso sobre presupuesto) |
| 1214057-34 | Corp. Cultural La Pintana · vaso 8oz ×4.000 | RM | $300.000 | 17 | $119.000 (0,40) | $225.000 | No | 64% | costo |
| 2701-407 | Muni Talagante · vaso 8oz ×9.000 | RM | $387.000 | 24 | $310.590 (0,80) | $386.899 | No | 25% | costo |
| 2793-710 | Muni Huechuraba · vaso 8oz ×4.400 | RM | $152.400 | 7 | $141.372 (0,93) | $189.150 | No | 25% | costo (piso sobre presupuesto) |
| 4819-68 | Senado · vaso 8oz ×20.000 | V | $950.000 | 17 | $523.600 (0,55) | $1.053.769 | No | 25% | costo + flete $130.416 |
| 4819-69 | Senado · vaso 8oz + 12oz | RM | $1.200.000 | 15 | $640.220 (0,53) | $1.158.911 | No | 25% | costo |
| 1134432-661 | Muni Puchuncaví · vaso 8oz + servilleta cóctel | V | $150.000 | 16 | $69.044 (0,46) | $112.500 | No | 82% | flete (sin flete el piso ganaba) |
| **2201-431** | **Inst. Nac. Rehabilitación · cuchara madera ×15.000** | RM | $550.000 | 10 | $547.281 (1,00) | **$412.500** | **Sí** | **38%** | — |
| 2107-221 | **Hospital Santa Cruz** · higiénico 500m ×324 | VI | $1.000.000 | 41 | $530.531 (0,53) | $891.303 | No | 25% | costo |
| 777304-2523 | **Hospital La Florida** · toalla + higiénico 500m | RM | $1.000.000 | 34 | $100.388 (0,10) | $750.000 | No | 477% | costo (presupuesto inflado ×10) |
| 2200-269 | **SS Aconcagua** · toalla 2×250m ×50 | V | $309.500 | 11 | $285.600 (0,92) | $405.567 | No | 25% | costo (piso sobre presupuesto) |
| 2200-246 | **SS Aconcagua** · toalla 2×250m ×50 | V | $575.000 | 24 | $261.800 (0,46) | $431.250 | No | 33% | costo |
| 2833-678 | Muni Quillota · higiénico 250m HS ×240 rollos | V | $900.000 | 27 | $381.276 (0,42) | $675.000 | No | 119% | costo: el piso perdía por 0,9% |
| 1642-525 | **Hospital Occidente** · servilletas ×5.000 | RM | $100.000 | 7 | $53.550 (0,54) | $85.000 | No | 243% | **factor**: el piso ($30.946) ganaba |
| 3760-408 | Muni El Monte · toalla + higiénico 500m | RM | $1.500.000 | 15 | $1.880.200 (1,25) | $3.249.964 | No | 25% | costo (piso sobre presupuesto) |
| 2374-138 | Muni Recoleta · toalla 250m ×360 | RM | $2.900.000 | 58 | $976.324 (0,34) | $2.175.000 | No | 86% | costo |
| 2793-592 | Muni Huechuraba · vasos + tablas | RM | $300.000 | 3 | $299.880 (1,00) | — | No calza | — | trae tablas para sujetar (fuera de catálogo) |
| 1057498-2398 | **Hospital El Peral** · vasos 6oz y 12oz con tapa | RM | $150.000 | 14 | $165.410 (1,10) | — | No calza | — | 6 oz y con tapa |
| 1457281-70 | Matucana 100 · vasos + revolvedor | RM | $350.000 | 13 | $208.250 (0,59) | — | No calza | — | 1 de 3 ítems es vaso plástico |
| 1549-3522 | **Hospital SS Norte** · higiénico 600m | RM | $400.000 | 22 | $371.280 (0,93) | — | No calza | — | rollo de 600 m |
| 1057494-534 | **Hospital Exequiel** · sabanilla + interfoliada + higiénico | RM | $3.380.000 | 32 | $2.594.498 (0,77) | — | No calza | — | sabanilla 48 m |
| 1704-3611 | **SS Viña-Quillota** · interfoliada + toalla 100m | V | $400.000 | 22 | $319.872 (0,80) | — | No calza | — | toalla tipo Nova 100 m |
| 642028-54 | Corp. Educación y Salud Melipilla · interfoliada + dispensador | RM | $548.000 | 8 | $498.015 (0,91) | — | No calza | — | dispensador y otro ítem |
| 1305525-96 | **SLEP Costa Central** · toalla + higiénico DH | V | $400.000 | 19 | $301.385 (0,75) | — | No calza | — | doble hoja |
| 2001-27 | Subsec. Servicios Sociales · toalla + higiénico DH | V | $250.000 | 20 | $216.628 (0,87) | — | No calza | — | doble hoja |

En negrita, las de salud o educación. **Jardines infantiles:** no encontré ninguna compra de JUNJI o Integra con estos productos en RM, V o VI entre jun y nov. Lo más cercano fueron los SLEP (educación municipal).

### Precio unitario del ganador vs. nuestro costo (todo neto)

| Producto | Nuestro costo | Ganador (casos) | ¿Competimos? |
|---|---|---|---|
| Vaso polipapel 4 oz | $21,85 | $15 (Vitacura, Recoleta) | No: 46% más caro |
| Vaso polipapel 8 oz | $28,90 | $22–29 (Senado 22, La Pintana 25, Huechuraba 27, Talagante 29) | No |
| Vaso polipapel 12 oz | $43,20 | $26 (Senado) | No |
| Cuchara de madera | $16,72 | $30,66 (INR, paquete de 50) | **Sí, con holgura** |
| Servilleta | $4,16 c/u | $9 (Hospital Occidente), $4,73 cóctel (Puchuncaví) | **Sí** |
| Higiénico 300 m HS | $1.077/rollo | $1.335 por rollo de 250 m (Quillota) | **Sí, con margen de 20-24%** |
| Higiénico 500 m HS | $1.824/rollo | $1.345–1.400/rollo (La Florida, El Monte, Santa Cruz) | No: 30% más caro |
| Toalla 250 m HS | $2.727/rollo | $1.900–2.400/rollo (El Monte, Recoleta, Aconcagua) | No: 15-40% más caro |

### Lo que dice el total de la base (2.246 compras de nuestros rubros, $100.000 a $5.000.000)

| N° de ofertas | Compras | Ganador ÷ presupuesto (mediana) | El 25% más barato ganó bajo | Ganó la oferta más barata | Ofertas sobre el presupuesto |
|---|---|---|---|---|---|
| 1-2 | 463 | 0,97 | 0,85 | 94% | 31% |
| 3 | 237 | 0,94 | 0,80 | 85% | 42% |
| 4-9 | 826 | 0,83 | 0,64 | 75% | 43% |
| 10-19 | 501 | 0,74 | 0,57 | 65% | 46% |
| 20+ | 219 | 0,70 | 0,48 | 54% | 39% |

- **Hospitales no pagan más caro:** la mediana del ganador es 0,86 del presupuesto, igual que en municipios (0,85). La mediana es de 6 ofertas por compra.
- **Errores típicos de los que pierden:**
  - Ofertar sobre el presupuesto: 4 de cada 10 ofertas lo hacen.
  - En 1 de cada 4 compras la oferta más barata no ganó. Casi siempre fue descartada por venir incompleta o sin ficha o foto, o por no cumplir la medida.
  - Un ganador sobre el presupuesto pasa en el 13% de los casos, casi todos con 1 a 3 oferentes. No es para contar con eso.
- **El presupuesto puede venir inflado:** el Hospital La Florida presupuestó $1.000.000 y compró en $100.388. Si el precio se ancla solo al presupuesto, nos sale caro.

### Lecciones

1. **Producto:** hoy solo podemos ganar con **madera (cubiertos), servilletas e higiénico de 300 m**. Con vasos de polipapel y con los rollos de 500 m y 250 m de DIPISA perdemos por costo, no por receta.
2. **Región:** en la V, DIPISA sin flete funciona. Los vasos a la V por courier se comen la oferta: en el Senado eran $130.000 de flete. En la VI, los $8.300 de DIPISA pesan en compras chicas.
3. **Segmento:** hospitales y municipios dan lo mismo en precio. La diferencia está en que los hospitales piden marca o equivalente, medidas exactas (600 m, sabanilla 48 m) y ficha técnica.
4. **Calce:** 1 de cada 3 compras se cae por **doble hoja** o por **un ítem extra** que no vendemos. Ofertar parcial casi siempre pierde.
5. **Factor:** en las dos compras donde nuestro costo sí competía, la receta acertó una (INR) y erró la otra (servilletas, n=7). Ahí el ganador bajó a 0,54 del presupuesto y el factor 0,85 nos dejó afuera.

### Ajustes concretos que propongo a la receta (Eddy decide)

1. **Anclar al mercado, no solo al presupuesto.** Objetivo = el menor entre (presupuesto × factor) y (precio unitario ganador de los últimos 90 días × cantidad × 0,97). El precio ganador sale del histórico, mismo producto y medida. Ese tope existe en `ficha-oportunidad.md` ("Tope por precio unitario histórico"): hay que usarlo siempre.
2. **Factores nuevos, entre la mediana y el 25% más barato:**

   | N° de ofertas | 1-2 | 3 | 4-9 | 10-19 | 20+ |
   |---|---|---|---|---|---|
   | Factor | 0,97 | 0,92 | 0,80 | 0,70 | 0,62 |

3. **Cómo contar los oferentes:** mirar "cotizaciones recibidas" pocas horas antes del cierre. Si dice 0, usar el número típico de ese organismo o unidad. Por ejemplo, la SEREMI de Bienes Nacionales V recibe entre 17 y 29 ofertas.
4. **Piso de 20% en papel a granel (RM/V)** cuando el piso al 25% quede a menos de 5% del precio de mercado. Es el caso de Quillota: con 24% ganábamos.
5. **No ofertar vasos de polipapel** hasta tener costos de $14 o menos (4 oz), $22 o menos (8 oz) y $25 o menos (12 oz). Buscar higiénico de 500 m a $1.250 o menos por rollo y toalla de 250 m a $1.800 o menos por rollo.
6. **Sumar papel doble hoja al catálogo** (toalla 2×200 m e higiénico 6×250 m tipo Elite). Es lo que más se pide en oficinas públicas de la V.
7. **Checklist antes de enviar:** precio igual o menor al presupuesto, todos los ítems, ficha técnica con foto, marca y presentación, y plazo de entrega. Así se gana cuando el más barato viene incompleto, que pasa en 1 de cada 4 compras.

---

## Parte 2 · Oferta de práctica en una compra abierta hoy

**Radar de hoy:** el PC estaba apagado a las 08:00. La corrida de las 10:55 falló por falta de internet ("getaddrinfo failed"); la de las 11:20 sí funcionó (`trabajo/informes/2026-12-21_1120.md`), y yo la repetí a mano a las 11:21 (`2026-12-21_1121.md`), con el mismo resultado. También revisé los últimos 10 días: entre 1.398 compras abiertas en RM, V y VI, **ninguna pide solo nuestros productos**, porque en semana de fiestas casi todo es "útiles de aseo" mezclado. Las más cercanas:

| Código | Qué piden | Presupuesto | Cierre | Por qué sí o no |
|---|---|---|---|---|
| **670-67-COT26** | Toalla e higiénico tipo Elite doble hoja + desodorante + mata arañas | $1.073.065 | 23-12 10:00 | **Elegida**: 2 de 4 ítems son papel, tiene tiempo y hay historia de la unidad |
| 1250669-38-COT26 | Higiénico 6×300 m HS (calza exacto) + bolsas, paños, toallitas | $617.000 | 21-12 15:30 | Solo 1 de 6 ítems es nuestro; bolsas plásticas |
| 3500-249-COT26 | Jardín infantil, Quinta de Tilcoco (VI): kit de aseo | $800.000 | 22-12 08:45 | La lista viene en un Word adjunto que no abrí |

### Ficha de oportunidad · 670-67-COT26

**Semáforo:** amarillo · **Motivo:** la mitad del valor es papel nuestro, pero piden doble hoja y dos aerosoles sin proveedor cotizado.

- Nombre: UTILES DE ASEO · Compra Ágil · https://buscador.mercadopublico.cl/ficha?code=670-67-COT26
- Organismo: SEREMI Bienes Nacionales V Región · entrega en Huito 455, Valparaíso · Ruta: Costa-V · plazo 3 días
- Cierre: 23-12-2026 10:00 · Presupuesto: $1.073.065 (disponible, con IVA) · Cotizaciones hasta ahora: 0
- Piden con sus palabras: 35 pack de toalla en rollo "tipo Elite doble hoja", 42 pack de higiénico "tamaño grande tipo Elite doble hoja", 35 desodorantes ambientales con aromas surtidos y 32 aerosoles "mata arañas sin olor de base acuosa". La ficha técnica con fotos es **excluyente** y el precio debe incluir flete e impuestos.
- **Historia de la unidad** (base histórica): compra papel cada 1 o 2 meses y recibe muchas ofertas (17 a 29).
  - Noviembre: toalla Elite DH pack 2 a **$8.068**, higiénico DH pack 6 a **$9.552**, desodorante a **$985**.
  - Septiembre: toalla a $9.470 y desodorante a $1.480.
  - La 670-50 (toalla) tuvo 29 ofertas y el ganador quedó en 0,84 del presupuesto.

| Pide | ¿Lo tenemos? | Qué falta |
|---|---|---|
| Toalla y higiénico doble hoja | Por confirmar | DIPISA cotizó hoja simple. Falta precio de la doble hoja |
| Desodorante y mata arañas | No | Falta proveedor. Costo supuesto |
| Ficha técnica con foto (excluyente) | No | Pedirla a DIPISA y al proveedor de aerosoles |
| Despacho en 3 días a Valparaíso | Por confirmar | DIPISA llega a la V sin flete. Los aerosoles van por courier |

**Precio:**
- Costos supuestos de práctica, **no cotizados**: toalla DH 2×200 a $5.500, higiénico DH 6×250 a $8.000, desodorante a $900 y mata arañas a $2.300, todo neto.
- Flete de aerosoles: 1 caja XL a la V = $8.151, o sea $122 por unidad.
- Oferentes esperados: unos 20 (historia de la unidad), así que el factor es 0,75.
- Objetivo: $804.799 con IVA. Queda bajo nuestro piso, así que la oferta = piso = **$954.679 con IVA**, el 89% del presupuesto.

### Cotización de práctica (no enviada)

# Detalle de la cotización · UTILES DE ASEO

**Compra Ágil:** 670-67-COT26 · **Organismo:** SEREMI de Bienes Nacionales, Región de Valparaíso · **Fecha:** 21-12-2026

**Proveedor:** Edison Marchant · RUT {pendiente} · Persona natural con giro (primera categoría) · {comuna pendiente}
**Contacto:** {correo pendiente} · {teléfono pendiente}

| # | Producto solicitado | Lo que ofrecemos | Cantidad | Precio unitario neto | Total neto |
|---|---|---|---|---|---|
| 1 | Pack toalla de papel en rollo, tipo Elite doble hoja | Toalla en rollo doble hoja, pack 2 × 200 m, marca {por confirmar con DIPISA} | 35 pack | $6.875 | $240.625 |
| 2 | Pack papel higiénico tamaño grande, tipo Elite doble hoja | Higiénico jumbo doble hoja, pack 6 × 250 m, marca {por confirmar con DIPISA} | 42 pack | $10.000 | $420.000 |
| 3 | Desodorante ambiental, aromas surtidos | Aerosol 360 cc, aromas surtidos, marca {por confirmar} | 35 un | $1.278 | $44.730 |
| 4 | Aerosol mata arañas sin olor, base acuosa | Aerosol mata arañas sin olor, base acuosa, marca {por confirmar} | 32 un | $3.028 | $96.896 |

- **Total neto:** $802.251 · IVA 19%: $152.428 · **Total:** $954.679
- **Plazo de entrega:** 3 días hábiles desde la orden de compra.
- **Lugar de entrega:** Huito 455, Valparaíso. Despacho incluido en el precio.
- **Validez de la oferta:** 15 días.
- **Adjuntos:** ficha técnica y foto de cada producto (excluyente según la compra).

Emite factura electrónica a nombre de Edison Marchant, RUT {pendiente}.

### ¿Cuánto podríamos ganar?

- **Margen:** 25% sobre el costo, con costos supuestos: unos $160.000 netos.
- **Contra los últimos ganadores de la misma unidad:** toalla 15% más barata, higiénico 5% más caro, desodorante 30% más caro y mata arañas 14% más caro (esta unidad no tiene historial de mata arañas; comparé con insecticida en aerosol en la V, $2.658). En total quedamos casi igual a esos precios de referencia ($955.683 con IVA).
- **Probabilidad estimada de ganar: ~20%.** Con unas 20 ofertas, el más barato gana solo la mitad de las veces y las medianas quedan en 0,70 del presupuesto. Nosotros vamos en 0,89. Solo ganamos si varios vienen incompletos o sin foto.
- **Para subirla a ~40%** hacen falta dos cosas:
  - Conseguir el higiénico DH a $7.200 o menos y los aerosoles más baratos.
  - Aplicar el piso de 20% en papel (ajuste 4).
- **Decisión de práctica:** no la enviaríamos sin el precio real de la doble hoja de DIPISA y un proveedor de aerosoles con ficha técnica.

---

**Qué hice en el PC:**
- Corrí el radar a mano (`trabajo/informes/2026-12-21_1121.md`; también actualizó `trabajo/oportunidades.csv`). La tarea automática de las 11:20 igual funcionó.
- Escribí este informe.
- No toqué el código ni los costos.

---

## Actualización 22-12-2026 · precio real de la doble hoja

La lista de precios que DIPISA mandó el 18-12 sí trae la doble hoja. No hacía falta pedir una cotización nueva:

| Producto DIPISA | Neto sin pallet | Neto con pallet | Último ganador en esta unidad |
|---|---|---|---|
| Toalla Ovella Expert doble hoja 2 × 200 m | $9.232 | $9.051 | $8.068 |
| Higiénico Ovella Expert doble hoja 6 × 250 m | $12.162 | $11.924 | $9.552 |

- **Nuestro costo ya está sobre el precio con que ganaron**, incluso comprando por pallet.
- Con el 25% de margen, la 670-67 sube a **$1.184.052 neto ($1.409.022 con IVA)**. Eso es 31% sobre el presupuesto, así que no se puede ofertar.
- **Probabilidad corregida: 0%.** Con DIPISA no hay oferta posible.
- Para competir en doble hoja hace falta otro proveedor con toalla a $6.500 o menos y higiénico a $7.600 o menos (neto), o un descuento de DIPISA de más de 30%. Ese descuento es poco probable.
