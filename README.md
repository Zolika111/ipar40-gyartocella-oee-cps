# Szimulált gyártócella állapotfigyelése, valós idejű OEE-mérése és zárt hurkú MQTT-beavatkozás

**Szerző:** Magyar Zoltán Csongor (Neptun: GMPWO9)  
**Tantárgy:** Ipar 4.0 technológiák (Széchenyi István Egyetem)  
**GitHub tárhely:** [https://github.com](https://github.com/Zolika111/ipar40-gyartocella-oee-cps.git)

## Rendszeráttekintés
Ez a repository egy kisméretű, diszkrét állapotú gyártócella állapotfigyelését, valós idejű OEE (Overall Equipment Effectiveness) mutatóinak számítását, valamint zárt hurkú MQTT hibaelhárítását (`RESET_FAULT`) megvalósító kiberfizikai rendszer (CPS) Python forráskódjait, automatizált tesztjeit és 600 másodperces mérési naplóit tartalmazza.

### Fájlok leírása
* `GMPWO9_Magyar_Zoltán_Csongor_esszé.pdf` – A rendszertervezést, architektúrát, matematikai modellt és a 7 kísérlet kiértékelését bemutató mérnöki dokumentáció.
* `cell_simulator.py` – A gyártócella állapotgépét (`RUNNING`, `IDLE`, `BLOCKED`, `ERROR`), a Gauss-eloszlású ciklusidő-zajt, a hibainjektálást (csomagvesztés, késleltetés) és a vezérlőparancsok (`ipar40/cella01/vezerles`) végrehajtását megvalósító MQTT modul.
* `oee_monitor.py` – Az MQTT telemetriai csatornára (`ipar40/cella01/telemetria`) feliratkozó, a csomagvesztést és késleltetést mérő, az OEE-részmutatókat (fix és dinamikus időbélyeg-alapú `dt` módban) számító, valamint tartós hiba esetén `RESET_FAULT` parancsot visszaküldő modul.
* `test_oee.py` – 6 független egység- és integrációs tesztből álló automatizált tesztkészlet (`unittest`), amely validálja az OEE-számítást, a csomagvesztés-detektálást, a dinamikus időintegrálást és a beavatkozási logikát.
* `plot_results.py` – A 7 darab 600 másodperces mérési CSV-állományból publikációs minőségű grafikonokat generáló kiértékelő szkript.
* `meres_600s_*.csv` – A 7 darab 600 másodperces (10 perces, 1200 mintás) kísérleti futás mérési naplói (alapfutás, aktív MQTT-beavatkozás, 10–30% csomagvesztés fix `dt`-vel, 20% veszteség dinamikus `dt`-vel, valamint kombinált stresszteszt).
* `abra_1_*.png` – `abra_4_*.png` és `test_eredmeny.png` – A kiértékelő grafikonok és az automatizált teszt futtatási jegyzőkönyve.

## Futtatás, tesztelés és reprodukálhatóság
1. Függőségek telepítése:
   ```bash
   py -m pip install paho-mqtt pandas matplotlib
   ```
2. Automatizált egység- és integrációs tesztek futtatása:
   ```bash
   py test_oee.py
   ```
3. Feliratkozó és OEE-monitor indítása az első terminálban:
   ```bash
   py oee_monitor.py
   ```
4. Gyártócella-szimulátor indítása a második terminálban:
   ```bash
   py cell_simulator.py
   ```
5. Grafikonok generálása a mérések lezárulta után:
   ```bash
   py plot_results.py
   ```
