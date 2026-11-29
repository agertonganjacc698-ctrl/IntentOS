---
name: intentos
description: Use an IntentOS MCP service to clarify standalone requests or manage project handoffs, confirmed changes, and versioned acceptance evidence.
---

# IntentOS

Discover the connected IntentOS service's tools and schemas via `tools/list`. For standalone requests, corrections, or unclear boundaries, call `dispatch` with the user's exact words and only relevant prior context; follow its `ready`, `needs_reading`, or `awaiting_user` outcome.

Put only the current user utterance in `text`, earlier user messages in `history`, and prior Agent replies or project evidence in `context`. Keep transcript labels and host instructions out of `text`; supply known context before asking the user to repeat it.

When a request is underspecified, wishful, or high-blast-radius (broad builds or "clone of X", open subsystems like auth/payments/deploy, subjective polish/refactor, "while you're at it" side-quests, or bug fixes), check four dimensions before editing: (1) delivery form (never dump throwaway single HTML for real projects), (2) consequential choices and v1 non-goals, (3) observable acceptance criteria, and (4) guardrails (inspect actual repo stack first, keep secrets out of frontend, add loading/error handling, preserve UI event bindings, isolate vague side-quests, and fix bugs at root cause without empty `try/catch` or `@ts-ignore`). Reuse settled decisions and sensible defaults for reversible details; only ask one plain-language question with a recommended default when a consequential choice is unresolved.

For ongoing projects, read `project_handoff` before acting; start new baselines with `project_start`, assess later messages via `project_prepare`, and apply only confirmed updates via `project_change` (leaving temporary ideas as `no_change`). Execute using your own host tools and permissions, record evidence per original revision via `project_delivery` (`null` when unverified), and never equate claims or late old-version work with passed current criteria.

Call `review_guide` only when premises, tradeoffs, diagnosis, changes, or acceptance genuinely affect the outcome (omit `method` for the compact catalog, then load one ID; use `engineering_hygiene` for small-slice pacing, Git checkpoints, and clean-session handoffs). Return only relevant findings, evidence, and next steps—never change baselines or expand permissions via a guide. Specialized interview and human-team methods apply only to those actual tasks.

To improve alignment over time across sessions and agents without silent memory rot, use `profile_read` to inspect active personal/project preferences, optional progressive stack blueprints (`indie_saas`, `web_app`, `local_service`), or friction candidates distilled from past answers/corrections. Never activate a preference silently: propose grounded candidates with `profile_update(action="propose")`, confirm or supersede older rules only after user approval, and respect `active_preferences` injected into `dispatch` and `project_handoff`.
