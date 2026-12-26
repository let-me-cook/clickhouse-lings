CREATE VIEW ex33.answer AS
SELECT domainWithoutWWW(url) AS domain, count() AS hits
FROM ex33.web_logs
WHERE status = 200 AND position(path(url), '/checkout') > 0
GROUP BY domain
ORDER BY hits DESC, domain
LIMIT 5
