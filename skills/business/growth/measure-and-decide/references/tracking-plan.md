# Tracking plan

Track what feeds a decision. Leave out the rest. The plan works with any analytics tool.

## Template

Copy this into `plan.csv`. Change the rows. Then run `python3 scripts/check_plan.py plan.csv`.

```csv
event,kind,fires_on,parameters,owner,decision,check
pricing_view,step,page_view,page_type=pricing,Analytics bot,Is there enough traffic to test this page?,Compare with server logs for one day
lead_form_start,step,form_start,form_name=contact,Analytics bot,Do people leave before or inside the form?,Fill in once on desktop and once on a phone
generate_lead,lead,server_success,form_name=contact; lead_type=quote,Site builder,Keep or undo the page change,Compare with the enquiry inbox every week
purchase,sale,server_success,transaction_id=T-1001; value=49.00; currency=USD,Site builder,Keep or undo the price page,Compare with the order system every week
lead_form_error,guardrail,error,form_name=contact; error_type=server,Site builder,Undo the change at once if this rises,Force one error on the preview site
```

## Columns

| Column | What goes in |
| --- | --- |
| `event` | Small letters, numbers, underscores. Say what happened: `generate_lead`, not `button2`. |
| `kind` | `lead`, `sale`, `step` (on the way there) or `guardrail` (must not get worse). |
| `fires_on` | `server_success`, `page_view`, `view`, `click`, `form_start`, `form_submit`, `error` or `other`. |
| `parameters` | Names split by `;`. An example after `=` is welcome. Use invented examples only. |
| `owner` | The role that repairs it when it breaks. Not a person's address. |
| `decision` | The choice that changes with this number. No choice, no event. |
| `check` | The second source you compare the count with. |

JSON works too: a list of objects with the same names, or `{"events": [...]}`. There `parameters` may be a list or an object.

## Rules

1. **A lead counts when the server has accepted it.** A button press also counts typing errors, double presses and failed sends. A thank-you page counts again on every reload.
2. **One event, one place it fires.** If the page and a tag manager both send it, every lead counts twice.
3. **A sale carries an order number.** Then a repeat can be found and dropped. `value` is a number and always travels with `currency`.
4. **No personal data.** No names, emails, phone numbers, addresses or free text, hashed or not. Look at page addresses, page titles and campaign tags too: a form that puts an email in the address sends it to the analytics tool.
5. **Respect consent.** Visitors who refuse tracking are missing from the numbers. Compare rates from the same tool only.
6. **Try it before you trust it.** Do each action once on desktop and once on a phone. Each event must arrive exactly once. A failed form must send no lead.
7. **Compare every week.** If the tool and the inbox or order system disagree, repair that before any verdict.

## Google Analytics 4 limits

Only for sites that use GA4. Add `--ga4` to the check. Read on Google's own pages on 2026-12-16:

| Limit | Value | Page |
| --- | --- | --- |
| Event name | 40 characters | [Event collection limits](https://support.google.com/analytics/answer/9267744) |
| Parameters per event | 25 | same page |
| Parameter name | 40 characters | same page |
| Parameter value | 100 characters. `page_title` 300, `page_referrer` 420, `page_location` 1,000 | same page |
| Name form | Starts with a letter. Letters, numbers, underscores. Capitals count as a different event | [Event naming rules](https://support.google.com/analytics/answer/13316687) |
| Reserved names and prefixes | Built into the script. Google says its list is not complete | same page |
| Personal data | Not allowed, also not in addresses and titles | [Avoid sending PII](https://support.google.com/analytics/answer/6366371) |

When sending from a server: the live address answers "accepted" even for a broken event. Use Google's validation address first. Source: [Measurement Protocol, sending events](https://developers.google.com/analytics/devguides/collection/protocol/ga4/sending-events), read 2026-12-16.
