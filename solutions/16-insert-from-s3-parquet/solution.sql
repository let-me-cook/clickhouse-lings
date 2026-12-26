INSERT INTO ex16.crypto_prices
SELECT * FROM s3('https://learnclickhouse.s3.us-east-2.amazonaws.com/datasets/crypto_prices.parquet');
