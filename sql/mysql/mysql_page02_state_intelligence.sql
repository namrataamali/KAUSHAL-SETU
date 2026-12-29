USE kaushal_setu;


-- MODULE 1: State labour market intelligence

CREATE OR REPLACE VIEW v_state_labour_intelligence AS

SELECT
    year,
    geography,
    geography_level,
    age_group,
    residence,
    gender,

    MAX(CASE WHEN indicator = 'LFPR' THEN percentage ELSE NULL END) AS lfpr,

    MAX(CASE WHEN indicator = 'WPR' THEN percentage ELSE NULL END) AS wpr,

    MAX(CASE WHEN indicator = 'UR' THEN percentage ELSE NULL END) AS unemployment_rate

FROM a_fact_labour_market

GROUP BY
    year, geography, geography_level,
    age_group, residence, gender;


-- MODULE 2: State problem diagnosis
-- Uses comparable published youth indicators.

CREATE OR REPLACE VIEW v_state_problem_diagnosis AS

WITH state_metrics AS (

    SELECT
        l.year,
        l.geography,
        l.geography_level,
        l.age_group,
        l.residence,
        l.gender,
        l.lfpr,
        l.wpr,
        l.unemployment_rate,
        e.percentage AS education_training_participation,
        n.percentage AS neet_rate

    FROM v_state_labour_intelligence l

    LEFT JOIN a_fact_education_training e
        ON l.year = e.year
        AND l.geography = e.geography
        AND l.age_group = e.age_group
        AND l.residence = e.residence
        AND l.gender = e.gender

    LEFT JOIN a_fact_neet n
        ON l.year = n.year
        AND l.geography = n.geography
        AND l.age_group = n.age_group
        AND l.residence = n.residence
        AND l.gender = n.gender

    WHERE l.age_group = '15-29'
),

benchmarks AS (

    SELECT *
    FROM state_metrics
    WHERE geography = 'All India'

)

SELECT
    s.*,

    b.education_training_participation
        AS national_participation_benchmark,

    b.unemployment_rate
        AS national_unemployment_benchmark,

    b.neet_rate
        AS national_neet_benchmark,

    s.education_training_participation
        - b.education_training_participation
        AS participation_gap_pp,

    s.unemployment_rate - b.unemployment_rate
        AS unemployment_gap_pp,

    s.neet_rate - b.neet_rate
        AS neet_gap_pp,

    CASE

        WHEN s.education_training_participation IS NULL
          OR s.unemployment_rate IS NULL
          OR b.education_training_participation IS NULL
          OR b.unemployment_rate IS NULL
            THEN 'Insufficient Data'

        WHEN s.education_training_participation
                < b.education_training_participation
         AND s.unemployment_rate > b.unemployment_rate
            THEN 'Dual Challenge'

        WHEN s.education_training_participation
                >= b.education_training_participation
         AND s.unemployment_rate > b.unemployment_rate
            THEN 'Employment Review'

        WHEN s.education_training_participation
                < b.education_training_participation
         AND s.unemployment_rate <= b.unemployment_rate
            THEN 'Access Review'

        ELSE 'Potential Benchmark'

    END AS diagnosis

FROM state_metrics s

JOIN benchmarks b
    ON s.year = b.year
    AND s.age_group = b.age_group
    AND s.residence = b.residence
    AND s.gender = b.gender

WHERE s.geography <> 'All India';


-- MODULE 3: Regional employment structure

CREATE OR REPLACE VIEW v_state_employment_structure AS

SELECT
    e.year,
    e.geography,
    e.geography_level,
    e.residence,
    e.gender,
    e.self_employed_share,
    e.regular_salaried_share,
    e.casual_labour_share,
    e.household_helper_share,
    e.helper_within_self_employment_pct,

    i.dominant_industry_code,
    d.industry_name AS dominant_industry,
    i.dominant_industry_share,
    i.dominant_industry_tie_count,
    i.dominant_industry_tied_codes,
    i.employment_hhi,
    i.effective_number_of_industries,
    i.diversification_index,
    i.top_3_industry_share

FROM a_fact_employment_composition e

LEFT JOIN a_fact_industry_concentration i
    ON e.year = i.year
    AND e.geography = i.geography
    AND e.residence = i.residence
    AND e.gender = i.gender

LEFT JOIN a_dim_industry d
    ON i.dominant_industry_code = d.industry_code;


-- MODULE 4: Government programme intelligence

CREATE OR REPLACE VIEW v_state_programme_intelligence AS

SELECT
    p.geography,
    p.geography_level,

    p.snapshot_date AS pmkvy_snapshot_date,
    k.snapshot_date AS pmkk_snapshot_date,

    p.enrolled,
    p.trained,
    p.ongoing,
    p.assessed,
    p.certified,

    p.trained_to_enrolled_pct,
    p.assessed_to_trained_pct,
    p.certified_to_assessed_pct,
    p.certified_to_trained_pct,

    p.placement_data_status,

    k.total_districts,
    k.districts_with_allocation,
    k.districts_without_allocation,
    k.district_allocation_coverage_pct,

    k.centres_allocated,
    k.centres_established,
    k.centres_not_established,
    k.centre_establishment_pct

FROM a_fact_pmkvy_progress p

LEFT JOIN a_fact_pmkk_infrastructure k
    ON p.geography = k.geography;


-- Verify all four modules

SELECT 'State labour intelligence' AS module,
       COUNT(*) AS records
FROM v_state_labour_intelligence

UNION ALL

SELECT 'State problem diagnosis', COUNT(*)
FROM v_state_problem_diagnosis

UNION ALL

SELECT 'Regional employment structure', COUNT(*)
FROM v_state_employment_structure

UNION ALL

SELECT 'Government programme intelligence', COUNT(*)
FROM v_state_programme_intelligence;
