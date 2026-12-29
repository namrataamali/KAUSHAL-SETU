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
