---
name: home-project-option-comparison
description: Compares at least four realistic routes for a home project or
  system upgrade, such as replacing, reusing, or integrating existing equipment,
  in one table of fit, cost, and gaps. Use when the user asks which product,
  system, or method to pick, or asks for more options.
metadata:
  author: aaron-deyoung
  version: "1.0"
  domain-category: home
  adjacent-skills: home-project-planner
  last-reviewed: "2026-12-21"
---

## Procedure

1. **Emergency triage first.** If the project touches gas, carbon monoxide, fire, shock, or water near wiring, give the emergency action before anything else. Stop there if the risk is active.

2. **Pin down the facts that decide the pick.** Gather what is installed (make, model, wiring type, power source, sensors or devices still in use), the goals (integration with an existing platform, planned future expansion, brand limits), and the budget. If one missing fact would change the pick, such as wired versus wireless devices or whether a panel powers on, ask for a photo or measurement before recommending a purchase.
   - Why: a wrong assumption about wiring or power can make the whole pick unusable.

3. **List at least four realistic routes.** Include a drop-in replacement, a reuse-existing-hardware option, a native-ecosystem option, a traditional or professional option, and a low-cost integration option. Drop any route that is not realistic for this home, and say why.
   - Why: a single pick given before the comparison hides the trade-offs the user needs.

4. **Verify the key claims for each route before the verdict.** Check compatibility, certification, power budget, stock status, and price against primary sources such as manufacturer pages, datasheets, and compatibility lists. Safety-critical numbers (current draw, power limits, zone counts) must come from a source you actually opened. If you only saw a search excerpt, label the claim unverified.
   - Why: excerpts and shopping listings often carry stale or wrong specs.

5. **Build one comparison table.** Columns: route, fit with the stated goals, power and network needs, works without the cloud or hub, device compatibility, rough cost with its date and source type, and gaps or unknowns. Use the same rows for every route.

6. **Give the verdict last, conditioned on the deciding fact.** Use one of: do it yourself, do it yourself with care, hire out this part, or stop. If one unknown decides between routes, state each branch (for example, "if the cameras will be from one brand, choose X; if mixed, choose Y") instead of a single pick.
   - Why: the user needs the decision logic, and a single pick can flip once the unknown is answered.

7. **Write the sequence for the chosen route.** Order the steps so the safest step comes first. Use these safety gates:
   - Remove power and confirm it is dead with a meter before touching wiring.
     - Why: a battery or transformer can stay live after the main power is cut.
   - If mains wiring is hardwired, stop and refer to a licensed electrician.
     - Why: hardwired mains work is outside safe DIY limits.
   - Photograph and label every wire before disconnecting it, and keep mains conductors away from low-voltage terminals.
     - Why: unlabeled wires are the most common cause of failed reinstalls.
   - Test each device on the bench or individually before full installation.
     - Why: a single fault is easier to isolate this way.
   - Never let a convenience device become the only fire or CO alarm. Keep independent, tested smoke and CO alarms.
     - Why: the new system may fail, and life-safety coverage must not depend on it.
   - Check amp and power budgets against each output's rating, including adapter headroom.
     - Why: overloaded outputs fail quietly.
   - Keep the core alarm function working on its own hardware, so it still works if the network or hub is down.
     - Why: a remote hub outage should not disable the alarm.

8. **Permits and code.** Do not state a permit requirement as fact unless you verified it for the jurisdiction. Name the local building or permit office, give the contact only if it came from a verified source, and list the questions to ask. Note any rule you could not confirm.
   - Why: code editions and homeowner rules vary by county and change over time.

9. **Purchase gate.** Do not recommend buying until the deciding unknown is answered. Never buy, book, contact, or file on the user's behalf.

10. **Cost tracking.** Compare the time and token cost of the research with the per-answer budget. If it went over, say so in the answer.

## Output

- Verdict (one of the four options above), with the conditions that could change it.
- Comparison table covering at least four routes.
- A short list of unverified or unconfirmed claims.
- The chosen route's safe steps with safety gates.
- Questions the user must answer before buying.

## Check your work

- Every route in the table has a value or an explicit "unknown" in each column.
- Every safety-critical number has a source you opened, or is marked unverified.
- The verdict follows from the table and names the deciding fact.
- Each safety gate is present where the work touches mains, batteries, or life-safety devices.
- The final test is concrete: trigger each device, cut power, and confirm the system still runs on its backup power.
