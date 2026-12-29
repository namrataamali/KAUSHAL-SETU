
USE kaushal_setu;

-- 1. Policy indicator foundation

CREATE OR REPLACE VIEW v_policy_indicator_base AS

WITH neet_gender AS (
    SELECT
        year,
        geography,
        MAX(CASE WHEN gender = 'Male'
            THEN percentage END) AS male_neet_rate,
        MAX(CASE WHEN gender = 'Female'
            THEN percentage END) AS female_neet_rate
    FROM a_fact_neet
    WHERE age_group = '15-29'
      AND residence = 'All'
      AND geography <> 'All India'
    GROUP BY year, geography
)

SELECT
    s.year,
    s.geography,
    s.geography_level,
    s.age_group,
    s.education_training_participation,

    100 - s.education_training_participation
        AS education_training_nonparticipation,

    s.unemployment_rate,
    s.neet_rate,
    n.male_neet_rate,
    n.female_neet_rate,

    n.female_neet_rate - n.male_neet_rate
        AS neet_gender_gap_pp,

    ABS(n.female_neet_rate - n.male_neet_rate)
        AS absolute_neet_gender_gap_pp,

    s.diagnosis,

    CASE
        WHEN s.education_training_participation IS NULL
          OR s.unemployment_rate IS NULL
          OR n.male_neet_rate IS NULL
          OR n.female_neet_rate IS NULL
        THEN 'Insufficient Data'
        ELSE 'Complete'
    END AS completeness_status,

    'Statistical Precision Pending'
        AS reliability_status

FROM v_state_problem_diagnosis s

LEFT JOIN neet_gender n
    ON s.year = n.year
    AND s.geography = n.geography

WHERE s.residence = 'All'
  AND s.gender = 'All'
  AND s.age_group = '15-29'
  AND s.geography <> 'All India';


-- 2. Normalize indicators

CREATE OR REPLACE VIEW v_policy_normalized_scores AS

WITH bounds AS (
    SELECT
        year,
        MIN(education_training_nonparticipation) AS access_min,
        MAX(education_training_nonparticipation) AS access_max,
        MIN(unemployment_rate) AS employment_min,
        MAX(unemployment_rate) AS employment_max,
        MIN(absolute_neet_gender_gap_pp) AS inclusion_min,
        MAX(absolute_neet_gender_gap_pp) AS inclusion_max
    FROM v_policy_indicator_base
    WHERE completeness_status = 'Complete'
    GROUP BY year
)

SELECT
    p.*,

    CASE WHEN completeness_status = 'Complete'
    THEN ROUND(
        100 * (education_training_nonparticipation - access_min)
        / NULLIF(access_max - access_min, 0), 4
    ) END AS access_priority_score,

    CASE WHEN completeness_status = 'Complete'
    THEN ROUND(
        100 * (unemployment_rate - employment_min)
        / NULLIF(employment_max - employment_min, 0), 4
    ) END AS employment_priority_score,

    CASE WHEN completeness_status = 'Complete'
    THEN ROUND(
        100 * (absolute_neet_gender_gap_pp - inclusion_min)
        / NULLIF(inclusion_max - inclusion_min, 0), 4
    ) END AS inclusion_priority_score

FROM v_policy_indicator_base p
LEFT JOIN bounds b ON p.year = b.year;


-- 3. Policy scenarios

CREATE OR REPLACE VIEW v_policy_scenarios AS

SELECT
    'BAL' AS scenario_code,
    'Balanced Priorities' AS scenario_name,
    40 AS access_weight,
    40 AS employment_weight,
    20 AS inclusion_weight

UNION ALL

SELECT 'ACC', 'Education and Training First',
       70, 15, 15

UNION ALL

SELECT 'EMP', 'Employment First',
       15, 70, 15

UNION ALL

SELECT 'INC', 'Social Inclusion First',
       15, 15, 70

UNION ALL

SELECT 'EQL', 'Equal Priorities',
       1, 1, 1;


-- 4. Scenario simulation

CREATE OR REPLACE VIEW v_policy_scenario_results AS

WITH scores AS (
    SELECT
        p.*,
        s.scenario_code,
        s.scenario_name,
        s.access_weight,
        s.employment_weight,
        s.inclusion_weight,

        ROUND(
            (
                access_priority_score * access_weight
                + employment_priority_score * employment_weight
                + inclusion_priority_score * inclusion_weight
            )
            / NULLIF(
                access_weight + employment_weight
                + inclusion_weight, 0
            ), 4
        ) AS policy_priority_score

    FROM v_policy_normalized_scores p
    CROSS JOIN v_policy_scenarios s
)

SELECT
    *,
    CASE WHEN policy_priority_score IS NOT NULL
    THEN DENSE_RANK() OVER (
        PARTITION BY year, scenario_code
        ORDER BY policy_priority_score DESC
    ) END AS provisional_priority_rank,

    'Exploratory - Not a Policy Impact Prediction'
        AS interpretation_status

FROM scores;


-- 5. Scenario sensitivity

CREATE OR REPLACE VIEW v_policy_sensitivity AS

SELECT
    year,
    geography,
    COUNT(policy_priority_score) AS available_scenarios,

    MAX(CASE WHEN scenario_code = 'BAL'
        THEN policy_priority_score END) AS baseline_score,

    MAX(CASE WHEN scenario_code = 'BAL'
        THEN provisional_priority_rank END) AS baseline_rank,

    MIN(provisional_priority_rank) AS highest_priority_rank,
    MAX(provisional_priority_rank) AS lowest_priority_rank,

    MAX(provisional_priority_rank)
        - MIN(provisional_priority_rank)
        AS rank_sensitivity,

    MIN(policy_priority_score) AS minimum_scenario_score,
    MAX(policy_priority_score) AS maximum_scenario_score,

    MAX(policy_priority_score)
        - MIN(policy_priority_score)
        AS score_sensitivity

FROM v_policy_scenario_results
GROUP BY year, geography;


-- 6. Evidence-linked policy review

CREATE OR REPLACE VIEW v_policy_action_intelligence AS

SELECT
    p.*,

    CASE
        WHEN access_priority_score IS NULL
          OR employment_priority_score IS NULL
          OR inclusion_priority_score IS NULL
        THEN 'Insufficient Evidence'

        WHEN access_priority_score >
             GREATEST(employment_priority_score,
                      inclusion_priority_score)
        THEN 'Education and Training Review'

        WHEN employment_priority_score >
             GREATEST(access_priority_score,
                      inclusion_priority_score)
        THEN 'Employment Review'

        WHEN inclusion_priority_score >
             GREATEST(access_priority_score,
                      employment_priority_score)
        THEN 'Social Inclusion Review'

        ELSE 'Multiple Priority Areas'
    END AS primary_review_area

FROM v_policy_normalized_scores p;


-- 7. Verify all six modules

SELECT 'Policy Indicator Base' AS module,
       COUNT(*) AS records
FROM v_policy_indicator_base

UNION ALL
SELECT 'Normalized Scores', COUNT(*)
FROM v_policy_normalized_scores

UNION ALL
SELECT 'Policy Scenarios', COUNT(*)
FROM v_policy_scenarios

UNION ALL
SELECT 'Scenario Results', COUNT(*)
FROM v_policy_scenario_results

UNION ALL
SELECT 'Sensitivity Intelligence', COUNT(*)
FROM v_policy_sensitivity

UNION ALL
SELECT 'Policy Action Intelligence', COUNT(*)
FROM v_policy_action_intelligence;
