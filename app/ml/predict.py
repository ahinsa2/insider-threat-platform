def score_to_0_100(raw_score, score_min, score_max):
    """
    Simple min-max normalization against the training set's own score range.

    Honest limitation: with only a handful of employees in the training set,
    this range is small and not statistically robust -- a real deployment
    would calibrate this against a much larger, more stable population. The
    result is clipped to [0, 100] so a genuinely novel outlier outside the
    training range doesn't produce a nonsensical score.
    """
    if score_max == score_min:
        return 50.0  # no variance to normalize against -- midpoint as a safe default

    normalized = (raw_score - score_min) / (score_max - score_min) * 100
    return max(0.0, min(100.0, normalized))
