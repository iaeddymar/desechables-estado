# research/ — descubrimiento de nichos

- `NICHOS_RANKING.md`: resultado de la vuelta 1 (top 5 y descartados, con números).
- `scripts/niche_miner.py`: descarga y mina los ZIP mensuales de cotizaciones de Compra Ágil (datos abiertos, sin ticket). `python3 scripts/niche_miner.py descargar --meses 2026-09 2026-10 2026-11` y luego `minar` y `puntuar`.
- `scripts/niche_miner_browser.js`: la misma lógica para correr en un navegador abierto en transparenciachc.blob.core.windows.net (cuando la máquina no llega a ese host).
- `scripts/puntuar_micronichos.py`: aplica la matriz de puntaje a `data/processed/micronichos_sep-nov2026.csv`.
- `configs/config_nicho_*.json`: mismo formato que `licitaciones-desechables/scripts/categorias.json`, listos para el radar.
- `configs/atributos_onu.json`: logística y SKU por familia ONU, y qué familias se excluyen.
No toca el código del agente de desechables.
