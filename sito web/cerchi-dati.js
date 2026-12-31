/* Dati della pagina «I cerchi dell'Inferno» (#/mappa/cerchi). Scritto a mano.
   Fonti: commenti "Inferno, Canto *.md", dati/inferno-NN.js e cronologia-fonte.txt.

   GIRONI: i pulsanti in alto. L'indice è il numero del cerchio (0 = prima dei cerchi).
   CANTI: per ogni canto
     n      numero del canto
     tappa  etichetta breve sotto il numero (suddivisione o luogo)
     z      una o due zone: c = cerchio (0-9), dove, parte (suddivisione, facoltativa),
            poi dannati + peccato + pena + contrappasso, oppure nota (quando non si punisce nessuno)
     r      riassunto
     k      da ricordare */
(function () {
  var GIRONI = [
    ['Inizio', 'Selva e Antinferno'],
    ['I', 'Limbo'],
    ['II', 'Lussuria'],
    ['III', 'Gola'],
    ['IV', 'Avarizia'],
    ['V', 'Ira'],
    ['VI', 'Eresia'],
    ['VII', 'Violenza'],
    ['VIII', 'Frode'],
    ['IX', 'Tradimento']
  ];

  /* zone ripetute in più canti */
  function z(base, extra) { var o = {}, k; for (k in base) o[k] = base[k]; for (k in extra) o[k] = extra[k]; return o; }
  var IRA = { c: 5, dove: 'Cerchio V · palude Stigia', dannati: 'Iracondi e accidiosi', peccato: 'Si lasciarono dominare dall’ira, esplosa (iracondi) o covata dentro con cupo rancore (accidiosi).', pena: 'Immersi nel fango dello Stige: gli iracondi si picchiano e si mordono, gli accidiosi stanno sommersi e gorgogliano.', contr: 'Chi fu violento nell’ira continua a sbranarsi; chi la tenne chiusa dentro resta sommerso, senza voce.' };
  var ERETICI = { c: 6, dove: 'Cerchio VI · città di Dite', dannati: 'Eretici (soprattutto epicurei)', peccato: 'Negarono verità di fede: gli epicurei credevano che l’anima muoia con il corpo.', pena: 'Chiusi in tombe infuocate, con i coperchi aperti fino al giorno del Giudizio.', contr: 'Credettero che tutto finisse nella tomba: nella tomba restano, per sempre.' };
  var SODOMITI = { c: 7, dove: 'Cerchio VII · violenti', parte: 'Girone 3 di 3 · sabbione infuocato', dannati: 'Sodomiti (violenti contro la natura)', peccato: 'Nella morale medievale, violenza contro la natura voluta da Dio.', pena: 'Corrono senza sosta sul sabbione ardente, sotto una pioggia di fiamme.', contr: 'La terra sterile e il fuoco richiamano il castigo biblico di Sodoma.' };
  var BARATTIERI = { c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 5 di 10', dannati: 'Barattieri', peccato: 'Vendettero incarichi e favori pubblici per denaro (corruzione).', pena: 'Immersi nella pece bollente, sorvegliati dai diavoli Malebranche che uncinano chi emerge.', contr: 'Trafficarono di nascosto: ora stanno nascosti nel nero della pece, che invischia.' };
  var LADRI = { c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 7 di 10', dannati: 'Ladri', peccato: 'Rubarono con l’inganno.', pena: 'Nudi tra i serpenti, con le mani legate dalle serpi; si inceneriscono o si trasformano in rettili.', contr: 'Presero le cose altrui: ora viene loro rubato perfino il proprio corpo.' };
  var CONSIGLIERI = { c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 8 di 10', dannati: 'Consiglieri fraudolenti', peccato: 'Usarono l’ingegno per tramare inganni e suggerirli ad altri.', pena: 'Ciascuno è avvolto e nascosto dentro una lingua di fuoco.', contr: 'Peccarono con la lingua e di nascosto: ora parlano a fatica da una fiamma che li cela.' };
  var DISCORDIA = { c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 9 di 10', dannati: 'Seminatori di discordie', peccato: 'Crearono divisioni religiose, politiche o familiari.', pena: 'Un diavolo li mutila con la spada; le ferite si richiudono e lui li taglia di nuovo.', contr: 'Divisero gli altri: ora sono divisi nel proprio corpo.' };
  var FALSARI = { c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 10 di 10', dannati: 'Falsari', peccato: 'Falsificarono metalli (alchimisti), persone, monete o parole.', pena: 'Malattie ripugnanti: scabbia, rabbia furiosa, idropisia, febbre.', contr: 'Alterarono la realtà: ora il loro corpo è alterato dalla malattia.' };

  var CANTI = [
    { n: 1, tappa: 'Selva', z: [{ c: 0, dove: 'La selva oscura, prima dell’Inferno', nota: 'Non ci sono ancora dannati: è il prologo di tutto il poema.' }],
      r: 'Dante si perde in una selva buia. Tenta di salire un colle illuminato dal sole, ma tre fiere lo respingono. Gli appare Virgilio, che gli propone un’altra strada: attraverso l’Inferno e il Purgatorio.',
      k: ['Le tre fiere: lonza, leone, lupa', 'Virgilio diventa la guida', 'La profezia del Veltro', '«Nel mezzo del cammin di nostra vita»'] },
    { n: 2, tappa: 'Dubbi', z: [{ c: 0, dove: 'Sulla soglia del viaggio', nota: 'Non ci sono dannati: è il canto dell’esitazione di Dante.' }],
      r: 'Dante teme di non essere degno del viaggio: non è né Enea né san Paolo. Virgilio racconta che Beatrice è scesa nel Limbo per chiedergli di aiutarlo. Dante riprende coraggio e parte.',
      k: ['Le tre donne benedette: Maria, Lucia, Beatrice', 'Invocazione alle Muse', 'Enea e san Paolo'] },
    { n: 3, tappa: 'Antinferno', z: [{ c: 0, dove: 'Antinferno, fino al fiume Acheronte', dannati: 'Ignavi', peccato: 'Vissero senza mai scegliere, né il bene né il male.', pena: 'Corrono dietro a un’insegna, punti da mosconi e vespe; sangue e lacrime sono raccolti da vermi.', contr: 'Non seguirono mai una bandiera: ora ne inseguono una senza senso, pungolati di continuo.' }],
      r: 'Si attraversa la porta dell’Inferno. Nell’Antinferno ci sono gli ignavi, rifiutati sia dal Cielo sia dall’Inferno. Caronte traghetta le anime sull’Acheronte; un terremoto fa svenire Dante.',
      k: ['«Lasciate ogne speranza, voi ch’intrate»', '«Non ragioniam di lor, ma guarda e passa»', 'Colui che fece il gran rifiuto (Celestino V)', 'Caronte'] },
    { n: 4, tappa: 'Limbo', z: [{ c: 1, dove: 'Cerchio I · Limbo', dannati: 'Non battezzati e giusti vissuti prima di Cristo', peccato: 'Nessuna colpa personale: mancò loro il battesimo.', pena: 'Nessun tormento fisico: solo sospiri, nel desiderio di Dio senza speranza.', contr: 'Desiderarono il bene senza conoscere la fede: restano nel desiderio.' }],
      r: 'Dante si risveglia oltre l’Acheronte ed entra nel Limbo. Quattro grandi poeti antichi lo accolgono nel loro gruppo. Nel nobile castello vede gli spiriti magni: eroi, filosofi, scienziati.',
      k: ['Omero, Orazio, Ovidio, Lucano', 'Il nobile castello degli spiriti magni', 'Cristo liberò di qui i patriarchi', 'Aristotele, «maestro di color che sanno»'] },
    { n: 5, tappa: 'Bufera', z: [{ c: 2, dove: 'Cerchio II', dannati: 'Lussuriosi', peccato: 'Sottomisero la ragione al desiderio carnale.', pena: 'Trascinati senza tregua da una bufera infernale.', contr: 'Si lasciarono travolgere dalla passione: ora li travolge il vento.' }],
      r: 'All’ingresso Minosse giudica le anime e assegna il cerchio avvolgendo la coda. Tra i lussuriosi Dante parla con Francesca da Rimini, che racconta il suo amore per Paolo. Per la pietà Dante sviene.',
      k: ['Minosse e la coda', 'Paolo e Francesca', '«Amor, ch’al cor gentil ratto s’apprende»', 'Galeotto fu il libro'] },
    { n: 6, tappa: 'Pioggia', z: [{ c: 3, dove: 'Cerchio III', dannati: 'Golosi', peccato: 'Si abbandonarono senza misura al cibo e al bere.', pena: 'Distesi nel fango sotto una pioggia fredda e sporca; Cerbero li graffia e li squarta.', contr: 'Cercarono il piacere del palato: ora sguazzano in una poltiglia puzzolente.' }],
      r: 'Virgilio placa Cerbero gettandogli terra nelle tre gole. Il fiorentino Ciacco predice le lotte tra Bianchi e Neri e nomina alcuni concittadini dannati più in basso.',
      k: ['Cerbero', 'Ciacco e la profezia su Firenze', 'Superbia, invidia e avarizia: le tre faville', 'Primo canto politico'] },
    { n: 7, tappa: 'Massi e Stige', z: [{ c: 4, dove: 'Cerchio IV', dannati: 'Avari e prodighi', peccato: 'Non ebbero misura con il denaro: trattenerlo troppo o sperperarlo.', pena: 'Spingono massi col petto in due schiere opposte, si scontrano, si insultano e ricominciano.', contr: 'Si affannarono inutilmente per le ricchezze: ora faticano in eterno a vuoto.' }, IRA],
      r: 'Superato Pluto, ecco avari e prodighi, irriconoscibili. Virgilio spiega che la Fortuna è ministra di Dio. Poi si scende alla palude Stigia, dove sono immersi iracondi e accidiosi.',
      k: ['Pluto: «Pape Satàn, pape Satàn aleppe»', 'La Fortuna come intelligenza celeste', 'Molti chierici tra gli avari', 'Due cerchi nello stesso canto'] },
    { n: 8, tappa: 'Stige e Dite', z: [IRA],
      r: 'Il demonio Flegiàs traghetta i due poeti sullo Stige. L’iracondo Filippo Argenti si aggrappa alla barca ed è respinto. Davanti alle mura della città di Dite i diavoli chiudono la porta in faccia a Virgilio.',
      k: ['Flegiàs, il nocchiero', 'Filippo Argenti', 'Le mura rosse di Dite', 'Virgilio per la prima volta in difficoltà'] },
    { n: 9, tappa: 'Porta di Dite', z: [{ c: 5, dove: 'Davanti alle mura di Dite', nota: 'Passaggio: diavoli e Furie bloccano l’ingresso.' }, ERETICI],
      r: 'Le tre Furie minacciano di chiamare Medusa: Virgilio copre gli occhi a Dante. Arriva un messo celeste che apre la porta con una verghetta. Dentro la città si stende un cimitero di tombe infuocate.',
      k: ['Megera, Aletto, Tesifone', 'Medusa', 'Il messo celeste', 'Confine tra alto e basso Inferno'] },
    { n: 10, tappa: 'Tombe', z: [ERETICI],
      r: 'Farinata degli Uberti si alza da una tomba e discute di politica fiorentina. Cavalcante chiede del figlio Guido. Farinata predice a Dante l’esilio e spiega che i dannati vedono il futuro ma non il presente.',
      k: ['Farinata, «dalla cintola in sù»', 'Cavalcante e il figlio Guido', 'Profezia dell’esilio', 'I dannati vedono lontano, non il presente'] },
    { n: 11, tappa: 'Spiegazione', z: [{ c: 6, dove: 'Orlo del Cerchio VI', parte: 'Presso la tomba di papa Anastasio', nota: 'Canto di spiegazione: nessun nuovo dannato. Virgilio illustra come è ordinato l’Inferno.' }],
      r: 'Il puzzo che sale dal basso costringe a una sosta. Virgilio ne approfitta per spiegare: in alto l’incontinenza, meno grave; più giù violenza e frode. Chiarisce anche perché l’usura offende Dio.',
      k: ['Incontinenza, violenza, frode', 'La frode è il male più grave', 'Il VII cerchio ha tre gironi', 'È la «mappa» dell’Inferno'] },
    { n: 12, tappa: 'Girone 1', z: [{ c: 7, dove: 'Cerchio VII · violenti', parte: 'Girone 1 di 3 · fiume Flegetonte', dannati: 'Violenti contro il prossimo (tiranni, omicidi, predoni)', peccato: 'Sparsero sangue e rapinarono con la forza.', pena: 'Immersi nel sangue bollente, più o meno a fondo; i centauri saettano chi emerge troppo.', contr: 'Furono assetati di sangue: ora ci bollono dentro.' }],
      r: 'Superato il Minotauro, i poeti incontrano i centauri. Chirone affida a Dante come scorta Nesso, che lo porta in groppa oltre il guado e indica i tiranni immersi.',
      k: ['Minotauro', 'Chirone e Nesso', 'Alessandro, Dionisio, Attila', 'La frana causata dal terremoto alla morte di Cristo'] },
    { n: 13, tappa: 'Girone 2', z: [{ c: 7, dove: 'Cerchio VII · violenti', parte: 'Girone 2 di 3 · selva', dannati: 'Suicidi e scialacquatori', peccato: 'Fecero violenza a se stessi: alla propria vita o ai propri beni.', pena: 'I suicidi sono diventati alberi secchi straziati dalle Arpie; gli scialacquatori fuggono inseguiti da cagne nere.', contr: 'Chi rifiutò il proprio corpo non lo riavrà; chi fece a pezzi i suoi averi è fatto a pezzi.' }],
      r: 'In un bosco senza sentieri Dante spezza un ramo che sanguina e parla: è Pier della Vigna, segretario di Federico II, suicida per le calunnie di corte. Poi irrompono due scialacquatori inseguiti dalle cagne.',
      k: ['Pier della Vigna', 'Le Arpie', 'Lano da Siena e Iacopo da Sant’Andrea', '«Perché mi schiante?»'] },
    { n: 14, tappa: 'Girone 3', z: [{ c: 7, dove: 'Cerchio VII · violenti', parte: 'Girone 3 di 3 · sabbione infuocato', dannati: 'Bestemmiatori (violenti contro Dio)', peccato: 'Offesero Dio direttamente, sfidandolo.', pena: 'Distesi supini sul sabbione, sotto una pioggia di fiamme.', contr: 'Alzarono la sfida al cielo: dal cielo ricevono fuoco, costretti a guardarlo.' }],
      r: 'Sul sabbione Capaneo continua a sfidare Giove, e la sua stessa rabbia è la pena peggiore. Virgilio spiega l’origine dei fiumi infernali con il Veglio di Creta.',
      k: ['Capaneo', 'La pioggia di fuoco', 'Il Veglio di Creta', 'Acheronte, Stige, Flegetonte, Cocito: un’unica acqua'] },
    { n: 15, tappa: 'Girone 3', z: [SODOMITI],
      r: 'Camminando sull’argine, Dante riconosce Brunetto Latini, suo maestro. Il colloquio è pieno di affetto; Brunetto gli predice che i fiorentini gli si rivolteranno contro.',
      k: ['Brunetto Latini', '«Siete voi qui, ser Brunetto?»', 'Profezia dell’esilio', 'Il Tesoro, l’opera di Brunetto'] },
    { n: 16, tappa: 'Girone 3', z: [SODOMITI],
      r: 'Tre nobili fiorentini chiedono notizie della città, e Dante ne denuncia la decadenza. Sull’orlo del burrone Virgilio getta la corda di Dante: dal vuoto sale Gerione.',
      k: ['Guido Guerra, Tegghiaio, Rusticucci', '«La gente nuova e i sùbiti guadagni»', 'La corda', 'Arriva Gerione'] },
    { n: 17, tappa: 'Girone 3 → VIII', z: [{ c: 7, dove: 'Cerchio VII · violenti', parte: 'Girone 3 di 3 · orlo del sabbione', dannati: 'Usurai (violenti contro l’arte, cioè il lavoro)', peccato: 'Guadagnarono prestando a interesse, senza lavorare.', pena: 'Seduti sotto il fuoco, si riparano con le mani; al collo una borsa con lo stemma.', contr: 'Fissarono solo il denaro: ora gli occhi restano sulla borsa.' }, { c: 8, dove: 'Discesa verso Malebolge', nota: 'Passaggio: si vola in groppa a Gerione fino al Cerchio VIII.' }],
      r: 'Gerione, immagine della frode, ha volto d’uomo giusto e corpo di serpente. Dante visita da solo gli usurai, poi sale con Virgilio sulla bestia che li depone in fondo al burrone.',
      k: ['Gerione, «sozza imagine di froda»', 'Le borse con gli stemmi', 'Scrovegni', 'Il volo nel vuoto'] },
    { n: 18, tappa: 'Bolge 1–2', z: [{ c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 1 di 10', dannati: 'Ruffiani e seduttori', peccato: 'Ingannarono le donne, per conto d’altri o per sé.', pena: 'Camminano in due file opposte, frustati da diavoli cornuti.', contr: 'Spinsero altri con l’inganno: ora sono spinti a frustate.' }, { c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 2 di 10', dannati: 'Adulatori', peccato: 'Lusingarono con parole false per ottenere vantaggi.', pena: 'Immersi nello sterco.', contr: 'Dissero parole sudicie di falsità: ora ci affogano.' }],
      r: 'Malebolge è fatta di dieci fossati concentrici, scavalcati da ponti di roccia. Nel primo Dante vede Venedico Caccianemico e Giasone; nel secondo Alessio Interminelli e Taide.',
      k: ['Struttura di Malebolge', 'Venedico e Giasone', 'Alessio Interminelli, Taide', 'Linguaggio volutamente basso'] },
    { n: 19, tappa: 'Bolgia 3', z: [{ c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 3 di 10', dannati: 'Simoniaci', peccato: 'Comprarono e vendettero cariche e beni sacri.', pena: 'Conficcati a testa in giù in fori nella roccia, con le piante dei piedi in fiamme.', contr: 'Capovolsero il valore delle cose sacre: ora sono capovolti, e si «intascano» nella buca.' }],
      r: 'Papa Niccolò III scambia Dante per Bonifacio VIII e predice la dannazione di Bonifacio e di Clemente V. Dante lancia una durissima invettiva contro i papi avidi.',
      k: ['Niccolò III', 'Bonifacio VIII e Clemente V attesi qui', 'Invettiva contro la Chiesa corrotta', 'La donazione di Costantino'] },
    { n: 20, tappa: 'Bolgia 4', z: [{ c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 4 di 10', dannati: 'Indovini e maghi', peccato: 'Pretesero di vedere il futuro, che spetta solo a Dio.', pena: 'Hanno la testa girata all’indietro e camminano a ritroso, piangendo.', contr: 'Vollero guardare troppo avanti: ora vedono solo dietro.' }],
      r: 'Dante piange nel vedere il corpo umano così stravolto e Virgilio lo rimprovera. Poi indica gli indovini antichi e moderni e racconta l’origine di Mantova, legata a Manto.',
      k: ['Anfiarao, Tiresia, Manto', 'Il rimprovero alla pietà di Dante', 'L’origine di Mantova', 'Michele Scotto'] },
    { n: 21, tappa: 'Bolgia 5', z: [BARATTIERI],
      r: 'Un diavolo scaraventa nella pece un anziano di Lucca. Malacoda mente: dice che più avanti c’è un ponte intatto sulla sesta bolgia, e assegna ai poeti una scorta di dieci diavoli.',
      k: ['I Malebranche e Malacoda', 'La bugia del ponte', 'L’arsenale di Venezia', 'Tono comico e grottesco'] },
    { n: 22, tappa: 'Bolgia 5', z: [BARATTIERI],
      r: 'I diavoli afferrano Ciampòlo di Navarra, che parla di altri barattieri e poi li beffa tuffandosi nella pece. Due diavoli si azzuffano e cadono dentro, mentre i poeti si allontanano.',
      k: ['Ciampòlo di Navarra', 'Frate Gomita e Michele Zanche', 'La beffa ai diavoli', 'La zuffa nella pece'] },
    { n: 23, tappa: 'Bolgia 6', z: [{ c: 8, dove: 'Cerchio VIII · Malebolge', parte: 'Bolgia 6 di 10', dannati: 'Ipocriti', peccato: 'Nascosero cattive intenzioni sotto un’apparenza virtuosa.', pena: 'Camminano lentissimi sotto cappe di piombo, dorate fuori.', contr: 'Belli fuori e pesanti dentro, come furono in vita.' }],
      r: 'Per sfuggire ai diavoli Virgilio si lascia scivolare nella bolgia tenendo Dante. Incontrano due frati gaudenti e vedono Caifa crocifisso a terra. Scoprono che Malacoda ha mentito.',
      k: ['Catalano e Loderingo', 'Le cappe di piombo dorate', 'Caifa crocifisso e calpestato', 'L’inganno di Malacoda'] },
    { n: 24, tappa: 'Bolgia 7', z: [LADRI],
      r: 'Dopo una faticosa risalita, Dante vede una fossa piena di serpenti. Un dannato, morso, diventa cenere e rinasce: è Vanni Fucci, ladro di arredi sacri, che per dispetto predice la sconfitta dei Bianchi.',
      k: ['Vanni Fucci', 'La fenice', '«Seggendo in piuma, in fama non si vien»', 'Profezia contro i Guelfi Bianchi'] },
    { n: 25, tappa: 'Bolgia 7', z: [LADRI],
      r: 'Vanni Fucci fa un gesto osceno contro Dio ed è assalito dalle serpi. Seguono Caco e le metamorfosi dei ladri fiorentini, tra uomo e serpente.',
      k: ['Il gesto delle «fiche»', 'Il centauro Caco', 'Le metamorfosi', 'La sfida di Dante a Ovidio e Lucano'] },
    { n: 26, tappa: 'Bolgia 8', z: [CONSIGLIERI],
      r: 'Dopo un’invettiva contro Firenze, Dante vede le fiammelle. In una fiamma a due punte ci sono Ulisse e Diomede. Ulisse racconta il suo ultimo viaggio oltre le colonne d’Ercole, finito nel naufragio.',
      k: ['Ulisse e Diomede', '«Fatti non foste a viver come bruti»', 'Il «folle volo»', 'Il cavallo di Troia'] },
    { n: 27, tappa: 'Bolgia 8', z: [CONSIGLIERI],
      r: 'Guido da Montefeltro chiede notizie della Romagna. Racconta che, fattosi frate, diede a Bonifacio VIII un consiglio ingannevole confidando in un’assoluzione anticipata: un diavolo reclamò la sua anima.',
      k: ['Guido da Montefeltro', 'Bonifacio VIII', 'Non si assolve chi non si pente', 'La disputa tra san Francesco e il diavolo'] },
    { n: 28, tappa: 'Bolgia 9', z: [DISCORDIA],
      r: 'Tra corpi squarciati Dante incontra Maometto, Pier da Medicina, Curione e Mosca dei Lamberti. Bertram del Bornio porta in mano la propria testa come una lanterna.',
      k: ['Maometto e Alì', 'Mosca dei Lamberti', 'Bertram del Bornio', 'La parola «contrappasso»'] },
    { n: 29, tappa: 'Bolge 9–10', z: [DISCORDIA, FALSARI],
      r: 'Dante cerca un parente, Geri del Bello, la cui morte non è stata vendicata. Poi si passa all’ultima bolgia, dove gli alchimisti Griffolino e Capocchio si grattano furiosamente.',
      k: ['Geri del Bello', 'Griffolino d’Arezzo', 'Capocchio', 'Il lazzaretto dei falsari'] },
    { n: 30, tappa: 'Bolgia 10', z: [FALSARI],
      r: 'Gianni Schicchi e Mirra corrono rabbiosi. Mastro Adamo, gonfio d’idropisia, litiga con il greco Sinone. Virgilio rimprovera Dante che ascolta con troppo gusto.',
      k: ['Gianni Schicchi e Mirra', 'Mastro Adamo, falsario del fiorino', 'Sinone', 'Il rimprovero di Virgilio'] },
    { n: 31, tappa: 'Giganti', z: [{ c: 9, dove: 'Pozzo dei giganti, tra Cerchio VIII e IX', dannati: 'Giganti ribelli', peccato: 'Superbia: sfidarono la divinità con la forza.', pena: 'Piantati nel pozzo, che li copre fino alla vita; Fialte è incatenato.', contr: 'Vollero salire contro il cielo: ora sono bloccati in fondo alla terra.' }],
      r: 'Quelle che sembrano torri sono giganti. Nembrod grida parole senza senso, Fialte si scuote nelle catene. Anteo, libero, prende i poeti nella mano e li posa sul fondo.',
      k: ['Nembrod e la torre di Babele', 'Fialte', 'Anteo li depone su Cocito', 'Il corno di Nembrod'] },
    { n: 32, tappa: 'Caina, Antenora', z: [{ c: 9, dove: 'Cerchio IX · lago ghiacciato Cocito', parte: 'Zona 1 di 4 · Caina', dannati: 'Traditori dei parenti', peccato: 'Tradirono il proprio sangue.', pena: 'Confitti nel ghiaccio fino al viso, con la testa china.', contr: 'Ebbero il cuore di ghiaccio: ora ci stanno dentro.' }, { c: 9, dove: 'Cerchio IX · lago ghiacciato Cocito', parte: 'Zona 2 di 4 · Antenora', dannati: 'Traditori della patria o del partito', peccato: 'Tradirono la propria città o fazione.', pena: 'Confitti nel ghiaccio fino al capo, con il viso livido esposto al gelo.', contr: 'La freddezza del tradimento diventa gelo eterno.' }],
      r: 'Sul lago gelato Dante urta col piede la testa di Bocca degli Abati e gli strappa i capelli per sapere il nome. Poi vede due dannati in una buca: uno rode il cranio dell’altro.',
      k: ['Cocito', 'Bocca degli Abati e Montaperti', 'Camicione de’ Pazzi', 'Comincia la storia di Ugolino'] },
    { n: 33, tappa: 'Antenora, Tolomea', z: [{ c: 9, dove: 'Cerchio IX · lago ghiacciato Cocito', parte: 'Zona 2 di 4 · Antenora', dannati: 'Traditori della patria o del partito', peccato: 'Tradirono la propria città o fazione.', pena: 'Nel ghiaccio; Ugolino rode in eterno la nuca dell’arcivescovo Ruggieri.', contr: 'Chi lo fece morire di fame diventa il suo pasto.' }, { c: 9, dove: 'Cerchio IX · lago ghiacciato Cocito', parte: 'Zona 3 di 4 · Tolomea', dannati: 'Traditori degli ospiti', peccato: 'Uccisero chi avevano accolto.', pena: 'Supini nel ghiaccio: le lacrime gelano e chiudono gli occhi.', contr: 'Negarono ogni pietà: è negato loro perfino il sollievo del pianto.' }],
      r: 'Ugolino racconta come morì di fame con figli e nipoti, chiuso nella torre. Dante maledice Pisa. Nella Tolomea frate Alberigo rivela che certe anime cadono qui mentre il corpo vive ancora.',
      k: ['Ugolino e Ruggieri', '«Più che ’l dolor, poté ’l digiuno»', 'Frate Alberigo e Branca Doria', 'Invettive contro Pisa e Genova'] },
    { n: 34, tappa: 'Giudecca', z: [{ c: 9, dove: 'Cerchio IX · centro della Terra', parte: 'Zona 4 di 4 · Giudecca', dannati: 'Traditori dei benefattori', peccato: 'Tradirono chi li aveva beneficati, fino a Cristo e all’Impero.', pena: 'Completamente sommersi nel ghiaccio. Giuda, Bruto e Cassio sono maciullati dalle tre bocche di Lucifero.', contr: 'Il tradimento peggiore sta nel punto più lontano da Dio, immobile nel gelo.' }],
      r: 'Lucifero, con tre facce e sei ali, produce il vento che gela Cocito. Aggrappati al suo pelo, i poeti superano il centro della Terra e risalgono fino a rivedere le stelle.',
      k: ['Lucifero, tre facce', 'Giuda, Bruto e Cassio', 'La «natural burella»', '«E quindi uscimmo a riveder le stelle»'] }
  ];

  window.CERCHI = { gironi: GIRONI, canti: CANTI };
})();
