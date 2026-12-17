---
name: lanes-and-worktrees
description: Use this skill when you give work to other agents (lanes or sub-agents), and before you start, brief, review, merge or end such work, or make or remove a worktree.
---

# Lanes and worktrees

This skill uses ASD-STE100 Simplified Technical English.
The rules of [`AGENTS.md`](../../../AGENTS.md) also apply.

The supervisor is the session that gives work to other agents, reviews it and merges it. A lane is
one agent that changes tracked files on its own branch, in its own worktree. A sub-agent is an agent
that works in the checkout of the supervisor and does not commit.

## Two ways of work

`AGENTS.md` states the way of work of this repository. When it states none, use one checkout.

- **One checkout.** The supervisor commits in the main folder. One sub-agent at a time changes
  files there. It does not commit. The supervisor reviews, tests and commits its work. Do not commit
  while a sub-agent changes files in the same folder: the hooks stash the files that are not staged.
  Read-only agents can run at the same time. A long subject that must run in parallel, for example
  for some days, gets a lane worktree.
- **Lanes.** Each change to a tracked file goes in a lane: code, tests, specs, skills and decision
  entries. The supervisor writes no tracked file. It briefs the lanes, reads their reports, orders
  the reviews, merges in the integration worktree, and runs the tests on the merged head.

In both ways:

- When another project imports the main folder, for example as an editable install, keep the main
  folder on the agreed branch and in a working state.
- A fact search, a merge, a test run and a message need no lane.
- One lane or one sub-agent task has one subject that one review can cover, for example one spec item
  or one fix. A phase of work is a set of them.
- A fix round after a review is not new work. Resume the same agent, in the same worktree and on the
  same branch.
- Write the spec text and the tests first. Show that the tests fail. Then write the code.

## How many at the same time

There is no fixed number. With one checkout, one agent changes files and the others only read. With
lanes, two to five lanes at the same time is usual. Start a lane only when each of these is true:

1. It changes no file that a running lane changes. If it does, start it from the merge of that lane.
   A conflict in the tables of a decision log is easy to repair, and it does not stop a lane.
2. Its test runs can share the machine with the running work. A test that needs the machine alone,
   for example a timed test or the full run, runs in one place at a time. Other sessions on the same
   machine also share it. Agree the run with them by message.
3. The user can answer its questions. Do not have more than about five open questions for the user at
   the same time.
4. The supervisor can review its report soon after it ends.

Each lane that leaves open work adds an item to `open-work.md`. The limit of that file is hard.

## Reviews

- A review is not a lane. A new read-only agent does it, with no worktree of its own.
- It gets the code, the rule text and the words of the user, but not the conclusions of the agent that
  did the work. When you give it a doubt, tell it to try to show that the doubt is wrong.
- It changes no file. It reports each finding with its rank, a failure scenario and its location.
- Work with low risk merges on green after one review round. Work that can damage hardware or data
  gets a design review before the build, and a new review of each blocking fix. `AGENTS.md` says which
  work has that risk.

## The brief and the report

A brief holds:

- the goal, the worktree and the branch, and the words "work only there";
- the files that the agent can change, and the files that it must not change;
- the limits: no push, no PR and no AI attribution, and for a sub-agent no commit and no git command
  that changes state;
- the files to read first: `AGENTS.md`, the skills, and the named entries and spec sections;
- the decisions of the user, word for word, with the reference of each question;
- what is not decided, and must come back as a question;
- the facts that the supervisor found, marked "not verified" for the agent to check;
- the exact test commands;
- the words "leave the worktree clean, and write the run logs outside the worktree".

A report holds:

- for a lane, the head commit and the list of commits;
- what is done and what is not done, for each item, in groups of files;
- each claim as `path:line` with the quoted line;
- the evidence that the tests failed before the change and pass after it;
- the test commands, the test counts and the paths of the run logs;
- the choices of the agent, as a `proposed` decision entry, and its questions, each with a
  recommended answer;
- each fact that is not as the brief said, and what the agent did not verify.

The supervisor opens each cited line before it uses a claim. An agent does not stop for a question. It
builds on its recommended answer. It stops and asks first only for safety, for data loss, or for a
change that a user can see.

## Permanent worktrees

- The main folder. With lanes, when another project imports it, no work and no test run happens in
  it. It only gets a tested commit by a merge, with the word of the user each time. With one checkout,
  it is the place of work.
- The integration worktree, with lanes only. Only merges and the test runs on the merged head happen
  in it. No edit happens in it. Each lane starts from its head.
- `AGENTS.md` names each other permanent worktree. Each other worktree is a lane worktree, and it is
  temporary.
- Before a push, run the full test set once on the final merged head.

## Make a worktree

- Name the branch for the subject of the lane, in kebab case. Use the branch prefix of this
  repository, if it has one.
- Make the worktree a sibling folder of the main folder. Its name is the name of the main folder, a
  hyphen and the same subject as the branch. Do not shorten one of the two.
- Run `git worktree add -b <branch> ../<folder> <base commit>`. With lanes, the base is the head of
  the integration worktree.
- All worktrees of a clone share one hooks folder. When `AGENTS.md` sets `core.hooksPath` for each
  worktree, set it in the new worktree before its first commit. Without it, a commit runs no hooks.
- A new worktree has no environment and no ignored local folders, for example `plans/`. Its first
  test run must install the environment first. Do not copy local folders into it with `git clean -x`.
- A rebase does not move a branch that another worktree has checked out.
- Do not cite a commit of a lane branch in a tracked file before it is on the branch that it merges
  into. A cited commit cannot be rebased.

## Remove a worktree

- Remove the worktree at the merge. When the supervisor merges a lane and the merged head is green,
  it removes the worktree of the lane in that step, with `git worktree remove`.
- Never use force. If git refuses, report the files that it names.
- The branch stays until the push. After the push, delete it with `git branch -d`. That command
  refuses a branch that is not merged.
- The run logs go outside the worktree, for example to the scratchpad of the session.
- The status report of the supervisor lists each worktree that exists, and why it stays.
- No hook removes a worktree. A hook cannot know that a review is finished.
- A lane agent never removes a worktree. A lane agent leaves its worktree clean when it reports.

A worktree is safe to remove only when each of these is true:

1. Each commit of its head is in the branch that it merges into. The head is an ancestor of that
   branch, or `git cherry` marks each commit with `-`.
2. `git status --porcelain` prints nothing.
3. No agent works in it.
4. `git status --porcelain --ignored` shows only folders that a tool makes again, for example
   `.venv`, `node_modules`, caches and build output.

If a worktree has an ignored file that no tool can make again, do not remove the worktree. Move the
file out, or ask the user.

Never remove the main folder, the integration worktree, another permanent worktree, a worktree with
commits that are not merged, or a worktree whose lane can still get a fix round.
