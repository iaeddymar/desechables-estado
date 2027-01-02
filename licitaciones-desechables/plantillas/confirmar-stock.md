# Confirmar stock con el proveedor · antes de cotizar

Paso obligatorio de cada oferta (SKILL.md, Paso 4). Lo envía el dueño, uno por proveedor, por WhatsApp o correo. Corto: los proveedores no responden mensajes largos. Sin precios objetivo: solo se pregunta si se mantiene **su** precio de lista.

`python3 scripts/sistema.py cotizar {código}` lo deja ya lleno en `trabajo/ofertas/{código}/confirmar-stock.md`.

## WhatsApp / correo

```
Hola, buenos días. Soy Edison Marchant.

Estoy por cotizar una compra y antes necesito confirmar con ustedes stock y precio para:
- {producto 1}: {cantidad} u (su precio ${precio} neto del {fecha de su lista})
- {producto 2}: {cantidad} u (su precio ${precio} neto del {fecha de su lista})

Sería para entregar en {comuna} dentro de los próximos días hábiles. ¿Tienen stock hoy y se mantiene el precio? ¿Hasta cuándo me los mantienen? Si pueden responderme hoy, mejor.

Muchas gracias,
Edison Marchant
```

Asunto si va por correo: `Confirmar stock: {producto principal}`.

## Qué hacer con la respuesta

| Respuesta | Qué se hace |
|---|---|
| Sí hay stock, mismo precio | `python3 scripts/sistema.py stock {código} --proveedor "{proveedor}" --si --nota "WA 10:15"` |
| Sí hay stock, otro precio | Actualizar `CATALOGO_COSTOS.csv`, correr `shadow --dias 7 --max-paginas 40` y `cotizar`, y registrar el sí |
| No hay stock / no responde antes del cierre menos 2 horas | `stock ... --no`; probar con el proveedor alternativo de `informes/lista-final-proveedores-2026-12-21.md` o descartar |

La confirmación vale 24 horas. Si el proveedor da otro plazo por escrito, agregar `--vigencia-horas 72` (máximo 168) y decirlo en `--nota`. Guardar captura o correo de la respuesta en `trabajo/ofertas/{código}/`.
