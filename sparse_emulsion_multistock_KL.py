"""Multi-stock sparse emulsion protocol on ibidi 384-well plate.

Template source: sparse_emulsion_single_A1_J3.py

Key behavior:
- Stock wells: A1,A2,A3,A4,A5,B1,B2,B3,B4,B5 (20 uL water each)
- Oil source: C1 (3000 uL)
- Temp module: 60C hold for 10 min, then user pause
- Add 200 uL oil to each stock well
- For A1-A5: mix each stock 10x at 70 uL/s (P300), then run P20 dispense sequence
- For B1-B5: same P20 sequence, but mix each stock 15x at 70 uL/s
"""

from opentrons import protocol_api, types

metadata = {"apiLevel": "2.27"}

# Temperature
HOLD_TEMP_C = 60
HOLD_DURATION_MIN = 1

# Labware
PLATE_LABWARE = "nunc_384_wellplate_100ul"
TEMP_BLOCK_LABWARE = "custom_15_reservoir_3000ul"

# Wells
STOCK_WELLS_A = ["A1", "A2", "A3", "A4", "A5"]
STOCK_WELLS_B = ["B1", "B2", "B3", "B4", "B5"]
ALL_STOCK_WELLS = STOCK_WELLS_A + STOCK_WELLS_B
OIL_WELL = "C1"

# Destination mapping per stock:
# (first 2 uL destination, second 2 uL destination, multi-spot destination)
DESTINATION_MAP = {
    "A1": ("K1", "K2", "K3"),
    "A2": ("K4", "K5", "K6"),
    "A3": ("K7", "K8", "K9"),
    "A4": ("K10", "K11", "K12"),
    "A5": ("K13", "K14", "K15"),
    "B1": ("L1", "L2", "L3"),
    "B2": ("L4", "L5", "L6"),
    "B3": ("L7", "L8", "L9"),
    "B4": ("L10", "L11", "L12"),
    "B5": ("L13", "L14", "L15"),
}

# Volumes (uL)
INITIAL_STOCK_WATER_UL = 20
INITIAL_OIL_UL = 3000
OIL_TO_STOCK_UL = 200

# Mixing
MIX_SPEED_UL_S = 70
MIX_VOL_UL = 150
MIX_CYCLES_A = 10
MIX_CYCLES_B = 15

# P20 sequence volumes
ASPIRATE_VOL_UL = 5
FIRST_DISPENSE_UL = 2
SECOND_DISPENSE_UL = 2
MULTISPOT_DISPENSE_UL = 0.5
AFTER_WAIT_DISPENSE_UL = 2
PREFILL_OIL_PER_WELL_UL = 40
P20_MAX_VOL_UL = 20

# Timing
POST_MULTISPOT_WAIT_S = 60
EXTERNAL_DROP_WAIT_S = 10

# Flow rates (uL/s)
P20_ASPIRATE_SPEED = 5
P20_DISPENSE_SLOW = 1
P20_DISPENSE_FAST = 10
P300_ASPIRATE_SPEED = 30
P300_DISPENSE_SPEED = 30

# Offsets (mm from top)
STOCK_OIL_OFFSET_MM = -30
STOCK_MIX_OFFSET_MM = -30
LATE_ASPIRATE_OFFSET_MM = -34
PLATE_DISPENSE_Z_OFFSET_MM = -5.0


def _run_p20_sequence(
    protocol: protocol_api.ProtocolContext,
    p20: protocol_api.InstrumentContext,
    stock: protocol_api.labware.Well,
    dest_first: protocol_api.labware.Well,
    dest_second: protocol_api.labware.Well,
    dest_multispot: protocol_api.labware.Well,
) -> None:
    """Run the requested single-tip P20 sequence for one stock well."""
    p20.pick_up_tip()
    p20.flow_rate.aspirate = P20_ASPIRATE_SPEED

    # 1) 5 uL from stock -> 2 uL to first well at 1 uL/s -> blow out to trash
    p20.aspirate(ASPIRATE_VOL_UL, stock.top(STOCK_MIX_OFFSET_MM))
    p20.flow_rate.dispense = P20_DISPENSE_SLOW
    p20.dispense(FIRST_DISPENSE_UL, dest_first.top(PLATE_DISPENSE_Z_OFFSET_MM))
    p20.blow_out(stock.top(STOCK_MIX_OFFSET_MM))

    # 2) 5 uL from stock -> 2 uL to next well at 10 uL/s -> blow out to trash
    p20.aspirate(ASPIRATE_VOL_UL, stock.top(STOCK_MIX_OFFSET_MM))
    p20.flow_rate.dispense = P20_DISPENSE_FAST
    p20.dispense(SECOND_DISPENSE_UL, dest_second.top(PLATE_DISPENSE_Z_OFFSET_MM))
    p20.blow_out(stock.top(STOCK_MIX_OFFSET_MM))

    # 3) 5 uL from stock -> four 0.5 uL dispenses with requested XY path at 1 uL/s
    p20.aspirate(ASPIRATE_VOL_UL, stock.top(STOCK_MIX_OFFSET_MM))
    p20.flow_rate.dispense = P20_DISPENSE_SLOW

    # Start at 0.5 mm left and 0.5 mm below center.
    base_loc = dest_multispot.top(PLATE_DISPENSE_Z_OFFSET_MM).move(
        types.Point(x=-0.5, y=-0.5, z=0)
    )
    p20.dispense(MULTISPOT_DISPENSE_UL, base_loc)

    # Move 0.5 mm left (same Z), then dispense.
    loc2 = base_loc.move(types.Point(x=-0.5, y=0, z=0))
    p20.dispense(MULTISPOT_DISPENSE_UL, loc2)

    # Move 0.5 mm up (same Z), then dispense.
    loc3 = loc2.move(types.Point(x=0, y=0.5, z=0))
    p20.dispense(MULTISPOT_DISPENSE_UL, loc3)

    # Move 0.5 mm right (same Z), then dispense.
    loc4 = loc3.move(types.Point(x=0.5, y=0, z=0))
    p20.dispense(MULTISPOT_DISPENSE_UL, loc4)

    # Wait, then late aspirate from top(-34) and dispense 2 uL to first well.
    protocol.delay(seconds=POST_MULTISPOT_WAIT_S)
    p20.aspirate(ASPIRATE_VOL_UL, stock.top(LATE_ASPIRATE_OFFSET_MM))
    p20.flow_rate.dispense = P20_DISPENSE_SLOW
    p20.dispense(AFTER_WAIT_DISPENSE_UL, dest_first.top(PLATE_DISPENSE_Z_OFFSET_MM))
    p20.blow_out(stock.top(STOCK_MIX_OFFSET_MM))

    p20.drop_tip()


def run(protocol: protocol_api.ProtocolContext):
    # Modules and labware
    temperature_module = protocol.load_module("temperatureModuleV1", "3")
    tiprack_p20 = protocol.load_labware(
        "opentrons_96_tiprack_20ul", location="6", namespace="opentrons", version=1
    )
    tiprack_p300 = protocol.load_labware(
        "opentrons_96_tiprack_300ul", location="9", namespace="opentrons", version=1
    )
    plate = protocol.load_labware(PLATE_LABWARE, location="1", namespace="opentrons", version=1)
    temp_block = temperature_module.load_labware(
        TEMP_BLOCK_LABWARE, namespace="custom_beta", version=1
    )

    # Instruments
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_p20])
    p300 = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tiprack_p300])

    # Well objects
    stock_wells = {name: temp_block.wells_by_name()[name] for name in ALL_STOCK_WELLS}
    oil_well = temp_block.wells_by_name()[OIL_WELL]

    # Optional liquid annotations for app/simulation.
    temp_block.load_liquid(
        wells=ALL_STOCK_WELLS,
        liquid=protocol.define_liquid("water", display_color="#72b9ca"),
        volume=INITIAL_STOCK_WATER_UL,
    )
    temp_block.load_liquid(
        wells=[OIL_WELL],
        liquid=protocol.define_liquid("oil", display_color="#d8c516"),
        volume=INITIAL_OIL_UL,
    )

    # Heat, hold, and user pause.
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes=HOLD_DURATION_MIN)
    protocol.pause(
        msg=(
            "60C hold complete. Confirm setup and reservoir lids/openings before "
            "continuing emulsion generation."
        )
    )

    # Pre-fill all destination wells with 40 uL oil (two 20 uL dispenses each).
    dest_wells = [
        plate.wells_by_name()[name]
        for dests in DESTINATION_MAP.values()
        for name in dests
    ]
    p20.pick_up_tip()
    p20.flow_rate.aspirate = 10
    p20.flow_rate.dispense = 10
    for dest in dest_wells:
        for _ in range(PREFILL_OIL_PER_WELL_UL // P20_MAX_VOL_UL):
            p20.aspirate(P20_MAX_VOL_UL, oil_well.top(STOCK_OIL_OFFSET_MM))
            p20.dispense(P20_MAX_VOL_UL, dest.top(PLATE_DISPENSE_Z_OFFSET_MM))
            p20.blow_out(dest.top())
    p20.drop_tip()

    # Distribute 200 uL oil into all stock wells (A1-A5 and B1-B5).
    p300.pick_up_tip()
    p300.flow_rate.aspirate = P300_ASPIRATE_SPEED
    p300.flow_rate.dispense = P300_DISPENSE_SPEED
    for stock_name in ALL_STOCK_WELLS:
        p300.aspirate(OIL_TO_STOCK_UL, oil_well.top(STOCK_OIL_OFFSET_MM))
        p300.move_to(oil_well.top(10))
        protocol.delay(seconds=EXTERNAL_DROP_WAIT_S)
        p300.dispense(OIL_TO_STOCK_UL, stock_wells[stock_name].top(STOCK_MIX_OFFSET_MM))
    p300.drop_tip()

    # A-series: mix 10x at 70 uL/s, then run P20 sequence.
    for stock_name in STOCK_WELLS_A:
        stock = stock_wells[stock_name]
        dest1, dest2, dest3 = DESTINATION_MAP[stock_name]

        p300.pick_up_tip()
        p300.flow_rate.aspirate = MIX_SPEED_UL_S
        p300.flow_rate.dispense = MIX_SPEED_UL_S
        p300.mix(MIX_CYCLES_A, MIX_VOL_UL, stock.top(STOCK_MIX_OFFSET_MM))
        p300.drop_tip()

        _run_p20_sequence(
            protocol=protocol,
            p20=p20,
            stock=stock,
            dest_first=plate.wells_by_name()[dest1],
            dest_second=plate.wells_by_name()[dest2],
            dest_multispot=plate.wells_by_name()[dest3],
        )

    # B-series: mix 15x at 70 uL/s, then run identical P20 sequence.
    for stock_name in STOCK_WELLS_B:
        stock = stock_wells[stock_name]
        dest1, dest2, dest3 = DESTINATION_MAP[stock_name]

        p300.pick_up_tip()
        p300.flow_rate.aspirate = MIX_SPEED_UL_S
        p300.flow_rate.dispense = MIX_SPEED_UL_S
        p300.mix(MIX_CYCLES_B, MIX_VOL_UL, stock.top(STOCK_MIX_OFFSET_MM))
        p300.drop_tip()

        _run_p20_sequence(
            protocol=protocol,
            p20=p20,
            stock=stock,
            dest_first=plate.wells_by_name()[dest1],
            dest_second=plate.wells_by_name()[dest2],
            dest_multispot=plate.wells_by_name()[dest3],
        )
