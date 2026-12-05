# バックエンドの作業ルール

- Python の依存関係は uv で管理する。Python Worker の起動手順と環境変数はルートの README.md を参照する。
- API 変更時は Swagger UI で対象の操作とレスポンスを確認する。
- D1 の接続を変更した際はローカル Worker の `/health/db` で確認する。
