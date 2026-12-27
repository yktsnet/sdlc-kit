[🇬🇧 English](README.md) | [🇯🇵 日本語](README.ja.md)

# sdlc-kit

This repository distributes conventions for developing with AI agents (Claude Code) as units you copy into an existing repository: workflows, safeguards, and documentation standards. With them, a whole team can use a way of working that went well for one person.

These conventions come from the practices developed in one person's environment, [dotfiles-public](https://github.com/yktsnet/dotfiles-public); they are the parts that carry over to team repositories. [mgmt-kit](https://github.com/yktsnet/mgmt-kit) reads the output and records that these conventions produce and uses them for hiring, growth, and reviews.

Documents in this repository linked from this page are in Japanese. External articles are marked individually.

| Without the conventions | With the conventions |
|---|---|
| Everyone asks differently, and output never looks the same | Output keeps the same shape when someone else takes over |
| Why it was built that way and what was checked stay in one person's head | Agreements and checks stay in the repository as issues, PRs, and guarantees |
| The agent checks its own work and lets its mistakes through | A verifier in a separate context checks against the agreed promises only |
| Only documents and human attention stop pushes and merges to main | Hooks block them, and a person presses merge |

## Why

Once agents are running, the bottleneck moves from writing code to **verification** and **conveying intent**.

Verification takes time because you have to decide whether to trust what was written. Agents make mistakes confidently, and if left alone they let both errors and destructive operations through. Conveying intent breaks down because the agent infers the conditions you did not state and finishes something that works. Because it works, the gap is easy to miss.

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

In solo, the promise is in the PR description; in team and client, it is in a GitHub issue. The verifier does not get the builder's explanation and judges against the promise only. It runs just before the PR is opened in solo, and right after implementation in team. The user looks at how it feels to use and decides whether to accept anything that departs from the promise. Checking behavior is left to the verifier and the tests.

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
- **`customer`**: Add on top of client when someone on the development side decides requirements and acts as the client's contact (the **customer liaison**). It adds procedures for drawing out requirements from the field and from prototypes, and skills for sending questions to the client and collecting answers
- **Driving documents**: The documents that drive development during a given phase and are updated throughout it. [docs/lifecycle.md](docs/lifecycle.md) explains when one hands over to the next

### Add when needed

Combine with any workflow, or install on their own.

- **`daily-report`**: Writes a daily report from pushed commits for stakeholders who do not follow issues or PRs
- **`walkthrough`**: When a core feature is finished, turns its inputs, outputs, and decisions into one explainer
- **`grasp`**: Summarizes who uses the app and how, and how features connect, as an overview for people new to it
- **`secret-guard`**: Reduces passwords and API keys reaching GitHub, with a local hook and gitleaks in CI

## Design Decisions

- **Approve the promises first (Guarantee-Driven Development)**: People approve the guarantees on behavior; the agent writes the tests and the code. If TDD is the discipline of writing tests first, GDD is the discipline of approving promises first. If you decide on the promise afterward, it bends to fit whatever was built ([Zenn: Guarantee-Driven Development](https://zenn.dev/yktsnet/articles/202608-guarantee-driven-development), Japanese)
- **Separate the role that decides from the role that builds**: In a team, the consultant and the executor work in separate sessions, so the promise is not rewritten to suit the implementation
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
