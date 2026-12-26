SELECT count(), sum(tripId % 1000003), sum(toUnixTimestamp(pickupTime)), sum(toUnixTimestamp(dropoffTime)),
       round(sum(fareUsd), 0), round(sum(tipUsd), 0), round(sum(distanceMiles), 0), sum(pickupZone), sum(paymentType)
FROM file('ex19/trips.parquet')
