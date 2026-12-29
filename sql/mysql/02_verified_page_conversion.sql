USE kaushal_setu;


-- 1. Training outcome intelligence

CREATE OR REPLACE VIEW v_training_outcome_intelligence AS

WITH outcomes AS (
    SELECT
        year,
        geography,
        age_group,
        residence,
        gender,
        training_type,

        MAX(CASE WHEN activity_status = 'Employed' THEN percentage ELSE NULL END) AS employed_share,

        MAX(CASE WHEN activity_status = 'Unemployed' THEN percentage ELSE NULL END) AS unemployed_share,

        MAX(CASE WHEN activity_status = 'Outside Labour Force' THEN percentage ELSE NULL END) AS outside_labour_force_share,

        MAX(sample_size) AS sample_size

    FROM a_fact_training_employment

    GROUP BY
        year, geography, age_group,
        residence, gender, training_type
)

SELECT *,
    unemployed_share + outside_labour_force_share
        AS not_employed_share,

    employed_share + unemployed_share
        AS labour_force_participation_rate,

    ROUND(
        100 * unemployed_share /
        NULLIF(employed_share + unemployed_share, 0),
        2
    ) AS unemployment_rate

FROM outcomes;


-- 2. Training field representation intelligence

CREATE OR REPLACE VIEW v_training_field_intelligence AS

WITH fields AS (
    SELECT
        f.year,
        f.geography,
        f.age_group,
        f.residence,
        f.gender,
        f.training_type,
        f.field_code,
        d.field_name,

        MAX(CASE WHEN f.activity_status = 'Employed' THEN f.percentage ELSE NULL END) AS employed_representation,

        MAX(CASE WHEN f.activity_status = 'Unemployed' THEN f.percentage ELSE NULL END) AS unemployed_representation,

        MAX(CASE WHEN f.activity_status = 'Outside Labour Force' THEN f.percentage ELSE NULL END) AS outside_labour_force_representation

    FROM a_fact_training_fields f

    JOIN a_dim_training_field d
        ON f.field_code = d.field_code

    GROUP BY
        f.year, f.geography, f.age_group,
        f.residence, f.gender, f.training_type,
        f.field_code, d.field_name
)

SELECT *,
    unemployed_representation - employed_representation
        AS representation_gap_pp,

    outside_labour_force_representation
        - employed_representation
        AS inactivity_representation_gap_pp

FROM fields;


-- 3. Certification intelligence

CREATE OR REPLACE VIEW v_certification_intelligence AS

WITH bodies AS (
    SELECT
        f.year,
        f.geography,
        f.age_group,
        f.residence,
        f.gender,
        f.training_type,
        f.certifying_body_code,
        d.certifying_body_name,

        MAX(CASE WHEN f.activity_status = 'Employed' THEN f.percentage ELSE NULL END) AS employed_representation,

        MAX(CASE WHEN f.activity_status = 'Unemployed' THEN f.percentage ELSE NULL END) AS unemployed_representation,

        MAX(CASE WHEN f.activity_status = 'Outside Labour Force' THEN f.percentage ELSE NULL END) AS outside_labour_force_representation

    FROM a_fact_certification f

    JOIN a_dim_certifying_body d
        ON f.certifying_body_code =
           d.certifying_body_code

    GROUP BY
        f.year, f.geography, f.age_group,
        f.residence, f.gender, f.training_type,
        f.certifying_body_code,
        d.certifying_body_name
)

SELECT *,
    unemployed_representation - employed_representation
        AS representation_gap_pp

FROM bodies;


-- 4. Education and employment intelligence

CREATE OR REPLACE VIEW v_education_paradox AS

SELECT
    f.year,
    f.geography,
    f.age_group,
    f.residence,
    f.gender,
    f.education_code,
    d.education_level,
    d.is_aggregate,

    MAX(CASE WHEN f.indicator = 'LFPR' THEN f.percentage ELSE NULL END) AS lfpr,

    MAX(CASE WHEN f.indicator = 'WPR' THEN f.percentage ELSE NULL END) AS wpr,

    MAX(CASE WHEN f.indicator = 'UR' THEN f.percentage ELSE NULL END) AS unemployment_rate

FROM a_fact_education_labour_market f

JOIN a_dim_education_level d
    ON f.education_code = d.education_code

GROUP BY
    f.year, f.geography, f.age_group,
    f.residence, f.gender, f.education_code,
    d.education_level, d.is_aggregate;


-- Verify view coverage

SELECT 'Training outcomes' AS module,
       COUNT(*) AS records
FROM v_training_outcome_intelligence

UNION ALL

SELECT 'Training fields', COUNT(*)
FROM v_training_field_intelligence

UNION ALL

SELECT 'Certification', COUNT(*)
FROM v_certification_intelligence

UNION ALL

SELECT 'Education paradox', COUNT(*)
FROM v_education_paradox;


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


USE kaushal_setu;


-- MODULE 1: Hidden Gap Detector

CREATE OR REPLACE VIEW v_hidden_gap_detector AS

WITH gender_metrics AS (

    SELECT
        year,
        geography,
        geography_level,
        age_group,
        residence,
        education_code,
        indicator,

        MAX(CASE WHEN gender = 'Male' THEN percentage ELSE NULL END) AS male_rate,

        MAX(CASE WHEN gender = 'Female' THEN percentage ELSE NULL END) AS female_rate,

        MAX(CASE WHEN gender = 'All' THEN percentage ELSE NULL END) AS combined_rate,

        MAX(
            source_quality_flag = 'Verified Source Discrepancy'
        ) AS has_source_discrepancy

    FROM a_fact_state_education_labour

    GROUP BY
        year, geography, geography_level,
        age_group, residence, education_code,
        indicator
)

SELECT
    g.*,
    d.education_level,
    d.is_aggregate,

    g.female_rate - g.male_rate
        AS female_minus_male_gap_pp,

    ABS(g.female_rate - g.male_rate)
        AS absolute_gender_gap_pp,

    CASE
        WHEN g.female_rate IS NULL
          OR g.male_rate IS NULL
            THEN 'Insufficient Data'

        WHEN g.indicator = 'UR'
            THEN CASE
                WHEN g.female_rate > g.male_rate
                    THEN 'Higher Female Unemployment'
                WHEN g.female_rate < g.male_rate
                    THEN 'Higher Male Unemployment'
                ELSE 'Equal Published Rates'
            END

        WHEN g.indicator IN ('LFPR', 'WPR')
            THEN CASE
                WHEN g.female_rate < g.male_rate
                    THEN 'Lower Female Participation'
                WHEN g.female_rate > g.male_rate
                    THEN 'Higher Female Participation'
                ELSE 'Equal Published Rates'
            END

        ELSE 'Review Required'

    END AS gap_direction

FROM gender_metrics g

JOIN a_dim_education_level d
    ON g.education_code = d.education_code;


-- MODULE 2: Social Inclusion Explorer

CREATE OR REPLACE VIEW v_social_inclusion_explorer AS

WITH social_metrics AS (

    SELECT
        year,
        geography,
        age_group,
        residence,
        social_group_code,
        indicator,

        MAX(CASE WHEN gender = 'Male' THEN percentage ELSE NULL END) AS male_rate,

        MAX(CASE WHEN gender = 'Female' THEN percentage ELSE NULL END) AS female_rate,

        MAX(CASE WHEN gender = 'All' THEN percentage ELSE NULL END) AS combined_rate

    FROM a_fact_social_inclusion

    GROUP BY
        year, geography, age_group,
        residence, social_group_code, indicator
)

SELECT
    s.*,
    d.social_group_name,
    d.is_aggregate,

    s.male_rate - s.female_rate
        AS male_minus_female_gap_pp,

    ABS(s.male_rate - s.female_rate)
        AS absolute_gender_gap_pp

FROM social_metrics s

JOIN a_dim_social_group d
    ON s.social_group_code = d.social_group_code;


-- MODULE 3: Untapped Talent Mosaic
-- Educational composition of the NEET population.
-- These are NOT education-specific NEET rates.

CREATE OR REPLACE VIEW v_untapped_talent_mosaic AS

SELECT
    n.year,
    n.geography,
    n.geography_level,
    n.age_group,
    n.residence,
    n.gender,
    n.education_code,
    d.education_level,
    n.percentage AS neet_education_share,
    n.population_base,
    n.data_status,
    n.source_quality_flag,

    CASE
        WHEN n.education_code IN ('DIP', 'GRAD', 'PG')
            THEN 'Diploma and Higher Education'

        WHEN n.education_code IN ('SEC', 'HSEC')
            THEN 'Secondary and Higher Secondary'

        WHEN n.education_code IN ('NL', 'PRI', 'MID')
            THEN 'Below Secondary'

        ELSE 'Review Required'

    END AS education_band

FROM a_fact_neet_education n

JOIN a_dim_education_level d
    ON n.education_code = d.education_code

WHERE n.is_aggregate = false;


-- MODULE 4: Employment Quality Intelligence

CREATE OR REPLACE VIEW v_employment_quality_intelligence AS

SELECT
    year,
    geography,
    geography_level,
    residence,
    gender,
    population_base,

    MAX(CASE WHEN indicator = 'No Written Contract' THEN percentage ELSE NULL END) AS no_written_contract,

    MAX(CASE WHEN indicator = 'No Paid Leave Eligibility' THEN percentage ELSE NULL END) AS no_paid_leave,

    MAX(CASE WHEN indicator = 'No Specified Social Security' THEN percentage ELSE NULL END) AS no_social_security,

    MAX(CASE WHEN indicator = 'Triple Protection Gap' THEN percentage ELSE NULL END) AS triple_protection_gap

FROM a_fact_employment_quality

GROUP BY
    year, geography, geography_level,
    residence, gender, population_base;


-- MODULE 5: Participation Barrier Decoder

CREATE OR REPLACE VIEW v_participation_barrier_decoder AS

WITH barriers AS (

    SELECT
        year,
        geography,
        geography_level,
        residence,
        reason,
        population_base,

        MAX(CASE WHEN gender = 'Male' THEN percentage ELSE NULL END) AS male_share,

        MAX(CASE WHEN gender = 'Female' THEN percentage ELSE NULL END) AS female_share,

        MAX(CASE WHEN gender = 'All' THEN percentage ELSE NULL END) AS combined_share

    FROM a_fact_labour_force_barriers

    GROUP BY
        year, geography, geography_level,
        residence, reason, population_base
)

SELECT *,
    female_share - male_share
        AS female_minus_male_gap_pp

FROM barriers;


-- MODULE 6: Professional Parity Intelligence

CREATE OR REPLACE VIEW v_professional_parity AS

SELECT
    year,
    geography,
    geography_level,
    residence,
    age_group,
    population_base,
    activity_status_basis,
    published_ratio AS female_per_100_male,
    female_representation_share_pct,
    signed_parity_gap,
    absolute_parity_distance,
    parity_status,
    data_status

FROM a_fact_professional_representation;


-- Module coverage

SELECT 'Hidden Gap Detector' AS module,
       COUNT(*) AS records
FROM v_hidden_gap_detector

UNION ALL

SELECT 'Social Inclusion Explorer', COUNT(*)
FROM v_social_inclusion_explorer

UNION ALL

SELECT 'Untapped Talent Mosaic', COUNT(*)
FROM v_untapped_talent_mosaic

UNION ALL

SELECT 'Employment Quality Intelligence', COUNT(*)
FROM v_employment_quality_intelligence

UNION ALL

SELECT 'Participation Barrier Decoder', COUNT(*)
FROM v_participation_barrier_decoder

UNION ALL

SELECT 'Professional Parity Intelligence', COUNT(*)
FROM v_professional_parity;
