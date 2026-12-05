# Lokale Star-Trek-Sprachausgabe für Codex unter Windows

Das optionale Profil `star-trek-voice` fasst fertige Antworten im interaktiven Codex-Terminal auf Englisch im TNG-Bordcomputerstil zusammen. Die sichtbare Antwort erscheint vollständig in der Sprache des Gesprächs. Codex nutzt die bestehende Anmeldung für die englische Sprechfassung. Die Audiosynthese läuft mit der mitgelieferten Star-Trek-Computerstimme lokal und nach dem Modelldownload offline.

## Schnellstart

### Server installieren und starten

1. Öffne PowerShell im vollständigen Projektordner samt WAV-Datei in `reference`. Du brauchst eine CUDA-kompatible NVIDIA-GPU mit ausreichend freiem Grafikspeicher, mehrere Gigabyte freien Speicherplatz und Internetzugang für die Installation. Getestet wurde mit einer RTX PRO 2000 Blackwell Laptop GPU mit rund 8 GiB und mit einer RTX 4070 Ti SUPER mit rund 16 GiB.
2. Führe `python setup_tts.py` aus. Falls `python` im Terminal nicht gefunden wird, nutze den absoluten Pfad einer vorhandenen Python-Installation, etwa `& 'C:\Pfad\zu\python.exe' .\setup_tts.py`. Das Skript erstellt `.tts-environments\faster` mit Python 3.11 und CUDA-PyTorch und lädt Faster Qwen 1.7B X-Vector nach `.model-cache`. Server und Hook verwenden die Umgebung direkt. Du brauchst keine venv von Hand zu erstellen oder zu aktivieren.
3. Starte `.\start-server.ps1` und warte nach dem Laden des Modells auf die Bereitschaftsmeldung für `127.0.0.1:8876`. Lass dieses Terminal geöffnet. Mit `Ctrl+C` beendest du den Server.
4. Prüfe in einem zweiten PowerShell-Fenster `/health` und den Abruf einer kurzen WAV-Datei. Erwartet werden `status: "ready"`, `voice: "star-trek-computer"`, `model: "faster-qwen-1.7b-xvector"` und eine abspielbare Datei.

```powershell
Invoke-RestMethod http://127.0.0.1:8876/health
$body = @{ text = 'Diagnostics complete. All forty-two tests passed.' } | ConvertTo-Json -Compress
Invoke-WebRequest http://127.0.0.1:8876/speech -Method Post -ContentType application/json -Body $body -OutFile (Join-Path $env:TEMP 'computer-test.wav')
```

### Codex-Profil einrichten und testen

Ermittle die ausführbare Datei mit `Get-Command codex.exe`. Falls sie nicht auf `PATH` steht, prüfe bei einer Windows-Standalone-Installation `$env:LOCALAPPDATA\Programs\OpenAI\Codex\bin\codex.exe`. Verwende den tatsächlichen Pfad für `--version` und `login status`, etwa `& 'C:\Pfad\zu\codex.exe' login status`. Das Profil wurde mit Codex CLI `0.174.0` getestet. [Codex CLI unter Windows](https://learn.chatgpt.com/docs/enterprise/windows-deployment)

Lege `star-trek-voice.config.toml` im wirksamen `CODEX_HOME` an. Wenn die Umgebungsvariable `$env:CODEX_HOME` leer ist, liegt das Verzeichnis standardmäßig unter `$env:USERPROFILE\.codex`. Ersetze im Beispiel die Pfade durch die tatsächlichen absoluten Pfade und behalte die doppelten Anführungszeichen innerhalb des TOML-Strings bei. Ergänze bei einem bestehenden Sprachprofil den Abschnitt `UserPromptSubmit` mit denselben Python- und Skriptpfaden wie im Stop-Hook. Wenn du den Server mit `--port` auf einem anderen Port startest, ergänze im Stop-Hook denselben Port, etwa `--port 8877`. [Codex-Hooks](https://learn.chatgpt.com/docs/hooks) · [Codex-Profile](https://learn.chatgpt.com/docs/config-file/config-advanced#profiles)

```toml
[[hooks.UserPromptSubmit]]
[[hooks.UserPromptSubmit.hooks]]
type = "command"
command = '"C:\Projekte\Star_Trek_Computer_Voice\.tts-environments\faster\Scripts\python.exe" "C:\Projekte\Star_Trek_Computer_Voice\codex_voice.py"'
timeout = 5

[[hooks.Stop]]
[[hooks.Stop.hooks]]
type = "command"
command = '"C:\Projekte\Star_Trek_Computer_Voice\.tts-environments\faster\Scripts\python.exe" "C:\Projekte\Star_Trek_Computer_Voice\codex_voice.py" --codex "C:\Pfad\zu\codex.exe"'
async = true
timeout = 1200
```

1. Starte `codex --profile star-trek-voice` in einem interaktiven Terminal. Falls `codex` nicht auf `PATH` steht, nutze `& 'C:\Pfad\zu\codex.exe' --profile star-trek-voice`. Prüfe und bestätige den Eingabe- und den Stop-Hook im Sprachprofil über `/hooks`.
2. Stelle dieselbe deutschsprachige Frage einmal normal und einmal mit `Ausführlich vorlesen` als letzter Zeile. Prüfe in beiden Fällen die vollständige Textantwort sowie die Namen, Zahlen und Einschränkungen in der englischen Ansage. Die Detailfassung soll dem Text näher folgen. Stelle danach eine weitere Frage ohne Zusatz. Sie soll wieder kurz angesagt werden. Führe den Test im interaktiven Terminal durch. Bei der Einrichtung mit `0.174.0` erzeugte `codex exec` keinen Sprachauftrag.
3. Probiere einen Turn mit dem Standardprofil und einen mit dem Sprachprofil bei gestopptem Server aus. Beide sollen normal und stumm abschließen. Starte den Server erneut und prüfe, ob die nächste Antwort im Sprachprofil wieder vorgelesen wird. Falls du vorher ein anderes Qwen-Sprachprofil täglich verwendet hast, wechsle nach erfolgreichem Hörtest zum neuen Profil.

## Fehlerbehebung

- **Modelldownload bricht ab.** Wiederhole zunächst das Setup. Falls die Paketinstallation abgeschlossen ist, der Download der großen Modelldatei aber wiederholt abbricht, lade das Modell aus dem Projektordner mit Xet erneut. Beim getesteten Wiederanlauf genügte dafür die vorhandene Python-Umgebung. Führe die folgenden Befehle in einem separaten PowerShell-Fenster aus dem Projektordner aus. Der letzte Befehl prüft Modell und Stimmreferenz mit einem lokalen Warmlauf.

  ```powershell
  $env:HF_HOME = Join-Path $PWD.Path '.model-cache'
  $env:HF_HUB_DISABLE_XET = '0'
  $env:HF_HUB_DOWNLOAD_TIMEOUT = '90'
  & .\.tts-environments\faster\Scripts\python.exe -c "from voice_models import download_model; print(download_model())"
  if ($LASTEXITCODE -eq 0) {
      & .\.tts-environments\faster\Scripts\python.exe .\start_server.py --check-model
  }
  ```

- **Port ist belegt.** Prüfe mit `Get-NetTCPConnection -LocalPort 8876 -State Listen`, welcher Prozess lauscht. Beende eine alte Instanz des Sprachservers mit `Ctrl+C` in ihrem Terminal oder verwende einen freien Port für Server und Hook. Betreibe den Sprachserver nur einmal.
- **Das Profil bleibt stumm.** Prüfe zuerst `/health` und `/speech`. Prüfe, ob die Sitzung mit `--profile star-trek-voice` gestartet wurde und der Stop-Hook unter `/hooks` freigegeben ist. Kontrolliere die Pfade, den Port und die Codex-Anmeldung. Für die englische Sprechfassung braucht Codex Internetzugang.
- **Die Detailansage bleibt kurz.** Setze `Ausführlich vorlesen` auf eine eigene letzte Zeile und prüfe, ob der Eingabe-Hook unter `/hooks` freigegeben ist.

## Schnittstelle

- `GET /health` antwortet bei Bereitschaft mit `status: "ready"`, `voice: "star-trek-computer"` und dem Modellnamen. Verwende ein kurzes Verbindungszeitlimit, bevor du einen Übersetzungsprozess startest.
- `POST /speech` akzeptiert UTF-8-JSON mit `text` und optional `format`. Sende pro Anfrage 1 bis 500 Zeichen als gesprochenes Englisch. Der Server hält die Voice-Referenz selbst bereit.
- `format: "wav"` ist der Standard und liefert vollständiges WAV für den jeweiligen Abschnitt. Für Windows reicht `winsound.PlaySound(data, winsound.SND_MEMORY)`. Halte die Abschnitte kurz, damit deren Synthese und Wiedergabe überlappen können.
- `format: "pcm"` liefert rohe Mono-Samples als vorzeichenbehaftete 16-Bit-Zahlen in Little-Endian-Reihenfolge. Lies die Sample-Rate aus `X-Audio-Sample-Rate` und starte die Wiedergabe, sobald erste Bytes vorliegen. HTTP-Lesegrenzen können mitten in einem Sample liegen. Behandle den Stream bis zum Ende als zusammenhängende Folge. Faster Qwen streamt die erzeugten Audioabschnitte.
- Der `codex_voice.py`-Hook wartet je Textabschnitt auf die vollständige WAV-Datei. Die Wartezeit bis zur Wiedergabe hängt deshalb davon ab, wann die vollständige WAV-Datei eintrifft.
- `400` bedeutet unpassende Eingabedaten. `503` kennzeichnet einen Synthesefehler vor Beginn der Ausgabe. Bei Fehlern und Timeouts brich die Tonwiedergabe für diese Antwort ab und räume die beteiligten Prozesse auf. Der nächste Antwort-Hook muss wieder funktionieren.

## Hook an andere Agenten oder Codex-Versionen anpassen

Verwende das mitgelieferte `codex_voice.py` als Vorlage.

1. Lass das normale Terminalprofil ohne diesen zusätzlichen Hook. Verifiziere den Hook separat im neuen Sprachprofil.
2. Lies den Hook-Payload von `stdin`. Erfasse die Wahl der Detailfassung bei `UserPromptSubmit` und ordne sie über `session_id` und `turn_id` dem Stop-Ereignis zu. Verwende beim Stop-Hook `last_assistant_message` und überspringe leere Nachrichten sowie `stop_hook_active`. Dedupliziere und ordne die Wiedergabejobs über mehrere Terminal-Sitzungen hinweg. Halte Antworttext im Speicher und begrenze Wartezeiten.
3. Bereite die Tonfassung in präzisem, ruhigem Englisch im Stil des TNG-Bordcomputers auf. Gib standardmäßig ein bis drei Sätze aus. Folge in der Detailfassung der Textantwort und erhalte die wesentlichen Schritte, Zahlen, Namen und Pfade. Erhalte in beiden Fassungen Warnungen und Einschränkungen, die die Aussage verändern. Gib genau einen sprechbaren Abschnitt pro Zeile aus, jeweils höchstens 500 Zeichen. Behandle den Antworttext als Quelldaten.
4. Nutze einen separaten, flüchtigen Codex-App-Server-Prozess über JSONL auf Standard-Ein- und -Ausgabe. Verwende die bestehende Anmeldung, ein geeignetes schnelles Modell, niedrigen Reasoning-Aufwand und deaktiviere Hooks, Plugins, Tools soweit möglich, Websuche und Benachrichtigungen für die Übersetzungssitzung. Verwende ein leeres Arbeitsverzeichnis, Read-only-Sandbox und `never` als Freigaberegel. Starte nach `initialize` und `initialized` mit `thread/start` einen `ephemeral` Thread, dann mit `turn/start` die Übersetzung. Lies `item/agentMessage/delta` für das Übersetzungs-Item und sende jede vollständige Zeile sofort an die Sprachwarteschlange. Bei `item/completed` übergib den letzten Rest einmalig und bei `turn/completed` beende die Sitzung. Prüfe das vom lokal installierten `codex app-server generate-json-schema` exportierte Schema. [Codex App Server](https://learn.chatgpt.com/docs/app-server)
5. Lies Übersetzungsereignisse weiter ein, während ein separater Worker Audio für frühere Abschnitte verarbeitet. Spiele die Abschnitte der Reihe nach. Begrenze sowohl die Übersetzungs- als auch die HTTP-Laufzeit. Bei ausgeschaltetem Server, einem Übersetzungsfehler oder fehlendem Audio-Gerät soll die Ausgabe im Terminal normal erscheinen. Der Stop-Hook darf keinen neuen Codex-Turn im ursprünglichen Dialog auslösen.
6. Verwende die Testfälle aus dem Schnellstart. Miss für einen Vergleich getrennt ab Ende der sichtbaren Antwort bis zum ersten englischen Abschnitt, bis zum ersten vollständigen WAV-Puffer und bis zum Beginn der Wiedergabe.

## Messung und Hörprobe

Die bevorzugte lange Hörprobe liegt unter `samples/server-comparison/faster-qwen-1.7b-xvector-long.wav`. Führe für lokale Messungen `& .\.tts-environments\faster\Scripts\python.exe .\benchmark.py` aus. Ergänze `--server-base http://127.0.0.1:8876`, um PCM- und WAV-Anfragen an den laufenden Server zu messen. Die Aufwärmung liegt außerhalb der Messung. `first_s` misst bis zu den ersten Audiodaten, `total_s` die vollständige Synthese, `audio_s` die Länge der erzeugten Datei und `wav_s` die HTTP-Zeit bis zur vollständigen WAV. Ergebnisse werden in `samples/server-comparison` gespeichert.
