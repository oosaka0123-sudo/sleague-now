# AGENTS.md — S.LEAGUE NOW

This repository follows the global governance in `oosaka0123-sudo/ai-master`.

## Project Source of Truth

- GitHub current code / Issue / PR / Commit / Actions are the project SSOT.
- Chat history and model memory are reference only.
- Do not recreate deployed files from memory when the verified current source is unavailable.

## Change Rules

- Prefer small, reviewable changes on a dedicated branch and PR.
- Preserve existing working layout, ranking, schedule, event, contact, and routing behavior unless the task explicitly requires change.
- When adding a new top-level public page, check the root `.htaccess` routing whitelist in the same task before production verification.
- Do not modify unrelated pages or CSS during a narrow fix.

## Chat persistence / knowledge routing

When the user says `このチャット内容をリポジトリに保存して` or gives an equivalent instruction, do not copy the raw conversation log into the repository. Normalize only durable or restart-critical information and route it to the existing Project source of truth.

- Before writing, re-read the current default branch and the relevant canonical files, plus related Issue / PR / Actions when needed.
- Current confirmed project specification, routing behavior, page structure, data behavior, and operating constraints -> update the existing `README.md` or other clearly responsible canonical document in place.
- Important long-lived design rationale -> create or update `DECISIONS.md` only when such a decision actually exists.
- Reusable operational or recovery procedure -> create or update `RUNBOOK.md` only when a reusable procedure actually exists.
- Unfinished work needed by the next AI/session -> use the Project handoff location defined by `ai-master`; if no dedicated location exists, use `HANDOFF.md`. Create it only when needed.
- Work history already recoverable from code, Issue, Pull Request, Actions, or Commit history -> do not duplicate it into Markdown.
- Prefer replacing stale current-state text over append-only chat summaries.
- Never save secrets, credentials, passwords, tokens, cookies, private keys, production-only confidential configuration, or private runtime data as chat persistence.
- After saving, report which canonical files changed and what was intentionally not duplicated.

## Data / Secret Boundary

Do not commit secrets, credentials, passwords, tokens, cookies, private keys, or production-only confidential configuration.

Runtime-generated data such as ranking/schedule caches should not be treated as hand-maintained source. If a generated file is required for local development, prefer a documented sample/schema rather than production data.

## Deployment Boundary

Routine site-specific production upload via the existing FTP/SFTP deployment path is authorized after verification. Destructive production data changes, secret or IAM changes, billing changes, and irreversible operations still require explicit human approval.

## Evidence

Do not report completion from code edits alone. Verify the applicable scope with syntax/test/review/PR/merge and, when relevant, production URL behavior.

## 自律マージ・本番配信（2026-12-07 オーナー承認）

- 実装 → PR → 差分確認・テスト・CI・必要な独立レビュー → 修復 → マージ → 既存の当サイト専用配信経路でデプロイ → 本番検証まで、AIが都度オーナー承認なしで実行する。GitHub標準のAuto-mergeが無効でも、検証合格後は通常のマージを使用できる。
- 失敗時は原因修復と再検証、必要に応じて既存の復旧手順に従う。未検証・失敗・権限不足を成功としない。テスト・必要な独立レビュー・配信範囲確認・バックアップ／ロールバックの安全策は維持する。
- 許可は当サイトの通常変更・既存配信経路の実行に限定する。main直接push・force-push、他サイト変更、認証・権限・Secret・DNS・課金設定変更、未承認の追加課金、破壊的操作、新たな配信基盤の変更は対象外。共通マスターの安全ルールを維持する。
- 既存文書の通常マージ・既存経路による配信に関する都度承認待ち記述より本方針を優先する。
