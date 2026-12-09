# Star-Trek-Sprachausgabe für Hermes Desktop (Windows)

Das optionale Hermes-Plugin spricht fertige Desktop-Antworten auf Englisch mit der lokalen TNG-Bordcomputerstimme. Die ursprüngliche Antwort bleibt vollständig und unverändert im Chat. Hermes erstellt die englische Sprechfassung mit einem separaten, redigierten Aufruf über seine Modellroute; bei Verbindungsfehlern kann Hermes wie bei anderen Hilfsaufrufen auf einen anderen Anbieter ausweichen. Für Cloud-Anbieter ist dafür Internetzugang nötig. Nur die Sprechfassung wird an den lokalen Sprachserver übergeben. Telegram und andere Nicht-Desktop-Oberflächen bleiben stumm.

## Einrichtung

1. Installiere den Sprachserver wie unter [Codex-Setup](CODEX-SETUP.md#server-installieren-und-starten) beschrieben. Wenn der Server bereits für Codex oder OpenCode läuft, nutze dieselbe Instanz.
2. Finde das aktive Hermes-Profil mit `hermes config path`. Kopiere `hermes-plugin/star-trek-voice` in den Unterordner `plugins` neben der ausgegebenen `config.yaml`. Der Zielordner muss `star-trek-voice` heißen.
3. Aktiviere das Plugin mit `hermes plugins enable star-trek-voice`. Wenn Hermes meldet, dass der laufende Gateway nicht neu geladen werden konnte, starte Hermes Desktop bzw. den Gateway neu.

## Verwendung

- Solange `http://127.0.0.1:8876/health` die Stimme `star-trek-computer` als bereit meldet, folgt auf die normale Antwort eine kurze englische Ansage über das Windows-Standardaudiogerät. Ohne Sprachserver läuft der Chat stumm weiter.
- Für eine längere Fassung schreibe **Ausführlich vorlesen** als letzte Zeile unter die Frage. Das gilt nur für diese Antwort.
- Zum Abschalten: `hermes plugins disable star-trek-voice`. Codex und OpenCode bleiben davon unberührt.
