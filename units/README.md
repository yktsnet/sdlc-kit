# Units

取り込み先のリポジトリへ**コピーして使う**配布物。目的ごとに1つの単位にまとめてある。

単位は取り込み先の配置を写した形になっているので、ディレクトリの中身をそのままコピーすればよい。

```bash
cp -R units/<単位名>/. <取り込み先>/
```

ここには単位ごとに何が入るかと、入れる前に読むものを置く。並びは入れる順で、必須の3つ
（`doc-style`・`guards`・`branch-pr`）、作業フロー（3つから1つ）と `flow-client` に重ねる `customer`、フェーズの駆動文書、単独で足せるものの順である。

## doc-style — 日本語文書の書き方

文体、書かないもの、文書の組み立て、Mermaid 図の描き方の規範を置く。README・CLAUDE.md・`docs/` 配下・
PR 本文と、コード中の日本語コメントに当たる。

**選ばせない。** どの単位を入れるときも一緒に入れる。理由は
[doc-style.md](doc-style/docs/ops/doc-style.md) にある。

```text
.claude/skills/jp-writing/      文書の組み立てと文の書き方の規範。リンクを調べるスクリプトを同梱
.claude/skills/mermaid-diagram/ Mermaid 図を描くかの判断と、幅・形の基準
.claude/agents/jp-proofreader.md  日本語の表現を直す校正役
docs/ops/doc-style.md           リポに置く理由、リポ固有に決めること、校正役を呼ぶ決まり
```

## guards — 公開経路を塞ぐ

実行者が自分の変更を自分で公開に載せられない状態を作る。main への push、force push、
`gh pr merge` を拒否する。

**選ばせない。** どの単位を入れるときも一緒に入れる。

```text
.claude/hooks/no-push-to-main.sh   行為で判定する遮断
.claude/settings.guards.snippet.json   フックの登録と、文字列で足りる deny
docs/ops/guards.md                 なぜ文書でなく機構か、取り込んだあとにやること
```

入れる前に読む: [guards.md](guards/docs/ops/guards.md)

## branch-pr — ブランチと PR の扱い

ブランチの単位＝PR の単位。戻す範囲を変更1本に閉じるための決まりと、済んだブランチを
残さないための機構を置く。

**選ばせない。** どの単位を入れるときも一緒に入れる。

```text
.claude/hooks/branch-check.sh          セッション開始時にマージ済みブランチを掃除し、居残りを報告
.claude/settings.branch-pr.snippet.json  上記フックの登録
.github/workflows/                     マージされた PR の head ブランチを削除する
docs/ops/branch-and-pr.md              何を1本にするか、マージ、片付け、載せないもの
```

フックとワークフローは対で働く。リモートはマージ時にワークフローが消し、フックが報告するのは
その取りこぼし（マージ前に閉じた PR など）だけになる。

入れる前に読む: [branch-and-pr.md](branch-pr/docs/ops/branch-and-pr.md)

## flow-solo — 1人で作る

決める人と作る人が同じなら、こちら。着手前の合意を PR 本文に残し、Issue を立てない。

```text
.claude/skills/work/          完了条件を宣言し、実装してコミットまで
.claude/skills/hand-off/      完了条件を証拠で裏付け、PR を立てる。PR 本文の型を同梱
.claude/agents/completion-verifier.md  完了条件を work の宣言だけを基準に確かめる確認者
.claude/agents/code-reviewer.md  宣言に書いていない不具合を探すレビュー役
docs/ops/workflow.md          一周の流れ、乗り換える合図、取り込んだあとにやること
```

入れる前に読む: [workflow.md](flow-solo/docs/ops/workflow.md) /
[work](flow-solo/.claude/skills/work/SKILL.md)

## flow-team — チームで作る

作る人が複数いて、誰が何を持っているかを共有するなら、こちら。着手前の合意を GitHub Issue に
残す。三役（user / 相談者 / 実行者）の分業つき。

```text
.claude/skills/issue-draft/   相談者が Issue を設計して起票する。本文の型を同梱
.claude/skills/issue-work/    実行者が Issue に基づき実装し、判定を受けて PR を出す
.claude/skills/rework-review/ 相談者がマージ済みの PR の待ちと手戻りを束ね、繰り返す原因を Issue にする
.claude/scripts/issue.py       着手の条件、対象との一致、PR を出す条件を確かめる
.claude/agents/issue-verifier.md  実行者のコミットを Issue だけを基準に確かめる確認者
.claude/agents/code-reviewer.md  Issue に書いていない不具合を探すレビュー役
.claude/agents/screen-operator.md  画面をたどって見えたものと画面写真を返す操作役
docs/ops/roles.md             三役・確認者・レビュー役の境界、分業を緩める3経路
docs/ops/workflow.md          一周の流れ、一覧の読み方、並行して動かす決まり、起動と片付けの手順、待ちと手戻りの記録と分類、取り込んだあとにやること
```

入れる前に読む: [roles.md](flow-team/docs/ops/roles.md) /
[workflow.md](flow-team/docs/ops/workflow.md) /
[issue-draft](flow-team/.claude/skills/issue-draft/SKILL.md)

## flow-client — クライアントありで作る

作る範囲を開発の外にいる依頼主の答えが決めるなら、こちら。`flow-team` に重ねて入れる
（`flow-team` も一緒にコピーする）。依頼主への問いを Issue で追い、答えを待たずに
仮に置いて作る。

```text
.claude/skills/client-next/   届いた答えを回収し、次に着手する Issue を選ぶ。問いの型を同梱
docs/ops/client.md            何が変わるか、問いの Issue、仮に置いて作る決まり、取り込んだあとにやること
```

入れる前に読む: [client.md](flow-client/docs/ops/client.md)

## customer — 顧客を理解して要件を決める

要件を決め、依頼主の窓口を務める顧客理解担当を開発側に置くなら、`flow-client` に重ねて入れる（`flow-team` と `flow-client` も一緒にコピーする）。

```text
.claude/skills/qa-send/       問いの Issue から照会の一覧を下書きし、送ったら状態と照会の経路を直す
.claude/skills/qa-collect/    照会表・議事録・チャットの答えを問いの Issue に写す
docs/ops/customer.md          担当の分け方、顧客接点、2段のレビュー、操作チェックリスト、FB の渡し方、要件の正本の凍結と決定、取り込んだあとにやること
```

入れる前に読む: [customer.md](customer/docs/ops/customer.md)

## phase-mvp — 立ち上がり期の駆動文書

`PLAN.md`（何ができたら終わりか）と `JUDGE.md`（なぜその実装なのか）を対で持ち、実装中に
育てる。README へ昇華したら削除する。

```text
.claude/skills/mvp-docs/      2文書の作り方・記録する判断の粒度・テンプレ3枚
docs/ops/phase-mvp.md         足場として扱う理由、畳み方、次のフェーズへの移り方
```

入れる前に読む: [mvp-docs](phase-mvp/.claude/skills/mvp-docs/SKILL.md) /
[phase-mvp.md](phase-mvp/docs/ops/phase-mvp.md)

## phase-guarantee — リリース後の駆動文書

公開面の保証を、それを守るテストの直前の `Guarantee:` コメントに書く。約束はコメントをスクリプトで引き、既存の保証に
触れた差分はスクリプトが拾い、承認の無い変更は PR の前に止める。保証の宣言は user が承認し、テストの実装は実行者が書く。

既存リポに後から敷く用途で単独で入れてよい。

```text
.claude/scripts/guarantees.py     約束の検索と書き出し、承認した文との照合、既存の保証に触れた差分の検出
docs/ops/phase-guarantee.md       何を載せるか、保証節の書き方、取り込んだあとにやること
```

入れる前に読む: [phase-guarantee.md](phase-guarantee/docs/ops/phase-guarantee.md)

## daily-report — 日報

push 済みのコミットから、Issue も PR も開かない読み手（上司・ステークホルダー）へ向けた1枚を
書く。入力が git なので、どの作業フローとも組める。単独で入れてもよい。**作業フローと
一緒に入れることを勧める。** 作業フローは PR をこまめに出すので、その本数を日報が1枚にまとめる。

日報だけは `docs/reports/<担当者>/` と担当者ごとに分かれる。日報がファイル名を日付だけで
決めるからで、同じ日に2人が書くと1枚を取り合う。

```text
docs/reports/                 日報の置き場。担当者ごとのディレクトリは skill が作る
.claude/skills/daily-report/  日報 skill と出力テンプレート
docs/ops/daily-report.md      何のためにあるか、取り込んだあとにやること
```

入れる前に読む: [daily-report.md](daily-report/docs/ops/daily-report.md) /
[daily-report](daily-report/.claude/skills/daily-report/SKILL.md)

## walkthrough — 中核の機能の説明資料

中核の機能を1本作り終えたときに、その機能が何を受け取り、どう判断し、何を出すかを1本の解説書に
書き起こす。エージェントと進める実装は人の理解より速く進むので、作った直後に認知負債を返しておく
ためにある。読む人は資料を読み、資料を前提に AI へ質問し、必要になったときに手で確かめて動かす。
どこまで深めるかは読む人が決める。読む人には数か月後の作った本人も含むので、担当が1人でも読む人がいる。
作業フローとは独立していて、どれとも組める。単独で入れてもよい。

```text
.claude/skills/walkthrough/   資料が持つ要素と、書き方の決まり。資料と一覧の型は reference/
docs/ops/walkthrough.md       何のためにあるか、取り込んだあとにやること
```

入れる前に読む: [walkthrough.md](walkthrough/docs/ops/walkthrough.md) /
[walkthrough](walkthrough/.claude/skills/walkthrough/SKILL.md)

## grasp — アプリの全体像の概要資料

アプリに初めて触る担当者に向けて、アプリが誰にどう使われ、機能どうしがどうつながっているかを
1本の概要資料にまとめ、実装が進むたびに作り込む。作業フローとは独立していて、どれとも組める。

```text
.claude/skills/grasp/   概要資料の章立てと、差分を読んで作り込む手順
docs/ops/grasp.md       何のためにあるか、walkthrough との分け方、取り込んだあとにやること
```

入れる前に読む: [grasp.md](grasp/docs/ops/grasp.md) /
[grasp](grasp/.claude/skills/grasp/SKILL.md)

## secret-guard — 秘密情報を GitHub に上げない

パスワード・API キー・秘密鍵がコミットに入り、GitHub へ届くのを、手元と CI の両方で減らす。
`guards` は main への push とマージを止めるが、push する中身は見ない。Actions を使えないリポでも、
手元の層だけで入れられる。

```text
.claude/hooks/no-secret-commit.sh            Claude による、秘密を含むコミットと push を拒否する
.claude/settings.secret-guard.snippet.json   フックの登録
.claude/secret-guard.gitignore.snippet       .gitignore に足す、秘密を置くファイルの行
.github/workflows/gitleaks.yml               PR と main への push を gitleaks で調べる
docs/ops/secret-guard.md                     どの層で何を止めるか、GitHub の設定、取り込んだあとにやること
```

入れる前に読む: [secret-guard.md](secret-guard/docs/ops/secret-guard.md)

## 取り込んだあと

**各単位の `docs/ops/` を読む。** 何をやるか（settings のマージ・`<...>` の欄の記入・CLAUDE.md への
記載）はそこに書いてある。配布元へ戻る必要はない。

共通してやることは4つ。コミットの無いリポでは、先に最初のコミットを作り、`main` を GitHub へ push しておく。
`guards` を入れたあとは、エージェントから `main` へ push できない。

1. `.claude/settings.*.snippet.json` をすべて `.claude/settings.json` へマージし、snippet を消す。既にある `deny` と
   フックは残し、配列の末尾に足す
2. 各文書の「取り込んだあとにやること」と「このリポで決めること」が挙げる `<...>` の欄を埋める。`<番号>` のように
   実行のたびに値が変わるものは残す
3. `CLAUDE.md` に、フェーズと作業フローへの**参照**を書く
4. 取り込んだ変更は `day/<日付>` のブランチでコミットし、PR で `main` に入れる

**`CLAUDE.md` へ単位の規約を書き写さない。** 書き写すと取り込むたびに書き起こしが要り、
リポジトリごとに文言が分かれる。`CLAUDE.md` に置くのは、そのリポ固有のことと参照だけにする。

## 文書・skill・材料の受け持ち

単位の中身は4か所に分かれる。**同じことを2か所に書かない。** 書くと片方だけが直され、
規則と手順が食い違う。単位を直すとき、足すときもこれに沿って分ける。

| 置き場 | 持つもの | 読む人 |
|---|---|---|
| `docs/ops/*.md` | なぜそうするか、変えない決まり、取り込んだあとに1回だけやること | 人。複数の skill も指す |
| `.claude/skills/<name>/SKILL.md` | 手順。進める順序、コマンド、止まるところ、人に尋ねること | skill を呼んだときのエージェント |
| `.claude/skills/<name>/reference/` | 実行中に使う材料。型、checklist、聞き取りの質問 | 実行中のエージェント |
| `.claude/agents/<name>.md` | subagent の役が実行中に従う決まり。受け取るもの、見るもの、しないこと、返すもの | 呼ばれた subagent |

- **文書を残すのは、skill を通らない作業にも規則が及ぶようにするためである。** マージする人、
  レビューする人、エージェントを使わずに手で直す人も同じ規則の下にいる。skill は呼んだときに
  しか読まれない
- **複数の skill にまたがる決まりは文書に1つだけ置く。** skill は「どこそこの表に従う」と
  指し、中身を写さない
- **skill は理由を繰り返さない。** 理由が要る手順では文書の節を指す
- **文書は手順を書かない。** 進める順序とコマンドは skill が持つ

## 単位を直す・足すとき

配布元の不備に気づいたら、このリポジトリの `units/` を直す。コピー先を直しても配布元には戻らない。
逆に、コピー先で入れたリポ固有の書き換えを配布元へ持ち込まない。配布元では `<...>` の欄のままにしておく。

単位を足すときは、`units/<name>/` に取り込み先の配置をそのまま写す。深さを揃えておけば、
コピーは `cp -R units/<name>/. <取り込み先>/` の一手で済む。足したら、本ファイルと
[README](../README.ja.md) の Units 節の該当する区分に単位名を足す。作業フローか駆動文書の単位なら、
Units 節の分岐図にも足す。
