# Test results, December 17, 2026

- **Script:** 27 of 27 tests, with made-up records: two SPF records, too many lookups, circles, cut keys, missing answers, forged headers, and names with special letters. Three rounds of review by a fresh reviewer who tried to break it; every fault found was repaired.
- **Real domains, lookups only:** right on 4 of 4 well-known domains whose records were checked by hand. Without the skill, one of the 4 was judged wrong: a cut-off key was called working.
- **With and without on a written case (12 points):** 11 to 12 with the skill, 10 to 11 without. The gain is small; the script is the main reason to use it.
- **Costs:** about 10% more tokens and 30% less time than without the skill in the test on real domains.
- **Limits:** it reads public DNS only. It cannot see complaints, reputation or where a mail lands. Not used on our own domain yet.
