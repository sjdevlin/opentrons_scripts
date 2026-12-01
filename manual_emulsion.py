from opentrons import protocol_api

metadata = {
    "protocolName": "Temp Module Slot 3: 60C hold then cool to 30C",
    "author": "s. devlin",
    "apiLevel": "2.27",
}

def run(protocol: protocol_api.ProtocolContext) -> None:
    # Load Temperature Module in deck slot 3 (bay 3)
    temp_mod = protocol.load_module("temperature module", location="3")

    # Optional but nice: let the run log show what’s happening
    protocol.comment("Ramping to 60°C...")
    temp_mod.set_temperature(60)

    protocol.comment("Holding at 60°C for 20 minutes...")
    protocol.delay(minutes=20)

    # Cool down gradually: 1°C per minute from 60 -> 30 (30 steps)
    protocol.comment("Cooling to 30°C at 1°C per minute...")
    for setpoint in range(59, 29, -1):  # 59, 58, ... 30
        temp_mod.set_temperature(setpoint)
        protocol.delay(minutes=1)

    protocol.comment("Done. Deactivating temperature module.")
    temp_mod.deactivate()
