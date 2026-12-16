# Forms

Check the form in the browser. Type into it if that stays on the page, but never send it. A real send needs the owner's yes.

The technical points in parts 2 to 4 are adapted from Chrome's [forms guide](https://github.com/GoogleChrome/modern-web-guidance/blob/f86bda736bdb4cf7391e097b74adb0c2c8b700d0/skills/modern-web-guidance/guides/forms/forms.md), by Google and its contributors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We shortened and reworded it.

## 1. Should this field exist?

For each field ask who uses the answer, for what, and what breaks without it ([GOV.UK uses a similar check](https://www.gov.uk/service-manual/design/designing-good-questions)). No clear answer means remove it. "Nice to have" is not a reason.

- Ask for the least that lets the next step happen. A reply needs one contact route, not two.
- Extra care for health details, birth dates, addresses and ID numbers. If a field asks for health details, stop and mark it "owner decides".
- If a field looks odd, say why you ask, right beside it.
- Do not force an account when the task does not need one.
- Short is not always better. A question that tells the visitor "this is not for you" can save both sides time. The owner of the sales step decides that.

In a survey of online shoppers, 18% had left a purchase because the shop wanted an account, and 17% because checkout was too long or complicated ([Baymard](https://baymard.com/lists/cart-abandonment-rate), United States, people who were only browsing left out). This is about shop checkouts. It does not tell you how a contact form will do. Never quote "each field costs X%" without a study of your own page.

## 2. Labels

- Every field has a visible label above it, tied to the field in the code (`for` and `id`, or the label around the field).
- Grey example text inside the box is not a label. It disappears when people type, and they forget what was asked ([Nielsen Norman Group](https://www.nngroup.com/articles/form-design-placeholders/)).
- Mark required fields in words or with an explained sign, and in code with `required`. Mark them even when all are required ([Nielsen Norman Group](https://www.nngroup.com/articles/required-fields/)). Marking the optional ones too is fine.
- One field for the full name, unless a system truly needs the parts ([GOV.UK](https://design-system.service.gov.uk/patterns/names/)).
- Put format hints beside the field, not only in an error.

## 3. Filling in

- Use the right field type (`email`, `tel`) and the matching `autocomplete` value, so phones show the right keys and can fill in known details.
- One column. Text in fields at least 16 pixels. Fields and buttons about 48 pixels high on touch screens.
- Allow pasting, also for passwords and codes.
- Several steps: show where you are, let people go back, and keep what they typed. Show the final price or promise before the last step.
- A consent box starts empty. Marketing consent is separate from the request itself.

## 4. Errors

- Check a field after the person leaves it, and only if they changed it. Do not complain while they are still typing.
- Remove the message as soon as the field is right.
- On send, go to the first field with a problem, or to a list of the problems.
- Say what is wrong and how to fix it: "Enter an email like name@example.com", not "Invalid input". Show it by the field, with words and not only a colour ([Nielsen Norman Group](https://www.nngroup.com/articles/error-message-guidelines/)).
- Do not grey out the send button to block mistakes. Lock it only after a valid send, so nothing goes out twice.
- Never clear the form after an error.

## 5. The send button and what follows

- The label says what happens: "Request my call", "Send my question".
- Beside it, say who replies, how, and when. Only promise what the firm does.
- Link the privacy notice where data is asked for.
- The thank-you message repeats what happens next and gives another way to reach the firm.

## 6. Pass to the builder, do not judge from the page

You cannot see these from outside. List them as "not checked":

- the server checks every field again
- forms that change something are protected against forged requests
- personal details are not put in web addresses, logs or analytics
- spam protection works without sight and without a mouse
- the request really arrives, and someone answers it
