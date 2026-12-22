# 3 · Cómo se gana (datos reales)

**Datos:** cotizaciones de Compra Ágil de septiembre a noviembre de 2026 (datos abiertos de ChileCompra, archivos `COT_2026-09` a `COT_2026-11`), regiones Metropolitana, Valparaíso y O'Higgins, montos de $100.000 a $5.000.000. Números completos en `datos/patrones_sep-nov2026.json`.

| Nicho | Compras | Oferentes (mediana) | Gana el más barato | Ganador / presupuesto | Ticket mediano |
|---|---|---|---|---|---|
| Desechables (todo, incluye algo clínico) | 1.470 | 5 | 77% | 88% | $600.000 |
| Desechables de comida (vasos, platos, cubiertos, envases) | 162 | 7 | 82% | 85% | $400.000 |
| Toldos | 502 | 4 | 83% | 91% | $900.000 |
| Extintores | 392 | 3 | 81% | 74% | $500.000 |

## Las 8 lecciones

1. **Gana el más barato en 4 de cada 5 compras.** El criterio que más registra el comprador es «cotizó todos los productos y su precio total fue el más bajo» (81% de las compras de desechables con criterio registrado).
2. **Cuando no gana el más barato, es porque el barato no cumplía.** En 15% de las compras el criterio fue «cumplen de mejor manera con los requisitos técnicos». Ahí el ganador cobró en promedio 40% más que la oferta más barata. Cumplir exactamente lo pedido (medida, material, cantidad) vale más que bajar precio.
3. **Nunca cotices sobre el presupuesto.** La mitad de las ofertas de desechables pasa el monto disponible y solo el 5% de ellas gana, contra 22% a 29% de las que quedan dentro. Es el error más común y el más fácil de evitar.
4. **Con poca competencia se gana cerca del presupuesto.** Lo que se lleva el ganador según cuántos cotizan (desechables):

   | Oferentes | 1 | 2 | 3 | 4 a 9 | 10 o más |
   |---|---|---|---|---|---|
   | Ganador / presupuesto | 99% | 98% | 95% | 82% a 88% | 76% |

   En extintores el precio cae más rápido: con 2 oferentes ya se gana al 71%.
5. **No gana el que más cotiza, gana el que cotiza bien.** Entre los que cotizaron desechables más de 80 veces en 3 meses, cinco ganaron entre 0% y 6% y dos ganaron 26% y 36%. Mi lectura (no está en los datos): los primeros cotizan genérico o sobre el presupuesto. **El mayor ganador de desechables de la zona es, por su nombre, una persona natural** (43 de 121 cotizaciones, 36%), así que el formato de Eddy compite bien. En extintores los cuatro más fuertes ganan entre 41% y 71% de lo que cotizan.
6. **Mercado repartido:** 440 ganadores distintos en desechables y 160 en toldos en 3 meses. Nadie domina, así que se puede entrar. En extintores hay más concentración (47 ganadores; los 4 primeros ganan 41% a 71% de lo que cotizan).
7. **Todos los ganadores son MiPyme** (el primer llamado es solo para EMT). No hay que competir contra grandes cadenas en Compra Ágil.
8. **Se publica de lunes a viernes**, más los lunes y martes; casi nada el fin de semana. Con cierre a 24 horas, hay que revisar el radar **cada mañana y a mediodía**.

9. **⚠️ El presupuesto puede ser de relleno: manda el precio que ganó antes (lección clave, 22-dic-2026).** Cuando un organismo repite la misma compra (mismo producto, cantidad o código interno) con el mismo presupuesto redondo, ese monto no dice nada del precio real. Caso: Hospital Fricke, 6.000 vasos plásticos 120 cc, presupuesto $1.000.000 todos los meses, y gana siempre a ~$85.680 con IVA ($12 por vaso, 8,6% del presupuesto). Antes de calcular precio: **buscar en el histórico qué ganó ese organismo la última vez por lo mismo** y usar ese precio como techo real. Si nuestro piso de margen queda sobre ese precio, se pasa. Otros casos: Hospital La Florida (presupuesto $1.000.000, compró en $100.388).

## Qué significa para la regla de precio

La regla del negocio es precio ≥ (costo + flete) × 1,25. Con los datos de arriba, el precio que **probablemente gana** es:

> precio objetivo = presupuesto × factor según oferentes esperados (99% si 1 a 2; 95% si 3; 85% si 4 a 9; 75% si 10 o más)

Se cotiza solo si **precio objetivo ≥ (costo + flete) × 1,25**. Si no alcanza, no se cotiza (no se baja el margen). Si alcanza con holgura, se cotiza un poco bajo el precio objetivo para quedar primero.

## Segmentos y organismos (desechables)

- Hospitales: 760 compras, 5 oferentes, ganador al 90% del presupuesto. Es el segmento más grande y paga bien.
- Educación (jardines, SLEP, escuelas): pocas compras (58) pero 4 oferentes y ganador al 94%.
- Municipios: 4 oferentes, ganador al 87%.
- O'Higgins tiene menos competencia (4 oferentes) que RM y Valparaíso (5).

Compradores frecuentes de desechables (3 meses, unidad de compra, oferentes mediana, ganador / presupuesto):

| Unidad | Región | Compras | Oferentes | Ganador / presupuesto |
|---|---|---|---|---|
| Hospital San Juan de Dios (Serv. Salud Occidente) | 13 | 67 | 5 | 80% |
| Hospital San Martín de Quillota | 5 | 51 | 6 | 89% |
| Hospital Dr. Eduardo Pereira | 5 | 39 | 5 | 85% |
| Hospital Dr. Gustavo Fricke | 5 | 37 | 6 | 95% |
| Hospital Luis Tisné | 13 | 14 | 8 | 98% |
| Universidad de Santiago | 13 | 14 | 3 | 90% |
| Hospital San Juan de Dios de Los Andes | 5 | 12 | 6 | 64% |

El Fricke paga casi el presupuesto: confirma que es buen objetivo.

## Límites de estos datos

- Los datos abiertos traen el **total** por oferta, no el precio por producto; el precio unitario solo sale en compras de un producto.
- No dicen si una oferta fue inadmisible; solo quién ganó y el criterio.
- «Desechables (todo)» incluye artículos clínicos desechables que Eddy no vende; la fila «de comida» es la más fiel, pero tiene menos casos.
- No incluye licitaciones L1 (otro archivo de datos abiertos, pendiente).
