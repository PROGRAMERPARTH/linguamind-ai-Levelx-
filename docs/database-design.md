# Database design

The implemented core uses UUID primary keys, timestamps, uniqueness constraints, and foreign keys for users, password-reset tokens, courses, units, lessons, exercises, attempts, concepts, vocabulary reviews, mistake records, progress, sessions, conversations, learner check-ins, achievements, and learner-owned document chunks. Reset tokens are stored as SHA-256 digests with expiry and one-time-use state. Document chunks power lexical retrieval; original source files can optionally live in an S3-compatible object store.

`exercise_attempts` is immutable audit history. `mistake_records` is an upserted learner/concept memory, and `user_rewards` uses a uniqueness key (`user_id`, `source_type`, `source_id`) to prevent duplicate XP. Vocabulary reviews hold SM-2 ease, repetitions, interval, and due date.
