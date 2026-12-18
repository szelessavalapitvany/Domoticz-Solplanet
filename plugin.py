"""
Solplanet Inverter python plugin for Domoticz
Author: szelessav,
Version: 1.0.0 (2026-12-18) - see history.txt for versions history
"""
"""
<plugin key="Solplanet_inverter" name="Solplanet Inverter" author="szelessav" version="1.0.0">
	<description>
		<h2>Solplanet Inverter Version: 1.0.0 (2026-12-18)</h2><br/>
		Monitoring Solplanet inverters using the local HTTP API without cloud services.<br/>
		Solplanet inverterek monitorozása helyi HTTP API használatával, felhőszolgáltatás nélkül.
		<br/><br/>
		The plugin automatically identifies the inverter and retrieves production and electrical measurement data.<br/>
		A plugin automatikusan azonosítja az invertert, és lekérdezi a termelési és villamos mérési adatokat.
		<br/><br/>
		A compatible P1 meter and additional inverter IDX values may be configured for system-wide energy calculations.<br/>
		Kompatibilis P1 mérő és további inverterek IDX-azonosítói adhatók meg a rendszerszintű energetikai számításokhoz.
		<br/><br/>
		<h3>Setup and configuration / Beállítás és konfigurálás</h3>
		Enter the IP address of the Solplanet inverter and set the update interval.<br/>
		Add meg a Solplanet inverter IP-címét és állítsd be a frissítési időközt.
		<br/><br/>
	</description>
	<params>
		<param field="Address" label="Domoticz IP Address" width="200px" required="true" default="127.0.0.1"/>
		<param field="Port" label="Port" width="40px" required="true" default="8080"/>
		<param field="Username" label="Username" width="200px" required="false" default=""/>
		<param field="Password" label="Password" width="200px" required="false" default=""/>
		<param field="Mode1" label="Inverter IP Address" width="200px" required="true" default="" />
		<param field="Mode2" label="Inverter port" width="60px" required="true" default="8484"/>
		<param field="Mode3" label="P1 or additional inverter IDX(s), comma-separated" width="250px" required="false" default=""/>
		<param field="Mode4" label="Battery storage / Akkumulátoros tárolás" width="150px"><options><option label="No / Nem" value="No" default="true"/><option label="Yes / Igen" value="Yes"/></options></param>
		<param field="Mode5" label="Update cycle minutes / Frissítési ciklus perc" width="20px" required="true" default="1"/>
		<param field="Mode6" label="Logging Level" width="200px">
			<options>
				<option label="Normal" value="Normal" default="true"/>
				<option label="Verbose" value="Verbose"/>
				<option label="Debug - Python Only" value="2"/>
				<option label="Debug - Basic" value="62"/>
				<option label="Debug - Basic+Messages" value="126"/>
				<option label="Debug - Connections Only" value="16"/>
				<option label="Debug - Connections+Queue" value="144"/>
				<option label="Debug - All" value="-1"/>
			</options>
		</param>
	</params>
</plugin>
"""

import Domoticz
import json
from urllib import parse, request
from datetime import datetime, timedelta
import os
import base64
import re
import math

class TranslationLoader:

	def __init__(self, language="en"):
		self.translations = self.load_translations(language)
		if not self.translations:
			Domoticz.Debug("An error occurred while loading the translations!")
			self.translations = self.load_translations("en")

	def load_translations(self, language):
		file_path = os.path.join(Parameters["HomeFolder"], f'solplanet_translate_{language}.json')
		try:
			with open(file_path, 'r', encoding='utf-8') as file:
				return json.load(file)
		except (FileNotFoundError, json.JSONDecodeError) as e:
			Domoticz.Debug(f"Error loading the file '{file_path}': {e}")
			return {}

	def t(self, text):
		return self.translations.get(text, text)


class BasePlugin:

	def __init__(self):

		self.debug = False
		self.loglevel = "Normal"
		self.statussupported = True
		self.nextupdate = datetime.now()
		self.Frissitesiciklus = 1

		self.inverter_serial = ""
		self.inverter_model = ""
		self.inverter_power = 0

		self.inverter_data = {}
		self.meter_data = {}
		self.additional_power = 0
		self.external_valid = True
		self.unsupported_units = set()

		return


	def createDevices(self):

		# Solar production | Napelemes termelés
		if 1 not in Devices:
			Domoticz.Device(Name=self.tl.t("Solar production"), Unit=1, Type=243, Subtype=29, Switchtype=4, Used=1).Create()
			self.UpdateDevice(1, 0, "0;0")
			self.addfavorite(Devices[1].ID)
		if 2 not in Devices:
			Domoticz.Device(Name=self.tl.t("Daily solar production"), Unit=2, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			self.UpdateDevice(2, 0, "0")

		# Inverter measurements | Inverter mérési adatok
		if 3 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter temperature"), Unit=3, TypeName="Temperature", Used=1).Create()
			self.UpdateDevice(3, 0, "0")
		if 4 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter operating hours"), Unit=4, Type=243, Subtype=31, Options={"Custom": "1;h"}, Used=1).Create()
			self.UpdateDevice(4, 0, "0")
		if 5 not in Devices:
			Domoticz.Device(Name=self.tl.t("Network frequency"), Unit=5, Type=243, Subtype=31, Options={"Custom": "1;Hz"}, Used=1).Create()
			self.UpdateDevice(5, 0, "0")
		if 6 not in Devices:
			Domoticz.Device(Name=self.tl.t("Apparent power"), Unit=6, Type=243, Subtype=31, Options={"Custom": "1;VA"}, Used=1).Create()
			self.UpdateDevice(6, 0, "0")
		if 7 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive power"), Unit=7, Type=243, Subtype=31, Options={"Custom": "1;var"}, Used=1).Create()
			self.UpdateDevice(7, 0, "0")
		if 8 not in Devices:
			Domoticz.Device(Name=self.tl.t("Power factor"), Unit=8, Type=243, Subtype=31, Options={"Custom": "1;cos φ"}, Used=1).Create()
			self.UpdateDevice(8, 0, "0")

		# AC phase voltage (V) | AC fázisfeszültség (V)
		if 9 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L1"), Unit=9, Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(9, 0, "0")
		if 10 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L2"), Unit=10, Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(10, 0, "0")
		if 11 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L3"), Unit=11, Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(11, 0, "0")

		# AC phase current (A) | AC fázisáramerősség (A)
		if 12 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L1"), Unit=12, Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(12, 0, "0")
		if 13 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L2"), Unit=13, Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(13, 0, "0")
		if 14 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L3"), Unit=14, Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(14, 0, "0")

		# MPPT voltage (V) | MPPT feszültség (V)
		if 15 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 1 voltage"), Unit=15, Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(15, 0, "0")
		if 16 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 voltage"), Unit=16, Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(16, 0, "0")

		# MPPT current (A) | MPPT áramerősség (A)
		if 17 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 1 current"), Unit=17, Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(17, 0, "0")
		if 18 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 current"), Unit=18, Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(18, 0, "0")

		# MPPT power (W) | MPPT teljesítmény (W)
		if 19 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 1 power"), Unit=19, Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(19, 0, "0")
		if 20 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 power"), Unit=20, Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(20, 0, "0")
		if 21 not in Devices:
			Domoticz.Device(Name=self.tl.t("Total DC power"), Unit=21, Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(21, 0, "0")

		# Inverter information | Inverter információk
		if 22 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter model"), Unit=22, Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(22, 0, "-")
		if 23 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter serial number"), Unit=23, Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(23, 0, "-")
		if 24 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter rated power"), Unit=24, Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(24, 0, "0")
		if 25 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter status"), Unit=25, Type=243, Subtype=22, Used=1).Create()
			self.UpdateDevice(25, 0, "-")
			self.addfavorite(Devices[25].ID)

		# External energy meter | Külső fogyasztásmérő
		if 26 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid import"), Unit=26, Type=243, Subtype=29, Switchtype=0, Used=1).Create()
			self.UpdateDevice(26, 0, "0;0")
		if 27 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid export"), Unit=27, Type=243, Subtype=29, Switchtype=4, Used=1).Create()
			self.UpdateDevice(27, 0, "0;0")
		if 28 not in Devices:
			Domoticz.Device(Name=self.tl.t("Daily grid import"), Unit=28, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			self.UpdateDevice(28, 0, "0")
		if 29 not in Devices:
			Domoticz.Device(Name=self.tl.t("Daily grid export"), Unit=29, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			self.UpdateDevice(29, 0, "0")
		if 30 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid import power"), Unit=30, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			self.UpdateDevice(30, 0, "0")
		if 31 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid export power"), Unit=31, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			self.UpdateDevice(31, 0, "0")

		# Calculated energy measurements | Számított energetikai adatok
		if 32 not in Devices:
			Domoticz.Device(Name=self.tl.t("Instantaneous consumption"), Unit=32, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			self.UpdateDevice(32, 0, "0")
			self.addfavorite(Devices[32].ID)
		if 33 not in Devices:
			Domoticz.Device(Name=self.tl.t("Instantaneous self-consumption"), Unit=33, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			self.UpdateDevice(33, 0, "0")
			self.addfavorite(Devices[33].ID)
		if 34 not in Devices:
			Domoticz.Device(Name=self.tl.t("Self-consumption ratio"), Unit=34, Type=243, Subtype=31, Options={"Custom": "1;%"}, Used=1).Create()
			self.UpdateDevice(34, 0, "0")
			self.addfavorite(Devices[34].ID)
		if 35 not in Devices:
			Domoticz.Device(Name=self.tl.t("Self-sufficiency ratio"), Unit=35, Type=243, Subtype=31, Options={"Custom": "1;%"}, Used=1).Create()
			self.UpdateDevice(35, 0, "0")
			self.addfavorite(Devices[35].ID)

		# Inverter efficiency | Inverter hatásfoka
		if 36 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter efficiency"), Unit=36, Type=243, Subtype=31, Options={"Custom": "1;%"}, Used=1).Create()
			self.UpdateDevice(36, 0, "0")

		# Periodic production | Időszakos termelés
		if 37 not in Devices:
			Domoticz.Device(Name=self.tl.t("Monthly solar production"), Unit=37, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			self.UpdateDevice(37, 0, "0")
		if 38 not in Devices:
			Domoticz.Device(Name=self.tl.t("Annual solar production"), Unit=38, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			self.UpdateDevice(38, 0, "0")



	def onStart(self):

		self.tl = TranslationLoader(Parameters["Language"])

		# Logging level | Naplózási szint beállítása
		try:
			debuglevel = int(Parameters["Mode6"])
		except ValueError:
			debuglevel = 0

		if debuglevel != 0:
			self.debug = True
			Domoticz.Debugging(debuglevel)
			DumpConfigToLog()
			self.loglevel = "Verbose"
		else:
			self.debug = False
			Domoticz.Debugging(0)
			self.loglevel = Parameters["Mode6"]

		# Status logging | Status naplózás támogatása
		try:
			Domoticz.Status("Solplanet Inverter plugin started | Solplanet Inverter plugin elindult")
		except Exception:
			self.statussupported = False

		self.createDevices()

		# Update cycle | Frissítési ciklus beállítása
		try:
			self.Frissitesiciklus = max(1, int(Parameters["Mode5"]))
		except (ValueError, TypeError):
			self.Frissitesiciklus = 1
			Domoticz.Error("Invalid update interval, using 1 minute | Érvénytelen frissítési időköz, alapértelmezett 1 perc")

		# Inverter identification | Inverter azonosítása
		self.findInverter()


	def onStop(self):

		Domoticz.Debugging(0)


	def onHeartbeat(self):

		self.now = datetime.now()
		if self.nextupdate <= self.now:
			self.nextupdate = self.now + timedelta(minutes=self.Frissitesiciklus)
			self.inverter_data = {}
			self.inverter_payload_invalid = False
			if not self.inverter_serial:
				self.findInverter()
			if self.inverter_serial:
				self.readInverter()
			if not self.inverter_data:
				self.inverterUnavailable()
			self.readMeter()
			self.readProductionHistory()

	def isNight(self):

		data = DomoticzAPI("type=command&param=getSunRiseSet")
		if data:
			try:
				now = datetime.now().time()
				return now < datetime.strptime(data["Sunrise"], "%H:%M").time() or now >= datetime.strptime(data["Sunset"], "%H:%M").time()
			except (KeyError, ValueError, TypeError) as e:
				Domoticz.Error("Invalid sunrise or sunset data | Érvénytelen napkelte vagy napnyugta adat: {}".format(e))
		return False

	def inverterUnavailable(self):

		if not getattr(self, "inverter_payload_invalid", False) and self.isNight():

			# Night standby, preserve counters | Éjszakai készenlét, számlálók megőrzése
			self.inverter_data = {"pac": 0}

			if 1 in Devices and len(Devices[1].sValue.split(";")) == 2:
				self.UpdateDevice(1, 0, "0;" + Devices[1].sValue.split(";")[1])

			# Reset instantaneous measurements | Pillanatnyi mérések nullázása
			for unit in sorted(set((6, 7, 12, 13, 14, 17, 18, 19, 20, 21, 36)) | self.unsupported_units):
				self.UpdateDevice(unit, 0, 0)

			# Preserve last known values | Utolsó ismert értékek megőrzése
			for unit in (2, 3, 4, 5, 8, 9, 10, 11, 15, 16, 22, 23, 24, 37, 38):
				if unit in Devices and unit not in self.unsupported_units:
					self.UpdateDevice(unit, Devices[unit].nValue, Devices[unit].sValue)

			self.UpdateDevice(25, 1, self.tl.t("Night standby"))

		else:

			# Communication error | Kommunikációs hiba
			self.inverter_data = {}

			for unit in list(range(1, 22)) + [36]:
				if unit in self.unsupported_units:
					self.UpdateDevice(unit, 0, 0)
				else:
					self.MarkTimeout(unit)

			self.UpdateDevice(25, 4, self.tl.t("Communication error"))

			Domoticz.Error("Unable to read inverter data | Az inverter adatai nem olvashatók")

	def findInverter(self):

		data = SolplanetAPI("getdev.cgi?device=2")

		if data and data.get("inv"):

			inverter = data["inv"][0]

			self.inverter_serial = inverter.get("isn", "").strip()
			self.inverter_model = inverter.get("model", "").strip()
			self.inverter_power = inverter.get("rate", 0)

			if self.inverter_serial:

				Domoticz.Log("Inverter detected | Felismert inverter: " + self.inverter_model)
				Domoticz.Log("Serial number | Sorozatszám: " + self.inverter_serial)
				Domoticz.Log("Rated power | Névleges teljesítmény: " + str(self.inverter_power) + " W")

				# Update inverter information | Inverter információk frissítése
				self.UpdateDevice(22, 0, self.inverter_model)
				self.UpdateDevice(23, 0, self.inverter_serial)
				self.UpdateDevice(24, 0, self.inverter_power)

				return True

		Domoticz.Debug("No inverter found | Nem található inverter")

		return False


	def readInverter(self):

		self.inverter_data = {}
		data = SolplanetAPI("getdevdata.cgi?device=2&sn=" + parse.quote(self.inverter_serial))
		if data is None:
			Domoticz.Debug("Unable to read inverter data | Az inverter adatai nem olvashatók")
			return
		self.WriteLog("Inverter data | Inverter adatok: " + json.dumps(data), "Verbose")
		try:
			# Validate essential values before writing | Az alapadatok ellenőrzése frissítés előtt
			pac = float(data["pac"])
			eto = float(data["eto"]) * 100
			etd = float(data["etd"]) / 10
			errorcode = int(data["err"])
			if not all(math.isfinite(value) for value in (pac, eto, etd)) or eto < 0 or etd < 0:
				raise ValueError("Invalid production values | Érvénytelen termelési értékek")
			values = {1: "{};{}".format(pac, eto), 2: etd}
			unsupported = set(self.unsupported_units)
			# Optional scalar measurements | Opcionális skaláris mérési adatok
			for unit, key, divisor in ((3, "tmp", 10), (4, "hto", 1), (5, "fac", 100), (6, "sac", 1), (7, "qac", 1), (8, "pf", 100)):
				if key in data and data[key] is not None:
					values[unit] = float(data[key]) / divisor
			# A short valid channel array confirms unused channels | Rövidebb érvényes tömb igazolja a nem használt csatornákat
			for key, units, divisor in (("vac", (9, 10, 11), 10), ("iac", (12, 13, 14), 10), ("vpv", (15, 16), 10), ("ipv", (17, 18), 100)):
				if key not in data or data[key] is None:
					for unit in units:
						if unit in unsupported:
							values[unit] = 0
					continue
				channels = data[key]
				if not isinstance(channels, list):
					raise ValueError("Invalid channel array | Érvénytelen csatornatömb: " + key)
				for index, unit in enumerate(units):
					if index < len(channels):
						values[unit] = float(channels[index]) / divisor
						unsupported.discard(unit)
					else:
						values[unit] = 0
						unsupported.add(unit)
			# MPPT and efficiency | MPPT és hatásfok
			for unit, voltage, current in ((19, 15, 17), (20, 16, 18)):
				if voltage in unsupported or current in unsupported:
					values[unit] = 0
					unsupported.add(unit)
				elif voltage in values and current in values:
					values[unit] = round(values[voltage] * values[current], 2)
					unsupported.discard(unit)
			if 19 in values and 20 in values:
				values[21] = round(values[19] + values[20], 2)
				values[36] = round(pac / values[21] * 100, 2) if values[21] > 0 else 0
			if not all(math.isfinite(value) for unit, value in values.items() if unit != 1):
				raise ValueError("Invalid numeric measurement | Érvénytelen numerikus mérés")
			self.unsupported_units = unsupported
			for unit in list(range(1, 22)) + [36]:
				if unit in values:
					self.UpdateDevice(unit, 0, values[unit])
				else:
					self.MarkTimeout(unit)
			if errorcode == 0:
				self.UpdateDevice(25, 1, self.tl.t("No error"))
			else:
				self.UpdateDevice(25, 4, self.tl.t("Inverter error code") + ": " + str(errorcode))
			self.inverter_data = data
		except (KeyError, ValueError, TypeError, IndexError, OverflowError) as e:
			self.inverter_payload_invalid = True
			Domoticz.Error("Invalid inverter data | Érvénytelen inverter adatok: {}".format(e))

	def powerWatts(self, value):

		match = re.fullmatch(r"\s*([+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+))\s*(w|watts?|kw|kilowatts?)\s*", str(value), re.IGNORECASE)
		if not match:
			raise ValueError("Invalid power unit | Érvénytelen teljesítményegység: " + str(value))
		power = float(match.group(1).replace(",", "."))
		power = power * 1000 if match.group(2).lower().startswith("k") else power
		if not math.isfinite(power):
			raise ValueError("Invalid power | Érvénytelen teljesítmény")
		return power

	def energyKWh(self, value):

		match = re.fullmatch(r"\s*([+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+))\s*(kwh|wh)?\s*", str(value), re.IGNORECASE)
		if not match:
			raise ValueError("Invalid energy value | Érvénytelen energiaérték: " + str(value))
		energy = float(match.group(1).replace(",", "."))
		if not math.isfinite(energy) or energy < 0:
			raise ValueError("Invalid energy | Érvénytelen energia")
		return energy / 1000 if (match.group(2) or "").lower() == "wh" else energy

	def readExternalDevices(self):

		self.additional_power = 0
		self.external_valid = True
		meter = None
		meter_count = 0
		seen = set()
		own = {int(device.ID) for device in Devices.values()}
		for item in Parameters.get("Mode3", "").split(","):
			item = item.strip()
			if not item:
				continue
			try:
				idx = int(item)
				if idx <= 0:
					raise ValueError("IDX")
				if idx in seen or idx in own:
					continue
				seen.add(idx)
				data = DomoticzAPI("type=command&param=getdevices&rid=" + str(idx))
				if not data or not data.get("result"):
					raise ValueError("Device unavailable | Az eszköz nem elérhető")
				device = data["result"][0]
				if any(str(device.get(key, False)).lower() in ("true", "1") for key in ("HaveTimeout", "HardwareDisabled")):
					raise ValueError("Device timed out or disabled | Eszköz időtúllépés vagy letiltás")
				if all(key in device for key in ("Usage", "UsageDeliv", "Counter", "CounterDeliv")):
					meter_count += 1
					if meter_count > 1:
						raise ValueError("Multiple P1 meters | Több P1 mérő")
					meter = {"pac": self.powerWatts(device["Usage"]) - self.powerWatts(device["UsageDeliv"]), "import_power": max(0, self.powerWatts(device["Usage"])), "export_power": max(0, self.powerWatts(device["UsageDeliv"])), "iet": self.energyKWh(device["Counter"]) * 10, "oet": self.energyKWh(device["CounterDeliv"]) * 10, "itd": self.energyKWh(device["CounterToday"]) * 100 if "CounterToday" in device else None, "otd": self.energyKWh(device["CounterDelivToday"]) * 100 if "CounterDelivToday" in device else None}
				elif "Usage" in device and ("CounterToday" in device or "Counter" in device) and "UsageDeliv" not in device and "CounterDeliv" not in device:
					self.additional_power += max(0, self.powerWatts(device["Usage"]))
				else:
					raise ValueError("Unsupported device fields | Nem támogatott eszközmezők")
			except (ValueError, KeyError, TypeError, IndexError, OverflowError) as e:
				self.external_valid = False
				Domoticz.Error("External IDX {} | Külső IDX {}: {}".format(item, item, e))
		return meter if meter_count <= 1 else None

	def readProductionHistory(self):

		# Own inverter history only | Kizárólag a saját inverter történeti adatai
		if not self.inverter_data or 1 not in Devices or 2 not in Devices:
			for unit in (37, 38):
				self.MarkTimeout(unit)
			return
		today = datetime.now().date()
		data = DomoticzAPI("type=command&param=graph&sensor=counter&idx={}&range=year&actyear={}".format(Devices[1].ID, today.year))
		if data is None:
			for unit in (37, 38):
				self.MarkTimeout(unit)
			return
		try:
			daily = {}
			for row in data.get("result", []):
				day = datetime.strptime(row["d"], "%Y-%m-%d").date()
				if day.year == today.year and day <= today:
					daily[day] = self.energyKWh(row["v"] if "v" in row else row["v1"])
			# Replace today's graph value when measured | A mai történeti érték felülírása mért adattal
			if "etd" in self.inverter_data:
				daily[today] = float(self.inverter_data["etd"]) / 10
			else:
				# At night the last daily value is valid only on the same date | Éjjel a napi érték csak azonos dátumnál érvényes
				last = datetime.strptime(Devices[2].LastUpdate[:10], "%Y-%m-%d").date()
				if last == today and not getattr(Devices[2], "TimedOut", 0):
					daily[today] = self.energyKWh(Devices[2].sValue)
				else:
					self.UpdateDevice(2, 0, daily.get(today, 0))
			self.UpdateDevice(37, 0, round(sum(value for day, value in daily.items() if day.month == today.month), 3))
			self.UpdateDevice(38, 0, round(sum(daily.values()), 3))
		except (KeyError, ValueError, TypeError, AttributeError) as e:
			for unit in (37, 38):
				self.MarkTimeout(unit)
			Domoticz.Error("Invalid production history | Érvénytelen termelési előzmények: {}".format(e))

	def readMeter(self):

		self.meter_data = {}

		# Select meter independently from additional inverters | A mérő kiválasztása a további inverterektől függetlenül
		data = self.readExternalDevices()
		if data is None and self.external_valid and self.inverter_serial:
			data = SolplanetAPI("getdevdata.cgi?device=3&sn=" + parse.quote(self.inverter_serial))

		if data is not None and "enb" in data and not data["enb"] and all(str(data.get(key, 0)) in ("0", "0.0") for key in ("pac", "iet", "oet", "itd", "otd")):
			for unit in (26, 27):
				if unit in Devices and Devices[unit].sValue.split(";")[-1] not in ("0", "0.0"):
					self.MarkTimeout(unit)
				else:
					self.UpdateDevice(unit, 0, "0;0")
			for unit in (28, 29, 30, 31, 32, 33, 34, 35):
				if unit >= 32 and Parameters.get("Mode4", "No") == "Yes":
					self.MarkTimeout(unit)
				else:
					self.UpdateDevice(unit, 0, 0)
			return

		if data is not None:

			self.WriteLog("Meter data | Fogyasztásmérő adatok: " + json.dumps(data), "Verbose")

			try:

				# Grid power (W) | Hálózati teljesítmény (W)
				pac = float(data["pac"])

				import_power = data.get("import_power", max(0, pac))
				export_power = data.get("export_power", max(0, -pac))

				# Total energy (Wh) | Összes energia (Wh)
				iet = float(data["iet"]) * 100
				oet = float(data["oet"]) * 100
				itd = float(data["itd"]) / 100 if data.get("itd") is not None else None
				otd = float(data["otd"]) / 100 if data.get("otd") is not None else None
				if not all(math.isfinite(value) and value >= 0 for value in (import_power, export_power, iet, oet, itd, otd) if value is not None) or not math.isfinite(pac):
					raise ValueError("Invalid meter values | Érvénytelen mérőértékek")

				self.UpdateDevice(26, 0, "{};{}".format(import_power, iet))
				self.UpdateDevice(27, 0, "{};{}".format(export_power, oet))

				# Daily energy (kWh) | Napi energia (kWh)
				if data.get("itd") is not None:
					self.UpdateDevice(28, 0, itd)
				else:
					self.MarkTimeout(28)
				if data.get("otd") is not None:
					self.UpdateDevice(29, 0, otd)
				else:
					self.MarkTimeout(29)

				# Instantaneous grid power (kW) | Pillanatnyi hálózati teljesítmény (kW)
				self.UpdateDevice(30, 0, round(import_power / 1000, 3))
				self.UpdateDevice(31, 0, round(export_power / 1000, 3))

				self.meter_data = data

				# Calculated energy measurements | Számított energetikai adatok
				self.calculateEnergy()

			except (KeyError, ValueError, TypeError) as e:

				for unit in range(26, 36):
					self.MarkTimeout(unit)
				Domoticz.Error("Invalid meter data | Érvénytelen fogyasztásmérő adatok: {}".format(e))

		else:

			night = self.isNight()

			# Grid measurements unavailable | Hálózati mérési adatok nem elérhetők
			for unit in range(26, 33):
				self.MarkTimeout(unit)

			# Night standby without solar production or battery storage | Éjszakai készenlét napelemes termelés és akkumulátoros tárolás nélkül
			if night and self.inverter_data and self.inverter_data.get("pac") == 0 and self.additional_power == 0 and self.external_valid and Parameters.get("Mode4", "No") != "Yes":
				for unit in (33, 34, 35):
					self.UpdateDevice(unit, 0, 0)
			else:
				for unit in (33, 34, 35):
					self.MarkTimeout(unit)

			# Communication error logging | Kommunikációs hibák naplózása
			if not self.external_valid or not night:
				Domoticz.Error("Unable to read meter data | A fogyasztásmérő adatai nem olvashatók")

	def calculateEnergy(self):

		if not self.inverter_data or not self.meter_data or not self.external_valid or Parameters.get("Mode4", "No") == "Yes":
			for unit in (32, 33, 34, 35):
				self.MarkTimeout(unit)
			return

		# Solar production (W) | Napelemes termelés (W)
		production = max(0, float(self.inverter_data["pac"])) + self.additional_power

		# Grid power (W) | Hálózati teljesítmény (W)
		pac = float(self.meter_data["pac"])

		import_power = self.meter_data.get("import_power", max(0, pac))
		export_power = self.meter_data.get("export_power", max(0, -pac))

		# Instantaneous consumption (W) | Pillanatnyi fogyasztás (W)
		consumption = max(0, production + import_power - export_power)

		# Instantaneous self-consumption (W) | Pillanatnyi saját felhasználás (W)
		self_consumption = max(0, production - export_power)

		# Self-consumption ratio (%) | Saját felhasználás aránya (%)
		self_consumption_ratio = 0

		if production > 0:
			self_consumption_ratio = min(100, self_consumption / production * 100)

		# Self-sufficiency ratio (%) | Önellátottság aránya (%)
		self_sufficiency_ratio = 0

		if consumption > 0:
			self_sufficiency_ratio = min(100, self_consumption / consumption * 100)

		# Update devices | Eszközök frissítése
		self.UpdateDevice(32, 0, round(consumption / 1000, 3))
		self.UpdateDevice(33, 0, round(self_consumption / 1000, 3))
		self.UpdateDevice(34, 0, round(self_consumption_ratio, 1))
		self.UpdateDevice(35, 0, round(self_sufficiency_ratio, 1))


	def UpdateDevice(self, Unit, nValue, sValue):

		if Unit not in Devices:
			return
		Domoticz.Debug("Update Unit: " + str(Unit) + " | nValue: " + str(nValue) + " | sValue: " + str(sValue) + " (" + Devices[Unit].Name + ")")

		Devices[Unit].Update(nValue=nValue, sValue=str(sValue), TimedOut=0)


	def MarkTimeout(self, unit):

		if unit in Devices and not getattr(Devices[unit], "TimedOut", 0):
			Devices[unit].Update(nValue=Devices[unit].nValue, sValue=Devices[unit].sValue, TimedOut=1)

	def WriteLog(self, message, level="Normal"):

		if (self.loglevel == "Verbose" and level == "Verbose") or level == "Status":

			if self.statussupported:
				Domoticz.Status(message)
			else:
				Domoticz.Log(message)

		elif level == "Normal":

			Domoticz.Log(message)


	def addfavorite(self, deviceidx):

		idx = deviceidx
		DomoticzAPI("idx={}&isfavorite=1&param=makefavorite&type=command".format(idx))


	def removefavorite(self, deviceidx):

		idx = deviceidx
		DomoticzAPI("idx={}&isfavorite=0&param=makefavorite&type=command".format(idx))


global _plugin
_plugin = BasePlugin()


def onStart():
	global _plugin
	_plugin.onStart()


def onStop():
	global _plugin
	_plugin.onStop()


def onHeartbeat():
	global _plugin
	_plugin.onHeartbeat()


# Plugin utility functions ---------------------------------------------------

def DomoticzAPI(APICall):

	resultJson = None
	url = "http://{}:{}/json.htm?{}".format(Parameters["Address"], Parameters["Port"], parse.quote(APICall, safe="&="))
	Domoticz.Debug("Calling Domoticz API | Domoticz API hívása: {}".format(url))
	try:
		req = request.Request(url)
		if Parameters["Username"] != "":
			Domoticz.Debug("Adding authentication for user | Hitelesítés hozzáadása a felhasználóhoz: {}".format(Parameters["Username"]))
			credentials = ('%s:%s' % (Parameters["Username"], Parameters["Password"]))
			encoded_credentials = base64.b64encode(credentials.encode('utf-8'))
			req.add_header('Authorization', 'Basic %s' % encoded_credentials.decode("ascii"))

		response = request.urlopen(req, timeout=5)
		if response.status == 200:
			resultJson = json.loads(response.read().decode('utf-8'))
			if resultJson["status"] != "OK":
				Domoticz.Error("Domoticz API returned an error | A Domoticz API hibát adott vissza, állapot = {}".format(resultJson["status"]))
				resultJson = None
		else:
			Domoticz.Error("Domoticz API HTTP error | Domoticz API HTTP-hiba = {}".format(response.status))
	except:
		Domoticz.Error("Error calling '{}' | Hiba a(z) '{}' hívásakor".format(url, url))
	return resultJson


def SolplanetAPI(APICall):

	resultJson = None

	url = "http://{}:{}/{}".format(Parameters["Mode1"], Parameters["Mode2"], APICall)

	Domoticz.Debug("Calling Solplanet API: {}".format(url))

	try:

		req = request.Request(url)

		with request.urlopen(req, timeout=5) as response:

			if response.status == 200:

				resultJson = json.loads(response.read().decode("utf-8"))

				if not isinstance(resultJson, dict):
					Domoticz.Error("Solplanet API: Invalid JSON response | Érvénytelen JSON válasz")
					resultJson = None

			else:

				Domoticz.Error("Solplanet API: HTTP error = {}".format(response.status))

	except Exception as e:

		Domoticz.Debug("Error calling '{}' | Hiba a(z) '{}' hívásakor: {}".format(url, url, e))

	return resultJson


# Generic helper functions ---------------------------------------------------


def DumpConfigToLog():

	for x in Parameters:

		if Parameters[x] != "" and x != "Password":

			Domoticz.Debug("'" + x + "':'" + str(Parameters[x]) + "'")

	Domoticz.Debug("Device count: " + str(len(Devices)))

	for x in Devices:

		Domoticz.Debug("Device:" + str(x) + " - " + str(Devices[x]))
		Domoticz.Debug("Device ID:'" + str(Devices[x].ID) + "'")
		Domoticz.Debug("Device Name:'" + Devices[x].Name + "'")
		Domoticz.Debug("Device nValue:" + str(Devices[x].nValue))
		Domoticz.Debug("Device sValue:'" + Devices[x].sValue + "'")
		Domoticz.Debug("Device LastLevel:" + str(Devices[x].LastLevel))

	return
