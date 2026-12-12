"""
Solplanet Inverter python plugin for Domoticz
Author: szelessav,
Version: 0.1.0 (2026-12-09) - see history.txt for versions history
"""
"""
<plugin key="Solplanet_inverter" name="Solplanet Inverter" author="szelessav" version="0.1.0">
	<description>
		<h2>Solplanet Inverter</h2><br/>
		Monitoring Solplanet inverters using the local HTTP API without cloud services.<br/>
		Solplanet inverterek monitorozása helyi HTTP API használatával, felhőszolgáltatás nélkül.
		<br/><br/>
		The plugin automatically identifies the inverter and retrieves production and electrical measurement data.<br/>
		A plugin automatikusan azonosítja az invertert, és lekérdezi a termelési és villamos mérési adatokat.
		<br/><br/>
		External energy meter data is also supported.<br/>
		A külső fogyasztásmérő adatainak kezelése is támogatott.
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
		<param field="Mode3" label="Alternative P1 Smart Meter IDX / Alternatív P1 okosmérő IDX" width="60px" required="false" default=""/>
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

class deviceparam:

	def __init__(self, unit, nvalue, svalue):
		self.unit = unit
		self.nvalue = nvalue
		self.svalue = svalue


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

		return


	def onStart(self):

		self.tl = TranslationLoader(Parameters["Language"])

		# Naplózási szint beállítása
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

		# Status naplózás támogatása
		try:
			Domoticz.Status("Solplanet Inverter plugin started")
		except Exception:
			self.statussupported = False

		devicecreated = []

		# Solar production | Napelemes termelés
		if 1 not in Devices:
			Domoticz.Device(Name=self.tl.t("Solar production"), Unit=1, Type=243, Subtype=29, Switchtype=4, Used=1).Create()
			devicecreated.append(deviceparam(1, 0, "0;0"))
			self.addfavorite(Devices[1].ID)
		if 2 not in Devices:
			Domoticz.Device(Name=self.tl.t("Daily solar production"), Unit=2, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			devicecreated.append(deviceparam(2, 0, "0"))

		# Inverter measurements | Inverter mérési adatok
		if 3 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter temperature"), Unit=3, TypeName="Temperature", Used=1).Create()
			devicecreated.append(deviceparam(3, 0, "0"))
		if 4 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter operating hours"), Unit=4, Type=243, Subtype=31, Options={"Custom": "1;h"}, Used=1).Create()
			devicecreated.append(deviceparam(4, 0, "0"))
		if 5 not in Devices:
			Domoticz.Device(Name=self.tl.t("Network frequency"), Unit=5, Type=243, Subtype=31, Options={"Custom": "1;Hz"}, Used=1).Create()
			devicecreated.append(deviceparam(5, 0, "0"))
		if 6 not in Devices:
			Domoticz.Device(Name=self.tl.t("Apparent power"), Unit=6, Type=243, Subtype=31, Options={"Custom": "1;VA"}, Used=1).Create()
			devicecreated.append(deviceparam(6, 0, "0"))
		if 7 not in Devices:
			Domoticz.Device(Name=self.tl.t("Reactive power"), Unit=7, Type=243, Subtype=31, Options={"Custom": "1;var"}, Used=1).Create()
			devicecreated.append(deviceparam(7, 0, "0"))
		if 8 not in Devices:
			Domoticz.Device(Name=self.tl.t("Power factor"), Unit=8, Type=243, Subtype=31, Options={"Custom": "1;cos φ"}, Used=1).Create()
			devicecreated.append(deviceparam(8, 0, "0"))

		# AC phase voltage (V) | AC fázisfeszültség (V)
		if 9 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L1"), Unit=9, Type=243, Subtype=8, Used=1).Create()
			devicecreated.append(deviceparam(9, 0, "0"))
		if 10 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L2"), Unit=10, Type=243, Subtype=8, Used=1).Create()
			devicecreated.append(deviceparam(10, 0, "0"))
		if 11 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L3"), Unit=11, Type=243, Subtype=8, Used=1).Create()
			devicecreated.append(deviceparam(11, 0, "0"))

		# AC phase current (A) | AC fázisáramerősség (A)
		if 12 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L1"), Unit=12, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(12, 0, "0"))
		if 13 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L2"), Unit=13, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(13, 0, "0"))
		if 14 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L3"), Unit=14, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(14, 0, "0"))

		# MPPT voltage (V) | MPPT feszültség (V)
		if 15 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 1 voltage"), Unit=15, Type=243, Subtype=8, Used=1).Create()
			devicecreated.append(deviceparam(15, 0, "0"))
		if 16 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 voltage"), Unit=16, Type=243, Subtype=8, Used=1).Create()
			devicecreated.append(deviceparam(16, 0, "0"))

		# MPPT current (A) | MPPT áramerősség (A)
		if 17 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 1 current"), Unit=17, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(17, 0, "0"))
		if 18 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 current"), Unit=18, Type=243, Subtype=23, Used=1).Create()
			devicecreated.append(deviceparam(18, 0, "0"))

		# MPPT power (W) | MPPT teljesítmény (W)
		if 19 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 1 power"), Unit=19, Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			devicecreated.append(deviceparam(19, 0, "0"))
		if 20 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 power"), Unit=20, Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			devicecreated.append(deviceparam(20, 0, "0"))
		if 21 not in Devices:
			Domoticz.Device(Name=self.tl.t("Total DC power"), Unit=21, Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			devicecreated.append(deviceparam(21, 0, "0"))

		# Inverter information | Inverter információk
		if 22 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter model"), Unit=22, Type=243, Subtype=19, Used=1).Create()
			devicecreated.append(deviceparam(22, 0, "-"))
		if 23 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter serial number"), Unit=23, Type=243, Subtype=19, Used=1).Create()
			devicecreated.append(deviceparam(23, 0, "-"))
		if 24 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter rated power"), Unit=24, Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			devicecreated.append(deviceparam(24, 0, "0"))
		if 25 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter status"), Unit=25, Type=243, Subtype=22, Used=1).Create()
			devicecreated.append(deviceparam(25, 0, "-"))
			self.addfavorite(Devices[25].ID)

		# External energy meter | Külső fogyasztásmérő
		if 26 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid import"), Unit=26, Type=243, Subtype=29, Switchtype=0, Used=1).Create()
			devicecreated.append(deviceparam(26, 0, "0;0"))
		if 27 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid export"), Unit=27, Type=243, Subtype=29, Switchtype=4, Used=1).Create()
			devicecreated.append(deviceparam(27, 0, "0;0"))
			self.addfavorite(Devices[27].ID)
		if 28 not in Devices:
			Domoticz.Device(Name=self.tl.t("Daily grid import"), Unit=28, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			devicecreated.append(deviceparam(28, 0, "0"))
		if 29 not in Devices:
			Domoticz.Device(Name=self.tl.t("Daily grid export"), Unit=29, Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			devicecreated.append(deviceparam(29, 0, "0"))
		if 30 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid import power"), Unit=30, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(30, 0, "0"))
		if 31 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid export power"), Unit=31, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(31, 0, "0"))

		# Calculated energy measurements | Számított energetikai adatok
		if 32 not in Devices:
			Domoticz.Device(Name=self.tl.t("Instantaneous consumption"), Unit=32, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(32, 0, "0"))
		if 33 not in Devices:
			Domoticz.Device(Name=self.tl.t("Instantaneous self-consumption"), Unit=33, Type=243, Subtype=31, Options={"Custom": "1;kW"}, Used=1).Create()
			devicecreated.append(deviceparam(33, 0, "0"))
		if 34 not in Devices:
			Domoticz.Device(Name=self.tl.t("Self-consumption ratio"), Unit=34, Type=243, Subtype=31, Options={"Custom": "1;%"}, Used=1).Create()
			devicecreated.append(deviceparam(34, 0, "0"))
			self.addfavorite(Devices[34].ID)
		if 35 not in Devices:
			Domoticz.Device(Name=self.tl.t("Self-sufficiency ratio"), Unit=35, Type=243, Subtype=31, Options={"Custom": "1;%"}, Used=1).Create()
			devicecreated.append(deviceparam(35, 0, "0"))
			self.addfavorite(Devices[35].ID)

		# Inverter efficiency | Inverter hatásfoka
		if 36 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter efficiency"), Unit=36, Type=243, Subtype=31, Options={"Custom": "1;%"}, Used=1).Create()
			devicecreated.append(deviceparam(36, 0, "0"))

		# Initialize newly created devices | Új eszközök inicializálása
		for device in devicecreated:
			Devices[device.unit].Update(nValue=device.nvalue, sValue=device.svalue)

		# Frissítési ciklus beállítása
		try:
			self.Frissitesiciklus = max(1, int(Parameters["Mode5"]))
		except (ValueError, TypeError):
			self.Frissitesiciklus = 1
			Domoticz.Error("Invalid update interval, using 1 minute | Érvénytelen frissítési időköz, alapértelmezett 1 perc")

		# Inverter azonosítása
		self.findInverter()


	def onStop(self):

		Domoticz.Debugging(0)


	def onHeartbeat(self):

		self.now = datetime.now()

		if self.nextupdate <= self.now:

			self.nextupdate = self.now + timedelta(minutes=self.Frissitesiciklus)

			self.inverter_data = {}

			if not self.inverter_serial:
				self.findInverter()

			if self.inverter_serial:
				self.readInverter()

			# Handle unavailable inverter | Nem elérhető inverter kezelése
			if not self.inverter_data:
				self.inverterUnavailable()

			# Read meter independently | Fogyasztásmérő független lekérdezése
			if Parameters["Mode3"].strip() or self.inverter_serial:
				self.readMeter()


	def isNight(self):

		data = DomoticzAPI("type=command&param=getSunRiseSet")

		if not data:
			return False

		try:

			now = datetime.now().time()

			sunrise = datetime.strptime(data["Sunrise"], "%H:%M").time()
			sunset = datetime.strptime(data["Sunset"], "%H:%M").time()

			return now < sunrise or now >= sunset

		except (KeyError, ValueError, TypeError) as e:

			Domoticz.Error("Invalid sunrise or sunset data | Érvénytelen napkelte vagy napnyugta adat: {}".format(e))

		return False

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

	def inverterUnavailable(self):

		if self.isNight():

			# Night standby | Éjszakai készenlét
			self.inverter_data = {"pac": 0}

			# Preserve cumulative energy | Kumulált energia megőrzése
			energy = Devices[1].sValue.split(";")[1]

			self.UpdateDevice(1, 0, "0;" + energy)

			# Reset instantaneous measurements | Pillanatnyi mérések nullázása
			for unit in (6, 7, 12, 13, 14, 17, 18, 19, 20, 21, 36):
				self.UpdateDevice(unit, 0, 0)

			self.UpdateDevice(25, 1, self.tl.t("Night standby"))

		else:

			# Daytime communication error | Nappali kommunikációs hiba
			self.inverter_data = {}

			self.UpdateDevice(25, 4, self.tl.t("Communication error"))

			Domoticz.Error("Unable to read inverter data | Az inverter adatai nem olvashatók")


	def readInverter(self):

		self.inverter_data = {}

		data = SolplanetAPI("getdevdata.cgi?device=2&sn=" + parse.quote(self.inverter_serial))

		if data is not None:

			self.WriteLog("Inverter data | Inverter adatok: " + json.dumps(data), "Verbose")

			try:

				# Solar production | Napelemes termelés
				pac = float(data["pac"])
				eto = float(data["eto"]) * 100
				etd = float(data["etd"]) / 10

				self.UpdateDevice(1, 0, "{};{}".format(pac, eto))
				self.UpdateDevice(2, 0, etd)

				# Inverter measurements | Inverter mérési adatok
				self.UpdateDevice(3, 0, float(data["tmp"]) / 10)
				self.UpdateDevice(4, 0, data["hto"])
				self.UpdateDevice(5, 0, float(data["fac"]) / 100)
				self.UpdateDevice(6, 0, data["sac"])
				self.UpdateDevice(7, 0, data["qac"])
				self.UpdateDevice(8, 0, float(data["pf"]) / 100)

				# AC phase voltage (V) | AC fázisfeszültség (V)
				vac = data.get("vac", [])

				self.UpdateDevice(9, 0, float(vac[0]) / 10 if len(vac) > 0 else 0)
				self.UpdateDevice(10, 0, float(vac[1]) / 10 if len(vac) > 1 else 0)
				self.UpdateDevice(11, 0, float(vac[2]) / 10 if len(vac) > 2 else 0)

				# AC phase current (A) | AC fázisáramerősség (A)
				iac = data.get("iac", [])

				self.UpdateDevice(12, 0, float(iac[0]) / 10 if len(iac) > 0 else 0)
				self.UpdateDevice(13, 0, float(iac[1]) / 10 if len(iac) > 1 else 0)
				self.UpdateDevice(14, 0, float(iac[2]) / 10 if len(iac) > 2 else 0)

				# MPPT voltage (V) | MPPT feszültség (V)
				vpv = data.get("vpv", [])

				vpv1 = float(vpv[0]) / 10 if len(vpv) > 0 else 0
				vpv2 = float(vpv[1]) / 10 if len(vpv) > 1 else 0

				self.UpdateDevice(15, 0, vpv1)
				self.UpdateDevice(16, 0, vpv2)

				# MPPT current (A) | MPPT áramerősség (A)
				ipv = data.get("ipv", [])

				ipv1 = float(ipv[0]) / 100 if len(ipv) > 0 else 0
				ipv2 = float(ipv[1]) / 100 if len(ipv) > 1 else 0

				self.UpdateDevice(17, 0, ipv1)
				self.UpdateDevice(18, 0, ipv2)

				# MPPT power (W) | MPPT teljesítmény (W)
				ppv1 = round(vpv1 * ipv1, 2)
				ppv2 = round(vpv2 * ipv2, 2)
				ppvtotal = round(ppv1 + ppv2, 2)

				self.UpdateDevice(19, 0, ppv1)
				self.UpdateDevice(20, 0, ppv2)
				self.UpdateDevice(21, 0, ppvtotal)

				# Inverter efficiency (%) | Inverter hatásfoka (%)
				efficiency = 0

				if ppvtotal > 0:
					efficiency = round(pac / ppvtotal * 100, 2)

				self.UpdateDevice(36, 0, efficiency)

				# Inverter error code | Inverter hibakód
				errorcode = int(data["err"])

				if errorcode == 0:
					self.UpdateDevice(25, 1, self.tl.t("No error"))
				else:
					self.UpdateDevice(25, 4, self.tl.t("Inverter error code") + ": " + str(errorcode))

				self.inverter_data = data

			except (KeyError, ValueError, TypeError, IndexError) as e:

				Domoticz.Error("Invalid inverter data | Érvénytelen inverter adatok: {}".format(e))

		else:

			Domoticz.Debug("Unable to read inverter data | Az inverter adatai nem olvashatók")


	def readP1Meter(self):

		idx = Parameters["Mode3"].strip()

		data = DomoticzAPI("type=command&param=getdevices&rid=" + idx)

		if not data or not data.get("result"):

			Domoticz.Error("Unable to read P1 meter | A P1 mérő adatai nem olvashatók")
			return None

		device = data["result"][0]

		# Check device type | Eszköztípus ellenőrzése
		if device.get("Type") != "P1 Smart Meter" or device.get("SubType") != "Energy":

			Domoticz.Error("Invalid P1 meter device type | Érvénytelen P1 mérő eszköztípus: " + idx)
			return None

		# Check device availability | Eszköz elérhetőségének ellenőrzése
		if device.get("HaveTimeout") or device.get("HardwareDisabled"):

			Domoticz.Error("P1 meter unavailable | A P1 mérő nem elérhető: " + idx)
			return None

		try:

			import_power = float(device["Usage"].split()[0])
			export_power = float(device["UsageDeliv"].split()[0])

			total_import = float(device["Counter"])
			total_export = float(device["CounterDeliv"])

			daily_import = float(device["CounterToday"].split()[0])
			daily_export = float(device["CounterDelivToday"].split()[0])

			# Convert to Solplanet data format | Átalakítás Solplanet adatformátumra
			meterdata = {
				"pac": import_power - export_power,
				"iet": total_import * 10,
				"oet": total_export * 10,
				"itd": daily_import * 100,
				"otd": daily_export * 100
			}

			self.WriteLog("P1 meter data | P1 mérő adatai: " + json.dumps(meterdata), "Verbose")

			return meterdata

		except (KeyError, ValueError, TypeError, IndexError) as e:

			Domoticz.Error("Invalid P1 meter data | Érvénytelen P1 mérő adatok: {}".format(e))

		return None

	def readMeter(self):

		self.meter_data = {}

		# Select energy meter source | Fogyasztásmérő adatforrásának kiválasztása
		if Parameters["Mode3"].strip():
			data = self.readP1Meter()
		else:
			data = SolplanetAPI("getdevdata.cgi?device=3&sn=" + parse.quote(self.inverter_serial))

		if data is not None:

			self.WriteLog("Meter data | Fogyasztásmérő adatok: " + json.dumps(data), "Verbose")

			try:

				# Grid power (W) | Hálózati teljesítmény (W)
				pac = float(data["pac"])

				import_power = max(0, pac)
				export_power = max(0, -pac)

				# Total energy (Wh) | Összes energia (Wh)
				iet = float(data["iet"]) * 100
				oet = float(data["oet"]) * 100

				self.UpdateDevice(26, 0, "{};{}".format(import_power, iet))
				self.UpdateDevice(27, 0, "{};{}".format(export_power, oet))

				# Daily energy (kWh) | Napi energia (kWh)
				itd = float(data["itd"]) / 100
				otd = float(data["otd"]) / 100

				self.UpdateDevice(28, 0, itd)
				self.UpdateDevice(29, 0, otd)

				# Instantaneous grid power (kW) | Pillanatnyi hálózati teljesítmény (kW)
				self.UpdateDevice(30, 0, round(import_power / 1000, 3))
				self.UpdateDevice(31, 0, round(export_power / 1000, 3))

				self.meter_data = data

				# Calculated energy measurements | Számított energetikai adatok
				self.calculateEnergy()

			except (KeyError, ValueError, TypeError) as e:

				Domoticz.Error("Invalid meter data | Érvénytelen fogyasztásmérő adatok: {}".format(e))

		else:

			if Parameters["Mode3"].strip() or not self.isNight():

				Domoticz.Error("Unable to read meter data | A fogyasztásmérő adatai nem olvashatók")

	def calculateEnergy(self):

		if not self.inverter_data or not self.meter_data:
			return

		# No external meter data | Nincs külső fogyasztásmérő adat
		if not any(float(self.meter_data.get(key, 0)) != 0 for key in ("pac", "iet", "oet", "itd", "otd")):

			for unit in (32, 33, 34, 35):
				self.UpdateDevice(unit, 0, 0)

			return

		# Solar production (W) | Napelemes termelés (W)
		production = max(0, float(self.inverter_data["pac"]))

		# Grid power (W) | Hálózati teljesítmény (W)
		pac = float(self.meter_data["pac"])

		import_power = max(0, pac)
		export_power = max(0, -pac)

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

		Domoticz.Debug("Update Unit: " + str(Unit) + " | nValue: " + str(nValue) + " | sValue: " + str(sValue) + " (" + Devices[Unit].Name + ")")

		Devices[Unit].Update(nValue=nValue, sValue=str(sValue))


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

		Domoticz.Debug("Error calling '{}' | {}".format(url, e))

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