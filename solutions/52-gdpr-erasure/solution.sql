DELETE FROM ex52.orders WHERE customer_id IN (SELECT customer_id FROM ex52.gdpr_requests);
