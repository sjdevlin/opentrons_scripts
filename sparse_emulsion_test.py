"""Sparse emulsion test protocol.

Creates one emulsion stock (20 uL aqueous stock + oil), then tests sparse
delivery parameters across wells C3-C11 on a 96-well plate.
"""

from opentrons import protocol_api

metadata = {"apiLevel": "2.27"}

# Labware / deck
HOLD_TEMP_C = 60 
HOLD_DURATION = 10 

PLATE_LABWARE = "ibidi_384_wellplate_50ul"
STOCK_LOC = "A1"
OIL_LOC = "C1"
DEST_WELL_NAMES = ["G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "G11"]

# Volumes (uL)
STOCK_BUFFER_VOL_UL = 20
SRC_OIL_VOL_UL = 3000
DEST_PREFILL_OIL_UL = 40
STOCK_OIL_DISPENSE_UL = 180
FINAL_WELL_ASPIRATE_UL = 20
FINAL_WELL_DISPENSE_UL = 20
EMULSION_PRIME_DISPENSE_UL = 3

# Parameter sweep
DELAY_OPTIONS_S = [2, 4, 8]
FINAL_EMULSION_ASPIRATE_OPTIONS_UL = [5, 10, 20]

# Flow rates (uL/s)
OIL_ASPIRATE_SPEED = 30
OIL_DISPENSE_SPEED = 30
MIX_ASPIRATE_SPEED = 75
MIX_DISPENSE_SPEED = 75
FINAL_TRANSFER_ASPIRATE_SPEED = 10
FINAL_TRANSFER_DISPENSE_SPEED = 10

# Mixing
MIX_CYCLES = 15
MIX_VOL = 150

# Offsets (mm from well top)
OIL_OFFSET_FROM_TOP_MM = -30
EMULSION_MIX_OFFSET_FROM_TOP_MM = -30
DEST_OFFSET_FROM_TOP_MM = -8.0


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

    # Instrument
    pipette_left = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])
    pipette = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])

    # Wells
    stock_well = aluminum_block.wells_by_name()[STOCK_LOC]
    oil_well = aluminum_block.wells_by_name()[OIL_LOC]
    dest_wells = [plate.wells_by_name()[name] for name in DEST_WELL_NAMES]

    # Condition grid: 9 conditions for 9 destination wells.
    condition_grid = [
        (delay_s, emulsion_asp_ul)
        for delay_s in DELAY_OPTIONS_S
        for emulsion_asp_ul in FINAL_EMULSION_ASPIRATE_OPTIONS_UL
    ]
    if len(condition_grid) != len(dest_wells):
        raise RuntimeError("Condition count must match number of destination wells.")

    # Optional liquid annotations for simulation / app display.
    aluminum_block.load_liquid(
        wells=[STOCK_LOC],
        liquid=protocol.define_liquid("stock_buffer", display_color="#72b9ca"),
        volume=STOCK_BUFFER_VOL_UL,
    )
    aluminum_block.load_liquid(
        wells=[OIL_LOC],
        liquid=protocol.define_liquid("oil", display_color="#d8c516"),
        volume=SRC_OIL_VOL_UL,
    )

    # Hold at 60C before starting protocol steps.
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes=HOLD_DURATION)

    # 1) Prefill destination wells with 40 uL oil (20 uL x 2 passes) using P20.
    pipette_left.pick_up_tip()
    for _ in range(2):
        for dest in dest_wells:
            pipette_left.aspirate(20, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
            pipette_left.dispense(20, dest.top(DEST_OFFSET_FROM_TOP_MM))
    pipette_left.drop_tip()

    # 2) Create emulsion in the single stock well.
    pipette.pick_up_tip()
    pipette.flow_rate.aspirate = OIL_ASPIRATE_SPEED
    pipette.flow_rate.dispense = OIL_DISPENSE_SPEED
    pipette.aspirate(STOCK_OIL_DISPENSE_UL, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
    pipette.move_to(oil_well.top(10))
    protocol.delay(seconds=5)
    pipette.dispense(STOCK_OIL_DISPENSE_UL, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
    pipette.flow_rate.aspirate = MIX_ASPIRATE_SPEED
    pipette.flow_rate.dispense = MIX_DISPENSE_SPEED
    pipette.mix(MIX_CYCLES, MIX_VOL, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
    pipette.drop_tip()

    # 3) Sparse-delivery condition sweep across G3-G11.
    # Mapping:
    # G3:(2s,5uL) G4:(2s,10uL) G5:(2s,20uL)
    # G6:(4s,5uL) G7:(4s,10uL) G8:(4s,20uL)
    # G9:(8s,5uL) G10:(8s,10uL) G11:(8s,20uL)
    for dest, (delay_s, emulsion_asp_ul) in zip(dest_wells, condition_grid):
        protocol.comment(
            f"Testing {dest.display_name}: delay={delay_s}s, "
            f"final_emulsion_aspirate={emulsion_asp_ul}uL"
        )

        pipette.pick_up_tip()
        pipette.flow_rate.aspirate = FINAL_TRANSFER_ASPIRATE_SPEED
        pipette.flow_rate.dispense = FINAL_TRANSFER_DISPENSE_SPEED

        pipette.aspirate(emulsion_asp_ul, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
        pipette.move_to(stock_well.top(-5))
        prime_ul = min(EMULSION_PRIME_DISPENSE_UL, emulsion_asp_ul)
        pipette.dispense(prime_ul, stock_well.top(-5))

        pipette.aspirate(FINAL_WELL_ASPIRATE_UL, dest.top(DEST_OFFSET_FROM_TOP_MM))
        protocol.delay(seconds=delay_s)
        pipette.dispense(FINAL_WELL_DISPENSE_UL, dest.top(DEST_OFFSET_FROM_TOP_MM))

        # Intentionally drop tip without blow-out to avoid adding residual back to stock.
        pipette.drop_tip()
