# Szimulált gyártócella állapotfigyelése és valós idejű OEE-mérése MQTT-alapú CPS rendszerben

**Szerző:** Magyar Zoltán Csongor (Neptun: GMPWO9)  
**Tantárgy:** Ipar 4.0 technológiák (Széchenyi István Egyetem)  

## Rendszeráttekintés
Ez a repository egy kisméretű, diszkrét állapotú gyártócella állapotfigyelését és valós idejű OEE (Overall Equipment Effectiveness) mutatóinak számítását megvalósító kiberfizikai rendszer (CPS) Python forráskódjait és mérési naplóit tartalmazza.

### Fájlok leírása
* `cell_simulator.py` – A gyártócella állapotgépét (`RUNNING`, `IDLE`, `BLOCKED`, `ERROR`), a Gauss-eloszlású ciklusidő-zajt és a hibainjektálást (csomagvesztés, késleltetés) megvalósító MQTT publikáló modul.
* `oee_monitor.py` – Az MQTT telemetriai csatornára feliratkozó, az üzenetvesztést és késleltetést mérő, valamint az OEE-részmutatókat valós időben számító és CSV-be naplózó modul.
* `plot_results.py` – A mérési CSV-állományokból publikációs minőségű grafikonokat generáló kiértékelő szkript.
* `meres_0_vesztes.csv` – Zavarmentes referenciafutás (120 s, 240 minta) mérési naplója.
* `meres_20_vesztes.csv` – Hibainjektálásos futás (20% csomagvesztés, 150 ms késleltetés) mérési naplója.

## Futtatás és reprodukálhatóság
1. Függőségek telepítése:
   ```bash
   py -m pip install paho-mqtt pandas matplotlib
   ```
2. Feliratkozó indítása az első terminálban:
   ```bash
   py oee_monitor.py
   ```
3. Szimulátor indítása a második terminálban:
   ```bash
   py cell_simulator.py
   ```
4. Grafikonok generálása a mérések lezárulta után:
   ```bash
   py plot_results.py
   ```
