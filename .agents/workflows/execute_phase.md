# Workflow — Execute Phase X

Trigger: user says "Execute Phase X" / "فاز X را اجرا کن". Do **only** that phase.

1. **Read:** `.agents/AGENT_INDEX.md`, all `.agents/rules/*`, `phases/README.md`, `phases/phase_0X_*.md`, relevant skills and docs.
2. **Verify prerequisites:** previous phases marked `Completed` in `phases/README.md`. If not, stop and tell the user.
3. **Sync & branch:**
   ```bash
   git checkout develop && git pull --ff-only   # if remote exists
   git checkout -b feat/phase-0X-<short-name>
   ```
   Working tree must be clean first.
4. **Plan:** list the exact files from the phase spec; do not add scope.
5. **Implement** in small steps, committing with Conventional Commits.
6. **Test continuously:** ruff, mypy (core), pytest as per rule 05.
7. **Docs & bookkeeping:** add/update feature documentation in `docs/` (technical docs plus bilingual `docs/guide/{en,fa}/` & `docs/user_guide_{en,fa}.md` with screenshots if UI changed), update `README.md` and `README.fa.md` if necessary to reflect new user-facing features, add entry to `CHANGELOG.md [Unreleased]`, and update `phases/README.md`.
8. **Final verification:** run every DoD item in the phase file; fix failures.
9. **Report:** list files created/changed, test results, branch name, and the suggested PR title/body targeting `develop`. Do not push/merge unless asked.
10. **STOP.** Ask which phase is next.

For later updates/fixes outside phases: same flow, with branch `fix/<topic>` or `feat/<topic>`.
