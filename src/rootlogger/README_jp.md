# rootlogger（日本語版）

`rootlogger` は Python logging の軽量ラッパーです。

- 階層ツリー形式で実行フローを可視化
- キーと値を自動整列して見やすく表示
- 進捗表示ヘルパー
- シンプルな例外ロギングデコレータ

## インストール

```bash
pip install rootlogger
```

ローカル開発時:

```bash
pip install -e .[dev]
```

## Quick Start（推奨スタイル）

```python
import rootlogger as rl

with rl.root(log_level=rl.LogLevel.INFO):

    @rl.scope
    def process(src: str, dest: str, dry_run: bool = False) -> None:
        rl.table({"src": src, "dest": dest, "dry_run": dry_run})
        rl.to("status", "queued", "running")

        for item in rl.progress(range(10), prefix="processed", suffix=" items"):
            pass  # 処理

    process("input.csv", "output.csv")
```

```
┌ main.py:6 - process()
├────────────────────────────
├ src                 : input.csv
├ dest                : output.csv
├ dry_run             : False
├ status              : queued
├                     -> running
├ processed           : 10 / 10 items
└────────── 00:00:00.012
```

---

## 初期化フロー（重要）

```python
import rootlogger as rl

def main() -> None:
    with rl.root(log_level=rl.LogLevel.INFO, save_log=False) as log_path:
        rl.info(f"log_path={log_path!r}")

        with rl.scope():
            rl.info("処理開始")

if __name__ == "__main__":
    main()
```

ルール:

- 先に `root()` / `begin_root()` を呼ぶ
- 次に `scope()` / `begin_scope()` を呼ぶ
- root 初期化前に `scope()` / `begin_scope()` を呼ぶと `RuntimeError`
- コンテキストマネージャ（`root`, `scope`）を使うと終了処理は自動

---

## ライフサイクル

### コンテキストマネージャ（推奨）

```python
# プログラム全体
with rl.root(log_level=rl.LogLevel.DEBUG, color=None) as log_path:
    # ...  end_root() は自動呼び出し
    pass

# スコープ（名前は自動推論）
with rl.scope():             # 呼び出し元の関数名を自動取得
    rl.info("処理中")

# 名前を明示したい場合は begin_scope(name=...) を使用
rl.begin_scope(name="my_task()")
rl.info("処理中")
rl.end_scope()

# begin_scope()/scope() の前に begin_root()/root() が必要
```

スコープヘッダーの表示は root の `log_level` に依存します:
- `DEBUG`: `relative/path.py:line - scope_name`
- `INFO` 以上: `scope_name`

### scope デコレータ

```python
@rl.scope                         # 括弧なし（引数をログ表示）
def process():
    rl.info("called")

@rl.scope
def classify_args(a: int, b: int):
    rl.val("sum", a + b)

@rl.scope(show_args=False)         # デコレータ専用: 引数表示を無効化
def copy(src: str, dest: str):
    rl.to("path", src, dest)

@rl.scope(show_args_level=rl.LogLevel.DEBUG)  # デコレータ専用: 関数単位でレベル上書き
def copy_verbose(src: str, dest: str):
    rl.to("path", src, dest)

@rl.scope(name="test")           # デコレータ専用: スコープヘッダー名を明示指定
def custom_named_scope(src: str, dest: str):
    rl.to("path", src, dest)

@rl.scope(with_line=True)         # ボックス枠付きヘッダー
def report_section():
    rl.info("section start")

# 引数行のデフォルトレベルは LogLevel.INFO
# 引数行のログレベル分類は configure() でグローバル変更可能
rl.configure(show_args_level=rl.LogLevel.INFO)

# 注意: show_args/show_args_level はデコレータ利用時のみ指定可能
# with rl.scope(show_args=.../show_args_level=...) はサポートしない
```

### 手動管理（従来の書き方）

```python
rl.begin_root(log_level=rl.LogLevel.INFO)
rl.begin_scope()
rl.info("hello")
rl.end_scope()
rl.end_root()
```

`begin_root` のオプション:

| パラメータ | デフォルト | 説明 |
|---|---|---|
| `name` | `""` | ルートスコープ名（空なら自動既定値） |
| `save_log` | `True` | `False` にするとログファイルを作成しない |
| `dirpath_log` | `""` | ログファイル出力先ディレクトリ |
| `with_line` | `False` | ルートヘッダーをボックス表示 |
| `log_level` | `LogLevel.INFO` | フィルタするログレベル |
| `enable_sound` | `True` | 開始/成功/エラー音を有効化 |
| `color` | `None` | `None`=TTY時自動, `True`=常に, `False`=無効 |

`root(...)` も同じオプションを受け取り、`begin_root()/end_root()` を自動管理します。

`scope` オプション（デコレータ形式）:

| パラメータ | デフォルト | 説明 |
|---|---|---|
| `with_line` | `False` | ボックス枠付きヘッダー |
| `name` | `None` | デコレータ専用のスコープヘッダー名 |
| `show_args` | `None` | デコレータでは `None` は `True` 相当 |
| `show_args_level` | `None` | 関数単位上書き。未指定時は `configure(show_args_level=...)` の設定値 |

---

## ログ出力

```python
rl.debug("debug message")           # ログ本文が暗いグレー（罫線はデフォルト色）
rl.info("info message")             # デフォルト色
rl.warning("warning message")       # ログ本文が黄色
rl.error("error message")           # ログ本文が赤
rl.error("with traceback", exc_info=True)
rl.critical("critical message")     # ログ本文がマゼンタ
rl.critical("critical traceback", exc_info=True)
rl.exception("with traceback")      # 現在の例外 + トレースバック
```

## ログレベル制御

```python
rl.set_log_level(rl.LogLevel.WARNING)
rl.debug("非表示")
rl.warning("表示")

current = rl.get_log_level()
rl.val("current_level", current.name)
```

---

## 値の表示

```python
rl.val("user", "alice")                          # user : alice
rl.val("job_id", 42)                             # job_id : 42
rl.val(my_var)                                   # 変数名を自動推論
rl.to("path", "src/a.txt", "dst/a.txt")          # 2行で遷移表示

# 出力イメージ:
# path                : src/a.txt
#                     -> dst/a.txt

# val/table の区切り記号をグローバル変更
rl.configure(val_symbol="=")
rl.val("latency", 12.3)                         # latency = 12.3

# to() の遷移区切り記号をグローバル変更
rl.configure(to_symbol="=>")
rl.to("status", "queued", "done")

rl.configure()                                   # デフォルトへ戻す

# dict 一括表示
rl.table({"user": "alice", "job_id": 42, "mode": "batch"})
```

スコープ内の `val()` はキー幅が自動でそろいます。

---

## 進捗表示

### イテレータラッパー（推奨）

```python
for item in rl.progress(items, prefix="processed", suffix=" files"):
    process(item)

# len() が取れない場合は total= を明示
for item in rl.progress(generator, prefix="read", total=1000):
    process(item)
```

### 手動

```python
rl.progress_start("processed", suffix=" items")
for i in range(n):
    rl.progress_update(i + 1, n)
rl.progress_end(n, n)
```

---

## 視覚補助

```python
rl.nl()              # インデント付き改行
rl.line()            # 区切り線（line_length 文字、既定 50）
rl.info("section")   # 任意の見出し行
```

**elapsed time カラーリング**（`color` 有効時）:
- ≥ 5秒 → 🟡 黄色
- ≥ 30秒 → 🔴 赤

---

## デコレータ

```python
@rl.catch_exception(reraise=False)  # 例外をログに記録して None を返す
def risky():
    ...

@rl.catch_exception(reraise=True)   # ログ後に例外を再送出（デフォルト）
async def async_risky():
    ...

@rl.catch_exception(level=rl.LogLevel.CRITICAL)
def critical_risky():
    ...
```

---

## イントロスペクション

```python
rl.defines()    # モジュール内の定数（大文字変数）を一覧表示
rl.variables()  # モジュール内の変数を一覧表示
rl.functions()  # ファイル内の関数・メソッド一覧を表示
```

---

## カスタマイズ

```python
rl.configure(
    tree_start="▶",
    tree_line_char="─",
    thread_inherit=True,
    show_args_level=rl.LogLevel.INFO,
    align_width=24,
    line_length=80,
    val_symbol="=",
    to_symbol="=>",
    # tree_inside, tree_vertical, tree_end も指定可
)

# 全設定をデフォルトへ戻す
rl.configure()
```

---

## スレッディング

既定では `rl.root()` 実行中に `threading.Thread` へのコンテキスト継承が有効になり、子スレッドは親のログ状態を自動継承します。

`configure(thread_inherit=False)` で自動継承を無効化した場合は、`copy_logging_context()` で明示継承します。

継承なしで子スレッド内から `rl.to()` / `rl.val()` を呼んでもエラーにはならず、整列幅は既定値へフォールバックします。

明示継承の例:

```python
import threading
import rootlogger as rl

def _worker() -> None:
    rl.to("ゴミ箱へ移動", str(src), str(dst))

with rl.root(save_log=False):
    rl.configure(thread_inherit=False)
    ctx = rl.copy_logging_context()
    t = threading.Thread(target=ctx.run, args=(_worker,))
    t.start()
    t.join()
    rl.configure()  # リセット
```

> **Note**: `asyncio` のタスクは `ContextVar` を自動継承するため、追加の手順は不要です。

---

## API 一覧

| カテゴリ | 関数 |
|---|---|
| ライフサイクル | `root`, `begin_root`, `end_root` |
| スコープ | `scope`, `begin_scope`, `end_scope` |
| ログレベル | `debug`, `info`, `warning`, `error`, `critical`, `exception` |
| 値表示 | `val`, `to`, `table` |
| 視覚補助 | `line`, `nl` |
| 進捗 | `progress`, `progress_start`, `progress_update`, `progress_end` |
| ログレベル制御 | `get_log_level`, `set_log_level` |
| イントロスペクション | `defines`, `variables`, `functions` |
| デコレータ | `scope`, `catch_exception` |
| コンテキスト/スレッド | `configure`, `copy_logging_context` |
| ヘルプ | `help` |
| 定数 | `LogLevel`, `__version__` |

### 公開 API シグネチャ一覧

```python
# 定数
rl.LogLevel
rl.__version__

# ライフサイクル
rl.root(name="", save_log=True, dirpath_log="", with_line=False,
    log_level=rl.LogLevel.INFO, enable_sound=True, color=None)
rl.begin_root(name="", save_log=True, dirpath_log="", with_line=False,
          log_level=rl.LogLevel.INFO, enable_sound=True, color=None)
rl.end_root()

# スコープ
rl.scope(...)
rl.begin_scope(name="", with_line=False)
rl.end_scope()

# ログレベル
rl.debug(*values)
rl.info(*values)
rl.warning(*values)
rl.error(*values, exc_info=False)
rl.critical(*values, exc_info=False)
rl.exception(*values)
rl.set_log_level(level)
rl.get_log_level()

# 構造表示
rl.val(title_or_value, value=?, level=rl.LogLevel.INFO)
rl.to(title, value1, value2, level=rl.LogLevel.INFO)
rl.table(data, level=rl.LogLevel.INFO)
rl.nl()
rl.line(level=rl.LogLevel.INFO)

# 進捗
rl.progress(iterable, prefix="", suffix="", total=None)
rl.progress_start(prefix="", suffix="")
rl.progress_update(count1, count2=None, newline=False)
rl.progress_end(count1, count2=None)

# デコレータ / イントロスペクション / ヘルプ
rl.catch_exception(reraise=True, level=rl.LogLevel.ERROR)
rl.defines()
rl.variables()
rl.functions()
rl.help()

# カスタマイズ / スレッド
rl.configure(tree_start=None, tree_inside=None, tree_vertical=None,
         tree_line_char=None, tree_end=None, thread_inherit=None,
         show_args_level=None, align_width=None, line_length=None,
         val_symbol=None, to_symbol=None)
rl.copy_logging_context()
```

---

## 開発

```bash
python -m pytest -q
```
