# Can AI agents reach and read the page?

Facts checked in the linked sources on 2026-12-16. Bot names and rules change: open the link again before you rely on one. `[VERIFY]` marks what we could not confirm.

Three checks decide. Everything else is extra.

| Check | Pass | Fail |
| --- | --- | --- |
| 1. Not blocked | robots.txt and the firewall let the wanted bots in | Blocked, or a challenge page instead of the content |
| 2. The answer is in the first HTML | Price, offer, hours, names are text in the raw HTML | Only a script brings them |
| 3. Status codes are real | Missing page: 404 or 410. Moved page: one 301 or 308 | Missing page: 200, or sent to the home page |

The same three are the basic "must" items of the [AgentReady list](https://agentready.org/) (version 2.0.1). A vendor leads that list, so treat it as advice, not as a standard.

## One command for all three

```bash
python3 scripts/seo_baseline.py https://<site> --sample 0 --page /pricing --expect '$49'
```

Keep the single quotes, or the shell eats the `$`. Choose words a buyer would ask for. The result is one of:

- `text`: in the HTML as words. Pass.
- `script`: only inside a script, or in JSON-LD. Fail.
- `code`: only in a tag, such as an `alt` text. Fail.
- `missing`: not in the HTML at all. Open the page in a browser. If you see it there, a script brings it.

## 1. Not blocked

The report shows each bot against `/` and against every page it read. Decide with the owner which groups to allow. They are separate choices.

| Group | Bots | What a block means |
| --- | --- | --- |
| Search | Googlebot, Bingbot | Out of normal search |
| AI search | OAI-SearchBot, Claude-SearchBot, PerplexityBot | Less chance to be found and cited in AI answers |
| On a person's request | ChatGPT-User, Claude-User, Perplexity-User | The assistant may not open the page for that person |
| Training | GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot | A licensing choice, not an error |

- [OpenAI](https://developers.openai.com/api/docs/bots): the bots are set one by one. Because a person starts ChatGPT-User, robots.txt may not apply to it. A change takes about 24 hours.
- [Anthropic](https://support.claude.com/en/articles/8896518): all three of its bots follow robots.txt.
- [Perplexity](https://docs.perplexity.ai/guides/bots): Perplexity-User generally ignores robots.txt. A change takes up to 24 hours.
- [Google](https://developers.google.com/crawling/docs/robots-txt/robots-txt-spec): the longest matching rule wins. A bot with its own group ignores the `*` group. A 404 for robots.txt means everything is allowed. A 5xx or 429 can stop crawling.

**robots.txt is only a request. The firewall decides.** "ok" in our report does not prove that a bot gets in. Check this too:

1. Look in the host's or CDN's bot settings for "block AI bots", "bot fight mode" or a challenge page.
2. Search the server log for the bot name and read the status codes. 200 is good. 403, 429 or 503 is a block.
3. No log access: write "firewall not checked". A request with a borrowed bot name proves little, because good firewalls also check the sender's IP address. OpenAI, Anthropic and Perplexity publish their addresses.

## 2. The answer is in the first HTML

- Our script runs no JavaScript, so it sees what a simple reader sees.
- Google can run JavaScript when the files are not blocked ([guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)). How far each AI bot runs it: `[VERIFY]`. Do not count on it.
- Fix in Next.js: render the text on the server. In the App Router, move the data out of `useEffect` into a Server Component. Fix in plain HTML: write the text into the file.
- A menu or tab that only hides text with CSS is fine. Text that is fetched after a click is not.
- Some servers send Markdown instead of HTML to clients that do not ask for HTML. That is fine when the facts are the same.

## 3. Status codes are real

- The script asks for an address that cannot exist. `missing page: 404` is right. 200 is a "soft 404": a reader takes the error page for content. [Google](https://developers.google.com/search/docs/crawling-indexing/http-network-errors) reports these in Search Console.
- That tests the top level only. Also try a made-up address in each section, such as `--page /blog/no-such-post`. There, `answers 404` in the findings is the right result.
- Next.js: [`notFound()`](https://nextjs.org/docs/app/api-reference/functions/not-found) gives a 404 only when it runs before the answer starts. After streaming has begun (inside `<Suspense>`), the status stays 200. So check that the item exists before the first `<Suspense>`.
- Plain HTML: set the host's 404 page, and switch off the rule that sends every address to `index.html`.
- Do not send missing pages to the home page.

## For agents that use the page

Agents that click work from the screenshot, the HTML and the accessibility tree ([web.dev](https://web.dev/articles/ai-agent-site-ux)). What helps people with a screen reader helps them too:

- real `<button>` and `<a href>`, not a clickable `<div>`
- a `<label for>` on each field
- a layout that does not jump

## What has no weight

- **llms.txt is optional.** [Google Search ignores it](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide). Never a finding above Low, and no promise of more visits.
- The same guide asks for no special AI files, no extra markup, no Markdown copies and no cutting of text into small pieces.
- **Lighthouse's "Agentic Browsing" group** shows "X of N passed", not a score, and is [still experimental](https://developer.chrome.com/docs/lighthouse/agentic-browsing). Report the fraction with `read_lighthouse.py` and name the failed checks. It counts llms.txt, so a fail on that one alone is no reason to act.

## Report line

`page | blocked bots | firewall: checked how, or not checked | expected text: text, script, code or missing | missing page status | fix`
