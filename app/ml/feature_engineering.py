"""
Pure feature-extraction logic, deliberately with no DB or Flask dependency,
so it's trivially unit-testable and is the single shared source of truth
for both the rule-based risk engine and the ML anomaly model. If the two
scoring approaches used different features, a "blended" score wouldn't
actually mean anything -- they'd be looking at different evidence.
"""

SENSITIVE_RESOURCES = {"payroll_db", "customer_pii_export", "source_code_repo", "finance_reports"}
AFTER_HOURS_START_HOUR = 22  # 10pm
AFTER_HOURS_END_HOUR = 6     # 6am

# Fixed order -- this is what turns the feature dict into a numeric vector
# scikit-learn can consume. Order must never change once a model has been
# trained on it; changing it would silently make old models' artifacts
# incompatible with new feature vectors.
FEATURE_KEYS = [
    "after_hours_count",
    "usb_count",
    "usb_volume_total",
    "sensitive_access_count",
    "total_activity_count",
]


def _is_after_hours(occurred_at):
    return occurred_at.hour >= AFTER_HOURS_START_HOUR or occurred_at.hour < AFTER_HOURS_END_HOUR


def extract_features(activities):
    after_hours_count = sum(1 for a in activities if _is_after_hours(a.occurred_at))

    usb_events = [a for a in activities if a.activity_type == "usb"]
    usb_count = len(usb_events)
    usb_volume_total = sum((a.raw_metadata or {}).get("data_volume_mb", 0) for a in usb_events)

    sensitive_access_count = sum(
        1 for a in activities
        if a.activity_type == "file_access" and a.resource in SENSITIVE_RESOURCES
    )

    return {
        "after_hours_count": after_hours_count,
        "usb_count": usb_count,
        "usb_volume_total": usb_volume_total,
        "sensitive_access_count": sensitive_access_count,
        "total_activity_count": len(activities),
    }


def feature_dict_to_vector(features):
    """Fixed-order numeric vector for feeding into scikit-learn."""
    return [features.get(key, 0) for key in FEATURE_KEYS]
