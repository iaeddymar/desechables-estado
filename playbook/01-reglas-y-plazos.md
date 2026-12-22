# 1 · Reglas y plazos

Revisado el 16-dic-2026 con fuentes oficiales (al final). Donde algo no está confirmado en la norma, dice **(por confirmar)**.

## Siglas

- **UTM:** unidad tributaria mensual. 100 UTM son unos $6,7 millones según ChileCompra.
- **EMT:** empresa de menor tamaño (micro, pequeña o mediana). Una persona natural con inicio de actividades en primera categoría cuenta como EMT.
- **COT:** código de una Compra Ágil (por ejemplo `1704-4273-COT26`).
- **L1:** licitación pública de menos de 100 UTM.
- **OC:** orden de compra. Es el contrato.

## Lo que vale para las dos

1. **Registro de Proveedores en estado «hábil»**, al cotizar y al recibir la OC (obligatorio desde el 12-dic-2024).
2. **Sin inhabilidades:** sin deudas previsionales o tributarias ni condenas que inhabiliten, y con los dueños bien declarados.
3. **Factura electrónica:** el Estado paga contra factura y la directiva de ChileCompra dice que el pago no puede pasar de **30 días desde la recepción conforme**.
4. **Precios en valor neto** (sin IVA), salvo que la compra diga otra cosa.
5. **No se puede cambiar nada después:** ni cantidad, ni precio unitario, ni producto. ChileCompra y la Contraloría sancionan a los compradores que lo hacen, así que una OC distinta a lo que cotizaste **se rechaza o se pide corregir**, no se acepta «para no molestar».

## Compra Ágil

| Regla | Detalle | Fuente |
|---|---|---|
| Monto | Hasta 100 UTM. Eddy trabaja solo de $100.000 a $5.000.000 | Reglamento art. 97 |
| Primer llamado | Solo EMT y proveedores locales. Si no cotiza ninguna, el organismo puede abrir un segundo llamado a todos | Art. 97 |
| Plazo para cotizar | Mínimo 24 horas desde que se publica. En la práctica: **desechables 24 h (mediana), toldos y extintores 48 h** | Página Compra Ágil + datos |
| Cotizaciones | El comprador pide al menos 3, pero puede comprar con menos | Art. 97 |
| Cómo elige | Puede elegir otra que no sea la más barata, pero **tiene que fundamentarlo en la OC** | Art. 97 |
| Formalización | No hay resolución ni contrato: basta la OC y que tú la aceptes en el sistema | Art. 98 |
| Inadmisibles | Si las cotizaciones pasan el presupuesto o no calzan con lo pedido, debe declararlas inadmisibles y dejar la compra desierta | Directiva 35/2025 (resumen de ChileCompra) |
| Un solo rubro | El comprador no puede mezclar rubros distintos ni partir la compra para eludir el límite | Observatorio ChileCompra |
| Convenio Marco | No necesita revisarlo antes si consigue mejor oferta | Art. 29 y 98 |

**Plazo de entrega típico pedido (días), desechables:** 2 días (32%), 3 (21%), 1 (21%), 5 (18%). Si no puedes entregar en 1 a 3 días hábiles, pierdes 3 de cada 4 compras.

## Licitación L1 (menos de 100 UTM)

| Regla | Detalle | Fuente |
|---|---|---|
| Plazo de publicación | Mínimo **5 días corridos** entre publicación y cierre | Reglamento art. 46 |
| Bases | Mandan las bases: lo que no esté en ellas no se puede exigir, y lo que esté hay que cumplirlo al pie de la letra | Ley 19.886 |
| Prioridad EMT | No hay llamado exclusivo; participa cualquiera | ChileCompra |
| Criterios | Las bases fijan criterios y su peso (precio, plazo, experiencia, calidad técnica, etc.). Debe haber regla de desempate. No pueden dar puntos por cumplir obligaciones legales | Art. 55 |
| Errores formales | Solo si las bases lo permiten, el comprador puede pedir que salves errores u omisiones **formales**, con plazo corto. **El precio no se puede corregir** | Art. 56 |
| Garantía de seriedad | Solo se exige en licitaciones sobre 5.000 UTM, así que en L1 no aplica | Art. 52 |
| Garantía de fiel cumplimiento | Las bases pueden eximirla; en montos bajos casi nunca se pide **(por confirmar en cada bases)** | Art. 42 |
| Foro de preguntas | Hay fecha límite para preguntar; las respuestas son parte de las bases | Bases tipo |
| Extensión | Si al cierre hay 2 ofertas o menos, algunas se extienden 2 días hábiles (campo `ExtensionPlazo`) | API Mercado Público |
| Si no aceptas la OC | El organismo puede adjudicar al siguiente puntaje dentro de 60 días | Art. 58 |
| Adjudicación | Por resolución fundada, con acta o informe de evaluación publicado | Ley 19.886 |

## Lo que la norma no fija y hay que mirar en cada compra

- Plazo para aceptar la OC: acéptala **el mismo día** que llega. Si no, el comprador puede cancelarla y elegir a otro.
- Multas por atraso: aparecen en las bases de L1 y a veces en el detalle de la Compra Ágil.
- Si aceptan «o equivalente» cuando piden una marca.

## Fuentes

- Compra Ágil (ChileCompra): https://www.chilecompra.gob.cl/compraagil/
- Diferencia entre Compra Ágil y L1: https://www.chilecompra.gob.cl/2025/04/cual-es-la-diferencia-entre-una-compra-agil-y-una-l1/
- Directivas 2025 (incluye la N°35 de Compra Ágil): https://www.chilecompra.gob.cl/2025/12/conoce-las-nuevas-directivas-de-compras-publicas-con-recomendaciones-para-el-procedimiento-de-compra-agil-y-lineamientos-para-mas-eficiencia-en-las-contrataciones-del-estado/
- Reglamento, Decreto 661 de Hacienda (copia ACHM): https://achm.cl/wp-content/uploads/2025/03/Decreto-661-Hacienda.pdf
- Malas prácticas detectadas en Compra Ágil: https://www.chilecompra.gob.cl/2025/06/investigacion-del-observatorio-revela-modificacion-indebida-de-montos-y-cantidades-en-procesos-de-compra-agil/
