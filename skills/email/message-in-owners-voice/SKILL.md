---
name: message-in-owners-voice
description: Use before drafting, reviewing or approving any email, text, letter or outreach that goes out under a real person's name. Decides first whether the message should exist, then writes from that person's own sent mail, runs a script that rejects templates and batches, and needs a blind reader's pass before the owner sees it. Weak drafts are dropped, not shown.
license: MIT
metadata:
  version: "1.0.0"
  domain-category: email
  adjacent-skills: humanizer, email-inbox-triage, output-quality-no-slop
  last-reviewed: "2026-12-26"
---

# Message in the owner's voice

The usual failure is not bad grammar. It is a message nobody needed, sent to a name on a list, that reads like software wrote it. Most requests should end with fewer messages than were asked for.

## Hard limits
- At most 5 people in one round. If asked for more, run step 1 on each person and return only those with a named signal, at most 5. Zero is a valid result.
- One message, one yes. Never ask for approval of a batch.
- Never send. The owner approves the exact text.
- Never show a draft that failed a step. Report it in two lines: who, and why it was dropped.
- Never reuse wording from another message, also not from one the owner rejected.

## 1. Should this message exist?
Read the whole last exchange with this person, not a summary of it. Then answer in writing:
1. What did they last say, ask or offer?
2. What does the owner want to happen next?
3. Is a message the way to get it? Often the real step is a form, a call, a purchase, or nothing.
4. What is the real signal: a reply, a question, an introduction, a dated event at their company, a shared history? "They are in our target industry" and "their site has a contact form" are not signals. A mass email, newsletter or automated notice is never a signal, and neither is a shared category such as veteran, town or industry. A signal is something this person did or wrote to the owner alone, or a dated event at their company, with the date and source.

No signal, or a better step than a message: stop. The result is "No message. Do this instead: ...". That is a finished job.

A thank-you for a mass email, or a sales pitch sent back to someone who offered help, always fails here.

## 2. Is the target group a real choice?
Skip this for one person the owner already knows. For any new industry or list, the owner must have picked it from a compared shortlist. Show at least three options with: who already trusts or contacted the owner, what the buyer uses today and what it costs, why the owner beats that, and the rules or proof the buyer needs. A default in a plan is not a choice. If no such choice is on record, stop and ask for it.

Check the buyer's current software before claiming a gap. If a product they can already buy does the same job, the offer needs a different reason to exist.

## 3. Write
- Load the owner's voice file and 3 to 5 messages they wrote themselves, closest in relationship. No samples: say so and ask for three. Do not guess a voice. Skip sent mail that a bot probably wrote.
- Use the strongest writing model available for the draft.
- Start with their words or the shared fact, not with who the owner is.
- 35 to 70 words to someone new. As long as the owner usually writes to someone known.
- One ask, easy to answer in one line. No price, no service list, no company description, no tagline.
- Say only what is checked. Leave gaps visible to the owner, never filled.

## 4. Script check
Put each draft in its own text file, body only, then run:

`python3 scripts/check_messages.py draft1.txt draft2.txt`

It fails more than 5 drafts, drafts that share wording with each other, stock sales lines, and over-long cold messages. Add `--known` when the person already knows the owner. A FAIL means drop or start again from step 1. Do not reword until it passes.

A PASS only means no template was found. It says nothing about quality.

## 5. Four questions, answered honestly
- **Swap:** put another name on it. If it still works, drop it.
- **First line:** delete it. If nothing is lost, it was filler.
- **Reply:** would this busy person answer? Name the reason in one sentence.
- **Screenshot:** if they posted it online, would the owner be proud or embarrassed?

## 6. Blind reader
Give a separate agent only three things: the earlier thread, the owner's samples, the draft. Not your reasons, not that it is a draft from you. Ask:
1. Which parts sound like a machine or a sales tool? Quote them.
2. Did the owner write this? Yes, no, unsure.
3. As the receiver: reply, ignore, or be annoyed?
4. Should it have been sent at all?

It passes only with: no quoted machine lines, not "no" on 2, "reply" on 3, "yes" on 4. One rewrite is allowed. A second failure drops the message.

The writer never does this step. If no separate agent can read it, do not show the draft. Report "held: no independent reader" with the person and the signal.

## 7. Show the owner
For each survivor: the person, the signal in one line, the exact text, the one risk. Then the dropped ones in two lines each. After a send, save what the owner changed in the voice file as a rule with the quoted line. That is how it gets better.

## Reviewing someone else's draft
Start at step 1, not at the wording. Checking facts and banned phrases is not a review. If you briefed the work, you are not the independent reader.
