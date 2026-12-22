# Práctica: cómo armar una oferta ganadora en Compra Ágil · 21-12-2026

Es una simulación: Eddy todavía no está inscrito y no se envió nada a Mercado Público ni a los proveedores. Copia del informe del PC (`trabajo/informes/practica-oferta-ganadora-2026-12-21.md`, commits locales d6f587a, 66597c7, f807b7c).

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

**Receta usada:**
- Piso por ítem = (costo + flete) × 1,25.
- Objetivo = presupuesto × factor según el número de oferentes: 1-2 → 0,97; 3 → 0,93; 4-9 → 0,85; 10+ → 0,75.
- Nuestra oferta = la mayor entre piso y objetivo, y nunca sobre el presupuesto.
- "Ganábamos" = cumplir y quedar más barato que el ganador.

**Costos:** los confirmados. En RM el flete es 0. En V/VI, Esquina Blanca y Junaplas van por Blue Express según tramo de peso (supuesto 12 kg cada 1.000 vasos de 4 oz, 20 kg de 8 oz, 25 kg de 12 oz). DIPISA llega a la V sin flete y en la VI suma $8.300.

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
| 2793-592 | Muni Huechuraba · vasos + tablas | RM | $300.000 | 3 | $299.880 (1,00) | — | No calza | — | trae tablas (fuera de catálogo) |
| 1057498-2398 | **Hospital El Peral** · vasos 6oz y 12oz con tapa | RM | $150.000 | 14 | $165.410 (1,10) | — | No calza | — | 6 oz y con tapa |
| 1457281-70 | Matucana 100 · vasos + revolvedor | RM | $350.000 | 13 | $208.250 (0,59) | — | No calza | — | 1 de 3 ítems es vaso plástico |
| 1549-3522 | **Hospital SS Norte** · higiénico 600m | RM | $400.000 | 22 | $371.280 (0,93) | — | No calza | — | rollo de 600 m |
| 1057494-534 | **Hospital Exequiel** · sabanilla + interfoliada + higiénico | RM | $3.380.000 | 32 | $2.594.498 (0,77) | — | No calza | — | sabanilla 48 m |
| 1704-3611 | **SS Viña-Quillota** · interfoliada + toalla 100m | V | $400.000 | 22 | $319.872 (0,80) | — | No calza | — | toalla tipo Nova 100 m |
| 642028-54 | Corp. Educación y Salud Melipilla · interfoliada + dispensador | RM | $548.000 | 8 | $498.015 (0,91) | — | No calza | — | dispensador y otro ítem |
| 1305525-96 | **SLEP Costa Central** · toalla + higiénico DH | V | $400.000 | 19 | $301.385 (0,75) | — | No calza | — | doble hoja |
| 2001-27 | Subsec. Servicios Sociales · toalla + higiénico DH | V | $250.000 | 20 | $216.628 (0,87) | — | No calza | — | doble hoja |

En negrita, salud o educación. **Jardines infantiles:** ninguna compra de JUNJI o Integra con estos productos en RM, V o VI entre jun y nov. Lo más cercano fueron los SLEP.

### Precio unitario del ganador vs. nuestro costo (neto)

| Producto | Nuestro costo | Ganador (casos) | ¿Competimos? |
|---|---|---|---|
| Vaso polipapel 4 oz | $21,85 | $15 (Vitacura, Recoleta) | No: 46% más caro |
| Vaso polipapel 8 oz | $28,90 | $22–29 (Senado 22, La Pintana 25, Huechuraba 27, Talagante 29) | No |
| Vaso polipapel 12 oz | $43,20 | $26 (Senado) | No |
| Cuchara de madera | $16,72 | $30,66 (INR, paquete de 50) | **Sí, con holgura** |
| Servilleta | $4,16 c/u | $9 (Hospital Occidente), $4,73 cóctel (Puchuncaví) | **Sí** |
| Higiénico 300 m HS | $1.077/rollo | $1.335 por rollo de 250 m (Quillota) | **Sí, margen 20-24%** |
| Higiénico 500 m HS | $1.824/rollo | $1.345–1.400/rollo | No: 30% más caro |
| Toalla 250 m HS | $2.727/rollo | $1.900–2.400/rollo | No: 15-40% más caro |

### Total de la base (2.246 compras de nuestros rubros, $100.000 a $5.000.000)

| N° de ofertas | Compras | Ganador ÷ presupuesto (mediana) | El 25% más barato ganó bajo | Ganó la más barata | Ofertas sobre el presupuesto |
|---|---|---|---|---|---|
| 1-2 | 463 | 0,97 | 0,85 | 94% | 31% |
| 3 | 237 | 0,94 | 0,80 | 85% | 42% |
| 4-9 | 826 | 0,83 | 0,64 | 75% | 43% |
| 10-19 | 501 | 0,74 | 0,57 | 65% | 46% |
| 20+ | 219 | 0,70 | 0,48 | 54% | 39% |

- Hospitales no pagan más caro: mediana del ganador 0,86 del presupuesto, igual que municipios (0,85). Mediana de 6 ofertas por compra.
- 4 de cada 10 ofertas van sobre el presupuesto. En 1 de cada 4 compras la más barata no ganó, casi siempre por venir incompleta, sin ficha/foto o sin la medida.
- El presupuesto puede venir inflado (La Florida: $1.000.000 presupuestado, comprado en $100.388).

### Lecciones

1. **Producto:** hoy solo ganamos con madera (cubiertos), servilletas e higiénico de 300 m. Vasos de polipapel y rollos de 500 m / 250 m pierden por costo.
2. **Región:** en la V, DIPISA sin flete funciona; vasos por courier se comen la oferta. En la VI los $8.300 de DIPISA pesan en compras chicas.
3. **Segmento:** hospitales y municipios pagan igual; los hospitales piden marca o equivalente, medidas exactas y ficha técnica.
4. **Calce:** 1 de cada 3 compras se cae por doble hoja o por un ítem extra. Ofertar parcial casi siempre pierde.
5. **Factor:** donde el costo competía, la receta acertó una (INR) y erró otra (servilletas: ganador a 0,54).

### Ajustes propuestos a la receta (decide Eddy; no aplicados)

1. Objetivo = el menor entre (presupuesto × factor) y (precio unitario ganador últimos 90 días, mismo producto y medida × cantidad × 0,97).
2. Factores nuevos: 1-2 → 0,97; 3 → 0,92; 4-9 → 0,80; 10-19 → 0,70; 20+ → 0,62.
3. Contar oferentes mirando "cotizaciones recibidas" pocas horas antes del cierre; si dice 0, usar lo típico del organismo.
4. Piso de 20% en papel a granel (RM/V) cuando el piso al 25% quede a menos de 5% del mercado. **Ojo: contradice la regla dura de 25%.**
5. No ofertar vasos de polipapel hasta costos ≤ $14 (4 oz), ≤ $22 (8 oz), ≤ $25 (12 oz). Buscar higiénico 500 m ≤ $1.250/rollo y toalla 250 m ≤ $1.800/rollo.
6. Sumar papel doble hoja al catálogo (toalla 2×200 m e higiénico 6×250 m tipo Elite).
7. Checklist antes de enviar: ≤ presupuesto, todos los ítems, ficha técnica con foto, marca y presentación, plazo.

---

## Parte 2 · Oferta de práctica en una compra abierta hoy

Radar 21-12 11:20/11:21 (la corrida de 10:55 falló por falta de internet). Últimos 10 días: 1.398 compras abiertas en RM/V/VI, **ninguna pide solo nuestros productos** (semana de fiestas: "útiles de aseo" mezclado).

| Código | Qué piden | Presupuesto | Cierre | Por qué sí o no |
|---|---|---|---|---|
| **670-67-COT26** | Toalla e higiénico tipo Elite doble hoja + desodorante + mata arañas | $1.073.065 | 23-12 10:00 | **Elegida**: 2 de 4 ítems son papel, hay tiempo e historia |
| 1250669-38-COT26 | Higiénico 6×300 m HS (calza exacto) + bolsas, paños, toallitas | $617.000 | 21-12 15:30 | Solo 1 de 6 ítems es nuestro |
| 3500-249-COT26 | Jardín infantil, Quinta de Tilcoco (VI): kit de aseo | $800.000 | 22-12 08:45 | Lista en Word adjunto no revisado |

### Ficha · 670-67-COT26 (semáforo amarillo)

- SEREMI Bienes Nacionales V · entrega Huito 455, Valparaíso · plazo 3 días · cierre 23-12-2026 10:00 · presupuesto $1.073.065 con IVA · 0 cotizaciones a la hora de revisar.
- Piden: 35 pack toalla rollo "tipo Elite doble hoja", 42 pack higiénico "tamaño grande tipo Elite doble hoja", 35 desodorantes ambientales surtidos, 32 aerosoles "mata arañas sin olor de base acuosa". Ficha técnica con fotos **excluyente**; precio con flete e impuestos.
- Historia de la unidad: compra papel cada 1-2 meses, 17 a 29 ofertas. Nov: toalla Elite DH pack 2 a $8.068, higiénico DH pack 6 a $9.552, desodorante $985.
- Costos **supuestos, no cotizados**: toalla DH 2×200 $5.500, higiénico DH 6×250 $8.000, desodorante $900, mata arañas $2.300 + flete aerosoles $122/u. Factor 0,75 (≈20 oferentes) → objetivo $804.799 queda bajo el piso → oferta = piso.

### Cotización de práctica (no enviada)

**Compra Ágil:** 670-67-COT26 · **Organismo:** SEREMI de Bienes Nacionales, Región de Valparaíso · **Fecha:** 21-12-2026
**Proveedor:** Edison Marchant · RUT {pendiente} · Persona natural con giro (primera categoría)

| # | Producto solicitado | Lo que ofrecemos | Cantidad | Precio unit. neto | Total neto |
|---|---|---|---|---|---|
| 1 | Pack toalla de papel en rollo, tipo Elite doble hoja | Toalla rollo doble hoja, pack 2 × 200 m | 35 pack | $6.875 | $240.625 |
| 2 | Pack papel higiénico grande, tipo Elite doble hoja | Higiénico jumbo doble hoja, pack 6 × 250 m | 42 pack | $10.000 | $420.000 |
| 3 | Desodorante ambiental, aromas surtidos | Aerosol 360 cc, aromas surtidos | 35 un | $1.278 | $44.730 |
| 4 | Aerosol mata arañas sin olor, base acuosa | Aerosol mata arañas sin olor, base acuosa | 32 un | $3.028 | $96.896 |

- **Total neto:** $802.251 · IVA 19%: $152.428 · **Total:** $954.679 (89% del presupuesto)
- Plazo: 3 días hábiles · Entrega: Huito 455, Valparaíso, despacho incluido · Validez: 15 días · Adjuntos: ficha técnica y foto de cada producto.

**Probabilidad de ganar: ~20%.** Con ~20 ofertas las medianas quedan en 0,70 del presupuesto y vamos en 0,89. Para subir a ~40%: higiénico DH a ≤ $7.200, aerosoles más baratos y piso de 20% en papel. Decisión de práctica: no enviar sin precio real de doble hoja de DIPISA y proveedor de aerosoles con ficha.

---

## Corrección 21-12 noche: la doble hoja SÍ venía en la lista de DIPISA

La lista del 18-dic trae la doble hoja (neto, no paletizado / paletizado):
- Toalla Ovella Expert doble hoja 2 × 200 m: **$9.232** / $9.051 (se había supuesto $5.500).
- Higiénico Ovella Expert doble hoja 6 × 250 m: **$12.162** / $11.924 (se había supuesto $8.000).

Contra lo que ganó la misma unidad en noviembre (neto): toalla $8.068 y higiénico $9.552. **El costo de DIPISA ya queda sobre el precio ganador** (14% y 27% más caro, antes del margen). Con piso al 25% quedamos 43% y 59% arriba. La oferta de práctica 670-67-COT26 **no se cotiza**. No se le pide cotización nueva a DIPISA: un descuento por volumen no cierra esa diferencia. Para doble hoja hay que buscar otro proveedor (distribuidor de Elite u otro fabricante).
