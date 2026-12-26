from chlings.checks import is_nullable, is_int, is_numeric, is_date_like, is_compact_text, type_name, split_key

HEADER = ["product_id", "sku", "name", "category", "price", "in_stock", "launched_on", "weight_kg"]

def check(c):
    t = c.need_table("products")
    c.expect(t["engine"].endswith("MergeTree"), f"Expected a MergeTree table; found {t['engine']}.")
    cols = c.columns("products")
    names = [x["name"] for x in cols]
    c.expect(names == HEADER, f"Columns must match the file header exactly (names and order). "
             f"Found: {', '.join(names)}.", ok="column names and order match the file")
    ty = {x["name"]: x["type"] for x in cols}
    nul = [n for n, tt in ty.items() if is_nullable(tt)]
    c.expect(not nul, f"These columns are Nullable but should not be: {', '.join(nul)}.", ok="no Nullable columns")
    c.expect(is_int(ty["product_id"]), f"product_id should be an integer type; found {ty['product_id']}.")
    c.expect(is_numeric(ty["price"]) and not is_int(ty["price"]), f"price should be a numeric type with decimals; found {ty['price']}.")
    c.expect(type_name(ty["in_stock"]) in ("Bool", "UInt8"), f"in_stock should be Bool or UInt8; found {ty['in_stock']}.")
    c.expect(is_date_like(ty["launched_on"]) and type_name(ty["launched_on"]) in ("Date", "Date32"),
             f"launched_on should be a date type; found {ty['launched_on']}.")
    c.expect(is_compact_text(ty["category"]), f"category has few distinct values and should use a "
             f"low-cardinality type; found {ty['category']}.")
    c.expect(is_numeric(ty["weight_kg"]) and not is_int(ty["weight_kg"]), f"weight_kg should be numeric with decimals; found {ty['weight_kg']}.")
    c.ok("column types are appropriate")
    pk = split_key(t["primary_key"])
    c.expect(pk and pk[0] == "product_id", f"Primary key should start with product_id; found ({t['primary_key']}).",
             ok="primary key starts with product_id")
    n, s = c.q("SELECT count(), sum(toFloat64(price)) FROM ex04.products")[0]
    en, es = c.q("SELECT count(), sum(price) FROM file('ex04/products.csv', 'CSVWithNames')")[0]
    c.expect(n == en, f"Expected {en:,} rows loaded from the file; found {n:,}.")
    c.expect(abs(s - es) < 0.01 * max(1, en), "Row count matches but the price values differ from the file.",
             ok=f"all {en:,} rows loaded")
