"""Opentrons protocol for Experiment {self.experiment.id}
    Plate labware: {self.plate.opentrons_name}
    """
from opentrons import protocol_api

metadata = {"apiLevel": "2.27"}

#TODO: makre sure to mark heat block lid left and right

#Modified to only dispense 3uL and to mix in the well after

# user-config from DB
HOLD_TEMP_C = 60 
HOLD_DURATION = 10 
BUFFER_LOC = "A1"
NS_DENSE_LOC = "A2"
OIL_LOC = "C1"
NS_PREMIX_NUMBER = 5 
STOCK_LOCATION = ["A3", "A4", "A5", "B1", "B2", "B3", "B4", "B5"]
MIX_ASPIRATE_SPEED = 75 
MIX_DISPENSE_SPEED = 75
NS_ASPIRATE_SPEED = 10
NS_DISPENSE_SPEED = 10
#FINAL_DELIVERY_ASPIRATE_SPEED = 5
#FINAL_DELIVERY_DISPENSE_SPEED = 5
OIL_ASPIRATE_SPEED = 30
OIL_DISPENSE_SPEED = 30
MIX_CYCLES = 15
MIX_VOL = 150 # avoids air bubbles but still mixes well
MIN_SOLUTION_DISPENSE_UL = 10
STOCK_OIL_DISPENSE_UL = 180
FINAL_EMULSION_ASPIRATE = 10
FINAL_EMULSION_DISPENSE = 10
FINAL_IN_WELL_ASPIRATE = 20
SRC_BUFFER_VOL = 150
SRC_NS_VOL = 120
SRC_OIL_VOL = 3000
#PLATE_LABWARE = "custom_36_wellplate_35ul"
PLATE_LABWARE = "custom_24_wellplate_100ul"
NS_OFFSET_FROM_TOP_MM = -33
BLOW_OUT_OFFSET_MM = -25.0
OIL_OFFSET_FROM_TOP_MM = -33
EMULSION_MIX_OFFSET_FROM_TOP_MM = -30
EMULSION_DISPENSE_OFFSET_FROM_TOP_MM = -12.0

# precomputed destinations for each stock well
#DEST_MAP = {0.125: ["C1", "C2", "C3"],
#            0.25: ["C4", "C5", "C6"],
#            0.375: ["D1", "D2", "D3"],
#            0.5: ["D4", "D5", "D6"],
#            0.625: ["E1", "E2", "E3"],
#            0.75: ["E4", "E5", "E6"],
#            0.875: ["F1", "F2", "F3"],
#            1.0: ["F4", "F5", "F6"]}

DEST_MAP = {0.125: ["B6"], 
            0.25: ["A6"],
            0.375: ["C4"],
            0.5: ["C3"],
            0.625: ["D2"],
            0.75: ["A2"],
            0.875: ["C1"],
            1.0: ["B1"]}

def run(protocol: protocol_api.ProtocolContext):
    # Load modules
    temperature_module = protocol.load_module("temperatureModuleV1", "3")

    # Load labware
    protocol.load_module("thermocycler") # not used but avoids colisions !
    tip_rack_p20 = protocol.load_labware("opentrons_96_tiprack_20ul", location="6", namespace="opentrons", version=1)
    tip_rack_p300 = protocol.load_labware("opentrons_96_tiprack_300ul", location="9", namespace="opentrons", version=1)
    multiwell_plate = protocol.load_labware(PLATE_LABWARE, location="1", namespace="custom_beta", version=1)
    aluminum_block = temperature_module.load_labware("custom_15_reservoir_3000ul", namespace="custom_beta", version=1)

    # Load pipettes
    pipette_right = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])
    pipette_left = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])
    pipette_left.flow_rate.aspirate = NS_ASPIRATE_SPEED
    pipette_left.flow_rate.dispense = NS_DISPENSE_SPEED

    FRACTIONS = [0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0]

    # Define wells
    buffer_well = aluminum_block.wells_by_name()[BUFFER_LOC]
    ns_well = aluminum_block.wells_by_name()[NS_DENSE_LOC]
    oil_well = aluminum_block.wells_by_name()[OIL_LOC]
    stock_well = {idx: aluminum_block.wells_by_name()[x] for idx, x in zip(FRACTIONS, STOCK_LOCATION)}

 
    # Load Liquids:
    aluminum_block.load_liquid(
        wells=[BUFFER_LOC],
        liquid=protocol.define_liquid("buffer",display_color="#72b9ca"),
        volume=SRC_BUFFER_VOL
    )

    aluminum_block.load_liquid(
        wells=[NS_DENSE_LOC],
        liquid=protocol.define_liquid("dense_ns",display_color="#da295e"),
        volume=SRC_NS_VOL
    )

    aluminum_block.load_liquid(
        wells=[OIL_LOC],
        liquid=protocol.define_liquid("oil",display_color="#d8c516"),
        volume=SRC_OIL_VOL
    )

    # Heat and hold
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes = HOLD_DURATION)
    protocol.pause(msg="Hold complete. Ensure stock tubes are open before mixing.")

    # Pre-fill destination plate wells with 40 uL oil using one P20 tip.
    # P20 max volume is 20 uL, so dispense 20 uL twice into each destination.
    dest_pre_fill_wells = []
    for frac in FRACTIONS:
        for well_name in DEST_MAP[frac]:
            dest_pre_fill_wells.append(
                multiwell_plate.wells_by_name()[well_name].top(EMULSION_DISPENSE_OFFSET_FROM_TOP_MM)
            )

    pipette_left.pick_up_tip()
    for _ in range(2):
        for dest in dest_pre_fill_wells:
            pipette_left.aspirate(20, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
            pipette_left.dispense(20, dest)
    pipette_left.drop_tip()

# Start protocol steps
    pipette_left.pick_up_tip()

    # Start by dispensing buffer to all wells that need it
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, buffer_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.5].top(BLOW_OUT_OFFSET_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, buffer_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.5].top(BLOW_OUT_OFFSET_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, buffer_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.25].top(BLOW_OUT_OFFSET_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, buffer_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.125].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.125].top(BLOW_OUT_OFFSET_MM))

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()

    # Mix NS_Dense (max pipette volume) with mix pipette
    ns_mix_vol = 20
#    pipette_left.move_to(ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.mix(NS_PREMIX_NUMBER, ns_mix_vol, ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(ns_well.top(BLOW_OUT_OFFSET_MM)) 
    # and distribute to any wells that need a 100% stock

    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.75].top(BLOW_OUT_OFFSET_MM)) 

    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.875].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.875].top(BLOW_OUT_OFFSET_MM)) 
 
    # Finally: 100% in STOCK_LOCATION[7]
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[1.0].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[1.0].top(BLOW_OUT_OFFSET_MM))

    #Make the .5 concentration
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.5].top(BLOW_OUT_OFFSET_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
 
    pipette_left.mix(NS_PREMIX_NUMBER, ns_mix_vol, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    #0.5 is now made

    #distribute the 0.5 to 0.375 well but dont mix - this minimises tip changes
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.375].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.375].top(BLOW_OUT_OFFSET_MM))

    #distribute the 0.5 to 0.25 wells - this time with mix - this minimises tip changes
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.mix(NS_PREMIX_NUMBER, ns_mix_vol, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.25].top(BLOW_OUT_OFFSET_MM))
    #0.25 is now made

    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.125].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.mix(NS_PREMIX_NUMBER, ns_mix_vol, stock_well[0.125].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.125].top(BLOW_OUT_OFFSET_MM))
    #0.125 now made - again minimising tip chnages
 
    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 37.5% at STOCK_LOCATION[2]: 10uL of 25% + 10 uL of 50%
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.375].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.mix(NS_PREMIX_NUMBER, ns_mix_vol, stock_well[0.375].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.375].top(BLOW_OUT_OFFSET_MM))
    #0.375 is now made

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 75% at STOCK_LOCATION[5]: 10 uL of 50% + 10 uL NS_Dense
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.mix(NS_PREMIX_NUMBER, ns_mix_vol, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.75].top(BLOW_OUT_OFFSET_MM))
    # 0.75 now made

    # 87.5%
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.875].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.mix(NS_PREMIX_NUMBER, ns_mix_vol, stock_well[0.875].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.875].top(BLOW_OUT_OFFSET_MM))
    #0.875 now made

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 62.5% (mix 50% + 75% in equal parts)
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.625].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.625].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.mix(NS_PREMIX_NUMBER, ns_mix_vol, stock_well[0.625].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.625].top(BLOW_OUT_OFFSET_MM))
    #0.625 made

    # Keep same tip for all the above as requested
    pipette_left.drop_tip()
    pipette_right.pick_up_tip()
    pipette_right.flow_rate.aspirate = OIL_ASPIRATE_SPEED 
    pipette_right.flow_rate.dispense = OIL_DISPENSE_SPEED 

    cover_oil_dests = [
        stock_well[0.125].top(BLOW_OUT_OFFSET_MM),
        stock_well[0.25].top(BLOW_OUT_OFFSET_MM),
        stock_well[0.375].top(BLOW_OUT_OFFSET_MM),
        stock_well[0.5].top(BLOW_OUT_OFFSET_MM),
        stock_well[0.625].top(BLOW_OUT_OFFSET_MM),
        stock_well[0.75].top(BLOW_OUT_OFFSET_MM),
        stock_well[0.875].top(BLOW_OUT_OFFSET_MM),
        stock_well[1.0].top(BLOW_OUT_OFFSET_MM),
    ]

    total_cover_oil = COVER_OIL_UL * len(cover_oil_dests)
    pipette_right.aspirate(total_cover_oil, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
    pipette_right.move_to(oil_well.top(5))
    protocol.delay(seconds=10) # allow time for drop to fall from tip
    for dest in cover_oil_dests:
        pipette_right.dispense(COVER_OIL_UL, dest)

    pipette_right.drop_tip()

    pipette_left.flow_rate.aspirate = FINAL_DELIVERY_ASPIRATE_SPEED
    pipette_left.flow_rate.dispense = FINAL_DELIVERY_DISPENSE_SPEED

    # For each stock: add oil, mix with P300, then immediately transfer emulsion with P20.
    for stock, dests in DEST_MAP.items():
        # Add oil and mix emulsion with a fresh P300 tip.
        pipette_right.pick_up_tip()
        pipette_right.flow_rate.aspirate = OIL_ASPIRATE_SPEED
        pipette_right.flow_rate.dispense = OIL_DISPENSE_SPEED

        pipette_right.aspirate(STOCK_OIL_DISPENSE_UL, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
        pipette_right.move_to(oil_well.top(5))
        protocol.delay(seconds=10) # allow time for drop to fall from tip
        pipette_right.dispense(STOCK_OIL_DISPENSE_UL, stock_well[stock].top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
        # mix in-place
        pipette_right.flow_rate.aspirate = MIX_ASPIRATE_SPEED
        pipette_right.flow_rate.dispense = MIX_DISPENSE_SPEED
        pipette_right.mix(MIX_CYCLES, MIX_VOL, stock_well[stock].top(EMULSION_MIX_OFFSET_FROM_TOP_MM))

        # Drop the P300 tip right after mixing, then use a P20 tip for plate dispense.
        pipette_right.drop_tip()

        dest_wells = [multiwell_plate.wells_by_name()[d] for d in dests]
        dest_exact_locations = [w.top(EMULSION_DISPENSE_OFFSET_FROM_TOP_MM) for w in dest_wells]
        pipette_left.pick_up_tip()
        for dest_loc in dest_exact_locations:
            pipette_left.aspirate(EMULSION_DISPENSE_UL, stock_well[stock].top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
            pipette_left.dispense(EMULSION_DISPENSE_UL, dest_loc)
            pipette_left.mix(NS_PREMIX_NUMBER, MIN_SOLUTION_DISPENSE_UL * 2, dest_loc)
            pipette_left.blow_out(dest_loc)
        pipette_left.drop_tip()
