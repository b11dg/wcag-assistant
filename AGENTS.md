# Agent workflow

- After finishing a milestone, do **not** commit or push. Stop and wait for the
  user to explicitly say "commit and push".
- When the user says "commit and push": commit the pending changes, push them,
  and only then proceed to the next milestone.
- Do not commit or push anything before that instruction, including reports,
  generated artifacts and configuration changes.
- `evals/REPORT.md` and `evals/ANALYSIS.md` must stay bilingual (Russian and
  English); keep the report generator bilingual when changing it.

- Start every new session by reading `docs/HANDOFF.md`, then `README.md` and `PLAN.md`.
- Keep `docs/HANDOFF.md` up to date at the end of each milestone (before waiting for the commit instruction).
- Current state: M0–M8 done; next is M9 (Docker/deploy). Do not start M9 until the user asks.
