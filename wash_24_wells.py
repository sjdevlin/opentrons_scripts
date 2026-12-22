"""OT-2 plate wash. Start with 1.4 mL in C1 and an empty 15 mL Falcon
in rack A1. At each pause restore C1 to 1.4 mL with preheated liquid.
Use one P300 tip for all wells. Verify custom labware offsets before running.
"""
from opentrons import protocol_api

metadata = {"apiLevel": "2.20", "protocolName": "50 C wash of 24 wells"}


def run(protocol: protocol_api.ProtocolContext):
    plate = protocol.load_labware("custom_24_wellplate_100ul", "1")
    tips = protocol.load_labware("opentrons_96_tiprack_300ul", "2")
    heater = protocol.load_module("temperatureModuleV1", "3")
    block = heater.load_labware("custom_15_reservoir_3000ul")
    rack = protocol.load_labware(
        "opentrons_10_tuberack_falcon_4x50ml_6x15ml_conical", "4"
    )
    pipette = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tips])
    pipette.flow_rate.aspirate = 50
    pipette.flow_rate.dispense = 50
    source = block["C1"].bottom(1)
    waste = rack["A1"].top(-10)

    heater.set_temperature(50)
    protocol.delay(minutes=5)

    pipette.pick_up_tip()
    for index, well in enumerate(plate.wells()):
        if index in (8, 16):
            protocol.home()
            protocol.pause(
                f"{index} wells complete. Restore C1 to 1.4 mL with preheated "
                "liquid (about 1.12 mL added). Resume when ready at 50 C."
            )

        target = well.top(-14)
        mix_position = well.bottom(3)
        pipette.aspirate(140, source)
        pipette.dispense(100, target, rate=0.1)

        # Keep the extra 40 uL in the tip during every mix cycle.
        for _ in range(20):
            pipette.aspirate(70, mix_position)
            pipette.dispense(70, mix_position)

        pipette.aspirate(100, target)
        pipette.dispense(140, waste)
        pipette.blow_out(waste)

    pipette.drop_tip()

    heater.deactivate()
