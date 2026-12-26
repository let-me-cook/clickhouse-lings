from chlings.checks import is_nullable, is_int, int_bytes, type_name, base_type, is_compact_text
import re

MAX_RATIO = 0.60
FP = ("SELECT count(), sum(toUnixTimestamp(pickup_datetime)), sum(toUnixTimestamp(dropoff_datetime)), "
      "sum(toUInt32OrZero(toString(pickup_location_id))), sum(toUInt32OrZero(toString(dropoff_location_id))), "
      "sum(toInt64(passenger_count)), sum(toInt64(payment_type)), round(sum(toFloat64(total_amount)), 0), "
      "round(sum(toFloat64(fare_amount)), 0), round(sum(toFloat64(tip_amount)), 0) FROM ex06.{t}")

def dec_ok(t):
    m = re.fullmatch(r"Decimal\((\d+), (\d+)\)", base_type(t))
    return bool(m) and int(m.group(2)) == 2 and int(m.group(1)) <= 18

def check(c):
    c.need_table("trips")
    cols = ["vendor_id", "pickup_datetime", "dropoff_datetime", "passenger_count", "trip_distance", "ratecode_id",
            "pickup_location_id", "dropoff_location_id", "payment_type", "fare_amount", "tip_amount", "total_amount"]
    ty = c.need_columns("trips", cols)
    nul = [n for n, t in ty.items() if is_nullable(t)]
    c.expect(not nul, f"Nullable columns found: {', '.join(nul)}.", ok="no Nullable columns")
    for col in ("pickup_datetime", "dropoff_datetime"):
        c.expect(ty[col].startswith("DateTime") and not ty[col].startswith("DateTime64(") or ty[col].startswith("DateTime64(0"),
                 f"{col} should have second precision; found {ty[col]}.")
    for col in ("passenger_count", "payment_type"):
        c.expect(is_int(ty[col]) and int_bytes(ty[col]) == 1, f"{col} should be a 1-byte integer; found {ty[col]}.")
    for col in ("pickup_location_id", "dropoff_location_id"):
        c.expect(is_int(ty[col]) and int_bytes(ty[col]) <= 2, f"{col} should be an integer of at most 2 bytes; found {ty[col]}.")
    for col in ("vendor_id", "ratecode_id"):
        c.expect((is_int(ty[col]) and int_bytes(ty[col]) == 1) or is_compact_text(ty[col]),
                 f"{col} should be a 1-byte integer or LowCardinality string; found {ty[col]}.")
    for col in ("fare_amount", "tip_amount", "total_amount"):
        c.expect(dec_ok(ty[col]), f"{col} should be an exact 2-decimal type of at most 8 bytes; found {ty[col]}.")
    c.expect(dec_ok(ty["trip_distance"]) or type_name(ty["trip_distance"]) == "Float32",
             f"trip_distance should be a 2-decimal Decimal or Float32; found {ty['trip_distance']}.")
    c.ok("column types meet the rules")
    mine = c.q(FP.format(t="trips"))[0]
    want = c.q(FP.format(t="trips_inferred"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows; found {mine[0]:,}.")
    c.expect(mine[:7] == want[:7], "Row count matches but timestamps, location ids, passenger counts or payment types "
             "differ from the inferred table.")
    # Money: allow up to 1 cent per row (casting Float64 to Decimal truncates rather than rounds).
    for i, col in ((7, "total_amount"), (8, "fare_amount"), (9, "tip_amount")):
        c.expect(abs(mine[i] - want[i]) <= 0.011 * want[0] + 1, f"{col} values differ from the inferred table by more than a cent per row.")
    c.ok("data matches")
    c.run("OPTIMIZE TABLE ex06.trips FINAL")
    mine_b, raw_b = c.compressed_bytes("trips"), c.compressed_bytes("trips_inferred")
    ratio = mine_b / raw_b
    c.expect(ratio <= MAX_RATIO, f"ex06.trips uses {mine_b/1e6:.1f} MB compressed, {ratio:.0%} of the inferred table "
             f"({raw_b/1e6:.1f} MB); target is at most {MAX_RATIO:.0%}.", ok=f"compressed size is {ratio:.0%} of the inferred table")
