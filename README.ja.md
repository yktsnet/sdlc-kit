[🇬🇧 English](README.md) | [🇯🇵 日本語](README.ja.md)

# sdlc-kit

AI エージェント（Claude Code）と開発するための型（ワークフロー・安全機構・文書規範）を、既存の repository へコピーで取り込める単位にして配る。1人がうまく回した進め方を、チームの誰もが使えるようにする。

人が何を決め、何をエージェントに任せるかという進め方の考えは [docs/development-approach.md](docs/development-approach.md) にある。

| 型が無いと | 型を入れると |
|---|---|
| 頼み方が人ごとに違い、成果物の形が揃わない | 担当が替わっても、同じ形の成果物が出る |
| 依頼に書かれていないことをエージェントが推測で埋め、どこを推測したかが残らない | 仮に決めた点が Issue か PR に残り、外れると困る点だけを先に人へ聞く |
| なぜそう作ったか、何を確かめたかが、作業した人の頭にしか残らない | 合意と確認の記録が Issue・PR・保証として repository に残る |
| エージェントが自分の実装を自分で確かめ、誤りごと通す | 別のコンテキストの確認者が約束を基準に判定し、レビュー役が約束に無い不具合を探す |
| main への push や merge を止めるのが、文書と人の注意だけ | フックが止め、merge は人が押す |

## Why

エージェントを走らせると、時間がかかるところはコードを書くことから、**何を作るかを決めること**と**検証**へ移る。

何を作るかが決まりきっていなくても、エージェントは書かれていない条件を推測で埋め、動くものを仕上げてしまう。動くので、条件が書かれていなかったことに気づきにくい。依頼主がいる仕事では、その条件は利用者の現場にあり、聞くだけでは出てこない。ずれたものを速く作れば、速くなった分の時間は作り直しで消える。

検証では、書かれたものを信じてよいかを確かめることに時間がかかる。エージェントは自信を持ったまま間違え、放っておけば誤りも破壊的な操作もそのまま通す。人が差分をすべて読もうとしても量に追いつかず、承認が形だけになる。

しかも「何を約束したか」「誰が承認したか」「何を確かめて完了としたか」はコードに残らない。1人なら頭の中で足りるが、作る人が増えると共有できず、依頼主がいれば答えを待つ問いまで追うことになる。1人でも、数か月後に読み返す自分は別の読み手である。

そこで本キットは合意と検証の軌跡を repository 内に残す置き場と手順を、誰と作るか（1人・チーム・依頼主あり）に合わせて選べる形で配る。

## How it works

どの作業フローでも、変更1本は次の形で `main` に入る。**user** は役名で、何を作るかを決め、約束を承認し、merge を押す人を指す。

```mermaid
flowchart TD
    A([🤖 エージェント]) -->|書く| D[/"📋 約束<br/>保証・完了条件"/]
    U([👤 user]) ==>|承認| D
    D --> B[🛠️ 作業 branch で作る]
    B --x|"push・merge"| M
    B --> Q{🔍 別文脈の<br/>確認者・レビュー役}
    Q -->|直す| B
    Q -->|合格| H{人の判断が<br/>要るか}
    H -->|要る| J([👤 使い心地・残る判断])
    J ==>|修正| B
    J ==>|OK| P
    H -->|要らない| P[📬 証拠付きの PR]
    P ==>|"👤 merge"| M[(🌿 main)]
```

太線は user の操作、`x` で終わる線はフックが拒否する経路を表す。約束を置く場所は、1人で作るなら PR 本文、チームで作るなら GitHub Issue である。

## Quick Start

```bash
git clone https://github.com/yktsnet/sdlc-kit.git
cd <取り込み先の repository>
for u in doc-style guards branch-pr flow-solo phase-mvp; do
  cp -R <sdlc-kit のパス>/units/$u/. .
done
```

例は1人で立ち上げる repository の組み合わせである。チームなら `flow-solo` を `flow-team` に、リリース済みなら `phase-mvp` を `phase-guarantee` に替える。どれを選ぶかは Units 節で決める。

コピーしたら、settings の snippet を merge し、`<...>` の欄を記入し、`CLAUDE.md` に参照を書いてから、PR で `main` に入れる。手順は [units/README.md の「取り込んだあと」](units/README.md#取り込んだあと) にある。

## Usage

取り込んだあとは、Claude Code で skill を呼んで進める。立ち上げなら、先に `/mvp-docs` で `PLAN.md` を書く。solo なら、やりたいことを1行で渡すと完了条件の宣言から始まる。

```text
> /work 同じ部屋で時間が重なる予約を受け付けないようにしたい
> /hand-off
```

`/work` が宣言・承認・実装・commit までを、`/hand-off` が確認者の判定と PR の作成を受け持つ。画面の使い心地のように user が決めることが無ければ、`/hand-off` まで続けて進む。

チームなら、Issue を設計するエージェント（**相談者**）と、Issue に基づいて実装するエージェント（**実行者**）を分ける。相談者のセッションで `/issue-draft` を呼んで Issue を起票し、user が承認したら、実行者のセッションで `/issue-work <Issue 番号>` を呼ぶ。

## Units

導入する機能は「単位（Unit）」に切り出してある。基盤のほかは、誰と作るかと開発のどの時期かで選ぶ。

### 常に入れる

規律を保つ基盤として、どの構成でも一緒に入れる。

- **`doc-style`**: 文書とコメントの書き方の規範と、書き手とは別のコンテキストで校正する役
- **`guards`**: `main` への直接 push、force push、`gh pr merge` を機械的に拒否する安全機構
- **`branch-pr`**: branch と PR の運用規約と、merge 済み branch を片付けるフック

### 誰と作るか・どの時期か

作業フローは3つから1つ選び、駆動文書は時期で替える。2つは別の軸で、どの組み合わせでもよい。

```mermaid
flowchart TD
    S([👤 取り込む repository]) --> Q1{範囲を依頼主の<br/>答えが決めるか}
    Q1 -->|はい| C[flow-team<br/>+ flow-client]
    Q1 -->|いいえ| Q2{作る人は複数か}
    Q2 -->|はい| T[flow-team]
    Q2 -->|いいえ| SO[flow-solo]
    C --> Q3{窓口を<br/>開発側に置くか}
    Q3 -->|はい| CU[+ customer]
    Q3 -->|いいえ| Q4
    CU --> Q4
    T & SO --> Q4{リリース済みか}
    Q4 -->|まだ| MVP["phase-mvp<br/>PLAN.md・JUDGE.md"]
    Q4 -->|済み| G["phase-guarantee<br/>Guarantee: コメント"]
```

- **作業フロー**: 文中では `flow-solo` を solo、`flow-team` を team、`flow-client` を重ねたものを client と呼ぶ。client では開発側が1人でも team を使う。違いと乗り換える合図は [docs/task-flows.md](docs/task-flows.md) にある
- **`customer`**: client で、顧客理解担当を開発側に置くなら重ねる。現場と試作から要件を引き出す手順と、依頼主への照会と回収の skill が入る
- **駆動文書**: その時期の開発を進め、更新され続ける文書を指す。交代する時期は [docs/lifecycle.md](docs/lifecycle.md) にある

### 必要なら足す

どの作業フローとも組め、単独でも入れられる。

- **`daily-report`**: push 済みの commit から、Issue や PR を追わない関係者向けの日報を書く
- **`walkthrough`**: 中核の機能を作り終えたときに、その入出力と判断を1本の解説書にする
- **`grasp`**: アプリが誰にどう使われ、機能どうしがどうつながるかを、初めて触る人向けの概要資料にまとめる
- **`secret-guard`**: パスワードや API キーが GitHub に届くのを、手元のフックと CI の gitleaks で減らす

## Design Decisions

- **型にするのは、エージェントが自力でできないところだけにする**: 人が判断すべき点を落とさせない、セッションを越えて記録を残す、担当者が替わっても揃える、の3つに絞る。コードを書く、変更点を要約するといった作業は、その場で頼めば足りる
- **約束を先に承認する**（Guarantee-Driven Development）: 振る舞いの保証は人が承認し、テストと実装はエージェントが書く。TDD がテストを先に書く規律なら、GDD は約束を先に承認する規律である。後から決めると、できたものに合わせた約束になる（[Zenn: 保証駆動開発](https://zenn.dev/yktsnet/articles/202608-guarantee-driven-development)）
- **役割ごとにエージェントを分けない**: 設計・実装・テストで分けると、受け渡しのたびに「なぜそうしたか」が落ちる。分けるのは、約束を決める側と作る側、作る側と判定する側のように、文脈を持ち込まないほうがよいところだけにする
- **禁止は機構に置く**: 文書に書いた禁止は、読み手の集中力が落ちた時点で守られなくなる。フックと deny で遮断し、拒否メッセージで正しいやり方を返す
- **決定的に確かめられるものはエージェントの点検に回さない**: エージェントの点検は同じ入力でも判定が変わることがある
- **コピーで配る**: 配布元を持たない人も手順を再現できる。取り込んだ時点でその repository の持ち物になり、配布元の変更は自動では届かない

ほかの規範と、それぞれの理由は docs/design-philosophy.md の「だから守ること」にある。

## Scope

- 機構は Claude Code の `.claude/`（settings の deny、フック、skill、subagent）に置いている。ほかのエージェントでは、規範の文書は読めても遮断と確認者は働かない
- どの作業フローも GitHub の PR と `gh` を前提にし、team と client は Issue も使う。ほかのホスティングでは手順を書き換える必要がある
- `doc-style` の規範は日本語の文書を対象にしている
- 端末に紐づくもの（道具の統一、規則の全セッションへの配布、機密の対応表）はチームの repository からは配れないので含めていない。それらは [dotfiles-public](https://github.com/yktsnet/dotfiles-public) の側にある

## Docs

| 文書 | 中身 |
|---|---|
| [docs/development-approach.md](docs/development-approach.md) | 旧来の開発との違い、人が決めることと任せること |
| [docs/task-flows.md](docs/task-flows.md) | 3つの作業フローの違い、選び方、乗り換える合図 |
| [docs/flows/](docs/flows/) | 同じ機能を solo・team・client で1周させた案内 |
| [docs/lifecycle.md](docs/lifecycle.md) | 2つの駆動文書と、交代する時期 |
| [docs/design-philosophy.md](docs/design-philosophy.md) | 何を型にするか、置き場の分け方、導入の順序、守ること |
| [units/README.md](units/README.md) | 単位ごとの中身、取り込んだあとにやること、単位を足すとき |

## Related

| リンク先 | 内容 |
|---|---|
| [dotfiles-public](https://github.com/yktsnet/dotfiles-public) | この型の切り出し元である、1人の開発環境 |
| [mgmt-kit](https://github.com/yktsnet/mgmt-kit) | この型で揃った成果物と記録を読み、採用・育成・評価に使う仕組み |

## License

MIT
