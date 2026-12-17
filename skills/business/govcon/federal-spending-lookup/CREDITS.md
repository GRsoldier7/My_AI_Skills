# Credits

Adapted from `usaspending-api` and `usaspending-api-reference` in [mgifford/federal-contracting-skills](https://github.com/mgifford/federal-contracting-skills) at commit `b40e99728bf35f05c42f9c5d7c6d47158630b246`. MIT License, Copyright (c) James Jenrette / 1102tools. Full text in `LICENSE`.

## What we changed

- Example code became one read-only script with plain commands and clear exit codes.
- The two SDVOSB set-aside codes were swapped upstream. Corrected from live award records.
- A slow or failed count is reported as unknown, never as zero. An empty answer warns about spelling.
- Added: search for contracts that end in a window, the Defense data delay, the answer shape.
- Left out: loans and bulk downloads.

Data: USAspending.gov, a public service of the U.S. Department of the Treasury. This skill is not connected with it.
