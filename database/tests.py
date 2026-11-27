import re
from datetime import date, timedelta

from django import forms
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .forms import (
    BetmUrteilBearbeitenForm,
    GewaltdeliktUrteilBearbeitenForm,
    SexualdeliktUrteilBearbeitenForm,
    UrteilBearbeitenForm,
)

from .prognoseverlauf import (
    AUSBLENDUNG_IN_MONATEN,
    BETM_AUSBLENDUNG_IN_MONATEN,
    BETM_KERNBREITE_IN_MONATEN,
    KERNBREITE_IN_MONATEN,
    RAMPE,
    verlauf_erstellen,
)

from .templatetags.strafmass_formatierung import (
    freiheitsstrafe_anzeige,
    freiheitsstrafe_detail_anzeige,
    freiheitsstrafe_jahre_monate_anzeige,
    freiheitsstrafe_monate_tooltip,
)
from .filterspec import (
    BETM_FILTER_CONFIG,
    GEWALTDELIKT_FILTER_CONFIG,
    SEXUALDELIKT_FILTER_CONFIG,
    URTEIL_FILTER_CONFIG,
    datensaetze_erstellen,
    filterspezifikation_erstellen,
)
from .models import (
    Besonderheiten,
    Betm,
    BetmArt,
    BetmUrteil,
    GewaltdeliktUrteil,
    Hauptdelikt,
    Kanton,
    Rolle,
    SexualdeliktUrteil,
    Tatmittel,
    Urteil,
    ZusaetzlicheSexualdelikte,
)

ALLE_KONFIGURATIONEN = (
    (Urteil, URTEIL_FILTER_CONFIG),
    (BetmUrteil, BETM_FILTER_CONFIG),
    (SexualdeliktUrteil, SEXUALDELIKT_FILTER_CONFIG),
    (GewaltdeliktUrteil, GEWALTDELIKT_FILTER_CONFIG),
)


class FilterspezifikationTest(TestCase):
    """Serverseitige Haelfte der Datenbankfilterung (database/filterspec.py)."""

    @classmethod
    def setUpTestData(cls):
        kanton = Kanton.objects.create(abk="ZH")
        vergewaltigung = Hauptdelikt.objects.create(name="Art. 190, Vergewaltigung")
        schaendung = Hauptdelikt.objects.create(name="Art. 191, Schändung")
        gewalt = Tatmittel.objects.create(name="Gewalt")
        druck = Tatmittel.objects.create(name="psychischer Druck")
        gestaendnis = Besonderheiten.objects.create(name="Geständnisrabatt")

        cls.erstes = SexualdeliktUrteil.objects.create(
            fall_nr="SB240001",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 3, 1),
            kanton=kanton,
            hauptdelikt=vergewaltigung,
            hauptdelikt_tatmittel=gewalt,
            vorbestraft=True,
            freiheitsstrafe_in_monaten=48,
            zusammenfassung="Der Beschuldigte handelte mit erheblicher Gewalt.",
        )
        cls.erstes.besonderheiten.set([gestaendnis])

        SexualdeliktUrteil.objects.create(
            fall_nr="SB240002",
            gericht="Bezirksgericht Winterthur",
            urteilsdatum=date(2025, 6, 1),
            kanton=kanton,
            hauptdelikt=schaendung,
            hauptdelikt_tatmittel=druck,
            vorbestraft=False,
            freiheitsstrafe_in_monaten=24,
        )

    def spezifikation(self):
        return filterspezifikation_erstellen(
            SexualdeliktUrteil, SEXUALDELIKT_FILTER_CONFIG, SexualdeliktUrteil.objects.all()
        )

    def feld(self, name):
        return next(
            feld for feld in self.spezifikation()["felder"] if feld["name"] == name
        )

    def test_feldtypen_werden_aus_dem_modell_abgeleitet(self):
        self.assertEqual(self.feld("hauptdelikt")["typ"], "choice")
        self.assertEqual(self.feld("vorbestraft")["typ"], "bool")
        self.assertEqual(self.feld("besonderheiten")["typ"], "multi")
        self.assertEqual(self.feld("urteilsdatum")["typ"], "date")
        self.assertEqual(self.feld("freiheitsstrafe_in_monaten")["typ"], "number")

    def test_nur_im_bestand_vorkommende_auswahlwerte(self):
        werte = [option["value"] for option in self.feld("hauptdelikt")["optionen"]]
        self.assertEqual(werte, ["Art. 190, Vergewaltigung", "Art. 191, Schändung"])

    def test_felder_ohne_filterwirkung_entfallen(self):
        # kanton kennt im Bestand nur einen Wert und taugt daher nicht als Filter
        namen = [feld["name"] for feld in self.spezifikation()["felder"]]
        self.assertNotIn("kanton", namen)
        self.assertIn("hauptdelikt", namen)

    def test_grenzwerte_von_zahlen_und_daten(self):
        self.assertEqual(self.feld("freiheitsstrafe_in_monaten")["min"], 24)
        self.assertEqual(self.feld("freiheitsstrafe_in_monaten")["max"], 48)
        self.assertEqual(self.feld("urteilsdatum")["min"], "2024-03-01")
        self.assertEqual(self.feld("urteilsdatum")["max"], "2025-06-01")

    def test_datensaetze_sind_normalisiert(self):
        spezifikation = self.spezifikation()
        datensaetze = datensaetze_erstellen(
            SexualdeliktUrteil,
            SEXUALDELIKT_FILTER_CONFIG,
            SexualdeliktUrteil.objects.all(),
            spezifikation,
        )
        datensatz = datensaetze[str(self.erstes.pk)]
        self.assertEqual(datensatz["hauptdelikt"], "Art. 190, Vergewaltigung")
        self.assertEqual(datensatz["besonderheiten"], ["Geständnisrabatt"])
        self.assertIs(datensatz["vorbestraft"], True)
        self.assertEqual(datensatz["urteilsdatum"], "2024-03-01")
        # Sortierfelder muessen ebenfalls mitgeliefert werden
        self.assertEqual(datensatz["fall_nr"], "SB240001")

    def test_dauerfelder_werden_in_die_anzeigeeinheit_umgerechnet(self):
        self.erstes.hautpdelikt_deliktsdauer_einfachbegehung = timedelta(minutes=45)
        self.erstes.hauptdelikt_mehrfachbegehung_deliktsperiode = timedelta(days=200)
        self.erstes.save()
        spezifikation = self.spezifikation()
        datensaetze = datensaetze_erstellen(
            SexualdeliktUrteil,
            SEXUALDELIKT_FILTER_CONFIG,
            SexualdeliktUrteil.objects.all(),
            spezifikation,
        )
        datensatz = datensaetze[str(self.erstes.pk)]
        self.assertEqual(datensatz["hautpdelikt_deliktsdauer_einfachbegehung"], 45)
        self.assertEqual(datensatz["hauptdelikt_mehrfachbegehung_deliktsperiode"], 200)

    def test_volltextblob_enthaelt_die_konfigurierten_felder(self):
        spezifikation = self.spezifikation()
        datensaetze = datensaetze_erstellen(
            SexualdeliktUrteil,
            SEXUALDELIKT_FILTER_CONFIG,
            SexualdeliktUrteil.objects.all(),
            spezifikation,
        )
        blob = datensaetze[str(self.erstes.pk)]["_t"]
        self.assertIn("sb240001", blob)
        self.assertIn("bezirksgericht zürich", blob)
        self.assertIn("erheblicher gewalt", blob)


# Die Ansicht bindet database/filter.js per {% static %} ein. Im Test soll das
# nicht von einem vorgaengigen collectstatic-Lauf abhaengen.
@override_settings(
    STATICFILES_STORAGE="django.contrib.staticfiles.storage.StaticFilesStorage"
)
class SexualdeliktListViewTest(TestCase):
    def test_ansicht_liefert_spezifikation_und_datensaetze(self):
        kanton = Kanton.objects.create(abk="ZH")
        urteil = SexualdeliktUrteil.objects.create(
            fall_nr="SB240003",
            gericht="Bezirksgericht Uster",
            urteilsdatum=date(2024, 9, 9),
            kanton=kanton,
            hauptdelikt=Hauptdelikt.objects.create(name="Art. 189, sexuelle Nötigung"),
            hauptdelikt_tatmittel=Tatmittel.objects.create(name="Gewalt"),
        )
        antwort = self.client.get("/sexualdatabase")
        self.assertEqual(antwort.status_code, 200)
        self.assertIn("filter_spec", antwort.context)
        self.assertIn(str(urteil.pk), antwort.context["filter_records"])
        self.assertContains(antwort, 'id="filter-spec"')
        self.assertContains(antwort, f'data-pk="{urteil.pk}"')


class FilterkonfigurationenTest(TestCase):
    """
    Prüft die vier Modellkonfigurationen gegen das jeweilige Modell. Der
    häufigste Fehler beim Nachführen ist ein Feldname, den es nicht (mehr) gibt
    - der fällt hier auf, nicht erst beim Seitenaufruf.
    """

    def test_alle_konfigurierten_feldnamen_existieren(self):
        for model, config in ALLE_KONFIGURATIONEN:
            gruppierte = [
                feldname
                for _, feldnamen in config["gruppen"]
                for feldname in feldnamen
            ]
            # Abhängige Spannen und abgeleitete Felder sind keine Modellfelder.
            abhaengige = config.get("abhaengige_spannen", {})
            abgeleitete = config.get("abgeleitete_felder", {})
            with self.subTest(model=model.__name__):
                for feldname in gruppierte:
                    if feldname not in abhaengige and feldname not in abgeleitete:
                        model._meta.get_field(feldname)
                for feldname in config.get("labels", {}):
                    model._meta.get_field(feldname)
                for feldname in config.get("einheiten", {}):
                    model._meta.get_field(feldname)
                for sortierfeld in config["sortierfelder"]:
                    model._meta.get_field(sortierfeld["name"])
                for feldname in config["primaer"]:
                    self.assertIn(feldname, gruppierte)
                for feldname, abgeleitet in abgeleitete.items():
                    self.assertIn(feldname, gruppierte)
                    self.assertTrue(callable(abgeleitet["wert"]))
                    werte = {wert for wert, _ in abgeleitet["choices"]}
                    self.assertTrue(werte)
                for feldname, spanne in abhaengige.items():
                    self.assertIn(feldname, gruppierte)
                    quellfeld = model._meta.get_field(spanne["quelle"])
                    self.assertIn(spanne["quelle"], gruppierte)
                    # Wert- und Basisfeld liegen im verknüpften Modell
                    quellfeld.related_model._meta.get_field(spanne["wertfeld"])
                    quellfeld.related_model._meta.get_field(spanne["basisfeld"])
                self.assertEqual(len(gruppierte), len(set(gruppierte)))

    def test_spezifikation_auf_leerem_bestand(self):
        # Ohne Datensätze hat kein Feld Filterwirkung; das darf nicht scheitern.
        for model, config in ALLE_KONFIGURATIONEN:
            with self.subTest(model=model.__name__):
                spezifikation = filterspezifikation_erstellen(
                    model, config, model.objects.none()
                )
                self.assertEqual(spezifikation["felder"], [])
                self.assertEqual(spezifikation["gruppen"], [])

    def test_hauptsanktion_und_vollzug_nicht_in_primaer(self):
        for model, config in ALLE_KONFIGURATIONEN:
            with self.subTest(model=model.__name__):
                primaer = config.get("primaer", [])
                self.assertNotIn("hauptsanktion", primaer)
                self.assertNotIn("vollzug", primaer)

    def test_gewaltdelikt_versuch_in_primaer(self):
        self.assertIn("versuch", GEWALTDELIKT_FILTER_CONFIG.get("primaer", []))

    def test_sexualdelikt_tatmittel_in_primaer(self):
        self.assertIn(
            "hauptdelikt_tatmittel", SEXUALDELIKT_FILTER_CONFIG.get("primaer", [])
        )


class BetmBeziehungspfadTest(TestCase):
    """BetmUrteil.betm wird über die Substanz gefiltert, nicht über den
    (durch die Menge einmaligen) Betm-Datensatz."""

    @classmethod
    def setUpTestData(cls):
        kanton = Kanton.objects.create(abk="ZH")
        rolle = Rolle.objects.create(name="Transport")
        kokain = BetmArt.objects.create(name="Kokain")
        heroin = BetmArt.objects.create(name="Heroin")
        cls.urteil = BetmUrteil.objects.create(
            fall_nr="SB240010",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 5, 5),
            kanton=kanton,
            rolle=rolle,
            freiheitsstrafe_in_monaten=30,
        )
        cls.urteil.betm.set(
            [
                Betm.objects.create(art=kokain, menge_in_g=250, rein=True),
                Betm.objects.create(art=kokain, menge_in_g=90, rein=False),
                Betm.objects.create(art=heroin, menge_in_g=40, rein=True),
            ]
        )

    def test_auswahlwerte_sind_substanzen(self):
        spezifikation = filterspezifikation_erstellen(
            BetmUrteil, BETM_FILTER_CONFIG, BetmUrteil.objects.all()
        )
        betm = next(f for f in spezifikation["felder"] if f["name"] == "betm")
        self.assertEqual(
            [option["value"] for option in betm["optionen"]], ["Heroin", "Kokain"]
        )

    def test_datensatz_fuehrt_substanzen_ohne_dubletten(self):
        spezifikation = filterspezifikation_erstellen(
            BetmUrteil, BETM_FILTER_CONFIG, BetmUrteil.objects.all()
        )
        datensaetze = datensaetze_erstellen(
            BetmUrteil, BETM_FILTER_CONFIG, BetmUrteil.objects.all(), spezifikation
        )
        # zwei Kokain-Positionen, aber nur ein Auswahlwert
        self.assertEqual(
            datensaetze[str(self.urteil.pk)]["betm"], ["Heroin", "Kokain"]
        )


@override_settings(
    STATICFILES_STORAGE="django.contrib.staticfiles.storage.StaticFilesStorage"
)
class FilterbareAnsichtenTest(TestCase):
    """Alle vier Datenbankansichten liefern Spezifikation und Datensätze."""

    @classmethod
    def setUpTestData(cls):
        cls.kanton = Kanton.objects.create(abk="ZH")

    def ansicht_pruefen(self, pfad, objekt):
        antwort = self.client.get(pfad)
        self.assertEqual(antwort.status_code, 200)
        self.assertIn("filter_spec", antwort.context)
        self.assertIn(str(objekt.pk), antwort.context["filter_records"])
        self.assertContains(antwort, 'id="filter-records"')
        self.assertContains(antwort, f'data-pk="{objekt.pk}"')
        self.assertContains(antwort, "data-urteilsliste")
        return antwort

    def test_vermoegensdelikte(self):
        urteil = Urteil.objects.create(
            fall_nr="SB240020",
            kanton=self.kanton,
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 2, 2),
            deliktssumme=15000,
            kurzsachverhalt="Veruntreuung von Stiftungsgeldern über mehrere Jahre.",
        )
        antwort = self.ansicht_pruefen("/database", urteil)
        self.assertContains(
            antwort,
            'data-kurzsachverhalt="Veruntreuung von Stiftungsgeldern über mehrere Jahre."',
        )
        self.assertContains(antwort, 'data-deliktssumme="CHF 15')
        records = antwort.context["filter_records"]
        karte = records[str(urteil.pk)]["_karte"]
        self.assertEqual(karte["delikt"], "Hauptdelikt: Betrug, Deliktssumme: CHF 15'000")
        self.assertEqual(
            karte["sachverhalt"],
            "Veruntreuung von Stiftungsgeldern über mehrere Jahre.",
        )

    def test_betaeubungsmittel(self):
        urteil = BetmUrteil.objects.create(
            fall_nr="SB240021",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 2, 2),
            kanton=self.kanton,
            rolle=Rolle.objects.create(name="Transport"),
            kurzsachverhalt="Transport von 50 Gramm Kokain von Zürich nach Winterthur.",
        )
        urteil.betm.set(
            [Betm.objects.create(art=BetmArt.objects.create(name="Kokain"), menge_in_g=50)]
        )
        antwort = self.ansicht_pruefen("/betmdatabase", urteil)
        # Volltext-Suche in filter_records soll kurzsachverhalt enthalten
        records = antwort.context["filter_records"]
        self.assertIn("winterthur", records[str(urteil.pk)]["_t"])
        # HTML soll data-kurzsachverhalt und SV-Badge enthalten
        self.assertContains(antwort, 'data-kurzsachverhalt="Transport von 50 Gramm Kokain von Zürich nach Winterthur."')
        self.assertContains(antwort, 'title="Kurzsachverhalt vorhanden (Hover für Vorschau)"')
        self.assertContains(antwort, 'data-hauptdelikt="Kokain – Transport"')
        # Detailansicht soll Kurzsachverhalt anzeigen
        detail_antwort = self.client.get(reverse("betmurteil_detail", kwargs={"pk": urteil.pk}))
        self.assertEqual(detail_antwort.status_code, 200)
        self.assertContains(detail_antwort, "Kurzsachverhalt")
        self.assertContains(detail_antwort, "Transport von 50 Gramm Kokain von Zürich nach Winterthur.")

    def test_gewaltdelikte(self):
        urteil = GewaltdeliktUrteil.objects.create(
            fall_nr="SB240022",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 2, 2),
            kanton=self.kanton,
            hauptdelikt="Raub",
            hauptsanktion="0",
            freiheitsstrafe_in_monaten=36,
            vollzug="2",
            kurzsachverhalt="Überfall auf eine Tankstelle mit vorgehaltener Schusswaffe.",
        )
        antwort = self.ansicht_pruefen("/gewaltdatabase", urteil)
        # Volltext-Suche in filter_records soll kurzsachverhalt enthalten
        records = antwort.context["filter_records"]
        self.assertIn("tankstelle", records[str(urteil.pk)]["_t"])
        # HTML soll data-kurzsachverhalt und SV-Badge enthalten
        self.assertContains(antwort, 'data-kurzsachverhalt="Überfall auf eine Tankstelle mit vorgehaltener Schusswaffe."')
        self.assertContains(antwort, 'title="Kurzsachverhalt vorhanden (Hover für Vorschau)"')
        # Sanktion und Vollzug-Badge sowie Vollzug-Sortierung
        self.assertContains(antwort, "Freiheitsstrafe")
        self.assertContains(antwort, "unbedingt")
        self.assertContains(antwort, "sortieren('vollzug')")
        # Detailansicht soll Kurzsachverhalt anzeigen
        detail_antwort = self.client.get(reverse("gewalturteil_detail", kwargs={"pk": urteil.pk}))
        self.assertEqual(detail_antwort.status_code, 200)
        self.assertContains(detail_antwort, "Kurzsachverhalt")
        self.assertContains(detail_antwort, "Überfall auf eine Tankstelle mit vorgehaltener Schusswaffe.")

    def test_gewaltdelikte_fahrlaessige_koerperverletzung(self):
        urteil = GewaltdeliktUrteil.objects.create(
            fall_nr="SB240099",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 3, 1),
            kanton=self.kanton,
            hauptdelikt="fahrlässige Körperverletzung",
            tatmittel="Fahrzeug/Motorfahrzeug",
            vorsatzform="fahrlaessig",
            verletzungsfolge="schwer",
            kurzsachverhalt="Kollision mit Fussgänger beim Abbiegen.",
        )
        urteil.full_clean()
        antwort = self.ansicht_pruefen("/gewaltdatabase", urteil)
        self.assertContains(antwort, "fahrlässige Körperverletzung (Art. 125 StGB)")
        self.assertContains(antwort, "Fahrzeug/Motorfahrzeug")
        detail_antwort = self.client.get(reverse("gewalturteil_detail", kwargs={"pk": urteil.pk}))
        self.assertEqual(detail_antwort.status_code, 200)
        self.assertContains(detail_antwort, "fahrlässige Körperverletzung (Art. 125 StGB)")
        self.assertContains(detail_antwort, "Fahrzeug/Motorfahrzeug")

    def test_sexualdelikte(self):
        urteil = SexualdeliktUrteil.objects.create(
            fall_nr="SB240023",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 2, 2),
            kanton=self.kanton,
            hauptdelikt=Hauptdelikt.objects.create(name="Art. 190, Vergewaltigung"),
            hauptdelikt_tatmittel=Tatmittel.objects.create(name="Gewalt"),
            hauptsanktion="0",
            freiheitsstrafe_in_monaten=36,
            vollzug="2",
            kurzsachverhalt="Test-Kurzsachverhalt für Sexualdelikt unter Anwendung von körperlicher Gewalt.",
        )
        antwort = self.ansicht_pruefen("/sexualdatabase", urteil)
        records = antwort.context["filter_records"]
        self.assertIn("körperlicher", records[str(urteil.pk)]["_t"])
        self.assertContains(antwort, 'data-kurzsachverhalt="Test-Kurzsachverhalt für Sexualdelikt unter Anwendung von körperlicher Gewalt."')
        self.assertContains(antwort, 'title="Kurzsachverhalt vorhanden (Hover für Vorschau)"')
        # Sanktion und Vollzug-Badge sowie Vollzug-Sortierung
        self.assertContains(antwort, "Freiheitsstrafe")
        self.assertContains(antwort, "unbedingt")
        self.assertContains(antwort, "sortieren('vollzug')")
        detail_antwort = self.client.get(reverse("sexualurteil_detail", kwargs={"pk": urteil.pk}))
        self.assertEqual(detail_antwort.status_code, 200)
        self.assertContains(detail_antwort, "Kurzsachverhalt")
        self.assertContains(detail_antwort, "Test-Kurzsachverhalt für Sexualdelikt unter Anwendung von körperlicher Gewalt.")


class MengenspanneTest(TestCase):
    """
    Abhängige Mengenspanne der Betäubungsmittel-Urteile: Summen je Substanz,
    getrennt nach reiner Wirkstoff- und Bruttomenge.
    """

    @classmethod
    def setUpTestData(cls):
        kanton = Kanton.objects.create(abk="ZH")
        rolle = Rolle.objects.create(name="Transport")
        kokain = BetmArt.objects.create(name="Kokain")
        heroin = BetmArt.objects.create(name="Heroin")
        cls.urteil = BetmUrteil.objects.create(
            fall_nr="SB240030",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 6, 6),
            kanton=kanton,
            rolle=rolle,
        )
        cls.urteil.betm.set(
            [
                Betm.objects.create(art=kokain, menge_in_g=250, rein=True),
                Betm.objects.create(art=kokain, menge_in_g=90, rein=True),
                Betm.objects.create(art=kokain, menge_in_g=400, rein=False),
                Betm.objects.create(art=heroin, menge_in_g=40, rein=True),
            ]
        )
        # zweites Urteil, damit betm mehr als einen Auswahlwert hat
        cls.zweites = BetmUrteil.objects.create(
            fall_nr="SB240031",
            gericht="Bezirksgericht Uster",
            urteilsdatum=date(2024, 7, 7),
            kanton=kanton,
            rolle=rolle,
        )
        cls.zweites.betm.set(
            [Betm.objects.create(art=heroin, menge_in_g=1200, rein=False)]
        )

    def spezifikation(self):
        return filterspezifikation_erstellen(
            BetmUrteil, BETM_FILTER_CONFIG, BetmUrteil.objects.all()
        )

    def datensaetze(self):
        spezifikation = self.spezifikation()
        return datensaetze_erstellen(
            BetmUrteil, BETM_FILTER_CONFIG, BetmUrteil.objects.all(), spezifikation
        )

    def test_spezifikationseintrag(self):
        feld = next(
            f for f in self.spezifikation()["felder"] if f["name"] == "betm_menge"
        )
        self.assertEqual(feld["typ"], "abhaengige_spanne")
        self.assertEqual(feld["quelle"], "betm")
        self.assertEqual(feld["basis_labels"], ["rein", "Gemisch"])
        self.assertEqual(feld["einheit"], "g")
        self.assertEqual(feld["einheiten_je_schluessel"]["LSD Trips"], "Stk.")

    def test_summen_je_substanz_und_grundlage(self):
        mengen = self.datensaetze()[str(self.urteil.pk)]["betm_menge"]
        # 250 + 90 rein, 400 gemisch - nie über die Grundlage hinweg addiert
        self.assertEqual(mengen["Kokain"], {"rein": 340, "gemisch": 400})
        self.assertEqual(mengen["Heroin"], {"rein": 40})

    def test_spanne_entfaellt_ohne_bedienbares_quellfeld(self):
        # Ein M2M-Feld mit einem einzigen Wert bleibt bedienbar ("hat Heroin /
        # hat nicht"); erst ohne jede Position verliert betm die Filterwirkung -
        # und mit ihm die daran hängende Mengenspanne, die sonst ins Leere liefe.
        namen = [feld["name"] for feld in self.spezifikation()["felder"]]
        self.assertIn("betm_menge", namen)

        for urteil in BetmUrteil.objects.all():
            urteil.betm.clear()
        namen = [feld["name"] for feld in self.spezifikation()["felder"]]
        self.assertNotIn("betm", namen)
        self.assertNotIn("betm_menge", namen)


class NurHauptdeliktTest(TestCase):
    """
    Abgeleitetes Feld "nur Hauptdelikt": bestimmt allein das Hauptdelikt die
    Strafe? Ein nicht erfasster Deliktsscore ist dabei keine Null.
    """

    @classmethod
    def setUpTestData(cls):
        cls.kanton = Kanton.objects.create(abk="ZH")
        cls.hauptdelikt = Hauptdelikt.objects.create(name="Art. 190, Vergewaltigung")
        cls.tatmittel = Tatmittel.objects.create(name="Gewalt")
        cls.weiteres = ZusaetzlicheSexualdelikte.objects.create(
            name="Art. 189, sexuelle Nötigung"
        )

    def sexualurteil(self, fall_nr, score, zusaetzliche=()):
        urteil = SexualdeliktUrteil.objects.create(
            fall_nr=fall_nr,
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 1, 1),
            kanton=self.kanton,
            hauptdelikt=self.hauptdelikt,
            hauptdelikt_tatmittel=self.tatmittel,
            deliktsscore_uebrige_delikte=score,
        )
        urteil.sexualdelikte_zusaetzliche.set(zusaetzliche)
        return urteil

    def werte(self, model, config, queryset):
        spezifikation = filterspezifikation_erstellen(model, config, queryset)
        datensaetze = datensaetze_erstellen(
            model, config, queryset, spezifikation
        )
        return {
            fall: datensaetze[str(pk)]["nur_hauptdelikt"]
            for pk, fall in queryset.values_list("pk", "fall_nr")
        }

    def test_sexualdelikt_dreiwertig(self):
        self.sexualurteil("A-ja", 0)
        self.sexualurteil("B-score", 3)
        self.sexualurteil("C-weiteres", 0, [self.weiteres])
        self.sexualurteil("D-unerfasst", None)
        # nicht erfasster Score, aber weiteres Sexualdelikt: eindeutig nein
        self.sexualurteil("E-null-weit", None, [self.weiteres])

        werte = self.werte(
            SexualdeliktUrteil,
            SEXUALDELIKT_FILTER_CONFIG,
            SexualdeliktUrteil.objects.prefetch_related("sexualdelikte_zusaetzliche"),
        )
        self.assertEqual(werte["A-ja"], "ja")
        self.assertEqual(werte["B-score"], "nein")
        self.assertEqual(werte["C-weiteres"], "nein")
        self.assertEqual(werte["D-unerfasst"], "nicht erfasst")
        self.assertEqual(werte["E-null-weit"], "nein")

    def test_vermoegensdelikt_zweiwertig(self):
        Urteil.objects.create(
            fall_nr="V-ja",
            kanton=self.kanton,
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 1, 1),
            deliktssumme=1000,
            nebenverurteilungsscore=0,
        )
        Urteil.objects.create(
            fall_nr="V-nein",
            kanton=self.kanton,
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 1, 1),
            deliktssumme=2000,
            nebenverurteilungsscore=2,
        )
        werte = self.werte(Urteil, URTEIL_FILTER_CONFIG, Urteil.objects.all())
        self.assertEqual(werte, {"V-ja": "ja", "V-nein": "nein"})

    def test_nur_vorkommende_auswahlwerte(self):
        # Ohne "nicht erfasst" im Bestand erscheint die Option auch nicht.
        self.sexualurteil("A-ja", 0)
        self.sexualurteil("B-nein", 3)
        spezifikation = filterspezifikation_erstellen(
            SexualdeliktUrteil,
            SEXUALDELIKT_FILTER_CONFIG,
            SexualdeliktUrteil.objects.prefetch_related("sexualdelikte_zusaetzliche"),
        )
        feld = next(
            f for f in spezifikation["felder"] if f["name"] == "nur_hauptdelikt"
        )
        self.assertEqual(
            [option["value"] for option in feld["optionen"]], ["ja", "nein"]
        )
        self.assertTrue(feld["inline"])


@override_settings(
    STATICFILES_STORAGE="django.contrib.staticfiles.storage.StaticFilesStorage"
)
class SanktionSortierungTest(TestCase):
    """
    Die beiden Sortierschluessel der Sanktionsspalten bei Gewalt- und
    Sexualdelikten: nach Sanktionsart getrennt (Spalte "Sanktion") bzw.
    sanktionsartuebergreifend nach dem Strafmass (Spalte "Dauer/Hoehe").
    """

    @classmethod
    def setUpTestData(cls):
        cls.kanton = Kanton.objects.create(abk="ZH")

    def gewalturteil(self, fall_nr, hauptsanktion, monate=0, tagessaetze=0):
        return GewaltdeliktUrteil.objects.create(
            fall_nr=fall_nr,
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 1, 1),
            kanton=self.kanton,
            hauptdelikt="Raub",
            hauptsanktion=hauptsanktion,
            freiheitsstrafe_in_monaten=monate,
            anzahl_tagessaetze=tagessaetze,
        )

    def reihenfolge(self, feldname):
        """Fall-Nrn. in der Reihenfolge, die das Frontend aufsteigend zeigt."""
        queryset = GewaltdeliktUrteil.objects.all()
        spezifikation = filterspezifikation_erstellen(
            GewaltdeliktUrteil, GEWALTDELIKT_FILTER_CONFIG, queryset
        )
        datensaetze = datensaetze_erstellen(
            GewaltdeliktUrteil, GEWALTDELIKT_FILTER_CONFIG, queryset, spezifikation
        )
        werte = [
            (datensaetze[str(pk)][feldname], fall)
            for pk, fall in queryset.values_list("pk", "fall_nr")
        ]
        # None sortiert das Frontend in beiden Richtungen ans Ende
        ohne = [paar for paar in werte if paar[0] is None]
        mit = sorted(paar for paar in werte if paar[0] is not None)
        return [fall for _, fall in mit] + [fall for _, fall in ohne]

    def test_sanktionsart_trennt_die_arten(self):
        self.gewalturteil("FS-2M", "0", monate=2)
        self.gewalturteil("GS-30TS", "1", tagessaetze=30)
        self.gewalturteil("FS-1M", "0", monate=1)
        self.gewalturteil("GS-20TS", "1", tagessaetze=20)
        self.gewalturteil("Busse", "2")
        # Bloecke nach Schwere: Busse, dann Geldstrafen, dann Freiheitsstrafen
        self.assertEqual(
            self.reihenfolge("sanktion_sortierschluessel"),
            ["Busse", "GS-20TS", "GS-30TS", "FS-1M", "FS-2M"],
        )

    def test_strafmass_sortiert_sanktionsartuebergreifend(self):
        self.gewalturteil("FS-2M", "0", monate=2)
        self.gewalturteil("GS-30TS", "1", tagessaetze=30)
        self.gewalturteil("FS-1M", "0", monate=1)
        self.gewalturteil("GS-20TS", "1", tagessaetze=20)
        self.gewalturteil("Busse", "2")
        # 30 Tagessaetze = 1 Monat, die Geldstrafe reiht sich also dazwischen
        # ein; die Busse traegt keine erfasste Hoehe und bleibt am Ende.
        self.assertEqual(
            self.reihenfolge("strafmass_sortierschluessel"),
            ["GS-20TS", "FS-1M", "GS-30TS", "FS-2M", "Busse"],
        )

    def test_dreissig_tagessaetze_gleich_ein_monat(self):
        self.gewalturteil("FS-1M", "0", monate=1)
        self.gewalturteil("GS-30TS", "1", tagessaetze=30)
        queryset = GewaltdeliktUrteil.objects.all()
        spezifikation = filterspezifikation_erstellen(
            GewaltdeliktUrteil, GEWALTDELIKT_FILTER_CONFIG, queryset
        )
        datensaetze = datensaetze_erstellen(
            GewaltdeliktUrteil, GEWALTDELIKT_FILTER_CONFIG, queryset, spezifikation
        )
        werte = {
            fall: datensaetze[str(pk)]["strafmass_sortierschluessel"]
            for pk, fall in queryset.values_list("pk", "fall_nr")
        }
        self.assertEqual(werte["FS-1M"], werte["GS-30TS"])

    def test_spaltenkoepfe_sind_den_schluesseln_zugeordnet(self):
        for pfad in ("/gewaltdatabase", "/sexualdatabase"):
            with self.subTest(pfad=pfad):
                antwort = self.client.get(pfad)
                self.assertContains(
                    antwort, "sortieren('sanktion_sortierschluessel')"
                )
                self.assertContains(
                    antwort, "sortieren('strafmass_sortierschluessel')"
                )
                self.assertNotContains(antwort, "sortieren('hauptsanktion')")


class InlineBearbeitungTest(TestCase):
    """Bearbeiten eines Urteils direkt auf dessen Detailansicht (nur Superuser)."""

    @classmethod
    def setUpTestData(cls):
        cls.kanton = Kanton.objects.create(abk="ZH")
        cls.superuser = get_user_model().objects.create_superuser(
            username="admin", password="geheim", email="admin@example.com"
        )
        cls.redakteur = get_user_model().objects.create_user(
            username="redaktion", password="geheim"
        )

        cls.urteil = Urteil.objects.create(
            fall_nr="SB240501",
            kanton=cls.kanton,
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 2, 2),
            deliktssumme=15000,
        )
        cls.betm_urteil = BetmUrteil.objects.create(
            fall_nr="SB240502",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 2, 2),
            kanton=cls.kanton,
            rolle=Rolle.objects.create(name="Transport"),
        )
        cls.betm_urteil.betm.set(
            [Betm.objects.create(art=BetmArt.objects.create(name="Kokain"), menge_in_g=50)]
        )
        cls.sexual_urteil = SexualdeliktUrteil.objects.create(
            fall_nr="SB240503",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 2, 2),
            kanton=cls.kanton,
            hauptdelikt=Hauptdelikt.objects.create(name="Art. 190, Vergewaltigung"),
            hauptdelikt_tatmittel=Tatmittel.objects.create(name="Gewalt"),
        )
        cls.gewalt_urteil = GewaltdeliktUrteil.objects.create(
            fall_nr="SB240504",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 2, 2),
            kanton=cls.kanton,
            hauptdelikt="Raub",
        )

        cls.detailseiten = (
            ("vmurteil_detail", cls.urteil),
            ("betmurteil_detail", cls.betm_urteil),
            ("sexualurteil_detail", cls.sexual_urteil),
            ("gewalturteil_detail", cls.gewalt_urteil),
        )

    def pfad(self, urlname, objekt):
        return reverse(urlname, kwargs={"pk": objekt.pk})

    def formulardaten(self, form, **aenderungen):
        """Baut aus einem gebundenen Formular einen vollstaendigen POST-Body."""
        daten = {}
        for feld in form:
            wert = feld.value()
            if isinstance(feld.field.widget, forms.CheckboxInput):
                if wert:
                    daten[feld.name] = "on"
                continue
            if wert is None:
                continue
            if isinstance(wert, (list, tuple)):
                daten[feld.name] = [str(einzelwert) for einzelwert in wert]
            elif isinstance(wert, date):
                daten[feld.name] = wert.strftime("%Y-%m-%d")
            else:
                daten[feld.name] = str(wert)
        daten.update(aenderungen)
        return daten

    def test_ohne_anmeldung_kein_formular(self):
        for urlname, objekt in self.detailseiten:
            with self.subTest(ansicht=urlname):
                antwort = self.client.get(self.pfad(urlname, objekt))
                self.assertEqual(antwort.status_code, 200)
                self.assertNotIn("bearbeiten_form", antwort.context)
                self.assertNotContains(antwort, "Eintrag bearbeiten")

    def test_ohne_superuser_kein_speichern(self):
        self.client.force_login(self.redakteur)
        for urlname, objekt in self.detailseiten:
            with self.subTest(ansicht=urlname):
                antwort = self.client.get(self.pfad(urlname, objekt))
                self.assertNotIn("bearbeiten_form", antwort.context)
                self.assertEqual(
                    self.client.post(self.pfad(urlname, objekt), {}).status_code, 403
                )

    def test_anonymer_post_wird_abgewiesen(self):
        antwort = self.client.post(self.pfad("vmurteil_detail", self.urteil), {})
        self.assertEqual(antwort.status_code, 403)
        self.urteil.refresh_from_db()
        self.assertEqual(self.urteil.deliktssumme, 15000)

    def test_superuser_sieht_formular_auf_der_detailansicht(self):
        self.client.force_login(self.superuser)
        for urlname, objekt in self.detailseiten:
            with self.subTest(ansicht=urlname):
                antwort = self.client.get(self.pfad(urlname, objekt))
                self.assertEqual(antwort.status_code, 200)
                self.assertIn("bearbeiten_form", antwort.context)
                self.assertContains(antwort, "Eintrag bearbeiten")
                self.assertContains(antwort, "bearbeitenOffen")
                # Datumsfelder als ISO-Wert, damit <input type="date"> vorbelegt ist
                self.assertContains(antwort, 'value="2024-02-02"')
                self.assertFalse(antwort.context.get("bearbeiten_offen"))

    def test_superuser_speichert_alle_vier_modelle(self):
        self.client.force_login(self.superuser)
        for urlname, objekt in self.detailseiten:
            with self.subTest(ansicht=urlname):
                pfad = self.pfad(urlname, objekt)
                form = self.client.get(pfad).context["bearbeiten_form"]
                daten = self.formulardaten(
                    form,
                    gericht="Bezirksgericht Winterthur",
                    urteilsdatum="2024-03-15",
                    freiheitsstrafe_in_monaten="42",
                )
                antwort = self.client.post(pfad, daten)
                self.assertRedirects(antwort, pfad)

                objekt.refresh_from_db()
                self.assertEqual(objekt.gericht, "Bezirksgericht Winterthur")
                self.assertEqual(objekt.urteilsdatum, date(2024, 3, 15))
                self.assertEqual(objekt.freiheitsstrafe_in_monaten, 42)

    def test_beziehungsfelder_bleiben_erhalten(self):
        self.client.force_login(self.superuser)
        pfad = self.pfad("betmurteil_detail", self.betm_urteil)
        form = self.client.get(pfad).context["bearbeiten_form"]
        self.client.post(pfad, self.formulardaten(form, deliktsertrag="8000"))

        self.betm_urteil.refresh_from_db()
        self.assertEqual(self.betm_urteil.deliktsertrag, 8000)
        self.assertEqual(self.betm_urteil.betm.count(), 1)
        self.assertEqual(self.betm_urteil.kanton, self.kanton)

    def test_fehlerhaftes_formular_bleibt_offen(self):
        self.client.force_login(self.superuser)
        pfad = self.pfad("vmurteil_detail", self.urteil)
        form = self.client.get(pfad).context["bearbeiten_form"]
        antwort = self.client.post(pfad, self.formulardaten(form, deliktssumme="keine Zahl"))

        self.assertEqual(antwort.status_code, 200)
        self.assertTrue(antwort.context["bearbeiten_offen"])
        self.assertIn("deliktssumme", antwort.context["bearbeiten_form"].errors)
        self.urteil.refresh_from_db()
        self.assertEqual(self.urteil.deliktssumme, 15000)

    def test_alle_modellfelder_sind_einer_gruppe_zugeordnet(self):
        """Die Gruppierung darf kein Feld verschlucken."""
        for form_klasse in (
            UrteilBearbeitenForm,
            BetmUrteilBearbeitenForm,
            SexualdeliktUrteilBearbeitenForm,
            GewaltdeliktUrteilBearbeitenForm,
        ):
            with self.subTest(formular=form_klasse.__name__):
                form = form_klasse()
                gruppiert = [
                    feld.name for _, felder in form.gruppen() for feld in felder
                ]
                self.assertCountEqual(gruppiert, list(form.fields))


class PrognoseverlaufTest(SimpleTestCase):
    """Der Farbverlauf, der die Prognose anstelle der Zahlenwerte darstellt."""

    def test_verlauf_blendet_beidseitig_ueber_drei_monate_aus(self):
        """Kern 25.56-28.56, Ausblendung je 3 Monate -> Achse 22.56-31.56."""
        verlauf = verlauf_erstellen(27.06)
        untere = 27.06 - KERNBREITE_IN_MONATEN / 2
        obere = 27.06 + KERNBREITE_IN_MONATEN / 2
        werte = [tick["wert"] for tick in verlauf["ticks"]]
        self.assertGreaterEqual(min(werte), untere - AUSBLENDUNG_IN_MONATEN)
        self.assertLessEqual(max(werte), obere + AUSBLENDUNG_IN_MONATEN)

    def test_stops_und_positionen_ergeben_gueltiges_css(self):
        verlauf = verlauf_erstellen(27.06)
        positionen = [
            float(wert) for wert in re.findall(r"([\d.]+)%", verlauf["gradient"])
        ]
        self.assertEqual(positionen, sorted(positionen))
        self.assertGreaterEqual(min(positionen), 0)
        self.assertLessEqual(max(positionen), 100)
        # Ein Dezimalkomma wuerde den CSS-Wert zerstoeren - siehe LANGUAGE_CODE
        self.assertNotIn(",", verlauf["gradient"].replace(", ", ""))
        for tick in verlauf["ticks"]:
            self.assertIsInstance(tick["position"], str)
            self.assertNotIn(",", tick["position"])

    def test_geldstrafe_beschriftet_die_achse_in_tagessaetzen(self):
        self.assertEqual(
            verlauf_erstellen(6.4, geldstrafe=True)["achstitel"],
            "Geldstrafe in Tagessätzen",
        )
        self.assertEqual(
            verlauf_erstellen(6.4)["achstitel"], "Freiheitsstrafe in Monaten"
        )

    def test_unbrauchbare_prognosewerte_ergeben_keinen_verlauf(self):
        for wert in (None, "", 0, -3):
            with self.subTest(wert=wert):
                self.assertIsNone(verlauf_erstellen(wert))

    def test_betm_kern_ist_vier_monate_breit_und_mittig(self):
        """Betm-Delikte bekommen einen breiteren Kern als die Vermögensdelikte."""
        verlauf = verlauf_erstellen(
            27.06,
            kernbreite_in_monaten=BETM_KERNBREITE_IN_MONATEN,
            ausblendung_in_monaten=BETM_AUSBLENDUNG_IN_MONATEN,
        )
        # Kern 25.06-29.06, Ausblendung je 4 Monate -> Achse 21.06-33.06
        werte = [tick["wert"] for tick in verlauf["ticks"]]
        self.assertGreaterEqual(min(werte), 21)
        self.assertLessEqual(max(werte), 34)
        # Der voll gefaerbte Bereich liegt mittig ueber dem Prognosewert: der
        # Abstand der beiden Vollton-Stops entspricht 4 von 12 Achsenmonaten.
        positionen = [
            float(wert) for wert in re.findall(r"([\d.]+)%", verlauf["gradient"])
        ]
        vollton = [
            position
            for farbe, position in zip(
                re.findall(r"(#\w{6})", verlauf["gradient"]), positionen
            )
            if farbe == RAMPE[0]
        ]
        self.assertAlmostEqual(max(vollton) - min(vollton), 4 / 12 * 100, places=1)

    def test_vermoegensdelikte_haben_einen_mittigen_drei_monats_kern(self):
        """Kern 3 Monate, Ausblendung je 3 -> 3 von 9 Achsenmonaten."""
        verlauf = verlauf_erstellen(27.06)
        positionen = [
            float(wert) for wert in re.findall(r"([\d.]+)%", verlauf["gradient"])
        ]
        vollton = [
            position
            for farbe, position in zip(
                re.findall(r"(#\w{6})", verlauf["gradient"]), positionen
            )
            if farbe == RAMPE[0]
        ]
        self.assertAlmostEqual(
            max(vollton) - min(vollton),
            KERNBREITE_IN_MONATEN / (KERNBREITE_IN_MONATEN + 2 * AUSBLENDUNG_IN_MONATEN) * 100,
            places=1,
        )
        # Der Kern liegt mittig: gleich viel Ausblendung links wie rechts.
        self.assertAlmostEqual(min(vollton), 100 - max(vollton), places=1)


class StrafmassFormatierungTest(SimpleTestCase):
    """Prueft die Formatierungsfilter fuer Freiheitsstrafen."""

    def test_freiheitsstrafe_detail_anzeige_unter_oder_gleich_12_monate(self):
        self.assertEqual(freiheitsstrafe_detail_anzeige(None), "")
        self.assertEqual(freiheitsstrafe_detail_anzeige(1), "1 Monat")
        self.assertEqual(freiheitsstrafe_detail_anzeige(6), "6 Monate")
        self.assertEqual(freiheitsstrafe_detail_anzeige(12), "12 Monate")

    def test_freiheitsstrafe_detail_anzeige_ueber_12_monate_mit_klammer(self):
        self.assertEqual(
            freiheitsstrafe_detail_anzeige(13), "13 Monate (1 Jahr 1 Monat)"
        )
        self.assertEqual(
            freiheitsstrafe_detail_anzeige(18), "18 Monate (1 Jahr 6 Monate)"
        )
        self.assertEqual(freiheitsstrafe_detail_anzeige(24), "24 Monate (2 Jahre)")
        self.assertEqual(
            freiheitsstrafe_detail_anzeige(25), "25 Monate (2 Jahre 1 Monat)"
        )
        self.assertEqual(freiheitsstrafe_detail_anzeige(36), "36 Monate (3 Jahre)")
        self.assertEqual(
            freiheitsstrafe_detail_anzeige(42), "42 Monate (3 Jahre 6 Monate)"
        )

    def test_freiheitsstrafe_detail_anzeige_lebenslaenglich(self):
        self.assertEqual(freiheitsstrafe_detail_anzeige(999), "lebenslänglich")

    def test_freiheitsstrafe_anzeige(self):
        self.assertEqual(freiheitsstrafe_anzeige(18), "18 Monate")
        self.assertEqual(freiheitsstrafe_anzeige(18, "Monaten"), "18 Monaten")
        self.assertEqual(freiheitsstrafe_anzeige(999), "lebenslänglich")
        self.assertEqual(freiheitsstrafe_anzeige(1), "1 Monat")


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class PraejudizenFindenSexualTest(TestCase):
    def setUp(self):
        self.kanton = Kanton.objects.create(abk="ZH")
        self.alt = Hauptdelikt.objects.create(name="a190, Vergewaltigung, altrechtlich")
        self.neu = Hauptdelikt.objects.create(name="190, Vergewaltigung")
        self.gewalt = Tatmittel.objects.create(name="Gewalt")
        Tatmittel.objects.create(name="psychischer Druck")
        self.urteil = SexualdeliktUrteil.objects.create(
            fall_nr="DG240001",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2024, 3, 1),
            kanton=self.kanton,
            hauptdelikt=self.alt,
            hauptdelikt_tatmittel=self.gewalt,
            freiheitsstrafe_in_monaten=36,
            vollzug="1",
        )
        self.urteil.sexualdelikte_zusaetzliche.set(
            [ZusaetzlicheSexualdelikte.objects.create(name="a189, sexuelle Nötigung, altrechtlich, mehrfach")]
        )
        self.urteil.besonderheiten.set([Besonderheiten.objects.create(name="Versuch")])

    def test_artikel_aus_name(self):
        from .praejudizfinder import artikel_aus_name

        self.assertEqual(artikel_aus_name("a190, Vergewaltigung, altrechtlich"), "190")
        self.assertEqual(artikel_aus_name("187, Sexuelle Handlungen mit Kindern"), "187")
        self.assertEqual(artikel_aus_name(""), "")

    def test_schritte(self):
        from .praejudizfinder import sexual_schritte_erstellen

        schritte = sexual_schritte_erstellen()
        hauptdelikte = {d["value"]: d for d in schritte["hauptdelikte"]}
        self.assertEqual(hauptdelikte[self.alt.name]["anzahl"], 1)
        self.assertEqual(hauptdelikte[self.neu.name]["anzahl"], 0)
        self.assertTrue(hauptdelikte[self.alt.name]["altrechtlich"])
        self.assertIn("weiblichen Geschlechts", hauptdelikte[self.alt.name]["text"])
        # Nur im Bestand vorkommende Tatmittel und Besonderheiten werden angeboten
        self.assertEqual([t["value"] for t in schritte["tatmittel"]], ["Gewalt"])
        self.assertEqual([b["value"] for b in schritte["besonderheiten"]], ["Versuch"])
        self.assertEqual(schritte["weitere_sexualdelikte"][0]["value"], "189")
        self.assertNotIn("nicht bekannt", [o["value"] for o in schritte["opferalter"]])

    def test_ansicht(self):
        antwort = self.client.get(reverse("praejudizen_finden_sexual"))
        self.assertEqual(antwort.status_code, 200)
        self.assertContains(antwort, 'id="pf-schritte"')
        self.assertContains(antwort, 'id="pf-urteile"')
        urteile = antwort.context["urteile"]
        self.assertEqual(urteile[0]["fall_nr"], "DG240001")
        self.assertEqual(urteile[0]["hauptdelikt_artikel"], "190")
        self.assertEqual(urteile[0]["weitere_artikel"], ["189"])
        self.assertEqual(urteile[0]["besonderheiten"], ["Versuch"])
        self.assertContains(antwort, reverse("praejudizen_finden_sexual"))  # Menüpunkt


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class SexualEvaluationTest(TestCase):
    """Ridge-Auswertung der Sexualdelikte (database/ridge_auswertung.py)."""

    def setUp(self):
        kanton = Kanton.objects.create(abk="ZH")
        nötigung = Hauptdelikt.objects.create(name="a189, sexuelle Nötigung, altrechtlich")
        vergewaltigung = Hauptdelikt.objects.create(name="a190, Vergewaltigung, altrechtlich")
        gewalt = Tatmittel.objects.create(name="Gewalt")
        druck = Tatmittel.objects.create(name="psychischer Druck")
        # Synthetischer Bestand mit bekanntem Muster: Vergewaltigung doppelt so
        # hohe Strafe wie sexuelle Nötigung, mehrfache Begehung +50 %.
        for i in range(40):
            hd = vergewaltigung if i % 2 else nötigung
            mehrfach = i % 4 in (0, 1)
            monate = 12 * (2 if hd == vergewaltigung else 1) * (1.5 if mehrfach else 1)
            SexualdeliktUrteil.objects.create(
                fall_nr=f"T{i:03d}",
                kanton=kanton,
                hauptdelikt=hd,
                hauptdelikt_tatmittel=gewalt if i % 3 else druck,
                hauptdelikt_mehrfachbegehung=mehrfach,
                hauptsanktion="0",
                freiheitsstrafe_in_monaten=round(monate),
                deliktsscore_uebrige_delikte=0,
            )
        # Geldstrafe wird umgerechnet, lebenslänglich ausgeschlossen
        SexualdeliktUrteil.objects.create(
            fall_nr="GS1", kanton=kanton, hauptdelikt=nötigung, hauptdelikt_tatmittel=gewalt,
            hauptsanktion="1", anzahl_tagessaetze=180, deliktsscore_uebrige_delikte=0,
        )
        SexualdeliktUrteil.objects.create(
            fall_nr="LL1", kanton=kanton, hauptdelikt=vergewaltigung, hauptdelikt_tatmittel=gewalt,
            hauptsanktion="0", freiheitsstrafe_in_monaten=999, deliktsscore_uebrige_delikte=0,
        )

    def test_strafe_in_monaten(self):
        from .ridge_auswertung import strafe_in_monaten

        self.assertEqual(strafe_in_monaten(SexualdeliktUrteil.objects.get(fall_nr="GS1")), 6)
        self.assertIsNone(strafe_in_monaten(SexualdeliktUrteil.objects.get(fall_nr="LL1")))

    def test_auswertung_erkennt_bekanntes_muster(self):
        from .ridge_auswertung import SEXUAL_KONFIG, auswertung_erstellen

        a = auswertung_erstellen(SEXUAL_KONFIG)
        self.assertEqual(a["n"], 41)
        self.assertEqual(a["n_ausgeschlossen"], 1)
        self.assertGreater(a["r2_mittel"], 0.8)
        gruppen = {g["key"]: g for g in a["gruppen"]}
        hd = {e["label"]: e for e in gruppen["hauptdelikt"]["eintraege"]}
        # Ridge dämpft, die Richtung und Grössenordnung müssen aber stimmen
        self.assertGreater(hd["Art. 190 Vergewaltigung"]["relativ"], 60)
        self.assertEqual(hd["Art. 189 Sexuelle Nötigung"]["relativ"], 0)
        mehrfach = gruppen["mehrfach"]["eintraege"][0]
        self.assertGreater(mehrfach["prozent"], 25)
        self.assertIsNone(mehrfach["relativ"])
        vergleich = {v["titel"]: v for v in a["vergleich"]}
        self.assertGreater(vergleich["Hauptdelikt"]["effekt"], vergleich["Tatmittel"]["effekt"])
        self.assertEqual(len(a["streudiagramm"]["punkte"]), 41)
        self.assertNotIn(",", a["streudiagramm"]["punkte"][0]["cx"])

    def test_effekt_bei_abweichung(self):
        import numpy as np

        from .ridge_auswertung import effekt_bei_abweichung

        X = np.array([[1.0], [0.0], [1.0], [0.0]])
        effekt, anteil = effekt_bei_abweichung(X, np.array([0.5]), [0])
        self.assertAlmostEqual(effekt, 0.5)
        self.assertAlmostEqual(anteil, 0.5)

    def test_ansicht(self):
        antwort = self.client.get(reverse("ridge_auswertung", args=["sexual"]))
        self.assertEqual(antwort.status_code, 200)
        self.assertContains(antwort, "Ridge-Regression")
        self.assertContains(antwort, 'class="streudiagramm-punkt')


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class PraejudizenFindenGewaltTest(TestCase):
    def setUp(self):
        kanton = Kanton.objects.create(abk="ZH")
        self.urteil = GewaltdeliktUrteil.objects.create(
            fall_nr="DG250001",
            gericht="Bezirksgericht Zürich",
            urteilsdatum=date(2025, 3, 1),
            kanton=kanton,
            hauptdelikt="vorsätzliche Tötung",
            versuch=True,
            vorsatzform="eventualvorsatz",
            tatmittel="Messer/Stichwaffe",
            verletzungsfolge="lebensgefährlich",
            freiheitsstrafe_in_monaten=60,
        )
        self.urteil.besonderheiten.set(
            [Besonderheiten.objects.create(name="Versuch"), Besonderheiten.objects.create(name="Geständnisrabatt")]
        )
        GewaltdeliktUrteil.objects.create(
            fall_nr="DG250002", kanton=kanton, hauptdelikt="Raub", deliktssumme=500,
        )

    def test_schritte(self):
        from .praejudizfinder import gewalt_schritte_erstellen

        schritte = gewalt_schritte_erstellen()
        # Nur im Bestand vorkommende Hauptdelikte, mit Gruppe und Erläuterung
        hauptdelikte = {d["value"]: d for d in schritte["hauptdelikte"]}
        self.assertEqual(set(hauptdelikte), {"vorsätzliche Tötung", "Raub"})
        self.assertEqual(hauptdelikte["vorsätzliche Tötung"]["gruppe"], "toetung")
        self.assertIn("nicht unter 5 Jahren", hauptdelikte["vorsätzliche Tötung"]["strafrahmen"])
        self.assertEqual([g["key"] for g in schritte["hauptdelikt_gruppen"]], ["toetung", "raub"])
        # Versuch ist ein eigenes Feld und wird nicht als Besonderheit gefragt
        self.assertEqual([b["value"] for b in schritte["besonderheiten"]], ["Geständnisrabatt"])
        self.assertEqual([v["value"] for v in schritte["verletzungsfolgen"]][0], "keine")

    def test_ansicht(self):
        antwort = self.client.get(reverse("praejudizen_finden_gewalt"))
        self.assertEqual(antwort.status_code, 200)
        self.assertContains(antwort, "praejudizfinder_basis.js")
        self.assertContains(antwort, "praejudizfinder_gewalt.js")
        urteile = {u["fall_nr"]: u for u in antwort.context["urteile"]}
        self.assertTrue(urteile["DG250001"]["versuch"])
        self.assertEqual(urteile["DG250001"]["verletzungsfolge_label"], "lebensgefährliche Verletzung")
        self.assertEqual(urteile["DG250002"]["deliktssumme"], 500)
        self.assertEqual(urteile["DG250001"]["url"], reverse("gewalturteil_detail", args=[self.urteil.pk]))

    def test_zusammenfassung_wird_nachgeladen(self):
        self.urteil.zusammenfassung = "Zusammenfassung der Strafzumessung"
        self.urteil.save()
        url = reverse("praejudiz_zusammenfassung", args=["gewalt", self.urteil.pk])
        antwort = self.client.get(url)
        self.assertEqual(antwort.status_code, 200)
        self.assertEqual(antwort.json(), {"zusammenfassung": "Zusammenfassung der Strafzumessung"})
        # Die Datensätze der Seite führen die URL, nicht den Text selbst
        seite = self.client.get(reverse("praejudizen_finden_gewalt"))
        datensatz = next(u for u in seite.context["urteile"] if u["pk"] == self.urteil.pk)
        self.assertEqual(datensatz["zusammenfassung_url"], url)
        self.assertNotIn("zusammenfassung", datensatz)
        # Unbekannte Deliktsart oder unbekanntes Urteil
        self.assertEqual(self.client.get(f"/praejudizen_finden/vermoegen/{self.urteil.pk}/zusammenfassung").status_code, 404)
        self.assertEqual(self.client.get(reverse("praejudiz_zusammenfassung", args=["sexual", 999999])).status_code, 404)

    def test_sexualseite_nutzt_basis(self):
        antwort = self.client.get(reverse("praejudizen_finden_sexual"))
        self.assertEqual(antwort.status_code, 200)
        self.assertContains(antwort, "praejudizfinder_basis.js")
        self.assertContains(antwort, reverse("praejudizen_finden_gewalt"))  # Menüpunkt


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class PraejudizenFindenKonkursTest(TestCase):
    def setUp(self):
        from .models import Konkursdelikt, KonkursdeliktAsperation, KonkursdeliktUrteil

        kanton = Kanton.objects.create(abk="ZH")
        misswirtschaft = Konkursdelikt.objects.get(name="165, Misswirtschaft")
        buchfuehrung = Konkursdelikt.objects.get(name="166, Unterlassung der Buchführung")
        self.urteil = KonkursdeliktUrteil.objects.create(
            fall_nr="SB250001", kanton=kanton, hauptdelikt=misswirtschaft,
            hauptdelikt_deliktssumme=200000, buchfuehrung_fehlt_vollstaendig=True,
        )
        KonkursdeliktAsperation.objects.create(urteil=self.urteil, delikt=buchfuehrung)
        KonkursdeliktUrteil.objects.create(
            fall_nr="SB250002", kanton=kanton, einsatzdelikt_uebriges="gewerbsmässiger Betrug (Art. 146 Abs. 1 und 2 StGB)",
        )

    def test_schritte(self):
        from .praejudizfinder import konkurs_schritte_erstellen

        schritte = konkurs_schritte_erstellen()
        self.assertEqual([d["value"] for d in schritte["hauptdelikte"]], ["165, Misswirtschaft"])
        self.assertIn("5 Jahren", schritte["hauptdelikte"][0]["strafrahmen"])
        # Katalog: ein Eintrag je Artikel, Schuldner und Dritter zusammengefasst
        weitere = [w["value"] for w in schritte["weitere_konkursdelikte"]]
        self.assertEqual(weitere, ["163", "164", "165", "166", "167", "169"])
        self.assertEqual(schritte["uebriges_artikel"][0]["value"], "146")
        self.assertEqual(schritte["einsatz_uebriges_anzahl"], 1)

    def test_ansicht_und_zusammenfassung(self):
        antwort = self.client.get(reverse("praejudizen_finden_konkurs"))
        self.assertEqual(antwort.status_code, 200)
        self.assertContains(antwort, "praejudizfinder_konkurs.js")
        self.assertContains(antwort, "Link zum Teilen kopieren")
        urteile = {u["fall_nr"]: u for u in antwort.context["urteile"]}
        self.assertEqual(urteile["SB250001"]["weitere_artikel"], ["166"])
        self.assertEqual(urteile["SB250001"]["einsatz_artikel"], "165")
        self.assertEqual(urteile["SB250002"]["einsatz"], "uebriges")
        self.assertEqual(urteile["SB250002"]["einsatz_artikel"], "146")
        self.assertEqual(urteile["SB250001"]["url"], reverse("konkursurteil_detail", args=[self.urteil.pk]))
        zf = self.client.get(reverse("praejudiz_zusammenfassung", args=["konkurs", self.urteil.pk]))
        self.assertEqual(zf.status_code, 200)
        self.assertContains(self.client.get(reverse("homepage")), reverse("praejudizen_finden_konkurs"))


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class GewaltRidgeAuswertungTest(TestCase):
    """Ridge-Auswertung der Gewaltdelikte (GEWALT_KONFIG in database/ridge_auswertung.py)."""

    def setUp(self):
        kanton = Kanton.objects.create(abk="ZH")
        # Synthetischer Bestand: Raub doppelt so hohe Strafe wie einfache
        # Körperverletzung, mehrfache Begehung +50 %; ein Teil als Geldstrafe.
        for i in range(40):
            raub = i % 2 == 1
            mehrfach = i % 4 in (0, 1)
            monate = 6 * (2 if raub else 1) * (1.5 if mehrfach else 1)
            GewaltdeliktUrteil.objects.create(
                fall_nr=f"G{i:03d}",
                kanton=kanton,
                hauptdelikt="Raub" if raub else "einfache Körperverletzung",
                mehrfach=mehrfach,
                tatmittel="körperliche Gewalt" if i % 3 else "Messer/Stichwaffe",
                verletzungsfolge="leicht",
                deliktssumme=1000 if raub else None,
                hauptsanktion="0" if i % 5 else "1",
                freiheitsstrafe_in_monaten=round(monate),
                anzahl_tagessaetze=round(monate * 30),
            )

    def test_auswertung_erkennt_bekanntes_muster(self):
        from .ridge_auswertung import GEWALT_KONFIG, auswertung_erstellen

        a = auswertung_erstellen(GEWALT_KONFIG)
        self.assertEqual(a["n"], 40)
        self.assertGreater(a["r2_mittel"], 0.8)
        gruppen = {g["key"]: g for g in a["gruppen"]}
        hd = {e["label"]: e for e in gruppen["hauptdelikt"]["eintraege"]}
        self.assertGreater(hd["Raub (Art. 140 StGB)"]["relativ"], 50)
        self.assertGreater(gruppen["mehrfach"]["eintraege"][0]["prozent"], 25)
        titel = {v["titel"] for v in a["vergleich"]}
        self.assertIn("Versuch", titel)
        self.assertIn("Beute (nur Raub)", titel)
        self.assertEqual(a["kreuztabelle"]["titel"], "Überlappung von Hauptdelikt und Verletzungsfolge")

    def test_ansicht(self):
        antwort = self.client.get(reverse("ridge_auswertung", args=["gewalt"]))
        self.assertEqual(antwort.status_code, 200)
        self.assertContains(antwort, "Gewaltdelikte: Ridge-Regression")
        # Seit 0561515 nennt die Seite die JS-Konstante nicht mehr, sondern
        # verweist auf die allgemeinverständliche Methodenerklärung
        self.assertContains(antwort, 'href="#methode"')
        self.assertContains(antwort, reverse("praejudizen_finden_gewalt"))
        self.assertEqual(self.client.get("/ridge_auswertung/vermoegen").status_code, 404)
