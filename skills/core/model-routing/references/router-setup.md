# Router setup: what the helper and the catalog must do

Read this when you set up the router folder or check that it still works. A bot that only routes a step does not need it.

One shared folder holds the helper, the catalog and two small state files. Every bot runs the same helper, so the route, the limits and the call log are the same for all.

## Files

| File | Written by | Holds |
| --- | --- | --- |
| `router_policy.json` | the catalog owner, by hand | per role: the model order and the fit bar; the privacy ceiling of each free model; the never list; backup-list templates |
| `catalog.json` | `catalog_refresh.py` | per role: the route, with each model's subscription, privacy ceiling, call type and measured fit; per model: endpoint and wire id |
| `calls.jsonl` | the helper | one line per call: time, bot, role, privacy class, model, status, tokens, seconds. Never the prompt or the answer |
| `cooldown.json` | the helper | models and groups to skip until a limit resets |

## The helper

```
ask_model.py --role <role> --privacy <class> [--bot <slug>] [--prompt-file <file> | text on stdin] [--system <text>] [--max-tokens <n>]
ask_model.py --role <role> --privacy <class> --plan     # show the route, call nothing
ask_model.py --usage                                    # subscription limits, needs the key
```

- Exit 0: answer on stdout, one JSON line about the call on stderr.
- Exit 2: wrong input, or no catalog.
- Exit 3: no model reachable from the shell could take the step. The JSON line on stderr names the next step (`agent_tool` with a model, or `handoff`).
- It walks the route in order and skips a model that is on the never list, sits below the stated privacy class, needs a key that is not there, has hit a limit, or has no shell route.
- With no `--privacy` it assumes confidential. Restricted text never leaves Claude.
- The subscription key comes from the environment (`OPENCODE_API_KEY`) or from a key file whose path is set in the environment or the policy. The key itself is never written into the catalog, a prompt or the call log.

## The refresh

- Reads the providers' live model lists, the policy and the fit-test results.
- A free model enters a route after at least three fit runs at or above the role's bar. A paid model enters when the policy lists it, and is skipped when a fit test puts it below the bar.
- A model that is gone leaves every route, with a warning that names the role and any bot setting that still points at it. A new model is listed and not routed.
- Run it daily, and after any change to the policy. Read the warnings.
