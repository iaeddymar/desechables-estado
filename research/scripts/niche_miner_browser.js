// niche_miner_browser.js
// Variante de niche_miner.py que corre DENTRO de un navegador abierto en
// https://transparenciachc.blob.core.windows.net/trnspchc?restype=container&comp=list
// (mismo origen que los ZIP de datos abiertos, así no hay bloqueo CORS).
// Sirve cuando la máquina que analiza no llega a ese host (por ejemplo la nube de Claude).
// Descarga COT_AAAA-MM.zip (cotizaciones de Compra Ágil, CC0), descomprime en streaming
// con DecompressionStream, parsea el CSV (; y comillas, windows-1252) y agrega por código ONU.
// Uso en la consola:  await NM.run(['2026-09','2026-10','2026-11'], 'metropolitana|valpara|higgins|maule');
//                     NM.table(0, 200)   -> filas separadas por | para copiar
window.NM = (() => {
  const KEEP = ["NombreOOPP","NombreUnidaddeCompra","CodigoCotizacion","NombreCotizacion","Region",
    "FechaPublicacionParaCotizar","MontoTotalDisponble","CodigoProducto","NombreProductoGenerico",
    "CantidadSolicitada","Estado","RUTProveedor","RazonSocialProveedor","Tamano","ProveedorSeleccionado","MontoTotal","CodigoOC"];
  const st = { log: [], cot: new Map() };

  function zipEntries(buf) {
    const dv = new DataView(buf); let e = buf.byteLength - 22;
    while (dv.getUint32(e, true) !== 0x06054b50) e--;
    let n = dv.getUint16(e + 10, true), off = dv.getUint32(e + 16, true); const out = [];
    for (let i = 0; i < n; i++) {
      const nl = dv.getUint16(off + 28, true), xl = dv.getUint16(off + 30, true), cl = dv.getUint16(off + 32, true);
      out.push({ name: new TextDecoder().decode(new Uint8Array(buf, off + 46, nl)), csize: dv.getUint32(off + 20, true), lho: dv.getUint32(off + 42, true) });
      off += 46 + nl + xl + cl;
    }
    return out.map(f => { const nl = dv.getUint16(f.lho + 26, true), xl = dv.getUint16(f.lho + 28, true);
      return { ...f, data: new Uint8Array(buf, f.lho + 30 + nl + xl, f.csize) }; });
  }

  async function* rows(stream) {
    const rd = stream.getReader(); let field = '', row = [], inq = false, pq = false;
    while (true) {
      const { value, done } = await rd.read(); if (done) break;
      for (let k = 0; k < value.length; k++) {
        const c = value[k];
        if (inq) { if (pq) { if (c === '"') { field += '"'; pq = false; continue; } inq = false; pq = false; }
                   else if (c === '"') { pq = true; continue; } else { field += c; continue; } }
        if (c === '"' && field === '') { inq = true; continue; }
        if (c === ';') { row.push(field); field = ''; continue; }
        if (c === '\n') { row.push(field.replace(/\r$/, '')); field = ''; yield row; row = []; continue; }
        field += c;
      }
    }
  }

  function add(r, I) {
    const id = r[I.CodigoCotizacion]; let c = st.cot.get(id);
    if (!c) { c = { id, org: r[I.NombreOOPP], uc: r[I.NombreUnidaddeCompra], name: r[I.NombreCotizacion].slice(0, 200), reg: r[I.Region].trim(),
      f: r[I.FechaPublicacionParaCotizar], monto: +r[I.MontoTotalDisponble] || 0, estado: r[I.Estado], oc: '', prods: new Map(), provs: new Map() }; st.cot.set(id, c); }
    const pc = r[I.CodigoProducto];
    if (!c.prods.has(pc)) c.prods.set(pc, { g: r[I.NombreProductoGenerico], q: +r[I.CantidadSolicitada] || 0 });
    const rut = r[I.RUTProveedor];
    if (rut && !c.provs.has(rut)) c.provs.set(rut, { m: +r[I.MontoTotal] || 0, sel: r[I.ProveedorSeleccionado], t: r[I.Tamano], rs: r[I.RazonSocialProveedor] });
    if (r[I.CodigoOC] && r[I.CodigoOC] !== 'NA') c.oc = r[I.CodigoOC];
  }

  async function run(months, regionRx) {
    const rx = new RegExp(regionRx, 'i');
    for (const m of months) {
      const t0 = Date.now();
      const buf = await (await fetch(`/trnspchc/COT_${m}.zip`)).arrayBuffer();
      let n = 0, kept = 0;
      for (const f of zipEntries(buf)) {
        const s = new Blob([f.data]).stream().pipeThrough(new DecompressionStream('deflate-raw')).pipeThrough(new TextDecoderStream('windows-1252'));
        let I = null;
        for await (const r of rows(s)) {
          if (!I) { I = Object.fromEntries(r.map((h, i) => [h, i])); continue; }
          n++; if (!rx.test(r[I.Region] || '')) continue; kept++; add(r, I);
        }
      }
      st.log.push({ month: m, rows: n, kept, secs: (Date.now() - t0) / 1000 });
    }
    return st.log;
  }

  const med = a => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
  const qt = (a, p) => { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(s.length * p))]; };
  const seg = o => /hospital|cesfam|salud|consultorio|cosam|sapu|cecosf|instituto nacional|psiqui|cesam|samu/i.test(o) ? 'salud'
    : /junji|integra|jardin|sala cuna|slep|servicio local de educ|educacion|escuela|liceo|daem/i.test(o) ? 'educ'
    : /municipal/i.test(o) ? 'muni' : /carabineros|gendarmeria|ejercito|armada|fuerza aerea|pdi|policia/i.test(o) ? 'ffaa' : 'otro';
  const regc = r => /metropol/i.test(r) ? '13' : /valpa/i.test(r) ? '5' : /higgins/i.test(r) ? '6' : /maule/i.test(r) ? '7' : 'x';

  function aggregate(minM = 100000, maxM = 2500000, minN = 15) {
    const G = new Map(); const months = new Set();
    for (const c of st.cot.values()) {
      months.add(c.f.slice(0, 7));
      if (c.monto < minM || c.monto > maxM) continue;
      const provs = [...c.provs.values()], np = provs.length, win = provs.find(p => p.sel === 'si');
      const ms = provs.map(p => p.m).filter(x => x > 0);
      const s = seg(c.org + ' ' + c.uc), rg = regc(c.reg), share = 1 / c.prods.size;
      for (const [code, p] of c.prods) {
        let g = G.get(code);
        if (!g) { g = { code, name: p.g, ncot: 0, monto: 0, montoAdj: 0, buyers: new Map(), winners: new Map(), np: [], le3: 0, adj: 0,
          reg: { 13: 0, 5: 0, 6: 0, 7: 0, x: 0 }, seg: { salud: 0, educ: 0, muni: 0, ffaa: 0, otro: 0 }, ratio: [], spread: [], unit: [], ex: [], npReg: { 13: [], 5: [], 6: [], 7: [], x: [] } }; G.set(code, g); }
        g.ncot++; g.monto += c.monto * share; g.buyers.set(c.org, (g.buyers.get(c.org) || 0) + 1);
        if (np) { g.np.push(np); g.npReg[rg].push(np); if (np <= 3) g.le3++; }
        if (win) { g.adj++; g.montoAdj += win.m * share; g.winners.set(win.rs, (g.winners.get(win.rs) || 0) + 1); }
        g.reg[rg]++; g.seg[s]++;
        if (win && c.monto) g.ratio.push(win.m / c.monto);
        if (ms.length >= 2) g.spread.push(Math.max(...ms) / Math.min(...ms));
        if (win && c.prods.size === 1 && p.q > 1) g.unit.push(win.m / p.q);
        if (g.ex.length < 3) g.ex.push(c.name.slice(0, 60));
      }
    }
    const nm = months.size || 1;
    st.agg = [...G.values()].filter(g => g.ncot >= minN).map(g => {
      const top = (m, k) => [...m].sort((a, b) => b[1] - a[1]).slice(0, k);
      const topWin = top(g.winners, 1)[0];
      return { code: g.code, name: g.name, ncot: g.ncot, cotMes: +(g.ncot / nm).toFixed(1), montoMes: Math.round(g.monto / nm), montoAdjMes: Math.round(g.montoAdj / nm),
        ticketMed: null, buyers: g.buyers.size, npMed: med(g.np), npMean: +(g.np.reduce((a, b) => a + b, 0) / (g.np.length || 1)).toFixed(1), le3: +(g.le3 / g.ncot).toFixed(2), adj: +(g.adj / g.ncot).toFixed(2),
        npReg: Object.fromEntries(Object.entries(g.npReg).map(([k, v]) => [k, med(v)])), reg: g.reg, seg: g.seg,
        ratioMed: g.ratio.length ? +med(g.ratio).toFixed(2) : null, spreadMed: g.spread.length ? +med(g.spread).toFixed(2) : null,
        unitN: g.unit.length, unitP25: Math.round(qt(g.unit, .25) || 0), unitP50: Math.round(qt(g.unit, .5) || 0), unitP75: Math.round(qt(g.unit, .75) || 0),
        topWinShare: topWin ? +(topWin[1] / (g.adj || 1)).toFixed(2) : null, nWinners: g.winners.size,
        topBuyers: top(g.buyers, 5).map(([o, n]) => `${o} (${n})`), ex: g.ex };
    }).sort((a, b) => b.montoMes - a.montoMes);
    return { months: [...months].sort(), codes: G.size, kept: st.agg.length };
  }

  const COLS = ['code','name','ncot','cotMes','montoMes','montoAdjMes','buyers','npMed','npMean','le3','adj','r13','r5','r6','r7','npR13','npR5','npR6','npR7','salud','educ','muni','ffaa','otro','ratioMed','spreadMed','unitN','unitP25','unitP50','unitP75','topWinShare','nWinners'];
  function table(from = 0, to = 200, filter = r => +r.code.slice(0, 2) < 70) {
    return st.agg.filter(filter).slice(from, to).map(r => [r.code, r.name, r.ncot, r.cotMes, r.montoMes, r.montoAdjMes, r.buyers, r.npMed, r.npMean, r.le3, r.adj,
      r.reg[13], r.reg[5], r.reg[6], r.reg[7], r.npReg[13], r.npReg[5], r.npReg[6], r.npReg[7], r.seg.salud, r.seg.educ, r.seg.muni, r.seg.ffaa, r.seg.otro,
      r.ratioMed, r.spreadMed, r.unitN, r.unitP25, r.unitP50, r.unitP75, r.topWinShare, r.nWinners].join('|')).join('\n');
  }
  function detail(codes) { return st.agg.filter(r => codes.includes(r.code)).map(r => ({ code: r.code, name: r.name, topBuyers: r.topBuyers, ex: r.ex })); }
  return { run, aggregate, table, detail, COLS, st };
})();
