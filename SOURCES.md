# Analist fotbal · registrul surselor

Premier League masculină din Anglia este competiția implicită. Folosește doar informații publice și acces permis. Paginile consultate în chat nu sunt API-uri garantate. Nu ocoli autentificarea, restricțiile de acces sau condițiile editorilor. Nu publica fișierele din data/.

## Import local

- [Football-Data](https://www.football-data.co.uk/englandm.php) · fișiere E0 pentru rezultate, statistici și program. Ora locală a Angliei. Verifică semnificația câmpurilor în [notes.txt](https://www.football-data.co.uk/notes.txt).
- [OpenFootball](https://github.com/openfootball/football.json) · calendar, control de scor și oră istorică dacă lipsește din CSV. Un scor lipsă nu reprezintă 0–0. Programul inițial poate suferi modificări.
- [Fantasy Premier League](https://fantasy.premierleague.com/) · opțional, --fpl pentru uz personal. Doar ora, cluburile, statutul și scorul. [Condiții Premier League](https://www.premierleague.com/en/terms-and-conditions). Un marcaj provizoriu nu confirmă finalul.
- [ESPN](https://www.espn.com/soccer/scoreboard/_/league/eng.1) · verificare la actualizare pentru zilele din ultima săptămână din programul local. Doar STATUS_FULL_TIME. Datele FPL și ESPN sunt servicii web fără garanție de disponibilitate.
- [Understat](https://understat.com/league/EPL) · opțional --historical-xg, prin [Yarkın Yorulmaz, Kaggle](https://www.kaggle.com/datasets/yarknyorulmaz/understat-match-team-metrics-dataset-epl-v16-v24) pentru 2015–2023 și [xGTables](https://www.xgtables.io/understat-data/) pentru 2024–2025, ani de început. Vezi licența ODbL / DbCL a arhivei Kaggle și condițiile surselor înaintea reutilizării. Utilizează datele local. Modelele xG diferă între furnizori. Nu amesteca estimările prin mediere. xGA reprezintă xG advers.

## Consultare în chat

La fiecare cerere verifică întâi [Flashscore](https://www.flashscore.ro/fotbal/anglia/premier-league/) pentru faza meciului. Confirmă ziua și competiția la [Premier League](https://www.premierleague.com/en/matches). Folosește [Sky Sports](https://www.skysports.com/premier-league-results) și [BBC Sport](https://www.bbc.com/sport/football/premier-league) drept alternative. Nu considera două pagini de la același editor două verificări.

Pentru xG verifică Understat, pentru evenimente și minute [Sofascore](https://www.sofascore.com/), pentru profil individual [FotMob](https://www.fotmob.com/), pentru accidentări [Transfermarkt](https://www.transfermarkt.com/) și apoi clubul. Folosește consultare permisă sau material oferit de utilizator. Fără extragere automată în masă. Respectă [condițiile Sofascore](https://www.sofascore.com/terms-and-conditions) și [Transfermarkt](https://www.transfermarkt.com/intern/anb). Dacă accesul lipsește, notează indisponibilitatea, fără să pretinzi că ai verificat sursa.

Pentru fiecare afirmație importantă notează URL-ul articolului, data publicării, ora verificării în România și dacă informația este oficială, confirmată din două locuri sau provizorie. O declarație de presă nu confirmă titularizarea. În caz de conflict citează ambele surse și reia verificarea după final.

## Cluburile din 2026/27

[Arsenal](https://www.arsenal.com/) · [Aston Villa](https://www.avfc.co.uk/) · [Bournemouth](https://www.afcb.co.uk/) · [Brentford](https://www.brentfordfc.com/) · [Brighton](https://www.brightonandhovealbion.com/) · [Chelsea](https://www.chelseafc.com/) · [Coventry](https://www.ccfc.co.uk/) · [Crystal Palace](https://www.cpfc.co.uk/) · [Everton](https://www.evertonfc.com/) · [Fulham](https://www.fulhamfc.com/) · [Hull](https://www.wearehullcity.co.uk/) · [Ipswich](https://www.itfc.co.uk/) · [Leeds](https://www.leedsunited.com/) · [Liverpool](https://www.liverpoolfc.com/) · [Manchester City](https://www.mancity.com/) · [Manchester United](https://www.manutd.com/) · [Newcastle](https://www.newcastleunited.com/) · [Nottingham Forest](https://www.nottinghamforest.co.uk/) · [Sunderland](https://www.safc.com/) · [Tottenham](https://www.tottenhamhotspur.com/)

La schimbarea sezonului compară lista cu clasamentul oficial înainte de utilizare.

Pentru Manchester City, dacă pagina refuză accesul, folosește profilul clubului pe Premier League și relatări BBC sau Sky, marcate ca surse secundare.

Cu --refresh --historical-xg, rezumatele ESPN pentru meciurile recente pot completa posesia, scorul la pauză și golurile de după 75:00. Pentru sezoanele 2024/25 și 2025/26, fișierele shots.csv oferite de xGTables permit numărarea golurilor din faze fixe și a celor târzii. PPDA provine din arhiva Understat de pe Kaggle. Statisticile descriptive nu intră în predicția aceluiași meci.

## Jucători și context
- [Fantasy Premier League](https://fantasy.premierleague.com/) și [arhive FPL Vaastav](https://github.com/vaastav/Fantasy-Premier-League) pentru loturi, sezoane și indicatorii individuali. Pentru comparații folosește codul stabil și precizează minutele. Verifică separat când cifrele apar diferite între agregate și etape.
- [ESPN](https://www.espn.com/soccer/) pentru programul recent al echipelor. Datele pot fi incomplete.
- [Open-Meteo](https://open-meteo.com/) pentru prognoze locale la coordonate aproximative, cu atribuire [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Consultă condițiile serviciului gratuit pentru uz necomercial.
