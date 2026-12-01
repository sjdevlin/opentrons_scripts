from opentrons import protocol_api

metadata = {
    "protocolName": "TC GEN1: 90C hold for 20mins then 0.1C per min to 25C; lid tracks +10C (clamped)",
    "author": "s. devlin",
    "description": "Block to 90C for 5 min then step down 0.1C each minute to 25C. Lid = block+10C, clamped to 37-110C.",
    "apiLevel": "2.27",
}

# User parameters
START_TEMP_C = 90.0
START_HOLD_MIN = 20
END_TEMP_C = 25.0
STEP_C = 0.1 # changed from 0.2 to 0.1 to make the cooling slower and more gradual
STEP_HOLD_SEC = 60
LID_OFFSET_C = 10.0

# GEN1 limits (important: lid min is 37C)
BLOCK_MIN_C = 4.0
BLOCK_MAX_C = 99.0
LID_MIN_C = 37.0
LID_MAX_C = 105.0  # changed from 110


def clamp(val, lo, hi):
    return max(lo, min(hi, val))


def lid_target_for_block(block_temp_c):
    # Keep lid about +10C where possible, but respect GEN1 lid minimum
    return clamp(block_temp_c + LID_OFFSET_C, LID_MIN_C, LID_MAX_C)


def round_1dp(x):
    # Avoid float display/accumulation issues
    return round(x + 0.001, 1)


def run(protocol: protocol_api.ProtocolContext):
    tc = protocol.load_module("thermocycler")
    protocol.comment("Thermocycler loaded. Starting program.")

    # Close lid (safe if already closed)
    try:
        tc.close_lid()
    except Exception:
        protocol.comment("close_lid skipped (already closed or not supported in current state).")

    # Initial clamp
    start_block = clamp(START_TEMP_C, BLOCK_MIN_C, BLOCK_MAX_C)
    start_lid = lid_target_for_block(start_block)

    protocol.comment("Set lid to %.1fC; set block to %.1fC; hold %d min."
                     % (start_lid, start_block, START_HOLD_MIN))
    tc.set_lid_temperature(start_lid)
    tc.set_block_temperature(start_block, hold_time_minutes=START_HOLD_MIN)

    # Step count (deterministic)
    total_drop = start_block - END_TEMP_C
    if total_drop < 0:
        protocol.comment("END_TEMP_C is above START_TEMP_C. No cooling steps will run.")
        total_steps = 0
    else:
        total_steps = int(round(total_drop / STEP_C))

    # Staircase cooling: each minute reduce by STEP_C
    for i in range(total_steps):
        target_block = round_1dp(start_block - (i + 1) * STEP_C)
        if target_block < END_TEMP_C:
            target_block = END_TEMP_C

        target_block = clamp(target_block, BLOCK_MIN_C, BLOCK_MAX_C)
        target_lid = lid_target_for_block(target_block)

        protocol.comment("Step %d/%d: block %.1fC for %ds; lid %.1fC"
                         % (i + 1, total_steps, target_block, STEP_HOLD_SEC, target_lid))

        # Update lid first
        tc.set_lid_temperature(target_lid)
        tc.set_block_temperature(target_block, hold_time_seconds=STEP_HOLD_SEC)

        if target_block <= END_TEMP_C:
            break

    protocol.comment("Done. Deactivating block and lid, keep lid closed.")
    tc.deactivate_lid()
    tc.deactivate_block()

