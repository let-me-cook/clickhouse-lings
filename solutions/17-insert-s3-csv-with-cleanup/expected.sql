SELECT count(), sum(toUInt32OrZero(toString(approved_amount))), sum(toUInt32OrZero(toString(recommended_amount))),
       round(toFloat64(sum(toDecimal64(toString(actual_amount), 2))), 0),
       sum(cityHash64(trimBoth(splitByChar('(', toString(program))[1]), trimBoth(splitByChar(')', splitByChar('(', toString(program))[2])[1]))),
       sum(cityHash64(toString(fund_type), toString(fiscal_year)))
FROM lings_data.operating_budget_raw
