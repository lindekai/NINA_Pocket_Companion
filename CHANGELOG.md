# Changelog

## Unveröffentlicht

### Sprache
- Display-Texte auf Deutsch und Englisch: `TR("deutsch","english")` im Sketch, ausgewählt beim Kompilieren über `NINA_LANGUAGE` (`LANG_EN` oder `LANG_DE`). Standard ist Englisch; `#define NINA_LANGUAGE LANG_DE` in `secrets.h` stellt auf Deutsch, ohne den Sketch zu ändern. `secrets_example.h` enthält die Zeile auskommentiert.
- Im Englischen heißt die Markierung für veraltete Werte `OLD` statt `ALT`.
- Höhenseite ohne Standort: Der Hinweis nennt jetzt `SECRET_SITE_LAT`/`SECRET_SITE_LON` in `secrets.h` statt der alten Sketch-Konstanten.
- Beide Sprachen kompilieren; der deutsche Build enthält keine englischen Texte. Die englischen Texte sind noch nicht auf dem Gerät geprüft.

### Deep Sleep
- Nach `DEEP_SLEEP_MIN` Minuten ohne Tastendruck (Standard 10, `0` = nie) geht der Companion in den Deep Sleep, auch während einer Session. Display, Hintergrundbeleuchtung, WLAN und Akkumessung sind dann aus; Hintergrundbeleuchtung und Spannungsteiler werden per GPIO-Hold sicher ausgehalten.
- Rechte Taste 5 s halten schickt ihn jederzeit schlafen. Ab der ersten Sekunde zählt die Fußzeile herunter (`AUS IN 4 S` …), losgelassen vorher bleibt es ein kurzer Druck. Eingeschlafen wird erst nach dem Loslassen.
- Aufwachen nur mit der rechten Taste, die dazu 5 s gehalten werden muss; ein kurzer Druck schickt ihn gleich wieder schlafen.
- Neue Geste `G_LONG_PAGE` in `companion_logic.h` mit Host-Tests. Die Info-Seite zeigt „Display aus / Schlaf“.
- Auf dem T-Display geprüft: Einschlafen und Aufwachen per rechter Taste sowie das automatische Einschlafen nach 10 Minuten.

### Gehäuse
- USB-C-Buchse nachgemessen: `USB_TOP` 1,2 mm (vorher geschätzt 2,0), `USB_OUT` 2,0 mm (4,0), `USB_LEN` 7,0 mm (7,4). `PCB_L` ist damit 50,0 mm, die Gesamtlänge bleibt 52 mm.
- Taster nachgemessen: `BTN_FROM_USB` 7,0 mm (vorher geschätzt 6,2), die Tastermitten liegen 5 mm innerhalb der Platinenkante. Die Tasten im Deckel rücken damit 0,8 mm weiter zur Displayseite.
- Die Freistellung im Deckel richtet sich jetzt nach den Tastern (1,8 mm), weil die Buchse niedriger ist als angenommen. Die USB-Öffnung sitzt 0,4 mm tiefer.
- Deckel: Am USB-Ende blieb von den seitlichen Führungsleisten ein 0,35 mm dünner, frei hängender Streifen stehen, der sich nicht drucken ließ. Die Freistellung reicht jetzt bis unter die Leisten.
- Unterteil: Projektname und „© 2026 by Kai Linde“ auf der Unterseite eingraviert (0,5 mm tief, `LABEL`). Für die Schrift braucht `gehaeuse.py` jetzt zusätzlich `matplotlib`.
- Deckel: Über der USB-C-Buchse ist der Deckel jetzt 10 mm breit ganz ausgeschnitten (`USB_NOTCH_W`), damit die Buchse ihn nicht anhebt und er plan auf dem Display liegt.
- Deckel: Die Platine rutschte im Gehäuse. Die Führungsleisten neben der Platine laufen jetzt bis zur Stirnwand durch (vorher endeten sie 7,5 mm davor) und reichen 1,5 mm unter die Platine (`GUIDE_DEPTH`, vorher nur 0,3 mm über deren Unterkante). Neben der Buchse halten zwei Anschläge die Platinenkante auf der USB-Seite; vorher konnte die Platine dort etwa 2,3 mm in Richtung Wandöffnung wandern. Am anderen Ende hält eine Querleiste am Deckel die Platine; dafür ist das Gehäuse 1,5 mm länger (`END_STOP`, jetzt 57,3 mm). Führungen und Anschläge fassen die Platine rundum mit 0,15 mm Spiel ein (`FRAME_CLR`, vorher 0,3 mm).
- Rastung: Die Wülste am Deckel griffen wegen des Passungsspiels nur 0,15 mm in die Nut, der Deckel hielt kaum. Sie greifen jetzt 0,4 mm (`SNAP_DEPTH`), die Nut im Unterteil ist passend tiefer.
- Deckel: Die Tasten gingen zu schwer und trafen den Taster schlecht. Die Zungen sind jetzt 14 statt 9 mm lang, reichen 2 mm weiter zur USB-Seite und sind von unten auf 1,0 mm ausgedünnt (vorher volle 1,4 mm). Der alte Stößel war nur 0,1 mm hoch und wurde praktisch nicht gedruckt; jetzt sitzt mittig über dem Taster ein Kissen (Ø 3 mm), das bis auf 0,15 mm an ihn heranreicht. Neue Parameter: `BTN_TONGUE_L`, `BTN_TONGUE_W`, `BTN_TONGUE_TIP`, `BTN_TONGUE_T`, `BTN_PAD_R`, `BTN_GAP`.
- Deckel: Die Platine passte der Länge nach nicht zwischen die Anschläge. Querleiste und die beiden Anschläge an der USB-Seite haben jetzt je 0,6 mm Spiel zur Platinenkante (`STOP_CLR`, vorher 0,15 mm wie `FRAME_CLR`). Getestet: knapp, aber passt.
- Unterteil: Die USB-Öffnung in der Stirnwand war 12 mm breit, der Ausschnitt im Deckel und der Raum zwischen dessen Anschlägen nur 10 mm. Der Deckel stand dort je Seite 1 mm über. Die Wandöffnung ist jetzt ebenfalls 10 mm breit (`USB_W`, vorher 12 mm); `USB_NOTCH_W` entfällt, der Deckel nutzt `USB_W`. Der Stecker musste schon bisher zwischen den 10 mm auseinanderliegenden Anschlägen durch.
- Probedruck mit allen Änderungen: Platine, Deckel und USB-Öffnung passen.

### Dokumentation
- Render- und Promo-Skripte aufgeräumt: `render_mockups.py` stellt `device_screen_origin()`, `shadow_pad()` und `drop_shadow()` bereit, `render_case.py` die Explosionsansicht als `exploded_view()`. `make_reel.py` und `make_story.py` nutzen diese Helfer statt eigener Kopien. Mockups bleiben pixelgleich, Reel und Story-Bilder werden wie bisher erzeugt.
- Neues Foto vom Companion im aktuellen Gehäuse (`companion-gehaeuse.jpg`, ohne Metadaten) neben dem ersten Foto im Abschnitt „Im Einsatz“.
- Neue Skripte `tools/promo/make_reel.py` und `tools/promo/make_story.py`: erzeugen das Instagram-Reel (1080 × 1920, 30 fps, ca. 28 s, Englisch) und sechs Story-Bilder aus Mockups, Gehäuse-Renderings und dem Foto. Ausgabe nach `tools/promo/out/`, der Ordner ist in `.gitignore`. In README und README.de.md beschrieben.
- Neues Skript `tools/render_case.py`: rendert das Gehäuse direkt aus den STL-Dateien (numpy + Pillow) – Ansicht, Explosionsansicht, drehendes GIF und eine Zeichnung mit Draufsicht, Vorderansicht, USB-Seite und Hauptmaßen (deutsch und englisch). Eingebunden in README und Gehäuse-README.
- README und Gehäuse-README zweisprachig: Englisch in `README.md`, Deutsch in `README.de.md`, oben jeweils ein Sprachumschalter.
- `render_mockups.py` erzeugt beide Sprachen: Englisch nach `docs/images/`, Deutsch nach `docs/images/de/`. Die deutschen Bilder sind pixelgleich mit den bisherigen.
- Mockups: Info-Seite auf v0.3 aktualisiert, neue Bilder für den Nachtmodus (Session, Höhenverlauf) und den Helligkeitsbalken. `render_mockups.py` bildet dazu die Rot-Umrechnung und den Balken der Firmware nach.
- Gehäuse-README: Draufsicht auf das USB-Ende, die zeigt, wie `BTN_FROM_USB`, `USB_OUT` und `USB_LEN` gemessen werden.
- README: Foto vom fertigen Companion im gedruckten Gehäuse am Teleskop im Abschnitt „Im Einsatz“.
- README: Gesten, Konfiguration, Info-Seite, Teststand und Roadmap um den Deep Sleep ergänzt; Probedruck und Foto in der Roadmap abgehakt. Gehäuse-README: Probedruck vermerkt, Hinweis zum fehlenden Schalter verweist auf den Deep Sleep.
- README: Abschnitt „Autor“ durch „Credits“ ersetzt, mit Dank an die Community (Dark Matters Discord) und die verwendete Software.

## v0.3 – November 2026

### Nachtmodus
- Beide Tasten gleichzeitig schalten den Nachtmodus um: Das Bild wird in Rottöne auf Schwarz umgerechnet, die Hintergrundbeleuchtung nutzt eigene, niedrige Stufen.
- Ohne Bildpuffer (Notfallpfad) wird nur gedimmt.

### Helligkeit
- Hintergrundbeleuchtung per PWM in 5 Stufen, getrennt für Tag (`BRIGHTNESS_DAY`) und Nacht (`BRIGHTNESS_NIGHT`).
- Linke Taste lang (0,8 s) schaltet die Stufe des aktiven Modus weiter; ein Balken in der Fußzeile zeigt sie 1,5 s lang an.
- Nachtmodus und beide Stufen werden gespeichert und überleben einen Neustart.

### Gehäuse
- Nach dem ersten Probedruck: Der Deckel lag auf der USB-C-Buchse auf und konnte nicht plan auf dem Display liegen. Die Buchse steckt in der Platine und reicht bis etwa auf Displayhöhe, ebenso die Taster.
- Deckel: Auf den letzten ca. 8 mm zur USB-Seite drückt er nicht mehr auf die Platine und ist innen bis 0,4 mm ausgespart.
- Displayfenster 16 × 27 mm statt 15 × 26, Mitte 1,5 mm weiter zum TTGO-Ende (`WIN_CX` 19,5 mm).
- Tasten 1,7 mm weiter von der USB-Spitze entfernt (`BTN_FROM_USB` 6,2 mm, jetzt von der Buchsenspitze gemessen).
- USB-Öffnung 12 × 6 mm, mittig auf der Buchse statt auf der Platinenmitte; nach oben bis zum Deckel offen.
- Neue Parameter `USB_TOP`, `USB_OUT`, `USB_LEN`; `PCB_L` ist jetzt die Platine ohne Buchse. Die neuen Werte sind aus Fotos geschätzt und müssen noch nachgemessen werden.

### Bedienung
- Kurze Tastendrücke wirken jetzt beim Loslassen, damit sich Doppel- und Langdruck davon unterscheiden lassen.
- Bei ausgeschaltetem Display weckt jede Geste nur das Display.

### Sonstiges
- Seite **Info** zeigt Helligkeitsstufen und Nachtmodus.
- Tastenlogik, Rot-Umrechnung und Stufen liegen in `companion_logic.h` und haben Host-Tests (`tools/test_companion_logic.cpp`).

### Getestet
- Auf dem Gerät geprüft: Tag- und Nachtmodus, alle Helligkeitsstufen, Speichern über einen Neustart, Aufwecken per Geste nach dem Display-Timeout sowie kurze Tastendrücke beim Loslassen ohne Fehlauslösung bei beiden Tasten.

## v0.2 – November 2026

### Akku
- Akkuanzeige: Spannung über den Spannungsteiler des T-Display (GPIO34, freigeschaltet über GPIO14), geglättet.
- Akkusymbol mit Füllstand in der Kopfzeile, Spannung und geschätzter Ladestand auf der Seite **Info**; `USB`, wenn USB angesteckt ist.
- Abschaltbar mit `BATTERY_MONITOR = false`.

### Display-Timeout
- Display geht nach `DISPLAY_TIMEOUT_MIN` Minuten ohne Tastendruck aus (Standard 5, `0` = immer an); Hintergrundbeleuchtung aus, Displaycontroller im Schlafmodus.
- Der erste Tastendruck weckt nur das Display.
- Bei ausgeschaltetem Display wird seltener abgefragt (`POLL_MS_DISPLAY_OFF`, Standard 30 s).
- `WAKE_ON_EVENTS`: Display schaltet sich bei Sequenzende (→ Session), Verbindungsverlust (→ Systemstatus) und Akku ≤ 10 % (→ Info) selbst ein.

### Sonstiges
- Seite **Info** neu aufgeteilt (Akku, Display-Timeout).
- Seitentitel auf 8 Zeichen begrenzt, damit das Akkusymbol Platz hat.

### Getestet
- Auf dem T-Display bestätigt: plausible Akkuspannung ohne USB, Anzeige `USB` bei angestecktem Kabel, Display-Timeout und Aufwecken per Tastendruck ohne Weiterblättern.

## v0.1 – November 2026

### Anzeige
- Bild um 180° gedreht: USB-C und Tasten unten.
- Werte und Seitentitel in doppelter Schriftgröße; längere Texte klein, aber vollständig (bis 21 Zeichen).
- Flackerfreier Bildaufbau über einen Bildpuffer im Speicher.
- Fußzeile mit den Tastenfunktionen `WEITER` / `MENU`.
- Zuletzt bekannte Werte bleiben bei Verbindungsverlust sichtbar und sind mit `ALT` markiert.
- Umlaute aus N.I.N.A. werden für die Display-Schrift umschrieben (ü → ue).
- Zu lange Texte, die am Rand umgebrochen wären, gekürzt.

### N.I.N.A.-Daten
- Sequenzstatus aus dem Sequenzbaum der Advanced API v2: Status, aktuelles Ziel, laufender Schritt, Belichtungszeit und Frames.
- JSON-Verschachtelungstiefe auf 40 Ebenen erhöht – der Sequenzbaum war für die Standardgrenze (10) zu tief.
- Kamera: Soll-Temperatur (`TargetTemp` / `TemperatureSetPoint`) und Kühlleistung.
- Guider: RMS aus `RMSError.Total.Arcseconds` und Guider-Status; RMS nur während des Guidings.
- Antworten werden ohne Chunked Encoding angefordert (`HTTP/1.0`), damit ArduinoJson sie direkt lesen kann.

### Netzwerk
- Auto-Discovery: Ist `NINA_HOST` leer, wird der N.I.N.A.-PC im eigenen /24-Netz gesucht, per `GET /v2/api/version` bestätigt und im Flash gespeichert.
- Verbindungs-Timeout 1,5 s; ist N.I.N.A. nicht erreichbar, werden die übrigen Abfragen der Runde übersprungen.
- Beim Start wird bis zu 10 s auf das WLAN gewartet; nach einem Reconnect wird sofort abgefragt.

### Konfiguration
- WLAN-Zugangsdaten und Standort in `secrets.h` ausgelagert (in `.gitignore`), Vorlage `secrets_example.h`.

### Projekt
- Projektseite mit pixelgenauen Mockups (`tools/render_mockups.py`).
- 3D-druckbares Gehäuse für T-Display und 1100-mAh-Akku (`hardware/gehaeuse`).
- MIT-Lizenz.
