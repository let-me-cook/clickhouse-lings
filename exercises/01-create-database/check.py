def check(c):
    db = "ex01_marketing"
    r = c.q(f"SELECT engine, comment FROM system.databases WHERE name = '{db}'")
    c.expect(r, f"Database `{db}` does not exist.")
    c.ok(f"database `{db}` exists")
    engine, comment = r[0]
    want = ("Atomic", "Shared", "Replicated") if c.cloud else ("Atomic",)   # Cloud substitutes its own
    c.expect(engine in want, f"Expected the Atomic engine; found {engine}.", ok=f"engine is {engine}")
    c.expect(comment == "Marketing analytics sandbox",
             f"Expected the comment 'Marketing analytics sandbox'; found {comment!r}.", ok="comment is set")
