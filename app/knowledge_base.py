from typing import Dict, List

AVB_KNOWLEDGE_BASE: str = """
=== MUSTER-BEDINGUNGSWERKE (AVB) FÜR VORPRÜFUNG ===

[AVB-KFZ] Kraftfahrtversicherung (AKB)
- § 12 Leistungsumfang Kasko/Haftpflicht: Versichert sind unmittelbare Sachschäden am Fahrzeug durch Unfall. Bei unklarer Haftungslage ohne polizeiliche Aufnahme ist eine schriftliche Unfallschilderung beider Beteiligter einzuholen.
- § 15 Personenschäden: Sobald Beteiligte körperliche Beschwerden (z. B. HWS-Distorsion, Nackenschmerzen, Schwindel) äußern, ist eine automatisierte Regulierung (Dunkelverarbeitung) zwingend ausgeschlossen. Der Vorgang ist an die Fachabteilung Personenschaden zur medizinischen und rechtlichen Prüfung auszusteuern.

[AVB-VGB] Wohngebäudeversicherung (VGB)
- § 4 Leitungswasser: Versichert sind Schäden durch bestimmungswidrig austretendes Leitungswasser aus Zu- oder Ableitungsrohren der Wasserversorgung innerhalb des versicherten Gebäudes.
- § 8 Schnellregulierung (Fast-Track): Sachschäden ohne Hinweise auf Obliegenheitsverletzungen (z. B. Frostschäden durch unterlassenes Heizen) mit einer Gesamtschadenhöhe unter 2.500,00 EUR brutto können nach Plausibilitätsprüfung der Handwerkerkosten automatisiert zur Auszahlung freigegeben werden.

[AVB-TR] Warentransportversicherung (DTV-Güter)
- § 6 Kühlgut-Klausel: Schäden durch Temperaturschwankungen sind nur gedeckt, sofern das Kühlaggregat nachweislich gewartet wurde und die Temperaturüberwachung während des gesamten Transports aktiv betrieben wurde.
- § 9 Grobe Fahrlässigkeit / Obliegenheiten: Das manuelle Deaktivieren oder Stummschalten von Sicherheits- und Temperaturwarnsystemen stellt eine schwere Obliegenheitsverletzung dar, die zur Leistungsfreiheit oder Quotelung führen kann. Bei Schäden über 25.000,00 EUR ist zwingend ein externer Sachverständiger (Havariekommissar) einzuschalten.
"""

SCENARIOS: List[Dict[str, str]] = [
    {
        "id": "kfz_personenschaden",
        "title": "1. Kfz-Haftpflicht (Contact-Center Voice-Log)",
        "segment": "Privatkunden / Kraftfahrt",
        "channel": "Telefonie (ASR-Transkript)",
        "highlight": "PII-Redaktion & Eskalation wegen Personenschaden-Indikator",
        "raw_text": (
            "Ja hallo, hier ist Markus Weber, meine Policennummer ist die KFZ-884920-H. "
            "Ähm, mir ist gerade vor einer halben Stunde in Köln auf der Aachener Straße "
            "jemand hinten draufgefahren. Ich stand an der roten Ampel, also mein Kennzeichen "
            "ist K-MW 4092, und der andere, ein silberner Kombi mit dem Kennzeichen BM-RT 771, "
            "hat wohl nicht aufgepasst. Am Stoßfänger hinten ist jetzt eine ordentliche Delle "
            "und die Parksensoren piepen dauerhaft. Polizei war nicht da, wir haben nur kurz "
            "Daten getauscht. Ach so, und mir zieht es jetzt gerade doch ziemlich im Nacken "
            "und mir ist leicht schwindelig, ich fahre gleich noch beim Arzt vorbei. Können Sie "
            "das schon mal aufnehmen? Meine IBAN für die Auszahlung wäre DE44 3705 0198 0012 3456 78."
        ),
    },
    {
        "id": "wohngebaeude_leitungswasser",
        "title": "2. Wohngebäude Leitungswasser (Kunden-E-Mail)",
        "segment": "Privatkunden / Sach",
        "channel": "E-Mail + Belege",
        "highlight": "Dunkelverarbeitung / Fast-Track Freigabe (< 2.500 €)",
        "raw_text": (
            "Betreff: Schadenmeldung Leitungswasser – Vertrag WG-551029-P\n"
            "Sehr geehrte Damen und Herren, gestern Abend haben wir im Keller unseres "
            "Einfamilienhauses (Birkenweg 14, 50935 Köln) bemerkt, dass aus einer korrodierten "
            "Kupfer-Zuleitung zum Warmwasserspeicher Wasser austritt. Wir haben den Haupthahn "
            "sofort abgedreht. Ein Notdienst-Installateur (Sanitär Müller GmbH) hat das Rohrstück "
            "heute Morgen bereits abgedichtet. Die Rechnung über 485,00 EUR brutto sowie ein "
            "Kostenvoranschlag für die Trocknung und das Streichen der Kellerwand über weitere "
            "1.150,00 EUR liegen uns vor. Es sind keine elektrischen Geräte beschädigt worden. "
            "Bitte teilen Sie uns mit, wie wir die Belege einreichen können.\n"
            "Mit freundlichen Grüßen, Sabine und Thomas Klein"
        ),
    },
    {
        "id": "industrie_transport",
        "title": "3. Kühllogistik & Pharma (Industrie B2B-Meldung)",
        "segment": "Industrieversicherung / Transport",
        "channel": "B2B-Schadenanzeige",
        "highlight": "Deckungsvorbehalt (Obliegenheitsverletzung) & Havariekommissar",
        "raw_text": (
            "Meldung zu Police IND-TR-990412 (Warentransportversicherung):\n"
            "Am 02.12.2026 kam es auf der Relation Antwerpen – Hannover bei einer Lieferung "
            "temperaturempfindlicher Diagnostik-Reagenzien (Warenwert: 68.500 EUR) zu einer "
            "Temperaturüberschreitung. Laut Datenlogger des Kühlaufliegers stieg die "
            "Innenraumtemperatur zwischen 02:15 Uhr und 06:40 Uhr auf +11,4 °C (zulässiges "
            "Fenster laut Frachtbrief: +2 °C bis +8 °C). Ursache war laut Fahrer ein Ausfall "
            "des Kühlaggregats während der Ruhezeit auf einem unbewachten Autohof; der "
            "akustische Temperaturalarm in der Fahrerkabine war vom Fahrer wegen Lärmbelästigung "
            "stummgeschaltet worden. Der Empfänger hat die Annahme der gesamten Charge verweigert. "
            "Wir bitten um Deckungszusage und Beauftragung eines Havariekommissars."
        ),
    },
]
