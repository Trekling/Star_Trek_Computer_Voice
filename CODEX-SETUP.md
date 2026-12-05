# Lokale Star-Trek-Sprachausgabe für Codex unter Windows

Richte auf diesem Windows-Rechner eine englische Sprachausgabe für fertige Antworten im interaktiven Codex-Terminal ein. Die sichtbare Antwort bleibt vollständig und in der Sprache des Gesprächs. Der lokale Python-Server verwendet die mitgelieferte Star-Trek-Computerstimme. Bei einem Fehler läuft Codex ohne Verzögerung weiter.

## Server einrichten

1. Frage nach dem Pfad zum vollständigen Projektordner, falls er unbekannt ist. Die WAV-Datei in `reference` gehört zum Projekt. Verwende vorhandenes Python im normalen Benutzerkonto.
2. Installiere Faster Qwen 1.7B X-Vector mit `python setup_tts.py`. Das Setup stellt eine isolierte Python-3.11-Umgebung mit CUDA-PyTorch bereit und lädt das Modell einmalig herunter. Dafür werden eine CUDA-kompatible NVIDIA-GPU mit genügend freiem Grafikspeicher und eine Internetverbindung benötigt. Auf diesem Rechner wurde eine RTX PRO 2000 Blackwell Laptop GPU mit rund 8 GiB verwendet; danach startet der Server offline.
3. Starte den Server aus dem Projektordner mit `.\start-server.ps1`. Das Skript verwendet die eingerichtete Python-Umgebung, ohne sie vorher zu aktivieren. Es lädt Modell und Stimmreferenz beim Start und bindet ausschließlich an `127.0.0.1:8876`. `Ctrl+C` beendet ihn. Für einen alternativen Port verwende `--port` und passe den Port im Client an. Führe gleichzeitig nur eine Instanz aus: beende vor dem Neustart das alte Server-Fenster bzw. den alten Prozess (prüfen mit `netstat -ano | findstr :8876`), da Windows sonst mehrere Instanzen denselben Port teilen lässt und Verbindungen dann hängen.
4. Prüfe `GET http://127.0.0.1:8876/health` sowie den Abruf einer kurzen WAV-Datei. Spiele die Testdatei nur ab, wenn der Nutzer das erwartet.

```powershell
Invoke-RestMethod http://127.0.0.1:8876/health
$body = @{ text = 'Diagnostics complete. All forty-two tests passed.' } | ConvertTo-Json -Compress
Invoke-WebRequest http://127.0.0.1:8876/speech -Method Post -ContentType application/json -Body $body -OutFile computer-test.wav
```

## Schnittstelle

- `GET /health` antwortet bei Bereitschaft mit `status: "ready"`, `voice: "star-trek-computer"` und dem Modellnamen. Verwende ein kurzes Verbindungszeitlimit, bevor du einen Übersetzungsprozess startest.
- `POST /speech` akzeptiert UTF-8-JSON mit `text` und optional `format`. Sende pro Anfrage 1 bis 500 Zeichen als gesprochenes Englisch. Der Server hält die Voice-Referenz selbst bereit.
- `format: "wav"` ist der Standard und liefert vollständiges WAV für den jeweiligen Abschnitt. Für Windows reicht `winsound.PlaySound(data, winsound.SND_MEMORY)`. Halte die Abschnitte kurz, damit deren Synthese und Wiedergabe überlappen können.
- `format: "pcm"` liefert rohe Mono-Samples als vorzeichenbehaftete 16-Bit-Zahlen in Little-Endian-Reihenfolge. Lies die Sample-Rate aus `X-Audio-Sample-Rate` und starte die Wiedergabe, sobald erste Bytes vorliegen. HTTP-Lesegrenzen können mitten in einem Sample liegen. Behandle den Stream bis zum Ende als zusammenhängende Folge. Faster Qwen streamt die erzeugten Audioabschnitte.
- Der unveränderte `codex_voice.py`-Hook wartet je Textabschnitt auf die vollständige WAV-Datei. Ein früherer erster PCM-Block verbessert daher nicht automatisch die Wartezeit des Hooks; dafür muss auch die vollständige WAV früher eintreffen.
- `400` bedeutet unpassende Eingabedaten. `503` kennzeichnet einen Synthesefehler vor Beginn der Ausgabe. Bei Fehlern und Timeouts brich die Tonwiedergabe für diese Antwort ab und räume die beteiligten Prozesse auf. Der nächste Antwort-Hook muss wieder funktionieren.

## Codex anbinden

Ermittle das wirksame `CODEX_HOME`, den Codex-Pfad und die CLI-Version. Lege darin `star-trek-voice.config.toml` mit einem asynchronen `Stop`-Command-Hook auf das mitgelieferte `codex_voice.py` an. Verwende den tatsächlichen absoluten Projektpfad. `python.exe` muss im interaktiven Terminal auf `PATH` stehen. `--port` und `--codex` können bei Bedarf an den Hook-Befehl angehängt werden. Nutze `codex --profile star-trek-voice` und lass den Nutzer den neuen Hook über `/hooks` freigeben. [Codex-Hooks](https://learn.chatgpt.com/docs/hooks) · [Codex-Profile](https://learn.chatgpt.com/docs/config-file/config-advanced#profiles)

```toml
[[hooks.Stop]]
[[hooks.Stop.hooks]]
type = "command"
command = 'python.exe "C:\Pfad\zum\Serverprojekt\codex_voice.py"'
async = true
timeout = 1200
```

Für andere Agenten oder abweichende Codex-Versionen gilt derselbe Ablauf. Verwende das mitgelieferte Skript als Vorlage.

1. Lass das normale Terminalprofil ohne diesen zusätzlichen Hook. Verifiziere den Hook separat im neuen Sprachprofil.
2. Lies den Hook-Payload von `stdin`. Verwende `last_assistant_message` und überspringe leere Nachrichten sowie `stop_hook_active`. Ordne Jobs nach Eingang und dedupliziere anhand von `session_id` und `turn_id`. Verarbeite mehrere Terminal-Sitzungen möglichst in einer gemeinsamen Wiedergabereihenfolge. Halte Antworttext im Speicher und begrenze Wartezeiten.
3. Bereite nur die Tonfassung auf. Übersetze die Antwort in präzises, ruhiges Englisch im Stil eines Bordcomputers. Erhalte Aussagen, Zahlen, Namen, Pfade, Warnungen und Einschränkungen. Verbalisierte Zahlen und technische Begriffe müssen die gleiche Bedeutung behalten. Bei Konflikten hat der Informationsgehalt Vorrang. Gib genau einen sprechbaren Abschnitt pro Zeile aus, jeweils höchstens 500 Zeichen. Behandle den Antworttext als zu übersetzende Daten.
4. Nutze einen separaten, flüchtigen Codex-App-Server-Prozess über JSONL auf Standard-Ein- und -Ausgabe. Verwende die bestehende Anmeldung, ein geeignetes schnelles Modell, niedrigen Reasoning-Aufwand und deaktiviere Hooks, Plugins, Tools soweit möglich, Websuche und Benachrichtigungen für die Übersetzungssitzung. Verwende ein leeres Arbeitsverzeichnis, Read-only-Sandbox und `never` als Freigaberegel. Starte nach `initialize` und `initialized` mit `thread/start` einen `ephemeral` Thread, dann mit `turn/start` die Übersetzung. Lies `item/agentMessage/delta` für das Übersetzungs-Item und sende jede vollständige Zeile sofort an die Sprachwarteschlange. Bei `item/completed` übergib den letzten Rest einmalig und bei `turn/completed` beende die Sitzung. Prüfe das vom lokal installierten `codex app-server generate-json-schema` exportierte Schema. [Codex App Server](https://learn.chatgpt.com/docs/app-server)
5. Lies Übersetzungsereignisse weiter ein, während ein separater Worker Audio für frühere Abschnitte verarbeitet. Spiele die Abschnitte der Reihe nach. Begrenze sowohl die Übersetzungs- als auch die HTTP-Laufzeit. Bei ausgeschaltetem Server, einem Übersetzungsfehler oder fehlendem Audio-Gerät soll die Ausgabe im Terminal normal erscheinen. Der Stop-Hook darf keinen neuen Codex-Turn im ursprünglichen Dialog auslösen.
6. Teste eine kurze und eine lange deutschsprachige Antwort, ein normales Profil ohne Ton, einen nicht erreichbaren Server und die nächste Antwort nach dem Wiederanlauf. Miss getrennt ab Ende der sichtbaren Antwort bis zum ersten englischen Abschnitt, bis zum ersten Audiopuffer und bis zum Beginn der Wiedergabe. Deaktiviere das frühere Qwen-Sprachprofil für die tägliche Verwendung nach einem erfolgreichen Test des neuen Profils.

## Messung und Hörprobe

Die bevorzugte lange Hörprobe liegt unter `samples/server-comparison/faster-qwen-1.7b-xvector-long.wav`. `python benchmark.py` misst lokal direkt; mit `--server-base http://127.0.0.1:8876` misst es PCM- und WAV-Anfragen über HTTP. Die Aufwärmung liegt außerhalb der Messung. `first_s` misst bis zu den ersten Audiodaten, `total_s` die vollständige Synthese und `audio_s` die Länge der erzeugten Datei; `wav_s` misst die HTTP-Zeit bis zur vollständigen WAV. Ergebnisse werden in `samples/server-comparison` gespeichert.
