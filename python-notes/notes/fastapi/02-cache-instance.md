# 缓存设计实例

> 适用版本：Python 3.13 / FastAPI 0.115+ / Pydantic 2.x | 最后整理：2026-12

您有一个机器学习API服务中，如果模型文件非常大（例如几个GB），且偶尔需要更新版本，同时您对单个请求的推理延迟有较高要求（例如P99 < 100ms）。您会倾向于选择“本地内存-多副本”方案还是“Redis共享”方案？在您选择的方案下，如何具体设计模型的更新流程，以确保服务在更新期间不间断（Zero-Downtime Deployment）？ 🦌

基于“偶尔更新”和“延迟要求高”这两个关键约束，选择 “本地内存-多副本” 方案，这是一个非常合理且典型的决策。在延迟敏感的推理服务中，内存访问速度通常是首要考量。

基于我所掌握的系统架构与部署知识，以下是实现**零停机更新 (Zero-Downtime Deployment)** 的一种经典设计思路。其核心思想是：**将模型文件视为静态资产，通过版本化管理和进程的滚动重启来实现无缝切换。**

### 零停机更新流程设计

1.  **模型版本化与存储**
    *   将训练好的模型文件（如 `model_v1.0.0.bin`）存储在一个所有服务实例都能访问的持久化存储中，例如网络文件系统（NFS）、对象存储（如S3/MinIO）或一个发布目录。
    *   每个模型都有唯一的版本号。

2.  **服务实例的无状态与配置化**
    *   每个FastAPI服务实例（可能是一个Docker容器）是**无状态**的，但内部通过`ProcessPoolExecutor`的`initializer`加载了特定版本的模型到内存。
    *   模型版本号通过**环境变量**或**配置中心**（如Consul, etcd）动态下发。例如，设置环境变量 `MODEL_VERSION=v1.0.0`。

3.  **更新触发与“热加载”**
    *   当有新模型（`model_v1.0.1.bin`）需要部署时，首先将其上传到模型存储区。
    *   然后，通过更新配置中心或下发新指令，将服务实例的环境变量 `MODEL_VERSION` 改为 `v1.0.1`。
    *   **关键点**：服务进程需要监听配置变更。一旦检测到版本变化，**不是立即在新请求上使用新模型**，而是按以下步骤操作：
        a. **启动新工作进程**：创建一个新的、加载了`v1.0.1`模型的`ProcessPoolExecutor`。
        b. **流量切换**：在API网关或负载均衡器层，将新的请求**逐步**导向已切换为新进程池的实例（如果有多实例）。对于单实例，可以在应用内部实现一个简单的路由，让新请求使用新进程池，待处理的旧请求继续由旧进程池完成。
        c. **排水并关闭旧进程池**：等待旧进程池中的所有任务执行完毕后，优雅地关闭它，释放内存。

4.  **多实例滚动更新（蓝/绿部署）**
    *   在生产环境中，通常会有多个服务实例。更新可以按实例逐个进行（滚动更新）。
    *   **流程示例**：
        1.  从负载均衡器中摘除实例A。
        2.  对实例A发送信号（如SIGHUP）或调用其管理端点，触发上述“热加载”流程，使其加载新模型v1.0.1。
        3.  等待实例A就绪后，将其重新挂载到负载均衡器。
        4.  重复步骤1-3，更新实例B、实例C...直至所有实例更新完毕。
    *   在此过程中，服务始终有可用的实例在处理请求，实现了零停机。

### 在FastAPI中的简化实现示例
以下是一个高度简化的代码概念，展示如何通过生命周期和动态创建进程池来支持版本切换：

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor
from contextlib import asynccontextmanager
from fastapi import FastAPI
import os

# 全局变量，管理当前生效的进程池
current_pool = None
current_model_version = None

def init_worker_for_model(model_version: str):
    """工作进程初始化函数，根据版本号加载对应模型"""
    global worker_local_model
    # 根据 model_version 从共享存储加载对应模型文件
    model_path = f"/shared_models/model_{model_version}.bin"
    # worker_local_model = load_model(model_path)
    worker_local_model = {"version": model_version}
    print(f"进程 {os.getpid()} 加载模型 {model_version} 完毕")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 初始启动，从环境变量获取版本
    initial_version = os.getenv("MODEL_VERSION", "v1.0.0")
    global current_pool, current_model_version
    current_pool = ProcessPoolExecutor(
        max_workers=4,
        initializer=init_worker_for_model,
        initargs=(initial_version,)
    )
    current_model_version = initial_version
    yield
    # 关闭时清理
    current_pool.shutdown(wait=True)

app = FastAPI(lifespan=lifespan)

def inference_task(data):
    """模拟推理任务，使用工作进程中加载的模型"""
    # 实际使用 worker_local_model 进行预测
    # result = worker_local_model.predict(data)
    return f"Processed with model {worker_local_model['version']}"

@app.post("/predict")
async def predict(data: dict):
    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(current_pool, inference_task, data)
    return {"result": result, "serving_model_version": current_model_version}

# --- 管理端点，用于触发模型热更新 ---
@app.post("/admin/switch-model")
async def switch_model(new_version: str):
    """管理员端点：创建新进程池，切换新版本模型"""
    global current_pool, current_model_version
    # 1. 创建加载了新模型的新进程池
    new_pool = ProcessPoolExecutor(
        max_workers=4,
        initializer=init_worker_for_model,
        initargs=(new_version,)
    )
    # 2. 保存旧池引用，用于排水
    old_pool = current_pool
    # 3. 原子切换当前池和版本
    current_pool = new_pool
    current_model_version = new_version
    # 4. 异步关闭旧池（等待现有任务完成）
    async def shutdown_old():
        old_pool.shutdown(wait=True)
        print(f"旧模型池（版本{old_pool._initargs[0]}）已关闭")
    asyncio.create_task(shutdown_old())
    return {"message": f"正在切换至模型 {new_version}", "old_version": old_pool._initargs[0]}
```

### 总结与提醒
*   **优势**：此方案最大程度保障了单个请求的低延迟，且通过版本化管理和进程池切换，理论上可以实现平滑更新。
*   **挑战**：
    1.  **内存开销**：新旧模型版本可能在内存中**同时存在**（在切换期间），对内存资源要求较高。
    2.  **状态一致性**：确保所有工作进程正确加载了指定版本的模型文件，需要良好的部署和监控。
    3.  **复杂度**：完整的生产级实现需要与部署系统（Kubernetes）、配置中心、监控告警紧密集成。


---

## @asynccontextmanager
有些资源需要在**应用启动时**就初始化好，并在**应用关闭时**优雅地清理。例如：

*   **数据库连接池**：在第一个请求到达前就创建好，所有请求共享。
*   **外部API客户端**：预先配置和认证。
*   **大型模型或配置**：加载到内存，避免每次请求都重复加载。

如果这些操作放在第一个请求中处理，会导致该请求响应极慢；如果放在每个请求中处理，则会造成巨大的资源浪费和性能问题。**FastAPI（通过Starlette）提供的“事件处理器”** 正是用于此场景。

**文档内容**在**主修课程 1.7**中明确列出了“使用应用启动和关闭事件管理资源生命周期”。但**文档未给出具体的代码实现示例**。以下将基于我所掌握的FastAPI/Starlette框架知识进行阐述。

在FastAPI中，这通过 `lifespan` 参数来实现，它接受一个**异步上下文管理器**。其核心模式如下：

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from .database import engine, database  # 假设的数据库模块

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    生命周期事件处理器。
    yield 之前是启动事件代码，之后是关闭事件代码。
    """
    # 启动事件：应用启动前执行
    print("应用启动中：正在连接数据库...")
    await database.connect()  # 初始化数据库连接池
    app.state.db_connection = database  # 可将实例存于 app.state 供依赖项使用
    print("数据库连接池就绪。")

    yield  # 此处应用正常运行，处理请求

    # 关闭事件：应用关闭后执行
    print("应用关闭中：正在断开数据库连接...")
    await database.disconnect()
    print("数据库连接池已关闭。")

# 将 lifespan 传递给 FastAPI 应用
app = FastAPI(lifespan=lifespan)

@app.get("/")
async def read_root():
    return {"message": "Hello World"}
```

### 关键机制与最佳实践

1.  **`@asynccontextmanager`**： 这是Python标准库`contextlib`提供的装饰器，用于将一个生成器函数转变为异步上下文管理器。`yield`语句是分割**启动逻辑**与**关闭逻辑**的边界。
2.  **`app.state`**： 这是一个专门用于存储**应用级全局状态**的属性（类型为简单的Python对象）。它是存放数据库连接池、配置客户端等共享资源的理想位置。之后，在路径操作函数或依赖项中，您可以通过 `request.app.state` 来访问这些资源。
3.  **资源注入示例**： 结合依赖注入，您可以优雅地在端点中使用这些预初始化的资源。
    ```python
    from fastapi import Depends, Request

    async def get_database(request: Request):
        """依赖项，返回在启动事件中初始化的数据库连接。"""
        return request.app.state.db_connection

    @app.get("/items")
    async def read_items(db = Depends(get_database)):
        items = await db.fetch_all("SELECT * FROM items")
        return items
    ```

### 与后台任务的关联与区别
| 特性 | 事件处理器 | 后台任务 |
| :--- | :--- | :--- |
| **触发时机** | 应用启动/关闭时，各一次。 | 每个匹配的请求结束后。 |
| **主要用途** | 管理**全局、共享、昂贵**的资源生命周期。 | 处理**与单个请求相关**的、可延迟的异步操作。 |
| **执行范围** | 应用级。 | 请求级。 |
| **典型场景** | 连接池初始化/关闭、加载AI模型、创建日志文件。 | 发送邮件、更新缓存、写入日志。 |

### 总结
**事件处理器**让您能够以声明、可靠的方式管理应用级别的资源，确保它们在需要时可用，并在结束时被正确清理。这与**后台任务**一起，构成了FastAPI处理“请求之外”工作的两大支柱：一个面向应用全局，一个面向单个请求。

---


可以通过async engine 创建数据库连接池，并使用 `lifespan` 参数管理其生命周期。
```py
# app/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from contextlib import asynccontextmanager
import os

# 从环境变量获取数据库URL，例如：postgresql+asyncpg://user:pass@localhost/db
DATABASE_URL = os.getenv("DATABASE_URL")

# 创建全局异步引擎（即连接池）
engine: AsyncEngine | None = None

async def get_engine() -> AsyncEngine:
    """获取全局引擎（连接池）的单例。"""
    global engine
    if engine is None:
        raise RuntimeError("数据库引擎未初始化")
    return engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    """管理数据库连接池的生命周期。"""
    global engine
    # 启动事件：创建连接池
    print("正在启动数据库连接池...")
    engine = create_async_engine(
        DATABASE_URL,
        echo=True,  # 开发时显示SQL日志
        pool_size=20,  # 连接池大小
        max_overflow=10
    )
    # 可以在这里运行可选的数据库初始化脚本，如建表
    # async with engine.begin() as conn:
    #     await conn.run_sync(Base.metadata.create_all)

    yield  # 应用运行中

    # 关闭事件：清理连接池
    print("正在关闭数据库连接池...")
    if engine:
        await engine.dispose()
```