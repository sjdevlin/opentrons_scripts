"""OT-2 droplet-layer optimization protocol.

Goal:
- Generate emulsions in 10 stock wells at 60C.
- Compare dispense profiles aimed at single-layer droplet coverage.

Hardware / setup assumptions:
- Temperature module with custom 10x500 uL tube block.
- Plate on deck slot 1.
- P20 on left, P300 on right.
"""

from opentrons import protocol_api, types

metadata = {"apiLevel": "2.27"}

# Modules / labware
TEMP_MODULE_SLOT = "3"
PLATE_SLOT = "1"
TIPRACK_P20_SLOT = "6"
TIPRACK_P300_SLOT = "9"

# Update this if your custom-labware definition has a different load name.
TEMP_BLOCK_LABWARE = "custom_15_reservoir_3000ul"
PLATE_LABWARE = "ibidi_384_wellplate_50ul"
START_PLATE_WELL = "G1"

# Stock wells and oil well on temp block
ROW_A_STOCKS = ["A1", "A2", "A3", "A4", "A5"]  # 10 uL water each
ROW_B_STOCKS = ["B1", "B2", "B3", "B4", "B5"]  # 20 uL water each
ALL_STOCKS = ROW_A_STOCKS + ROW_B_STOCKS
OIL_WELL_NAME = "C1"

# Conditions
HOLD_TEMP_C = 60
HOLD_MIN = 1
MIX_SPEED_UL_S = 70
MIX_CYCLES_PER_ROW = [10, 10, 15, 20, 20]  # applied to row A and row B
MIX_VOL_UL = 175

# Volumes
SRC_OIL_VOL_UL = 3000
ROW_A_WATER_UL = 10
ROW_B_WATER_UL = 20
OIL_OVERLAY_PER_STOCK_UL = 200
PREFILL_OIL_PER_WELL_UL = 40

# Stage-3 transfer volumes / speeds
P300_ASP_FROM_STOCK_UL = 20
P300_DISP_TO_PLATE_UL = 5

P20_ASP_UL = 10
P20_FIRST_DISP_UL = 5
P20_SQUARE_SPOT_UL = 1.5
P20_SQUARE_SPOT_COUNT = 4
P20_FINAL_TOP_ASP_UL = 10

P20_FIRST_DISP_SPEED = 20
P20_SQUARE_DISP_SPEED = 2
P20_FINAL_DISP_SPEED = 5

# Offsets (mm from top)
STOCK_ASP_OFFSET_MM = -31
STOCK_TOP_ASP_OFFSET_MM = -10
PLATE_DISP_OFFSET_MM = -9
SQUARE_HALF_SIDE_MM = 0.75  # 1.5 mm square


def _assign_destination_wells(plate: protocol_api.labware.Labware) -> dict[str, list[protocol_api.labware.Well]]:
    """Assign 4 destination wells per stock, starting from START_PLATE_WELL."""
    plate_wells = plate.wells()
    well_names = [w.well_name for w in plate_wells]
    required = len(ALL_STOCKS) * 4

    if START_PLATE_WELL not in well_names:
        raise RuntimeError(f"START_PLATE_WELL '{START_PLATE_WELL}' not found on plate.")

    start_idx = well_names.index(START_PLATE_WELL)
    if len(plate_wells) - start_idx < required:
        raise RuntimeError(
            f"Not enough wells from {START_PLATE_WELL} onward: "
            f"have {len(plate_wells) - start_idx}, need {required}."
        )

    mapping: dict[str, list[protocol_api.labware.Well]] = {}
    idx = start_idx
    for stock_name in ALL_STOCKS:
        mapping[stock_name] = plate_wells[idx : idx + 4]
        idx += 4
    return mapping


def _flatten_active_destination_wells(
    dest_map: dict[str, list[protocol_api.labware.Well]],
) -> list[protocol_api.labware.Well]:
    """Return stage-3 destination wells in execution order, without duplicates."""
    seen: set[str] = set()
    ordered: list[protocol_api.labware.Well] = []
    for stock_name in ALL_STOCKS:
        for well in dest_map[stock_name]:
            if well.well_name not in seen:
                seen.add(well.well_name)
                ordered.append(well)
    return ordered


def _run_p20_dispense_profiles(
    p20: protocol_api.InstrumentContext,
    stock_well: protocol_api.labware.Well,
    dest_wells: list[protocol_api.labware.Well],
) -> None:
    """Run requested P20 dispense sequence using one tip."""
    first_dest, second_dest, third_dest = dest_wells
    stock_return_loc = stock_well.top(-10)

    p20.pick_up_tip()

    # Profile 1: 10 uL aspirate -> 5 uL dispense at 20 uL/s -> return remainder to stock top
    p20.flow_rate.aspirate = 10
    p20.flow_rate.dispense = P20_FIRST_DISP_SPEED
    p20.aspirate(P20_ASP_UL, stock_well.top(STOCK_ASP_OFFSET_MM))
    p20.dispense(P20_FIRST_DISP_UL, first_dest.top(PLATE_DISP_OFFSET_MM))
    p20.dispense(P20_ASP_UL - P20_FIRST_DISP_UL, stock_return_loc)
    p20.blow_out(stock_return_loc)

    # Profile 2: 10 uL aspirate -> 4 x 1 uL in a 1 mm square at 2 uL/s -> return remainder
    p20.flow_rate.dispense = P20_SQUARE_DISP_SPEED
    p20.aspirate(P20_ASP_UL, stock_well.top(STOCK_ASP_OFFSET_MM))

    center = second_dest.top(PLATE_DISP_OFFSET_MM)
    square_points = [
        center.move(types.Point(x=-SQUARE_HALF_SIDE_MM, y=-SQUARE_HALF_SIDE_MM, z=0)),
        center.move(types.Point(x=+SQUARE_HALF_SIDE_MM, y=-SQUARE_HALF_SIDE_MM, z=0)),
        center.move(types.Point(x=+SQUARE_HALF_SIDE_MM, y=+SQUARE_HALF_SIDE_MM, z=0)),
        center.move(types.Point(x=-SQUARE_HALF_SIDE_MM, y=+SQUARE_HALF_SIDE_MM, z=0)),
    ]
    for point in square_points:
        p20.dispense(P20_SQUARE_SPOT_UL, point)

    p20.dispense(P20_ASP_UL - (P20_SQUARE_SPOT_UL * P20_SQUARE_SPOT_COUNT), stock_return_loc)
    p20.blow_out(stock_return_loc)
    # Profile 3: 10 uL aspirate from top region -> dispense all at 5 uL/s
    p20.flow_rate.dispense = P20_FINAL_DISP_SPEED
    p20.aspirate(P20_FINAL_TOP_ASP_UL, stock_well.top(-20))
    p20.dispense(P20_FINAL_TOP_ASP_UL, third_dest.top(PLATE_DISP_OFFSET_MM))
    p20.drop_tip()


def run(protocol: protocol_api.ProtocolContext):
    # Load module and labware
    temperature_module = protocol.load_module("temperatureModuleV1", TEMP_MODULE_SLOT)
    tiprack_p20 = protocol.load_labware(
        "opentrons_96_tiprack_20ul", TIPRACK_P20_SLOT, namespace="opentrons", version=1
    )
    tiprack_p300 = protocol.load_labware(
        "opentrons_96_tiprack_300ul", TIPRACK_P300_SLOT, namespace="opentrons", version=1
    )
    plate = protocol.load_labware(PLATE_LABWARE, PLATE_SLOT, namespace="custom_beta", version=1)
    temp_block = temperature_module.load_labware(TEMP_BLOCK_LABWARE, namespace="custom_beta", version=1)

    # Instruments
    p20 = protocol.load_instrument("p20_single_gen2", "left", tip_racks=[tiprack_p20])
    p300 = protocol.load_instrument("p300_single_gen2", "right", tip_racks=[tiprack_p300])

    # Well references
    stock_wells = {name: temp_block.wells_by_name()[name] for name in ALL_STOCKS}
    oil_well = temp_block.wells_by_name()[OIL_WELL_NAME]
    dest_map = _assign_destination_wells(plate)
    active_dest_wells = _flatten_active_destination_wells(dest_map)

    # Optional liquid annotations
    temp_block.load_liquid(
        wells=ROW_A_STOCKS,
        liquid=protocol.define_liquid("water_10ul", display_color="#6cb6ff"),
        volume=ROW_A_WATER_UL,
    )
    temp_block.load_liquid(
        wells=ROW_B_STOCKS,
        liquid=protocol.define_liquid("water_20ul", display_color="#72b9ca"),
        volume=ROW_B_WATER_UL,
    )
    temp_block.load_liquid(
        wells=[OIL_WELL_NAME],
        liquid=protocol.define_liquid("oil", display_color="#d8c516"),
        volume=SRC_OIL_VOL_UL,
    )

    # Step 0: heat, hold, pause
    temperature_module.set_temperature(HOLD_TEMP_C)
    protocol.delay(minutes=HOLD_MIN)
    protocol.pause(msg="Temperature hold complete at 60C. Confirm setup, then resume.")

    # Step 1: overlay all stock wells with 200 uL oil
    p300.pick_up_tip()
    p300.flow_rate.aspirate = 30
    p300.flow_rate.dispense = 30
    for stock_name in ALL_STOCKS:
        p300.aspirate(OIL_OVERLAY_PER_STOCK_UL, oil_well.top(STOCK_ASP_OFFSET_MM))
        p300.dispense(OIL_OVERLAY_PER_STOCK_UL, stock_wells[stock_name].top(STOCK_ASP_OFFSET_MM))
    p300.drop_tip()

    # Step 2: prefill only active destination wells with 40 uL oil using P20
    p20.pick_up_tip()
    p20.flow_rate.aspirate = 10
    p20.flow_rate.dispense = 10
    for _ in range(2):
        for well in active_dest_wells:
            p20.aspirate(20, oil_well.top(STOCK_ASP_OFFSET_MM))
            p20.dispense(20, well.top(PLATE_DISP_OFFSET_MM))
    p20.drop_tip()

    # Step 3: per-stock emulsion mix + dispense tests
    for row_stocks in [ROW_A_STOCKS, ROW_B_STOCKS]:
        for idx, stock_name in enumerate(row_stocks):
            cycles = MIX_CYCLES_PER_ROW[idx]
            stock = stock_wells[stock_name]

            protocol.comment(
                f"Stock {stock_name}: mix {cycles} cycles at {MIX_SPEED_UL_S} uL/s. "
                f"Dest wells: {[w.well_name for w in dest_map[stock_name]]}"
            )

            # Mix and P300 transfer profile
            p300.pick_up_tip()
            p300.flow_rate.aspirate = MIX_SPEED_UL_S
            p300.flow_rate.dispense = MIX_SPEED_UL_S
            p300.mix(cycles, MIX_VOL_UL, stock.top(STOCK_ASP_OFFSET_MM))
            p300.aspirate(P300_ASP_FROM_STOCK_UL, stock.top(STOCK_ASP_OFFSET_MM))
            p300.touch_tip(stock, radius=0.9, v_offset=-2, speed=20)
            p300.flow_rate.dispense = 5
            p300.dispense(P300_DISP_TO_PLATE_UL, dest_map[stock_name][0].top(PLATE_DISP_OFFSET_MM))
            p300.drop_tip()

            # P20 profiles on the same emulsion
            _run_p20_dispense_profiles(p20, stock, dest_map[stock_name][1:])
