# Adaptive learning and retention

The shipped adaptive engine is a transparent rule-based baseline, not a trained ML model. It considers recent accuracy, repeated mistakes, and self-reported learner state. It selects `easy`, `medium`, or `hard` and returns an explanation. A future calibrated scikit-learn model must be trained on consented, representative data, evaluated with held-out data, versioned, monitored, and able to fall back to this policy.

Vocabulary revision uses SM-2-style repetition: a quality score updates repetitions, ease factor, interval, and next due date. Its displayed recall estimate is a heuristic for prioritisation, not a clinical or independently validated prediction.
