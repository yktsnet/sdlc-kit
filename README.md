[🇬🇧 English](README.md) | [🇯🇵 日本語](README.ja.md)

# sdlc-kit

This repository distributes conventions for developing with AI agents (Claude Code) as units you copy into an existing repository: workflows, safeguards, and documentation standards. With them, a whole team can use a way of working that went well for one person.

[docs/development-approach.md](docs/development-approach.md) explains the thinking behind them: what people decide and what they leave to agents.

Documents in this repository linked from this page are in Japanese. External articles are marked individually.

| Without the conventions | With the conventions |
|---|---|
| Everyone asks differently, and output never looks the same | Output keeps the same shape when someone else takes over |
| The agent fills in what the request left out, and nobody can see where it guessed | Provisional choices are recorded in the issue or PR, and only what would hurt if wrong is asked first |
| Why it was built that way and what was checked stay in one person's head | Agreements and checks stay in the repository as issues, PRs, and guarantees |
| The agent checks its own work and lets its mistakes through | A verifier in a separate context judges against the agreed promises, and a reviewer looks for bugs the promises do not cover |
| Only documents and human attention stop pushes and merges to main | Hooks block them, and a person presses merge |

## Why

Once agents are running, the time goes not into writing code but into **deciding what to build** and **verification**.

Even when what to build is not fully decided, the agent guesses the conditions you did not state and finishes something that works. Because it works, the gap is easy to miss. In client work those conditions live where the users work, and asking alone does not bring them out. If you build the wrong thing quickly, the time you gained goes into rebuilding it.

Verification takes time because you have to decide whether to trust what was written. Agents make mistakes confidently, and if left alone they let both errors and destructive operations through. A person who tries to read every diff cannot keep up, and approval becomes a formality.

The code also never records what was promised, who approved it, or what was checked before calling it done. One person can keep that in their head, but it cannot be shared once more people are building, and with a client you also have to track the questions waiting for their answers. Even if you work alone, you are a different reader when you come back to it months later.

So this kit distributes places and procedures for keeping a record of agreement and verification inside the repository, in a form you choose based on who you build with: alone, as a team, or with a client.

## How it works

In every workflow, one change reaches `main` like this. **user** is a role name: the person who decides what to build, approves the promise, and presses merge.

```mermaid
flowchart TD
    A([🤖 Agent]) -->|writes| D[/"📋 Promise<br/>guarantees・criteria"/]
    U([👤 user]) ==>|approves| D
    D --> B[🛠️ Build on a branch]
    B --x|"push・merge"| M
    B --> Q{🔍 Verifier, reviewer<br/>separate contexts}
    Q -->|fix| B
    Q -->|pass| H{Needs a<br/>decision?}
    H -->|yes| J([👤 Feel, open decisions])
    J ==>|fix| B
    J ==>|OK| P
    H -->|no| P[📬 PR with evidence]
    P ==>|"👤 merge"| M[(🌿 main)]
```

Thick lines are the user's actions, and lines ending in `x` are paths the hooks reject. The promise is in the PR description when you build alone, and in a GitHub issue when you build as a team.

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

(The example asks to reject bookings that overlap in time for the same room.) `/work` handles declaration, approval, implementation, and the commit; `/hand-off` handles the verifier's judgment and opening the PR. If nothing needs the user's decision, such as how a screen feels to use, the agent continues into `/hand-off` without stopping.

In a team, one agent designs issues (the **consultant**) and another implements from an issue (the **executor**). The consultant's session calls `/issue-draft` to file an issue, and once the user approves it, the executor's session calls `/issue-work <issue number>`.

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

- **Only make conventions for what an agent cannot do on its own**: They cover three things: keeping decisions that need a person from being skipped, keeping records beyond the session, and staying consistent when someone else takes over. For work such as writing code or summarizing a change, asking at the time is enough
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
- Things tied to a machine (consistent tooling, rule distribution to every session, and secret mapping tables) cannot be distributed from a team repository, so they are not included. They live in [dotfiles-public](https://github.com/yktsnet/dotfiles-public)

## Docs

| Document | Contents |
|---|---|
| [docs/development-approach.md](docs/development-approach.md) | How this differs from design-document-first development, what people decide and what agents do |
| [docs/task-flows.md](docs/task-flows.md) | Differences between the three workflows, how to choose, signals for switching |
| [docs/flows/](docs/flows/) | One feature taken through a full cycle in solo, team, and client |
| [docs/lifecycle.md](docs/lifecycle.md) | The two driving documents and when they hand over |
| [docs/design-philosophy.md](docs/design-philosophy.md) | What becomes a convention, where records go, order of adoption, rules to follow |
| [units/README.md](units/README.md) | Contents of each unit, what to do after importing, adding a unit |

## Related

| Repository | Contents |
|---|---|
| [dotfiles-public](https://github.com/yktsnet/dotfiles-public) | The one-person development environment these conventions were taken from |
| [mgmt-kit](https://github.com/yktsnet/mgmt-kit) | Uses the output and records these conventions produce for hiring, growth, and reviews |

## License

MIT
