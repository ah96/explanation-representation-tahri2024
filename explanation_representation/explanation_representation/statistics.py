"""The comparison of the three representations, from the means and standard deviations of the groups.

A one-way analysis of variance and Tukey's post hoc test need no single answers.
The size, the mean and the standard deviation of each group are enough.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import combinations

from scipy.stats import f as f_distribution
from scipy.stats import studentized_range


@dataclass(frozen=True)
class Group:
    name: str
    n: int
    mean: float
    sd: float


@dataclass(frozen=True)
class Anova:
    ss_between: float
    ss_within: float
    df_between: int
    df_within: int

    @property
    def ms_between(self) -> float:
        return self.ss_between / self.df_between

    @property
    def ms_within(self) -> float:
        return self.ss_within / self.df_within

    @property
    def f(self) -> float:
        return self.ms_between / self.ms_within

    @property
    def p(self) -> float:
        return float(f_distribution.sf(self.f, self.df_between, self.df_within))


@dataclass(frozen=True)
class Difference:
    """The difference of the means of two groups, with Tukey's honestly significant difference test."""

    first: str
    second: str
    mean: float
    se: float
    p: float

    @property
    def t(self) -> float:
        return self.mean / self.se


def anova(groups: list[Group]) -> Anova:
    n = sum(g.n for g in groups)
    grand = sum(g.n * g.mean for g in groups) / n
    return Anova(ss_between=sum(g.n * (g.mean - grand) ** 2 for g in groups),
                 ss_within=sum((g.n - 1) * g.sd ** 2 for g in groups),
                 df_between=len(groups) - 1, df_within=n - len(groups))


def tukey(groups: list[Group]) -> list[Difference]:
    """All pairs of groups, in the order of the list."""
    table = anova(groups)
    differences = []
    for a, b in combinations(groups, 2):
        se = math.sqrt(table.ms_within * (1 / a.n + 1 / b.n))
        q = abs(a.mean - b.mean) / se * math.sqrt(2)
        p = float(studentized_range.sf(q, len(groups), table.df_within))
        differences.append(Difference(a.name, b.name, a.mean - b.mean, se, p))
    return differences
