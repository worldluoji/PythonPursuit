# Python Notes

个人 Python 进阶笔记与可运行示例库。

> 定位：记录容易理解错的运行时机制、工程架构经验和经过验证的示例。基础语法类内容不再长期维护，优先使用 AI 或官方文档查询。

## 目录结构

```text
notes/        # 主题笔记（按知识领域分类）
examples/     # 可运行示例，和 notes 主题对应
```

### Notes

- [学习路线](notes/curriculum.md)
- **运行时与性能**
  - [Python 并发的三驾马车](<notes/runtime/concurrency/1. Python并发的三驾马车.md>)
  - [asyncio and coroutine](<notes/runtime/concurrency/2. asyncio and coroutine.md>)
  - [multiprocessing](<notes/runtime/concurrency/3. multiprocessing.md>)
  - [GIL](<notes/runtime/concurrency/4. GIL.md>)
  - [理解 asyncio](<notes/runtime/concurrency/5. 理解asyncio.md>)
  - [PyPy](notes/runtime/concurrency/pypy.md)
  - [垃圾回收 GC](<notes/runtime/memory/1. GC.md>)
  - [大数据量处理](<notes/runtime/memory/2. Big Data Process.md>)
- **语言机制**
  - [== 和 is 的区别](notes/language/==和is的区别.md)
  - [理解闭包的变量捕获机制](notes/language/理解闭包的变量捕获机制.md)
  - [强引用和弱引用](notes/language/强引用和弱引用.md)
  - [深拷贝和浅拷贝](notes/language/深拷贝和浅拷贝.md)
  - [MRO](notes/language/MRO.md)
  - [Mutable and Immutable](<notes/language/Mutable and Immutable.md>)
  - [Python 中的锁机制](<notes/language/Python 中的锁机制.md>)
  - [global / nonlocal](notes/language/global.md)
  - [包导出 __all__](notes/language/__all__.md)
  - 类机制：[_new_](<notes/language/class/1. __new__.md>)、[classmethod 和 staticmethod](<notes/language/class/2. classmethod and staticmethod.md>)、[prepare](<notes/language/class/3. prepare.md>)
  - 类型注解：[Type Annotations](<notes/language/typing/Type Annotations.md>)、[Type Check](<notes/language/typing/Type Check.md>)、[TypedDict](notes/language/typing/TypedDict.md)
- **元编程与反射**
  - [type](<notes/metaprogramming/1.1 type.md>)
  - [metaclass](<notes/metaprogramming/1. metaclass.md>)
  - [reflection](<notes/metaprogramming/2. reflection.md>)
  - [descriptor](<notes/metaprogramming/3. descriptor.md>)
- **设计模式**
  - [设计模式总览](<notes/patterns/1. design patterns.md>)
  - [单例](<notes/patterns/2. singletone.md>)、[工厂](<notes/patterns/3. factory.md>)、[建造者](<notes/patterns/4. builder.md>)
  - [策略](<notes/patterns/6. strategy.md>)、[装饰器](<notes/patterns/5. decorator.md>)、[上下文](<notes/patterns/7. context.md>)
  - [__repr__ vs __str__](<notes/patterns/4.1 __repr__VS__str__.md>)
- **工程架构**
  - [模块化设计](<notes/architecture/1. Modular Design.md>)
  - [依赖注入 DI](<notes/architecture/2. DI.md>)
  - [DDD](<notes/architecture/3. DDD.md>)
  - [Web 框架对比](<notes/architecture/web-frameworks/DJango VS Flask VS FastAPI.md>)
  - [Flask 迁移 FastAPI](<notes/architecture/web-frameworks/Flask to FastApi.md>)
- **数据库与 ORM**
  - [SQLAlchemy](<notes/database/1. sqlalchemy.md>)
  - [缓存](<notes/database/2. cache.md>)
  - [事务](<notes/database/3. transtions.md>)
- **FastAPI**
  - 入门：[ProcessPoolExecutor](<notes/fastapi/1. ProcessPoolExecutor.md>)、[Cache Instance](<notes/fastapi/2. Cache-Instance.md>)、[RESTful](<notes/fastapi/3. Restful-instance.md>)、[Type Hint](<notes/fastapi/4. Type Hint.md>)
  - 核心：[Pydantic](<notes/fastapi/5. Pydantic-instance.md>)、[SQLAlchemy](<notes/fastapi/6. SQLAlchemy-instance.md>)、[API Doc](<notes/fastapi/7. API Doc.md>)、[依赖注入](<notes/fastapi/8. Dependency Injection.md>)
  - 进阶：[安全](<notes/fastapi/9. Security.md>)、[BackgroundTasks](<notes/fastapi/10. BackgroundTasks.md>)、[中间件](<notes/fastapi/11. Middleware.md>)、[部署](<notes/fastapi/12. Deploy.md>)、[示例](notes/fastapi/example.md)、[参考](notes/fastapi/references.md)
- **编码与工具**
  - [Pythonic](notes/coding/pythonic.md)、[命名规范](<notes/coding/Google python naming conventions.md>)、[调试三工具](<notes/coding/python debug 3 tools.md>)、[编码问题](<notes/coding/coding errors.md>)
  - [python-dotenv](notes/tools/python-dotenv.md)、[hash](notes/tools/hash.md)、[Faker 生成测试数据](notes/tools/facker生成大规模测试数据.md)

### Examples

- 并发：`examples/runtime/async/`、`examples/runtime/multiprocessing/`、`examples/runtime/threading/`、`examples/runtime/hybrid/`
- 内存：`examples/memory/big-data-process/`、`examples/memory/memory-profiler/`、`examples/memory/reference-count/`
- 元编程：`examples/metaprogramming/descriptor/`、`examples/metaprogramming/metaclass/`、`examples/metaprogramming/reflection/`
- 设计模式：`examples/patterns/`
- 架构：`examples/architecture/CQRS/`、`examples/architecture/DDD/`、`examples/architecture/di/`
- 语言：`examples/language/`
- 工具：`examples/tools/faker-demo/`

## 使用方式

```bash
# 按需进入具体示例运行
cd examples/runtime/async
uv run asyncio_demo.py
```

## 维护约定

- 基础语法类内容不再新增，优先删除低价值示例。
- 新增笔记放在 `notes/` 对应主题下，并同步更新本 README 索引。
- 可运行代码放在 `examples/`，笔记中尽量引用对应示例。
- 涉及第三方框架的笔记（FastAPI、SQLAlchemy 等）应标注验证时的版本。
