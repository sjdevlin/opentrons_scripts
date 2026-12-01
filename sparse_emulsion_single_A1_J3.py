"""Single-condition sparse emulsion test: A1 -> J3.

Fixed condition:
- Emulsion mix speed: 70 uL/s
- Emulsion mix cycles: 12

Final transfer sequence:
1) Aspirate 30 uL emulsion from stock (no pause)
2) Dispense 10 uL into destination well J3
3) Aspirate 10 uL from J3
4) Dispense 10 uL back into J3
5) Drop tip
"""

from opentrons import protocol_api

metadata = {"apiLevel": "2.27"}

# Temperature hold
HOLD_TEMP_C = 60
HOLD_DURATION_MIN = 10

# Labware / deck

PLATE_LABWARE = "nunc_384_wellplate_100ul"
STOCK_LOC = "A1"
OIL_LOC = "C1"
DEST_WELL_NAME = "E5"

# Volumes (uL)
STOCK_BUFFER_VOL_UL = 20
SRC_OIL_VOL_UL = 3000
DEST_PREFILL_OIL_UL = 60
PREFILL_STEP_UL = 20
STOCK_OIL_DISPENSE_UL = 180

# Emulsion creation (fixed)
EMULSION_MIX_SPEED_UL_S = 75
EMULSION_MIX_CYCLES = 15
EMULSION_MIX_VOL = 150

# Final transfer (fixed)
FINAL_ASPIRATE_UL = 30
FINAL_FIRST_DISPENSE_UL = 5

# Flow rates (uL/s)
OIL_ASPIRATE_SPEED = 30
OIL_DISPENSE_SPEED = 30
FINAL_TRANSFER_SPEED = 10

# Offsets (mm from well top)
OIL_OFFSET_FROM_TOP_MM = -30
EMULSION_MIX_OFFSET_FROM_TOP_MM = -32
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

    # Instruments
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tip_rack_p20])
    p300 = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tip_rack_p300])

    # Wells
    stock_well = aluminum_block.wells_by_name()[STOCK_LOC]
    oil_well = aluminum_block.wells_by_name()[OIL_LOC]
    dest_well = plate.wells_by_name()[DEST_WELL_NAME]

    # Optional liquid annotations for app/simulation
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

    # Hold at 60C for 10 min before liquid handling
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes=HOLD_DURATION_MIN)

    # Prefill J3 with 40 uL oil using P20 (20 uL x 2 passes)
    p20.pick_up_tip()
    prefill_passes = DEST_PREFILL_OIL_UL // PREFILL_STEP_UL
    for _ in range(prefill_passes):
        p20.aspirate(PREFILL_STEP_UL, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
        p20.dispense(PREFILL_STEP_UL, dest_well.top(DEST_OFFSET_FROM_TOP_MM))
    p20.drop_tip()

    # Create emulsion in A1
    p300.pick_up_tip()
    p300.flow_rate.aspirate = OIL_ASPIRATE_SPEED
    p300.flow_rate.dispense = OIL_DISPENSE_SPEED
    p300.aspirate(STOCK_OIL_DISPENSE_UL, oil_well.top(OIL_OFFSET_FROM_TOP_MM))
    p300.dispense(STOCK_OIL_DISPENSE_UL, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
    p300.flow_rate.aspirate = EMULSION_MIX_SPEED_UL_S
    p300.flow_rate.dispense = EMULSION_MIX_SPEED_UL_S
    p300.mix(EMULSION_MIX_CYCLES, EMULSION_MIX_VOL, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))

    # Final transfer sequence (as requested):
    # Aspirate 30 uL (no pause), dispense 10 uL to J3, aspirate 10 uL from J3,
    # dispense 10 uL back into J3, then drop tip.
    p300.flow_rate.aspirate = FINAL_TRANSFER_SPEED
    p300.flow_rate.dispense = EMULSION_MIX_SPEED_UL_S
    p300.aspirate(FINAL_ASPIRATE_UL, stock_well.top(EMULSION_MIX_OFFSET_FROM_TOP_MM))
    p300.dispense(FINAL_FIRST_DISPENSE_UL, dest_well.top(DEST_OFFSET_FROM_TOP_MM))
    p300.drop_tip()
