# 学习路线

> 适用版本：Python 3.13 | 最后整理：2026-12

这份路线只保留当前仓库里已经整理的主题；每个链接都对应一篇笔记或示例目录，不再罗列尚未落地的章节。

## 1. 运行时与性能

先理解 Python 程序如何并发、内存如何管理，再看框架性能问题：

- [并发模型总览](runtime/concurrency/concurrency-models.md)
- [asyncio 与协程](runtime/concurrency/asyncio-and-coroutines.md)
- [理解 asyncio 事件循环](runtime/concurrency/asyncio-internals.md)
- [multiprocessing](runtime/concurrency/multiprocessing.md)
- [GIL](runtime/concurrency/gil.md)
- [PyPy](runtime/concurrency/pypy.md)
- [垃圾回收 GC](runtime/memory/gc.md)
- [大数据量处理](runtime/memory/big-data-processing.md)

## 2. 语言机制

- [== 和 is 的区别](language/equality-vs-identity.md)
- [可变与不可变对象](language/mutable-and-immutable.md)
- [深拷贝和浅拷贝](language/shallow-and-deep-copy.md)
- [闭包的变量捕获](language/closure-variable-capture.md)
- [强引用和弱引用](language/strong-and-weak-references.md)
- [MRO](language/mro.md)
- [Python 中的锁机制](language/python-locking.md)
- [global / nonlocal](language/global.md)、[nonlocal](language/nonlocal.md)
- 类机制：[__new__](language/class/01-__new__.md)、[classmethod 与 staticmethod](language/class/02-classmethod-and-staticmethod.md)、[__prepare__](language/class/03-__prepare__.md)
- 类型：[Type Annotations](language/typing/type-annotations.md)、[Type Check](language/typing/type-check.md)、[TypedDict](language/typing/typed-dict.md)

## 3. 元编程与设计模式

- [type](metaprogramming/01-type.md)、[metaclass](metaprogramming/02-metaclass.md)、[reflection](metaprogramming/03-reflection.md)、[descriptor](metaprogramming/04-descriptor.md)
- [设计模式总览](patterns/01-design-patterns.md)、[单例](patterns/02-singleton.md)、[工厂](patterns/03-factory.md)、[建造者](patterns/04-builder.md)、[装饰器](patterns/05-decorator.md)、[策略](patterns/06-strategy.md)、[上下文](patterns/07-context.md)

## 4. 工程架构与数据库

- [模块化设计](architecture/01-modular-design.md)、[依赖注入](architecture/02-dependency-injection.md)、[DDD](architecture/03-ddd.md)
- [SQLAlchemy](database/sqlalchemy.md)、[缓存](database/caching.md)、[事务](database/transactions.md)

## 5. FastAPI 实战

- 基础：[ProcessPoolExecutor](fastapi/01-process-pool-executor.md)、[缓存实例](fastapi/02-cache-instance.md)、[RESTful 实例](fastapi/03-restful-instance.md)、[类型注解](fastapi/04-type-hints.md)
- 模型与查询：[Pydantic 模型](fastapi/05-pydantic-models.md)、[SQLAlchemy 关系](fastapi/06-sqlalchemy-relations.md)
- 工程能力：[API 文档](fastapi/07-api-docs.md)、[依赖注入](fastapi/08-dependency-injection.md)、[安全](fastapi/09-security.md)、[后台任务](fastapi/10-background-tasks.md)、[中间件](fastapi/11-middleware.md)、[部署](fastapi/12-deploy.md)
- [综合示例](fastapi/example.md)、[参考资料](fastapi/references.md)

## 6. 工具与编码习惯

- [Pythonic](coding/pythonic.md)、[命名规范](coding/google-python-naming-conventions.md)、[调试工具](coding/python-debugging-tools.md)、[编码问题](coding/encoding-issues.md)
- [python-dotenv](tools/python-dotenv.md)、[hash](tools/hash.md)、[Faker 生成测试数据](tools/faker-test-data.md)
