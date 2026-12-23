/* "La sfida dei tre regni": gioco sulle citazioni, a tutto schermo.
   Dati: window.APPROFONDIMENTI (citazioni) e window.GIOCO_DATI (gioco-dati.js).
   Si apre con un clic su un elemento [data-gioco]. Funziona da file://, senza rete. */
(function () {
'use strict';

const DURATE = { breve: { n: 4, nome: 'Breve' }, media: { n: 6, nome: 'Media' }, lunga: { n: 10, nome: 'Lunga' } };
const MODI = {
  misto: { nome: 'Misto', d: 'Un po’ e un po’' },
  dove: { nome: 'Dove siamo?', d: 'Indovina il canto e il momento' },
  completa: { nome: 'Completa il verso', d: 'Scegli il finale giusto' }
};
const CANT = { inferno: 'Inferno', purgatorio: 'Purgatorio', paradiso: 'Paradiso' };
const TEMPO = 30, SKEY = 'dc-gioco';

const ROMAN = n => { const m = [[10, 'X'], [9, 'IX'], [5, 'V'], [4, 'IV'], [1, 'I']]; let r = ''; m.forEach(([v, s]) => { while (n >= v) { r += s; n -= v; } }); return r; };
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const mischia = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const piatto = s => s.toLowerCase().normalize('NFD').replace(/[^a-z]/g, '');

/* ---------- logica (senza DOM) ---------- */
function citazioni(appr) {
  const a = (appr || []).find(x => x.tipo === 'citazioni'), per = {};
  if (a) a.citazioni.forEach(c => { per[c.id] = c; });
  return per;
}
const luogo = c => CANT[c.cantica] + ', Canto ' + ROMAN(c.canto);
const chiaveCanto = c => c.cantica + '-' + c.canto;

/* quattro luoghi: quello giusto + tre di canti diversi (almeno uno o due della stessa cantica) */
function opzioniDove(d, cit, G) {
  const c = cit[d.id], giusto = chiaveCanto(c), per = {};
  Object.keys(G.momenti).forEach(id => { const x = cit[id]; if (x && chiaveCanto(x) !== giusto) (per[chiaveCanto(x)] = per[chiaveCanto(x)] || []).push(x); });
  /* "vuolsi così colà" torna identico davanti a Minosse (Inf. V) */
  if (d.id === 'inf-3') delete per['inferno-5'];
  const altri = mischia(Object.keys(per)).map(k => mischia(per[k])[0]);
  const stessa = altri.filter(x => x.cantica === c.cantica).slice(0, 2);
  const resto = altri.filter(x => !stessa.includes(x)).slice(0, 3 - stessa.length);
  const voce = (x, ok) => ({ ok: ok, t: luogo(x), s: G.momenti[x.id] });
  return mischia([voce(c, true)].concat(stessa.concat(resto).map(x => voce(x, false))));
}
function opzioniCompleta(d) {
  return mischia([{ ok: true, t: d.fine }].concat(d.falsi.map(f => ({ ok: false, t: f }))));
}
/* mazzo di n domande: nessuna ripetizione finché il mazzo non è finito */
function mazzo(n, modo, G) {
  const carte = [];
  G.domande.forEach(d => { if (modo !== 'completa') carte.push({ d: d, tipo: 'dove' }); if (modo !== 'dove') carte.push({ d: d, tipo: 'completa' }); });
  const out = [];
  while (out.length < n) {
    const giro = mischia(carte), usati = new Set(), dopo = [];
    giro.forEach(c => { const k = c.d.testo; if (usati.has(k)) dopo.push(c); else { usati.add(k); out.push(c); } });
    dopo.forEach(c => out.push(c));
  }
  return out.slice(0, n);
}
function punti(serie, finale) { return (100 + Math.min(serie - 1, 5) * 20) * (finale ? 2 : 1); }

if (typeof module !== 'undefined' && module.exports) { module.exports = { citazioni, opzioniDove, opzioniCompleta, mazzo, punti, luogo, chiaveCanto, piatto, DURATE, MODI }; return; }

/* ---------- interfaccia ---------- */
let root = null, stage = null, cit = {}, G = null, S = null, timer = null, aperto = false, prima = null, inerti = [], saltaPop = false, vista = 'setup';
const set = { nomi: ['', ''], durata: 'media', modo: 'misto', tempo: false };

function leggiSalvato() { try { return JSON.parse(localStorage.getItem(SKEY) || '{}') || {}; } catch (e) { return {}; } }
function salva(o) { try { localStorage.setItem(SKEY, JSON.stringify(Object.assign(leggiSalvato(), o))); } catch (e) {} }

function crea() {
  root = document.createElement('div');
  root.className = 'gk'; root.id = 'gioco'; root.hidden = true;
  root.setAttribute('role', 'dialog'); root.setAttribute('aria-modal', 'true'); root.setAttribute('aria-label', 'La sfida dei tre regni');
  root.innerHTML = '<header class="gk-top"><span class="gk-brand">La sfida dei tre regni</span><span class="gk-info" id="gkInfo"></span><button type="button" class="btn gk-x" data-gk="esci">Esci</button></header>' +
    '<main class="gk-stage" id="gkStage" tabindex="-1"></main>' +
    '<div class="gk-conf" id="gkConf" hidden><div class="gk-box" role="alertdialog" aria-label="Uscire dal gioco?"><h2>Uscire dal gioco?</h2><p>La partita in corso andrà persa.</p><div class="gk-row"><button type="button" class="btn pri" data-gk="resta">Continua a giocare</button><button type="button" class="btn" data-gk="chiudi">Esci</button></div></div></div>';
  document.body.appendChild(root);
  stage = root.querySelector('#gkStage');
  root.addEventListener('click', clic);
  root.addEventListener('input', e => { const i = e.target.dataset.nome; if (i !== undefined) set.nomi[+i] = e.target.value; });
}

function apri() {
  G = window.GIOCO_DATI; cit = citazioni(window.APPROFONDIMENTI);
  if (!G || !Object.keys(cit).length) return;
  if (!root) crea();
  if (aperto) return;
  aperto = true; prima = document.activeElement;
  inerti = Array.from(document.body.children).filter(el => el !== root && !el.inert && el.tagName !== 'SCRIPT');
  inerti.forEach(el => { el.inert = true; });
  document.documentElement.classList.add('gk-lock');
  root.hidden = false;
  const s = leggiSalvato();
  if (s.nomi && s.nomi.length) set.nomi = s.nomi.slice(0, 6);
  if (DURATE[s.durata]) set.durata = s.durata;
  if (MODI[s.modo]) set.modo = s.modo;
  set.tempo = !!s.tempo;
  try { history.pushState({ gioco: 1 }, '', location.href); } catch (e) {}
  schermoSetup();
}
function chiudi(daPop) {
  if (!aperto) return;
  aperto = false; fermaTimer(); S = null;
  root.hidden = true; root.querySelector('#gkConf').hidden = true;
  inerti.forEach(el => { el.inert = false; });
  document.documentElement.classList.remove('gk-lock');
  if (!daPop && history.state && history.state.gioco) { saltaPop = true; history.back(); }
  if (prima && prima.focus) prima.focus({ preventScroll: true });
}
const inPartita = () => !!S && vista !== 'fine' && vista !== 'setup';
function chiediUscita() {
  if (!inPartita()) { chiudi(); return; }
  fermaTimer(true);
  root.querySelector('#gkConf').hidden = false;
  root.querySelector('[data-gk="resta"]').focus();
}
function resta() {
  root.querySelector('#gkConf').hidden = true;
  if (vista === 'domanda' && S.tempo) avviaTimer();
}

function mostra(nome, html, info) {
  vista = nome; root.dataset.vista = nome;
  stage.innerHTML = '<div class="gk-wrap gk-' + nome + '">' + html + '</div>';
  root.querySelector('#gkInfo').textContent = info || '';
  stage.scrollTop = 0;
  const f = stage.querySelector('[data-focus]');
  (f || stage).focus({ preventScroll: true });
}

function scelta(gruppo, val, attuale, titolo, sotto) {
  return '<button type="button" class="gk-opt" data-gk="scegli" data-g="' + gruppo + '" data-v="' + val + '" aria-pressed="' + (val === attuale) + '"><b>' + titolo + '</b>' + (sotto ? '<small>' + sotto + '</small>' : '') + '</button>';
}
function schermoSetup() {
  S = null; fermaTimer();
  const campi = set.nomi.map((n, i) => '<div class="gk-nome"><input type="text" data-nome="' + i + '" value="' + esc(n) + '" maxlength="18" placeholder="Giocatore ' + (i + 1) + '" aria-label="Nome del giocatore o squadra ' + (i + 1) + '" autocomplete="off">' +
    (set.nomi.length > 1 ? '<button type="button" class="btn" data-gk="togli" data-v="' + i + '" aria-label="Togli il giocatore ' + (i + 1) + '">&times;</button>' : '') + '</div>').join('');
  mostra('setup', '<h1>La sfida dei tre regni</h1><p class="gk-lead">Riconosci le citazioni più celebri della Commedia, da soli o in famiglia.</p>' +
    '<section><h2>Chi gioca?</h2><div class="gk-nomi">' + campi + '</div>' +
    (set.nomi.length < 6 ? '<button type="button" class="btn" data-gk="piu">+ Aggiungi giocatore o squadra</button>' : '') + '</section>' +
    '<section><h2>A che cosa?</h2><div class="gk-opts">' + Object.keys(MODI).map(k => scelta('modo', k, set.modo, MODI[k].nome, MODI[k].d)).join('') + '</div></section>' +
    '<section><h2>Quanto dura?</h2><div class="gk-opts">' + Object.keys(DURATE).map(k => scelta('durata', k, set.durata, DURATE[k].nome, DURATE[k].n + ' domande a testa')).join('') + '</div></section>' +
    '<section><h2>Tempo per rispondere</h2><div class="gk-opts">' + scelta('tempo', '0', set.tempo ? '1' : '0', 'Con calma', 'Senza timer') + scelta('tempo', '1', set.tempo ? '1' : '0', TEMPO + ' secondi', 'Allo scadere è errore') + '</div></section>' +
    '<button type="button" class="btn pri gk-go" data-gk="inizia" data-focus>Comincia il viaggio</button>');
}

function inizia() {
  const nomi = set.nomi.map((n, i) => n.trim() || (set.nomi.length === 1 ? 'Viandante' : 'Giocatore ' + (i + 1)));
  salva({ nomi: set.nomi, durata: set.durata, modo: set.modo, tempo: set.tempo });
  const giri = DURATE[set.durata].n;
  S = { giocatori: nomi.map(n => ({ nome: n, punti: 0, serie: 0, giuste: 0, aiuto: true })), giri: giri, turno: 0, modo: set.modo, durata: set.durata, tempo: set.tempo,
    carte: mazzo(giri * nomi.length, set.modo, G), errori: [], ripasso: false, q: null };
  prossimo();
}
const giro = () => Math.floor(S.turno / S.giocatori.length);
const chi = () => S.giocatori[S.turno % S.giocatori.length];
const finale = () => !S.ripasso && giro() === S.giri - 1;
function infoTurno() { return S.ripasso ? 'Ripasso ' + (S.turno + 1) + ' di ' + S.carte.length : 'Domanda ' + (giro() + 1) + ' di ' + S.giri + (finale() ? ' · punti doppi' : ''); }

function prossimo() {
  if (S.turno >= S.carte.length) { if (S.ripasso) fineRipasso(); else fine(); return; }
  const c = S.carte[S.turno];
  S.q = { carta: c, opz: c.tipo === 'dove' ? opzioniDove(c.d, cit, G) : opzioniCompleta(c.d), tolte: [], data: null, resto: TEMPO };
  if (S.giocatori.length > 1 && !S.ripasso) passa(); else domanda();
}
function tabellone() {
  return '<ul class="gk-score">' + S.giocatori.map(p => '<li' + (p === chi() ? ' class="att"' : '') + '><span>' + esc(p.nome) + '</span><b>' + p.punti + '</b></li>').join('') + '</ul>';
}
function passa() {
  mostra('passa', '<p class="gk-kick">' + (finale() ? 'Ultimo giro: i punti valgono doppio' : 'Passate il dispositivo') + '</p><h1>Tocca a ' + esc(chi().nome) + '</h1>' + tabellone() +
    '<button type="button" class="btn pri gk-go" data-gk="pronto" data-focus>Sono pronto</button>', infoTurno());
}
const righe = t => t.split(' / ').map(r => '<span>' + esc(r) + '</span>').join('');
function domanda() {
  const q = S.q, d = q.carta.d, p = chi(), dove = q.carta.tipo === 'dove';
  let testo = d.testo;
  if (!dove) testo = d.testo.slice(0, d.testo.length - d.fine.length - (/\?$/.test(d.testo) ? 1 : 0)).replace(/[\s/]+$/, '') + ' …';
  mostra('domanda', '<div class="gk-head"><p class="gk-kick">' + (S.giocatori.length > 1 || S.ripasso ? esc(p.nome) + ' · ' : '') + (dove ? 'Dove siamo?' : 'Completa il verso') + '</p>' +
    (S.tempo ? '<span class="gk-clock" id="gkClock" role="timer">' + q.resto + '</span>' : '') + '</div>' +
    '<blockquote class="gk-quote">' + righe(testo) + '</blockquote>' +
    '<ol class="gk-answers">' + q.opz.map((o, i) => '<li><button type="button" class="gk-a" data-gk="rispondi" data-v="' + i + '"' + (q.tolte.includes(i) ? ' disabled' : '') + '><span class="n">' + (i + 1) + '</span><span><b>' + righe(o.t) + '</b>' + (o.s ? '<small>' + esc(o.s) + '</small>' : '') + '</span></button></li>').join('') + '</ol>' +
    (S.ripasso ? '' : '<button type="button" class="btn gk-virg" data-gk="aiuto"' + (p.aiuto ? '' : ' disabled') + '>' + (p.aiuto ? 'Aiuto di Virgilio: togli due risposte' : 'Aiuto di Virgilio già usato') + '</button>'), infoTurno());
  if (S.tempo) avviaTimer();
}
function avviaTimer() {
  fermaTimer(true);
  const scade = Date.now() + S.q.resto * 1000;
  timer = setInterval(() => {
    const r = Math.max(0, Math.ceil((scade - Date.now()) / 1000)); S.q.resto = r;
    const el = stage.querySelector('#gkClock'); if (el) { el.textContent = r; el.classList.toggle('poco', r <= 8); }
    if (r <= 0) rispondi(-1);
  }, 250);
}
function fermaTimer() { clearInterval(timer); timer = null; }

function aiuto() {
  const p = chi();
  if (!p.aiuto || S.ripasso || vista !== 'domanda') return;
  p.aiuto = false;
  S.q.tolte = mischia(S.q.opz.map((o, i) => (o.ok ? -1 : i)).filter(i => i >= 0)).slice(0, 2);
  stage.querySelectorAll('.gk-a').forEach((b, i) => { if (S.q.tolte.includes(i)) b.disabled = true; });
  const v = stage.querySelector('.gk-virg'); v.disabled = true; v.textContent = 'Virgilio ha tolto due risposte';
}

function rispondi(i) {
  if (vista !== 'domanda') return;
  const q = S.q; if (q.tolte.includes(i) || i >= q.opz.length) return;
  fermaTimer();
  const p = chi(), ok = i >= 0 && q.opz[i].ok;
  let presi = 0;
  if (ok) { p.serie++; p.giuste++; if (!S.ripasso) { presi = punti(p.serie, finale()); p.punti += presi; } }
  else { p.serie = 0; S.errori.push(q.carta); }
  soluzione(ok, i, presi);
}
function terzinaDi(d) {
  const c = cit[d.id];
  return (c.terzina.length ? c.terzina : G.terzine[d.id]) || d.testo.split(' / ');
}
function soluzione(ok, i, presi) {
  const q = S.q, d = q.carta.d, c = cit[d.id], p = chi();
  const cerca = d.testo.split(' / ').map(piatto);
  const terz = terzinaDi(d).map(r => { const x = piatto(r); return '<span' + (cerca.some(f => x.includes(f) || (x.length > 8 && f.includes(x))) ? ' class="hl"' : '') + '>' + esc(r) + '</span>'; }).join('');
  const sbagliata = !ok && i >= 0 ? '<p class="gk-tua">La tua risposta: <s>' + esc(q.opz[i].t.replace(/ \/ /g, ' ')) + '</s></p>' : '';
  mostra('soluzione', '<p class="gk-esito ' + (ok ? 'si' : 'no') + '" role="status">' + (ok ? 'Giusto!' : i < 0 ? 'Tempo scaduto' : 'Sbagliato') + (presi ? ' <b>+' + presi + '</b>' : '') + '</p>' +
    (ok && p.serie > 1 ? '<p class="gk-serie">' + p.serie + ' risposte giuste di fila</p>' : '') + sbagliata +
    '<p class="gk-luogo">' + esc(luogo(c)) + ' · ' + esc(G.momenti[d.id]) + '</p>' +
    '<blockquote class="gk-terz">' + terz + '</blockquote><p class="gk-spiega">' + esc(G.spiega[d.id]) + '</p>' +
    '<button type="button" class="btn pri gk-go" data-gk="avanti" data-focus>' + (S.turno + 1 >= S.carte.length ? (S.ripasso ? 'Fine del ripasso' : 'Vedi la classifica') : 'Avanti') + '</button>', infoTurno());
}

function regno(p, ord) {
  if (S.giocatori.length === 1) { const q = p.giuste / S.giri; return q >= .7 ? 'Paradiso' : q >= .4 ? 'Purgatorio' : 'Inferno'; }
  if (p.punti === ord[0].punti) return 'Paradiso';
  return p.punti === ord[ord.length - 1].punti ? 'Inferno' : 'Purgatorio';
}
function fine() {
  const ord = S.giocatori.slice().sort((a, b) => b.punti - a.punti), solo = ord.length === 1;
  let extra = '', titolo;
  if (solo) {
    const k = S.durata + '-' + S.modo + (S.tempo ? '-t' : ''), rec = leggiSalvato().record || {}, vecchio = rec[k] || 0, p = ord[0];
    if (p.punti > vecchio) { rec[k] = p.punti; salva({ record: rec }); }
    titolo = 'Il tuo posto: ' + regno(p, ord);
    extra = '<p class="gk-lead">' + p.giuste + (p.giuste === 1 ? ' risposta giusta su ' : ' risposte giuste su ') + S.giri + '. ' + (p.punti > vecchio ? 'Nuovo record!' : 'Record da battere: ' + vecchio + ' punti.') + '</p>';
  } else {
    const primi = ord.filter(p => p.punti === ord[0].punti), ultimi = ord.filter(p => p.punti === ord[ord.length - 1].punti);
    titolo = primi.length === ord.length ? 'Pareggio: tutti in Paradiso!' : primi.length > 1 ? 'Vincono ' + primi.map(p => esc(p.nome)).join(' e ') : 'Vince ' + esc(primi[0].nome) + '!';
    if (primi.length < ord.length) {
      const v = G.domande[Math.floor(Math.random() * G.domande.length)];
      extra = '<section class="gk-pen"><h2>Penitenza per ' + ultimi.map(p => esc(p.nome)).join(' e ') + '</h2><p>In piedi e con voce solenne, davanti a tutti:</p><blockquote class="gk-quote">' + righe(v.testo) + '</blockquote></section>';
    }
  }
  mostra('fine', '<p class="gk-kick">Fine del viaggio</p><h1>' + titolo + '</h1>' +
    '<ol class="gk-rank">' + ord.map(p => { const r = regno(p, ord); return '<li class="r-' + r.toLowerCase() + '"><span class="nm">' + esc(p.nome) + '<small>' + r + ' · ' + p.giuste + (p.giuste === 1 ? ' giusta' : ' giuste') + '</small></span><b>' + p.punti + '</b></li>'; }).join('') + '</ol>' + extra +
    '<div class="gk-row"><button type="button" class="btn pri" data-gk="rivincita" data-focus>Rivincita</button>' +
    (S.errori.length ? '<button type="button" class="btn" data-gk="ripassa">Ripassa gli errori (' + S.errori.length + ')</button>' : '') +
    '<button type="button" class="btn" data-gk="nuova">Nuova partita</button><button type="button" class="btn" data-gk="chiudi">Esci</button></div>');
}
function ripassa() {
  const visti = new Set(), carte = S.errori.filter(c => { const k = c.tipo + c.d.testo; if (visti.has(k)) return false; visti.add(k); return true; });
  S = { giocatori: [{ nome: 'Ripasso', punti: 0, serie: 0, giuste: 0, aiuto: false }], giri: carte.length, turno: 0, modo: S.modo, durata: S.durata, tempo: false, carte: mischia(carte), errori: [], ripasso: true, q: null };
  prossimo();
}
function fineRipasso() {
  const ok = S.giocatori[0].giuste;
  mostra('fine', '<p class="gk-kick">Ripasso finito</p><h1>' + ok + ' su ' + S.carte.length + '</h1><p class="gk-lead">' + (S.errori.length ? 'Ancora qualche verso da fissare.' : 'Li hai presi tutti.') + '</p><div class="gk-row">' +
    (S.errori.length ? '<button type="button" class="btn pri" data-gk="ripassa" data-focus>Ripassa ancora (' + S.errori.length + ')</button>' : '') +
    '<button type="button" class="btn' + (S.errori.length ? '' : ' pri') + '" data-gk="nuova">Nuova partita</button><button type="button" class="btn" data-gk="chiudi">Esci</button></div>');
}

function clic(e) {
  e.stopPropagation();
  const b = e.target.closest('[data-gk]'); if (!b || b.disabled || !aperto) return;
  const v = b.dataset.v;
  switch (b.dataset.gk) {
    case 'esci': chiediUscita(); break;
    case 'resta': resta(); break;
    case 'chiudi': chiudi(); break;
    case 'scegli': {
      const g = b.dataset.g;
      if (g === 'tempo') set.tempo = v === '1'; else set[g] = v;
      stage.querySelectorAll('[data-g="' + g + '"]').forEach(x => x.setAttribute('aria-pressed', x === b)); break;
    }
    case 'piu': if (set.nomi.length < 6) { const y = stage.scrollTop; set.nomi.push(''); schermoSetup(); stage.scrollTop = y; stage.querySelector('[data-nome="' + (set.nomi.length - 1) + '"]').focus({ preventScroll: true }); } break;
    case 'togli': { const y = stage.scrollTop; set.nomi.splice(+v, 1); schermoSetup(); stage.scrollTop = y; break; }
    case 'inizia': inizia(); break;
    case 'pronto': domanda(); break;
    case 'rispondi': rispondi(+v); break;
    case 'aiuto': aiuto(); break;
    case 'avanti': S.turno++; prossimo(); break;
    case 'rivincita': inizia(); break;
    case 'ripassa': ripassa(); break;
    case 'nuova': schermoSetup(); break;
  }
}

/* apertura da un qualunque [data-gioco] della pagina */
document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('[data-gioco]'); if (b) { e.preventDefault(); apri(); } });
/* a gioco aperto le scorciatoie della pagina non devono scattare */
window.addEventListener('keydown', e => {
  if (!aperto) return;
  e.stopPropagation();
  const conf = !root.querySelector('#gkConf').hidden;
  if (e.key === 'Escape') { e.preventDefault(); if (conf) resta(); else chiediUscita(); return; }
  if (conf || e.ctrlKey || e.metaKey || e.altKey) return;
  if (vista === 'domanda' && /^[1-4]$/.test(e.key)) { e.preventDefault(); rispondi(+e.key - 1); }
  else if (vista === 'setup' && e.key === 'Enter' && e.target.tagName === 'INPUT') { e.preventDefault(); inizia(); }
}, true);
/* tasto "indietro" del telefono: chiede conferma invece di cambiare la pagina sotto */
window.addEventListener('popstate', e => {
  if (saltaPop) { saltaPop = false; e.stopImmediatePropagation(); return; }
  if (!aperto) return;
  e.stopImmediatePropagation();
  if (inPartita()) { try { history.pushState({ gioco: 1 }, '', location.href); } catch (x) {} chiediUscita(); }
  else chiudi(true);
}, true);
})();
