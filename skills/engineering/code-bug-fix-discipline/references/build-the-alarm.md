# Build the alarm

The alarm is one command that is red while the bug exists. Try these from the top; the first that reaches the bug wins.

| The bug shows up in | Build |
|---|---|
| A function or module | a failing test, as close to the real caller as you can get |
| An HTTP service | a script that sends the request and compares the answer |
| A command-line tool | a run with a saved input, compared with a saved good output |
| A web page | a headless browser script that checks what is on the page, plus the console |
| Production only | a saved request or event, secrets removed, played back locally |
| A worked-before case | `git bisect run <alarm>` between the good and the bad commit, in a separate clean copy; keep the alarm script outside the repository, and let it end with 125 when a commit cannot be built |
| Two environments that differ | same input through both, then compare the outputs |
| "Sometimes wrong" results | many random inputs with a rule that must always hold; print the seed |
| CI only | the same image, versions, time zone, order and number of parallel jobs as CI |

## Sharpen it

- Faster: skip start-up work, run one test, keep a prepared state.
- Sharper: check the exact wrong value or message.
- Steadier: fix the clock and the random seed, use an empty temporary folder, replace the network.

## It fails only sometimes

You do not need a perfect repeat, you need a higher rate. Run it 100 times and count. Then push the rate up: run copies side by side, load the machine, change the test order, add a short wait at the place where two things could cross. Note rate and run count before ("31 of 100") and after the fix.

How many clean runs are enough: if it failed at rate p, then about 3/p clean runs in a row leave roughly a 5 percent chance of plain luck. At 2 percent that is 150 runs, not 10.

A retry that hides it is not a fix.

## Check the alarm itself

- Does it go red for the reason in the report? Read the message.
- Does it go green on a version known to be good? If it never does, it is broken, not the code.
- If you made it red by editing a file, compare with a clean copy to prove that the edit was there.
