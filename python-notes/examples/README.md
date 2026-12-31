# Examples

本目录保存与 `notes/` 主题对应的可运行示例。示例以独立脚本为主，直接使用项目虚拟环境运行：

```bash
uv run python examples/runtime/async/asyncio_demo.py
```

## 主题映射

| 目录 | 对应笔记 | 说明 |
|------|----------|------|
| `runtime/async/` | `notes/runtime/concurrency/asyncio-*.md` | asyncio 协程与任务 |
| `runtime/multiprocessing/` | `notes/runtime/concurrency/multiprocessing.md` | 多进程与跨进程状态 |
| `runtime/threading/` | `notes/runtime/concurrency/concurrency-models.md` | 线程基础 |
| `runtime/hybrid/` | `notes/runtime/concurrency/concurrency-models.md` | 协程与线程混合 |
| `memory/big-data-process/` | `notes/runtime/memory/big-data-processing.md` | 大数据流式处理 |
| `memory/memory-profiler/` | `notes/runtime/memory/gc.md` | memory-profiler 示例（需要 `memory-profiler`） |
| `memory/reference-count/` | `notes/language/strong-and-weak-references.md` | 引用计数与循环引用 |
| `metaprogramming/` | `notes/metaprogramming/*.md` | 描述符、元类、反射 |
| `patterns/` | `notes/patterns/*.md` | 创建型、结构型、行为型模式 |
| `architecture/` | `notes/architecture/*.md` | CQRS、DDD、依赖注入 |
| `language/` | `notes/language/class/*.md` | `__slots__` 等语言特性 |
| `tools/faker-demo/` | `notes/tools/faker-test-data.md` | Faker 生成测试数据（独立 uv 项目） |

## 运行提示

- 以 `uv run` 运行单个脚本，避免系统 Python 缺少依赖。
- `examples/tools/faker-demo/` 有自己的 `pyproject.toml`，需要先进入目录再执行 `uv run python main.py`。
- `examples/memory/memory-profiler/` 依赖 `memory-profiler`，项目根目录的 `pyproject.toml` 已包含该依赖。
- 示例以演示原理为主，部分脚本包含 `assert` 或固定输出；修改笔记时请同步验证对应示例。
