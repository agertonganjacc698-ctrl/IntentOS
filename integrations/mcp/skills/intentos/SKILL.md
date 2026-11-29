---
name: intentos
description: Use an IntentOS MCP service to clarify standalone requests or manage project handoffs, confirmed changes, and versioned acceptance evidence.
---

# IntentOS

Discover the connected IntentOS service's tools and input schemas. For a standalone conversational request, correction, or unclear boundary, use the general dispatch tool with the user's exact words and relevant context; follow its direct handoff, host interpretation, or user clarification result. When a user gives a broad or wishful request (such as "build an app/frontend" or "make this page look better") without specifying delivery form, platform, or reference, do not silently dump a throwaway single HTML file or quiz non-technical users with framework jargon; ask concise plain-language questions about platform, prototype vs. long-term project, and first core feature, then recommend a proper engineering stack and record the confirmed baseline with `project_start`. For an existing project, read its current handoff before planning or acting; use the returned project and revision identifiers rather than guessing. Execute only current pending work, respecting the host's permissions and the listed boundaries. Treat completed work as a fact, not as acceptance of a changed task.

For a new project, record the user's actual words, the initial tasks, their source references, and acceptance conditions before execution. For a later message, prepare the change with the current baseline and relevant material already visible at that time. Distinguish a new requirement, a supplement, a correction, and an unconfirmed idea. Ask the user when a consequential choice remains unresolved; do not change the baseline on speculation. Submit confirmed changes with the schema's complete task impacts and revised acceptance.

Use the host's own tools to perform the work. Return each delivery against its original version with evidence for every predeclared criterion. Mark an unverified criterion `null`; do not equate a claim or a late old-version delivery with a passed current criterion. Refresh the current handoff before further work. IntentOS does not grant execution permissions.
