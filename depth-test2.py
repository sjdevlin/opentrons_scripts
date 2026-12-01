"""Auto-generated Opentrons protocol for Experiment {self.experiment.id}
    Plate labware: {self.plate.opentrons_name}
    """
from opentrons import protocol_api

metadata = {"apiLevel": "2.27"}

# user-config from DB
HOLD_TEMP_C = 30
HOLD_DURATION = 1
BUFFER_LOC = "A1"
NS_DENSE_LOC = "A2"
OIL_LOC = ["D1", "D2"]
NS_PREMIX_NUMBER = 3  # CHANGE !!
STOCK_LOCATION = ["B1", "B2", "B3", "B4", "B5", "B6", "C1", "C2"]
MIX_ASPIRATE = 300
MIX_DISPENSE = 300
DIST_ASPIRATE = 10
DIST_DISPENSE = 10
MIX_CYCLES = 3 # CHANGE !!
MIX_VOL = 150
MIX_Z_MM = 1.0
MIN_SOLUTION_DISPENSE_UL = 10
STOCK_OIL_DISPENSE_UL =300
COVER_OIL_UL = 30
EMULSION_DISPENSE_UL = 50
SRC_BUFFER_VOL = 150
SRC_NS_VOL = 100
SRC_OIL_VOL = 1300
PLATE_LABWARE = "custom_36_wellplate_35ul"
TOP_OFF_MM = -38.0

# precomputed destinations for each stock well


def run(protocol: protocol_api.ProtocolContext):
    # Load modules
    temperature_module = protocol.load_module("temperatureModuleV1", "10")

    # Load labware
    tip_rack_p20 = protocol.load_labware("opentrons_96_tiprack_20ul", location="2", namespace="opentrons", version=1)
    tip_rack_p300 = protocol.load_labware("opentrons_96_tiprack_300ul", location="5", namespace="opentrons", version=1)
    aluminum_block = temperature_module.load_labware("custom_15_reservoir_3000ul", namespace="custom_beta", version=1) 
    
    # Load pipettes
    pipette_right = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])
    pipette_left = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])

    # Define liquids (visual grouping only; optional in code-only context)
    # Define Liquids:
    liquid_1 = protocol.define_liquid(
        "oil",
        display_color="#b925ff",
    )

    # Load Liquids:
    aluminum_block.load_liquid(
        wells=["A1"],
        liquid=liquid_1,
        volume=100,
    )

    protocol.pause(msg="Hold complete. Ensure stock tubes are open before mixing.")
    pipette_left.pick_up_tip()

    # Mix NS_Dense (max pipette volume) with mix pipette
    protocol.pause(msg="press to continue")
    for x in range(10):

        pipette_left.aspirate(10, aluminum_block["A1"].top(-(35+x)))
        pipette_left.dispense(10, aluminum_block["A1"].top(-(35+x)))
        pipette_left.move_to(aluminum_block["A3"].top())
        protocol.pause(msg=f"press to continue offset = {35+x}mm")

    pipette_left.drop_tip()

