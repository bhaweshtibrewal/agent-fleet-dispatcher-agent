# Changelog

All notable changes to Agent Fleet Dispatcher Agent are listed here. Versions follow semantic versioning.

## v0.5.4

- Fixed: `plan_check.py` took "e.g." and "i.e." and "and/or" and "n/a" in a done line for a file name. So a done line with nothing checkable passed. Those words no longer count as a path.

## v0.5.3

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.5.2

- The page has a new title: "Agent Fleet Dispatcher: run many coding agents and know what is safe to merge". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.
- `tools/check_repo.py` is the crew's current copy.

## v0.5.1

- Fixed: `land_check.py` could start a program that the `.git/config` of the checked repo names: a merge driver, a filter or the program of a remote. A plain `git clone` does not carry that config, a zip or a copied folder does. It starts none of them now. **So a merge driver of your own is not used: a file that needs it is shown as an ordinary merge.**
- Changed: a file behind a git filter is compared without the filter. Git LFS files are told apart, others are NOT CHECKED (exit 3).
- Fixed: with `diff.noprefix` in the git settings TEST CUT and WRITTEN TWICE were lost without a word. With `status.showUntrackedFiles=no` NOT COMMITTED missed new files.
- Fixed: a file name in the repo could write a false summary line on the screen.
- Fixed: a Python file with very many blank lines made the check slow.

## v0.5.0

- New: `scripts/land_check.py` checks the finished branches of several agents together before you merge. It finds conflicts, two numbered files with one number, a file one branch removes and another still names, two versions of one package, changes outside a task's write paths, work that was never committed, tests that were removed or skipped, lock files changed twice and one function written twice. It reads git and changes nothing. Tests and a demo included.
- Changed: `SKILL.md` starts with what you have (branches, a broken merge, a feature) and gives a result before it asks. The set-up asks 3 questions in place of 5.
- Changed: how many agents one person can answer moved to `references/running-the-fleet.md`.

## v0.4.1

Fixes to `plan_check.py`. Check plans that use patterns such as `src/*.py` once more: some passed although two agents could write the same file.

- Fixed: one task that writes `src/a.py` and another that writes `src/*.py` passed and were launched together. Patterns (`*`, `**`, `?` and `{a,b}`), `./` and `../`, backticks and upper or lower case are compared now.
- Fixed: a task line in the wrong format, for example with a bullet in front, was skipped without a word. It is an error now.
- Fixed: a misspelled cell such as `write:` was ignored, so its paths were never compared. It is an error now.
- Fixed: a task id used twice hid the first task. It is an error now.
- Fixed: an empty `GATES:` line passed. Write `GATES: none` when nothing needs a person.
- A plan file that cannot be read is exit 2 with one line.

## v0.4.0

- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- `examples/`: the input files of the runs in the README, so you can repeat them.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `agent-fleet-dispatcher-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
