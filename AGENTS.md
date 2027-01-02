# Instrucciones para cualquier IA que trabaje aquí

Lee primero `README.md` (estructura y flujo de trabajo) y después `licitaciones-desechables/SKILL.md`. Responde en español simple. Si algo de este archivo choca con otro documento del repositorio, manda este archivo.

## Reglas duras

1. **No inventes** precios, stock, plazos, certificados ni experiencia. Si falta un dato, dilo o márcalo «supuesto».
2. **No envías nada por Eddy.** No entras a Mercado Público, no envías cotizaciones, no aceptas órdenes de compra y no escribes a proveedores ni organismos. Dejas borradores y Eddy decide y envía.
3. **IVA:** el presupuesto de Mercado Público viene **con IVA** y los costos del catálogo son **netos**. Pasa ambos a la misma base antes de comparar.
4. **Precio mínimo:** neto ≥ (costo + flete) × 1,25 bajo $1.500.000, y × 1,20 entre $1.500.000 y $5.000.000. Nada bajo $100.000. Si el precio que gana queda bajo ese piso, la compra se descarta: no se cotiza a pérdida.
5. **Presupuesto de relleno:** si un organismo repite el mismo presupuesto redondo, ese número no dice nada. Mira lo que pagó antes. Ejemplo real: Hospital Fricke publica $1.000.000 por 6.000 vasos de 120 cc y ha pagado cerca de $85.680 con IVA ($12 neto por vaso).
6. **Stock antes de cotizar:** cada proveedor confirma stock y precio por escrito, con menos de 24 horas (o el plazo que el proveedor haya dado por escrito, máximo 7 días, con `--vigencia-horas` y `--nota`). Si cambia el precio en el catálogo, se confirma de nuevo. `sistema.py aprobar` se bloquea sin eso. No quites ni saltes ese bloqueo.
7. **Material:** plástico, papel o madera lo decide cada compra y sus bases. Se ofrece exactamente lo que pide la ficha.
8. **Identidad:** todo va a nombre de Eddy. No menciones otras empresas en cotizaciones, plantillas ni correos.

## Secretos y datos privados

- Nunca escribas claves, tickets ni tokens en archivos, commits o mensajes. Los nombres de las variables están en `licitaciones-desechables/.env.example`, sin valores.
- No subas teléfonos ni nombres de contactos, PDF de proveedores, correos ni la base histórica. Revisa `git status` antes de cada commit.

## Al cambiar código

- Trabaja en una rama y sigue el flujo Git del `README.md`.
- Haz cambios chicos. No reemplaces archivos enteros por versiones de otra copia.
- Corre la prueba de lo que tocaste, en `licitaciones-desechables/pruebas/` (sin internet). No borres ni desactives pruebas para que pasen.
- El radar corre solo en el PC de Eddy a las 8:00, 11:00, 14:30 y 17:30. No instales cambios allá durante una pasada, y respalda antes.
- Al terminar, di qué archivos cambiaste y si falta copiarlos al PC.
