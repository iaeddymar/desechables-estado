# Papel: comparación por formato (solo referencia)

Generado el 16-dic-2026 desde `oc_items` de `trabajo/historico/historico.db` (órdenes de compra históricas, todas las modalidades).
**No es tope del motor**: servilletas, papel higiénico y toalla siguen fuera del tope (`FAMILIAS_SIN_MEDIDA`).

Cómo se normalizó: se lee la especificación (o el nombre si no hay); rollos en $/metro = precio ÷ (rollos × metros por rollo; 1 rollo si no dice);
interfoliada y servilleta en $/unidad = precio ÷ (hojas o unidades por paquete × paquetes si es caja). Se descartan dispensadores, kits, textos de bases
(más de 220 caracteres) y líneas de menos de $50. Antes de las estadísticas se sacan atípicos (más de 3 × p75 o menos de p25 ÷ 3),
igual que el tope del motor. Las filas «no normalizable» muestran el precio de la línea tal cual, solo para ver cuántas hay.

Precios netos unitarios en CLP. `n CA` = cuántas de esas líneas son de Compra Ágil.


## Papel higiénico ($/metro)

| Formato | Hoja / tipo | n | n CA | p25 | mediana | p75 |
|---|---|---|---|---|---|---|
| doméstico (<100 m/rollo) | doble hoja | 226 | 108 | 8,14 | 9,22 | 10,67 |
| doméstico (<100 m/rollo) | hoja s/d | 80 | 60 | 9,42 | 11,98 | 19,34 |
| doméstico (<100 m/rollo) | hoja simple | 175 | 16 | 5,16 | 5,61 | 6,33 |
| jumbo (≥100 m/rollo) | doble hoja | 719 | 139 | 6,66 | 6,93 | 7,43 |
| jumbo (≥100 m/rollo) | hoja s/d | 314 | 243 | 3,18 | 4,27 | 10,80 |
| jumbo (≥100 m/rollo) | hoja simple | 715 | 54 | 3,11 | 3,54 | 4,24 |
| sin metros (no normalizable) | doble hoja | 40 | 37 | 1.300 | 1.800 | 8.235 |
| sin metros (no normalizable) | hoja s/d | 226 | 208 | 1.345 | 2.400 | 5.950 |
| sin metros (no normalizable) | hoja simple | 2 | 2 | 1.783 | 1.892 | 2.000 |

## Servilleta ($/unidad)

| Formato | Hoja / tipo | n | n CA | p25 | mediana | p75 |
|---|---|---|---|---|---|---|
| paquete 151-300 u | coctel | 159 | 38 | 4,01 | 4,67 | 5,17 |
| paquete 151-300 u | mesa/lunch | 90 | 16 | 8,57 | 9,71 | 10,45 |
| paquete 151-300 u | s/d | 150 | 101 | 3,22 | 4,41 | 7,33 |
| paquete 151-300 u, ~20-25 cm | coctel | 16 | 16 | 3,66 | 4,64 | 5,62 |
| paquete 151-300 u, ~20-25 cm | mesa/lunch | 4 | 4 | 5,37 | 6,62 | 8,00 |
| paquete 151-300 u, ~20-25 cm | s/d | 36 | 32 | 3,50 | 4,83 | 6,79 |
| paquete 151-300 u, ~30-33 cm | coctel | 1 | 1 | 6,90 | 6,90 | 6,90 |
| paquete 151-300 u, ~30-33 cm | mesa/lunch | 11 | 11 | 6,30 | 12,85 | 16,85 |
| paquete 151-300 u, ~30-33 cm | s/d | 10 | 7 | 11,95 | 12,85 | 14,52 |
| paquete 51-150 u | coctel | 16 | 4 | 3,87 | 4,50 | 9,01 |
| paquete 51-150 u | mesa/lunch | 1 | 1 | 40,58 | 40,58 | 40,58 |
| paquete 51-150 u | s/d | 33 | 31 | 6,80 | 8,32 | 12,90 |
| paquete 51-150 u, otra medida | mesa/lunch | 1 | 1 | 466,67 | 466,67 | 466,67 |
| paquete 51-150 u, otra medida | s/d | 1 | 1 | 781,00 | 781,00 | 781,00 |
| paquete 51-150 u, ~20-25 cm | coctel | 3 | 3 | 3,70 | 7,48 | 7,51 |
| paquete 51-150 u, ~20-25 cm | s/d | 1 | 1 | 40,00 | 40,00 | 40,00 |
| paquete 51-150 u, ~30-33 cm | s/d | 1 | 0 | 16,24 | 16,24 | 16,24 |
| paquete >300 u | coctel | 1 | 1 | 4,72 | 4,72 | 4,72 |
| paquete >300 u | mesa/lunch | 19 | 0 | 9,66 | 9,77 | 10,53 |
| paquete >300 u | s/d | 11 | 11 | 4,50 | 6,83 | 7,50 |
| paquete >300 u, otra medida | s/d | 1 | 1 | 41,18 | 41,18 | 41,18 |
| paquete >300 u, ~20-25 cm | coctel | 3 | 3 | 0,52 | 5,24 | 7,78 |
| paquete >300 u, ~20-25 cm | mesa/lunch | 1 | 1 | 9,43 | 9,43 | 9,43 |
| paquete >300 u, ~20-25 cm | s/d | 1 | 1 | 9,88 | 9,88 | 9,88 |
| paquete >300 u, ~30-33 cm | mesa/lunch | 1 | 1 | 17,62 | 17,62 | 17,62 |
| paquete >300 u, ~30-33 cm | s/d | 1 | 1 | 20,00 | 20,00 | 20,00 |
| paquete ≤50 u | coctel | 92 | 17 | 5,98 | 6,46 | 7,00 |
| paquete ≤50 u | mesa/lunch | 10 | 6 | 8,40 | 15,82 | 17,72 |
| paquete ≤50 u | s/d | 53 | 33 | 8,00 | 10,00 | 12,00 |
| paquete ≤50 u, otra medida | s/d | 3 | 1 | 6,32 | 40,32 | 40,32 |
| paquete ≤50 u, ~20-25 cm | coctel | 8 | 7 | 6,25 | 9,51 | 11,30 |
| paquete ≤50 u, ~20-25 cm | mesa/lunch | 3 | 3 | 10,40 | 12,75 | 37,42 |
| paquete ≤50 u, ~20-25 cm | s/d | 18 | 15 | 6,12 | 9,38 | 59,80 |
| paquete ≤50 u, ~30-33 cm | coctel | 1 | 1 | 4,16 | 4,16 | 4,16 |
| paquete ≤50 u, ~30-33 cm | mesa/lunch | 5 | 5 | 10,00 | 14,26 | 27,00 |
| paquete ≤50 u, ~30-33 cm | s/d | 16 | 10 | 14,00 | 17,00 | 24,00 |
| sin N° por paquete (no normalizable) | coctel | 10 | 8 | 690 | 978 | 1.500 |
| sin N° por paquete (no normalizable) | mesa/lunch | 6 | 6 | 843 | 927 | 1.099 |
| sin N° por paquete (no normalizable) | s/d | 163 | 123 | 812 | 1.431 | 2.000 |

## Toalla ($/m o $/hoja)

| Formato | Hoja / tipo | n | n CA | p25 | mediana | p75 |
|---|---|---|---|---|---|---|
| interfoliada ($/hoja) | doble hoja | 487 | 58 | 5,12 | 5,34 | 5,72 |
| interfoliada ($/hoja) | hoja s/d | 27 | 19 | 4,00 | 5,25 | 6,00 |
| interfoliada ($/hoja) | hoja simple | 76 | 6 | 4,32 | 4,96 | 5,61 |
| interfoliada sin N° de hojas | doble hoja | 10 | 10 | 806 | 1.042 | 1.304 |
| interfoliada sin N° de hojas | hoja s/d | 28 | 17 | 1.214 | 1.602 | 15.300 |
| interfoliada sin N° de hojas | hoja simple | 1 | 0 | 2.671 | 2.671 | 2.671 |
| rollo ($/m) | doble hoja | 725 | 164 | 18,43 | 20,41 | 23,54 |
| rollo ($/m) | hoja s/d | 551 | 416 | 9,75 | 17,60 | 28,66 |
| rollo ($/m) | hoja simple | 1084 | 116 | 11,80 | 13,27 | 15,11 |
| sin metros ni hojas (no normalizable) | doble hoja | 35 | 32 | 1.286 | 2.378 | 4.868 |
| sin metros ni hojas (no normalizable) | hoja s/d | 386 | 297 | 1.000 | 1.976 | 3.406 |
| sin metros ni hojas (no normalizable) | hoja simple | 5 | 5 | 1.800 | 1.990 | 5.175 |
