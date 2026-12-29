USE kaushal_setu;

CREATE OR REPLACE VIEW `a_dim_certifying_body` AS
SELECT
    `certifying_body_code` AS `certifying_body_code`,
    `certifying_body_name` AS `certifying_body_name`,
    `original_source_label` AS `original_source_label`,
    `source` AS `source`
FROM `dim_certifying_body`;

CREATE OR REPLACE VIEW `a_dim_education_level` AS
SELECT
    `education_code` AS `education_code`,
    `education_level` AS `education_level`,
    CASE WHEN LOWER(TRIM(`is_aggregate`)) IN ('true','1','t') THEN 1 WHEN LOWER(TRIM(`is_aggregate`)) IN ('false','0','f') THEN 0 ELSE NULL END AS `is_aggregate`,
    CAST(`sort_order` AS SIGNED) AS `sort_order`,
    `source` AS `source`
FROM `dim_education_level`;

CREATE OR REPLACE VIEW `a_dim_employment_type` AS
SELECT
    `employment_type_code` AS `employment_type_code`,
    `employment_type_name` AS `employment_type_name`,
    `broad_employment_category` AS `broad_employment_category`,
    CAST(`sort_order` AS SIGNED) AS `sort_order`,
    `source` AS `source`
FROM `dim_employment_type`;

CREATE OR REPLACE VIEW `a_dim_industry` AS
SELECT
    `industry_code` AS `industry_code`,
    `industry_name` AS `industry_name`,
    `official_industry_description` AS `official_industry_description`,
    `broad_sector` AS `broad_sector`,
    `classification` AS `classification`,
    CAST(`sort_order` AS SIGNED) AS `sort_order`
FROM `dim_industry`;

CREATE OR REPLACE VIEW `a_dim_social_group` AS
SELECT
    `social_group_code` AS `social_group_code`,
    `social_group_name` AS `social_group_name`,
    `original_source_label` AS `original_source_label`,
    CASE WHEN LOWER(TRIM(`is_aggregate`)) IN ('true','1','t') THEN 1 WHEN LOWER(TRIM(`is_aggregate`)) IN ('false','0','f') THEN 0 ELSE NULL END AS `is_aggregate`,
    `source` AS `source`
FROM `dim_social_group`;

CREATE OR REPLACE VIEW `a_dim_training_field` AS
SELECT
    `field_code` AS `field_code`,
    `field_name` AS `field_name`,
    `official_description` AS `official_description`,
    `source` AS `source`
FROM `dim_training_field`;

CREATE OR REPLACE VIEW `a_fact_age_activity_detail` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `age_group` AS `age_group`,
    CASE WHEN LOWER(TRIM(`is_age_aggregate`)) IN ('true','1','t') THEN 1 WHEN LOWER(TRIM(`is_age_aggregate`)) IN ('false','0','f') THEN 0 ELSE NULL END AS `is_age_aggregate`,
    `activity_status_basis` AS `activity_status_basis`,
    `source` AS `source`,
    `activity_status_code` AS `activity_status_code`,
    `industry_code_range` AS `industry_code_range`,
    `measure_type` AS `measure_type`,
    `denominator` AS `denominator`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `published_value` AS `published_value`,
    `data_status` AS `data_status`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `source_cell` AS `source_cell`
FROM `fact_age_activity_detail`;

CREATE OR REPLACE VIEW `a_fact_age_activity_outcomes` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `age_group` AS `age_group`,
    CASE WHEN LOWER(TRIM(`is_age_aggregate`)) IN ('true','1','t') THEN 1 WHEN LOWER(TRIM(`is_age_aggregate`)) IN ('false','0','f') THEN 0 ELSE NULL END AS `is_age_aggregate`,
    `activity_status_basis` AS `activity_status_basis`,
    `source` AS `source`,
    `activity_status` AS `activity_status`,
    `population_base` AS `population_base`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `data_status` AS `data_status`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `source_cell` AS `source_cell`
FROM `fact_age_activity_outcomes`;

CREATE OR REPLACE VIEW `a_fact_age_labour_market` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `age_group` AS `age_group`,
    CASE WHEN LOWER(TRIM(`is_age_aggregate`)) IN ('true','1','t') THEN 1 WHEN LOWER(TRIM(`is_age_aggregate`)) IN ('false','0','f') THEN 0 ELSE NULL END AS `is_age_aggregate`,
    `activity_status_basis` AS `activity_status_basis`,
    `source` AS `source`,
    `indicator` AS `indicator`,
    `denominator` AS `denominator`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `data_status` AS `data_status`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `source_cell` AS `source_cell`
FROM `fact_age_labour_market`;

CREATE OR REPLACE VIEW `a_fact_age_samples` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `age_group` AS `age_group`,
    CASE WHEN LOWER(TRIM(`is_age_aggregate`)) IN ('true','1','t') THEN 1 WHEN LOWER(TRIM(`is_age_aggregate`)) IN ('false','0','f') THEN 0 ELSE NULL END AS `is_age_aggregate`,
    `activity_status_basis` AS `activity_status_basis`,
    `source` AS `source`,
    CAST(`sample_persons` AS SIGNED) AS `sample_persons`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `source_cell` AS `source_cell`
FROM `fact_age_samples`;

CREATE OR REPLACE VIEW `a_fact_certification` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `training_type` AS `training_type`,
    `certifying_body_code` AS `certifying_body_code`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `activity_status` AS `activity_status`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    CAST(`status_sample_count` AS SIGNED) AS `status_sample_count`,
    `activity_status_basis` AS `activity_status_basis`,
    `measure_type` AS `measure_type`
FROM `fact_certification`;

CREATE OR REPLACE VIEW `a_fact_certification_samples` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `training_type` AS `training_type`,
    `certifying_body_code` AS `certifying_body_code`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    CAST(`body_sample_count` AS SIGNED) AS `body_sample_count`
FROM `fact_certification_samples`;

CREATE OR REPLACE VIEW `a_fact_education_employment_detail` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `age_group` AS `age_group`,
    `education_code` AS `education_code`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `source` AS `source`,
    `activity_status_code` AS `activity_status_code`,
    `industry_code_range` AS `industry_code_range`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `measure_type` AS `measure_type`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_education_employment_detail`;

CREATE OR REPLACE VIEW `a_fact_education_labour_market` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `age_group` AS `age_group`,
    `education_code` AS `education_code`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `source` AS `source`,
    `indicator` AS `indicator`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `measure_type` AS `measure_type`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    CASE
        WHEN indicator = 'UR'
            THEN 'Labour Force'
        WHEN indicator IN ('LFPR', 'WPR')
            THEN 'Relevant Population'
        ELSE NULL
    END AS indicator_denominator
FROM `fact_education_labour_market`;

CREATE OR REPLACE VIEW `a_fact_education_outcomes` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `age_group` AS `age_group`,
    `education_code` AS `education_code`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `source` AS `source`,
    `activity_status` AS `activity_status`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_education_outcomes`;

CREATE OR REPLACE VIEW `a_fact_education_samples` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `age_group` AS `age_group`,
    `education_code` AS `education_code`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `source` AS `source`,
    CAST(`sample_persons` AS SIGNED) AS `sample_persons`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_education_samples`;

CREATE OR REPLACE VIEW `a_fact_education_training` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `indicator` AS `indicator`,
    `reference_period` AS `reference_period`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_education_training`;

CREATE OR REPLACE VIEW `a_fact_employment_composition` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    CAST(`self_employed_share` AS DECIMAL(30,10)) AS `self_employed_share`,
    CAST(`regular_salaried_share` AS DECIMAL(30,10)) AS `regular_salaried_share`,
    CAST(`casual_labour_share` AS DECIMAL(30,10)) AS `casual_labour_share`,
    CAST(`household_helper_share` AS DECIMAL(30,10)) AS `household_helper_share`,
    CAST(`helper_within_self_employment_pct` AS DECIMAL(30,10)) AS `helper_within_self_employment_pct`,
    CAST(`published_total` AS DECIMAL(30,10)) AS `published_total`
FROM `fact_employment_composition`;

CREATE OR REPLACE VIEW `a_fact_employment_quality` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `indicator` AS `indicator`,
    `original_indicator` AS `original_indicator`,
    `population_base` AS `population_base`,
    `industry_classification` AS `industry_classification`,
    `activity_status_basis` AS `activity_status_basis`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_employment_quality`;

CREATE OR REPLACE VIEW `a_fact_employment_quality_samples` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `indicator` AS `indicator`,
    `population_base` AS `population_base`,
    CAST(`published_indicator_sample_count` AS SIGNED) AS `published_indicator_sample_count`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_employment_quality_samples`;

CREATE OR REPLACE VIEW `a_fact_employment_structure` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `employment_type_code` AS `employment_type_code`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`
FROM `fact_employment_structure`;

CREATE OR REPLACE VIEW `a_fact_industry_concentration` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `dominant_industry_code` AS `dominant_industry_code`,
    CAST(`dominant_industry_share` AS DECIMAL(30,10)) AS `dominant_industry_share`,
    CAST(`dominant_industry_tie_count` AS SIGNED) AS `dominant_industry_tie_count`,
    `dominant_industry_tied_codes` AS `dominant_industry_tied_codes`,
    CAST(`top_3_industry_share` AS DECIMAL(30,10)) AS `top_3_industry_share`,
    CAST(`employment_hhi` AS DECIMAL(30,10)) AS `employment_hhi`,
    CAST(`effective_number_of_industries` AS DECIMAL(30,10)) AS `effective_number_of_industries`,
    CAST(`diversification_index` AS DECIMAL(30,10)) AS `diversification_index`,
    CAST(`industry_count` AS SIGNED) AS `industry_count`,
    `measure_type` AS `measure_type`,
    `source` AS `source`
FROM `fact_industry_concentration`;

CREATE OR REPLACE VIEW `a_fact_industry_employment` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `industry_code` AS `industry_code`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `industry_classification` AS `industry_classification`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_industry_employment`;

CREATE OR REPLACE VIEW `a_fact_job_search` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `measure_type` AS `measure_type`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `search_method_code` AS `search_method_code`,
    `search_method` AS `search_method`,
    `original_search_method` AS `original_search_method`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    CAST(`published_percentage` AS DECIMAL(30,10)) AS `published_percentage`,
    CAST(`published_total` AS DECIMAL(30,10)) AS `published_total`,
    `data_status` AS `data_status`,
    `source_quality_flag` AS `source_quality_flag`,
    `source_cell` AS `source_cell`
FROM `fact_job_search`;

CREATE OR REPLACE VIEW `a_fact_labour_force_barriers` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `reason` AS `reason`,
    `original_reason` AS `original_reason`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_labour_force_barriers`;

CREATE OR REPLACE VIEW `a_fact_labour_market` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `indicator` AS `indicator`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    CASE
        WHEN indicator = 'UR'
            THEN 'Labour Force'
        WHEN indicator IN ('LFPR', 'WPR')
            THEN 'Relevant Population'
        ELSE NULL
    END AS indicator_denominator
FROM `fact_labour_market`;

CREATE OR REPLACE VIEW `a_fact_neet` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `indicator` AS `indicator`,
    `activity_status_basis` AS `activity_status_basis`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_neet`;

CREATE OR REPLACE VIEW `a_fact_neet_education` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `measure_type` AS `measure_type`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `education_code` AS `education_code`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    CAST(`published_percentage` AS DECIMAL(30,10)) AS `published_percentage`,
    CAST(`published_total` AS DECIMAL(30,10)) AS `published_total`,
    CASE WHEN LOWER(TRIM(`is_aggregate`)) IN ('true','1','t') THEN 1 WHEN LOWER(TRIM(`is_aggregate`)) IN ('false','0','f') THEN 0 ELSE NULL END AS `is_aggregate`,
    `data_status` AS `data_status`,
    `source_quality_flag` AS `source_quality_flag`,
    `source_cell` AS `source_cell`
FROM `fact_neet_education`;

CREATE OR REPLACE VIEW `a_fact_pmkk_infrastructure` AS
SELECT
    `original_geography` AS `original_geography`,
    `scheme` AS `scheme`,
    `snapshot_date` AS `snapshot_date`,
    CAST(`total_districts` AS SIGNED) AS `total_districts`,
    CAST(`districts_with_allocation` AS SIGNED) AS `districts_with_allocation`,
    CAST(`centres_allocated` AS SIGNED) AS `centres_allocated`,
    CAST(`centres_established` AS SIGNED) AS `centres_established`,
    `source` AS `source`,
    `source_table` AS `source_table`,
    CAST(`pdf_page` AS SIGNED) AS `pdf_page`,
    `original_source_row` AS `original_source_row`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    CAST(`district_allocation_coverage_pct` AS DECIMAL(30,10)) AS `district_allocation_coverage_pct`,
    CAST(`centre_establishment_pct` AS DECIMAL(30,10)) AS `centre_establishment_pct`,
    CAST(`districts_without_allocation` AS SIGNED) AS `districts_without_allocation`,
    CAST(`centres_not_established` AS SIGNED) AS `centres_not_established`
FROM `fact_pmkk_infrastructure`;

CREATE OR REPLACE VIEW `a_fact_pmkvy_financial_progress` AS
SELECT
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `phase` AS `phase`,
    CAST(`phase_start_year` AS SIGNED) AS `phase_start_year`,
    CAST(`phase_end_year` AS SIGNED) AS `phase_end_year`,
    `component` AS `component`,
    CAST(`funds_released_crore` AS DECIMAL(30,10)) AS `funds_released_crore`,
    CAST(`funds_utilized_crore` AS DECIMAL(30,10)) AS `funds_utilized_crore`,
    CAST(`funds_difference_crore` AS DECIMAL(30,10)) AS `funds_difference_crore`,
    `currency` AS `currency`,
    `unit` AS `unit`,
    `snapshot_date` AS `snapshot_date`,
    `source` AS `source`,
    `source_table` AS `source_table`,
    CAST(`pdf_page` AS SIGNED) AS `pdf_page`,
    `original_source_row` AS `original_source_row`
FROM `fact_pmkvy_financial_progress`;

CREATE OR REPLACE VIEW `a_fact_pmkvy_phase_performance` AS
SELECT
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `phase` AS `phase`,
    CAST(`phase_start_year` AS SIGNED) AS `phase_start_year`,
    CAST(`phase_end_year` AS SIGNED) AS `phase_end_year`,
    `component` AS `component`,
    CAST(`stt_trained` AS SIGNED) AS `stt_trained`,
    CAST(`rpl_trained` AS DECIMAL(30,10)) AS `rpl_trained`,
    CAST(`special_project_trained` AS SIGNED) AS `special_project_trained`,
    CAST(`total_trained` AS SIGNED) AS `total_trained`,
    CAST(`total_certified` AS SIGNED) AS `total_certified`,
    CAST(`reported_placed` AS DECIMAL(30,10)) AS `reported_placed`,
    `rpl_data_status` AS `rpl_data_status`,
    `placement_data_status` AS `placement_data_status`,
    `placement_coverage` AS `placement_coverage`,
    `snapshot_date` AS `snapshot_date`,
    `source` AS `source`,
    `source_table` AS `source_table`,
    CAST(`pdf_page` AS SIGNED) AS `pdf_page`,
    `original_source_row` AS `original_source_row`
FROM `fact_pmkvy_phase_performance`;

CREATE OR REPLACE VIEW `a_fact_pmkvy_progress` AS
SELECT
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `scheme` AS `scheme`,
    `snapshot_date` AS `snapshot_date`,
    `source` AS `source`,
    `source_table` AS `source_table`,
    CAST(`pdf_page` AS SIGNED) AS `pdf_page`,
    `original_geography` AS `original_geography`,
    CAST(`source_record_count` AS SIGNED) AS `source_record_count`,
    `original_source_row` AS `original_source_row`,
    CAST(`enrolled` AS SIGNED) AS `enrolled`,
    CAST(`trained` AS SIGNED) AS `trained`,
    CAST(`ongoing` AS DECIMAL(30,10)) AS `ongoing`,
    CAST(`assessed` AS DECIMAL(30,10)) AS `assessed`,
    CAST(`certified` AS DECIMAL(30,10)) AS `certified`,
    CAST(`trained_to_enrolled_pct` AS DECIMAL(30,10)) AS `trained_to_enrolled_pct`,
    CAST(`assessed_to_trained_pct` AS DECIMAL(30,10)) AS `assessed_to_trained_pct`,
    CAST(`certified_to_assessed_pct` AS DECIMAL(30,10)) AS `certified_to_assessed_pct`,
    CAST(`certified_to_trained_pct` AS DECIMAL(30,10)) AS `certified_to_trained_pct`,
    `placement_data_status` AS `placement_data_status`
FROM `fact_pmkvy_progress`;

CREATE OR REPLACE VIEW `a_fact_professional_representation` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `residence` AS `residence`,
    `age_group` AS `age_group`,
    `population_base` AS `population_base`,
    `activity_status_basis` AS `activity_status_basis`,
    `occupation_classification` AS `occupation_classification`,
    `indicator` AS `indicator`,
    `unit` AS `unit`,
    CAST(`parity_benchmark` AS SIGNED) AS `parity_benchmark`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `source_cell` AS `source_cell`,
    CAST(`published_ratio` AS DECIMAL(30,10)) AS `published_ratio`,
    CAST(`female_representation_share_pct` AS DECIMAL(30,10)) AS `female_representation_share_pct`,
    CAST(`signed_parity_gap` AS DECIMAL(30,10)) AS `signed_parity_gap`,
    CAST(`absolute_parity_distance` AS DECIMAL(30,10)) AS `absolute_parity_distance`,
    `parity_status` AS `parity_status`,
    `data_status` AS `data_status`
FROM `fact_professional_representation`;

CREATE OR REPLACE VIEW `a_fact_social_inclusion` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `social_group_code` AS `social_group_code`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `indicator` AS `indicator`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `activity_status_basis` AS `activity_status_basis`,
    `data_status` AS `data_status`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    CASE
        WHEN indicator = 'UR'
            THEN 'Labour Force'
        WHEN indicator IN ('LFPR', 'WPR')
            THEN 'Relevant Population'
        ELSE NULL
    END AS indicator_denominator
FROM `fact_social_inclusion`;

CREATE OR REPLACE VIEW `a_fact_state_education_labour` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `geography_level` AS `geography_level`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `education_code` AS `education_code`,
    `indicator` AS `indicator`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    `activity_status_basis` AS `activity_status_basis`,
    `data_status` AS `data_status`,
    `measure_type` AS `measure_type`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `source_quality_flag` AS `source_quality_flag`,
    CASE
        WHEN indicator = 'UR'
            THEN 'Labour Force'
        WHEN indicator IN ('LFPR', 'WPR')
            THEN 'Relevant Population'
        ELSE NULL
    END AS indicator_denominator
FROM `fact_state_education_labour`;

CREATE OR REPLACE VIEW `a_fact_training_employment` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `training_type` AS `training_type`,
    `activity_status` AS `activity_status`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    CAST(`sample_size` AS SIGNED) AS `sample_size`,
    `source` AS `source`
FROM `fact_training_employment`;

CREATE OR REPLACE VIEW `a_fact_training_field_samples` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `training_type` AS `training_type`,
    `field_code` AS `field_code`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    CAST(`field_sample_count` AS SIGNED) AS `field_sample_count`
FROM `fact_training_field_samples`;

CREATE OR REPLACE VIEW `a_fact_training_fields` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `training_type` AS `training_type`,
    `field_code` AS `field_code`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`,
    `activity_status` AS `activity_status`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    CAST(`status_sample_count` AS SIGNED) AS `status_sample_count`,
    `activity_status_basis` AS `activity_status_basis`,
    `measure_type` AS `measure_type`
FROM `fact_training_fields`;

CREATE OR REPLACE VIEW `a_fact_training_participation` AS
SELECT
    CAST(`year` AS SIGNED) AS `year`,
    `geography` AS `geography`,
    `age_group` AS `age_group`,
    `residence` AS `residence`,
    `gender` AS `gender`,
    `training_type` AS `training_type`,
    CAST(`percentage` AS DECIMAL(30,10)) AS `percentage`,
    CAST(`sample_size` AS SIGNED) AS `sample_size`,
    `source` AS `source`,
    CAST(`source_row` AS SIGNED) AS `source_row`
FROM `fact_training_participation`;


SELECT COUNT(*) AS analytical_views
FROM information_schema.views
WHERE table_schema = 'kaushal_setu'
AND LEFT(table_name, 2) = 'a_';
