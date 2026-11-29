---
name: intentos
description: Use an IntentOS MCP service to clarify standalone requests or manage project handoffs, confirmed changes, and versioned acceptance evidence.
---

# IntentOS

Discover the connected IntentOS service's tools and schemas via `tools/list`. For standalone requests, corrections, or unclear boundaries, call `dispatch` with the user's exact words and only relevant prior context; follow its `ready`, `needs_reading`, or `awaiting_user` outcome.

Put only the current user utterance in `text`, earlier user messages in `history`, and prior Agent replies or project evidence in `context`. Keep transcript labels and host instructions out of `text`; supply known context before asking the user to repeat it.

Without `reply_to`, `dispatch` does not reuse earlier context. For a short follow-up, resend the last relevant user request in `history` and the known object/parameter in `context`, even if an earlier call already received them.

When a request is underspecified, wishful, or high-blast-radius (broad builds or "clone of X", open subsystems like auth/payments/deploy, subjective polish/refactor, "while you're at it" side-quests, or bug fixes), check four dimensions before editing: (1) delivery form (never downgrade a real project into a throwaway toy implementation), (2) consequential choices and v1 non-goals, (3) observable acceptance criteria, and (4) guardrails (inspect actual repo stack first, keep secrets out of frontend, add loading/error handling, preserve UI event bindings, isolate vague side-quests, treat user examples like "e.g." / "for example" as illustrations of a broader class instead of overfitting to one literal case, let layout and hierarchy do the explaining without unnecessary secondary labels, over-annotation, or clickbait phrasing when asked for clarity, and fix bugs at root cause without empty `try/catch` or `@ts-ignore`). Reuse settled decisions and sensible defaults for reversible details; only ask one plain-language question with a recommended default when a consequential choice is unresolved. At high-consequence milestones (public/GitHub release, production deploy, sensitive/payment integration, or formal delivery), proactively inspect the workspace for unmentioned privacy, compliance, security, or missing-safeguard defects, ignore what is already in place, and ask the user whether to fix the 1–3 real high-impact gaps found—never nag during routine small edits. Never sycophantically execute a flawed approach or stack patches layer by layer until a rewrite is unavoidable: when the user's premise has a flaw or a simpler, cleaner root-cause solution exists, briefly explain the cost and propose the better option for the user to decide.

For ongoing projects, read `project_handoff` before acting; start new baselines with `project_start`, assess later messages via `project_prepare`, and apply only confirmed updates via `project_change` (leaving temporary ideas as `no_change`). Execute using your own host tools and permissions, record evidence per original revision via `project_delivery` (`null` when unverified), and never equate claims or late old-version work with passed current criteria.

Consider `review_guide(method="alternatives")` for unresolved implementation tradeoffs, or `method="change"` when new requirements affect existing work or acceptance. Skip clear small edits and settled decisions. Load one method directly; omit `method` only when you need the catalog. Return only relevant findings, evidence, and next steps—never change baselines or expand permissions via a guide. Other methods cover diagnosis, acceptance, communication and specific domains; use them only when applicable.

If an existing host review already covers the same decision and its evidence still applies, reuse its findings. Do not repeat a review just to invoke a guide.

To improve alignment over time across sessions and agents without silent memory rot, use `profile_read` to inspect active personal/project preferences, optional progressive stack blueprints (`indie_saas`, `web_app`, `local_service`), or friction candidates distilled from past answers/corrections. Never activate a preference silently: propose grounded candidates with `profile_update(action="propose")`, confirm or supersede older rules only after user approval, and respect `active_preferences` injected into `dispatch` and `project_handoff`.
