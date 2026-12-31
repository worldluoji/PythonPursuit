# 工程字符串搜索工具

根据配置文件中的字符串列表，在指定目录中搜索所有文本文件，记录每个字符串出现的文件路径和行号，输出到 CSV 文件。

## 安装依赖

```bash
cd ../../python-toolkit
uv pip install -e .
```

## 使用方法

### 1. 创建配置文件

创建 `config.json` 文件：

```json
{
  "strings": ["要搜索的字符串", "另一个字符串"],
  "directories": ["../src", "./docs"],
  "ignore_dirs": ["test", ".venv"],
  "context_before": ["上下文锚点字符串"]
}
```

| 字段 | 说明 |
|------|------|
| `strings` | 要搜索的字符串/正则表达式列表 |
| `directories` | 要搜索的目录列表 |
| `ignore_dirs` | （可选）额外忽略的目录 |
| `context_before` | （可选）上下文前置锚点，字符串或列表；配置后仅在命中的锚点之后查找最近的 `strings` 匹配 |

### 上下文过滤（`context_before`）

配置 `context_before` 后，在同一文件中匹配到任意一项 `context_before` 时，会从该锚点所在行向下查找最近的一条 `strings` 匹配并输出（同一行优先计入）；锚点后没有 `strings` 匹配则忽略。`context_before` 同样受 `--regex` 模式影响。未配置或为空时保持原有行为。

### 2. 运行搜索

**普通字符串匹配（默认）：**

```bash
uv run strings_search.py -c config.json
```

**正则表达式匹配：**

```bash
uv run strings_search.py -c config.json -r
```

### 3. 查看结果

结果会保存到 `search_results.csv`，包含三列：

| 列名 | 说明 |
|------|------|
| `String` | 匹配到的字符串 |
| `File` | 文件路径 |
| `Line` | 行号 |

## 命令行参数

| 参数 | 说明 |
|------|------|
| `-c, --config` | 配置文件路径（默认：`config.json`） |
| `-o, --output` | 输出 CSV 文件路径（默认：`search_results.csv`） |
| `-r, --regex` | 启用正则表达式匹配模式 |
| `-w, --workers` | 并发搜索线程数（默认：CPU 数+4，最多 32） |

## 正则表达式示例

启用 `-r` 模式后，`strings` 列表中的内容会作为正则表达式解析：

```json
{
  "strings": [
    "error_\\d+",
    "warning.*deprecated",
    "class \\w+Error"
  ]
}
```

可匹配：
- `error_123`、`error_999` 等
- `warning: this feature is deprecated` 等
- `class MyError`、`class ValueError` 等

## 注意事项

- 默认忽略的目录：`.git`、`.svn`、`.hg`、`__pycache__`、`node_modules`、`dist`、`build`、`venv`、`env`
- 所有文本文件都会被搜索，二进制文件（如包含空字节或控制字符占比过高）会被自动跳过
- 文件搜索使用线程池并发执行，可通过 `--workers` 调整并发数，结果顺序保持不变
- 使用 `--regex` 时会提前验证正则表达式有效性，无效则报错退出