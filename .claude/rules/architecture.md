# アーキテクチャ

本ドキュメントでは、バックエンド API のアーキテクチャについて説明する。

## 技術スタック

| カテゴリ           | 技術                    |
| ------------------ | ----------------------- |
| フレームワーク     | FastAPI                 |
| ORM                | SQLAlchemy 2.0          |
| バリデーション     | Pydantic v2             |
| データベース       | PostgreSQL 16           |
| DB ドライバ        | psycopg 3.x             |
| マイグレーション   | Alembic                 |
| 認証               | JWT (python-jose)       |
| ストレージ         | AWS S3 / LocalStack     |
| コンテナ           | Docker / Docker Compose |

## ディレクトリ構造

```
backend/
├── app/
│   ├── main.py                 # FastAPIアプリケーション設定
│   ├── api/                    # APIエンドポイント
│   │   ├── admin/              # 管理者用API
│   │   │   ├── auth.py         # 認証エンドポイント
│   │   │   ├── post.py         # 記事管理エンドポイント
│   │   │   ├── image.py        # 画像管理エンドポイント
│   │   │   └── router.py       # 管理ルーター集約
│   │   ├── public/             # 公開API
│   │   │   ├── post.py         # 公開記事エンドポイント
│   │   │   └── router.py       # 公開ルーター集約
│   │   └── router.py           # 全ルーター集約
│   ├── core/                   # コア機能
│   │   ├── config.py           # 環境変数設定
│   │   ├── security.py         # JWT認証・パスワード管理
│   │   ├── validation.py       # バリデーションメッセージ
│   │   └── exceptions/         # カスタム例外
│   ├── db/                     # データベース設定
│   │   ├── base_class.py       # SQLAlchemyベースモデル
│   │   └── database.py         # DB接続設定
│   ├── models/                 # SQLAlchemy ORMモデル
│   ├── schemas/                # Pydanticスキーマ
│   ├── services/               # ビジネスロジック
│   ├── repositories/           # データアクセス層
│   │   └── queries/            # 複雑なクエリ
│   ├── infra/                  # インフラ層
│   │   └── storage/            # ストレージ操作
│   ├── common/                 # 共通定義
│   │   ├── constant.py         # 定数
│   │   ├── errorcode.py        # エラーコード
│   │   └── message.py          # メッセージ定義
│   └── utils/                  # ユーティリティ
├── tests/                      # テストコード
├── alembic/                    # マイグレーション
├── infra/                      # 本番インフラ (生 CloudFormation / 本番 compose / Caddyfile)
└── docker-compose.yml          # ローカル開発環境構成
```

## レイヤー構造

本プロジェクトはクリーンアーキテクチャに基づいたレイヤー構造を採用している。

```
┌─────────────────────────────────┐
│       API Layer (Router)        │  ← リクエスト/レスポンス処理
├─────────────────────────────────┤
│        Service Layer            │  ← ビジネスロジック
├─────────────────────────────────┤
│       Repository Layer          │  ← データアクセス
├─────────────────────────────────┤
│     Infrastructure Layer        │  ← 外部サービス連携
├─────────────────────────────────┤
│         Model Layer             │  ← ORMモデル定義
└─────────────────────────────────┘
```

### API Layer

- ルーティングとリクエスト/レスポンスの処理を担当
- FastAPI の Depends による依存性注入
- Pydantic スキーマによる入力バリデーション
- ビジネスロジックを含まない

### Service Layer

- ビジネスロジックの実装
- 複数リポジトリの組み合わせ
- トランザクション管理（commit/rollback）
- 外部サービス（S3 等）との連携

### Repository Layer

- データベース操作のみに専念
- SQLAlchemy Select による型安全なクエリ
- 複雑なクエリは `queries/` に分離

### Infrastructure Layer

- 外部サービスとの連携
- S3 ストレージ操作

### Model Layer

- SQLAlchemy ORM モデル定義
- テーブル間のリレーションシップ

## データベース設計

### テーブル構成

```
users
├── user_id (PK)
├── username (UNIQUE)
├── password (bcrypt hash)
├── account_name
├── created_at
└── updated_at

posts
├── post_id (PK)
├── user_id (FK → users)
├── title
├── slug (UNIQUE)
├── content_md (TEXT)
├── content_html (TEXT)
├── thumbnail_url
├── status (ENUM: DRAFT/PUBLISHED)
├── published_at
├── created_at
└── updated_at

tags
├── tag_id (PK)
├── name (UNIQUE)
├── slug (UNIQUE)
└── created_at

post_tags (中間テーブル)
├── post_id (FK)
└── tag_id (FK)

images
├── image_id (PK)
├── post_id (FK, NULLABLE)
├── url
├── alt_text
└── created_at
```

## API 設計

### 管理者 API (/admin)

| メソッド | パス                     | 説明             |
| -------- | ------------------------ | ---------------- |
| POST     | /admin/auth/login        | ログイン         |
| POST     | /admin/auth/logout       | ログアウト       |
| GET      | /admin/posts             | 記事一覧取得     |
| POST     | /admin/posts             | 記事作成         |
| GET      | /admin/posts/{post_id}   | 記事詳細取得     |
| PUT      | /admin/posts/{post_id}   | 記事更新         |
| DELETE   | /admin/posts/{post_id}   | 記事削除         |
| PATCH    | /admin/posts/{post_id}   | ステータス変更   |
| GET      | /admin/posts/summary     | 記事統計取得     |
| POST     | /admin/images/upload     | 画像アップロード |
| DELETE   | /admin/images/{image_id} | 画像削除         |

#### 記事の slug

- `POST` / `PUT /admin/posts` のリクエストで `slug` を任意指定できる（最大 50 文字、`^[a-z0-9]+(?:-[a-z0-9]+)*$`）
- POST: 未入力（省略・空文字）ならタイトルから pykakasi で自動生成（重複時は `-N` 付与、タイトルなしは `draft-xxxxxxxx`）
- PUT: 省略 → 現在の値を維持（公開時のみ `draft-` スラグをタイトルから振り直す）／空文字・null → タイトルから再生成／指定あり → その値に更新
- 指定した slug が他記事と重複した場合は 400 `SLUG_ALREADY_EXISTS`（自動インクリメントしない）
- 公開済み記事の slug 変更も可能（公開 URL が変わる）
- `draft-xxxxxxxx`（8 桁 16 進）形式は自動生成の下書きスラグとして扱われ、slug 省略で公開するとタイトルから振り直される

#### 記事の検索（keyword）

- `GET /admin/posts` と `GET /posts` の `keyword` で記事を絞り込む（一覧と total_count の両方に効く）
- 対象の列はタイトル（`title`）と本文（`content_md`）。`ILIKE` の部分一致で、大文字・小文字を区別しない
- 空白（半角・全角）で区切った語をすべて含む記事を返す（AND）。各語はタイトル・本文のどちらに含まれてもよい
- `%` `_` `\` はエスケープし、ワイルドカードではなく文字として扱う
- 空白だけの keyword では絞り込まない
- インデックスは使わず直接走査する（個人サイトの規模では十分速いため）。並び順は検索の有無で変わらない

### 公開 API

| メソッド | パス           | 説明             |
| -------- | -------------- | ---------------- |
| GET      | /posts         | 公開記事一覧取得 |
| GET      | /posts/{slug}  | 公開記事詳細取得 |

## 認証・セキュリティ

### JWT 認証

- トークン有効期限: 3 時間
- アルゴリズム: HS256
- ペイロード: user_id, username, exp

### 認証ヘッダー

```
Authorization: Bearer <JWT_TOKEN>
```

### パスワード管理

- ハッシュ化: bcrypt

## 環境構成

### ローカル環境

- Docker Compose で構築
- PostgreSQL 16
- LocalStack（S3 互換ストレージ）

### 本番環境

```
[Browser]
    ↓ https://api.tofubase.com
[Cloudflare (proxy / TLS)]
    ↓ (Cloudflare IP からのみ 443 許可)
[Lightsail VPS (Ubuntu 24.04 / x86_64 / 東京)]
    ├── Caddy (443 終端 / Origin Cert, Full strict)
    │       ↓ reverse_proxy
    └── uvicorn (FastAPI)  ── docker compose
        ↓
[Neon Postgres] / [AWS S3 + CloudFront (画像)]

※ 管理 SSH は Cloudflare Tunnel 経由 (cloudflared 常駐、22 は非公開)
```

- 計算基盤: AWS Lightsail 上の docker compose (uvicorn + Caddy)。**prod のみ**
- dev: ローカル docker + Cloudflare Tunnel (専用サーバー無し)
- DB: Neon Postgres (main branch = prod / dev branch = dev)
- 画像: AWS S3 + CloudFront (据え置き、AWS Console 管理)
- secrets: box の `.env.production` 直置き (root 600)。CI マイグレ用に `DATABASE_URL` を GitHub Environment secret にも複製
- リージョン: Lightsail = 東京 (`ap-northeast-1`) / Neon = `us-east-1`

### IaC

- 生 CloudFormation — `infra/cloudformation/cfn-tofu-lightsail.yaml` (Lightsail Instance + StaticIp)
- `aws cloudformation deploy` で作成 (変更頻度が低いため手動)
- box の初回セットアップ・Cloudflare 設定手順は `infra/README.md`

### 環境変数

| 変数名                                          | 説明                                                                   |
| ----------------------------------------------- | ---------------------------------------------------------------------- |
| APP_ENV                                         | 環境（local/production）。local 以外は DATABASE_URL 等を必須とする      |
| DATABASE_URL                                    | Postgres 接続文字列（local 以外で必須。Neon の pooler URL）             |
| DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME | local 専用（Docker Postgres 接続）                                     |
| AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY        | S3 画像アップロード用 IAM ユーザーのキー（local はダミー）              |
| AWS_DEFAULT_REGION                              | AWS リージョン（`ap-northeast-1`）                                      |
| S3_BUCKET_NAME, S3_REGION, S3_ENDPOINT_URL      | S3 設定（S3_ENDPOINT_URL は LocalStack 用、本番は未設定）              |
| CLOUDFRONT_DOMAIN                               | 画像配信用 CloudFront ドメイン                                          |
| SECRET_KEY                                      | JWT 署名キー                                                           |
| ALGORITHM                                       | JWT 署名アルゴリズム（HS256）                                           |
| CORS_ALLOW_ORIGINS                              | CORS 許可オリジン（JSON 配列）                                          |

## 依存性注入パターン

FastAPI の Depends を使用した依存性注入を採用している。

```python
def get_post_service(db: Session = Depends(get_db)) -> PostService:
    return PostService(db)

@router.get("/")
async def get_posts(
    service: PostService = Depends(get_post_service),
    current_user: User = Depends(get_current_user),
):
    ...
```

## トランザクション管理

Service 層で `transaction` コンテキストマネージャ（`app/services/transaction.py`）を使ってトランザクションを管理する。

```python
with transaction(self.db):
    # 複数のDB操作（正常終了で commit、例外時は rollback して再送出）
    ...
```
