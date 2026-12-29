[🇬🇧 English](README.md) | [🇯🇵 日本語](README.ja.md)

# sdlc-kit

This repository distributes conventions for developing with AI agents (Claude Code) as units you copy into an existing repository: workflows, safeguards, and documentation standards. With them, a whole team can use a way of working that went well for one person.

These conventions come from the practices developed in one person's environment, [dotfiles-public](https://github.com/yktsnet/dotfiles-public); they are the parts that carry over to team repositories. [mgmt-kit](https://github.com/yktsnet/mgmt-kit) reads the output and records that these conventions produce and uses them for hiring, growth, and reviews.

Documents in this repository linked from this page are in Japanese. External articles are marked individually.

| Without the conventions | With the conventions |
|---|---|
| Everyone asks differently, and output never looks the same | Output keeps the same shape when someone else takes over |
| The agent fills in what the request left out, and nobody can see where it guessed | Provisional choices are recorded in the issue or PR, and only what would hurt if wrong is asked first |
| Why it was built that way and what was checked stay in one person's head | Agreements and checks stay in the repository as issues, PRs, and guarantees |
| The agent checks its own work and lets its mistakes through | A verifier in a separate context checks against the agreed promises only |
| Only documents and human attention stop pushes and merges to main | Hooks block them, and a person presses merge |

## Why

Once agents are running, the time goes not into writing code but into **deciding what to build** and **verification**.

Even when what to build is not fully decided, the agent guesses the conditions you did not state and finishes something that works. Because it works, the gap is easy to miss. In client work those conditions live where the users work, and asking alone does not bring them out. If you build the wrong thing quickly, the time you gained goes into rebuilding it.

Verification takes time because you have to decide whether to trust what was written. Agents make mistakes confidently, and if left alone they let both errors and destructive operations through. A person who tries to read every diff cannot keep up, and approval becomes a formality.

The code also never records what was promised, who approved it, or what was checked before calling it done. One person can keep that in their head, but it cannot be shared once more people are building, and with a client you also have to track the questions waiting for their answers. Even if you work alone, you are a different reader when you come back to it months later.

So this kit distributes places and procedures for keeping a record of agreement and verification inside the repository, in a form you choose based on who you build with: alone, as a team, or with a client.

## Principles

Only three things become conventions, the ones an agent cannot get past on its own. For work such as writing code or summarizing a change, asking at the time is enough.

| Principle | What becomes a convention | Main units |
|---|---|---|
| **Do not let decisions that need a person get skipped** | Approving guarantees, declaring completion criteria, merging | Workflows, `guards` |
| **Keep records beyond the session** | Driving documents, issues, guarantees | Driving documents, workflows |
| **Stay consistent when someone else takes over** | Writing style, branch and PR handling, where things go, daily reports | `doc-style`, `branch-pr`, `daily-report` |

When output has a consistent shape, differences between people show up as differences in substance rather than format, so the output also helps measure where each person stands. [docs/design-philosophy.md](docs/design-philosophy.md) explains the reasons for these three and how records are divided between places.

## How it works

### Approve the promise first, and let another agent judge

**user** in this README is a role name: the person who decides what to build, approves guarantees and presses merge. When you build as a team, two separate agents join the user: one designs issues (the **consultant**) and one implements from an issue (the **executor**) ([roles.md](units/flow-team/docs/ops/roles.md)). When you build alone, only one agent joins, working in the same session as the user (the **implementer**).

In every workflow, one change reaches main like this.

```mermaid
flowchart TD
    A([🤖 Agent]) -->|writes| D[/"📋 Promise<br/>guarantees・criteria"/]
    U([👤 user]) ==>|approves| D
    D --> B[🛠️ Build on a branch]
    B --x|"push・merge"| M
    B --> Q{🔍 Verifier in<br/>separate context}
    Q -->|fail| B
    Q -->|pass| H{👤 Feel and diff}
    H -->|fix| B
    H -->|OK| P[📬 PR with evidence]
    P ==>|👤 merge| M[(🌿 main)]
```

Thick lines are the user's actions; lines ending in `x` are paths the hooks reject.

In solo, the promise is in the PR description; in team and client, it is in a GitHub issue. The verifier does not get the builder's explanation and judges against the promise only. It runs just before the PR is opened in solo, and right after implementation in team. The verifier works out the expected values of the tests again on its own, and breaks the calculation on purpose to see whether the test fails. Its judgment comes back like this.

| Promise | Judgment | Evidence |
|---|---|---|
| Bookings that touch at the boundary are both accepted | Pass | `test_adjacent_accepted`. It failed when `<` in the check was changed to `<=` |
| A cancelled booking does not count as an overlap | Fail | Booking the same time as a cancelled one returned 409 |
| The booking screen shows the conflicting booking | Cannot judge | No browser available, so it is left for a person to check |

What remains for the user is how it feels to use, whatever could not be judged, and whether to accept anything that departs from the promise.

### Sort what is undecided into three

If everything is put to a person, the questions get approved unread. If everything is guessed, nobody checks it. Before writing the promise, the agent sorts what is undecided.

| What is undecided | What to do |
|---|---|
| A document or the existing code gives grounds | Promise it |
| No grounds, but easy to fix later if wrong | Build on a provisional choice, and keep it on record as one |
| No grounds, and it would hurt if wrong (a wrong amount, deleted data that cannot come back) | Ask a person, and do not build that part until there is an answer |

### With a client, separate understanding the customer from building

```mermaid
flowchart TD
    Site(["🏢 Where users work"]) -->|watch, ask| Know
    Know["🔎 Understanding<br/>decide what to build"] -->|requirements| Build
    Build["🛠️ Building<br/>build and verify"] -->|prototype| Know
    Build -.->|provisional choices| Client(["👤 Client"])
    Client -.->|answers| Know
```

Dotted lines are exchanges with the client, which go on while building continues.

The chores users avoid out of habit and the exceptions no document mentions only come out when you watch them work or let them try something that runs. If the person deciding requirements is also busy checking the implementation, there is no time to pick these up. So that person (the **customer liaison**) is kept apart from building, and working prototypes and questions connect the two sides instead of documents.

[customer.md](units/customer/docs/ops/customer.md) covers how the roles are divided and how to show prototypes.

## Quick Start

```bash
git clone https://github.com/yktsnet/sdlc-kit.git
cd <target repository>
for u in doc-style guards branch-pr flow-solo phase-mvp; do
  cp -R <path to sdlc-kit>/units/$u/. .
done
```

This example is the set for a new repository that one person is starting. For a team, replace `flow-solo` with `flow-team`; if the project is already released, replace `phase-mvp` with `phase-guarantee`. The Units section explains which to choose.

After copying, merge the settings snippets, fill in the `<...>` fields, add references in `CLAUDE.md`, and bring the result into `main` through a PR. The steps are in [the "取り込んだあと" (after importing) section of units/README.md](units/README.md#取り込んだあと).

## Usage

After importing, you work by calling skills in Claude Code. When starting a project, write `PLAN.md` with `/mvp-docs` first. In solo, describe what you want in one line, and the work starts with a declaration of completion criteria.

```text
> /work 同じ部屋で時間が重なる予約を受け付けないようにしたい
> /hand-off
```

(The example asks to reject bookings that overlap in time for the same room.) `/work` handles declaration, approval, implementation, and the commit; `/hand-off` handles the verifier's judgment and opening the PR. In team, the consultant's session calls `/issue-draft` to file an issue, and once the user approves it, the executor's session calls `/issue-work <issue number>`.

## Units

The features are split into units. Apart from the base, you choose them by who you build with and which phase of development you are in.

### Always include

The base that keeps the discipline. Every setup includes it.

- **`doc-style`**: Standards for writing documents and comments, plus a role that proofreads in a context separate from the writer
- **`guards`**: Safeguards that mechanically reject direct pushes to `main`, force pushes, and `gh pr merge`
- **`branch-pr`**: Rules for branches and PRs, plus a hook that cleans up merged branches

### Who you build with, and which phase

Pick one of the three workflows, and switch driving documents as the phase changes. The two choices are independent, so any combination works.

```mermaid
flowchart TD
    S([👤 Target repo]) --> Q1{Do client answers<br/>set the scope?}
    Q1 -->|yes| C[flow-team<br/>+ flow-client]
    Q1 -->|no| Q2{More than<br/>one builder?}
    Q2 -->|yes| T[flow-team]
    Q2 -->|no| SO[flow-solo]
    C --> Q3{Client contact<br/>on the dev side?}
    Q3 -->|yes| CU[+ customer]
    Q3 -->|no| Q4
    CU --> Q4
    T & SO --> Q4{Released?}
    Q4 -->|not yet| MVP["phase-mvp<br/>PLAN.md・JUDGE.md"]
    Q4 -->|yes| G["phase-guarantee<br/>Guarantee: comments"]
```

- **Workflows**: In this README, `flow-solo` is called solo, `flow-team` is team, and `flow-team` with `flow-client` on top is client. Client builds on team even when one person develops. [docs/task-flows.md](docs/task-flows.md) describes the differences and the signals for switching
- **`customer`**: Add on top of client when the development side has a customer liaison. It adds procedures for drawing out requirements from the field and from prototypes, and skills for sending questions to the client and collecting answers
- **Driving documents**: The documents that drive development during a given phase and are updated throughout it. [docs/lifecycle.md](docs/lifecycle.md) explains when one hands over to the next

### Add when needed

Combine with any workflow, or install on their own.

- **`daily-report`**: Writes a daily report from pushed commits for stakeholders who do not follow issues or PRs
- **`walkthrough`**: When a core feature is finished, turns its inputs, outputs, and decisions into one explainer
- **`grasp`**: Summarizes who uses the app and how, and how features connect, as an overview for people new to it
- **`secret-guard`**: Reduces passwords and API keys reaching GitHub, with a local hook and gitleaks in CI

## Design Decisions

- **Approve the promises first (Guarantee-Driven Development)**: People approve the guarantees on behavior; the agent writes the tests and the code. If TDD is the discipline of writing tests first, GDD is the discipline of approving promises first. If you decide on the promise afterward, it bends to fit whatever was built ([Zenn: Guarantee-Driven Development](https://zenn.dev/yktsnet/articles/202608-guarantee-driven-development), Japanese)
- **Do not split agents by job**: Splitting into design, implementation and testing drops the "why" at every handoff. Agents are separated only where carrying the context over does harm: between deciding the promise and building, and between building and judging
- **Enforce prohibitions with mechanisms**: A prohibition written in a document stops being followed the moment the reader's attention drops. Hooks and deny rules block it, and the rejection message points to the right path
- **Do not leave deterministic checks to agent review**: An agent's review can judge the same input differently each time
- **Distribute by copying**: People without the source repository can still reproduce the procedures. Once imported, the units belong to that repository, and changes at the source do not arrive automatically

The other rules and the reasons for each are in the "だから守ること" (rules to follow) section of docs/design-philosophy.md.

## Scope

- The mechanisms live in Claude Code's `.claude/` (settings deny rules, hooks, skills, subagents). With other agents the documents can still be read, but the blocking and the verifiers do not work
- Every workflow assumes GitHub PRs and `gh`; team and client also use issues. Other hosting services need the procedures rewritten
- The `doc-style` standards target documents written in Japanese
- Things tied to a machine (consistent tooling, rule distribution to every session, and secret mapping tables) cannot be distributed from a team repository, so they are not included. They live in dotfiles-public

## Docs

| Document | Contents |
|---|---|
| [docs/task-flows.md](docs/task-flows.md) | Differences between the three workflows, how to choose, signals for switching |
| [docs/flows/](docs/flows/) | One feature taken through a full cycle in solo, team, and client |
| [docs/lifecycle.md](docs/lifecycle.md) | The two driving documents and when they hand over |
| [docs/design-philosophy.md](docs/design-philosophy.md) | What becomes a convention, where records go, order of adoption, rules to follow |
| [units/README.md](units/README.md) | Contents of each unit, what to do after importing, adding a unit |

## License

MIT
