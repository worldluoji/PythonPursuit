# 大型项目模块化设计

> 适用版本：Python 3.13 | 最后整理：2026-12

模块应该像洋葱一样分层，依赖方向始终保持一致！
```
大型项目模块化结构示例：
my_project/
├── src/
│   ├── my_project/          # 主包
│   │   ├── __init__.py
│   │   ├── core/           # 核心模块
│   │   │   ├── __init__.py
│   │   │   ├── exceptions.py
│   │   │   ├── config.py
│   │   │   └── base.py
│   │   ├── api/            # API层
│   │   │   ├── __init__.py
│   │   │   ├── routes/
│   │   │   ├── middleware/
│   │   │   └── schemas/
│   │   ├── services/       # 业务逻辑层
│   │   │   ├── __init__.py
│   │   │   ├── user_service.py
│   │   │   ├── order_service.py
│   │   │   └── payment_service.py
│   │   ├── models/         # 数据模型层
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── order.py
│   │   │   └── base.py
│   │   ├── repositories/   # 数据访问层
│   │   │   ├── __init__.py
│   │   │   ├── user_repo.py
│   │   │   └── order_repo.py
│   │   └── utils/         # 工具模块
│   │       ├── __init__.py
│   │       ├── validators.py
│   │       ├── helpers.py
│   │       └── decorators.py
│   ├── tests/             # 测试目录
│   │   ├── __init__.py
│   │   ├── conftest.py
│   │   └── test_*.py
│   └── docs/              # 文档
├── pyproject.toml         # 项目配置
├── requirements.txt       # 依赖管理
└── Dockerfile            # 容器化配置


# 模块化设计的关键：清晰的导入结构
from my_project.core.config import Settings
from my_project.models.user import User
from my_project.services.user_service import UserService
from my_project.api.schemas.user import UserCreate, UserResponse

class ModularDesignDemo:
    """模块化设计演示"""
    
    def demonstrate_import_structure(self):
        """展示清晰的导入结构"""
        # 避免循环导入的关键：依赖方向一致性
        # core → models → services → api
        pass
```