/* Ascolto dei canti: barra di controllo, evidenziazione e memoria. Il testo da leggere viene da voce.js. */
(function () {
  'use strict';
  var KEY = 'dc-voce', VEL = [0.8, 1, 1.2, 1.4];
  var SENZA_VOCE = 'Su questo dispositivo non c’è una voce italiana.';
  var INTERROTTA = 'La voce si è interrotta. Premi play per riprovare.';
  var ICONE = {
    prec: '<path d="M18 6 9 12l9 6zM6 6v12"/>', play: '<path d="M8 5l11 7-11 7z"/>', pausa: '<path d="M8 5v14M16 5v14"/>',
    succ: '<path d="M6 6l9 6-9 6zM18 6v12"/>', chiudi: '<path d="M6 6l12 12M18 6 6 18"/>'
  };
  var dep, lettore, barra = null, canto = null, vista = '', lista = [], mem = null, mostrato = -1, ultimaT = 0;

  function icona(n) { return '<svg class="i" viewBox="0 0 24 24" aria-hidden="true">' + ICONE[n] + '</svg>'; }
  function carica() {
    var o = null;
    try { o = JSON.parse(localStorage.getItem(KEY)); } catch (e) {}
    if (!o || typeof o !== 'object') o = {};
    if (!o.pos || typeof o.pos !== 'object') o.pos = {};
    if (VEL.indexOf(o.rate) < 0) o.rate = 1;
    if (o.modo !== 'passi') o.modo = 'tutto';
    return o;
  }
  function salva() { try { localStorage.setItem(KEY, JSON.stringify(mem)); } catch (e) {} }

  /* ---------- voci ---------- */
  function italiane() { return dep.synth.getVoices().filter(function (v) { return /^it([-_]|$)/i.test(v.lang); }); }
  /* quella scelta; altrimenti le voci naturali, che suonano molto meglio di quelle di sistema */
  function scegli() {
    var it = italiane();
    return it.filter(function (v) { return v.name === mem.voce; })[0] ||
      it.filter(function (v) { return /natural|neural|online/i.test(v.name); })[0] ||
      it.filter(function (v) { return /google/i.test(v.name); })[0] || it[0] || null;
  }
  function pronta() {
    /* un elenco vuoto significa "non ancora caricato": si prova con lang it-IT */
    if (dep.synth.getVoices().length && !italiane().length) { dep.avvisa(SENZA_VOCE); return false; }
    lettore.imposta({ voce: scegli() });
    return true;
  }
  function elencoVoci() {
    if (!barra) return;
    var sel = barra.querySelector('select'), it = italiane(), v = scegli();
    sel.hidden = it.length < 2;
    sel.textContent = '';
    it.forEach(function (x) { var o = document.createElement('option'); o.value = o.textContent = x.name; sel.appendChild(o); });
    if (v) sel.value = v.name;
  }

  /* ---------- evidenziazione ---------- */
  function elementi(c) { return c.dove.map(function (d) { return document.querySelectorAll(d.s)[d.i]; }).filter(Boolean); }
  function spegni() { Array.prototype.forEach.call(document.querySelectorAll('.voce-ora'), function (e) { e.classList.remove('voce-ora'); }); }
  function accendi(i, scorri) {
    spegni();
    var els = lista[i] ? elementi(lista[i]) : [];
    els.forEach(function (e) { e.classList.add('voce-ora'); });
    if (scorri && els[0]) dep.scorri(els[0]);
  }
  /* il primo passo visibile sotto l'intestazione: chi apre l'ascolto a metà canto parte da dove sta leggendo */
  function primoVisibile() {
    for (var i = 0; i < lista.length; i++) {
      var el = elementi(lista[i])[0], r = el && el.getBoundingClientRect();
      if (r && r.height && r.bottom > 130) return i;
    }
    return 0;
  }

  /* ---------- barra ---------- */
  function q(n) { return barra.querySelector('[data-voce="' + n + '"]'); }
  function aggiorna(st) {
    if (!barra || !lista[st.i]) return;
    var c = lista[st.i], suona = st.s === 'leggendo', prossimo = dep.prossimo();
    if (c.terzine.length) ultimaT = c.terzine[0];
    barra.querySelector('.voce-dove').textContent = canto.titolo + ' · ' + c.etichetta;
    var play = q('play');
    play.innerHTML = icona(suona ? 'pausa' : 'play');
    play.setAttribute('aria-pressed', suona);
    play.setAttribute('aria-label', suona ? 'Pausa' : 'Ascolta');
    q('vel').textContent = mem.rate + 'x';
    q('modo').textContent = mem.modo === 'passi' ? 'A passi' : 'Tutto';
    var next = q('prossimo');
    next.hidden = !(st.s === 'fine' && prossimo);
    if (!next.hidden) next.textContent = 'Canto successivo: ' + prossimo.nome;
  }
  function suStato(st) {
    aggiorna(st);
    if (st.s === 'leggendo') {
      accendi(st.i, st.i !== mostrato);
      mostrato = st.i;
      mem.pos[canto.k] = { vista: vista, id: lista[st.i].id, t: lista[st.i].terzine[0] || ultimaT }; salva();
    } else if (st.s === 'fine') { delete mem.pos[canto.k]; salva(); }   /* finito: la prossima volta si ricomincia */
    if (st.errore) dep.avvisa(INTERROTTA);
  }

  function indiceTerzina(t) {
    for (var i = 0; i < lista.length; i++) if (lista[i].terzine.indexOf(t) >= 0) return i;
    return 0;
  }
  function prepara(id, t) {
    vista = dep.vista();
    lista = Voce.tratti(canto.D, vista, canto.epOf);
    var i = -1;
    lista.forEach(function (c, n) { if (c.id === id) i = n; });
    if (i < 0) i = t ? indiceTerzina(t) : primoVisibile();
    lettore.carica(lista, i);
    accendi(i, i > 0);
    mostrato = -1;   /* al primo play si scorre fino al passo */
  }

  function apri() {
    if (barra) return;
    canto = dep.canto(); if (!canto || !canto.D) return;
    mem = carica();
    barra = document.createElement('div');
    barra.id = 'voce';
    barra.setAttribute('role', 'region');
    barra.setAttribute('aria-label', 'Ascolto del canto');
    barra.innerHTML = '<div class="voce-top"><span class="voce-dove"></span><button data-voce="chiudi" aria-label="Chiudi l’ascolto">' + icona('chiudi') + '</button></div>' +
      '<button class="voce-next" data-voce="prossimo" hidden></button>' +
      '<div class="voce-ctl"><button data-voce="vel" aria-label="Velocità"></button><button data-voce="prec" aria-label="Precedente">' + icona('prec') + '</button>' +
      '<button data-voce="play"></button><button data-voce="succ" aria-label="Successivo">' + icona('succ') + '</button><button data-voce="modo" aria-label="Modo di lettura"></button></div>' +
      '<select aria-label="Voce" hidden></select>';
    barra.addEventListener('click', comando);
    barra.querySelector('select').addEventListener('change', function () {
      mem.voce = this.value; salva(); lettore.imposta({ voce: scegli() }); riprendi();
    });
    document.body.appendChild(barra);
    document.body.classList.add('voce-on');
    lettore.imposta({ rate: mem.rate, modo: mem.modo });
    var p = mem.pos[canto.k] || {};
    ultimaT = p.t || 0;
    prepara(p.vista === dep.vista() ? p.id : null, p.t);
    elencoVoci();
    fuoco();
  }
  /* il fuoco resta sul play, così Spazio mette in pausa invece di premere l'ultimo pulsante toccato */
  function fuoco() { if (barra) q('play').focus({ preventScroll: true }); }
  function chiudi() {
    if (!barra) return;
    var b = barra; barra = null;
    lettore.carica([]);
    spegni();
    b.parentNode.removeChild(b);
    document.body.classList.remove('voce-on');
  }
  /* dopo un cambio di velocità o di voce, il tratto in corso riparte con la nuova scelta */
  function riprendi() { if (lettore.stato().s === 'leggendo') { lettore.pausa(); lettore.play(); } }
  function alterna() {
    if (!barra) return;
    if (lettore.stato().s === 'leggendo') lettore.pausa();
    else if (pronta()) { mostrato = -1; lettore.play(); }
  }
  function pausa() { if (barra) lettore.pausa(); }

  function comando(e) {
    var el = e.target.closest('[data-voce]'); if (!el) return;
    switch (el.getAttribute('data-voce')) {
      case 'play': alterna(); break;
      case 'prec': if (pronta()) lettore.precedente(); break;
      case 'succ': if (pronta()) lettore.successivo(); break;
      case 'vel': mem.rate = VEL[(VEL.indexOf(mem.rate) + 1) % VEL.length]; salva(); lettore.imposta({ rate: mem.rate }); aggiorna(lettore.stato()); riprendi(); break;
      case 'modo': mem.modo = mem.modo === 'passi' ? 'tutto' : 'passi'; salva(); lettore.imposta({ modo: mem.modo }); aggiorna(lettore.stato()); break;
      case 'prossimo': { var p = dep.prossimo(); if (p) { chiudi(); p.vai(); apri(); alterna(); } break; }
      case 'chiudi': chiudi(); break;
    }
    if (e.detail) fuoco();   /* solo col mouse o col dito: da tastiera il fuoco non si sposta */
  }

  /* con la barra aperta, toccare un passo lo legge da lì (i pulsanti restano pulsanti) */
  function suClic(e) {
    if (!barra || !e.target.closest || e.target.closest('[data-act], button, a, #voce')) return;
    if (String(window.getSelection())) return;
    for (var i = 0; i < lista.length; i++) {
      if (elementi(lista[i]).some(function (el) { return el.contains(e.target); })) {
        e.preventDefault(); e.stopPropagation();
        if (pronta()) lettore.vai(i);
        return;
      }
    }
  }

  function vistaCambiata() {
    if (!barra || dep.vista() === vista) return;
    lettore.pausa();
    prepara(null, ultimaT);
  }

  function init(d) {
    dep = d;
    lettore = Voce.creaLettore({ synth: d.synth, Utterance: d.Utterance, onStato: suStato });
    document.addEventListener('click', suClic, true);
    if (d.synth.addEventListener) d.synth.addEventListener('voiceschanged', elencoVoci);
    window.addEventListener('pagehide', function () { d.synth.cancel(); });
  }

  window.VoceUI = { init: init, apri: apri, chiudi: chiudi, alterna: alterna, pausa: pausa, vistaCambiata: vistaCambiata, aperta: function () { return !!barra; } };
})();
