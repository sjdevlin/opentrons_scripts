"""Auto-generated Opentrons protocol for Experiment {self.experiment.id}
    Plate labware: {self.plate.opentrons_name}
    """
from opentrons import protocol_api

metadata = {"apiLevel": "2.14"}

# user-config from DB
HOLD_TEMP_C = 65
HOLD_DURATION = 20


def run(protocol: protocol_api.ProtocolContext):
    # Load modules
    temperature_module = protocol.load_module("temperatureModuleV1", "10")

    # Load labware
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes = HOLD_DURATION)
