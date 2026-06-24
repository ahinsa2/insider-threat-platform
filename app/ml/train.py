from sklearn.ensemble import IsolationForest


def train_isolation_forest(feature_vectors, random_state=42):
    """
    feature_vectors: list of numeric vectors (one per employee).

    Returns the fitted model plus the raw anomaly scores for the training
    set itself -- the caller uses those to establish a min/max range for
    normalizing future scores onto a 0-100 scale.
    """
    model = IsolationForest(
        n_estimators=100,
        contamination="auto",
        random_state=random_state,
    )
    model.fit(feature_vectors)

    # decision_function: higher = more normal, lower/more negative = more
    # anomalous. Negated here so that, consistent with the rest of this
    # app's convention, a higher number always means higher risk.
    raw_scores = [-s for s in model.decision_function(feature_vectors)]
    return model, raw_scores
