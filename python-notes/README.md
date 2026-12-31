# Python Notes

个人 Python 进阶笔记与可运行示例库。

> 定位：记录容易理解错的运行时机制、工程架构经验和经过验证的示例。基础语法类内容不再长期维护，优先使用 AI 或官方文档查询。  
> 当前基准环境：Python 3.13；FastAPI / Pydantic 2.x；SQLAlchemy 2.x。

## 目录结构

```text
notes/        # 主题笔记（按知识领域分类）
examples/     # 可运行示例，和 notes 主题对应
```

### Notes

- [学习路线](notes/curriculum.md)
- **运行时与性能**
  - [Python 并发模型总览](notes/runtime/concurrency/concurrency-models.md)
  - [asyncio 与协程](notes/runtime/concurrency/asyncio-and-coroutines.md)
  - [asyncio 事件循环内部机制](notes/runtime/concurrency/asyncio-internals.md)
  - [multiprocessing](notes/runtime/concurrency/multiprocessing.md)
  - [GIL](notes/runtime/concurrency/gil.md)
  - [PyPy](notes/runtime/concurrency/pypy.md)
  - [垃圾回收 GC](notes/runtime/memory/gc.md)
  - [大数据量处理](notes/runtime/memory/big-data-processing.md)
- **语言机制**
  - [== 和 is 的区别](notes/language/equality-vs-identity.md)
  - [理解闭包的变量捕获机制](notes/language/closure-variable-capture.md)
  - [强引用和弱引用](notes/language/strong-and-weak-references.md)
  - [深拷贝和浅拷贝](notes/language/shallow-and-deep-copy.md)
  - [MRO](notes/language/mro.md)
  - [Mutable and Immutable](notes/language/mutable-and-immutable.md)
  - [Python 中的锁机制](notes/language/python-locking.md)
  - [global](notes/language/global.md) / [nonlocal](notes/language/nonlocal.md)
  - [包导出 __all__](notes/language/__all__.md)
  - 类机制：[__new__](notes/language/class/01-__new__.md)、[classmethod 和 staticmethod](notes/language/class/02-classmethod-and-staticmethod.md)、[__prepare__](notes/language/class/03-__prepare__.md)
  - 类型注解：[Type Annotations](notes/language/typing/type-annotations.md)、[Type Check](notes/language/typing/type-check.md)、[TypedDict](notes/language/typing/typed-dict.md)
- **元编程与反射**
  - [type](notes/metaprogramming/01-type.md)
  - [metaclass](notes/metaprogramming/02-metaclass.md)
  - [reflection](notes/metaprogramming/03-reflection.md)
  - [descriptor](notes/metaprogramming/04-descriptor.md)
- **设计模式**
  - [设计模式总览](notes/patterns/01-design-patterns.md)
  - [单例](notes/patterns/02-singleton.md)、[工厂](notes/patterns/03-factory.md)、[建造者](notes/patterns/04-builder.md)
  - [策略](notes/patterns/06-strategy.md)、[装饰器](notes/patterns/05-decorator.md)、[上下文](notes/patterns/07-context.md)
  - [__repr__ vs __str__](notes/patterns/04-1-repr-vs-str.md)
- **工程架构**
  - [模块化设计](notes/architecture/01-modular-design.md)
  - [依赖注入 DI](notes/architecture/02-dependency-injection.md)
  - [DDD](notes/architecture/03-ddd.md)
  - [Web 框架对比](notes/architecture/web-frameworks/django-vs-flask-vs-fastapi.md)
  - [Flask 迁移 FastAPI](notes/architecture/web-frameworks/flask-to-fastapi.md)
- **数据库与 ORM**
  - [SQLAlchemy](notes/database/sqlalchemy.md)
  - [缓存](notes/database/caching.md)
  - [事务](notes/database/transactions.md)
- **FastAPI**
  - 入门：[ProcessPoolExecutor](notes/fastapi/01-process-pool-executor.md)、[缓存实例](notes/fastapi/02-cache-instance.md)、[RESTful 实例](notes/fastapi/03-restful-instance.md)、[类型注解](notes/fastapi/04-type-hints.md)
  - 核心：[Pydantic 模型](notes/fastapi/05-pydantic-models.md)、[SQLAlchemy 关系](notes/fastapi/06-sqlalchemy-relations.md)、[API 文档](notes/fastapi/07-api-docs.md)、[依赖注入](notes/fastapi/08-dependency-injection.md)
  - 进阶：[安全](notes/fastapi/09-security.md)、[BackgroundTasks](notes/fastapi/10-background-tasks.md)、[中间件](notes/fastapi/11-middleware.md)、[部署](notes/fastapi/12-deploy.md)、[示例](notes/fastapi/example.md)、[参考](notes/fastapi/references.md)
- **编码与工具**
  - [Pythonic](notes/coding/pythonic.md)、[命名规范](notes/coding/google-python-naming-conventions.md)、[调试工具](notes/coding/python-debugging-tools.md)、[编码问题](notes/coding/encoding-issues.md)
  - [python-dotenv](notes/tools/python-dotenv.md)、[hash](notes/tools/hash.md)、[Faker 生成测试数据](notes/tools/faker-test-data.md)

### Examples

示例的运行方式和主题映射见 [examples/README.md](examples/README.md)。

## 使用方式

```bash
# 按需进入具体示例运行
cd examples/runtime/async
uv run asyncio_demo.py
```

## 维护约定

- 基础语法类内容不再新增，优先删除低价值示例。
- 笔记放在 `notes/` 对应主题下，文件名统一使用小写英文 + 连字符/下划线。
- 笔记顶部保留“适用版本 / 最后整理”元信息；涉及第三方框架时标明验证时的版本。
- 可运行代码放在 `examples/`，笔记中尽量引用对应示例。
- 更新索引：新增或移动笔记后同步更新本 README 和 `notes/curriculum.md`。
- 提交前检查 Markdown 代码块、相对链接和示例语法。
