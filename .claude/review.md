# レビュー観点（tofu-backend 固有）

FastAPI + SQLAlchemy 2.0 + Pydantic v2 のブログ API。次の規約を基準にレビューする。

- `CLAUDE.md`
- `.claude/rules/architecture.md`
- `.claude/rules/coding-guidelines.md`
- `.claude/rules/testing-guidelines.md`
- `.claude/rules/logging-guidelines.md`
- 機能に対応する仕様ファイル（例: `.claude/rules/api-*.md`）

## 観点

- **レイヤー構造**: API 層にビジネスロジックがない。Repository はデータアクセスのみで commit しない。トランザクションは Service 層の `transaction` で管理する
- **API 仕様・データモデル**: 既存 API の仕様変更やモデル変更が、Issue で合意された範囲を超えていない。モデル変更には Alembic のマイグレーションがある
- **規約**: 命名、型注釈、定数（`common/constant.py`）・メッセージ（`common/message.py`）・エラーコード（`common/errorcode.py`）の定義場所、統一エラーレスポンス形式
- **ログ**: レベルの使い分け、二重ログになっていない、秘匿情報（トークン・パスワード・メールアドレス・Authorization ヘッダ）を出していない
- **テスト**: 変更に対応するテストがあり、`tests/api/`・`tests/services/` の構成と命名に沿っている。外部サービス（DB / S3）はモックしている
- **セキュリティ**: 認証（`get_current_user`）の付け忘れ、入力検証の漏れ
