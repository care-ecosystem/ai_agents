# Runbook

## Stop it

Add **`agent:halt`** to the issue or the pull request. Every stage checks for it in
`scripts/guard.py` before a model is called, so nothing further runs and nothing further
is charged. Remove it to resume.

To stop everything everywhere, set `dry_run: true` under `defaults` in
`config/repos.yml` and push. Agents still comment; they change no labels, so nothing
advances.

To stop a run already in flight: cancel it in the Actions tab. A cancelled stage ④ may
leave a branch behind; delete it.

---

## It is not doing anything

In order of likelihood:

0. **The run shows `startup_failure` with no log.** A secret the engine needs is
   missing. GitHub kills a run at startup when `secrets: inherit` cannot satisfy a
   required secret, and it produces no annotation, no job and no log to read — the least
   diagnosable failure it has. The engine now declares its secrets optional and checks
   them in a first step instead, so this should present as a named error naming the
   missing secret. If you still see a bare `startup_failure`, the workflow file itself is
   invalid: run `actionlint` locally.
1. **The label was applied by `GITHUB_TOKEN`, not the App.** The symptom is exact:
   stage ① runs and finishes, and stage ② never starts. Check `AGENT_APP_ID` and
   `AGENT_APP_PRIVATE_KEY`, and check the App is installed on that repository.
2. **The repository is not in `config/repos.yml`.** The engine refuses with a named
   error in the run log.
3. **The caller workflow is missing** from the target repo. No event, no run.
4. **`agent:halt` or `agent:failed` is present.** The guard says so in the log.
5. **A pull-request stage with no `Closes #N`** in the description. The resolver refuses,
   because the state block lives on the issue and it cannot find it.

Start at the Actions tab of the target repo: an event that reached a workflow leaves a
run, even a skipped one.

## A stage failed

`agent:failed` is on the issue and a comment says which stage and why. The two cases:

- **The agent ran but did not move the label.** Usually the turn budget. Raise
  `max_turns` for that stage in `config/stages.yml`, or narrow the prompt.
- **The agent step errored.** Authentication, a rate limit, or a timeout. The run log
  says which.

To retry: remove `agent:failed` and re-apply the stage's trigger label. If it fails the
same way twice, the prompt or the budget is the problem — not the retry.

## It is stuck going round in circles

Stage ⑥ requests changes, stage ④ rebuilds, stage ⑥ requests changes again. The cap in
`config/repos.yml` (`max_iterations`, default 2) stops this: `scripts/guard.py` bumps the
counter in the state block and, on breach, applies `agent:failed` and `agent:halt` and
comments.

If it reached the cap, the agents disagree about something they cannot resolve. Read
stage ⑥'s findings. Usually either stage ③'s Conditions were ambiguous, or the change is
bigger than the pipeline should be attempting. Finish it by hand.

## Resetting an issue

```bash
gh issue edit N --repo owner/repo \
  --remove-label agent:spec-ready --remove-label agent:options-ready \
  --remove-label agent:arch-recommended --remove-label agent:needs-clarity \
  --remove-label agent:failed --remove-label agent:halt \
  --add-label agent:ready
```

To reset the rework counter, delete the pipeline state comment entirely — the one
containing `<!-- agent-state v1 ... -->`. It is rebuilt on the next stage.

## Changing a prompt

Edit `agent_pipeline/<stage>/PROMPT.md` **in the private rules repo**, commit to its
`main`. Target repositories pick it up on their next run; there is no version to bump,
no caller to update, and nothing to change in this repository. That is the point of the
control plane.

Before trusting a changed prompt: set `dry_run: true`, fire the stage by hand with
`gh workflow run pipeline.yml -f stage=... -f issue_number=...`, and read the output.

---

## Reviewing a pull request the pipeline produced

**`agent:signed-off` means two agents reviewed it and neither objected. No person has
read the code.** Everything upstream — the requirement, the design, the choice of
approach, the code, both reviews — was written by an agent. The label is a recommendation
from the same system that wrote the thing being recommended.

So review it as you would review a pull request from someone capable, fast, and with no
stake in whether it is right:

- **Start with stage ③'s Conditions and stage ⑥'s Conditions table.** Drift between what
  was approved and what was built is the most likely real defect, and it is the one
  thing the agents are checking themselves on.
- **Check the verification output in the pull request body is real.** It should be pasted
  command output, not a summary. A summary where output was asked for is a signal.
- **Read the `Known failures` and `Out of scope` sections.** They are where the honest
  problems are, if the stages did their job.
- **Treat the tests with the most suspicion.** A test written by the same agent that
  wrote the code tests the same misunderstanding.
- **Check the failure paths**, not the happy path. Stage ① listed them as acceptance
  criteria specifically so they could be checked here.

If the change touches authorization, tenancy, migrations or patient data, read every
line. The agents are instructed about all four, and instruction is not assurance.
