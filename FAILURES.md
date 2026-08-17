# Known Failures

- If the application process restarts while a DM is temporarily unavailable, queued work remains in SQLite, but retry timing is not persisted precisely.

- If two application instances process the same queued DM at exactly the same time, SQLite protects the user/rule duplicate record but the worker does not currently use a distributed lock.

- If the PseudoGram API accepts a DM and the application crashes before saving the returned dm_id, the delivery cannot be reconciled automatically.

- If PseudoGram remains unavailable through all retry attempts, the DM is marked failed and requires manual investigation.