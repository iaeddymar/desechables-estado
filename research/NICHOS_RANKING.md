# Ranking de nichos para Compra Ágil (vuelta 1)

**Datos:** cotizaciones de Compra Ágil de datos abiertos ChileCompra (CC0), publicadas entre sep y nov de 2026. 118.777 compras en RM, Valparaíso, O'Higgins y Maule (1,97 millones de filas de ofertas). Solo compras de $100.000 a $2.500.000.
**Fecha:** 15-dic-2026. **Scripts:** `scripts/niche_miner.py` (Python, con los ZIP) y `scripts/niche_miner_browser.js` (la misma lógica corriendo en el navegador, que fue lo que se usó porque la nube no llega al host de los ZIP).

## Hallazgo principal

Los desechables, el nicho actual, **tienen más competencia que sus vecinos**: mediana de 6 oferentes y solo 31% de compras con 3 o menos. Menaje de cocina, material didáctico, arte y blancos tienen mediana de **3 a 4 oferentes y 41% a 51% de compras con 3 o menos**, con los mismos compradores (hospitales, salas cuna, DAEM y SLEP).

Lo opuesto pasa con papel higiénico y toallas (mediana 14 oferentes, 7% con 3 o menos), bolsas de basura (11), EPP clínico (9), curaciones (8) y pilas (8). Esos quedan descartados aunque compren mucho.

## Tabla comparativa (por mes, promedio sep-nov 2026)

| Nicho | Compras/mes | Monto/mes | Ticket mediano | Oferentes (mediana) | % con ≤3 oferentes | Mejor región | Puntaje* |
|---|---|---|---|---|---|---|---|
| **1. Menaje y utensilios de cocina** | 344 (+56 loza) | $255 MM | $500 mil | 4 (loza: 3) | 41% (loza 51%) | Maule loza 73% | 8,1 |
| **2. Material didáctico y juguetes** | 192 | $161 MM | $600 mil | 4 | 42% | Maule 49% | 6,7 |
| **3. Arte y manualidades** | 87 | $69 MM | $500 mil | 4 | 43% | O'Higgins 65% | 6,5 |
| **4. Blancos y mantelería** | 129 | $85 MM | $380-550 mil | 4 | 42-46% | O'Higgins 48-54% | 5,8-6,3 |
| **5. Ferretería menor (solo O'Higgins)** | 61 en VI | — | $700 mil | 3 en VI | 51% en VI | O'Higgins | 7,3 (todo) |
| *Referencia: desechables (actual)* | 251 | $197 MM | $550 mil | 6 | 31% | O'Higgins 45% | 7,1 |
| *Oficina y escritorio* | 786 | $545 MM | $500 mil | 7 | 24% | — | 7,8 |
| *Aseo e higiene* | 484 | $364 MM | $564 mil | 9 | 18% | — | 6,6 |
| *Papel higiénico y toallas* | 59 | $32 MM | $400 mil | 14 | 7% | — | 3,7 |

\* Puntaje 1-10 con la matriz de Eddy **sin la variable de margen** (frecuencia 25, competencia 20, logística 15, SKU 10, reescalado). El margen todavía no se puede puntuar bien: la dispersión de ofertas sube sola cuando hay más oferentes, así que premia a los nichos más competidos. Falta el precio mayorista real (paso 3). Detalle en `data/processed/ranking_micronichos.csv`.

Oficina tiene buen puntaje por puro volumen, pero con 7 oferentes de mediana no es un nicho de baja competencia. Queda como referencia.

En todos los nichos el ganador se lleva entre el 86% y el 92% del presupuesto disponible (mediana). O sea, **el Estado no está empujando el precio hacia abajo**: gana quien cotiza ordenado y completo, no necesariamente el más barato.

## Fichas

### 1. Menaje y utensilios de cocina institucional
- **Qué es:** ollas, sartenes, tablas de picar, termos, bandejas de acero o melamina, tazas, jarros, vajilla de loza o melamina, cubiertos de acero. Lo que usan casinos de hospital y salas cuna, y que se repone por rotura y desgaste.
- **Por qué:** mismo comprador que los desechables (Hospital Gustavo Fricke, Hospital de Los Andes, Hospital Luis Calvo Mackenna) con menos competencia. 401 proveedores distintos ganaron, y el más grande se llevó solo 31 compras en 90 días: mercado muy fragmentado.
- **Compradores top (salud y educación):** Municipalidad de Mostazal (33), Municipalidad de Talca (28), Hospital Dr. Gustavo Fricke (27), Hospital de Los Andes (18), Hospital Luis Calvo Mackenna (15), Municipalidad de Quinta de Tilcoco (12).
- **Códigos ONU:** 52151704, 52152102, 52152101, 52152006, 52151617, 52152010.
- **Mayoristas a cotizar:** importadores de menaje gastronómico en Santiago centro y Meiggs; distribuidores de equipamiento HORECA. *Por validar con precio real.*
- **Requisitos ocultos:** loza y vidrio se quiebran en el despacho (embalaje). Si piden "apto para contacto con alimentos", tener la ficha del fabricante. Sin registro ISP.
- **Config:** `configs/config_nicho_menaje_cocina.json`

### 2. Material didáctico y juguetes para educación inicial
- **Qué es:** juegos de encaje, bloques, rompecabezas, juegos de mesa, títeres y material pedagógico para jardines, salas cuna y primer ciclo.
- **Por qué:** 77% de las compras viene de educación y municipios (DAEM). Compras con fondos SEP que se repiten en marzo y en el segundo semestre.
- **Compradores top:** SLEP Santa Corina (47), Municipalidad de Curicó (26), Municipalidad de Talca (20), SLEP Maule Costa (15), Municipalidad de Paine (14), SLEP Margamarga (10).
- **Ganadores frecuentes (competencia a mirar):** Aula Editores (27), Pius Babys (23), Plastimar (20).
- **Códigos ONU:** 60141006, 60141101, 60141102.
- **Requisitos ocultos:** los juguetes para menores de 3 años deben cumplir norma de seguridad (piezas pequeñas, pinturas sin plomo, D.S. 114). Pedir certificado al importador.
- **Config:** `configs/config_nicho_didactico_jardines.json`

### 3. Arte y manualidades fungible
- **Qué es:** cartulina, goma eva, témperas, plasticina, papel lustre y kraft, pinceles, lápices de colores, pegamento en barra.
- **Por qué:** liviano, no se rompe, no vence y es fácil de despachar. En O'Higgins el 65% de las compras tiene 3 oferentes o menos.
- **Compradores top:** Subsecretaría de Educación (8), Municipalidad de Huechuraba (7), Hospital Carlos Van Buren (4), Hospital de Linares (4), Hospital Padre Hurtado (4). Los hospitales lo compran para talleres de salud mental y pediatría.
- **Códigos ONU:** 14121503, 14111610, 60123001, 60121236, 60121124, 44121707, 60105704.
- **Mayoristas:** librerías mayoristas de Santiago centro. *Por validar.*
- **Requisitos ocultos:** témperas y plasticina para niños: pedir que sean no tóxicas (sello o ficha). Nada más.
- **Config:** `configs/config_nicho_arte_manualidades.json`

### 4. Blancos hospitalarios y mantelería
- **Qué es:** sábanas, frazadas, cubrecamas, almohadas, toallas de baño y de mano, manteles.
- **Por qué:** hospitales psiquiátricos y de larga estadía reponen ropa de cama todo el año. En O'Higgins hubo 82 compras en 90 días con 48% de 3 oferentes o menos.
- **Compradores top:** Hospital Gustavo Fricke (12), Subsecretaría de Educación (8), Hospital Carlos Van Buren (7), Hospital Psiquiátrico El Peral (6), Hospital de Melipilla (4).
- **Requisitos ocultos:** las sábanas quirúrgicas son otro producto (estériles, desechables) y quedan fuera. Revisar si piden ignífugo o un gramaje específico.
- **Config:** `configs/config_nicho_blancos_manteleria.json`

### 5. Ferretería menor y eléctrico de mantención, solo O'Higgins
- **Qué es:** cerraduras, candados, enchufes, alargadores, ampolletas y tubos LED, cinta aisladora, herramientas básicas.
- **Por qué:** en todo el territorio tiene 5 a 6 oferentes, pero **en O'Higgins baja a 3 y el 51% de las compras tiene 3 o menos**. Calza con la idea de ir a la Sexta, donde compite menos gente.
- **Compradores:** hospitales y CESFAM de la VI región, municipios y DAEM.
- **Riesgo:** muchos SKU distintos por compra (SKU puntaje 5). Conviene un solo mayorista con catálogo amplio.
- **Config:** `configs/config_nicho_ferreteria_ohiggins.json`


## Vuelta 2: prueba de margen (15-dic)

**Resultado: el margen de 25% no queda probado en ningún nicho comprando a precio retail o de lote retail.** En los productos sueltos que pude comparar, el Estado paga lo mismo o menos que el retail:

| Producto | Estado paga (c/IVA, unidad) | Cantidad, oferentes | Costo de referencia (c/IVA) | Margen después de flete* |
|---|---|---|---|---|
| Frazada 1,5 plaza, lote grande | $4.178 | 350 u, 11 oferentes | $6.000 (lote 50, Falabella) | negativo |
| Frazada 1,5 plaza, lote chico | $9.151 | 10 u, 4 oferentes | $6.000 | 21% |
| Frazada polar clínica | $10.591 | 6 u, 1 oferente | $6.000 | 24% |
| Plasticina 12 colores Torre | $952 | 85 u, 3 oferentes | $1.590 (Jumbo) | negativo |
| Bloques magnéticos 60 piezas | $15.512 | 35 u, 16 oferentes | $24.990 (Paris, oferta) | negativo |

\* Flete supuesto: $12.000 por despacho. Detalle y casos sin precio confirmado (goma eva, mantel spandex, termo sifón, alargador) en `data/processed/margen_vuelta2.csv`.

**Qué significa:**
1. Los multiplicadores de 1,8x a 4x **no aparecen en productos estándar sueltos**. Los compradores grandes (300 a 400 unidades) pagan bajo el retail. El margen solo se acerca a 25% en **lotes chicos (menos de 50 unidades) y con pocos oferentes**.
2. El margen tiene que salir del **costo de importador o fabricante**, que suele estar bastante bajo el retail. Sin esas listas de precios, ningún nicho pasa la regla de 25%.
3. **Límite de los datos:** las compras de arte, didáctico y menaje casi siempre son listas de muchos productos, y los datos abiertos solo traen el total de cada oferta, no el precio por ítem. Solo se puede sacar un precio unitario limpio cuando la compra pide un solo producto, y esos casos son pocos (1 a 17 por producto en 90 días). Para precios por ítem de las listas hay que leer los adjuntos de cada ficha (API con ticket o en la web).

**Siguiente paso recomendado:** pedir listas de precios mayoristas (con RUT) a 2 o 3 distribuidores por nicho y volver a correr esta tabla. Para frazadas y blancos, a fabricantes textiles nacionales. Para arte, a distribuidores mayoristas de librería. Para didáctico, a importadores de juguetes.

## Vuelta 3: barrido de todas las categorías, todo Chile (16-dic)

**Método.** Tomé las 169.757 compras ágiles de sep a nov 2026 en todo Chile que piden **un solo producto**, porque ahí el precio unitario se puede medir (total ofertado dividido por la cantidad). Saqué servicios, alimentos, fármacos, vehículos, computación y laboratorio, y busqué bienes con pocos oferentes, mucho volumen y precio unitario bajo comprado por cientos. Ese es el patrón de los desechables: el cubierto que se paga a $53 y se compra a $10-15.

**Nicho nuevo más fuerte: reconocimientos y premiación** (medallas, galvanos, trofeos, piochas, lanyards y marcos de diploma). Calza con el patrón de los desechables:

| Producto | Compras de 1 producto en 90 días | Monto/mes | Oferentes (mediana) | Precio ganador (mediana) | Cantidad típica | Costo de referencia |
|---|---|---|---|---|---|---|
| Medallas | 335 | $68 MM | 4 | **$1.904** (P25 $1.308) | 100 | China US$0,50-1,00 (~$470-940) puesto en fábrica. Retail Chile $2.963 |
| Galvanos | 572 | $110 MM | 5 | $21.301 | 14 | por cotizar |
| Lanyards y llaveros | 94 | $19 MM | 5 | $1.488 | 200 | por cotizar |
| Piochas y pines | 50 | $12 MM | 5 | $2.559 | 200 | por cotizar |
| Trofeos | 65 | $17 MM | 4 | $40.001 | 17 | por cotizar |
| Marcos de diploma | 78 | $13 MM | 6 | $2.618 | 60 | por cotizar |

- Con el universo completo (compras de varios productos incluidas, RM, V, VI y Maule) los galvanos suman $91 MM al mes y las medallas $88 MM, con una mediana de 4 oferentes.
- **Margen:** la medalla se adjudica a una mediana de $1.904. Importada cuesta entre $470 y $940 en fábrica, lo que da **2x a 4x** antes de flete y aduana. Comprada en una tienda chilena ($2.963) se pierde plata. O sea, el margen existe solo con importación directa o con un fabricante local de grabado.
- **Riesgo:** casi todo va personalizado (logo, grabado). Hay que tener stock de medallas genéricas y un taller de grabado láser o sublimación que responda en 3 a 5 días. La demanda es estacional: graduaciones en nov-dic, Fiestas Patrias en sep y eventos deportivos municipales.
- **Compradores:** municipios (Curicó, Paine, Pozo Almonte), la Subsecretaría de Educación, SLEP y universidades. Los hospitales no.

**Segundo nicho nuevo: libros escolares e infantiles (plan lector).** 335 compras de un solo producto en 90 días, $87 MM al mes, mediana de **3 oferentes y 61% con 3 o menos**, la competencia más baja de los bienes masivos. Precio ganador mediano de $14.399 por libro (25 a 30 libros por compra). SKU con ISBN y logística liviana. Compran la Subsecretaría de Educación, SLEP Santa Corina, Curicó y la Universidad de Chile. El margen depende del descuento que dé la editorial o la distribuidora a un revendedor. **Por confirmar.**

**Tercero: toldos plegables 3x3.** 345 compras, $76 MM al mes, mediana de 4 oferentes y 49% con 3 o menos. Precio ganador mediano de $51.170. Es voluminoso pero no frágil. Lo compran sobre todo municipios para ferias. Costo por cotizar.

**Descartados en el barrido** (pocos oferentes, pero no calzan con la matriz): mantención de extintores, baños químicos, arriendo de buses y publicaciones en diarios, porque son servicios. Suturas, trócares y cánulas, porque son técnicos y exigen ISP. Las gift cards, porque son un producto financiero.

**Límites:** la región de O'Higgins quedó mezclada con "otras" en esta vuelta, porque el nombre de la región se cortó al guardarlo. Lo corrijo en la próxima corrida. Todavía no llegan listas de precios de los proveedores contactados: el único correo recibido en kitpyme.cl es una respuesta automática de BO Packaging. Datos: `data/processed/vuelta3_nichos_nacional.csv`.

## Toldos a fondo (16-dic)

**Veredicto: el 25% aguanta en la RM y en compras de 6 o más toldos. No aguanta en regiones con pedidos chicos de toldos simples, salvo que se junten varias entregas en un solo viaje.**

### Qué compra el Estado (todo Chile, sep-nov 2026, compras de un solo producto)
- 446 compras de toldos (sin arriendos). 3x3 es la medida dominante (203), seguida de 3x6 (25). Mediana de 4 a 5 oferentes, y 41% a 47% con 3 o menos.
- **Toldo 3x3 adjudicado** (93 compras con precio por unidad medible): mediana de 4 unidades por compra (P75 12).
  - Simple, sin logo ni paredes: P25 $36.621 y **mediana $45.994**.
  - Con paredes: mediana **$71.400**. Con logo o cenefa impresa: mediana **$95.451**.
- **Qué piden las bases:** estructura metálica plegable tipo araña (17% dice acero o metálica, solo 2% aluminio), lona impermeable con filtro UV (17%), color institucional, logo o cenefa impresa (14%) y paredes laterales (11%).
- **Compradores:** casi todos municipios (Peñaflor, Teno, Talca, La Granja, Quillota, El Quisco, Pozo Almonte, La Serena), además de Gendarmería, la Universidad de Chile, el Servicio del Patrimonio y el SLEP Santa Corina. No son hospitales.

### Estacionalidad (compras ágiles que mencionan toldo, todo Chile)
| dic-25 | ene | feb | mar | abr | may | jun | jul | ago | sep | oct | nov |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 325 | 178 | 157 | 173 | 153 | 157 | 169 | 185 | 238 | 288 | 403 | **532** |

La temporada alta va de **septiembre a diciembre** (Fiestas Patrias, ferias, fin de año) y llega a 3 veces el piso de otoño-invierno (unas 160 al mes). Ojo: estos conteos incluyen compras con otros productos además del toldo.

### Costo y proveedores (intercambiables)
- **Barrio Meiggs por Mayor** (Chile Por Mayor SpA, ventas@chilepormayor.cl): toldo 3x3 azul impermeable a $34.500, **$32.200 desde 3** y 10% menos desde 6 (unos $29.000). Con laterales: $48.000, **$44.800 desde 3**. Precios con IVA.
- **Retail de referencia:** Sodimac (Just Home) $39.990 simple y $59.990 con paredes. En Falabella hay más de 8 vendedores distintos entre $50.990 y $69.990 (Dopa, Tevere, Solmar y otros).
- Hay muchos importadores con el mismo producto genérico: **no hay dependencia de un proveedor**. El logo se imprime en cualquier taller de sublimación o serigrafía.
- En Alibaba un 3x3 cuesta US$37-54 por unidad, sin contar flete ni aduana. Importar no conviene frente a Meiggs.

### Margen con la regla de Eddy: precio ≥ (costo + flete prorrateado) × 1,25
Flete según `STATE.json`, todavía supuesto: RM $15.000 por viaje, Rancagua $50.000 y Viña $60.000.

| Caso | Costo/u | Flete/u | Precio mínimo para 25% | Precio que paga el Estado | ¿Pasa? |
|---|---|---|---|---|---|
| 3x3 simple, RM, 4 u | $32.200 | $3.750 | $44.938 | mediana $45.994 | **Justo** (pasa cerca de la mitad) |
| 3x3 simple, RM, 6+ u | $28.980 | $2.500 | $39.350 | mediana $45.994 | **Sí** |
| 3x3 simple, Rancagua, 4 u | $32.200 | $12.500 | $55.875 | mediana $45.994 | No |
| 3x3 simple, Rancagua, 12 u | $28.980 | $4.167 | $41.434 | mediana $45.994 | **Sí** |
| 3x3 simple, Viña, 4 u | $32.200 | $15.000 | $59.000 | mediana $45.994 | No |
| 3x3 con paredes, RM, 4 u | $44.800 | $3.750 | $60.688 | mediana $71.400 | **Sí** |
| 3x3 con paredes, Rancagua, 4 u | $44.800 | $12.500 | $71.625 | mediana $71.400 | Justo |
| 3x3 con logo, RM, 4 u | $32.200 + impresión* | $3.750 | ~$57.000-63.000 | mediana $95.451 | **Sí, con holgura** |

\* Falta cotizar la impresión de la cenefa con logo. Supuse entre $10.000 y $15.000 por toldo.

**Cómo jugarlo:** cotizar en la RM; en regiones, solo compras de 6 o más unidades o con varias entregas en el mismo viaje. Priorizar los toldos con paredes o con logo, que es donde hay más margen y menos competencia por precio. Concentrarse en septiembre a diciembre. **Pendiente:** confirmar con Meiggs el stock, el peso y la caja (para el flete) y cotizar la impresión de logo en 2 talleres.

## Vuelta 4: nichos con proveedores intercambiables (16-dic)

**Criterio nuevo (Eddy).** Solo productos que vendan varios proveedores en Chile, sin marca exclusiva ni distribuidor único, estándar y de bajo riesgo. Por eso salen medallas y libros. Volví a barrer las 169.757 compras de un solo producto (todo Chile, sep a nov 2026), esta vez por palabra en el detalle, y me quedé con lo que tiene **3 oferentes o menos en al menos 40% de las compras**.

### Qué pasó el filtro y qué no

| Producto | Compras (3 meses) | Oferentes (mediana) | % con ≤3 | Precio unitario mediano | Proveedores intercambiables | Veredicto |
|---|---|---|---|---|---|---|
| **Extintores nuevos** | 157 | 3 | 54% | $75.000 (6 kg: $47.719) | Sí: Fire Master, Chilefire, ECIS, Kastfire, Servext, Max Service y otros. Todos certificados DS 44 | **Entra** |
| Toldos 3x3 | 203 | 4 a 5 | 41-47% | $45.994 | Sí | Entra (ver arriba) |
| Manteles (bistrech y otros) | 179 | 4 | 49% | $42.840 | Sí, talleres de confección | Ya está en blancos |
| Botiquines | 115 | 4 | 47% | $75.025 | Sí, se arman con insumos de cualquier mayorista | Posible, pero cada base pide un contenido distinto |
| Bidones de agua | 276 | 3 | 57% | $4.879 | Sí, plantas purificadoras locales | No: pesado, ticket chico y el negocio es local |
| Ventiladores (pedestal, pared, torre) | 116+31+21 | 6 a 7 | 24-27% | $77.350 | Sí | No: mucha competencia |
| Estufas (gas, eléctricas) | 190 | 4 a 5 | 32-38% | $131.495-213.010 | Sí | No: competencia media y temporada corta |
| Cajas organizadoras | 125 | 5 | 35% | $17.255 | Sí | No: mucha competencia |
| Banderas chilenas | 62 | 5 | 34% | $49.968 | Sí | No: mucha competencia |
| Hervidores, dispensadores, basureros, megáfonos | 145-258 | 7 a 8 | 22-27% | — | Sí | No: mucha competencia |

Los "ventiladores" del código ONU traen ventiladores mecánicos de hospital. Separando los domésticos, la competencia sube a 6 o 7 oferentes.

### Extintores a fondo

- **Qué compran:** sobre todo PQS ABC de 6 kg (mediana 6 unidades por compra, P75 15), también de 10 kg y de CO2. Piden certificación DS 44 y, a veces, soporte o gancho. Saqué las compras de **mantención y recarga**, que son un servicio.
- **Lo que paga el Estado (6 kg):** P25 $35.700, mediana $47.719.
- **Compradores:** Subsecretarías, Dirección de Abastecimiento, FACh, Ejército (Dirección de Logística), SENAPRED, municipios.
- **Costo (precio web, IVA incluido):** Fire Master $30.895 por unidad, con despacho gratis a todo Chile. ECIS pack de 2 a $59.500 (unos $29.750 c/u). Retail: Paris $38.990, Sodimac $44.192-51.990. Falta el precio de distribuidor por volumen (Fire Master tiene programa de distribuidores; ECIS vende por mayor en ventas@ecis.cl).

**Margen (precio ≥ (costo + flete prorrateado) × 1,25, compra de 6 unidades de 6 kg, costo $29.750):**

| Ruta | Flete | Precio mínimo | vs mediana $47.719 |
|---|---|---|---|
| RM | $15.000 | $40.313 | Pasa (+18% sobre el mínimo) |
| Rancagua | $50.000 | $47.604 | Justo |
| Viña | $60.000 | $49.688 | No pasa |
| Despacho directo del proveedor (gratis) | $0 | $37.188 | Pasa en todo Chile |

**Veredicto:** entra. Pasa en la RM y, si el proveedor despacha directo al comprador (Fire Master ya lo hace gratis al detalle), pasa en cualquier región. Es estándar, certificado, no se echa a perder y hay al menos 6 marcas que lo venden. El riesgo es la certificación: hay que entregar el certificado del lote y que el extintor tenga la carga vigente. Config: `configs/config_nicho_extintores.json`.

### Ranking nuevo (con el criterio de proveedores intercambiables)

| # | Nicho | Por qué |
|---|---|---|
| 1 | **Desechables** (base) | Muchos proveedores, ya contactados |
| 2 | **Toldos plegables** | Margen en la RM y en pedidos de 6 o más; temporada sep-dic |
| 3 | **Extintores nuevos** | 3 oferentes, margen ~18% sobre el mínimo en la RM; despacho directo lo abre a regiones |
| 4 | Menaje de cocina | 3-4 oferentes, muchos importadores; falta precio de importador |
| 5 | Blancos y mantelería | 49% de compras con ≤3 ofertas; talleres intercambiables |
| — | Didáctico y arte | Siguen siendo intercambiables, pero el retail no dio margen (vuelta 2) |
| ✗ | Medallas y libros | Descartados por Eddy (dependencia de proveedor) |

## Lo que falta

1. **Listas de precios de importador o fabricante** (ver vuelta 2): con eso se vuelve a calcular el margen.
2. **Afinar las palabras clave.** Los códigos ONU vienen sucios: por ejemplo, el código de "cajas de medicamentos" se usa para comprar medicamentos y el de "tickets" para comprar entradas a parques. Por eso los nichos se armaron por palabras en el título. Algunas palabras todavía traen ruido ("fuente", "silicona", "jarro graduado"), y ya están en `descartar` de cada config.
3. **Conectar los configs al radar.** `radar.py` lee hoy solo `scripts/categorias.json`. Hace falta una opción `--config` (lo está tocando el hilo del sistema autónomo).
4. Repetir con todo Chile y con 12 meses para ver la estacionalidad (marzo es fuerte en educación).
5. **Extintores:** pedir precio de distribuidor a Fire Master y ECIS, y confirmar si despachan directo al comprador con factura a nombre de Eddy.
