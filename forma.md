---
name: forma-fotbal
description: Pregătește forma echipelor pentru mesajele din zilele cu Premier League și, condiționat de surse, Champions League masculină.
---

Calculează ziua și ora în Europe/Bucharest. Exclude amânările, meciurile anulate și partidele din alte competiții. Confirmă programul prin organizator. Păstrează linkurile directe și data verificării. Dacă ora afișată pe site este deja locală, evită conversia dublă.

În Premier League folosește data/ziua.json generat azi, apoi confruntă cu Flashscore și organizatorul. În preview, days=2 înseamnă două zile calendaristice. Prezintă forma de la vechi la nou, goluri marcate și primite și numărul real al meciurilor. Dacă o echipă are mai puțin de cinci partide, precizează acoperirea. Verifică absențele la cluburi. Nu confunda semnalele FPL cu formația oficială.

În Champions League verifică programul UEFA și deschide pe Flashscore paginile de rezultate ale fiecărei echipe. Documentează cinci scoruri finale consecutive înaintea orei raportului pentru fiecare, toate competițiile oficiale, fără amicale sau lovituri de departajare. Specifică acest eșantion diferit de cel din Premier League. Atașează linkurile reale la UEFA și la rezultatele ambelor echipe. O pagină care încarcă doar meniuri nu confirmă statistici. Omite meciul european dacă lipsesc rezultate, ora este incertă sau sursele se contrazic. Nu completa goluri sau xG din altă competiție. Păstrează Premier League prima în mesaj.
