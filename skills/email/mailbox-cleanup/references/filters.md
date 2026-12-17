# Filters: audit, merge, replace

## How Gmail filters behave

- **All matching filters run.** There is no first match and no order. Two filters on one mail add up.
- They act on new mail only. Old mail needs a separate, approved bulk change.
- A filter looks at one mail, a search shows whole threads. A search with a minus can therefore show mails that the filter would not catch. Count by mail id.
- The count that a search gives is an estimate. Page through the results for a real number.
- Limits: 1,000 filters, and about 1,500 characters in one filter (reported by the gmailctl project). A long sender list must be split.
- The connection cannot edit a filter: it creates a new one and deletes the old one.
- "Skip inbox" also means no alert on the phone.

## Audit

1. **Save all filters** to a file that outlives this chat, with their label names, not only label ids. Before anything is deleted, ask the owner to export them too: Settings, Filters, select, Export (.xml).
2. **Get 12 months of mail** as id, date, from, to, subject and headers. For each filter: how many mails it matches, how many no other filter matches, and what it did.
3. Put each filter in one group:

| Group | Sign | Do |
| --- | --- | --- |
| Harmful | Hides a person, money, a client, a security alert, a thread the owner answered | Show first, with one example date |
| Dead | Matched nothing in 12 months | Ask. A yearly mail (tax, insurance, domain renewal) looks dead |
| Covered | Every mail also gets the same actions from another filter | Remove |
| Merge | Same actions, different senders | One filter with `from:(a OR b)` |
| Fights | Two filters want opposite things on the same mail | Owner decides which wins |
| Gap | Many mails a month, no filter | First ask: can it stop at the source? |

4. Broken parts: a label that no longer exists, a word so common that it catches people (`invoice`, `update`), a sender that changed its address. An unknown filter that forwards mail or sends it to Trash: ask at once, it can be the work of an intruder.

## Merge without a surprise

1. Work out old set and new set on the same 12 months. For **each mail** the labels and actions must be equal. Zero differences, or a short list that the owner sees.
2. Try mails that did not come yet: the same sender with another subject, a person at the same company, a reply in the thread.
3. After the yes: create the new filter, read it back, compare with the plan, then delete the old one. Both at once do no harm. Deleting first leaves a gap.
4. Exact copy: delete the old one the same day. Any difference: leave both for two weeks, then look at what arrived.
5. A new filter that hides mail starts with a label only, for two weeks. This is not needed for a merge with zero differences. Never start with Trash.

Undo: delete the new filters, then bring the old ones back. The owner imports the .xml and ticks only the deleted ones, otherwise there are doubles. Or you create them again from the saved list, one by one. Say how many mails were filtered in between.
