# 数据库性能优化与缓存策略

> 适用版本：Python 3.13 / SQLAlchemy 2.x | 最后整理：2026-12

## ⚡ **数据库性能瓶颈分析与优化**

---

### 🔍 **性能分析工具与监控**

```python
from sqlalchemy import event
from sqlalchemy.engine import Engine
import time
import logging

# 配置SQL查询日志
logging.basicConfig()
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)

class QueryPerformanceMonitor:
    """SQL查询性能监控器"""
    
    def __init__(self):
        self.query_times = []
        self.slow_query_threshold = 1.0  # 1秒以上视为慢查询
    
    @staticmethod
    def setup_query_monitoring(engine: Engine):
        """设置查询监控"""
        
        @event.listens_for(engine, "before_cursor_execute")
        def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            context._query_start_time = time.time()
        
        @event.listens_for(engine, "after_cursor_execute")
        def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            total_time = time.time() - context._query_start_time
            if total_time > 0.1:  # 记录超过100ms的查询
                print(f"⏱️ 慢查询警告: {total_time:.3f}s - {statement[:100]}...")
    
    def analyze_query_patterns(self, session):
        """分析查询模式"""
        # 模拟分析常见查询模式
        common_patterns = [
            "N+1查询问题检测",
            "缺少索引的查询",
            "全表扫描查询",
            "连接查询优化建议"
        ]
        
        print("🔍 查询模式分析:")
        for pattern in common_patterns:
            print(f"  - {pattern}")

# 创建性能监控器
performance_monitor = QueryPerformanceMonitor()

def test_query_monitoring():
    """测试查询性能监控"""
    print("=== 查询性能监控测试 ===")
    
    # 设置监控
    performance_monitor.setup_query_monitoring(engine)
    
    with SessionLocal() as session:
        # 模拟一些查询
        users = session.query(User).limit(10).all()
        print(f"✅ 查询到 {len(users)} 个用户")
        
        # 分析查询模式
        performance_monitor.analyze_query_patterns(session)

# test_query_monitoring()
```

### 🚀 **查询优化实战技巧**

```python
from sqlalchemy.orm import joinedload, selectinload, subqueryload

class OptimizedQueryExecutor:
    """优化查询执行器"""
    
    def __init__(self, session):
        self.session = session
    
    def avoid_n_plus_1_problem(self):
        """避免N+1查询问题"""
        print("=== 避免N+1查询问题 ===")
        
        # ❌ 错误的做法：N+1查询
        print("❌ N+1查询示例:")
        users = self.session.query(User).limit(5).all()
        for user in users:
            # 每次循环都会执行一次查询
            orders_count = len(user.orders)  # 这里会产生N次额外查询
            print(f"  👤 {user.username} 有 {orders_count} 个订单")
        
        # ✅ 正确的做法：使用预加载
        print("\n✅ 优化后的查询:")
        users_optimized = (self.session.query(User)
                          .options(joinedload(User.orders))
                          .limit(5).all())
        
        for user in users_optimized:
            # 所有订单数据已经在第一次查询中加载
            orders_count = len(user.orders)
            print(f"  👤 {user.username} 有 {orders_count} 个订单")
    
    def use_select_in_load_for_collections(self):
        """使用selectinload加载集合关系"""
        print("\n=== 使用selectinload优化 ===")
        
        # 对于一对多关系，selectinload通常比joinedload更高效
        users = (self.session.query(User)
                .options(selectinload(User.orders))
                .limit(10).all())
        
        print(f"✅ 使用selectinload加载 {len(users)} 个用户及其订单")
    
    def batch_operations_optimization(self):
        """批量操作优化"""
        print("\n=== 批量操作优化 ===")
        
        # ❌ 低效的批量插入
        def inefficient_bulk_insert(products_data):
            for product_data in products_data:
                product = Product(**product_data)
                self.session.add(product)
            self.session.commit()
        
        # ✅ 高效的批量插入
        def efficient_bulk_insert(products_data):
            # 使用bulk_insert_mappings避免对象创建开销
            self.session.bulk_insert_mappings(Product, products_data)
            self.session.commit()
        
        # 测试数据
        test_products = [
            {"name": f"Product_{i}", "price": i * 10.0, "stock_quantity": 100}
            for i in range(1, 101)
        ]
        
        start_time = time.time()
        efficient_bulk_insert(test_products)
        efficient_time = time.time() - start_time
        
        print(f"✅ 批量插入100个产品耗时: {efficient_time:.3f}s")

def test_query_optimization():
    """测试查询优化"""
    with SessionLocal() as session:
        optimizer = OptimizedQueryExecutor(session)
        optimizer.avoid_n_plus_1_problem()
        optimizer.use_select_in_load_for_collections()
        optimizer.batch_operations_optimization()

# test_query_optimization()
```

---

## 💾 **多级缓存策略设计**

### **1. 内存缓存装饰器**

```python
def cache_decorator(prefix: str, expire: int = 300):
    """通用缓存装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = f"{prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            # 尝试从缓存获取
            cached_result = cache_client.get(cache_key)
            if cached_result is not None:
                print(f"💾 缓存命中: {cache_key}")
                return json.loads(cached_result)
            
            # 执行函数并缓存结果
            print(f"🔄 缓存未命中，执行函数: {func.__name__}")
            result = func(*args, **kwargs)
            
            # 缓存结果
            cache_client.set(cache_key, json.dumps(result), ex=expire)
            print(f"💾 结果已缓存: {cache_key}")
            
            return result
        return wrapper
    return decorator

class CachedProductService:
    """带缓存的产品服务"""
    
    @cache_decorator("product", expire=600)  # 10分钟缓存
    def get_product_by_id(self, product_id: int) -> Optional[Dict]:
        """获取产品详情 - 带缓存"""
        with SessionLocal() as session:
            product = session.query(Product).filter(Product.id == product_id).first()
            if product:
                return {
                    'id': product.id,
                    'name': product.name,
                    'price': product.price,
                    'stock': product.stock_quantity
                }
            return None
    
    @cache_decorator("products", expire=300)  # 5分钟缓存
    def get_products_by_category(self, category_id: int, page: int = 1, size: int = 20) -> List[Dict]:
        """获取分类产品列表 - 带缓存"""
        with SessionLocal() as session:
            offset = (page - 1) * size
            products = (session.query(Product)
                       .filter(Product.category_id == category_id)
                       .offset(offset).limit(size).all())
            
            return [
                {
                    'id': p.id,
                    'name': p.name,
                    'price': p.price,
                    'stock': p.stock_quantity
                }
                for p in products
            ]
    
    def invalidate_product_cache(self, product_id: int):
        """使产品缓存失效"""
        cache_keys = [
            f"product:get_product_by_id:{hash(str((product_id,)) + str({}))}",
            f"products:get_products_by_category:*"  # 通配符失效（实际需要更复杂的逻辑）
        ]
        
        for key_pattern in cache_keys:
            # 实际项目中需要使用Redis的keys或scan命令
            print(f"🗑️ 使缓存失效: {key_pattern}")

def test_caching_strategy():
    """测试缓存策略"""
    print("=== 缓存策略测试 ===")
    
    service = CachedProductService()
    
    # 第一次查询（缓存未命中）
    print("🔄 第一次查询:")
    product1 = service.get_product_by_id(1)
    print(f"  结果: {product1}")
    
    # 第二次查询（缓存命中）
    print("\n🔄 第二次查询:")
    product2 = service.get_product_by_id(1)
    print(f"  结果: {product2}")
    
    # 使缓存失效
    print("\n🗑️ 使缓存失效:")
    service.invalidate_product_cache(1)
    
    # 第三次查询（缓存失效后重新查询）
    print("\n🔄 第三次查询:")
    product3 = service.get_product_by_id(1)
    print(f"  结果: {product3}")

# test_caching_strategy()
```

### **2. 分布式缓存与本地缓存结合**

```python
class MultiLevelCache:
    """多级缓存：本地缓存 + 分布式缓存"""
    
    def __init__(self):
        self.local_cache = {}  # 本地内存缓存
        self.redis_cache = cache_client  # 分布式缓存
        self.local_ttl = 60  # 本地缓存1分钟
    
    def get(self, key: str) -> Optional[Any]:
        # 第一级：本地缓存
        if key in self.local_cache:
            cached_data, timestamp = self.local_cache[key]
            if time.time() - timestamp < self.local_ttl:
                print(f"💾 本地缓存命中: {key}")
                return cached_data
            else:
                # 本地缓存过期
                del self.local_cache[key]
        
        # 第二级：Redis缓存
        redis_data = self.redis_cache.get(key)
        if redis_data is not None:
            print(f"🔗 Redis缓存命中: {key}")
            # 更新本地缓存
            self.local_cache[key] = (json.loads(redis_data), time.time())
            return json.loads(redis_data)
        
        print(f"🔄 缓存未命中: {key}")
        return None
    
    def set(self, key: str, value: Any, redis_expire: int = 300):
        """设置多级缓存"""
        # 设置本地缓存
        self.local_cache[key] = (value, time.time())
        
        # 设置Redis缓存
        self.redis_cache.set(key, json.dumps(value), ex=redis_expire)
        print(f"💾 设置多级缓存: {key}")
    
    def delete(self, key: str):
        """删除多级缓存"""
        if key in self.local_cache:
            del self.local_cache[key]
        self.redis_cache.delete(key)
        print(f"🗑️ 删除多级缓存: {key}")

# 测试多级缓存
def test_multi_level_cache():
    print("=== 多级缓存测试 ===")
    
    cache = MultiLevelCache()
    
    # 设置缓存
    cache.set("user:1", {"name": "Alice", "email": "alice@example.com"})
    
    # 第一次获取（本地缓存）
    user1 = cache.get("user:1")
    print(f"第一次获取: {user1}")
    
    # 立即第二次获取（本地缓存命中）
    user2 = cache.get("user:1")
    print(f"第二次获取: {user2}")
    
    # 删除缓存
    cache.delete("user:1")
    
    # 第三次获取（缓存失效）
    user3 = cache.get("user:1")
    print(f"第三次获取: {user3}")

# test_multi_level_cache()
```

---

## 📊 **数据库连接池优化**

```python
from sqlalchemy.pool import QueuePool, StaticPool
import threading
from concurrent.futures import ThreadPoolExecutor

class ConnectionPoolOptimizer:
    """数据库连接池优化"""
    
    def __init__(self):
        self.optimized_engine = None
    
    def create_optimized_pool(self, database_url: str, pool_size: int = 20, max_overflow: int = 30):
        """创建优化的连接池"""
        self.optimized_engine = create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=pool_size,        # 连接池大小
            max_overflow=max_overflow,   # 最大溢出连接数
            pool_recycle=3600,          # 连接回收时间（秒）
            pool_pre_ping=True,          # 连接前ping检测
            echo_pool=True              # 打印连接池事件
        )
        return self.optimized_engine
    
    def test_concurrent_connections(self, num_threads: int = 50):
        """测试并发连接性能"""
        if not self.optimized_engine:
            raise ValueError("请先创建优化后的引擎")
        
        SessionLocalOptimized = sessionmaker(bind=self.optimized_engine)
        
        def query_task(thread_id: int):
            """并发查询任务"""
            try:
                with SessionLocalOptimized() as session:
                    # 执行简单查询
                    user_count = session.query(User).count()
                    print(f"🧵 线程 {thread_id} 查询到 {user_count} 个用户")
                    return True
            except Exception as e:
                print(f"❌ 线程 {thread_id} 错误: {e}")
                return False
        
        print(f"🚀 开始并发测试: {num_threads} 个线程")
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            results = list(executor.map(query_task, range(num_threads)))
        
        total_time = time.time() - start_time
        success_count = sum(results)
        
        print(f"✅ 并发测试完成: {success_count}/{num_threads} 成功, 耗时: {total_time:.2f}s")

def test_connection_pool():
    """测试连接池优化"""
    print("=== 连接池优化测试 ===")
    
    optimizer = ConnectionPoolOptimizer()
    optimized_engine = optimizer.create_optimized_pool("sqlite:///optimized.db")
    
    # 创建测试表
    Base.metadata.create_all(bind=optimized_engine)
    
    # 测试并发性能
    optimizer.test_concurrent_connections(num_threads=30)

# test_connection_pool()
```

---

## 🎯 **性能优化检查清单**

### **✅ 必须优化的项目**
- [ ] **N+1查询问题** - 使用`joinedload`或`selectinload`
- [ ] **适当的索引** - 为查询字段添加索引
- [ ] **连接池配置** - 根据并发量调整池大小
- [ ] **查询缓存** - 对频繁查询结果进行缓存

### **🔍 高级优化项目**
- [ ] **数据库分片** - 水平分割大数据表
- [ ] **读写分离** - 主从数据库架构
- [ ] **查询结果分页** - 避免一次性加载大量数据
- [ ] **定期清理** - 归档历史数据

