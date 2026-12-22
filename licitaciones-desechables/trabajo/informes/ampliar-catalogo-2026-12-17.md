# ¿Qué más ofrecer para tener más oportunidades? · 17-dic-2026

Solo análisis con datos locales: `SHADOW_LOG.jsonl` (corridas del 15 al 17-dic, 194 compras distintas) e `historico.db` (jun-nov 2026, RM/V/VI). No se consultó Mercado Público.
Costo máximo para competir = mediana que paga el Estado ÷ 1,25.

## En corto

1. **Papel (servilletas, toalla interfoliada, papel higiénico jumbo)** es lo primero que hay que sumar. Ya está en el catálogo, pero sin costo. Es lo que más falta en la sombra (la toalla falta en 28 compras y el papel higiénico en 18). En el histórico, las servilletas aparecen junto a nuestros vasos y platos en 272 de 1.201 compras. Además hay **398 compras de solo papel** en 6 meses, por $404 M. Lo pueden surtir proveedores que ya contestaron: COMAAC, Comcer y Alfaflex.
2. Después vienen **bolsas de basura** y **guantes desechables**, que se repiten mucho en la sombra (17 y 14 compras). Ningún proveedor ya contactado los tiene confirmados, y hay que decidir si entran: las bolsas son de plástico y los guantes clínicos tienen control del ISP.
3. Para **completar formatos del rubro** conviene conseguir el costo del **vaso de 120 cc (4 oz)**, del plato de 18 cm y del pote de papel. Hoy el vaso de 120 cc fue lo único que faltó en Félix Bulnes ($4,5 M).
4. Lo que más se pide junto a nuestros productos en Compra Ágil es **cafetería** (café, té, azúcar y endulzante: 378 de 1.201 compras) y **colación** (galletas, jugos y agua: 365). Son alimentos y hoy quedan fuera de `empresa/empresa.md`. Es una decisión de negocio, no un ajuste del catálogo.
5. **Ojo:** varias compras «en parte» de ayer son calces falsos del motor (detalle en la sección 5).

---

## 1. Lo que piden en las compras «cotizables en parte»

Los nombres son los genéricos de Mercado Público que guarda la sombra. **No tengo la cantidad ni la especificación de los ítems que no calzaron**, porque la sombra solo guarda las líneas que calzaron. Para verlas hay que pedir el detalle de cada compra a la API (`sistema.py ficha`), cosa que no hice. La única con datos es Nogales, que sale de su orden de compra guardada.

### Hoy (17-dic)

| Compra | Organismo · monto · ofertas | Calzó | Faltó |
|---|---|---|---|
| 5188-556-COT26 | Hosp. Félix Bulnes (RM) · $4.535.000 · 10 | Vaso 240 cc: 500 u | **Vaso de 120 cc** (el nuestro es de 8 oz). Era lo único que faltaba. |
| 1704-4273-COT26 | SS Viña-Quillota (V) · $500.000 · 7 | Cuchara y cuchillo de madera: 10.000 c/u | **Platos desechables que piden de plástico** («falta proveedor de plástico») · **rociador con gatillo de 500 cc** (artículo de aseo) |
| 2407-772-COT26 | Municipalidad de Renca (RM) · $882.778 · 7 | Plato 5, vaso 1, cucharas y tenedores 40 (cantidades muy chicas) | Cloro · **toalla de papel** · bolsas plásticas · **bolsas de basura** (2 ítems) · **servilletas** · jabón para dispensador · esponjas · paños de cocina · escurridor de trapero · detergente para instrumental, desodorante y toallas de esterilización (clínico) · **platos y vasos de plástico** |

### Ayer (16-dic): las que de verdad eran parciales

| Compra | Organismo · monto · ofertas | Calzó | Faltó |
|---|---|---|---|
| 2273-1096-COT26 | Municipalidad de La Pintana · $900.000 · 8 | Vasos 5.000; cucharas y tenedores 2.700 | **Toalla de papel** · bolsas plásticas · **guantes** · **mantel de papel en rollo** · **plato de 18 cm** (en el catálogo, sin costo) · bandejas de plumavit (prohibidas) |
| 2171-333-COT26 | Hosp. La Ligua · $1.100.000 · 0 | Revolvedor 1.000 | Vasos, tenedores y cucharas **que piden de plástico o espumados** · **pote de papel** (sin costo) · bandeja de plumavit (2) · bolsas de lona |
| 2171-336-COT26 | Hosp. La Ligua · $275.166 · 0 | Cucharas 1.000 | Platos, cucharas y vasos que **piden de plástico o espumados** |
| 3632-178-COT26 | Municipalidad de Nogales · $295.000 · 20 | Vasos dentales: 60 bolsas de 100 | Eyectores dentales: 50 bolsas de 100. La OC 3632-182-AG26 los pagó a $2.120 la bolsa y los vasos plásticos a $2.240 la bolsa. Es clínico: no nos sirve. |
| 5153-2298-COT26 | Hosp. Clínico U. de Chile · $4.000.000 · 0 | (calce falso: bowl) | Tapas térmicas desechables. No es nuestro producto. |

**Lo que se repite en estas parciales:** papel (toalla y servilleta), bolsas (de basura y plásticas), guantes, el mismo producto que tenemos pero pedido **de plástico** (vaso, plato o cubierto), y formatos que tenemos sin costo (plato de 18 cm, pote de papel).

---

## 2. Familias que faltan en la sombra (15 al 17-dic, 194 compras distintas)

«Única» cuenta las compras en que esa familia era lo único que faltaba (incluye las compras sin calce que piden solo eso). La mediana sale de oc_items (RM/V/VI, jun-nov) y mezcla unidades: los precios comparables por formato están en la sección 4.

| Familia | Compras sombra | Única que faltaba | Monto de esas compras | Monto donde era la única | Histórico: compras CA (de 1.201) | Histórico: la única | Mediana oc_items (todas las unidades) | n |
|---|---|---|---|---|---|---|---|---|
| Toalla de papel (interfoliada/rollo) | 28 | 3 | $32.428.672 | $1.330.000 | 68 | 5 | $2.517 | 570 |
| Limpiadores / desengrasantes / lavalozas | 24 | 4 | $28.011.170 | $3.600.000 | 13 | 0 | $1.621 | 1620 |
| Desinfectante / cloro | 22 | 5 | $36.884.049 | $16.250.200 | 15 | 0 | $1.315 | 2292 |
| Papel higiénico (incl. jumbo) | 18 | 1 | $26.490.293 | $500.000 | 23 | 0 | $7.672 | 1814 |
| Bolsas plásticas (otras) | 18 | 7 | $25.388.595 | $10.247.560 | 57 | 8 | $761 | 131 |
| Jabón | 18 | 5 | $33.654.128 | $11.259.405 | 16 | 0 | $4.341 | 745 |
| Esponjas / paños | 18 | 2 | $35.523.116 | $9.000.000 | 18 | 0 | $300 | 874 |
| Escobas / palas / traperos | 18 | 0 | $30.578.166 | $0 | 9 | 0 | $1.584 | 616 |
| Bolsas de basura | 17 | 3 | $24.424.332 | $3.160.000 | 18 | 2 | $3.199 | 216 |
| Desodorante ambiental | 15 | 1 | $22.330.935 | $1.500.000 | 9 | 0 | $1.391 | 273 |
| Guantes desechables | 14 | 2 | $24.565.653 | $466.188 | 18 | 0 | $687 | 510 |
| Servilletas | 7 | 0 | $9.365.028 | $0 | 272 | 32 | $1.782 | 87 |
| Colación: galletas, jugos, agua, snacks | 6 | 2 | $6.349.973 | $2.250.000 | 365 | 27 | $1.500 | 664 |
| Toallitas húmedas | 6 | 0 | $17.724.500 | $0 | 9 | 0 | $1.217 | 34 |
| Contenedor/bandeja plumavit (prohibido) | 5 | 2 | $2.592.015 | $643.000 | 57 | 8 | $52 | 199 |
| Bolsas de papel | 5 | 2 | $2.368.080 | $740.000 | 23 | 4 | $13 | 128 |
| Insecticidas | 5 | 0 | $9.912.884 | $0 | 2 | 0 | $2.106 | 270 |
| Vaso plástico / espumado / 120-200 cc | 4 | 1 | $6.792.944 | $4.535.000 | — | — | $27 | 348 |
| Plato plástico | 4 | 0 | $2.757.944 | $0 | — | — | $60 | 55 |
| Cafetería: café, té, azúcar, endulzante | 2 | 1 | $4.314.625 | $3.614.625 | 378 | 19 | $2.304 | 3132 |
| Cubierto plástico | 2 | 0 | $1.375.166 | $0 | — | — | $15 | 124 |
| Revolvedor / agitador de madera | 0 | 0 | $0 | $0 | 17 | 8 | $3,3 (caja de 1.000) | 10 |
| Mantel de papel | 1 | 0 | $900.000 | $0 | 44 | 2 | $1.900 | 9 |
| Film / aluminio / envoltura | 1 | 0 | $1.390.450 | $0 | 6 | 0 | $2.745 | 18 |

En la sombra pesan mucho las compras de **aseo** (cloro, jabón, limpiadores, esponjas, escobas): con papel, bolsas, guantes y esas 6 familias de aseo se cotizarían completas **50 compras por $76 M** en 3 días. Pero es otro negocio, con químicos, muchos productos distintos y bastante competencia (sección 4).

---

## 3. Histórico de Compra Ágil (cot_ofertas jun-nov, rubros desechables y papel)

De 3.515 compras, **1.201** piden al menos un producto nuestro (vaso, plato, cubiertos, bombilla, contenedor). **372** ya se podrían cotizar completas. Los 15 productos que más se piden junto con lo nuestro son estos:

| # | Producto genérico | Compras | Monto de esas compras | Mediana por línea (unidad variable) | n |
|---|---|---|---|---|---|
| 1 | Galletas dulces o pastelitos | 278 | $217.997.519 | $751 | 185 |
| 2 | Edulcorantes o azúcares | 260 | $204.974.255 | $1.300 (azúcar 1 kg) | 66 |
| 3 | Café | 220 | $172.544.738 | $5.708 | 20 |
| 4 | Servilletas de papel | 162 | $127.726.258 | $1.600 (paquete) | 44 |
| 5 | Bolsitas de té | 161 | $114.627.785 | $3.990 | 21 |
| 6 | Jugos y néctar envasados | 157 | $130.682.386 | $1.681 | 13 |
| 7 | Agua mineral | 139 | $110.471.875 | $1.325 | 14 |
| 8 | Servilletas | 111 | $80.689.316 | $1.630 (paquete) | 34 |
| 9 | Café instantáneo | 105 | $70.123.678 | $8.390 | 5 |
| 10 | Té instantáneo | 85 | $71.127.852 | $2.366 | 10 |
| 11 | Nueces o frutos secos | 81 | $84.124.050 | $4.399 | 23 |
| 12 | Toallas de papel | 67 | $37.416.218 | $2.498 | 559 |
| 13 | Agua | 67 | $41.533.434 | $2.700 | 37 |
| 14 | Dulces | 64 | $70.156.162 | $2.500 | 41 |
| 15 | Cereales en barra | 64 | $59.637.513 | $244 | 4 |

Fuera de los alimentos, después vienen bolsas de basura (197), desinfectantes (196), jabones (161) y bolsas plásticas (109); más abajo, bandejas y fuentes (62), mantel (36), bolsas de papel (23) y agitadores (17).

**Cuántas compras se completarían con cada grupo de productos** (histórico de 6 meses; la sombra son 3 días):

| Si agregamos… | Compras CA completas (hist.) | Monto | Sombra 15-17 dic |
|---|---|---|---|
| nada (hoy) | 372 | $332,8 M | — |
| servilletas | 404 (+32) | $344,0 M | 0 |
| papel (servilleta + toalla + higiénico) | 412 (+40) | $346,5 M | 7 · $6,3 M |
| papel + revolvedor + bolsa de papel + mantel | 428 (+56) | $352,2 M | 9 · $7,0 M |
| papel + cafetería | 441 (+69) | $369,8 M | 8 · $9,9 M |
| papel + cafetería + colación | 625 (+253) | $486,1 M | 10 · $12,1 M |
| papel + bolsas de basura y plásticas + guantes | 425 (+53) | $366,5 M | 20 · $20,4 M |
| lo anterior + 6 familias de aseo | 429 (+57) | $369,0 M | 50 · $76,0 M |

Y aparte está el **rubro de solo papel**: 398 compras en 6 meses por $404 M (203 en la RM, 130 en la V y 65 en la VI), aunque con mucha competencia (mediana de 14,5 ofertas).

---

## 4. Precios comparables por formato (oc_items RM/V/VI jun-nov, sin atípicos)

| Formato | Mediana | n | Costo máx. (÷1,25) |
|---|---|---|---|
| Servilleta cóctel, paquete de 151-300 ($/u) | $4,67 | 159 | $3,74 |
| Servilleta mesa/lunch, paquete de 151-300 ($/u) | $9,71 | 90 | $7,77 |
| Toalla interfoliada doble hoja ($/hoja) | $5,34 | 487 | $4,27 |
| Toalla en rollo doble hoja ($/m) | $20,41 | 725 | $16,33 |
| Papel higiénico jumbo doble hoja ($/m) | $6,93 | 719 | $5,54 |
| Papel higiénico jumbo hoja simple ($/m) | $3,54 | 715 | $2,83 |
| Bolsa de basura 50x70 ($/u) | $31,7 | 943 | $25,4 |
| Bolsa de basura 70x90 ($/u) | $58,9 | 965 | $47,1 |
| Bolsa de basura 80x110 ($/u) | $93,0 | 604 | $74,4 |
| Bolsa de basura 110x120 ($/u) | $271 | 105 | $217 |
| Guante de nitrilo, caja de 100 | $3.388 | 405 | $2.710 |
| Guante de vinilo, caja de 100 | $2.355 | 54 | $1.884 |
| Guante de látex, caja de 100 | $3.922 | 84 | $3.138 |
| Vaso plástico 120 cc ($/u) | $20,0 | 34 | $16,0 |
| Vaso plástico 200 cc ($/u) | $22,0 | 82 | $17,6 |
| Vaso plástico 250 cc ($/u) | $55,0 | 31 | $44,0 |
| Revolvedor ($/u, caja de 1.000) | $3,3 | 10 | $2,64 |
| Bolsa de papel ($/u; muy dispersa, p25 $7 y p75 $50) | $14 | 109 | $11 |
| Mantel de papel (rollo o unidad; poca muestra) | $2.000 | 9 | $1.600 |
| Té, caja de 100 bolsitas | $4.223 | 20 | $3.378 |
| Azúcar, 1 kg | $1.300 | 48 | $1.040 |

Los precios del papel vienen de `papel-formatos-2026-12-16.md`; los demás salen del mismo corte de atípicos, sobre líneas con el formato en la especificación.

---

## 5. Ranking: qué agregar

Ordenado por compras desbloqueadas × monto y por lo fácil que es conseguirlo con proveedores ya contactados.

| # | Producto | Por qué | Costo máx. para competir | Proveedor ya contactado | Facilidad |
|---|---|---|---|---|---|
| 1 | **Servilletas** (cóctel y mesa) | 272 de 1.201 compras CA con lo nuestro; +32 completas ($11,2 M); 7 en la sombra | $3,74/u cóctel · $7,77/u mesa | COMAAC (a pedido, contado, mín. $50.000), Comcer (pide alta de cliente), Alfaflex (fábrica). Ya en el catálogo como SER-PAP-01, sin costo | Alta: solo falta pedir precio |
| 2 | **Toalla de papel interfoliada / rollo** | La que más falta en la sombra: 28 compras, $32,4 M | $4,27/hoja · $16,33/m | Los mismos (TOA-PAP-01, sin costo) | Alta |
| 3 | **Papel higiénico jumbo** | 18 compras en la sombra ($26,5 M); rubro de solo papel: 398 compras, $404 M | $5,54/m doble · $2,83/m simple | Los mismos (PAP-HIG-01, sin costo) | Alta, aunque con mucha competencia (14,5 ofertas) |
| 4 | **Completar formatos del rubro**: vaso de 120 cc (4 oz), plato de 18 cm, pote de papel | Félix Bulnes hoy ($4,5 M, solo faltaba el vaso de 120 cc); La Pintana y La Ligua ayer | Vaso 120 cc: $16/u | Esquina Blanca (preguntar si tiene vaso de papel de 4 oz); PLA-CAR-18 y POT-PAP-12 ya están en el catálogo sin costo | Alta si es de papel. De plástico sería con Darnel, y choca con la regla de «solo madera, papel y cartón» |
| 5 | **Bolsas de basura** (50x70, 70x90, 80x110) | 17 compras en la sombra ($24,4 M); 3 compras de solo bolsas ($3,2 M); 197 en el histórico junto a otras cosas | $25 / $47 / $74 por unidad | Ninguno confirmado (preguntar a Omnipack) | Media. Son de plástico, aunque no de servicio de alimentos: decide Eddy |
| 6 | **Guantes desechables** (nitrilo o vinilo, caja de 100) | 14 en la sombra ($24,6 M); 18 en el histórico | $2.710 nitrilo · $1.884 vinilo | Ninguno | Media-baja: los guantes de examen y quirúrgicos tienen control del ISP; los de manipulación de alimentos, no |
| 7 | **Bolsas de papel** y **mantel de papel** | Bolsa: 23 compras CA, +4 completas. Mantel: 44 compras CA ($43 M) | Bolsa ~$11/u · mantel ~$1.600 | Esquina Blanca u Omnipack (por confirmar) | Media. Son de papel y caben en la ley |
| 8 | **Cafetería** (café, té, azúcar, endulzante) | La familia más pedida junto a lo nuestro: 378 de 1.201 ($324 M); sumando colación, +184 compras completas ($116 M) | Té $3.378 la caja de 100 · azúcar $1.040 el kg | Ninguno (sería un mayorista de abarrotes) | Decisión de negocio: es alimento, hoy queda fuera de `empresa.md`. Revisar si guardarlo exige autorización sanitaria de bodega |

**Lo que no conviene ahora:**
- **Revolvedor:** desbloquea 8 compras CA, pero el Estado paga $3,3/u y el costo de referencia de Mozzen es $3,19, sobre el máximo de $2,64.
- **Plumavit:** prohibido.
- **Kit de aseo** (cloro, jabón, limpiadores): mucho volumen en la sombra, pero es otro rubro.

---

## 6. Avisos sobre el motor de calce

**Corrección (17-dic, commit b676c75):** estos calces falsos son de corridas anteriores al arreglo del 16-dic a las 14:34 (commit 64db9e0). El calce actual ya los rechaza. Quedaron fijados con pruebas y desde ahora el SHADOW_LOG guarda `items_sin_calce`. «Plato de loza» todavía calza con PLA-CAR-23, porque no se detecta el material loza.

Estos calces son falsos, así que algunas compras «en parte» no lo son:
- «Productos para lavar platos» (lavalozas) calza con el **plato de cartón** PLA-CAR-23: 625-422, 591-62 y 746874-22.
- «Cabezales de esponjas» calza con el **vaso** VAS-PAP-08: 4373-86.
- «Máquinas expendedoras de raciones» (dispensador de jugos) calza con el vaso: 1057499-433.
- «Vajillas de servicio» (tapas térmicas) calza con el **bowl** BOW-KRA-1000: 5153-2298.
- «Cuchillos cartoneros» calza con el **cuchillo de madera** (`\bcuchillo`): 133 compras históricas.
- En 1704-4273 se leyó un «rociador gatillo 500» como si fuera un vaso.

Sacando esos, ayer hubo 4 parciales reales (La Pintana, La Ligua x2 y Nogales, que es clínica) y no 10.
