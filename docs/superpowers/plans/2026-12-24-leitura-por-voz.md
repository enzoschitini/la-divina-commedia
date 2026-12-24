# Leitura por voz — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ouvir um canto na página de leitura, com play/pausa, saltos, modo contínuo ou por partes e retomada.

**Architecture:** `voce.js` (sem DOM) transforma os dados do canto em trechos e toca esses trechos com `speechSynthesis`. `voce-ui.js` cuida da barra, do destaque e da memória. `index.html` só liga os dois aos seus ganchos.

**Tech Stack:** HTML/CSS/JavaScript puro, sem bibliotecas. Testes numa página HTML rodada no Edge headless (não há Node nesta máquina).

**Spec:** `docs/superpowers/specs/2026-12-24-leitura-por-voz-design.md`

## Global Constraints

- Site estático, abre com duplo clique (`file://`): scripts clássicos, sem módulos ES, sem servidor, sem bibliotecas, sem arquivos de áudio.
- Voz: `speechSynthesis`, italiano.
- Textos da interface em italiano.
- Nunca falar números de verso, ícones, marcas de nota, rótulos nem os marcadores `**` e `*`.
- Sem a barra aberta, o site se comporta como hoje.
- Posição, velocidade e modo só no aparelho: `localStorage`, chave `dc-voce`; não entram no perfil sincronizado.

## Review Focus

1. Toques rápidos em ⏭: o fim atrasado de uma fala cancelada não pode avançar de novo (Task 2).
2. Vozes que chegam atrasadas, nenhuma voz italiana ou código `it_IT` do Android (Task 3).
3. `localStorage` corrompido ou bloqueado: a leitura funciona sem memória (Task 3).
4. Trocar de vista ou de canto enquanto fala (Task 3).
5. Parágrafo longo sem ponto final: precisa ser dividido assim mesmo (Task 1).

## Como rodar os testes

Todos os comandos partem da raiz do repositório:

```bash
"/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless --disable-gpu --virtual-time-budget=5000 --dump-dom "file:///C:/Users/schit/_repositories/la-divina-commedia/sito%20web/test-voce.html" | grep -E "RESULT|FAIL"
```

Sucesso: uma linha `RESULT: PASS <n>` e nenhuma linha `FAIL`.

---

### Task 1: Trechos a partir dos dados do canto

**Files:**
- Create: `sito web/voce.js`
- Create: `sito web/test-voce.html` (carrega `dati/inferno-01.js` e `voce.js`; helpers `test(nome, fn)` e `eq(obtido, esperado)`; no fim escreve `RESULT: PASS n` ou uma linha `FAIL nome: motivo` por falha em `<pre id="out">`)

**Interfaces:**
- Produces:
  - `Voce.pulisci(s: string): string`
  - `Voce.frasi(s: string, max = 200): string[]`
  - `Voce.tratti(D, vista: 'testo'|'para'|'both'|'riass', epOf: (terzina) => number): Tratto[]`
  - `Tratto = { id: string, etichetta: string, testo: string, dove: {s: string, i: number}[], terzine: number[] }`

Regras de `tratti`:

| vista | um trecho por | id | etichetta | dove |
|---|---|---|---|---|
| testo | terzina | `t<n>` | `terzina <n> di <tot>` | `.terz[data-t="<n>"]` |
| para | parágrafo, só na primeira aparição | `p<n>` | `paragrafo <n> di <tot>` | `#row-<n> .p` |
| both | linha da tela (terzine seguidas com o mesmo `p`, dentro do mesmo episódio); versos e depois o parágrafo, este só na primeira aparição | `r<indice>` | `passo <k> di <tot>` | cada `.terz` da linha e o `.p` da linha (`{s: '#col .row', i: indice}`) |
| riass | cada parágrafo ou item de lista, na ordem da tela: intro, tappe por episódio (o título da tappa vai junto do primeiro bloco), chiusa, senso | `s<indice>` | `parte <k> di <tot>` | `{s: '.rs-intro p'}`, `{s: '#riass-<n> .rs-b, #riass-<n> li'}`, `{s: '.rs-end p'}`, `{s: '#riass-senso p'}`, com o índice em `i` |

Quando o seletor é único, `i` é `0`. Em `riass`, `terzine` é `[]`.

- [ ] **Step 1: Escrever os testes que falham** (com `D = CANTI['inferno-1']` e `epOf = t => D.episodi.findIndex(e => t.da >= e.da && t.da <= e.a)`)

```js
test('testo: uma terzina por trecho', () => { const x = Voce.tratti(D, 'testo', epOf); eq(x.length, D.terzine.length);
  eq(x[0].testo, 'Nel mezzo del cammin di nostra vita\nmi ritrovai per una selva oscura,\nché la diritta via era smarrita.');
  eq(x[0].id, 't1'); eq(x[0].etichetta, 'terzina 1 di ' + D.terzine.length); });
test('para: cada parágrafo uma vez', () => eq(Voce.tratti(D, 'para', epOf).length, D.paragrafi.length));
test('both: versos antes da paráfrase', () => { const t = Voce.tratti(D, 'both', epOf)[0].testo;
  eq(t.indexOf('Nel mezzo') === 0, true); eq(t.indexOf('A metà del percorso') > 0, true); });
test('riass: intro primeiro, sem asteriscos', () => { const x = Voce.tratti(D, 'riass', epOf);
  eq(x[0].dove[0], {s: '.rs-intro p', i: 0}); eq(x.some(c => c.testo.includes('*')), false); });
test('pulisci', () => eq(Voce.pulisci('**Dante** e *Virgilio*'), 'Dante e Virgilio'));
test('frasi sem pontuação respeitam o máximo', () => { const s = 'parola '.repeat(100).trim(), f = Voce.frasi(s, 200);
  eq(f.every(x => x.length <= 200), true); eq(f.join(' '), s); });
```

- [ ] **Step 2: Rodar e ver falhar** (`FAIL`, `Voce is not defined`)
- [ ] **Step 3: Implementar em `voce.js`** como `window.Voce`. `frasi` corta em `. ; : ! ?` e quebras de linha, junta pedaços curtos até `max` e, se um pedaço passar de `max`, corta no último espaço.
- [ ] **Step 4: Rodar e ver passar**
- [ ] **Step 5: Commit** — `git add "sito web/voce.js" "sito web/test-voce.html"`; `feat: aggiungi la preparazione dei tratti per l'ascolto`

### Task 2: Motor de leitura

**Files:** Modify `sito web/voce.js`, `sito web/test-voce.html`

**Interfaces:**
- Consumes: `Voce.frasi`, `Tratto`
- Produces: `Voce.creaLettore({ synth, Utterance, onStato })` com `carica(tratti, i = 0)`, `play()`, `pausa()`, `vai(i)`, `precedente()`, `successivo()`, `imposta({rate?, voce?, modo?: 'tutto'|'passi'})`, `stato(): {s: 'fermo'|'leggendo'|'attesa'|'fine', i: number}`. `onStato(stato)` é chamado a cada mudança; um erro de fala chega como `{s:'fermo', i, errore: string}`.

Regras: cada frase vira um `Utterance` com `lang = 'it-IT'`; guardar a referência da fala atual (o Chrome perde eventos se ela for coletada). Toda `cancel()` incrementa uma geração, e eventos de gerações antigas são ignorados. `pausa()` cancela e o próximo `play()` recomeça o trecho atual. `vai(i)` limita `i` à lista e sempre fala. Em `passi`, ao terminar fica em `attesa` no mesmo índice, e `play()` lê o seguinte. O fim do último trecho dá `fine`, e `play()` em `fine` volta ao primeiro.

- [ ] **Step 1: Testes que falham.** `synth` falso: `speak(u)` guarda em `fila`, `cancel()` conta chamadas; o teste dispara `u.onend()` à mão.

```js
test('tutto avança sozinho', () => { L.carica(tre); L.play(); fim(); eq(L.stato(), {s:'leggendo', i:1}); });
test('passi espera o toque', () => { L.imposta({modo:'passi'}); L.carica(tre); L.play(); fim();
  eq(L.stato(), {s:'attesa', i:0}); L.play(); eq(L.stato(), {s:'leggendo', i:1}); });
test('fim atrasado de fala cancelada é ignorado', () => { L.carica(tre); L.play(); const velha = fila.at(-1);
  L.successivo(); velha.onend(); eq(L.stato().i, 1); });
test('pausa recomeça o trecho', () => { L.carica(tre, 1); L.play(); L.pausa(); L.play(); eq(fila.at(-1).text, tre[1].testo); });
test('limites e fim', () => { L.carica(tre); L.precedente(); eq(L.stato().i, 0); L.vai(2); fim(); eq(L.stato().s, 'fine');
  L.play(); eq(L.stato().i, 0); });
```

- [ ] **Step 2: Rodar e ver falhar**
- [ ] **Step 3: Implementar `creaLettore` em `voce.js`**
- [ ] **Step 4: Rodar e ver passar**
- [ ] **Step 5: Commit** — `feat: aggiungi il lettore vocale`

### Task 3: Barra, destaque e memória

**Files:** Create `sito web/voce-ui.js`, `sito web/voce.css`; modify `sito web/test-voce.html`

**Interfaces:**
- Consumes: `Voce.tratti`, `Voce.creaLettore`
- Produces: `VoceUI.init(dep)`, `VoceUI.apri()`, `VoceUI.chiudi()`, `VoceUI.aperta(): boolean`, `VoceUI.alterna()` (play/pausa), `VoceUI.vistaCambiata()`
- `dep = { synth, Utterance, canto(): {k, D, titolo, epOf}, vista(): string, scorri(el), prossimo(): {nome, vai()} | null, avvisa(msg) }`

Barra `#voce` (criada em `body`): texto `<titolo> · <etichetta>`; botões com `data-voce` = `prec`, `play`, `succ`, `vel` (0.8, 1, 1.2, 1.4), `modo` (`Tutto` / `A passi`), `chiudi`; `<select>` de voz só quando há mais de uma italiana; botão `Canto successivo: <nome>` só em `fine`. Voz italiana: `lang` que casa com `/^it([-_]|$)/i`; atualizar em `voiceschanged`. Lista de vozes não vazia e sem italiana: `avvisa('Su questo dispositivo non c’è una voce italiana.')` e não ler. Erro de fala: `avvisa('La voce si è interrotta. Premi play per riprovare.')`.

Destaque: classe `voce-ora` nos elementos de `dove`; `scorri` no primeiro. Com a barra aberta, um clique (fase de captura) num elemento de um trecho lê a partir dele, sem abrir o painel de detalhes; cliques em `[data-act]` e botões seguem normais.

Memória `dc-voce`: `{rate, modo, voce, pos: {<k>: {vista, id, t}}}`, leitura e escrita dentro de `try`. Ao abrir: mesma vista → trecho com o `id`; outra vista → primeiro trecho que contém a terzina `t`; sem correspondência → 0. Abrir a barra não começa a falar; `apri()` posiciona e espera o play.

`vistaCambiata()`: se a vista mudou, pausa, refaz os trechos mantendo a primeira terzina e refaz o destaque. `chiudi()` cancela a fala, remove barra e destaques. Também cancelar em `pagehide`.

CSS: barra fixa no rodapé com as variáveis de cor do site, `z-index` abaixo do `.toast` (100); em até 1023 px fica acima de `var(--tabs-h)`; botões com pelo menos 44 px; `body.voce-on` ganha espaço no fim para a barra não cobrir o texto.

- [ ] **Step 1: Testes que falham.** DOM mínimo na página de testes com `.terz[data-t]` para as três primeiras terzine; `dep` falso com o `synth` da Task 2.

```js
test('abrir não fala', () => { VoceUI.apri(); eq(fila.length, 0); eq(!!document.querySelector('#voce'), true); });
test('play destaca a terzina', () => { VoceUI.alterna(); eq(document.querySelector('.voce-ora').dataset.t, '1'); });
test('retoma onde parou', () => { avancar(); VoceUI.chiudi(); VoceUI.apri(); eq(textoDaBarra().includes('terzina 2 di'), true); });
test('memória corrompida', () => { localStorage.setItem('dc-voce', '{'); VoceUI.apri(); eq(textoDaBarra().includes('terzina 1 di'), true); });
test('sem voz italiana não lê', () => { vozes = [{lang:'en-US', name:'x'}]; VoceUI.alterna(); eq(fila.length, 0); eq(avisos.length, 1); });
test('it_IT vale como italiano', () => { vozes = [{lang:'it_IT', name:'y'}]; VoceUI.alterna(); eq(fila.length > 0, true); });
test('trocar de vista pausa', () => { VoceUI.alterna(); vista = 'para'; VoceUI.vistaCambiata(); eq(botaoPlay().getAttribute('aria-pressed'), 'false'); });
test('chiudi limpa', () => { VoceUI.chiudi(); eq(document.querySelector('#voce, .voce-ora'), null); });
```

Cada teste começa com `chiudi()`, `localStorage.removeItem('dc-voce')` e `fila`/`avisos` vazios, salvo o de retomada no trecho que ele mesmo grava.

- [ ] **Step 2: Rodar e ver falhar**
- [ ] **Step 3: Implementar `voce-ui.js` e `voce.css`**
- [ ] **Step 4: Rodar e ver passar**
- [ ] **Step 5: Commit** — `feat: aggiungi la barra di ascolto`

### Task 4: Ligar ao site

**Files:** Modify `sito web/index.html`, `sito web/LEGGIMI.md`

**Interfaces:** Consumes `VoceUI.*` da Task 3.

- [ ] **Step 1: Incluir os arquivos:** `<link rel="stylesheet" href="voce.css">` depois do bloco de estilos; `voce.js` e `voce-ui.js` antes do script principal.
- [ ] **Step 2: Botão** em `#tool`, antes dos botões de tamanho: `<button class="ib" data-act="ascolta" id="ascoltaBtn" aria-label="Ascolta il canto" title="Ascolta ( o )">` com ícone de alto-falante e `<span class="lbl-long">Ascolta</span>`. Escondido sem `window.speechSynthesis`.
- [ ] **Step 3: Ganchos no script principal:**
  - `VoceUI.init(...)` com `canto` = `{k: key(), D, titolo: 'Canto ' + ROMAN(cur.canto), epOf: t => E.indexOf(epOfTerz(t))}`, `vista` = `prefs.view`, `scorri` = `scrollToEl`, `avvisa` = `toast`, `prossimo` = o canto seguinte de `ORDER` se estiver publicado (`vai()` chama `go(k)`; depois o UI chama `apri()` e `alterna()` no mesmo clique);
  - `runAct`: `case 'ascolta'` abre ou fecha;
  - `mount()`: `VoceUI.chiudi()` junto de `stopVideo()`;
  - `applyPrefs()`: `VoceUI.vistaCambiata()` no fim;
  - ao tocar um vídeo (`play`, `gplay`): pausar a voz;
  - teclado: `o` abre ou fecha; espaço faz play/pausa quando a barra está aberta e o foco não está em botão ou campo; `Esc` fecha a barra, depois de modais e painéis;
  - tela de atalhos: acrescentar `o` e `Spazio`.
- [ ] **Step 4: `LEGGIMI.md`:** seção "Ascolto" (arquivos, chave `dc-voce`, comando de teste, limite da tela bloqueada).
- [ ] **Step 5: Verificar no navegador** (`avvia-sito.bat`, `#/inferno/1`), com o console sem erros:
  - nas quatro vistas, o trecho destacado corresponde ao que se ouve;
  - pausar, retomar, ⏮ ⏭, velocidade, `A passi`, recarregar e retomar;
  - trocar de canto e ir à home silenciam a voz;
  - largura de 390 px: a barra não cobre a barra de abas;
  - com a barra fechada, clicar numa terzina abre o painel como antes.
- [ ] **Step 6: Rodar os testes e fazer o commit** — `feat: collega l'ascolto alla pagina del canto`
