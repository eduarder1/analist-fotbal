# Analist fotbal 2.0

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
