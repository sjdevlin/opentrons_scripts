"""Sparse emulsion mix-parameter sweep on H-row wells.

Workflow summary:
1) Hold temp module at 60C for 10 minutes.
2) Prefill destination wells with oil using P20.
3) Create 9 separate emulsions (one per stock well) with different mix settings.
4) Immediately after each emulsion mix, run the final dispense routine to its
   paired destination well.
"""

from opentrons import protocol_api

metadata = {"apiLevel": "2.27"}

# Temperature hold
HOLD_TEMP_C = 60
HOLD_DURATION_MIN = 10

# Labware / deck
PLATE_LABWARE = "ibidi_384_wellplate_50ul"
STOCK_WELL_NAMES = ["A1", "A2", "A3", "A4", "A5", "B1", "B2", "B3", "B4"]
OIL_LOC = "C1"
DEST_WELL_NAMES = ["H3", "H4", "H5", "H6", "H7", "H8", "H9", "H10", "H11"]

# Volumes (uL)
STOCK_BUFFER_VOL_UL = 20
SRC_OIL_VOL_UL = 3000
DEST_PREFILL_OIL_UL = 40
PREFILL_STEP_UL = 20
STOCK_OIL_DISPENSE_UL = 180

# Final dispense-step logic (as requested)
FINAL_EMULSION_ASPIRATE_UL = 10
FINAL_EMULSION_DISPENSE_UL = 10
POST_DISPENSE_MIX_CYCLES = 2
POST_DISPENSE_MIX_VOL = 20
POST_DISPENSE_TRASH_ASPIRATE_UL = 20

# Parameter sweep
MIX_SPEED_OPTIONS_UL_S = [50, 60, 70]
MIX_CYCLES_OPTIONS = [10, 15, 20]

# Emulsion mix volume (condition-specific speed/cycles are swept)
BASE_MIX_VOL = 150

# Final step speeds
FINAL_TRANSFER_SPEED_UL_S = 10
POST_DISPENSE_MIX_SPEED_UL_S = 10

# Offsets (mm from well top)
OIL_OFFSET_FROM_TOP_MM = -30
EMULSION_MIX_OFFSET_FROM_TOP_MM = -30
DEST_OFFSET_FROM_TOP_MM = -9.0


def run(protocol: protocol_api.ProtocolContext):
    # Module and labware
    protocol.load_module("thermocycler") # not used but avoids colisions !
    temperature_module = protocol.load_module("temperatureModuleV1", "3")
    tip_rack_p20 = protocol.load_labware(
        "opentrons_96_tiprack_20ul", location="6", namespace="opentrons", version=1
    )
    tip_rack_p300 = protocol.load_labware(
        "opentrons_96_tiprack_300ul", location="9", namespace="opentrons", version=1
    )
    aluminum_block = temperature_module.load_labware(
        "custom_15_reservoir_3000ul", namespace="custom_beta", version=1
    )
    plate = protocol.load_labware(PLATE_LABWARE, location="1")

    # Instruments
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])
    p300 = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])

    # Wells
    stock_wells = [aluminum_block.wells_by_name()[name] for name in STOCK_WELL_NAMES]
    oil_well = aluminum_block.wells_by_name()[OIL_LOC]
    dest_wells = [plate.wells_by_name()[name] for name in DEST_WELL_NAMES]

    # 9-condition grid mapped to H3-H11
    condition_grid = [
        (mix_speed, mix_cycles)
        for mix_speed in MIX_SPEED_OPTIONS_UL_S
        for mix_cycles in MIX_CYCLES_OPTIONS
    ]
    if not (
        len(condition_grid) == len(dest_wells) == len(stock_wells)
    ):
        raise RuntimeError("Condition, stock well, and destination counts must match.")

    # Optional liquid annotations for app/simulation
    aluminum_block.load_liquid(
        wells=STOCK_WELL_NAMES,
        liquid=protocol.define_liquid("stock_buffer", display_color="#72b9ca"),
        volume=STOCK_BUFFER_VOL_UL,
    )
    aluminum_block.load_liquid(
        wells=[OIL_LOC],
        liquid=protocol.define_liquid("oil", display_color="#d8c516"),
        volume=SRC_OIL_VOL_UL,
    )

    # Hold module at temperature before starting liquid handling
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes=HOLD_DURATION_MIN)

    # 1) Prefill destination wells with 40 uL oil using P20 (20 uL x 2 passes).
    prefill_passes = DEST_PREFILL_OIL_UL // PREFILL_STEP_UL
    p20.pick_up_tip()
    for _ in range(prefill_passes):
        for dest in dest_wells:
            p20.aspirate(PREFILL_STEP_UL, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
            p20.move_to(oil_well.top(10))
            protocol.delay(seconds=5)
            p20.dispense(PREFILL_STEP_UL, dest.top(DEST_OFFSET_FROM_TOP_MM))
    p20.drop_tip()

    # 2) Condition sweep over H3-H11 with separate stock wells.
    # H3:(50,10) H4:(50,15) H5:(50,20)
    # H6:(60,10) H7:(60,15) H8:(60,20)
    # H9:(70,10) H10:(70,15) H11:(70,20)
    for stock_well, dest, (mix_speed, mix_cycles) in zip(stock_wells, dest_wells, condition_grid):
        protocol.comment(
            f"Stock {stock_well.display_name} -> {dest.display_name}: "
            f"mix_speed={mix_speed}uL/s, mix_cycles={mix_cycles}"
        )

        p300.pick_up_tip()

        # Create this emulsion by adding oil to this stock well.
        p300.flow_rate.aspirate = 30
        p300.flow_rate.dispense = 30
        p300.aspirate(STOCK_OIL_DISPENSE_UL, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
        p300.move_to(oil_well.top(10))
        protocol.delay(seconds=5)
        p300.dispense(STOCK_OIL_DISPENSE_UL, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))

        # Apply condition-specific stock mixing for this emulsion.
        p300.flow_rate.aspirate = mix_speed
        p300.flow_rate.dispense = mix_speed
        p300.mix(mix_cycles, BASE_MIX_VOL, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))

        # Final dispense logic (requested sequence):
        # 1) Aspirate 10 uL emulsion
        # 2) Withdraw to stock well top
        # 3) Delay 10 s
        # 4) Dispense 10 uL to destination well
        # 5) Slow mix 2 cycles at 20 uL
        # 6) Aspirate 20 uL and trash it
        p300.flow_rate.aspirate = FINAL_TRANSFER_SPEED_UL_S
        p300.flow_rate.dispense = FINAL_TRANSFER_SPEED_UL_S
        p300.aspirate(FINAL_EMULSION_ASPIRATE_UL, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
        p300.move_to(stock_well.top())
        protocol.delay(seconds=10)
        p300.dispense(FINAL_EMULSION_DISPENSE_UL, dest.top(DEST_OFFSET_FROM_TOP_MM))

        p300.flow_rate.aspirate = POST_DISPENSE_MIX_SPEED_UL_S
        p300.flow_rate.dispense = POST_DISPENSE_MIX_SPEED_UL_S
        p300.mix(POST_DISPENSE_MIX_CYCLES, POST_DISPENSE_MIX_VOL, dest.top(DEST_OFFSET_FROM_TOP_MM))

        p300.aspirate(POST_DISPENSE_TRASH_ASPIRATE_UL, dest.top(DEST_OFFSET_FROM_TOP_MM))

        p300.drop_tip()
