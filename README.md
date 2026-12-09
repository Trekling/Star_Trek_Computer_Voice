# Star Trek Computer Voice

Lass dir fertige Antworten aus dem Codex-Terminal kurz auf Englisch im Stil des TNG-Bordcomputers ansagen. Im Terminal liest du die vollständige Antwort weiterhin in der Sprache des Gesprächs.

[Englische Hörprobe anhören](samples/server-comparison/faster-qwen-1.7b-xvector-long.wav)

Für Hermes Desktop gibt es eine [eigene Einrichtung](HERMES-SETUP.md) mit demselben lokalen Sprachserver.

## Einmal einrichten

Du brauchst einen Windows-Rechner mit CUDA-fähiger NVIDIA-GPU, eine Python-Installation und das Codex-CLI mit aktiver Anmeldung. Die [Einrichtungsanleitung](CODEX-SETUP.md) führt dich durch die Installation des Sprachservers und die Freigabe des Sprachprofils. Das Setup erstellt die Python-Umgebung automatisch.

## Im Alltag

1. Öffne PowerShell im Projektordner und starte den Sprachserver.

   ```powershell
   .\start-server.ps1
   ```

2. Warte auf `Ready at http://127.0.0.1:8876` und lass das Fenster geöffnet.
3. Öffne ein zweites Terminal und starte Codex mit dem Sprachprofil.

   ```powershell
   codex --profile star-trek-voice
   ```

   Falls das Terminal `codex` nicht findet, verwende den absoluten CLI-Pfad aus der [Einrichtungsanleitung](CODEX-SETUP.md#codex-profil-einrichten-und-testen).

Setze **Ausführlich vorlesen** als letzte Zeile unter deine Frage, wenn die Stimme diese Antwort näher am Text wiedergeben soll. Die nächste Frage wird wieder kurz angesagt. Falls dein Sprachprofil bisher nur den Stop-Hook enthält, ergänze einmalig den Eingabe-Hook aus der [Einrichtungsanleitung](CODEX-SETUP.md#codex-profil-einrichten-und-testen).

Für eine stille Sitzung starte Codex wie gewohnt mit `codex`. Wenn du den Sprachserver beenden möchtest, drücke in seinem Fenster `Ctrl+C`.

Die Stimme wird lokal erzeugt. Für die englische Sprechfassung nutzt das Sprachprofil deine Codex-Anmeldung und braucht Internetzugang. Wenn keine Stimme zu hören ist, erscheint die Antwort weiterhin im Terminal. Die [Fehlerbehebung](CODEX-SETUP.md#fehlerbehebung) zeigt dir, wie du Server und Profil prüfst.
