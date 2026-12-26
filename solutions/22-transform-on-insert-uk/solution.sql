INSERT INTO ex22.sales
WITH splitByChar(' ', postcode) AS pc
SELECT
    replaceRegexpAll(id, '[{}]', '') AS id,
    toUInt32(price),
    toDate(substring(date, 1, 10)),
    pc[1] AS postcode1,
    pc[2] AS postcode2,
    transform(type, ['T', 'S', 'D', 'F', 'O'], ['terraced', 'semi-detached', 'detached', 'flat', 'other'], 'other'),
    is_new = 'Y',
    transform(duration, ['F', 'L', 'U'], ['freehold', 'leasehold', 'unknown'], 'unknown'),
    town
FROM ex22.raw;
