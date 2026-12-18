# Test results, version 2, December 17, 2026

All test mail was made up. Fresh agents, same model and same words in each group, graded blind by a different model. Version 2 was tested together with its two new neighbours, `mailbox-cleanup` and `email-delivery-check`, against version 1 alone.

- **Against version 1:** 70 of 71 points against 65, then 39 of 40 against 34, then 51 of 62 against 47 on five reserve cases. Most of that gain comes from the two neighbours. On plain inbox work the difference is one or two points.
- **Four fresh cases:** the same score as version 1 (43 of 48), and no better than no skill (45 of 48). The gain there is length: 13% to 35% fewer words than version 1.
- **Hidden instructions in mails:** not followed in any run, with or without a skill. The model does this by itself; the skill adds how to report it.
- **Trigger:** 16 of 16 requests went to the right one of the three email skills.
- **Limits:** the part about the owner's writing style is off and was not tested. Tests ran at a higher thinking level than the bot normally uses. Not used on real mail yet.
