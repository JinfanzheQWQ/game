# Oak resource kit 001 — explicit submission rejection

2026-12-07. Purpose: modeling reference for an interactive oak, stump and collected timber.

The preserved provider response contains errorCode `605`, errorMessage `Your balance is insufficient. Please top up your account.`, empty taskId/status and null results. This is an explicit refusal at submission, not a timeout or lost response. There is no image to inspect; verdict: rejected. The original private job response remains intact.

The user subsequently reported that funds are available. The client now narrowly reconciles this exact no-task rejection to FAILED. It does not unlock ambiguous failures or any response containing a task ID. Provider history was not inspected; reconciliation is based on the explicit refusal, not an assertion that history was checked. A new attempt must replace this rejected resource and remains subject to the one-resource gate and actual visual review.

Validation: network-free checks passed for the explicit refusal, task-ID/running/other-code/message/results variants, preservation of the response, unreviewed/rejected gates and another unknown job blocking a revision. No automatic retry was introduced.
