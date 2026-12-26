from chlings.checks import is_nullable, is_int, int_bytes, type_name, is_compact_text, is_lowcard, base_type

MAX_RATIO = 0.90
FP = ("SELECT count(), sum(toUInt64(price)), sum(toUInt32(toDate(date))), uniqExact(toString(town)), "
      "countIf(toString(type) = 'flat'), sum(toUInt8(is_new)), countIf(toString(duration) = 'leasehold'), "
      "sum(cityHash64(toString(postcode1), toString(postcode2), addr1, street)) FROM ex05.{t}")

def check(c):
    c.need_table("sales")
    ty = c.need_columns("sales", ["price", "date", "postcode1", "postcode2", "type", "is_new", "duration",
                                  "addr1", "addr2", "street", "locality", "town", "district", "county"])
    nul = [n for n, t in ty.items() if is_nullable(t)]
    c.expect(not nul, f"Nullable columns found: {', '.join(nul)}.", ok="no Nullable columns")
    c.expect(is_int(ty["price"]) and type_name(ty["price"]).startswith("UInt"),
             f"price should be an unsigned integer; found {ty['price']}.")
    mx = c.scalar("SELECT max(toUInt64(price)) FROM ex05.sales_raw")
    fits = {1: 2**8, 2: 2**16, 4: 2**32, 8: 2**64}
    smallest = min(b for b, lim in fits.items() if mx < lim)
    c.expect(int_bytes(ty["price"]) == smallest, f"price uses {int_bytes(ty['price'])} bytes per value; "
             "a smaller unsigned integer type would fit every value.", ok="price uses the smallest fitting type")
    c.expect(type_name(ty["date"]) in ("Date", "Date32"), f"date should be a date type; found {ty['date']}.")
    c.expect(type_name(ty["is_new"]) in ("Bool", "UInt8"), f"is_new should be Bool or UInt8; found {ty['is_new']}.")
    for col in ("type", "duration"):
        c.expect(is_compact_text(ty[col]), f"{col} should be an Enum or LowCardinality; found {ty[col]}.")
    for col in ("postcode1", "postcode2", "locality", "town", "district", "county"):
        c.expect(is_lowcard(ty[col]) and base_type(ty[col]) == "String",
                 f"{col} should be LowCardinality(String); found {ty[col]}.")
    c.ok("column types meet the rules")
    mine = c.q(FP.format(t="sales"))[0]
    want = c.q(FP.format(t="sales_raw"))[0]
    c.expect(mine[0] == want[0], f"Expected {want[0]:,} rows; found {mine[0]:,}.")
    c.expect(mine == want, "Row count matches but some values differ from sales_raw "
             "(price, date, town, type, is_new, duration, postcodes or addresses).", ok="data identical to sales_raw")
    c.run("OPTIMIZE TABLE ex05.sales FINAL")
    mine_b, raw_b = c.compressed_bytes("sales"), c.compressed_bytes("sales_raw")
    ratio = mine_b / raw_b
    c.expect(ratio <= MAX_RATIO, f"ex05.sales uses {mine_b/1e6:.1f} MB compressed, {ratio:.0%} of sales_raw "
             f"({raw_b/1e6:.1f} MB); target is at most {MAX_RATIO:.0%}.", ok=f"compressed size is {ratio:.0%} of the raw table")
