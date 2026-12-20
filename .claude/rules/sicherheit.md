# Sicherheit und Datenschutz

- **Keine Geheimnisse und keine Trainingsdaten ins Repo**: keine Passwörter, Tokens, API-Schlüssel, E-Mail-Adressen, echten Aktivitäten oder persönlichen Ziele. Die Chronik im Repo enthält nur neutrale Beispielziele und einen Musterplan. `.claude/hooks/secret_guard.py` blockiert offensichtliche Fälle.
- Das Garmin-Passwort wird nur auf der lokalen Anmeldeseite eingegeben, **nie im Chat**, nie in Code, `.env` im Repo oder Logs.
- Tokens liegen in `~/.garminconnect` und werden nie gelesen, ausgegeben oder kopiert.
- `.env` ist gitignored; Beispiele nur in `.env.example` mit Platzhaltern.
- Persönliche Garmin-API-Schlüssel, E-Mail-Adressen und echte Trainingsdaten gehören nicht ins Repo, auch nicht in Tests, Doku oder Commit-Messages.
- Die lokale Anmeldeseite lauscht nur auf `127.0.0.1`; das nicht ändern.
- Kein zentrales Hosting fremder Garmin-Konten vorschlagen: jede Person betreibt den Server selbst.
