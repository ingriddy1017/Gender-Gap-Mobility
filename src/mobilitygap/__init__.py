"""The boys-minus-girls gap in economic mobility across U.S. counties."""
from .analysis import (BASE_CONTROLS, CONTROLS, FULL_CONTROLS, GROUPINGS, QUINTILES, REGIONS, SIZE_THIRDS, WEIGHTS,
                       add_groups, anova, balance_table, coef_row, compare, coverage_by_group, coverage_table,
                       favour_key, gap_by_size, gap_frame, girls_ahead, household_vs_own, mean_gap_tests,
                       outcome_profile, precision_table, race_gaps, regress, regression_sample, robustness_table,
                       shock_table, shrink, size_table, summary_table, suppression, weekly_by_group, wmean, wquantile)
from .data import COVARIATES, DIRECTION, OUTCOME_VARS, RACES, SEXES, load_counties, load_weekly

__all__ = [n for n in dir() if not n.startswith("_")]
