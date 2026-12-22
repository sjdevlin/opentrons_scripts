"""Prepare NS dilutions and emulsions in the heater block, then cool in place.

The 50% parent receives 40 uL buffer by P20, then 40 uL dense NS by P300.
The same P300 tip transfers dense NS and mixes the 50% parent.
No destination plate or final emulsion transfers are used.
"""
from opentrons import protocol_api

metadata = {"apiLevel": "2.27"}

# user-config from DB
HOLD_TEMP_C = 62 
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
STOCK_MIX_LIFT_MM = 3  # dispense above the aspiration position
NS_MIX_VOL = 15
NS_LARGE_MIX_VOL = 20
NS_LARGE_MIX_THRESHOLD_UL = 40  # strictly greater than 40 uL

OIL_ASPIRATE_SPEED = 30
OIL_DISPENSE_SPEED = 30
MIX_CYCLES = 18
MIX_VOL = 175 # avoids air bubbles but still mixes well
MIN_SOLUTION_DISPENSE_UL = 10
STOCK_OIL_DISPENSE_UL = 220
HALF_STOCK_TRANSFER_UL = 40
HALF_STOCK_MIX_VOL_UL = 40
HALF_STOCK_MIX_SPEED = 40  # uL/s
COOL_START_TEMP_C = 50
COOL_END_TEMP_C = 20
COOL_STEP_C = 1
COOL_STEP_MINUTES = 4  # 30 steps = 120 minutes of programmed holds


SRC_BUFFER_VOL = 150
SRC_NS_VOL = 120
SRC_OIL_VOL = 5000
NS_OFFSET_FROM_TOP_MM = -33
BLOW_OUT_OFFSET_MM = -25.0
MIX_BLOW_OUT_OFFSET_MM = -30
OIL_OFFSET_FROM_TOP_MM = -30
EMULSION_MIX_OFFSET_FROM_TOP_MM = -31

def run(protocol: protocol_api.ProtocolContext):
    # Load modules
    temperature_module = protocol.load_module("temperatureModuleV1", "3")

    # Load labware
#    protocol.load_module("thermocycler") # not used but avoids colisions !
    tip_rack_p20 = protocol.load_labware("opentrons_96_tiprack_20ul", location="6", namespace="opentrons", version=1)
    tip_rack_p300 = protocol.load_labware("opentrons_96_tiprack_300ul", location="9", namespace="opentrons", version=1)
    aluminum_block = temperature_module.load_labware("custom_15_reservoir_3000ul", namespace="custom_beta", version=1)

    # Load pipettes
    pipette_right = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])
    pipette_left = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])

    FRACTIONS = [0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0]

    # Define wells
    buffer_well = aluminum_block.wells_by_name()[BUFFER_LOC]
    ns_well = aluminum_block.wells_by_name()[NS_DENSE_LOC]
    oil_well = aluminum_block.wells_by_name()[OIL_LOC]
    stock_well = {idx: aluminum_block.wells_by_name()[x] for idx, x in zip(FRACTIONS, STOCK_LOCATION)}

 
    def mix_ns(well, available_volume_ul, repetitions=NS_PREMIX_NUMBER, lift_mm=0):
        # Nominal aqueous volume at this step; P20 mixes at most 20 uL.
        volume_ul = (NS_LARGE_MIX_VOL if available_volume_ul > NS_LARGE_MIX_THRESHOLD_UL
                     else NS_MIX_VOL)
        previous_aspirate = pipette_left.flow_rate.aspirate
        previous_dispense = pipette_left.flow_rate.dispense
        pipette_left.flow_rate.aspirate = NS_MIX_SPEED
        pipette_left.flow_rate.dispense = NS_MIX_SPEED
        for _ in range(repetitions):
            pipette_left.aspirate(volume_ul, well.top(NS_OFFSET_FROM_TOP_MM))
            pipette_left.dispense(volume_ul, well.top(NS_OFFSET_FROM_TOP_MM + lift_mm))
        pipette_left.flow_rate.aspirate = previous_aspirate
        pipette_left.flow_rate.dispense = previous_dispense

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

# Start protocol steps
    pipette_left.pick_up_tip()

    # Start by dispensing buffer to all wells that need it
    # Preload B1 with 40 uL buffer in two P20 transfers using this same tip.
    for _ in range(2):
        pipette_left.aspirate(HALF_STOCK_TRANSFER_UL / 2, buffer_well.top(NS_OFFSET_FROM_TOP_MM))
        pipette_left.dispense(HALF_STOCK_TRANSFER_UL / 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
        pipette_left.blow_out(stock_well[0.5].top(BLOW_OUT_OFFSET_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, buffer_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.25].top(BLOW_OUT_OFFSET_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, buffer_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.125].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.blow_out(stock_well[0.125].top(BLOW_OUT_OFFSET_MM))

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()

    # Distribute 100% NS without mixing the source stock.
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

    # Complete the 50% parent in preloaded B1: transfer NS and mix with one P300 tip.
    pipette_left.drop_tip()
    pipette_right.flow_rate.aspirate = HALF_STOCK_MIX_SPEED
    pipette_right.flow_rate.dispense = HALF_STOCK_MIX_SPEED
    pipette_right.pick_up_tip()
    pipette_right.aspirate(HALF_STOCK_TRANSFER_UL, ns_well.top(NS_OFFSET_FROM_TOP_MM))
    pipette_right.dispense(HALF_STOCK_TRANSFER_UL, stock_well[0.5].top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
    for _ in range(NS_PREMIX_NUMBER):
        pipette_right.aspirate(HALF_STOCK_MIX_VOL_UL,
                              stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
        pipette_right.dispense(HALF_STOCK_MIX_VOL_UL,
                              stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_right.blow_out(stock_well[0.5].top(MIX_BLOW_OUT_OFFSET_MM))
    pipette_right.drop_tip()
    pipette_left.pick_up_tip()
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

    mix_ns(stock_well[0.25], 40, lift_mm=STOCK_MIX_LIFT_MM)
    pipette_left.blow_out(stock_well[0.25].top(MIX_BLOW_OUT_OFFSET_MM))
    #0.25 is now made

    pipette_left.flow_rate.aspirate = NS_ASPIRATE_SPEED
    pipette_left.flow_rate.dispense = NS_DISPENSE_SPEED
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.125].top(NS_OFFSET_FROM_TOP_MM))
    mix_ns(stock_well[0.125], 20)
    pipette_left.blow_out(stock_well[0.125].top(MIX_BLOW_OUT_OFFSET_MM))
    #0.125 now made - again minimising tip chnages
 
    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 37.5% at STOCK_LOCATION[2]: 10uL of 25% + 10 uL of 50%
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.25].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.375].top(NS_OFFSET_FROM_TOP_MM))
    mix_ns(stock_well[0.375], 20)

    pipette_left.blow_out(stock_well[0.375].top(MIX_BLOW_OUT_OFFSET_MM))
    #0.375 is now made

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 75% at STOCK_LOCATION[5]: 20 uL of 50% + 20 uL NS_Dense
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL * 2, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))

    pipette_left.flow_rate.aspirate = NS_MIX_SPEED
    pipette_left.flow_rate.dispense = NS_MIX_SPEED
    mix_ns(stock_well[0.75], 40, lift_mm=STOCK_MIX_LIFT_MM)
    pipette_left.blow_out(stock_well[0.75].top(MIX_BLOW_OUT_OFFSET_MM))
    # 0.75 now made


    # 87.5%
    pipette_left.flow_rate.aspirate = NS_ASPIRATE_SPEED
    pipette_left.flow_rate.dispense = NS_DISPENSE_SPEED
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.875].top(NS_OFFSET_FROM_TOP_MM))

    mix_ns(stock_well[0.875], 20)

    pipette_left.blow_out(stock_well[0.875].top(MIX_BLOW_OUT_OFFSET_MM))
    #0.875 now made

    pipette_left.drop_tip()
    pipette_left.pick_up_tip()  

    # 62.5% (mix 50% + 75% in equal parts)
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.75].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.625].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.aspirate(MIN_SOLUTION_DISPENSE_UL, stock_well[0.5].top(NS_OFFSET_FROM_TOP_MM))
    pipette_left.dispense(MIN_SOLUTION_DISPENSE_UL, stock_well[0.625].top(NS_OFFSET_FROM_TOP_MM))
    mix_ns(stock_well[0.625], 20)
    pipette_left.blow_out(stock_well[0.625].top(MIX_BLOW_OUT_OFFSET_MM))
    #0.625 made
    pipette_left.drop_tip()

    # Keep same tip for all the above as requested

    # Form emulsions in their stock tubes and leave them in the heater block.
    for stock in FRACTIONS:
        # Use the full 20 uL aqueous stock; diluted stocks were mixed after preparation.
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
        pipette_right.blow_out(stock_well[stock].top(MIX_BLOW_OUT_OFFSET_MM))

        pipette_right.drop_tip()

    # Reach 50 C first, then lower the target by 1 C every four minutes.
    # set_temperature waits for each target; actual elapsed cooling can be longer
    # than the 120 minutes of programmed holds. Leave the module holding at 20 C.
    temperature_module.set_temperature(COOL_START_TEMP_C)
    for target_c in range(COOL_START_TEMP_C - COOL_STEP_C,
                          COOL_END_TEMP_C - 1, -COOL_STEP_C):
        protocol.delay(minutes=COOL_STEP_MINUTES)
        temperature_module.set_temperature(target_c)
    protocol.pause(msg="Protocol complete. Emulsions remain in the heater block, holding at 20 C.")
