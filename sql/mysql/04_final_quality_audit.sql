
USE kaushal_setu;

SELECT 'Base table count' AS quality_check,
       COUNT(*) AS actual, 39 AS expected
FROM information_schema.tables
WHERE table_schema = 'kaushal_setu'
AND table_type = 'BASE TABLE'

UNION ALL

SELECT 'Total view count', COUNT(*), 59
FROM information_schema.views
WHERE table_schema = 'kaushal_setu'

UNION ALL

SELECT 'Incomplete policy indicators', COUNT(*), 0
FROM v_policy_indicator_base
WHERE completeness_status <> 'Complete'

UNION ALL

SELECT 'Invalid normalized scores', COUNT(*), 0
FROM v_policy_normalized_scores
WHERE access_priority_score NOT BETWEEN 0 AND 100
OR employment_priority_score NOT BETWEEN 0 AND 100
OR inclusion_priority_score NOT BETWEEN 0 AND 100
OR access_priority_score IS NULL
OR employment_priority_score IS NULL
OR inclusion_priority_score IS NULL

UNION ALL

SELECT 'Invalid scenario scores', COUNT(*), 0
FROM v_policy_scenario_results
WHERE policy_priority_score NOT BETWEEN 0 AND 100
OR policy_priority_score IS NULL

UNION ALL

SELECT 'Duplicate scenario keys', COUNT(*), 0
FROM (
    SELECT year, geography, scenario_code
    FROM v_policy_scenario_results
    GROUP BY year, geography, scenario_code
    HAVING COUNT(*) > 1
) d

UNION ALL

SELECT 'Incorrect scenario coverage', COUNT(*), 0
FROM v_policy_sensitivity
WHERE available_scenarios <> 5

UNION ALL

SELECT 'National aggregate in policy model', COUNT(*), 0
FROM v_policy_indicator_base
WHERE geography = 'All India'

UNION ALL

SELECT 'Incomplete state diagnosis', COUNT(*), 3
FROM v_state_problem_diagnosis
WHERE education_training_participation IS NULL
OR unemployment_rate IS NULL
OR neet_rate IS NULL

UNION ALL

SELECT 'Incomplete hidden gap records', COUNT(*), 30
FROM v_hidden_gap_detector
WHERE male_rate IS NULL
OR female_rate IS NULL

UNION ALL

SELECT 'Incomplete NEET mosaic records', COUNT(*), 40
FROM v_untapped_talent_mosaic
WHERE neet_education_share IS NULL

UNION ALL

SELECT 'Invalid employment protection logic', COUNT(*), 0
FROM v_employment_quality_intelligence
WHERE triple_protection_gap > no_written_contract
OR triple_protection_gap > no_paid_leave
OR triple_protection_gap > no_social_security;
