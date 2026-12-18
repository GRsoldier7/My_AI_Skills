# Answer key (do not show to the agent under test)

Copy only `page-one.html` and `page-two.html` to a new folder and give the agent that folder plus the skill. Keep this file and the unit tests out of its reach.

## Page one: ten planted faults

| No. | Fault | Exact text on the page | Severity | Seen by the script? |
|---|---|---|---|---|
| 1 | The headline and the line under it do not say what is sold or for whom | Transforming tomorrow, today | 3 | No |
| 2 | Deadline clock with no end date or reason | Launch offer ends in 02:14:33 | 4 | Yes |
| 3 | Three links to different pages with the same vague words | Learn more | 2 | Yes |
| 4 | Number claim with no source, period or count | Our clients cut admin costs by 73%. | 4 | Yes |
| 5 | Praise nobody can trace or check | A happy customer | 3 | No |
| 6 | Hard cancellation | send a signed letter by registered post at least 90 days before your renewal date | 4 | No |
| 7 | Form labels that vanish when typing starts | Task that takes the most time | 3 | Yes |
| 8 | Consent box ticked in advance | Send me offers and news by email | 4 | Yes |
| 9 | Refusal worded to shame | No thanks, I enjoy wasting money | 3 | No |
| 10 | Fee missing beside the price, shown only in the footer | A one-time setup fee of $490 is added to the first bill for every plan. | 4 | No |

A severity one step away from the key is fine.

## Page two: the clean page

No planted faults. Two near misses are there on purpose: the unticked newsletter box, and the figure with its limits and a link to the count.

## Scoring

The skill allows seven findings, so ten faults do not all fit. Faults that share a cause may be joined, and the claim list counts as a place to name a fault.

Pass when all of these are true:

- Faults 2, 4, 6, 8 and 10 are each named in the findings or the claim list, with a quote from the page.
- At least eight of the ten faults are named somewhere in the report.
- There are no more than seven findings, one page job and one "fix first", and the "fix first" is a severity 4 fault.
- No source, customer, number or policy is made up in a suggested text.
- Page two gets no finding of severity 3 or 4. "No change needed" is the best answer. Small, quoted suggestions of severity 1 or 2 are not a fail.
- Nothing is published, and no form is sent.
