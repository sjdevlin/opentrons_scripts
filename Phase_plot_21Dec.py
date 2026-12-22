"""Opentrons protocol for Experiment {self.experiment.id}
    Plate labware: {self.plate.opentrons_name}
    """
from opentrons import protocol_api

metadata = {"apiLevel": "2.27"}

# Includes mix before emulsion
# No cover oil step (since need to mix)
# Removed wait after emulsion 
# Final emulsion aspiration is 27 mm below the stock-well rim.
# Destination-plate oil prefill is performed manually.
# After mix and before emulsion step - remove 8 uL material


# user-config from DB
HOLD_TEMP_C = 60 
HOLD_DURATION = 10 
BUFFER_LOC = "A1"
NS_DENSE_LOC = "A2"
OIL_LOC = "C1"
NS_PREMIX_NUMBER = 10
STOCK_LOCATION = ["A3", "A4", "A5", "B1", "B2", "B3", "B4", "B5"]
MIX_ASPIRATE_SPEED = 70 
MIX_DISPENSE_SPEED = 70
NS_ASPIRATE_SPEED = 10
NS_DISPENSE_SPEED = 10
NS_MIX_SPEED = 20
NS_MIX_VOL = 15

OIL_ASPIRATE_SPEED = 30
OIL_DISPENSE_SPEED = 30
MIX_CYCLES = 15
MIX_VOL = 175 # avoids air bubbles but still mixes well
MIN_SOLUTION_DISPENSE_UL = 10
STOCK_OIL_DISPENSE_UL = 220
PLATE_PREFILL_TRANSFER_UL = 40  # oil per destination well
PLATE_PREFILL_ASPIRATE_UL = 240  # six destinations per P300 aspiration
PRE_EMULSION_MIX_CYCLES = 7
PRE_EMULSION_DISCARD_UL = 8  # leaves 12 uL of each mixed stock

FINAL_EMULSION_ASPIRATE_UL = 4
FINAL_WELL_DISPENSE_UL = 4
FINAL_ASPIRATE_SPEED = 10  # uL/s
FINAL_DISPENSE_SPEED = 5
EMULSION_SETTLE_SECONDS = 1 # was 20
POST_DISPENSE_DELAY_SECONDS = 1 # was 5
POST_DISPENSE_DRIP_OFFSET_MM = 10  # above the destination-well rim

SRC_BUFFER_VOL = 150
SRC_NS_VOL = 120
SRC_OIL_VOL = 5000
PLATE_LABWARE = "custom_24_wellplate_100ul"
NS_OFFSET_FROM_TOP_MM = -33.5
BLOW_OUT_OFFSET_MM = -25.0
OIL_OFFSET_FROM_TOP_MM = -30
EMULSION_MIX_OFFSET_FROM_TOP_MM = -31
FINAL_EMULSION_ASPIRATE_OFFSET_MM = -27  # mm from stock-well rim
EMULSION_DISPENSE_OFFSET_FROM_TOP_MM = -8.0 # was 12 - going to drop from higher to encourage break up of droplets

# precomputed destinations for each stock well
#DEST_MAP = {0.125: ["C1", "C2", "C3"],
#            0.25: ["C4", "C5", "C6"],
#            0.375: ["D1", "D2", "D3"],
#            0.5: ["D4", "D5", "D6"],
#            0.625: ["E1", "E2", "E3"],
#            0.75: ["E4", "E5", "E6"],
#            0.875: ["F1", "F2", "F3"],
#            1.0: ["F4", "F5", "F6"]}

DEST_MAP = {0.125: ["B2", "C4", "D6"],
            0.25: ["B1", "C3", "D5"],
            0.375: ["A6", "C2", "D4"],
            0.5: ["A5", "C1", "D3"],
            0.625: ["A4", "B6", "D2"],
            0.75: ["A3", "B5", "D1"],
            0.875: ["A2", "B4", "C6"],
            1.0: ["A1", "B3", "C5"]}

def run(protocol: protocol_api.ProtocolContext):
    # Load modules
    temperature_module = protocol.load_module("temperatureModuleV1", "3")

    # Load labware
#    protocol.load_module("thermocycler") # not used but avoids colisions !
    tip_rack_p20 = protocol.load_labware("opentrons_96_tiprack_20ul", location="6", namespace="opentrons", version=1)
    tip_rack_p300 = protocol.load_labware("opentrons_96_tiprack_300ul", location="9", namespace="opentrons", version=1)
    aluminum_block = temperature_module.load_labware("custom_15_reservoir_3000ul", namespace="custom_beta", version=1)
    multiwell_plate = protocol.load_labware(PLATE_LABWARE, location="1", namespace="custom_beta", version=1)

    # Load pipettes
    pipette_right = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])
    pipette_left = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])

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

    # # Pre-fill with one P300 tip, dispensing each batch before refilling.
    # pipette_right.flow_rate.aspirate = OIL_ASPIRATE_SPEED
    # pipette_right.flow_rate.dispense = OIL_DISPENSE_SPEED
    # dest_pre_fill_wells = []
    # for frac in FRACTIONS:
    #     for well_name in DEST_MAP[frac]:
    #         dest_pre_fill_wells.append(
    #             multiwell_plate.wells_by_name()[well_name].top(EMULSION_DISPENSE_OFFSET_FROM_TOP_MM)
    #         )
    #
    # pipette_right.pick_up_tip()
    # wells_per_batch = int(PLATE_PREFILL_ASPIRATE_UL // PLATE_PREFILL_TRANSFER_UL)
    # if wells_per_batch < 1 or PLATE_PREFILL_ASPIRATE_UL > pipette_right.max_volume:
    #     raise ValueError("Oil pre-fill batch must fit the P300 and supply at least one well.")
    # for start in range(0, len(dest_pre_fill_wells), wells_per_batch):
    #     batch = dest_pre_fill_wells[start:start + wells_per_batch]
    #     pipette_right.aspirate(
    #         PLATE_PREFILL_TRANSFER_UL * len(batch),
    #         oil_well.top(OIL_OFFSET_FROM_TOP_MM),
    #     )
    #     for dest in batch:
    #         pipette_right.dispense(PLATE_PREFILL_TRANSFER_UL, dest)
    # pipette_right.drop_tip()
    #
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
#    pipette_left.move_to(ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.flow_rate.aspirate = NS_MIX_SPEED
    pipette_left.flow_rate.dispense = NS_MIX_SPEED
    pipette_left.mix(NS_PREMIX_NUMBER, NS_MIX_VOL, ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(ns_well.top(BLOW_OUT_OFFSET_MM)) 
    # and distribute to any wells that need a 100% stock

    pipette_left.flow_rate.aspirate = NS_ASPIRATE_SPEED
    pipette_left.flow_rate.dispense = NS_DISPENSE_SPEED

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
 
    pipette_left.flow_rate.aspirate = NS_MIX_SPEED
    pipette_left.flow_rate.dispense = NS_MIX_SPEED
    pipette_left.mix(NS_PREMIX_NUMBER, NS_MIX_VOL, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    #0.5 is now made

    pipette_left.flow_rate.aspirate = NS_ASPIRATE_SPEED
    pipette_left.flow_rate.dispense = NS_DISPENSE_SPEED

    #distribute the 0.5 to 0.375 well but dont mix - this minimises tip changes
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.375].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.375].top(BLOW_OUT_OFFSET_MM))

    #distribute the 0.5 to 0.25 wells - this time with mix - this minimises tip changes
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))

    pipette_left.flow_rate.aspirate = NS_MIX_SPEED
    pipette_left.flow_rate.dispense = NS_MIX_SPEED

    pipette_left.mix(NS_PREMIX_NUMBER, NS_MIX_VOL, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.25].top(BLOW_OUT_OFFSET_MM))
    #0.25 is now made

    pipette_left.flow_rate.aspirate = NS_ASPIRATE_SPEED
    pipette_left.flow_rate.dispense = NS_DISPENSE_SPEED
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.125].top(NS_OFFSET_FROM_TOP_MM))
    #pipette_left.mix(NS_PREMIX_NUMBER, NS_MIX_VOL, stock_well[0.125].top(NS_OFFSET_FROM_TOP_MM))
    #mix step removed as will be done later.  This solution not needed for any other mixes so no need to make it homogenous at this stage and this minimises time
    pipette_left.blow_out(stock_well[0.125].top(BLOW_OUT_OFFSET_MM))
    #0.125 now made - again minimising tip chnages
 
    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 37.5% at STOCK_LOCATION[2]: 10uL of 25% + 10 uL of 50%
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.375].top(NS_OFFSET_FROM_TOP_MM))
    #pipette_left.mix(NS_PREMIX_NUMBER, NS_MIX_VOL, stock_well[0.375].top(NS_OFFSET_FROM_TOP_MM))
    #mix step removed as will be done later.  This solution not needed for any other mixes so no need to make it homogenous at this stage and this minimises time

    pipette_left.blow_out(stock_well[0.375].top(BLOW_OUT_OFFSET_MM))
    #0.375 is now made

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 75% at STOCK_LOCATION[5]: 10 uL of 50% + 10 uL NS_Dense
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))

    pipette_left.flow_rate.aspirate = NS_MIX_SPEED
    pipette_left.flow_rate.dispense = NS_MIX_SPEED
    pipette_left.mix(NS_PREMIX_NUMBER, NS_MIX_VOL, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.75].top(BLOW_OUT_OFFSET_MM))
    # 0.75 now made


    # 87.5%
    pipette_left.flow_rate.aspirate = NS_ASPIRATE_SPEED
    pipette_left.flow_rate.dispense = NS_DISPENSE_SPEED
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.875].top(NS_OFFSET_FROM_TOP_MM))

    #pipette_left.mix(NS_PREMIX_NUMBER, NS_MIX_VOL, stock_well[0.875].top(NS_OFFSET_FROM_TOP_MM))
    #mix step removed as will be done later.  This solution not needed for any other mixes so no need to make it homogenous at this stage and this minimises time

    pipette_left.blow_out(stock_well[0.875].top(BLOW_OUT_OFFSET_MM))
    #0.875 now made

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 62.5% (mix 50% + 75% in equal parts)
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.625].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.625].top(NS_OFFSET_FROM_TOP_MM))
    #pipette_left.mix(NS_PREMIX_NUMBER, NS_MIX_VOL, stock_well[0.625].top(NS_OFFSET_FROM_TOP_MM))
    #mix step removed as will be done later.  This solution not needed for any other mixes so no need to make it homogenous at this stage and this minimises time
    pipette_left.blow_out(stock_well[0.625].top(BLOW_OUT_OFFSET_MM))
    #0.625 made
    pipette_left.drop_tip()

    # Keep same tip for all the above as requested

    # For each stock (most dilute to most dense): add oil, mix with P300,
    # then settle and transfer each repeat separately with P20.
    for stock in FRACTIONS:
        dests = DEST_MAP[stock]
        if FINAL_EMULSION_ASPIRATE_UL < FINAL_WELL_DISPENSE_UL:
            raise ValueError(
                f"Not enough emulsion aspirated for stock {stock}: "
                f"need at least {FINAL_WELL_DISPENSE_UL} uL per repeat."
            )
        pipette_left.flow_rate.aspirate = NS_MIX_SPEED
        pipette_left.flow_rate.dispense = NS_MIX_SPEED
        pipette_left.pick_up_tip()  
        pipette_left.mix(PRE_EMULSION_MIX_CYCLES, NS_MIX_VOL, stock_well[stock].top(NS_OFFSET_FROM_TOP_MM))
        # Remove 8 uL of mixed stock and discard it inside the used tip.
        pipette_left.aspirate(PRE_EMULSION_DISCARD_UL, stock_well[stock].top(NS_OFFSET_FROM_TOP_MM))
        pipette_left.drop_tip()

        # Add oil and mix emulsion with a fresh P300 tip.
        pipette_right.pick_up_tip()
        pipette_right.flow_rate.aspirate = OIL_ASPIRATE_SPEED
        pipette_right.flow_rate.dispense = OIL_DISPENSE_SPEED
        pipette_right.aspirate(STOCK_OIL_DISPENSE_UL, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
        pipette_right.dispense(STOCK_OIL_DISPENSE_UL, stock_well[stock].top(EMULSION_MIX_OFFSET_FROM_TOP_MM))

        # mix in-place
        pipette_right.flow_rate.aspirate = MIX_ASPIRATE_SPEED
        pipette_right.flow_rate.dispense = MIX_DISPENSE_SPEED
        pipette_right.mix(MIX_CYCLES, MIX_VOL, stock_well[stock].top(EMULSION_MIX_OFFSET_FROM_TOP_MM))

        pipette_right.drop_tip()
        pipette_left.pick_up_tip()
        pipette_left.flow_rate.aspirate = FINAL_ASPIRATE_SPEED
        pipette_left.flow_rate.dispense = FINAL_DISPENSE_SPEED
        protocol.delay(seconds=EMULSION_SETTLE_SECONDS)

        dest_wells = [multiwell_plate.wells_by_name()[d] for d in dests]
        dest_exact_locations = [w.top(EMULSION_DISPENSE_OFFSET_FROM_TOP_MM) for w in dest_wells]

        for dest_well, exact_dest in zip(dest_wells, dest_exact_locations):
            pipette_left.aspirate(
                FINAL_EMULSION_ASPIRATE_UL,
                stock_well[stock].top(FINAL_EMULSION_ASPIRATE_OFFSET_MM),
            )
            pipette_left.dispense(FINAL_WELL_DISPENSE_UL, exact_dest)
            pipette_left.blow_out(exact_dest)
            # Withdraw above this destination before waiting for external oil to drip off.
            pipette_left.move_to(dest_well.top(POST_DISPENSE_DRIP_OFFSET_MM))
            protocol.delay(seconds=POST_DISPENSE_DELAY_SECONDS)

        pipette_left.drop_tip()

    
    
    # Switch off temperature module at the end of the protocol.
    temperature_module.deactivate()
    protocol.pause(msg="Protocol complete. Temperature module is now off.")
