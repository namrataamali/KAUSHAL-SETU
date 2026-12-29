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
