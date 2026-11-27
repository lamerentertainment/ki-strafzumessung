/*
 * Geführte Präjudiziensuche für Konkursdelikte ("Präjudizen finden").
 *
 * Deliktspezifischer Teil; Navigation, Bewertung, Ergebnisliste und die
 * gemeinsamen Kriterien (übrige Delikte, Vorstrafen, Besonderheiten) stehen
 * in praejudizfinder_basis.js. Schritte und Erläuterungen kommen aus
 * database/praejudizfinder.py (json_script "pf-schritte"), die Urteile aus
 * "pf-urteile".
 */

// Gewichte der Kriterien, vorerst nach Ermessen. Das Einsatzdelikt legt den
// Strafrahmen fest, die zusätzlich asperierten Konkursdelikte prägen den
// Zuschlag; beide wiegen darum am schwersten. Übrige Delikte, Vorstrafen und
// Besonderheiten: PF_BASIS_GEWICHTE.
const PF_KONKURS_GEWICHTE = {
  hauptdelikt: 30,
  weitere: 12,
  deliktssumme: 8,
  taeterstellung: 7,
  mehrfach: 6,
  vorsatzform: 6,
  deliktsdauer: 5,
  konstrukt: 5,
  anzahl_gesellschaften: 4,
  buchfuehrung: 4,
  beweggrund: 4,
  untergeordnet: 4,
  notlage: 3,
  vollstreckungsart: 2,
};

const PF_KONKURS_UEBRIGES = "uebriges";

// Gruppen (Artikel) mit teilweiser Übereinstimmung der Einsatzdelikte
const PF_KONKURS_ARTIKEL_NAEHE = {
  "163|164": 0.5, // Vermögensentzug zulasten der Gläubiger
  "165|166": 0.3, // Zustand des Unternehmens: Misswirtschaft, Buchführung
  "163|167": 0.3,
  "164|167": 0.3,
};

document.addEventListener("alpine:init", () => {
  Alpine.data("praejudizfinder", praejudizfinderKomponente(() => ({
    schritte: [
      { key: "hauptdelikt", titel: "Einsatzdelikt", kriterien: ["hauptdelikt"] },
      { key: "tat", titel: "Tatbegehung", kriterien: ["mehrfach", "deliktssumme", "deliktsdauer", "anzahl_gesellschaften"] },
      { key: "weitere", titel: "Weitere Konkursdelikte", kriterien: ["weitere", "buchfuehrung"] },
      {
        key: "umstaende", titel: "Täter & Umstände",
        kriterien: ["taeterstellung", "vollstreckungsart", "vorsatzform", "beweggrund", "konstrukt", "untergeordnet", "notlage"],
      },
      { key: "uebrige", titel: "Übrige Delikte", kriterien: ["uebrige"] },
      { key: "taeter", titel: "Vorstrafen & Verfahren", kriterien: ["vorstrafen", "besonderheit"] },
      { key: "ergebnis", titel: "Ähnliche Urteile" },
    ],
    // Gewicht und Punktevergabe je Kriterium, wie in kriterien() umgesetzt
    regeln: (() => {
      const G = PF_KONKURS_GEWICHTE;
      const jaNein = (label, gewicht) => ({
        label, gewicht, vergabe: ["übereinstimmend ja bzw. nein: volle Punkte, sonst 0"],
      });
      const unbekannt = "im Urteil nicht erfasst: 30 %";
      return {
        hauptdelikt: {
          label: "Einsatzdelikt",
          gewicht: G.hauptdelikt,
          vergabe: [
            "gleiches Einsatzdelikt: volle Punkte",
            "gleicher Artikel, andere Ziffer (z.B. Schuldner ↔ Dritter): 70 %",
            `Art. 163 ↔ 164: ${PF_KONKURS_ARTIKEL_NAEHE["163|164"] * 100} %; Art. 165 ↔ 166 sowie Art. 167 ↔ 163/164: ${PF_KONKURS_ARTIKEL_NAEHE["165|166"] * 100} %`,
            "anderes Delikt als Einsatzdelikt, beide Seiten: gleicher Artikel volle Punkte, sonst 50 %",
            "Konkursdelikt ↔ anderes Einsatzdelikt oder anderer Konkursartikel: 0",
          ],
        },
        mehrfach: {
          label: "Einfache/mehrfache Begehung",
          gewicht: G.mehrfach,
          vergabe: ["übereinstimmend einmalig bzw. mehrfach: volle Punkte, sonst 0", "nur bei Konkursdelikt als Einsatzdelikt"],
        },
        deliktssumme: {
          label: "Deliktssumme",
          gewicht: G.deliktssumme,
          vergabe: [
            "Vergleich nach Grössenordnung: je Zehnerpotenz Unterschied die Hälfte Abzug (CHF 100'000 ↔ 1 Mio.: 50 %)",
            "Summe im Urteil nicht beziffert: 30 %",
            "nur bei Konkursdelikt als Einsatzdelikt (nicht bei Art. 166)",
          ],
        },
        deliktsdauer: {
          label: "Deliktsdauer",
          gewicht: G.deliktsdauer,
          vergabe: [
            "Vergleich nach Verhältnis: halbe bzw. doppelte Dauer 50 %, je weitere Verdopplung weniger",
            "Dauer im Urteil nicht erfasst: 30 %",
            "nur bei Konkursdelikt als Einsatzdelikt",
          ],
        },
        anzahl_gesellschaften: {
          label: "Anzahl Gesellschaften",
          gewicht: G.anzahl_gesellschaften,
          vergabe: ["gleiche Anzahl: volle Punkte", "je Gesellschaft Unterschied ein Drittel Abzug", unbekannt],
        },
        weitere: {
          label: "Weitere Konkursdelikte",
          gewicht: G.weitere,
          vergabe: [
            "Übereinstimmung der Artikel, die neben dem Einsatzdelikt asperiert wurden: Anteil der gemeinsamen an allen genannten Artikeln",
            "beide ohne weitere Konkursdelikte: volle Punkte",
          ],
        },
        buchfuehrung: {
          label: "Buchführung fehlt ganz",
          gewicht: G.buchfuehrung,
          vergabe: ["übereinstimmend ganz fehlend bzw. nur mangelhaft: volle Punkte, sonst 0", unbekannt],
        },
        taeterstellung: {
          label: "Stellung des Täters",
          gewicht: G.taeterstellung,
          vergabe: [
            "gleiche Stellung: volle Punkte",
            "Organ ↔ faktisches Organ: 70 %",
            "im Urteil unbekannt: 30 %",
          ],
        },
        vollstreckungsart: {
          label: "Konkurs oder Verlustschein",
          gewicht: G.vollstreckungsart,
          vergabe: ["gleiche Art: volle Punkte, sonst 0", unbekannt],
        },
        vorsatzform: {
          label: "Vorsatzform",
          gewicht: G.vorsatzform,
          vergabe: ["gleiche Vorsatzform: volle Punkte", "Eventualvorsatz ↔ direkter Vorsatz: 50 %", "im Urteil nicht bekannt: 30 %"],
        },
        beweggrund: {
          label: "Beweggrund",
          gewicht: G.beweggrund,
          vergabe: ["gleicher Beweggrund: volle Punkte, sonst 0", "im Urteil nicht erfasst: 30 %"],
        },
        konstrukt: jaNein("Konstrukt/Machenschaften", G.konstrukt),
        untergeordnet: jaNein("Untergeordnete Rolle", G.untergeordnet),
        notlage: jaNein("Notlage oder Sucht", G.notlage),
      };
    })(),
    passendLabel: "Urteile mit diesem Einsatzdelikt",

    leereAntworten() {
      return {
        ...PF_BASIS_ANTWORTEN(),
        hauptdelikt: null, // Katalogname eines Konkursdelikts oder PF_KONKURS_UEBRIGES
        uebrigesArtikel: null,
        mehrfach: null,
        deliktssumme: null,
        deliktsdauer: null,
        anzahlGesellschaften: null,
        weitereFrage: null, // "ja" | "nein" | null
        weitere: [],
        buchfuehrung: null, // "fehlt" | "mangelhaft" | null
        vollstreckungsart: null,
        taeterstellung: null,
        vorsatzform: null,
        beweggrund: null,
        konstrukt: null,
        untergeordnet: null,
        notlage: null,
      };
    },
    artikelVon(name) {
      const treffer = /^(\d+)/.exec(name || "");
      return treffer ? treffer[1] : "";
    },
    get istKonkursEinsatz() {
      return Boolean(this.a.hauptdelikt) && this.a.hauptdelikt !== PF_KONKURS_UEBRIGES;
    },
    get istUebriges() {
      return this.a.hauptdelikt === PF_KONKURS_UEBRIGES;
    },
    // Art. 166 spielt als Einsatz- oder weiteres Delikt mit
    get betrifftBuchfuehrung() {
      return this.artikelVon(this.a.hauptdelikt) === "166" || this.weitereAuswahl.includes("166");
    },
    get weitereAuswahl() {
      return this.a.weitereFrage === "ja" ? this.a.weitere : [];
    },
    weitereUmschalten(artikel) {
      const liste = this.a.weitere.includes(artikel)
        ? this.a.weitere.filter((x) => x !== artikel)
        : [...this.a.weitere, artikel];
      this.a.weitere = liste;
    },
    hauptdeliktWaehlen(wert) {
      this.waehlen("hauptdelikt", wert);
      if (this.a.hauptdelikt !== PF_KONKURS_UEBRIGES) this.a.uebrigesArtikel = null;
    },
    kriteriumAktiv(kriterium) {
      if (["mehrfach", "deliktsdauer"].includes(kriterium)) return this.istKonkursEinsatz;
      if (kriterium === "deliktssumme") return this.istKonkursEinsatz && this.artikelVon(this.a.hauptdelikt) !== "166";
      if (kriterium === "buchfuehrung") return this.betrifftBuchfuehrung;
      return true;
    },
    get passendesHauptdelikt() {
      if (!this.a.hauptdelikt) return this.urteile.length;
      return this.urteile.filter((u) => u.einsatz === this.a.hauptdelikt).length;
    },

    kriterien(u) {
      const a = this.a;
      const G = PF_KONKURS_GEWICHTE;
      const k = this.kriterienListe();
      const unbekannt = (grund = "im Urteil nicht erfasst (pauschal 30 %)") => ({ wert: 0.3, grund });
      const konkursUrteil = u.einsatz !== PF_KONKURS_UEBRIGES;

      if (a.hauptdelikt) {
        let wert = 0;
        let grund = "anderes Einsatzdelikt";
        if (u.einsatz === a.hauptdelikt) {
          wert = 1;
          grund = "identisch";
        } else if (this.istUebriges && !konkursUrteil) {
          if (a.uebrigesArtikel && a.uebrigesArtikel === u.einsatz_artikel) { wert = 1; grund = "gleiches Einsatzdelikt"; }
          else { wert = 0.5; grund = a.uebrigesArtikel ? "anderes Einsatzdelikt ausserhalb der Konkursdelikte" : "Einsatzdelikt ausserhalb der Konkursdelikte"; }
        } else if (this.istKonkursEinsatz && konkursUrteil) {
          const x = this.artikelVon(a.hauptdelikt);
          const y = u.einsatz_artikel;
          if (x === y) { wert = 0.7; grund = "gleicher Artikel, andere Ziffer (Schuldner ↔ Dritter)"; }
          else {
            const naehe = PF_KONKURS_ARTIKEL_NAEHE[`${x}|${y}`] || PF_KONKURS_ARTIKEL_NAEHE[`${y}|${x}`];
            if (naehe) { wert = naehe; grund = "verwandtes Konkursdelikt"; }
          }
        } else {
          grund = "Konkursdelikt ↔ Einsatzdelikt ausserhalb der Konkursdelikte";
        }
        const fall = this.istUebriges
          ? (this.a.uebrigesArtikel ? this.label("uebriges_artikel", this.a.uebrigesArtikel) : "anderes Einsatzdelikt")
          : this.label("hauptdelikte", a.hauptdelikt);
        k.add("hauptdelikt", G.hauptdelikt, wert, "Einsatzdelikt", fall, u.einsatz_label, grund);
      }

      if (a.mehrfach && konkursUrteil) {
        const { wert, grund } = this.jaNeinVergleich(a.mehrfach, u.mehrfach);
        k.add("mehrfach", G.mehrfach, wert, "Einfache/mehrfache Begehung",
          a.mehrfach === "ja" ? "mehrfach" : "einmalig", u.mehrfach ? "mehrfach" : "einmalig", grund);
      }
      const summe = parseInt(a.deliktssumme, 10);
      if (this.kriteriumAktiv("deliktssumme") && summe > 0 && konkursUrteil) {
        let wert = 0.3;
        let grund = "Deliktssumme im Urteil nicht beziffert (pauschal 30 %)";
        if (u.deliktssumme > 0) {
          const faktor = Math.abs(Math.log10(summe) - Math.log10(u.deliktssumme));
          wert = Math.max(0, 1 - faktor / 2);
          grund = faktor < 0.01 ? "übereinstimmend" : "andere Grössenordnung (je Zehnerpotenz die Hälfte Abzug)";
        }
        k.add("deliktssumme", G.deliktssumme, wert, "Deliktssumme", this.franken(summe),
          u.deliktssumme ? this.franken(u.deliktssumme) : "nicht beziffert", grund);
      }
      const dauer = parseInt(a.deliktsdauer, 10);
      if (dauer > 0 && konkursUrteil) {
        let wert = 0.3;
        let grund = "Deliktsdauer im Urteil nicht erfasst (pauschal 30 %)";
        if (u.deliktsdauer > 0) {
          // Verhältnis: halbe bzw. doppelte Dauer = 50 %, 4x = 0
          const faktor = Math.abs(Math.log2(dauer / u.deliktsdauer));
          wert = Math.max(0, 1 - faktor / 2);
          grund = faktor < 0.01 ? "übereinstimmend" : "andere Dauer (doppelte bzw. halbe Dauer 50 %)";
        }
        k.add("deliktsdauer", G.deliktsdauer, wert, "Deliktsdauer", `${dauer} Mt.`,
          u.deliktsdauer ? `${u.deliktsdauer} Mt.` : "nicht erfasst", grund);
      }
      const gesellschaften = parseInt(a.anzahlGesellschaften, 10);
      if (gesellschaften > 0) {
        let wert = 0.3;
        let grund = "Anzahl im Urteil nicht erfasst (pauschal 30 %)";
        if (u.anzahl_gesellschaften > 0) {
          const d = Math.abs(gesellschaften - u.anzahl_gesellschaften);
          wert = Math.max(0, 1 - d / 3);
          grund = d === 0 ? "übereinstimmend" : `${d} Gesellschaft${d === 1 ? "" : "en"} Unterschied (je Gesellschaft ein Drittel Abzug)`;
        }
        k.add("anzahl_gesellschaften", G.anzahl_gesellschaften, wert, "Anzahl Gesellschaften", String(gesellschaften),
          u.anzahl_gesellschaften ? String(u.anzahl_gesellschaften) : "nicht erfasst", grund);
      }

      if (a.weitereFrage) {
        const fall = new Set(this.weitereAuswahl);
        const urteil = new Set(u.weitere_artikel);
        const vereinigung = new Set([...fall, ...urteil]);
        const gemeinsam = [...fall].filter((x) => urteil.has(x)).length;
        const wert = vereinigung.size ? gemeinsam / vereinigung.size : 1;
        const text = (menge) => (menge.size ? [...menge].map((x) => `Art. ${x}`).join(", ") : "keine");
        k.add("weitere", G.weitere, wert, "Weitere Konkursdelikte", text(fall), text(urteil),
          wert >= 0.99 ? "übereinstimmend" : `${gemeinsam} von ${vereinigung.size} Artikeln gemeinsam`);
      }
      if (a.buchfuehrung && this.betrifftBuchfuehrung) {
        if (u.buchfuehrung_fehlt === null) {
          k.add("buchfuehrung", G.buchfuehrung, 0.3, "Buchführung fehlt ganz",
            a.buchfuehrung === "fehlt" ? "fehlt ganz" : "mangelhaft", "nicht erfasst (kein Schuldspruch nach Art. 166)",
            "im Urteil nicht erfasst (pauschal 30 %)");
        } else {
          const wert = (a.buchfuehrung === "fehlt") === u.buchfuehrung_fehlt ? 1 : 0;
          k.add("buchfuehrung", G.buchfuehrung, wert, "Buchführung fehlt ganz",
            a.buchfuehrung === "fehlt" ? "fehlt ganz" : "mangelhaft", u.buchfuehrung_fehlt ? "fehlt ganz" : "mangelhaft",
            wert ? "übereinstimmend" : "abweichend");
        }
      }

      if (a.taeterstellung) {
        const gruppe = (t) => (this.s.taeterstellungen.find((x) => x.value === t) || {}).gruppe;
        const { wert, grund } = this.gruppenvergleich(a.taeterstellung, u.taeterstellung, gruppe, 0.7,
          "Organ und faktisches Organ stehen sich nahe", ["unbekannt"]);
        k.add("taeterstellung", G.taeterstellung, wert, "Stellung des Täters",
          this.label("taeterstellungen", a.taeterstellung), u.taeterstellung_label, grund);
      }
      if (a.vollstreckungsart) {
        const { wert, grund } = u.vollstreckungsart === "unbekannt"
          ? unbekannt()
          : a.vollstreckungsart === u.vollstreckungsart
            ? { wert: 1, grund: "übereinstimmend" }
            : { wert: 0, grund: "abweichend" };
        k.add("vollstreckungsart", G.vollstreckungsart, wert, "Konkurs oder Verlustschein",
          a.vollstreckungsart, u.vollstreckungsart === "unbekannt" ? "nicht erfasst" : u.vollstreckungsart, grund);
      }
      if (a.vorsatzform) {
        const { wert, grund } = this.ordinal(["eventualvorsatz", "direktvorsatz"], a.vorsatzform, u.vorsatzform, 2);
        k.add("vorsatzform", G.vorsatzform, wert, "Vorsatzform",
          this.label("vorsatzformen", a.vorsatzform), u.vorsatzform_label, grund);
      }
      if (a.beweggrund) {
        const { wert, grund } = u.beweggrund === "unbekannt"
          ? unbekannt()
          : a.beweggrund === u.beweggrund
            ? { wert: 1, grund: "übereinstimmend" }
            : { wert: 0, grund: "abweichend" };
        k.add("beweggrund", G.beweggrund, wert, "Beweggrund", this.label("beweggruende", a.beweggrund),
          u.beweggrund === "unbekannt" ? "nicht erfasst" : u.beweggrund_label, grund);
      }
      for (const [feld, schluessel, label] of [
        ["konstrukt", "konstrukt", "Konstrukt/Machenschaften"],
        ["untergeordnet", "untergeordnet", "Untergeordnete Rolle"],
        ["notlage", "notlage", "Notlage oder Sucht"],
      ]) {
        if (!a[feld]) continue;
        const { wert, grund } = this.jaNeinVergleich(a[feld], u[schluessel]);
        k.add(feld, G[feld], wert, label, a[feld], u[schluessel] ? "ja" : "nein", grund);
      }

      this.gemeinsameKriterien(u, k);
      return k;
    },

    franken(x) {
      return `CHF ${Math.round(x).toLocaleString("de-CH")}`;
    },
    trefferZeile(u) {
      const teile = [u.einsatz === PF_KONKURS_UEBRIGES ? `Einsatzdelikt: ${u.einsatz_label}` : u.einsatz_label];
      if (u.mehrfach) teile[0] += ", mehrfach";
      if (u.weitere_artikel.length) teile.push(`weitere: ${u.weitere_artikel.map((x) => `Art. ${x}`).join(", ")}`);
      if (u.deliktssumme) teile.push(this.franken(u.deliktssumme));
      return teile.join(" · ");
    },

    // Zusammenfassung der bisherigen Antworten für die Seitenleiste
    get antworten() {
      const a = this.a;
      const zeilen = [];
      if (this.istKonkursEinsatz) zeilen.push(["Einsatzdelikt", this.label("hauptdelikte", a.hauptdelikt)]);
      if (this.istUebriges) {
        zeilen.push(["Einsatzdelikt", a.uebrigesArtikel ? this.label("uebriges_artikel", a.uebrigesArtikel) : "anderes Delikt"]);
      }
      if (a.mehrfach) zeilen.push(["Begehung", a.mehrfach === "ja" ? "mehrfach" : "einmalig"]);
      if (parseInt(a.deliktssumme, 10) > 0) zeilen.push(["Deliktssumme", this.franken(parseInt(a.deliktssumme, 10))]);
      if (parseInt(a.deliktsdauer, 10) > 0) zeilen.push(["Deliktsdauer", `${parseInt(a.deliktsdauer, 10)} Mt.`]);
      if (parseInt(a.anzahlGesellschaften, 10) > 0) zeilen.push(["Gesellschaften", String(parseInt(a.anzahlGesellschaften, 10))]);
      if (a.weitereFrage) {
        zeilen.push(["Weitere Konkursdelikte", this.weitereAuswahl.length ? this.weitereAuswahl.map((x) => `Art. ${x}`).join(", ") : "keine"]);
      }
      if (a.buchfuehrung) zeilen.push(["Buchführung", a.buchfuehrung === "fehlt" ? "fehlt ganz" : "mangelhaft"]);
      if (a.taeterstellung) zeilen.push(["Stellung", this.label("taeterstellungen", a.taeterstellung)]);
      if (a.vollstreckungsart) zeilen.push(["Vollstreckung", a.vollstreckungsart]);
      if (a.vorsatzform) zeilen.push(["Vorsatzform", this.label("vorsatzformen", a.vorsatzform)]);
      if (a.beweggrund) zeilen.push(["Beweggrund", this.label("beweggruende", a.beweggrund)]);
      if (a.konstrukt) zeilen.push(["Konstrukt/Machenschaften", a.konstrukt]);
      if (a.untergeordnet) zeilen.push(["Untergeordnete Rolle", a.untergeordnet]);
      if (a.notlage) zeilen.push(["Notlage/Sucht", a.notlage]);
      return this.gemeinsameAntworten(zeilen);
    },
  })));
});
