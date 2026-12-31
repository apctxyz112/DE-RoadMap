SELECT
    DATE_TRUNC('month', search_date) AS month,
    search_term as role,
    COUNT(*) AS postings
FROM job_postings
Group BY month, role
ORDER BY month, role