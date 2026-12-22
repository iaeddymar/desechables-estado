# 5 · Cómo puntuar una oportunidad (0 a 100)

Sirve para decidir rápido si vale la pena cotizar. Es una guía para Eddy y para el motor; **no reemplaza las reglas duras** (si una regla dura falla, la compra se descarta aunque tenga buen puntaje).

## Filtro previo (sí o no)

Descartar si: monto fuera de $100.000 a $5.000.000, región fuera de 13, 5 y 6, plástico sin equivalente aceptado, pide registro ISP, plazo de entrega imposible, o cierra en menos de 4 horas.

## Puntaje

| Factor | Puntos | Cómo se calcula |
|---|---|---|
| **Holgura de margen** | 0 a 30 | Precio objetivo ÷ ((costo + flete) × 1,25). 1,00 = 10 pts; 1,10 = 20; 1,20 o más = 30. Menos de 1,00 = descartar |
| **Competencia esperada** | 0 a 20 | Oferentes medianos de ese organismo o segmento: 1 a 3 = 20; 4 a 5 = 14; 6 a 7 = 8; 8 o más = 3 |
| **Calce del catálogo** | 0 a 15 | Todos los ítems con proveedor confirmado = 15; todos con referencia sin confirmar = 8; falta alguno = 0 (no se puede cotizar parcial) |
| **Logística** | 0 a 15 | RM = 15; Costa o Sur con otra orden en la ruta esa semana = 12; Costa o Sur sola = 5 |
| **Organismo** | 0 a 10 | Prioritario (Fricke, Calvo Mackenna, Posta Central, Regional Rancagua) = 10; hospital o jardín = 7; otro = 3 |
| **Plazo y requisitos** | 0 a 10 | Plazo de entrega ≥ 3 días y sin documentos especiales = 10; 2 días = 6; 1 día o piden ficha/certificado = 3 |

**Decisión:** 70 o más = cotizar; 55 a 69 = revisar con el proveedor y decidir; menos de 55 = pasar.

## Precio objetivo (de `03-como-se-gana.md`)

| Oferentes esperados | Factor sobre el presupuesto |
|---|---|
| 1 a 2 | 0,97 |
| 3 | 0,92 |
| 4 a 9 | 0,80 |
| 10 a 19 | 0,70 |
| 20 o más | 0,62 |

**Actualizado 21-dic-2026** (backtest de 26 compras, `licitaciones-desechables/informes/practica-oferta-ganadora-2026-12-21.md`; aplicado en el PC, commit fc78c3b). Además, tope por mercado: el precio objetivo nunca pasa del precio ganador de los últimos 90 días (mismo producto y medida, mínimo 5 casos) × cantidad × 0,97. Hoy ese tope funciona en vasos, platos, cubiertos y envases; en papel higiénico, toalla y servilleta todavía no. El piso de margen sigue en 25%.

Van unos 2 puntos bajo la mediana del ganador para quedar primero. Factores calibrados con desechables sep-nov 2026. En extintores usar 0,70 desde 2 oferentes. Recalibrar cada mes.

Como al cotizar no se sabe cuántos van a ofertar, usar la mediana del organismo (tabla en `03-como-se-gana.md`) o, si no hay, la del segmento.

## Ejemplo

Hospital Gustavo Fricke, cubiertos de madera, presupuesto $500.000, costo $260.000, flete Costa prorrateado $20.000. Oferentes esperados 6 → precio objetivo $425.000. Mínimo por regla: ($260.000 + $20.000) × 1,25 = $350.000. Holgura 1,21 → 30 pts. Competencia 6 → 8. Catálogo con referencia sin confirmar → 8. Costa con otra orden → 12. Prioritario → 10. Plazo 3 días → 10. **Total 78: cotizar**, a unos $415.000.

## Cómo pasarlo al motor

El puntaje del radar (`radar.py`) usa hoy rubro, competencia, monto y plazo. Este puntaje agrega holgura de margen, logística y organismo, que el motor ya calcula en `sistema.py`. Queda propuesto para que el hilo que mantiene el motor lo incorpore; este playbook no toca los scripts.
