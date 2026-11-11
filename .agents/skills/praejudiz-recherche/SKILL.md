---
name: praejudiz-recherche
description: >
  Sucht eigenständig neue kantonale Präjudizien (Obergerichtsurteile) zu einem Deliktsbereich,
  prüft sie auf Eignung für die Strafzumessungs-DB und legt sie als DB-Eintrag an. Enthält
  verbindliche Prüfregeln für den Dispositiv-Abgleich (Vorinstanz vs. Berufungsgericht), das
  Vorinstanz-Prinzip, Geständnisrabatte, Besonderheiten sowie Redaktionsstandards für Zusammenfassungen.
---

# Präjudizien-Recherche und DB-Eintragung

## Überblick & Datenbank-Architektur

Die Datenbank sammelt systematisch **erstinstanzliche Strafzumessungsentscheide** (Bezirksgerichte, Regionalgerichte, Strafgerichte, Amtsgerichte, Juges de police, Tribunaux de police/pénal). Da erstinstanzliche Entscheide in der Schweiz jedoch selten publiziert werden, dienen publizierte **Berufungsentscheide der Obergerichte bzw. Kantonsgerichte** als primäre Fundgrube.

Daraus ergibt sich das fundamentale **Zwei-Ebenen-Prinzip**:

1. **Strukturierte Datenbankfelder = VORINSTANZ:**
   Die Felder `gericht`, `urteilsdatum`, `hauptsanktion`, `freiheitsstrafe_in_monaten`, `anzahl_tagessaetze`, `vollzug`, `lebensgefahr`, `besondere_gefaehrlichkeit` etc. bilden konsequent das **vorinstanzliche Urteil** ab. Selbst wenn das Berufungsgericht die Strafe später senkt, erhöht oder den Vollzug anpasst, bleiben in diesen Feldern die Werte der Vorinstanz stehen! Davon gibt es zwei Ausnahmen (Nutzerentscheid 10.10.2026, siehe unten).
   * **Ausnahme 1, freie Strafzumessung der Berufungsinstanz:** Konnte die Berufungsinstanz die Strafe frei festlegen, also ohne Einschränkung durch das Verschlechterungsverbot (Art. 391 Abs. 2 StPO), z.B. auf Berufung der Staatsanwaltschaft oder bei einem Schuldspruch erst im Berufungsverfahren auf Berufung der Privatklägerschaft, dürfen die Felder ausnahmsweise **aus Sicht der Berufungsinstanz** ausgefüllt werden (`gericht`, `urteilsdatum`, Sanktion und Vollzug, Score nach deren Schuldsprüchen). Das ist v.a. nötig, wenn die Vorinstanz vom Hauptdelikt freigesprochen hat. Dasselbe gilt, wenn die Berufungsinstanz infolge eines (Teil-)Freispruchs beim Hauptdelikt die Strafe innerhalb des verbliebenen Rahmens eigenständig und frei neu bemessen konnte (Nutzerentscheid 16.10.2026). Begründung in `bemerkungen` festhalten.
   * **Ausnahme 2, Freispruch durch die Berufungsinstanz:** Der Eintrag darf mit den vorinstanzlichen Werten bestehen bleiben, wenn (a) alle Felder aus den Erwägungen erkennbar sind (Vorstrafen, vorinstanzliche Sanktion und Strafzumessung usw.) **und** (b) das erstinstanzliche Urteil nur einen Schuldspruch wegen der Haupttat enthält, ohne weitere Vergehens- oder Verbrechensschuldsprüche, die keinen Konnex zum Hauptdelikt haben. Fehlt eine der Bedingungen, ist der Eintrag zu verwerfen. Gelockert durch Nutzerentscheid vom 11.10.2026: Für (a) genügt, dass die **erfassten Feldwerte** bekannt sind; die Strafzumessungserwägungen der Vorinstanz muss das Berufungsurteil nicht wiedergeben. Dasselbe gilt bei Herabstufung oder Tatbestandswechsel des Hauptdelikts (siehe Tabelle). Unklare Fälle dem Nutzer melden statt selbst löschen.
   *Regelfall bei Berufungsurteilen als Quelle:* `fall_nr` ist die Geschäfts-Nr. des Obergerichts (z.B. `SST.2023.141`, `SK 22 32`), und `url_link` verlinkt das Dokument des Obergerichts.
   * **`url_link`-Konvention nach Kanton:**
     - **ZH:** `https://www.gerichte-zh.ch/fileadmin/user_upload/entscheide/oeffentlich/<dateiname>.pdf` (direkter PDF-Link aus der Entscheidssuche).
     - **BE:** `https://entscheidsuche.ch/docs/BE_ZivilStraf/BE_OG_005_<geschäftsnr>_<datum>.pdf` (nicht die lange `tribunapublikation`-URL verwenden).
     - Andere Kantone: `entscheidsuche.ch`-PDF-Link bevorzugen, falls verfügbar.
2. **`zusammenfassung` = BEIDE INSTANZEN:**
   Die Zusammenfassung ist der einzige Ort in der Datenbank, der den vollständigen Verfahrensverlauf dokumentiert. Sie muss sowohl den Vorinstanzentscheid als auch den **Berufungsausgang mit allen Abweichungen, Gutheissungen, Strafänderungen und Rabatten** wahrheitsgetreu und präzise festhalten.

### Präferenzentscheidung: Erstinstanzliche Urteile als Originalquelle bei Duplikaten

Auf Publikationsplattformen (insbesondere auf `gerichte-zh.ch`) werden zunehmend auch erstinstanzliche Urteile (Bezirksgerichte, z.B. Geschäftsnummern `DG...`, `GG...`) direkt veröffentlicht. Liegt für denselben Fall sowohl das erstinstanzliche Urteil als auch ein oberinstanzliches Berufungsurteil (z.B. Obergericht `SB...`) vor (Duplikat):

* **Vorrang des erstinstanzlichen Urteils:** Das erstinstanzliche Urteil wird **als Originalquelle bevorzugt** (`fall_nr` und `url_link` verweisen auf den erstinstanzlichen Entscheid). Der oberinstanzliche Duplikat-Eintrag wird gelöscht.
* **Juristische Begründung:** Das erstinstanzliche Gericht verfügt über die **volle Kognition bei der Strafzumessung** und unterliegt **keinem Verschlechterungsverbot** (Art. 391 Abs. 2 StPO / *reformatio in peius*). Die Strafzumessungserwägungen sind erstinstanzlich regelmässig deutlich ausführlicher, differenzierter und unverfälschter dargelegt, während das Berufungsgericht oft nur selektiv auf beanstandete Punkte eingeht oder an die vorinstanzliche Strafe gebunden ist.
* **Dokumentation des Instanzenzugs:** Der weitere Instanzenzug (Berufungsentscheid des Ober-/Kantonsgerichts mit Geschäftsnummer, Datum, allfälligen Freisprüchen/Strafkorrekturen) sowie die Löschung des Duplikats werden im Feld `bemerkungen` und in der `zusammenfassung` des verbleibenden erstinstanzlichen Eintrags festgehalten.
* **Subsidiär:** Ist der erstinstanzliche Entscheid nicht als separates Dokument publiziert, bleibt das Obergerichtsurteil als Quelle bestehen, bildet jedoch inhaltlich die Vorinstanz ab.

---

## 1. Auswahlkriterien: Wann ist ein Urteil brauchbar?

Massgebend ist: **Überlebt der Schuldspruch zum Hauptdelikt die Berufung in seiner rechtlichen Qualifikation?**

| Konstellation | Brauchbar? | Vorgehen |
|---|:---:|---|
| Schuldsprüche vollumfänglich bestätigt, Strafe bestätigt oder leicht angepasst | **Ja (Idealfall)** | Vorinstanz-Werte in Felder; Berufungsausgang in Zusammenfassung |
| Nur Privatkläger/Staatsanwaltschaft erhob Berufung, Schuldspruch unangefochten rechtskräftig | **Ja** | Sehr sauber; Vorinstanz-Werte direkt übernehmen |
| Hauptdelikt bestätigt, aber Teilfreispruch bei einem **Nebendelikt** | **Ja** | Score bleibt beim vorinstanzlichen Stand (Nebendelikt mitzählen); Teilfreispruch in `zusammenfassung`/`bemerkungen` festhalten |
| Hauptdelikt bestätigt, Obergericht spricht bei einem **Nebendelikt zusätzlich schuldig** | **Ja** | Score bleibt beim vorinstanzlichen Stand (neues Nebendelikt nicht mitzählen); zusätzlichen Schuldspruch in `zusammenfassung`/`bemerkungen` festhalten |
| Berufungsgericht korrigiert Strafmass (Erhöhung oder Senkung) oder Vollzug (z.B. unbedingt → bedingt) | **Ja** | Strukturierte Felder = Vorinstanz! Die Änderung wird detailliert in der Zusammenfassung begründet. Ausnahme: War die Berufungsinstanz nicht durch das Verschlechterungsverbot gebunden, dürfen die Felder aus ihrer Sicht ausgefüllt werden (Ausnahme 1) |
| Hauptdelikt wird **herabgestuft** oder einem **anderen Tatbestand** zugeordnet, bis hin zur Übertretung (z.B. Betrug → Art. 141bis StGB, qualifizierte → geringfügige Sachbeschädigung, schwere → einfache Körperverletzung) | **Ja, wenn Feldwerte bekannt** | Vorinstanz-Werte in Felder, sofern die erfassten Feldwerte bekannt sind; Herabstufung in Zusammenfassung/`bemerkungen` (Nutzerentscheide 11.10.2026). Unklare Fälle dem Nutzer melden |
| Berufungsinstanz lässt nur die **Qualifikation** des Hauptdelikts wegfallen, Tatbestand bleibt (z.B. gewerbsmässiger → einfacher Betrug, qualifizierte → einfache ungetreue Geschäftsbesorgung) | **Ja** | Vorinstanz-Werte in Felder, sofern die erfassten Feldwerte bekannt sind; Herabstufung in Zusammenfassung/`bemerkungen` (Nutzerentscheid 11.10.2026) |
| Hauptdelikt wird **freigesprochen** (z.B. in dubio pro reo) oder vollständiger Freispruch | **Nur ausnahmsweise** | Grundsätzlich verwerfen. Behalten (mit Vorinstanz-Werten) nur, wenn die erfassten Feldwerte bekannt sind (Wiedergabe der vorinstanzlichen Strafzumessung nicht nötig, Nutzerentscheid 11.10.2026) **und** die Vorinstanz nur wegen der Haupttat verurteilt hatte, ohne weitere Vergehens-/Verbrechensschuldsprüche ohne Konnex zum Hauptdelikt (Ausnahme 2) |
| Rückweisung an die Vorinstanz | **Nein** | Verwerfen |
| Vorinstanz hatte **freigesprochen**, erst Obergericht verurteilt | **Ja, wenn frei zugemessen** | Felder aus Sicht der Berufungsinstanz, sofern sie die Strafe frei festlegen konnte (kein Verschlechterungsverbot, z.B. Berufung der Staatsanwaltschaft oder Privatklägerschaft; Ausnahme 1). Sonst verwerfen |

### Modell-Abgrenzung (Welches Modell wählen?)

* **`SexualdeliktUrteil`**: Ist ein Sexualdelikt (Art. 189, 190, 191, 187 StGB) das dominante oder auch nur ein mitverurteiltes Delikt, gehört der Fall zwingend in `SexualdeliktUrteil` – selbst wenn daneben erhebliche Körperverletzungen, Drohungen oder Freiheitsberaubungen vorliegen.
* **`BetmUrteil`**: Reine oder dominante Betäubungsmitteldelikte (Art. 19 ff. BetmG).
  * **Zwingendes Einsatzstrafen-Prinzip (Keine reinen Annex-Urteile):** Das Betäubungsmitteldelikt **muss** die vorinstanzliche **Einsatzstrafe** tragen! Ist das Betm-Delikt lediglich ein Nebendelikt, das zu einer schwereren Straftat (z.B. Art. 285 StGB Gewalt und Drohung gegen Behörden, Art. 140 StGB Raub, Art. 111 StGB Tötung) hinzuasperiert wurde (wie in Fall ID 426), darf das Urteil **nicht** in `BetmUrteil` aufgenommen werden bzw. muss gelöscht werden (inkl. allfälliger `Betm`-Kinddatensätze).
  * **Ketamin-Achtung:** Ist Ketamin das Hauptbetäubungsmittel, den Fall vorerst überspringen (ML-Modell wurde ohne Ketamin trainiert und wirft bei Ketamin in der DB einen Fehler). Ist Ketamin nur Nebenbestandteil neben einer anderen Hauptdroge, den Fall wie gewohnt eintragen, aber den Ketamin-Anteil nicht als `Betm`-Datensatz erfassen.
* **`Urteil`**: Reine Vermögensdelikte (Art. 138, 139, 140, 144, 146 StGB etc., sofern kein Waffeneinsatz/Gewalt gegen Leib und Leben dominierte). Auch hier gilt: Eines der Hauptdelikte des Modells (`Betrug`, `Veruntreuung`, `ung. Geschäftsbesorgung`, `betr. Missbrauch DVA`, `Diebstahl`, `Sachbeschädigung`) muss die vorinstanzliche Einsatzstrafe tragen; wurde das Vermögensdelikt nur zu einem schwereren Delikt hinzuasperiert, gehört der Fall nicht in `Urteil`.
  * **Feld `gewerbsmaessig` («gewerbsmässig/qualifizierte Begehungsweise», Nutzerentscheid 22.10.2026):** Massgebend ist der vorinstanzliche Schuldspruch beim Hauptdelikt. `True` bei gewerbsmässiger Begehung, bei Veruntreuung nach Art. 138 Ziff. 2 StGB und bei ungetreuer Geschäftsbesorgung nach **Art. 158 Ziff. 1 Abs. 3 StGB** (Bereicherungsabsicht). Das gilt auch bei Gehilfenschaft dazu und bei einem Schuldspruch «teilweise i.V.m. Abs. 3», wenn die Einsatzstrafe auf der qualifizierten Begehung beruht. Art. 158 Ziff. 2 StGB (Missbrauch einer Vertretungsmacht) gilt **nicht** als qualifiziert. Hat erst die Berufungsinstanz die Qualifikation verneint, bleibt `True` (Vorinstanz-Prinzip).
* **`GewaltdeliktUrteil`**: Delikte gegen Leib und Leben (Mord, vorsätzliche Tötung, schwere/einfache Körperverletzung, Tätlichkeiten, Gefährdung des Lebens, Raub, Angriff, Raufhandel). Auch hier gilt: Das Gewaltdelikt muss das tragende Hauptdelikt (Einsatzstrafe) sein.
* **Komplexe Mehrfachtäter- und Seriendelikte**: Fälle mit mehr als 3–4 Tatkomplexen, unzähligen Opfern über viele Jahre oder unentwirrbaren Anklagepunkten im Zweifel überspringen, da die Reduktion auf ein strukturiertes Schema fehleranfällig ist.

---

## 2. Volltextanalyse & Zwingender 2-Phasen-Dispositiv-Abgleich

> [!CAUTION]
> **Häufigste Fehlerquelle bei KI-Agenten:**
> Agenten neigen dazu, den Berufungsausgang zu halluzinieren (z.B. voreilig zu behaupten, die Berufung sei "abgewiesen und das Urteil bestätigt" worden, oder eine Landesverweisung sei "entfallen").
> **Pflicht:** Das erstinstanzliche und das zweitinstanzliche Dispositiv müssen ZWINGEND Wort für Wort gegeneinander abgeglichen werden!

### Volltext beschaffen
Niemals auf abgeschnittene Textauszüge (z.B. die 100k-Zeichen-Grenze bei MCP-Tools) verlassen. Bei langen Entscheiden das vollständige Dokument herunterladen und konvertieren:
```bash
curl -sL "<URL>" -o /tmp/urteil.pdf && pdftotext /tmp/urteil.pdf /tmp/urteil.txt
```

### Phase 1: Vorinstanz-Dispositiv lokalisieren
Im Obergerichtsurteil wird das erstinstanzliche Dispositiv fast immer in der **Prozessgeschichte** wörtlich zitiert (meist unter Ziff. I oder zu Beginn der Erwägungen):
* **Gericht & Urteilsdatum:** Exakte Bezeichnung des erstinstanzlichen Gerichts (z.B. *Bezirksgericht Zofingen*, *Strafgericht Basel-Landschaft*, *Tribunal pénal de la Sarine*) und dessen Datum.
* **Schuldsprüche der Vorinstanz:** Welche Delikte wurden erstinstanzlich bejaht?
* **Vorinstanzliche Sanktion:** Hauptsanktionsart (Freiheitsstrafe / Geldstrafe), Dauer in Monaten bzw. Anzahl Tagessätze, Vollzugsform (bedingt, teilbedingt, unbedingt) und allfällige Landesverweisung.
* **Diese Werte gehören in die strukturierten Datenbankfelder!**

### Phase 2: Berufungs-Dispositiv lokalisieren
Das Schlussdispositiv des Berufungsgerichts suchen (Formulierungen: *«Das Obergericht erkennt:»*, *«Demnach wird erkannt:»*, *«Par ces motifs, la Cour arrête:»*):
* **Wurde die Strafe abgeändert?**
  * Straferhöhung (z.B. bei Berufung der Staatsanwaltschaft) oder Strafsenkung (z.B. bei Berücksichtigung von Eventualvorsatz, Geständnis oder Verfahrensverzögerung)?
  * Strafart geändert? (z.B. Umwandlung einer kurzen Freiheitsstrafe in eine Geldstrafe oder umgekehrt).
  * Die geänderte Strafe **muss mit genauer Zahl** in der Zusammenfassung genannt werden!
* **Wurde der Vollzug abgeändert?**
  * Wurde aus einer unbedingten Strafe eine bedingte Strafe (z.B. mit Probezeit und Bewährungshilfe)?
  * Wurde auf den Widerruf einer Vorstrafe verzichtet?
  * Wurde eine stationäre Massnahme (Art. 59 StGB) durch eine ambulante Massnahme (Art. 63 StGB) ersetzt?
* **Was geschah mit der Landesverweisung?**
  * Prüfen: Wurde die Landesverweisung bestätigt, aufgehoben (z.B. wegen Härtefalls oder FZA Art. 5 Anhang I) oder deren Dauer verändert?
  * *Niemals mutmassen:* Stand im Dispositiv *«wird bestätigt»*, bleibt sie bestehen!
* **Wurden Qualifikationen geändert?**
  * Wurde z.B. Lebensgefahr (Art. 140 Ziff. 4 StGB) entgegen der Vorinstanz bejaht? Wurde ein Nebendelikt gestrichen (Verjährung, ne bis in idem) oder ein Vorwurf verschärft (z.B. Erpressung statt Nötigung)?

---

## 3. Strafminderungsgründe & Besonderheiten (M2M-Feld)

In `GewaltdeliktUrteil` existiert das Many-to-Many-Feld `besonderheiten`. Folgende Besonderheiten sind verfügbar und **müssen aktiv vergeben werden**, wenn sie im Fall vorliegen:

| Besonderheit | Wann vergeben? | Auswirkung auf `zusammenfassung` |
|---|---|---|
| **`Geständnisrabatt`** | Wenn das Gericht dem Täter ein Geständnis, Einsicht, Reue oder aktive Tataufdeckung **ausdrücklich strafmindernd** anrechnet. Bei Berufungsurteilen genügt es, wenn die Berufungsinstanz das Geständnis strafmindernd berücksichtigt; dann ist anzunehmen, dass auch die Vorinstanz dies tat, selbst wenn deren Reduktion nicht bestimmbar ist (Nutzerentscheid 11.10.2026). Nicht genügend: Erwähnung nur bei Prognose oder Landesverweisung. | Das genaue Ausmass bzw. die Begründung des Rabatts zwingend beziffern (z.B. *"Täterkomponente mit 3 Jahren bzw. 4 Monaten strafmindernd berücksichtigt"*). |
| **`verminderte Schuldfähigkeit`** | Wenn das Gericht **Art. 19 Abs. 2 StGB** anwendet (psychiatrisches Gutachten, psychische Störung, Intoxikation). | Grad der Verminderung (leicht, mittelgradig) und psychiatrische Diagnose in der Zusammenfassung erwähnen. |
| **`Verletzung Beschleunigungsgebot`** | Wenn das Gericht eine ungerechtfertigte Verfahrensverzögerung (Art. 5 Abs. 2 StPO) feststellt und die Strafe dafür mindert. | Dauer der Überliegezeit und Umfang der Strafminderung (z.B. *-3 Monate*) festhalten. |
| **`Versuch`** | Wenn das Hauptdelikt beim Versuch geblieben ist (Art. 22 StGB). **Zwingend:** Lautet der Schuldspruch der Vorinstanz auf Versuch, **muss** `'Versuch'` in `besonderheiten` markiert werden (in Modellen mit `versuch`-Boolean zusätzlich dort auf `True`). |
| **`jugendlicheR TäterIn`** | Wenn der Täter im Tatzeitpunkt bis 24 Jahre alt ist (Jugendstrafrecht sowie junge Erwachsene bis einschliesslich 24 Jahre, auch ohne Anwendung von Art. 61 StGB). | Alter bzw. jugendliches/junges Erwachsenenalter in der Zusammenfassung erläutern. |

> [!IMPORTANT]
> `besonderheiten` kann in Django **nicht** im Modell-Konstruktor übergeben werden, sondern erst nach dem Speichern via:
> ```python
> obj.save()
> obj.besonderheiten.set(Besonderheiten.objects.filter(name__in=['Geständnisrabatt', 'verminderte Schuldfähigkeit']))
> ```

---

## 4. Feldreferenz & Spezifische Choices von `GewaltdeliktUrteil`

Choices **niemals erraten**, sondern bei Unklarheit per Shell prüfen.

| Feld | Typ / Choices | Regeln & Typische Fehler |
|---|---|---|
| `hauptdelikt` | Text-Choice | Exakter Name des Delikts, das die **Einsatzstrafe** trägt (`'Mord'`, `'vorsätzliche Tötung'`, `'schwere Körperverletzung'`, `'einfache Körperverletzung'`, `'Raub'`, `'Gefährdung des Lebens'` etc.). Trägt eine versuchte Tat die Einsatzstrafe, Deliktsname hier eintragen und `versuch=True` setzen. |
| `tatmittel` | Text-Choice | **Wichtig:** Die Choice `'Messer/Stichwaffe'` lautet im Modell: *"Messer/Stich-/Schnittwerkzeug (auch Glas/Flasche)"*. Abgebrochene Flaschen oder Glasscherben gehören daher zwingend hierher, **nicht** zu `'andere'`. Knüppel, Stangen, Krücken, Werkzeuge = `'stumpfer Gegenstand'`. Reine Fäuste/Tritte = `'körperliche Gewalt'`. Autos = `'Fahrzeug/Motorfahrzeug'`. |
| `waffe_gefaehrlicher_gegenstand` | Boolean | `True`, wenn ein Messer, eine Schusswaffe, ein gefährlicher Gegenstand (Krücke, Kochlöffel, Metallstange, Glasflasche) als Tatmittel eingesetzt wurde. |
| `vorsatzform` | Choice | `'direktvorsatz'`, `'eventualvorsatz'`, `'fahrlaessig'`, `'unbekannt'`. |
| `taeter_opfer_beziehung` | Choice | `'Partner/Ex-Partner'`, `'Familie'`, `'Bekannte'`, `'flüchtig bekannt'`, `'Unbekannte'`, `'Beziehung unbekannt'`. |
| `verletzungsfolge` | Choice | `'keine'`, `'Tätlichkeit'`, `'leicht'`, `'erheblich'`, `'schwer'`, `'lebensgefährlich'`, `'Tod'`. **Massgebend ist die tatsächlich eingetretene Folge**, nicht die hypothetische Gefahr. |
| `lebensgefahr` | Boolean | `True`, wenn eine konkrete Lebensgefahr für das Opfer geschaffen wurde (auch wenn z.B. Art. 129 StGB mangels Skrupellosigkeit verneint oder Art. 140 Ziff. 4 StGB bejaht wurde). |
| `besondere_gefaehrlichkeit` | Boolean | `True`, wenn besondere Skrupellosigkeit, Grausamkeit oder besondere Gefährlichkeit vorliegt (z.B. Art. 112 oder Art. 140 Ziff. 3 StGB). |
| `deliktsscore_uebrige_delikte` | Integer | Punktesumme aller **weiteren Schuldsprüche ausser dem Hauptdelikt** (**Stand der Vorinstanz**, Änderungen durch das Berufungsgericht bleiben unberücksichtigt, ausser bei Ausnahme 1 im Überblick; Berechnung in `bemerkungen` festhalten). Gilt gleich für `nebenverurteilungsscore` (`Urteil`, `BetmUrteil`):<br>• **+1** pro Vergehen (Höchststrafe bis 3 Jahre)<br>• **+2** pro Verbrechen (Höchststrafe > 3 Jahre)<br>• **+1 zusätzlich**, wenn dieses Nebendelikt mehrfach begangen wurde<br>• Übertretungen zählen 0 Punkte.<br>• Gezählt wird **pro Schuldspruch** im vorinstanzlichen Dispositiv: Separate Schuldsprüche nach demselben Artikel zählen je einzeln, auch neben dem Hauptdelikt (z.B. versuchter Betrug neben gewerbsmässigem Betrug). |
| `hauptsanktion` | Choice | `'0'` Freiheitsstrafe, `'1'` Geldstrafe, `'2'` Busse (Vorinstanz!). |
| `freiheitsstrafe_in_monaten` | Integer | Vorinstanzliche Freiheitsstrafe in Monaten. Bei Geldstrafe `0` setzen. |
| `anzahl_tagessaetze` | Integer | Vorinstanzliche Anzahl Tagessätze. Bei Freiheitsstrafe `0` setzen. |
| `vollzug` | Choice | `'0'` bedingt, `'1'` teilbedingt, `'2'` unbedingt (Vorinstanz!). Bei Aufschub zugunsten Art. 59/61 StGB im Modell meist `'0'` oder `'2'`. |
| `nationalitaet` | Choice | `'0'` Schweiz, `'1'` Ausländer/in, `'2'` unbekannt.<br>• **Zwingender Umkehrschluss bei Katalogtaten ab 1. Oktober 2016:** Fand die Tat nach dem 1. Oktober 2016 statt und enthält der Schuldspruch ein obligatorisches Katalogdelikt nach Art. 66a Abs. 1 StGB (z.B. Art. 187 Ziff. 1/1bis, 188, 189 Abs. 2/3, 190, 191, 193, 193a, 195, 197 Abs. 4 Satz 2 StGB bzw. Tötungs-/schwere Gewaltdelikte) und wird im gesamten Urteil eine Landesverweisung mit **keinem Wort thematisiert**, **muss der Täter Schweizer Staatsangehöriger sein (`'0'`)**, da bei einem Ausländer zwingend eine Prüfung nach Art. 66a StGB erfolgen müsste.<br>• In allen anderen Konstellationen gilt: Nur `'0'`/`'1'`, wenn das Urteil explizite Angaben enthält (Heimatort, Staatsangehörigkeit, Aufenthaltsstatus). |
| `kanton` | FK | ForeignKey auf `Kanton` mit Feld `abk` (z.B. `Kanton.objects.get(abk='BE')`). |

---

## 5. Redaktionsstandards für `kurzsachverhalt` und `zusammenfassung`

### `kurzsachverhalt`
* **Länge:** 1 bis 2 prägnante Sätze im Aktiv.
* **Inhalt:** Ausschliesslich der gerichtlich (zuletzt, i.d.R. vorinstanzlich) festgestellte Sachverhalt, der zur Strafe geführt hat — konkrete Tathandlung, Tatmittel, Ort/Kontext und Verletzungsfolgen in Klammern.
* **Keine** abstrakten Floskeln (*"übte Gewalt aus"*), sondern konkrete Aktionen (*"schlug mit der Faust ins Gesicht und trat mit Füssen gegen den Kopf"*).
* **Keine** Prozess-/Verfahrensangaben und keine Verteidigungsstrategie: nicht ob/wie der Beschuldigte bestritten, gestanden, sich verantwortet oder welche Beweisanträge/Schutzbehauptungen er vorgebracht hat, und nicht wie das Gericht diese gewürdigt hat (z.B. *"wurde als unglaubhafte Schutzbehauptung verworfen"*, *"bestritt den Vorwurf durchgehend"*). Solche Angaben gehören — falls relevant — in `bemerkungen` oder `zusammenfassung`, nicht in `kurzsachverhalt`.

### `zusammenfassung`
> [!IMPORTANT]
> **Verbindliche Mindestanforderungen an das Feld `zusammenfassung`:**
> 1. **Umfang:** Mindestens **1'500 Zeichen** (Richtwert: **1'500 bis 3'000+ Zeichen**). Texte unter 1'500 Zeichen gelten als unvollständig und werden im Audit beanstandet.
> 2. **Form:** Wenn es sich um ein Urteil einer Rechtsmittelinstanz handelt: Exakt **vier nummerierte/gegliederte Absätze**, die im Textfeld zwingend durch eine Leerzeile (`\n\n`) getrennt sind. **Jeder Absatz beginnt mit einem expliziten Header** (wird von Gemini bei fehlenden Headern nachträglich korrigiert):
>    - `1. Sachverhalt & Tatausführung:`
>    - `2. Vorinstanzliches Urteil:` (bei Erstinstanzurteilen: `2. Erstinstanzliches Urteil:`)
>    - `3. Berufungsverfahren & Parteianträge:` (bei Erstinstanzurteilen ohne Berufung: `3. Kein Berufungsverfahren / Rechtsmittel:`)
>    - `4. Berufungsentscheid & Strafzumessungserwägungen:` (bei Erstinstanzurteilen: `4. Strafzumessung & Kostenentscheid:`)
>    Keine Stichpunktlisten als Absätze, keine vorzeitigen Abbrüche!
> 3. **Vollständigkeit:** Sowohl die vorinstanzliche Zumessung als auch das vollständige Berufungsdispositiv mit allen Anträgen, Rechtsfragen und der exakten Strafzumessungsmechanik müssen lückenlos abgebildet sein.
> 4. **Ausschliesslich deutsche Tatbestandsnamen (Verbot französischer Bezeichnungen):** In `kurzsachverhalt`, `zusammenfassung` und `bemerkungen` dürfen **niemals französische Namen von Tatbeständen oder Gesetzen** stehen (weder als alleinstehender Begriff noch in Klammern, z.B. kein *«tentative de meurtre»*, *«assassinat»*, *«brigandage»*, *«lésions corporelles simples/graves»*, *«abus de confiance»*, *«escroquerie»*, *«dommages à la propriété»*, *«contrainte»*, *«menaces»*, *«rixe»*, *«voies de fait»*, *«diffamation»*, *«conduite en état d'incapacité»*, *«faux dans les titres»*, *«rupture de ban»*, *«LStup»*, *«LArm»*, *«LCR»*, *«LEI»* etc.). Zu jedem in einem französischsprachigen Entscheid (Romandie: GE, VD, FR, NE, VS, JU) genannten Delikt muss zwingend der **offizielle deutsche Name des Tatbestands über Fedlex** (bzw. das MCP-Tool `fedlex-connector` / `swiss-caselaw` `get_law` für StGB SR 311.0, SVG SR 741.01, BetmG SR 812.121, WG SR 514.54, AIG SR 142.20) eruiert und ausschliesslich auf Deutsch eingesetzt werden (z.B. *«versuchte vorsätzliche Tötung»*, *«Mord»*, *«Raub»*, *«einfache/schwere Körperverletzung»*, *«Veruntreuung»*, *«Betrug»*, *«Sachbeschädigung»*, *«Nötigung»*, *«Drohung»*, *«Raufhandel»*, *«Tätlichkeiten»*, *«üble Nachrede»*, *«Fahren in fahrunfähigem Zustand»*, *«Urkundenfälschung»*, *«Missachtung einer Einreisesperre»*, *«BetmG»*, *«Waffengesetz [WG]»*, *«SVG»*, *«AIG»*).

#### Die vier Pflicht-Absätze im Detail:

1. **Absatz 1: Sachverhalt & Tatausführung**
   * *Bei Betäubungsmitteldelikten (`BetmUrteil`):* Detaillierte Darlegung der Drogenmengen (Brutto-, Netto- und insbesondere **Reinstoffmengen** gemäss Gutachten), Art der Betäubungsmittel (Kokain, Heroin, Marihuana etc.), Täterrolle (z.B. internationaler Drogenkurier, Grosshändler, Bunkerhalter, Zwischenhändler, Strassenverkäufer/Läufer), Tatzeitraum und geografischer Handlungsradius (Grenzübertritte, Kantone, Übergabeorte), Handlungsformen (Einfuhr, Besitz, Feilbieten, Handel, Lagerung), erzielter bzw. angestrebter Gewinn/Umsatz, Bezahlung/Entlohnung (Kurierlohn, Deckung des Eigenkonsums), allfällige Waffen oder Sicherungsmassnahmen.
   * *Bei Gewaltdelikten (`GewaltdeliktUrteil`):* Wer, wann, wo, wie und warum? Konkrete Handlung, eingesetzte Tatmittel/Waffen, Rolle von Mittätern, Dynamik (Streit, Eifersucht, Überforderung, Provokation), konkrete Verletzungen des Opfers (Brüche, Hämatome, Schnittwunden, Traumata, Hospitalisierung, Arbeitsunfähigkeit).
   * *Bei Sexualdelikten (`SexualdeliktUrteil`):* Konkrete Tathandlungen, Nötigungsmittel/Gewalt, Alter und Schutzbedürftigkeit des Opfers, Tatdynamik, psychische und physische Folgen.
   * *Bei Vermögensdelikten (`Urteil`):* Konkrete Tatmethode je Tatbestand (Betrug: Täuschungshandlung und worin die Arglist lag; Veruntreuung: welche Vermögenswerte anvertraut waren und wie sie zweckwidrig verwendet wurden; ungetreue Geschäftsbesorgung: Vermögensfürsorgepflicht/Stellung und Pflichtverletzung; betrügerischer Missbrauch DVA: Art der Manipulation bzw. unbefugten Datenverwendung; Diebstahl: Modus wie Einbruch, Taschen-, Laden- oder Trickdiebstahl; Sachbeschädigung: Objekt und Schadensbild), Anzahl Einzeltaten, Tatzeitraum, Rolle von Mittätern bzw. Bande, **Deliktssumme** (Gesamtbetrag und der für das Hauptdelikt bzw. die Einsatzstrafe massgebende Betrag — dieser muss mit dem Feld `deliktssumme` übereinstimmen), Art der Geschädigten (Privatpersonen, Unternehmen, Staat/Sozialversicherungen; Vertrauensverhältnis oder besondere Verletzlichkeit, z.B. betagte Opfer), Verwendung des Deliktsgutes (Lebensunterhalt, Schulden, Spielsucht, Luxus), Indizien für Gewerbsmässigkeit (Einkommensanteil, Zeitaufwand, Planmässigkeit) sowie allfällige Schadenswiedergutmachung oder Rückzahlungen.

2. **Absatz 2: Vorinstanzliches Urteil (Erstinstanz)**
   * Welches Gericht sprach an welchem Datum das erstinstanzliche Urteil aus (z.B. *Bezirksgericht Aarau*, *Strafgericht Basel-Stadt*, *Tribunal de police de Genève*)?
   * Sämtliche Schuldsprüche (Hauptdelikt und Nebendelikte) sowie eventuelle vorinstanzliche Freisprüche.
   * Exakt verhängte Hauptsanktion: Dauer der Freiheitsstrafe in Monaten/Jahren bzw. Anzahl Tagessätze der Geldstrafe mit Tagessatzhöhe.
   * Vollzugsform: unbedingt, bedingt (unter Angabe der Probezeit) oder teilbedingt (mit genauem Verhältnis von unbedingtem und bedingtem Teil).
   * Allfällige Massnahmen (Art. 59, 60, 63 StGB), Verbindungsstrafen/Bussen, Landesverweisung (Dauer und Rechtsgrundlage Art. 66a StGB) sowie Zivilforderungen/Genugtuungen.
   * *Bei Vermögensdelikten (`Urteil`) zusätzlich:* Qualifikationen des Hauptdelikts so, wie sie im Schuldspruch stehen (mehrfach, gewerbsmässig, bandenmässig, Gehilfenschaft), Ersatzforderung/Einziehung und Schadenersatz. Bei Widerruf mit Gesamtstrafe bzw. bei Zusatzstrafe (Art. 49 Abs. 2 StGB) klar trennen, welcher Teil auf die neuen Taten entfällt (= Wert im Feld) und welcher auf die widerrufene bzw. frühere Strafe.

3. **Absatz 3 (nur, wenn es sich um ein Urteil einer Rechtsmittel- bzw. Berufungsinstanz handelt): Berufungsverfahren & Parteianträge**
   * Wer hat Berufung bzw. Anschlussberufung erhoben (Beschuldigter, Staatsanwaltschaft, Privatkläger)?
   * Genaue Rechtsbegehren und Anträge der Parteien (z.B. Freispruch von Haupt- oder Nebenvorwürfen, Reduktion des Strafmasses auf ein bestimmtes Quantum, Gewährung des bedingten/teilbedingten Vollzugs, Verzicht auf Landesverweisung oder Verschärfungsantrag der Staatsanwaltschaft).
   * Standpunkt und Rügen der Verteidigung: Bestreitung des Tatnachweises, Geltendmachung von Notwehr/Notwehrexzess, fehlender Vorsatz/Fahrlässigkeit, Beweisanträge, persönliche Notlage, psychische Verfassung oder Verletzung des Beschleunigungsgebots.

4. **Absatz 4: Berufungsentscheid (nur bei Urteilen von Rechtsmittel- bzw. Berufungsinstanzen) & Detaillierte wiedergabe der wichtigsten Strafzumessungserwägungen des Gerichts (wichtigste Info: immer!)**
   * Entscheid des Berufungsgerichts im Dispositiv: Wurde die Berufung abgewiesen, gutgeheissen oder teilweise gutgeheissen? Bestätigung oder Änderung der Schuldsprüche.
   * **Strafzumessungsmechanik im Detail:**
     * **Einsatzstrafe:** Festlegung der Einsatzstrafe für das Hauptdelikt nach objektiver und subjektiver Tatschwere (z.B. Berücksichtigung von Täterrolle, Verschuldensgrad, Hierarchiestufe). Welche Strafzumessungsmerkmale / Gründe hat das Gericht besonders hervorgehoben?
     * **Asperation (Art. 49 Abs. 1 StGB):** Konkrete Strafschärfung für die weiteren Delikte (wie viele Monate/Tage wurden für welches Nebendelikt hinzuasperiert?).
     * **Täterkomponenten & Strafminderungen:**
       * **Geständnisrabatt:** Wurde ein Geständnis, Reue oder Kooperation strafmindernd honoriert? Das Ausmass ist zwingend präzise zu beziffern (z.B. *"Geständnisrabatt von 20% bzw. 8 Monaten"*).
       * **Verminderte Schuldfähigkeit (Art. 19 Abs. 2 StGB):** Wurde eine Einschränkung bejaht (leicht, mittel, schwer), welche Diagnose lag vor und wie stark wurde die Strafe reduziert?
       * **Verletzung des Beschleunigungsgebots (Art. 5 Abs. 2 StPO):** Dauer der Überliegezeit und genaue Kompensation (z.B. Strafminderung um 3 Monate).
       * Vorstrafen, Vorleben und persönliche Verhältnisse.
       * *Bei Vermögensdelikten (`Urteil`):* Gewichtung der Deliktssumme und der Anzahl Geschädigten für die Tatschwere, Strafrahmen bei Gewerbsmässigkeit, Strafmilderung wegen aufrichtiger Reue bzw. Wiedergutmachung (Art. 48 lit. d, Art. 53 StGB) oder wegen Rückzahlungen, einschlägige Vorstrafen bzw. Delinquenz während laufender Probezeit sowie die Legalprognose für den Vollzug.
     * **Definitive Endstrafe:** Das vom Berufungsgericht definitiv ausgefällte Strafmass, die endgültige Vollzugsform (inkl. Probezeit), Entscheid über die Landesverweisung und Kostenregelung.

---

## 6. Workflow zur Datenbank-Eintragung (Python/Django)

Eintragungen immer über `manage.py shell` mit Heredoc ausführen (vermeidet Shell-Escaping-Probleme bei Apostrophen und Anführungszeichen):

```bash
source .venv/bin/activate && python manage.py shell << 'EOF'
from datetime import date
from database.models import GewaltdeliktUrteil, Kanton, Besonderheiten

# 1. Duplikat-Check
fall_nr = "SK 22 999"
if GewaltdeliktUrteil.objects.filter(fall_nr=fall_nr).exists():
    print(f"WARNUNG: {fall_nr} existiert bereits!")
else:
    u = GewaltdeliktUrteil(
        fall_nr=fall_nr,
        url_link="https://entscheidsuche.ch/docs/...",
        gericht="Regionalgericht Bern-Mittelland",
        urteilsdatum=date(2022, 5, 15),
        kanton=Kanton.objects.get(abk="BE"),
        geschlecht="0",
        nationalitaet="1",
        vorbestraft=True,
        vorbestraft_einschlaegig=False,
        hauptdelikt="schwere Körperverletzung",
        versuch=True,
        tatmittel="Messer/Stichwaffe",
        vorsatzform="eventualvorsatz",
        waffe_gefaehrlicher_gegenstand=True,
        bandenmaessig=False,
        besondere_gefaehrlichkeit=False,
        lebensgefahr=True,
        mehrfach=False,
        opferzahl=1,
        taeter_opfer_beziehung="Unbekannte",
        verletzungsfolge="erheblich",
        angegriffenes_koerperteil="Kopf/Hals",
        substanzeinfluss="Alkohol",
        deliktsscore_uebrige_delikte=2,
        hauptsanktion="0",
        freiheitsstrafe_in_monaten=24,
        anzahl_tagessaetze=0,
        vollzug="0",
        verfahrensart="0",
        in_ki_modell=True,
        kurzsachverhalt="...",
        zusammenfassung="...",
    )
    u.full_clean()
    u.save()

    # M2M Besonderheiten NACH dem Speichern setzen
    u.besonderheiten.set(Besonderheiten.objects.filter(name__in=["Versuch", "Geständnisrabatt"]))
    u.save()
    print(f"Erfolgreich angelegt mit ID {u.pk}!")
EOF
```

---

## 7. Abschluss-Checkliste

Vor dem Beenden jedes Falls diese Punkte abhaken:

- [ ] **Schuldspruch zum Hauptdelikt** übersteht die Berufung in seiner Qualifikation unverändert (sonst nur nach Ausnahme 1 oder 2 aus dem Überblick behalten).
- [ ] **Modellabgrenzung** beachtet (keine Sexualdelikte in `GewaltdeliktUrteil`).
- [ ] **Duplikat-Check** auf `fall_nr` durchgeführt.
- [ ] **Vorinstanz-Werte in Feldern:** `gericht`, `urteilsdatum`, `hauptsanktion`, `freiheitsstrafe_in_monaten`, `anzahl_tagessaetze`, `vollzug` bilden exakt das erstinstanzliche Dispositiv ab (bzw. das der Berufungsinstanz, wenn Ausnahme 1 greift; Begründung in `bemerkungen`).
- [ ] **Dispositiv-Abgleich:** Berufungsdispositiv Satz für Satz mit der Vorinstanz verglichen (Strafänderungen, Vollzug, Landesverweisung).
- [ ] **Geständnisrabatt:** Geprüft, ob Geständnis/Reue strafmindernd gewürdigt wurde → falls ja: `besonderheiten` enthält `'Geständnisrabatt'` und Zusammenfassung beziffert den Rabatt.
- [ ] **Verminderte Schuldfähigkeit:** Geprüft, ob Art. 19 Abs. 2 StGB angewandt wurde → falls ja: `besonderheiten` enthält `'verminderte Schuldfähigkeit'`.
- [ ] **Tatmittel-Präzision:** Abgebrochene Glasflaschen/Scherben = `'Messer/Stichwaffe'` (*"auch Glas/Flasche"*); Krücken/Stangen = `'stumpfer Gegenstand'`.
- [ ] **`deliktsscore_uebrige_delikte`** bzw. `nebenverurteilungsscore` anhand der **vorinstanzlichen** Schuldsprüche berechnet.
- [ ] **FS/TS-Konvention:** Bei Freiheitsstrafe `anzahl_tagessaetze=0`; bei Geldstrafe `freiheitsstrafe_in_monaten=0`.
- [ ] **`full_clean()` vor `save()`** ausgeführt.
- [ ] **`besonderheiten`** nach dem Speichern via `.set(...)` zugewiesen.
- [ ] **`kurzsachverhalt`** prägnant (1–2 Sätze) im Aktiv verfasst, nur gerichtlich festgestellter Sachverhalt — keine Prozess-/Verteidigungsangaben (siehe Abschnitt 5).
- [ ] **`zusammenfassung`** ausführlich (1500–3000 Zeichen), vollständig strukturiert (Sachverhalt, Vorinstanz, Berufung, Strafzumessung/Rabatte, Endentscheid) und **ohne vorzeitigen Abbruch** abgeschlossen.
- [ ] **Keine französischen Tatbestandsnamen:** Bei Entscheiden aus der Romandie wurden alle Delikte über Fedlex auf ihre offizielle deutsche Bezeichnung geprüft und ausschliesslich auf Deutsch wiedergegeben (kein «tentative de...», kein «brigandage» etc.).
