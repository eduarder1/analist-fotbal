# Analist fotbal 3.0

Aplicație locală pentru Premier League, fără cont de pariuri sau chei API. [English](README.md) · [Jurnal public](PREDICTIONS.md) · [Surse](SOURCES.md)

## Pornire

Instalează Python 3.11 sau mai nou. Pe Windows ai nevoie de datele despre fusuri orare, disponibile prin `python -m pip install tzdata`. Deschide terminalul în proiect și rulează

    python -X utf8 epl.py --season 2026 --refresh --fpl --historical-xg --benchmark

Deschide `data/Analist-fotbal.html` în browser. Pentru o actualizare obișnuită poți omite --benchmark. Pentru o rulare offline folosește doar `python -X utf8 epl.py --season 2026` după primul import. Dacă ai Codex, poți instala cele trei skill-uri cu `python install.py` într-un profil fără aceste skill-uri. Programările locale nu se instalează automat.

## Ce găsești în aplicație

- Etapa, Calendar, Teren și Context prezintă programul, rezultatele, disponibilitatea și formațiile. Verificarea ESPN se face la actualizare între 80 de minute înainte de start și 20 de minute după. Când nu sunt publicați toți titularii, terenul este o simulare.
- Echipe, Statistici, Jucători, Top jucători și Duel oferă filtre, comparații și indicatori la 90 de minute. Compară și eșantioanele. Un jucător cu puține minute poate apărea primul într-un clasament.
- Modele, Scenarii și Laborator explică probabilitățile și simulările. Cota teoretică este doar inversul probabilității estimate.
- Istoric, Evaluare și Calitatea datelor separă testele istorice de estimările salvate înaintea partidelor.

## Date și rapoarte

Raportul curent este în data/raport.md. Buletinul din data/buletin.md cuprinde programul, schimbările FPL, rezultatele ultimelor șapte zile și bilanțul lunar. O copie de siguranță se creează înaintea fiecărei actualizări cu date existente. Verifică periodic spațiul ocupat. Restaurarea se face într-un director nou.

    python vault.py data/backups/NUME.zip data/restaurat

[Istoricul public](PREDICTIONS.md) folosește numai scorurile sezonului, fără datele personale din data/. Predicțiile pot diferi de cele din aplicație. Modelul nu garantează profit și nu plasează pariuri. Pentru erori, indică versiunea, data meciului și pașii de reproducere fără informații private.

## Ziua meciului

După actualizare, data/ziua.json și pagina Ziua meciului arată 1, X și 2 pentru fiecare partidă din următoarele două zile și din ziua curentă. Modelul Dixon–Coles calibrat furnizează probabilitățile. Cota teoretică este inversul probabilității, fără marjă. Cotele medii Football-Data se afișează separat timp de 15 minute de la preluare. Cele trei rezultate sunt incompatibile. Filtrul experimental al zilei e separat de tabel.

Alerta locală are ca țintă 45 de minute înainte de fiecare start, cu partidele simultane grupate. Instalarea codului nu creează automatizări Codex. Pentru detalii vezi cote.md și forma.md.

## Favorite și aplicație

După generarea raportului, deschide Analist-fotbal.cmd pe Windows sau data/Analist-fotbal.html în browser. În Favorite → Personalizează alegi echipa și doi jucători. Selecția se salvează în profilul browserului pentru acel fișier. Folosește profiluri de browser diferite pe un calculator comun. Pentru buletinul local, data/preferences.json acceptă club, favorite (cod FPL numeric) și watch (listă de coduri). Aceste valori inițiale sunt incluse în raportul local. Nu distribui raportul sau folderul data.

Scouting calculează percentile la 90 de minute pe post, cu un grup de referință de minimum 450 de minute per jucător. Similaritatea folosește distanța euclidiană între percentile. U21 se referă la vârsta la actualizarea lotului. Hărțile folosesc pozițiile șuturilor din sezoanele disponibile. Scorurile ESPN se actualizează la rularea cu --refresh.

După descărcarea arhivelor cu --benchmark, poți instala opțional scikit-learn, lightgbm și xgboost. Rulează python research.py --season 2026 și apoi python epl.py --season 2026. Controlul compară automat câte 10 meciuri din fiecare sezon cu OpenFootball.

Folderul docs conține jurnalul mobil RO/EN. Rulează python -m http.server 8080 --bind 127.0.0.1 --directory docs și deschide http://127.0.0.1:8080 pentru test. Numele de jucători sunt notițe locale în jurnal. Filtrul de echipă folosește numele din meciurile publicate. Pentru găzduire HTTPS folosește doar docs.

## Performanță

Rulează cu --benchmark pentru a compara zece sezoane și ultimele două. Folosim mediile istorice Football-Data AvgH, AvgD, AvgA sau BbAvH, BbAvD, BbAvA pentru fișierele vechi. Normalizăm inversele celor trei cote ca să însumeze 1. Comparația combinată este o medie aritmetică între piață și Dixon–Coles calibrat. Precizia comună exclude egalitățile la primul loc. Brier și log loss includ toate meciurile eligibile. Datele istorice nu garantează prețuri disponibile cu 45 de minute înainte de start. Testul retrospectiv nu măsoară profitul și nu este o evaluare a ChatGPT.

În Ziua meciului, diferența sub 10 puncte procentuale este un semnal descriptiv de meci strâns. Modelele pot indica favorite diferite. Jurnalul afișează prima estimare și schimbările de preț preluate înainte de start, fără reprogramări.

## Scenariile zilei

Pe fiecare partidă, distribuția scorurilor Dixon–Coles este ajustată proporțional pentru a reproduce probabilitățile calibrate 1/X/2. Din fiecare categorie păstrăm rezultatul cu probabilitatea cea mai mare, excluzând egalitățile. Categoriile sunt rezultat final, total 2,5 goluri și ambele marchează. Clasamentul preferă partide diferite înainte de a completa cu alte categorii din aceeași partidă. Se afișează maximum trei scenarii. Estimările aceluiași meci sunt dependente.

Testul istoric grupează partidele pe zile în ora României, folosind programul efectiv și estimări calculate înainte de actualizarea cu scorul zilei. Nu reproduce disponibilitatea datelor la ora 09:00. Nu presupune că probabilitățile sunt calibrate separat pe goluri și nu măsoară rentabilitatea.
