---
name: evaluare-cote-fotbal
description: Calculează și comunică trei cote înainte de fiecare meci și verifică selecția virtuală 1/X/2 din raportul Analist fotbal pentru ziua de Premier League și explică abținerile.
---

Citește data/ziua.json numai după actualizare reușită. Verifică data locală, ora de start, reprogramările, absențele și vechimea fișierelor față de momentul mesajului. Nu prelua o selecție de ieri sau emisă după start. Nu deduce cote pentru meciurile fără date. Pentru Champions League nu aplica modelul Premier League.

Pentru alerta de dinaintea startului folosește threeWay pentru fiecare meci, inclusiv cele fără pick. Grupează partidele simultane. Ora alert este cu 45 de minute înainte de kickoff, în Europe/Bucharest. Nu trimite după start. Confirmă ziua și ora prin organizator. Citește toate cele trei rânduri din rows în ordinea 1 gazde, X egalitate, 2 oaspeți. La fiecare afișează probability ca procent, fair și market cu două zecimale. Cota teoretică fair = 1 / probability folosește distribuția Dixon–Coles calibrată, fără marjă. Nu rotunji înainte de calcul. Sunt trei rezultate reciproc exclusive ale aceleiași partide. Dacă threeWay lipsește, semnalează lipsa modelului. Dacă market este nul sau read e mai vechi de 15 minute, cota medie este indisponibilă. Nu înlocui valoarea lipsă cu fair. O actualizare eșuată invalidează raportul pentru alertă.

Dimineața folosește scenarios pentru trei estimări la 90 de minute. Prioritizează meciuri distincte. Un meci poate contribui cu câte un rezultat 1/X/2, total sub sau peste 2,5 goluri și ambele marchează da sau nu. Verifică dacă sunt meciuri confirmate și neîncepute. Probabilitățile sunt estimări Dixon–Coles cu masa fiecărui rezultat ajustată la distribuția calibrată. Nu multiplica probabilitățile. Marchează scenariile corelate și incertitudinea. Fair este o cotă teoretică, nu o ofertă. Nu adăuga pick ca a patra selecție.

Câmpul pick este opțional. Filtrul compară minimul celor trei estimări (adaptiv, Dixon–Coles și varianta calibrată) cu 1/cota medie. Cere minimum 3 puncte procentuale diferență și cel mult 8 puncte dispersie. Aceste praguri experimentale nu sunt validate ca strategie profitabilă. Modelele sunt corelate. Intervalul nu este un interval de încredere. Cotele medii Football-Data nu sunt o ofertă garantată și ora citirii nu este ora ultimei modificări a pieței.

Dacă selecția rămâne validă, comunică meciul, ora, sensul lui 1/X/2 la 90 de minute plus timp adițional, intervalul, cota și un risc concret. Nu recomanda sume. Dacă nu, explică pe scurt de ce lipsește selecția și păstrează programul confirmat. Nu accesa conturi și nu plasa pariuri.
