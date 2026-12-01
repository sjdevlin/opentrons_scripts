"""Auto-generated Opentrons protocol for Experiment {self.experiment.id}
    Plate labware: {self.plate.opentrons_name}
    """
from opentrons import protocol_api

metadata = {"apiLevel": "2.27"}

# user-config from DB
HOLD_TEMP_C = 60
HOLD_DURATION = 20
BUFFER_LOC = "A1"
OIL_LOC = "C1"
OIL_ASPIRATE_SPEED = 30
OIL_DISPENSE_SPEED = 30
MIX_VOL = 200
WATER_UL = 10
STOCK_OIL_DISPENSE_UL = 250
EMULSION_DISPENSE_UL = 50
PLATE_LABWARE = "greiner_96_wellplate_382ul"
NS_OFFSET_FROM_TOP_MM = -33
OIL_OFFSET_FROM_TOP_MM = -33
EMULSION_MIX_OFFSET_FROM_TOP_MM = -30
EMULSION_DISPENSE_OFFSET_FROM_TOP_MM = -8.0


STOCK_LOCATION = ["A2","A3", "A4", "A5", "B1", "B2", "B3", "B4", "B5"]
DEST_MAP = ["C3", "C4", "C5", "C6", "C7", "C8","C9","C10", "C11"]
MIX_CYCLES = [10,10,10,20,20,20,30,30,30]
MIX_SPEED = [100,150,200,100,150,200,100,150,200]



def run(protocol: protocol_api.ProtocolContext):
    # Load modules
    temperature_module = protocol.load_module("temperatureModuleV1", "10")

    # Load labware
    tip_rack_p20 = protocol.load_labware("opentrons_96_tiprack_20ul", location="2", namespace="opentrons", version=1)
    tip_rack_p300 = protocol.load_labware("opentrons_96_tiprack_300ul", location="5", namespace="opentrons", version=1)
    multiwell_plate = protocol.load_labware(PLATE_LABWARE, location="4")
    aluminum_block = temperature_module.load_labware("custom_15_reservoir_3000ul", namespace="custom_beta", version=1)

    # Load pipettes
    pipette_right = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])
    pipette_left = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])

    # Define wells
    buffer_well = aluminum_block.wells_by_name()[BUFFER_LOC]
    oil_well = aluminum_block.wells_by_name()[OIL_LOC]
    stock_well = {loc: aluminum_block.wells_by_name()[loc] for loc in STOCK_LOCATION}

 
    # Load Liquids:
    aluminum_block.load_liquid(
        wells=[BUFFER_LOC],
        liquid=protocol.define_liquid("buffer",display_color="#72b9ca"),
        volume=300
    )


    aluminum_block.load_liquid(
        wells=[OIL_LOC],
        liquid=protocol.define_liquid("oil",display_color="#d8c516"),
        volume=2500
    )

    # Heat and hold
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes = HOLD_DURATION)
    protocol.pause(msg="Hold complete. Ensure stock tubes are open before mixing.")

# Start protocol steps
    pipette_left.pick_up_tip()

    pipette_left.distribute(
            WATER_UL,
            buffer_well.top(NS_OFFSET_FROM_TOP_MM),
            [
                stock_well[STOCK_LOCATION[0]].top(NS_OFFSET_FROM_TOP_MM),
                stock_well[STOCK_LOCATION[1]].top(NS_OFFSET_FROM_TOP_MM),
                stock_well[STOCK_LOCATION[2]].top(NS_OFFSET_FROM_TOP_MM),
                stock_well[STOCK_LOCATION[3]].top(NS_OFFSET_FROM_TOP_MM),
                stock_well[STOCK_LOCATION[4]].top(NS_OFFSET_FROM_TOP_MM),
                stock_well[STOCK_LOCATION[5]].top(NS_OFFSET_FROM_TOP_MM),
                stock_well[STOCK_LOCATION[6]].top(NS_OFFSET_FROM_TOP_MM),
                stock_well[STOCK_LOCATION[7]].top(NS_OFFSET_FROM_TOP_MM),
                stock_well[STOCK_LOCATION[8]].top(NS_OFFSET_FROM_TOP_MM)
            ],
            new_tip='never'
        )

    pipette_left.drop_tip()

    # For each stock: add 200 uL Oil, mix, then distribute FINAL_DISPENSE_UL to destinations
    for i, (stock, dest, cycles, speed) in enumerate(zip(STOCK_LOCATION, DEST_MAP, MIX_CYCLES, MIX_SPEED)):
        # Add oil using mix pipette with new tip

        stock_exact_location = stock_well[stock].top(EMULSION_MIX_OFFSET_FROM_TOP_MM)
        dest_well = multiwell_plate.wells_by_name()[dest]
        dest_exact_location = [dest_well.top(EMULSION_DISPENSE_OFFSET_FROM_TOP_MM)]

        pipette_right.pick_up_tip()
        pipette_right.flow_rate.aspirate = OIL_ASPIRATE_SPEED
        pipette_right.flow_rate.dispense = OIL_DISPENSE_SPEED

        pipette_right.aspirate(STOCK_OIL_DISPENSE_UL, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
        pipette_right.dispense(STOCK_OIL_DISPENSE_UL, stock_exact_location)
        # mix in-place
        pipette_right.flow_rate.aspirate = speed
        pipette_right.flow_rate.dispense = speed
        pipette_right.mix(cycles, MIX_VOL, stock_exact_location)
        # Use distribute mode to dispense to all destinations in one go
        pipette_right.flow_rate.aspirate = OIL_ASPIRATE_SPEED
        pipette_right.flow_rate.dispense = OIL_DISPENSE_SPEED
       
        pipette_right.distribute(
            EMULSION_DISPENSE_UL,
            stock_exact_location,
            dest_exact_location,
            new_tip='never',
            disposal_volume=20
        )
        pipette_right.drop_tip()
