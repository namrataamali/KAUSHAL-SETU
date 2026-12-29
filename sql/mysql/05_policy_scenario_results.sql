USE kaushal_setu;

SELECT
    geography,
    ROUND(access_priority_score, 2) AS access_score,
    ROUND(employment_priority_score, 2) AS employment_score,
    ROUND(inclusion_priority_score, 2) AS inclusion_score,
    ROUND(policy_priority_score, 2) AS priority_score,
    provisional_priority_rank
FROM v_policy_scenario_results
WHERE scenario_code = 'BAL'
ORDER BY provisional_priority_rank
LIMIT 10;