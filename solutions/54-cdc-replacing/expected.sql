SELECT id, argMax(name, lsn) AS name, argMax(balance, lsn) AS balance
FROM ex54.cdc_events GROUP BY id HAVING argMax(op, lsn) != 'D'
