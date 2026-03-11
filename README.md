# Excel → Notion 片方向反映スクリプト

Excel台帳を原本として維持し、必要項目だけをNotion台帳DBへ片方向反映するためのPythonスクリプトです。

## 特徴

- Excel（`.xlsx`）を読み込み、行ごとにNotionレコードへ変換
- `dry-run` 対応（Notion API送信せず、変換結果と差分のみ確認）
- Notion側の既存ページに対する「新規作成 / 更新」判定
- 列マッピング・対象シート・キーワード列設定をYAMLで切替
- JSON Lines形式の実行ログ出力
- 失敗行の追跡がしやすいエラーハンドリング
- 依存が未導入でも `--help` 表示は可能（`dotenv` は任意）

## ディレクトリ構成

```text
project_root/
  README.md
  requirements.txt
  .env.example
  config/
    mapping.example.yaml
  src/
    main.py
    excel_loader.py
    notion_client.py
    record_mapper.py
    diff_logic.py
    logger_util.py
    validators.py
  logs/
  samples/
```

## セットアップ

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`.env` に以下を設定してください。

- `NOTION_TOKEN`
- `NOTION_DATABASE_ID`

## 設定ファイル

サンプル: `config/mapping.example.yaml`

主な項目:

- `sheet_name`: 読み込むExcelシート名
- `header_row`: ヘッダー行（1始まり）
- `required_columns`: 必須列
- `columns`: Excel列名 → 取り込みキー名
- `unique_key`: Upsert判定に使うキー名（`columns` と `notion_properties` の両方に存在する必要あり）
- `notion_properties`: Notionプロパティへの割り当て
- `keywords`: 可変キーワード列の扱い
  - `mode: explicit`: 指定列のみ利用
  - `mode: prefix`: ヘッダー接頭辞一致で収集（例: `KW_`）

### unique_key の対応プロパティ型

以下のNotionプロパティ型を unique_key 検索に利用できます:

- `rich_text`
- `title`
- `email`
- `url`
- `phone_number`
- `number`
- `checkbox`
- `select`
- `date`

## 実行方法

### 1) dry-run（推奨）

```bash
python -m src.main \
  --excel-path samples/ledger.xlsx \
  --config-path config/mapping.example.yaml \
  --dry-run
```

### 2) 本実行

```bash
python -m src.main \
  --excel-path samples/ledger.xlsx \
  --config-path config/mapping.example.yaml
```

### オプション

- `--sheet-name`: 設定ファイルのシート名をCLIで上書き
- `--limit`: 先頭N行のみ処理（検証用）
- `--log-level`: `DEBUG` / `INFO` / `WARNING` / `ERROR`

## 反映ロジック

1. Excel読み込み
2. 列検証
3. 行を内部レコードへ変換
4. `unique_key` でNotion既存ページ検索
5. Notion既存値と比較して差分判定
6. 差分あり: 更新 / 既存なし: 新規作成 / 差分なし: スキップ

## 注意点

- 本実装は片方向（Excel → Notion）のみ対応
- Excelファイル自体は更新しません
- Notion DBのプロパティ名と設定ファイルの整合性を事前確認してください
- 大量データ投入時はNotion APIレート制限に留意してください

## ログ

ログは `logs/` 配下に `sync_YYYYMMDD.log` で保存されます。
1行1イベントのJSON Linesで、以下情報を含みます。

- timestamp
- level
- message
- record_key（該当時）
- action（create/update/skip/error など）
