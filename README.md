# Herdr App · AI Usage Meter

See how much of your coding budget is left without leaving Herdr. A compact sidebar mod for **Herdr Desktop** with plan reset timers, remaining credits, rate-limit warnings and local inference activity.

```text
OpenAI · used                    10:30
5 hours      ███░░░░░░░     30% · 3h 12m
Weekly       ████░░░░░░     40% · 4d 6h
OpenRouter                   $12.50 left
Free calls   ███████░░░     35 / 50 left
Pi activity · 24h                 Local
Freeflow            8 replies · 42k tok
NVIDIA              2 replies · 11k tok
Ollama · free       3 replies · 19k tok
Strata · local                   Online
Usage · 7d         24 replies · 96k tok
Last context █████░░░░░             50%
```

*Illustrative data, not a screenshot.* Click the panel to refresh, or let it update every two minutes. Hover over a row for details.

## What the numbers mean

| Source | Measurement |
| --- | --- |
| OpenAI | Codex plan usage **used** in the 5-hour and weekly windows, plus time until reset. Not API billing. |
| OpenRouter | Account credit balance and daily free calls **remaining**, as reported by the provider. |
| Freeflow, NVIDIA, Ollama | Saved Pi replies and tokens over the last 24 hours. Limit warnings describe observed errors, not a live lockout. Ollama plan comes from the local daemon. |
| Strata | Saved Pi replies and tokens over seven days. Last context estimates the latest turn's size relative to the model's configured context window, not GPU load. |

An unavailable quota is not an unlimited quota. Pi counts exclude unsaved activity and other clients. Zero means no matching saved replies were counted. Token totals can include cached input. A `429 seen` warning can apply to just one upstream model.

## Install

Requires Herdr Desktop with custom layouts and mods, and Python 3.10+ available as `python3` to the app. No pip packages or extra services are needed. The examples use a Unix shell.

1. Download or clone this repository. From its root, **check and copy the mod**. This command refuses to overwrite an existing installation.

   ```sh
   app="${HERDR_APP_HOME:-$HOME/.config/herdr-app}"
   mkdir -p "$app/mods"
   herdr-app check "$PWD/usage-meters" &&
     mkdir "$app/mods/usage-meters" &&
     cp usage-meters/main.js usage-meters/mod.json usage-meters/*.py "$app/mods/usage-meters/"
   ```

2. **Use a custom layout.** Clone a shipped layout first if necessary. Back up your layout JSON under `$app/layouts/`. Insert the object from [sidebar.json](sidebar.json) into the sidebar column's `children` array, after the agents list (or its enclosing block) and before the footer. Do not replace the whole layout. If `usage-meters` is already present, reuse it.
3. **Verify** with `herdr-app check "$app/mods/usage-meters"` and `herdr-app status`. Select your custom layout. If the block is hidden, run `herdr-app do layout.show --id usage-meters`.

To update, back up the installed mod, replace its four source files and rerun the check. To uninstall, remove the sidebar object first, then the installed mod directory. Keep a backup of your custom layout across Herdr upgrades.

## Data sources & privacy

No keys belong in this repository. The collector uses existing local sign-ins. Providers are independent; you do not need them all.

- **Codex** reads `~/.codex/auth.json` and requests usage from `chatgpt.com`. It does not refresh your token. If the bars are missing, check your Codex login.
- **OpenRouter** uses Pi's stored OpenRouter key from `~/.pi/agent/auth.json` with `openrouter.ai/api/v1/credits` and `/api/v1/key`.
- **Pi** parses local session JSONL under `~/.pi/agent/sessions`, model configuration and the recent Freeflow log. It counts matching providers, not every model with a similar name. Session files can contain private messages; the report omits message contents.
- **Local services** are queried on loopback: Ollama on port `11434` and Strata through Pi's configured localhost `baseUrl`. No inference requests are made.

There is no project telemetry. The collector prints a report to the mod, including balances, model identifiers and usage. **Do not post raw reports, logs, credentials or live screenshots in issues.** Provider endpoints and authentication formats can change.

### Optional second machine

Local-only by default. To include a trusted Herdr machine with Python 3, copy [settings.example.json](settings.example.json) to `~/.config/herdr-app-ai-usage-meter/settings.json` and replace `null` with the machine alias from `hc machine ls` as a JSON string. Keep this file outside the checkout.

The collector sends `count.py` over `hc exec` to run in memory on that machine. It returns counts, model and status metadata, not session text or credentials. Pi activity combines both hosts; Strata switches to the remote host. Account queries stay local. Set `remote` back to `null` to disable.

## Development

See [AGENTS.md](AGENTS.md) for the component map, offline test and publication checklist.
