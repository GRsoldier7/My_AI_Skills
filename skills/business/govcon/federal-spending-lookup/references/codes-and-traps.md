# Codes and traps

Each code below was read from a live award record on Dec 16, 2026. Other code lists on the web have the two SDVOSB codes swapped.

## Set-aside (`--set-aside`)

| Code | Meaning |
| --- | --- |
| SBA | Small business, total |
| SBP | Small business, partial |
| 8A | 8(a), competed |
| 8AN | 8(a), sole source |
| HZC | HUBZone set-aside |
| HZS | HUBZone sole source |
| HS3 | 8(a) with HUBZone preference |
| SDVOSBC | Service-disabled veteran-owned, set-aside |
| SDVOSBS | Service-disabled veteran-owned, sole source |
| WOSB / WOSBSS | Women-owned, set-aside / sole source |
| EDWOSB / EDWOSBSS | Economically disadvantaged women-owned, set-aside / sole source |
| VSA / VSS | Veteran, set-aside / sole source |
| IEE, ISBEE, BI | Indian economic enterprise, the small business version, Buy Indian |
| NONE | No set-aside used |

`any-small` uses every row from SBA to VSS. An empty set-aside on an order can mean the rule sits on the parent vehicle: open `parent_id`.

## Competition (`competition_code`)

| Code | Meaning |
| --- | --- |
| A | Full and open |
| B | Not available for competition |
| C | Not competed |
| D | Full and open after exclusion of sources (normal for set-asides) |
| E | Follow-on to a competed action |
| F / G | Simplified purchase: competed / not competed |
| CDO / NDO | Order: competitive / not competitive |

## Pricing (`pricing_code`)

J firm fixed price, K fixed price with economic adjustment, L fixed price incentive, M fixed price award fee, A fixed price redetermination, B fixed price level of effort, U cost plus fixed fee, R cost plus award fee, V cost plus incentive fee, S cost no fee, T cost sharing, Y time and materials, Z labor hours.

## Traps

- **Dates.** The default search reaches back to Oct 1, 2007. `--since` and `--until` pick awards with any activity in that time, not awards signed in it.
- **Fiscal year.** It starts on Oct 1. Fiscal 2027 started on Oct 1, 2026. Never compare an open year with a full one.
- **Negative amounts.** Money taken back shows as a negative number. It is not an error.
- **Vehicles.** A vehicle (IDV) often shows little or no money of its own. The money is in its orders. Use `--type idvs` to find it and `orders` to see them.
- **Orders belong to one holder.** A large multiple-award vehicle has one entry per company. `orders` shows one company's share only.
- **Codes are chosen by the buyer.** The same work can sit under several NAICS codes. For a market size, check the PSC code too.
- **Defense delay.** FPDS and USAspending both state the 90-day delay for Defense data: [USAspending, About the Data](https://www.usaspending.gov/data/about-the-data-download.pdf), [FPDS](https://www.fpds.gov/common/html/dodDataAvailability.html).
- **Count.** The total count can time out on wide questions. The script then shows `null`, which means unknown.

Not covered: loans, bulk files, subaward details. The [public API guide](https://api.usaspending.gov/docs/endpoints) lists those.
