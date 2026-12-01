"""Auto-generated Opentrons protocol for Experiment {self.experiment.id}
    Plate labware: {self.plate.opentrons_name}
    """
from opentrons import protocol_api

metadata = {"apiLevel": "2.14"}

# user-config from DB
HOLD_TEMP_C = 40
HOLD_DURATION = 1
BUFFER_LOC = "A1"
NS_DENSE_LOC = "A2"
OIL_LOC = ["D1", "D2"]
NS_PREMIX_NUMBER = 10
STOCK_LOCATION = ["B1", "B2", "B3", "B4", "B5", "B6", "C1", "C2"]
MIX_ASPIRATE = 300
MIX_DISPENSE = 300
DIST_ASPIRATE = 10
DIST_DISPENSE = 10
MIX_CYCLES = 20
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

# precomputed destinations for each stock well
DEST_MAP = {0.125: ["C1", "C2", "C3"],
            0.25: ["C4", "C5", "C6"],
            0.375: ["D1", "D2", "D3"],
            0.5: ["D4", "D5", "D6"],
            0.625: ["E1", "E2", "E3"],
            0.75: ["E4", "E5", "E6"],
            0.875: ["F1", "F2", "F3"],
            1.0: ["F4", "F5", "F6"]}


def run(protocol: protocol_api.ProtocolContext):
    # Load modules
    temperature_module = protocol.load_module("temperatureModuleV1", "10")

    # Load labware
    tip_rack_p20 = protocol.load_labware("opentrons_96_tiprack_20ul", location="2", namespace="opentrons", version=1)
    tip_rack_p300 = protocol.load_labware("opentrons_96_tiprack_300ul", location="5", namespace="opentrons", version=1)
    multiwell_plate = protocol.load_labware(PLATE_LABWARE, location="8")
    aluminum_block = temperature_module.load_labware("opentrons_24_aluminumblock_generic_2ml_snapcap", namespace="opentrons", version=3)

    # Load pipettes
    pipette_right = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])
    pipette_left = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])
    pipette_left.flow_rate.aspirate = DIST_ASPIRATE
    pipette_left.flow_rate.dispense = DIST_DISPENSE
    pipette_right.flow_rate.aspirate = MIX_ASPIRATE
    pipette_right.flow_rate.dispense = MIX_DISPENSE

    FRACTIONS = [0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0]

    # Define wells
    buffer_well = aluminum_block.wells_by_name()[BUFFER_LOC]
    ns_well = aluminum_block.wells_by_name()[NS_DENSE_LOC]
    oil_1_well = aluminum_block.wells_by_name()[OIL_LOC[0]]
    oil_2_well = aluminum_block.wells_by_name()[OIL_LOC[1]]
    stock_well = {idx: aluminum_block.wells_by_name()[x] for idx, x in zip(FRACTIONS, STOCK_LOCATION)}

    # Define liquids (visual grouping only; optional in code-only context)
    LIQUID_VOLUMES = {
    "buffer_stock_ul": SRC_BUFFER_VOL,
    "ns_dense_stock_ul": SRC_NS_VOL,
    "oil_stock_ul": SRC_OIL_VOL,
    }

    # Describe liquids (useful when running in simulation / debug)
    protocol.comment("Buffer at " + BUFFER_LOC + ", stock ~" + str(LIQUID_VOLUMES['buffer_stock_ul']) + " uL")
    protocol.comment("NS dense at " + NS_DENSE_LOC + ", stock ~" + str(LIQUID_VOLUMES['ns_dense_stock_ul']) + " uL")
    protocol.comment("Oil_1 at " + OIL_LOC[0] + ", stock ~" + str(LIQUID_VOLUMES['oil_stock_ul']) + " uL")
    protocol.comment("Oil_2 at " + OIL_LOC[1] + ", stock ~" + str(LIQUID_VOLUMES['oil_stock_ul']) + " uL")

    # Heat and hold
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes = HOLD_DURATION)
    protocol.pause(msg="Hold complete. Ensure stock tubes are open before mixing.")

    pipette_left.pick_up_tip()

    # Start by dispensing buffer to all wells that need it
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, buffer_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].bottom(2))
    pipette_left.blow_out(stock_well[0.5].top())
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, buffer_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].bottom(2))
    pipette_left.blow_out(stock_well[0.5].top())
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, buffer_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.25].bottom(2))
    pipette_left.blow_out(stock_well[0.25].top())
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, buffer_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.125].bottom(2))
    pipette_left.blow_out(stock_well[0.125].top())

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()

    # Mix NS_Dense (max pipette volume) with mix pipette
    ns_mix_vol = 20
    for _ in range(NS_PREMIX_NUMBER):
        pipette_left.aspirate(ns_mix_vol, ns_well.bottom(2))
        pipette_left.dispense(ns_mix_vol)
    pipette_left.blow_out(ns_well.top()) 
    # and distribute to any wells that need a 100% stock

    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, ns_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.75].bottom(2))
    pipette_left.blow_out(stock_well[0.75].top()) 

    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, ns_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.875].bottom(2))
    pipette_left.blow_out(stock_well[0.875].top()) 

    # Finally: 100% in STOCK_LOCATION[7]
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, ns_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[1.0])
    pipette_left.blow_out(stock_well[1.0].top())


    #Make the .5 concentration
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, ns_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].bottom(2))
    pipette_left.blow_out(stock_well[0.5].top())
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, ns_well.bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].bottom(2))

    for _ in range(NS_PREMIX_NUMBER):
        pipette_left.aspirate(ns_mix_vol, stock_well[0.5].bottom(2))
        pipette_left.dispense(ns_mix_vol, stock_well[0.5].bottom(2))
    #0.5 is now made

    #distribute the 0.5 to 0.375 well but dont mix - this minimises tip changes
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.5].bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.375].bottom(2))
    pipette_left.blow_out(stock_well[0.375].top())

    #distribute the 0.5 to 0.25 wells - this time with mix - this minimises tip changes
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.25].bottom(2))
    pipette_left.blow_out(stock_well[0.25].top())
    for _ in range(NS_PREMIX_NUMBER):
        pipette_left.aspirate(ns_mix_vol, stock_well[0.25].bottom(2))
        pipette_left.dispense(ns_mix_vol, stock_well[0.25].bottom(2))
    pipette_left.blow_out(stock_well[0.25].top())
    #0.25 is now made

    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.25].bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.125].bottom(2))
    for _ in range(NS_PREMIX_NUMBER):
        pipette_left.aspirate(ns_mix_vol, stock_well[0.125].bottom(2))
        pipette_left.dispense(ns_mix_vol, stock_well[0.125].bottom(2))
    pipette_left.blow_out(stock_well[0.125].top())
    #0.125 now made - again minimising tip chnages
 
    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 37.5% at STOCK_LOCATION[2]: 5 uL of 25% + 5 uL of 50%
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.25].bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.375].bottom(2))
    for _ in range(NS_PREMIX_NUMBER):
        pipette_left.aspirate(ns_mix_vol, stock_well[0.375].bottom(2))
        pipette_left.dispense(ns_mix_vol, stock_well[0.375].bottom(2))
    pipette_left.blow_out(stock_well[0.375].top())
    #0.375 is now made

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 75% at STOCK_LOCATION[5]: 10 uL of 50% + 10 uL NS_Dense
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.75].bottom(2))
    for _ in range(NS_PREMIX_NUMBER):
        pipette_left.aspirate(ns_mix_vol, stock_well[0.75].bottom(2))
        pipette_left.dispense(ns_mix_vol, stock_well[0.75].bottom(2))
    pipette_left.blow_out(stock_well[0.75].top())
    # 0.75 now made

    # 87.5%
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.75].bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.875].bottom(2))
    pipette_left.blow_out(stock_well[0.875].top())
    for _ in range(NS_PREMIX_NUMBER):
        pipette_left.aspirate(ns_mix_vol, stock_well[0.875].bottom(2))
        pipette_left.dispense(ns_mix_vol, stock_well[0.875].bottom(2))
    pipette_left.blow_out(stock_well[0.875].top())
    #0.875 now made

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 62.5%
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.75].bottom(2))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.875].bottom(2))
    pipette_left.blow_out(stock_well[0.875].top())
    for _ in range(NS_PREMIX_NUMBER):
        pipette_left.aspirate(ns_mix_vol, stock_well[0.875].bottom(2))
        pipette_left.dispense(ns_mix_vol, stock_well[0.875].bottom(2))
    pipette_left.blow_out(stock_well[0.875].top())
    #0.625 made

    # Keep same tip for all the above as requested
    pipette_left.drop_tip()
    pipette_right.pick_up_tip()
    pipette_right.flow_rate.aspirate = DIST_ASPIRATE * 3
    pipette_right.flow_rate.dispense = DIST_DISPENSE * 3

    pipette_right.distribute(
            COVER_OIL_UL,
            oil_1_well.bottom(2),
            [stock_well[0.125].bottom(3), 
             stock_well[0.25].bottom(3), 
             stock_well[0.375].bottom(3), 
             stock_well[0.5].bottom(3),
             stock_well[0.625].bottom(3),
             stock_well[0.75].bottom(3),
             stock_well[0.875].bottom(3),
             stock_well[1.0].bottom(3)],
            new_tip='never',
            disposal_volume=20
        )

    pipette_right.drop_tip()

    # For each stock: add 200 uL Oil, mix, then distribute FINAL_DISPENSE_UL to destinations
    for stock, dests in DEST_MAP.items():
        # Add oil using mix pipette with new tip
        pipette_right.pick_up_tip()
        pipette_right.flow_rate.aspirate = DIST_ASPIRATE
        pipette_right.flow_rate.dispense = DIST_DISPENSE

        if stock < 0.5:
            pipette_right.aspirate(STOCK_OIL_DISPENSE_UL, oil_1_well.bottom(2))
        else:
            pipette_right.aspirate(STOCK_OIL_DISPENSE_UL, oil_2_well.bottom(2))

        pipette_right.dispense(STOCK_OIL_DISPENSE_UL, stock_well[stock])
        # mix in-place
        pipette_right.flow_rate.aspirate = MIX_ASPIRATE
        pipette_right.flow_rate.dispense = MIX_DISPENSE
        pipette_right.mix(MIX_CYCLES, MIX_VOL, stock_well[stock].bottom(1))
        # Use distribute mode to dispense to all destinations in one go
        pipette_right.flow_rate.aspirate = DIST_ASPIRATE
        pipette_right.flow_rate.dispense = DIST_DISPENSE
        dest_wells = [multiwell_plate.wells_by_name()[d] for d in dests]
        pipette_right.distribute(
            EMULSION_DISPENSE_UL,
            stock_well[stock].bottom(1),
            dest_wells,
            new_tip='never',
            disposal_volume=20
        )
        pipette_right.drop_tip()
