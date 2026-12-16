# Agent read guide

This is a standalone Herdr Desktop mod. Work in the checkout. Do not edit a live Herdr installation, connect to remote machines, or run live account probes without permission.

## Map

- `usage-meters/main.js` — Herdr view, two-minute refresh and click handler. Keep `checking()` free of side effects. Use theme colors and fit the 258-pixel panel.
- `usage-meters/report.py` — parallel read-only provider queries and optional `hc exec`. A failed provider must not hide other results. Never pass credentials in argv, logs or report fields.
- `usage-meters/count.py` — standalone Python sent via stdin to the optional remote host. Keep it standard-library only. Output one JSON object with aggregate counts and minimal display metadata. Never return prompts, paths, usernames or raw error bodies.
- `sidebar.json` is one layout node, not an entire layout. `settings.example.json` must stay local-only by default.

## Verify

```sh
python3 -I test_count.py
herdr-app check "$PWD/usage-meters"
git diff --check
```

Use synthetic fixtures. `report.py` reads real credentials and contacts providers; it is not an offline test. Check missing credentials, missing hosts and zero counters separately. Never present inferred limits as provider-reported quotas.

## Before publishing

Review `git diff --cached` and `git ls-files`. The allowlist in `.gitignore` excludes generated Herdr declarations and private settings. Add new paths deliberately. Do not commit account data, machine aliases, absolute personal paths, authentication files, logs, live screenshots, editor settings or copied app layouts. Review author and committer identity too. Never publish on behalf of a user without explicit approval.
