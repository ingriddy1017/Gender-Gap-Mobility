"""The boys-minus-girls gap in economic mobility across U.S. counties."""
from .analysis import (CONTROLS, GROUPINGS, QUINTILES, REGIONS, SIZE_THIRDS, add_groups, anova, balance_table,
                       coef_row, compare, coverage_by_group, coverage_table, gap_frame, girls_ahead, mean_gap_tests,
                       precision_table, race_gaps, regress, regression_sample, shock_table, shrink, size_table,
                       summary_table, suppression, tercile_cuts, weekly_by_group, wmean, wquantile)
from .data import OUTCOME_VARS, RACES, SEXES, load_counties, load_weekly

__all__ = [n for n in dir() if not n.startswith("_")]
