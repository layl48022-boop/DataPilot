"""Two optional calculations for normalized, already checked analysis inputs."""

from collections import defaultdict
from datetime import date
from math import hypot, sqrt


def retention(entries, returns, *, coverage_start, complete_before, days=(1, 7, 30), horizon=None):
    """Compute day retention from (user, date) pairs and a complete half-open window.

    Dates are local calendar dates already converted by the caller. Each user joins
    at their first observed entry in the window. A horizon requests rolling
    retention on [day, horizon]; the denominator stays fixed at cohort entry.
    """
    if (type(coverage_start) is not date or type(complete_before) is not date
            or coverage_start >= complete_before):
        raise ValueError("Provide the start and exclusive end of a complete date window.")
    days = tuple(days)
    if (not days or any(type(day) is not int or day < 1 for day in days)
            or (horizon is not None and (type(horizon) is not int or horizon < max(days)))):
        raise ValueError("Choose positive retention days and a rolling horizon at least as long as the last day.")
    days = sorted(set(days))

    first_by_user = {}
    for user, day in entries:
        if user is None or user == "" or type(day) is not date:
            raise ValueError("Entry rows require a user key and calendar date.")
        if coverage_start <= day < complete_before:
            first_by_user[user] = min(day, first_by_user.get(user, day))
    active_days = defaultdict(set)
    for user, day in returns:
        if user is None or user == "" or type(day) is not date:
            raise ValueError("Return rows require a user key and calendar date.")
        if user in first_by_user and first_by_user[user] <= day < complete_before:
            active_days[user].add((day - first_by_user[user]).days)

    cohorts = defaultdict(list)
    for user, first in first_by_user.items():
        cohorts[first].append(active_days.get(user, set()))

    result = []
    for first, histories in sorted(cohorts.items()):
        for day in days:
            mature = (day if horizon is None else horizon) < (complete_before - first).days
            if not mature:
                count = None
            elif horizon is None:
                count = sum(day in history for history in histories)
            else:
                count = sum(any(day <= age <= horizon for age in history) for history in histories)
            result.append({
                "cohort_date": first, "day": day, "eligible": len(histories), "mature": mature,
                "retained": count, "rate": None if count is None else count / len(histories),
            })
    return result


def _wilson(successes, n, z):
    rate = successes / n
    scale = 1 + z * z / n
    center = (rate + z * z / (2 * n)) / scale
    radius = z * sqrt(rate * (1 - rate) / n + z * z / (4 * n * n)) / scale
    return center - radius, center + radius


def binary_effect(control_successes, control_n, treatment_successes, treatment_n, *,
                  expected_control_share, confidence=0.95, srm_alpha=0.01):
    """Newcombe interval for one binary outcome over independent randomized ITT units.

    Each unit must appear once, with a complete outcome. The caller reviews
    assignment, follow-up and contamination before using the descriptive estimate
    or interval. Multiplicity, guardrails and rollout decisions are separate.
    """
    from scipy import stats

    for successes, n in ((control_successes, control_n), (treatment_successes, treatment_n)):
        if type(n) is not int or type(successes) is not int or n <= 0 or not 0 <= successes <= n:
            raise ValueError("Supply integer successes and a positive number of randomized units in each arm.")
    if not (0 < expected_control_share < 1 and 0 < confidence < 1 and 0 < srm_alpha < 1):
        raise ValueError("Expected allocation, confidence and SRM threshold must be between zero and one.")

    control = control_successes / control_n
    treatment = treatment_successes / treatment_n
    effect = treatment - control
    srm = float(stats.binomtest(control_n, control_n + treatment_n, expected_control_share).pvalue)
    result = {
        "control_rate": control, "treatment_rate": treatment, "difference": effect,
        "interval": None, "confidence": confidence, "srm_p": srm,
    }
    if srm < srm_alpha:
        return result | {"status": "allocation_mismatch"}
    if min(control_successes, treatment_successes, control_n - control_successes,
           treatment_n - treatment_successes) < 5:
        return result | {"status": "sparse_outcomes"}

    z = float(stats.norm.ppf((1 + confidence) / 2))
    x_low, x_high = _wilson(control_successes, control_n, z)
    y_low, y_high = _wilson(treatment_successes, treatment_n, z)
    interval = (effect - hypot(treatment - y_low, x_high - control),
                effect + hypot(y_high - treatment, control - x_low))
    return result | {"status": "interval_available", "interval": interval}
