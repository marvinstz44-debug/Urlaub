Werkzeuge für die tägliche Aktualisierung der Urlaubs-Seite.
- scrape.py: sammelt Lidl-Reisen-Hotels/Pauschalreisen und fluege.de-Flüge (nur Abflug FRA, HHN, LUX, SCN, CGN, DUS, FKB).
- urlaubstracker.py: Kurztrips Flug+Hotel von urlaubstracker.de (wird von scrape.py mit aufgerufen).
- extract_manual.js: holt die übrigen (von Hand gesammelten) Angebote aus index.html.
- build_block.js: baut den Datenblock zwischen /*DEALS_START*/ und /*DEALS_END*/ und setzt Länderfotos.
- country_photos.json: Land -> Fotodatei in img/ (Pexels).
