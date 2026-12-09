# Solplanet Inverter for Domoticz

[English](#english) | [Magyar](#magyar)

![Version](https://img.shields.io/badge/version-0.1.0-blue)
![License](https://img.shields.io/badge/license-Apache%202.0-green)
![Languages](https://img.shields.io/badge/languages-17-blue)
![Local API](https://img.shields.io/badge/API-Local%20HTTP-green)
![Cloud](https://img.shields.io/badge/cloud-not%20required-green)

---

## English

### Overview

Solplanet Inverter is a Python plugin for Domoticz that monitors Solplanet solar inverters through their local HTTP API, without requiring cloud services or a Solplanet cloud account for normal monitoring operation.

The plugin automatically identifies the inverter and retrieves solar production, electrical measurements, operating information and external energy meter data.

Developed by the **Szélessáv Foundation** as part of the Szélessáv Smart Home project.

![Solplanet Inverter - Domoticz Dashboard](docs/dashboard.png)

### Important – Energy monitoring capabilities

> **A complete energy balance is only available when the inverter is connected to a compatible external energy meter that measures electricity imported from and exported to the grid.**

| Function | Inverter only | Inverter + energy meter |
|---|:---:|:---:|
| Solar production | Yes | Yes |
| Daily solar production | Yes | Yes |
| Electrical measurements | Yes | Yes |
| Inverter efficiency | Yes | Yes |
| Inverter status | Yes | Yes |
| Grid import and export | No | Yes |
| Household consumption | No | Yes |
| Solar self-consumption | No | Yes |
| Self-consumption ratio | No | Yes |
| Self-sufficiency ratio | No | Yes |

Without an external energy meter, the plugin provides solar production and inverter-related measurements only.

All 36 Domoticz devices are created regardless of whether an external energy meter is installed. Energy meter-related devices may display zero values when no meter is available. These values must not be interpreted as actual household consumption or grid measurements.

The calculated energy balance assumes that the monitored inverter is the only local electricity producer and that no battery storage is involved.

### Tested hardware

The plugin has been tested with the following Solplanet inverter models:

| Model | Rated power | External energy meter |
|---|---:|---|
| ASW10K-LT-G2 | 10 kW | Not installed |
| ASW10K-LT-G2 Pro | 10 kW | DTSU666 |

Other Solplanet inverter models using the same local HTTP API may also be compatible, but have not yet been tested.

Feedback from users with other Solplanet inverter models is welcome.

### Main features

- Local HTTP API communication
- Cloud-independent operation
- Automatic inverter identification
- Instantaneous and cumulative solar production
- Daily solar production
- Inverter temperature and operating hours
- Grid frequency
- Apparent and reactive power
- Power factor
- Three-phase AC voltage and current measurements
- Two MPPT input voltage and current measurements
- Individual MPPT power calculation
- Total DC input power
- Calculated instantaneous inverter efficiency
- Inverter model, serial number and rated power
- Inverter error monitoring using a Domoticz Alert device
- External energy meter support
- Grid import and export monitoring
- Calculated household consumption
- Solar self-consumption and self-sufficiency indicators
- 36 automatically created Domoticz devices
- 17 supported languages
- Configurable update interval and logging level

### Finding your inverter on the local network

The inverter or its communication module must be connected to the same local network as Domoticz, or to a network accessible from the Domoticz server.

The local HTTP API uses TCP port **8484** by default on the tested models.

#### Method 1 – Router DHCP client list

Open your router's administration interface and check the connected devices or DHCP lease list.

Look for the Solplanet inverter or its Wi-Fi communication module.

The device may not appear under the Solplanet name.

#### Method 2 – Network scanning

If the inverter cannot be identified in the router's device list, use Nmap to search for devices with TCP port 8484 open.

Example:

```bash
nmap -p 8484 --open 192.168.1.0/24
```

Replace `192.168.1.0/24` with your own local network range.

On OpenWrt, Nmap can also be used directly from the router's command line if installed.

#### Method 3 – Verify the local HTTP API

After finding a possible inverter IP address, open the following URL in your browser:

```text
http://192.168.1.100:8484/getdev.cgi?device=2
```

Alternatively, use curl:

```bash
curl "http://192.168.1.100:8484/getdev.cgi?device=2"
```

Replace the example IP address with the actual IP address of your inverter.

A compatible inverter should return JSON data containing inverter identification information, including its model and serial number.

### IMPORTANT – Assign a fixed IP address

> **The inverter must have a permanent local IP address. Do not skip this step.**

It is strongly recommended to configure a static DHCP reservation in your router using the MAC address of the inverter's communication module.

If the inverter's IP address changes, the plugin will no longer be able to communicate with it until the configuration is updated.

On OpenWrt, a static DHCP lease can be configured under:

```text
Network → DHCP and DNS → Static Leases
```

Do not expose TCP port 8484 to the internet. The plugin is designed for local network communication.

### Requirements

- Domoticz with Python plugin support
- A compatible Solplanet inverter with an accessible local HTTP API
- Local network access between Domoticz and the inverter
- A fixed local IP address for the inverter
- A compatible external energy meter for complete energy monitoring
- Git for installation and updates

The plugin uses standard Python libraries and does not require additional Python packages.

### Installation

Open a terminal on your Domoticz server and navigate to the Domoticz plugins directory:

```bash
cd /path/to/domoticz/plugins
```

Clone the repository:

```bash
git clone https://github.com/szelessavalapitvany/Domoticz-Solplanet.git
```

For the Szélessáv OpenWrt Smart Home firmware, the default plugins directory is:

```bash
cd /lib/domoticz/plugins
git clone https://github.com/szelessavalapitvany/Domoticz-Solplanet.git
```

Restart Domoticz after installation.

### Configuration

In Domoticz, navigate to:

```text
Setup → Hardware
```

Add a new hardware instance and select **Solplanet Inverter** as the hardware type.

| Parameter | Description | Default |
|---|---|---|
| Domoticz IP Address | IP address of the Domoticz server | 127.0.0.1 |
| Port | Domoticz HTTP port | 8080 |
| Username | Domoticz username, if required | Empty |
| Password | Domoticz password, if required | Empty |
| Inverter IP Address | Fixed local IP address of the inverter | Required |
| Inverter port | Local inverter HTTP API port | 8484 |
| Update cycle minutes | Measurement update interval | 1 |
| Logging Level | Logging and debugging options | Normal |

![Solplanet Inverter - Hardware configuration](docs/hardware.png)

Domoticz API access is used to configure the default dashboard favorites.

The inverter model and serial number are detected automatically. Manual serial number configuration is not required.

If Domoticz authentication is enabled, configure the appropriate credentials or allow trusted local API access according to your Domoticz security settings.

### Dashboard

The following devices are automatically added to the Domoticz dashboard when they are first created:

- Solar production
- Daily solar production
- Inverter status
- Grid import
- Grid export

Additional measurement and calculated energy devices are available in Domoticz and can be added to the dashboard according to individual preferences.

Existing dashboard preferences are not overwritten during normal plugin updates.

### Available devices

The plugin automatically creates 36 Domoticz devices covering solar production, electrical measurements, inverter information, grid measurements and calculated energy indicators.

![Solplanet Inverter - Available devices](docs/devices.png)

| Unit | Device | Unit of measurement |
|---:|---|---|
| 1 | Solar production | W / kWh |
| 2 | Daily solar production | kWh |
| 3 | Inverter temperature | °C |
| 4 | Inverter operating hours | h |
| 5 | Network frequency | Hz |
| 6 | Apparent power | VA |
| 7 | Reactive power | var |
| 8 | Power factor | cos φ |
| 9 | Voltage L1 | V |
| 10 | Voltage L2 | V |
| 11 | Voltage L3 | V |
| 12 | Current L1 | A |
| 13 | Current L2 | A |
| 14 | Current L3 | A |
| 15 | MPPT 1 voltage | V |
| 16 | MPPT 2 voltage | V |
| 17 | MPPT 1 current | A |
| 18 | MPPT 2 current | A |
| 19 | MPPT 1 power | W |
| 20 | MPPT 2 power | W |
| 21 | Total DC power | W |
| 22 | Inverter model | Text |
| 23 | Inverter serial number | Text |
| 24 | Inverter rated power | W |
| 25 | Inverter status | Alert |
| 26 | Grid import | W / kWh |
| 27 | Grid export | W / kWh |
| 28 | Daily grid import | kWh |
| 29 | Daily grid export | kWh |
| 30 | Grid import power | kW |
| 31 | Grid export power | kW |
| 32 | Instantaneous consumption | kW |
| 33 | Instantaneous self-consumption | kW |
| 34 | Self-consumption ratio | % |
| 35 | Self-sufficiency ratio | % |
| 36 | Inverter efficiency | % |

Devices 26–35 require data from a compatible external energy meter to provide meaningful energy measurements.

### Understanding the energy indicators

#### Household consumption

Household consumption is calculated from solar production, grid import and grid export.

```text
Consumption = Solar production + Grid import − Grid export
```

#### Solar self-consumption

The solar power consumed locally instead of being exported to the electricity grid.

```text
Self-consumption = Solar production − Grid export
```

#### Self-consumption ratio

The percentage of generated solar power that is consumed locally.

```text
Self-consumption ratio = Self-consumption / Solar production × 100
```

#### Self-sufficiency ratio

The percentage of current household electricity consumption covered by local solar production.

```text
Self-sufficiency ratio = Self-consumption / Consumption × 100
```

#### Inverter efficiency

The instantaneous conversion efficiency calculated from AC output power and total DC input power.

```text
Inverter efficiency = AC output power / DC input power × 100
```

The calculated efficiency is based on the inverter's reported measurements. Measurement accuracy and rounding may affect the result, particularly at low production levels.

These indicators represent instantaneous operating conditions rather than daily, monthly or annual energy ratios.

### Supported languages

The plugin includes translations for 17 languages:

| Language | Code |
|---|---|
| Czech | cz |
| Danish | da |
| Dutch | nl |
| English | en |
| Finnish | fi |
| French | fr |
| German | de |
| Hungarian | hu |
| Italian | it |
| Japanese | ja |
| Norwegian | no |
| Polish | pl |
| Portuguese | pt |
| Russian | ru |
| Spanish | es |
| Swedish | sv |
| Chinese | zh |

The language is selected automatically according to the Domoticz language settings. English is used as the fallback language.

### Updating

Navigate to the plugin directory:

```bash
cd /path/to/domoticz/plugins/Domoticz-Solplanet
git pull
```

For the Szélessáv OpenWrt Smart Home firmware:

```bash
cd /lib/domoticz/plugins/Domoticz-Solplanet
git pull
```

Restart Domoticz.

Existing devices and their historical data are retained during normal plugin updates. Existing device names are not automatically changed when translations are updated.

### Troubleshooting

If the plugin cannot communicate with the inverter:

- Check whether the inverter is connected to the local network.
- Verify that its IP address has not changed.
- Check whether TCP port 8484 is accessible.
- Test the local HTTP API using a browser or curl.
- Verify the inverter IP address and port in the plugin configuration.
- Enable Verbose or Debug logging if necessary.

If solar production data is available but grid import, grid export or household consumption data is missing, verify that a compatible external energy meter is installed, connected and configured correctly.

Availability of local API data outside solar production hours may depend on the inverter model and communication module.

When reporting an issue, please include:

- Inverter model
- External energy meter model, if installed
- Plugin version
- Domoticz version
- Relevant log messages

Remove passwords, authentication credentials, serial numbers and other sensitive information before publishing debug logs.

Issues and suggestions can be submitted through the [GitHub Issues](https://github.com/szelessavalapitvany/Domoticz-Solplanet/issues) page.

### Project information

The plugin is developed as part of the **Szélessáv Smart Home** project, which focuses on manufacturer-independent, local and cloud-independent home automation using OpenWrt and Domoticz.

- Website: https://www.szelessavmuhely.hu/en/
- GitHub: https://github.com/szelessavalapitvany

### License

Apache License 2.0

See the [LICENSE](LICENSE) file for details.

This is an independent, community-developed plugin and is not affiliated with or officially supported by Solplanet.

---

## Magyar

### Áttekintés

A Solplanet Inverter egy Domoticz Python plugin, amely a Solplanet napelemes inverterek helyi HTTP API-ján keresztül biztosítja a termelési és energetikai adatok monitorozását. A normál monitorozási működéshez nincs szükség felhőszolgáltatásra vagy Solplanet felhasználói fiókra.

A plugin automatikusan azonosítja az invertert, lekérdezi a napelemes termelési adatokat, a villamos mérési és üzemi paramétereket, valamint a csatlakoztatott külső fogyasztásmérő adatait.

A fejlesztést a **Szélessáv Közhasznú Alapítvány** végzi a Szélessáv Okos Otthon projekt keretében.

![Solplanet Inverter - Domoticz kezelőfelület](docs/dashboard.png)

### Fontos – Az energetikai monitorozás lehetőségei

> **Teljes energiamérleg kizárólag akkor áll rendelkezésre, ha az inverterhez olyan kompatibilis külső fogyasztásmérő csatlakozik, amely méri a villamos hálózatból vételezett és a hálózatba visszatáplált energiát.**

| Funkció | Csak inverter | Inverter + fogyasztásmérő |
|---|:---:|:---:|
| Napelemes termelés | Igen | Igen |
| Napi termelés | Igen | Igen |
| Villamos mérési adatok | Igen | Igen |
| Inverter hatásfoka | Igen | Igen |
| Inverter állapota | Igen | Igen |
| Hálózati vételezés és visszatáplálás | Nem | Igen |
| Háztartás fogyasztása | Nem | Igen |
| Saját napelemes energiafelhasználás | Nem | Igen |
| Saját felhasználás aránya | Nem | Igen |
| Önellátottság aránya | Nem | Igen |

Külső fogyasztásmérő nélkül kizárólag a napelemes termeléshez és az inverter működéséhez kapcsolódó adatok állnak rendelkezésre.

A plugin mind a 36 Domoticz eszközt létrehozza, függetlenül attól, hogy rendelkezésre áll-e külső fogyasztásmérő. Fogyasztásmérő hiányában az ahhoz kapcsolódó eszközök nulla értéket mutathatnak. Ezek nem tekinthetők tényleges fogyasztási vagy hálózati mérési adatoknak.

A számított energiamérleg feltételezi, hogy a monitorozott inverter az egyetlen helyi villamosenergia-termelő berendezés, és a rendszer nem tartalmaz akkumulátoros energiatárolót.

### Tesztelt eszközök

A plugin az alábbi Solplanet inverterekkel került tesztelésre:

| Típus | Névleges teljesítmény | Külső fogyasztásmérő |
|---|---:|---|
| ASW10K-LT-G2 | 10 kW | Nincs telepítve |
| ASW10K-LT-G2 Pro | 10 kW | DTSU666 |

Az azonos helyi HTTP API-t használó további Solplanet inverterek is kompatibilisek lehetnek, ezek azonban még nem kerültek tesztelésre.

Más Solplanet invertertípusokat használó felhasználók visszajelzéseit szívesen fogadjuk.

### Főbb funkciók

- Helyi HTTP API-kommunikáció
- Felhőfüggetlen működés
- Automatikus inverterazonosítás
- Pillanatnyi és kumulált napelemes termelés
- Napi napelemes termelés
- Inverter hőmérséklete és üzemórái
- Hálózati frekvencia
- Látszólagos és meddő teljesítmény
- Teljesítménytényező
- Háromfázisú AC feszültség- és áramerősségmérés
- Két MPPT bemenet feszültség- és áramerősségmérése
- MPPT bemenetenkénti teljesítményszámítás
- Összes DC bemeneti teljesítmény
- Számított pillanatnyi inverterhatásfok
- Inverter típusa, sorozatszáma és névleges teljesítménye
- Inverterhibák figyelése Domoticz Alert eszközzel
- Külső fogyasztásmérő támogatása
- Hálózati vételezés és visszatáplálás monitorozása
- Számított háztartási fogyasztás
- Saját energiafelhasználási és önellátottsági mutatók
- 36 automatikusan létrehozott Domoticz eszköz
- 17 támogatott nyelv
- Beállítható frissítési időköz és naplózási szint

### Az inverter megkeresése a helyi hálózaton

Az inverternek vagy kommunikációs moduljának a Domoticz szerverrel azonos helyi hálózathoz, illetve a Domoticz szerver számára elérhető hálózathoz kell csatlakoznia.

A helyi HTTP API a tesztelt típusoknál alapértelmezés szerint a **8484-es TCP-portot** használja.

#### 1. módszer – A router DHCP-klienslistája

Nyisd meg a router kezelőfelületét, és keresd meg a csatlakoztatott hálózati eszközök vagy DHCP-bérletek listáját.

Keresd meg a Solplanet invertert vagy annak Wi-Fi-kommunikációs modulját.

Előfordulhat, hogy az eszköz nem Solplanet néven jelenik meg.

#### 2. módszer – Hálózati keresés

Ha a router eszközlistájában nem sikerül azonosítani az invertert, az Nmap segítségével megkereshetők azok a hálózati eszközök, amelyeken nyitva van a 8484-es TCP-port.

Példa:

```bash
nmap -p 8484 --open 192.168.1.0/24
```

A `192.168.1.0/24` hálózati tartományt helyettesítsd a saját helyi hálózatod tartományával.

OpenWrt környezetben az Nmap telepítése után a keresés közvetlenül a router parancssorából is elvégezhető.

#### 3. módszer – A helyi HTTP API ellenőrzése

A feltételezett inverter IP-címének megtalálása után nyisd meg a következő címet egy böngészőben:

```text
http://192.168.1.100:8484/getdev.cgi?device=2
```

Parancssorból curl segítségével is ellenőrizhető:

```bash
curl "http://192.168.1.100:8484/getdev.cgi?device=2"
```

A példában szereplő IP-címet helyettesítsd az inverter tényleges IP-címével.

Kompatibilis inverter esetén JSON-formátumú válasz érkezik, amely többek között az inverter típusát és sorozatszámát tartalmazza.

### FONTOS – Az inverter IP-címének rögzítése

> **Az inverter számára állandó, fix helyi IP-címet kell biztosítani. Ezt a lépést ne hagyd ki!**

Erősen ajánlott a router DHCP-szerverében az inverter kommunikációs moduljának MAC-címéhez statikus DHCP-bérletet rendelni.

Amennyiben az inverter IP-címe megváltozik, a plugin nem tud kommunikálni az inverterrel mindaddig, amíg a konfigurációban az IP-címet nem módosítjuk.

OpenWrt környezetben a statikus DHCP-bérlet az alábbi menüpontban állítható be:

```text
Hálózat → DHCP és DNS → Statikus bérletek
```

A 8484-es TCP-portot ne tedd elérhetővé az internet felől. A plugin helyi hálózati kommunikációra készült.

### Rendszerkövetelmények

- Domoticz Python plugin támogatással
- Kompatibilis Solplanet inverter elérhető helyi HTTP API-val
- Helyi hálózati kapcsolat a Domoticz és az inverter között
- Rögzített helyi IP-cím az inverter számára
- Kompatibilis külső fogyasztásmérő a teljes energetikai monitorozáshoz
- Git a telepítéshez és frissítéshez

A plugin a Python szabványos könyvtárait használja, további Python-csomagok telepítése nem szükséges.

### Telepítés

Nyiss egy terminált a Domoticz szerveren, majd lépj be a Domoticz pluginok könyvtárába:

```bash
cd /path/to/domoticz/plugins
```

Klónozd a GitHub repositoryt:

```bash
git clone https://github.com/szelessavalapitvany/Domoticz-Solplanet.git
```

A Szélessáv OpenWrt Okos Otthon firmware használata esetén a pluginok alapértelmezett könyvtára:

```bash
cd /lib/domoticz/plugins
git clone https://github.com/szelessavalapitvany/Domoticz-Solplanet.git
```

A telepítés után indítsd újra a Domoticzot.

### Beállítás

A Domoticz kezelőfelületén nyisd meg:

```text
Beállítás → Hardver
```

Hozz létre egy új hardvert, és hardvertípusként válaszd ki a **Solplanet Inverter** plugint.

| Paraméter | Leírás | Alapértelmezett érték |
|---|---|---|
| Domoticz IP Address | A Domoticz szerver IP-címe | 127.0.0.1 |
| Port | A Domoticz HTTP-portja | 8080 |
| Username | Domoticz felhasználónév, ha szükséges | Üres |
| Password | Domoticz jelszó, ha szükséges | Üres |
| Inverter IP Address | Az inverter rögzített helyi IP-címe | Kötelező |
| Inverter port | Az inverter helyi HTTP API-portja | 8484 |
| Update cycle minutes | Frissítési időköz percben | 1 |
| Logging Level | Naplózási és hibakeresési szint | Normal |

![Solplanet Inverter - Hardverbeállítások](docs/hardware.png)

A Domoticz API elérésére az alapértelmezett dashboard-kedvencek beállításához van szükség.

Az inverter típusát és sorozatszámát a plugin automatikusan felismeri. A sorozatszám kézi megadása nem szükséges.

Amennyiben a Domoticz hitelesítést igényel, add meg a megfelelő felhasználói adatokat, vagy a Domoticz biztonsági beállításainak megfelelően engedélyezd a megbízható helyi API-hozzáférést.

### Kezelőfelület – Dashboard

Az eszközök első létrehozásakor a plugin automatikusan az alábbi eszközöket helyezi el a Domoticz kezelőfelületén:

- Napelemes termelés
- Napi termelés
- Inverter állapota
- Hálózati vételezés
- Hálózati visszatáplálás

A további mérési és számított energetikai adatok szintén elérhetők a Domoticzban, és igény szerint hozzáadhatók a kezelőfelülethez.

A plugin normál frissítése nem írja felül a felhasználó meglévő dashboard-beállításait.

### Elérhető eszközök

A plugin automatikusan létrehoz 36 Domoticz eszközt, amelyek a napelemes termeléshez, a villamos mérési adatokhoz, az inverter információihoz, a hálózati energiaforgalomhoz és a számított energetikai mutatókhoz kapcsolódnak.

![Solplanet Inverter - Elérhető eszközök](docs/devices.png)

| Unit | Eszköz | Mértékegység |
|---:|---|---|
| 1 | Napelemes termelés | W / kWh |
| 2 | Napi termelés | kWh |
| 3 | Inverter hőmérséklete | °C |
| 4 | Inverter üzemórái | h |
| 5 | Hálózati frekvencia | Hz |
| 6 | Látszólagos teljesítmény | VA |
| 7 | Meddő teljesítmény | var |
| 8 | Teljesítménytényező | cos φ |
| 9 | Feszültség L1 | V |
| 10 | Feszültség L2 | V |
| 11 | Feszültség L3 | V |
| 12 | Áramerősség L1 | A |
| 13 | Áramerősség L2 | A |
| 14 | Áramerősség L3 | A |
| 15 | MPPT 1 feszültség | V |
| 16 | MPPT 2 feszültség | V |
| 17 | MPPT 1 áramerősség | A |
| 18 | MPPT 2 áramerősség | A |
| 19 | MPPT 1 teljesítmény | W |
| 20 | MPPT 2 teljesítmény | W |
| 21 | Összes DC teljesítmény | W |
| 22 | Inverter típusa | Szöveg |
| 23 | Inverter sorozatszáma | Szöveg |
| 24 | Inverter névleges teljesítménye | W |
| 25 | Inverter állapota | Riasztás |
| 26 | Hálózati vételezés | W / kWh |
| 27 | Hálózati visszatáplálás | W / kWh |
| 28 | Napi vételezés | kWh |
| 29 | Napi visszatáplálás | kWh |
| 30 | Vételezett teljesítmény | kW |
| 31 | Visszatáplált teljesítmény | kW |
| 32 | Pillanatnyi fogyasztás | kW |
| 33 | Pillanatnyi saját felhasználás | kW |
| 34 | Saját felhasználás aránya | % |
| 35 | Önellátottság aránya | % |
| 36 | Inverter hatásfoka | % |

A 26–35. eszközök kizárólag kompatibilis külső fogyasztásmérő adatainak rendelkezésre állása esetén biztosítanak értelmezhető energetikai mérési adatokat.

### Az energetikai mutatók értelmezése

#### Háztartás fogyasztása

A háztartás pillanatnyi fogyasztása a napelemes termelés, a hálózati vételezés és a hálózati visszatáplálás alapján kerül kiszámításra.

```text
Fogyasztás = Napelemes termelés + Vételezés − Visszatáplálás
```

#### Saját napelemes energiafelhasználás

A napelemek által termelt teljesítmény azon része, amelyet helyben használunk fel ahelyett, hogy a villamos hálózatba táplálnánk vissza.

```text
Saját felhasználás = Napelemes termelés − Visszatáplálás
```

#### Saját felhasználás aránya

Megmutatja, hogy a pillanatnyilag megtermelt napelemes teljesítmény hány százalékát használjuk fel helyben.

```text
Saját felhasználás aránya = Saját felhasználás / Napelemes termelés × 100
```

#### Önellátottság aránya

Megmutatja, hogy a háztartás pillanatnyi villamosenergia-fogyasztásának hány százalékát fedezi a helyi napelemes termelés.

```text
Önellátottság aránya = Saját felhasználás / Fogyasztás × 100
```

#### Inverter hatásfoka

Az inverter pillanatnyi energiaátalakítási hatásfoka, amely az AC kimeneti és a DC bemeneti teljesítmény alapján kerül kiszámításra.

```text
Inverter hatásfoka = AC kimeneti teljesítmény / DC bemeneti teljesítmény × 100
```

A számított hatásfok az inverter által szolgáltatott mérési adatokon alapul. A mérési pontosság és a kerekítés különösen alacsony termelési teljesítmény esetén befolyásolhatja az eredményt.

A számított arányszámok a pillanatnyi üzemi állapotot jellemzik, nem napi, havi vagy éves energetikai mutatók.

### Támogatott nyelvek

A plugin 17 nyelven használható:

| Nyelv | Nyelvkód |
|---|---|
| Angol | en |
| Magyar | hu |
| Cseh | cz |
| Dán | da |
| Finn | fi |
| Francia | fr |
| Holland | nl |
| Japán | ja |
| Kínai | zh |
| Lengyel | pl |
| Német | de |
| Norvég | no |
| Olasz | it |
| Orosz | ru |
| Portugál | pt |
| Spanyol | es |
| Svéd | sv |

A plugin automatikusan a Domoticzban beállított nyelvet használja. Amennyiben a kiválasztott nyelv nem érhető el, az angol nyelvet használja.

### Frissítés

Lépj be a plugin könyvtárába:

```bash
cd /path/to/domoticz/plugins/Domoticz-Solplanet
git pull
```

A Szélessáv OpenWrt Okos Otthon firmware használata esetén:

```bash
cd /lib/domoticz/plugins/Domoticz-Solplanet
git pull
```

Ezután indítsd újra a Domoticzot.

A plugin normál frissítése során a meglévő eszközök és azok korábban rögzített mérési adatai megmaradnak. A nyelvi fájlok frissítése a már létrehozott eszközök elnevezését nem módosítja automatikusan.

### Hibakeresés

Amennyiben a plugin nem tud kommunikálni az inverterrel:

- Ellenőrizd, hogy az inverter csatlakozik-e a helyi hálózathoz.
- Ellenőrizd, hogy nem változott-e meg az IP-címe.
- Ellenőrizd a 8484-es TCP-port elérhetőségét.
- Teszteld a helyi HTTP API-t böngészőből vagy curl segítségével.
- Ellenőrizd a pluginban megadott inverter IP-címet és portot.
- Szükség esetén kapcsold be a Verbose vagy Debug naplózást.

Ha a napelemes termelési adatok rendelkezésre állnak, de a hálózati vételezés, visszatáplálás vagy a háztartási fogyasztás adatai hiányoznak, ellenőrizd a kompatibilis külső fogyasztásmérő meglétét, csatlakoztatását és konfigurációját.

A helyi API éjszakai elérhetősége az inverter és a kommunikációs modul típusától is függhet.

Hibabejelentés esetén kérjük megadni:

- Az inverter típusát
- A külső fogyasztásmérő típusát, ha van telepítve
- A plugin verzióját
- A Domoticz verzióját
- A kapcsolódó naplóbejegyzéseket

A hibakeresési naplók közzététele előtt távolítsd el a jelszavakat, hitelesítési adatokat, sorozatszámokat és egyéb érzékeny információkat.

A hibabejelentéseket és fejlesztési javaslatokat a [GitHub Issues](https://github.com/szelessavalapitvany/Domoticz-Solplanet/issues) oldalon várjuk.

### A projektről

A plugin a **Szélessáv Okos Otthon** projekt részeként készül, amelynek célja a gyártófüggetlen, helyben működő, felhőszolgáltatásoktól független otthonautomatizálás megvalósítása OpenWrt és Domoticz környezetben.

- Weboldal: https://www.szelessavmuhely.hu/hu/
- GitHub: https://github.com/szelessavalapitvany

### Licenc

Apache License 2.0

A részletes licencfeltételeket a [LICENSE](LICENSE) fájl tartalmazza.

A plugin független közösségi fejlesztés, nem a Solplanet hivatalos terméke, és nem rendelkezik a gyártó hivatalos támogatásával.
