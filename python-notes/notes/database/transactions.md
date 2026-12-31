# 事务与并发控制

> 适用版本：Python 3.13 / SQLAlchemy 2.x | 最后整理：2026-12

## 💰 **银行转账案例：事务的ACID特性**

---

### 🔒 **基础事务管理**

```python
class BankTransactionService:
    """银行交易服务 - 演示事务管理"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def transfer_money_basic(self, from_account: str, to_account: str, amount: float) -> bool:
        """基础转账实现 - 存在并发问题"""
        try:
            # 1. 查询转出账户
            from_acc = self.session.query(BankAccount).filter(
                BankAccount.account_number == from_account
            ).with_for_update().first()  # 悲观锁
            
            if not from_acc:
                raise ValueError(f"转出账户不存在: {from_account}")
            
            # 2. 查询转入账户
            to_acc = self.session.query(BankAccount).filter(
                BankAccount.account_number == to_account
            ).with_for_update().first()  # 悲观锁
            
            if not to_acc:
                raise ValueError(f"转入账户不存在: {to_account}")
            
            # 3. 检查余额
            if from_acc.balance < amount:
                raise ValueError(f"余额不足: {from_acc.balance} < {amount}")
            
            # 4. 执行转账
            from_acc.balance -= amount
            to_acc.balance += amount
            
            # 5. 提交事务
            self.session.commit()
            print(f"✅ 转账成功: {from_account} -> {to_account} 金额: {amount}")
            return True
            
        except Exception as e:
            # 6. 发生错误时回滚
            self.session.rollback()
            print(f"❌ 转账失败: {e}")
            return False
    
    def create_account(self, account_number: str, holder: str, initial_balance: float = 0) -> bool:
        """创建银行账户"""
        try:
            account = BankAccount(
                account_number=account_number,
                account_holder=holder,
                balance=initial_balance
            )
            self.session.add(account)
            self.session.commit()
            print(f"✅ 创建账户成功: {account_number}")
            return True
        except IntegrityError:
            self.session.rollback()
            print(f"❌ 账户已存在: {account_number}")
            return False

def test_basic_transaction():
    """测试基础事务功能"""
    print("=== 基础事务测试 ===")
    
    with SessionLocal() as session:
        service = BankTransactionService(session)
        
        # 创建测试账户
        service.create_account("ACC001", "Alice", 1000.0)
        service.create_account("ACC002", "Bob", 500.0)
        
        # 执行转账
        service.transfer_money_basic("ACC001", "ACC002", 200.0)
        
        # 验证结果
        acc1 = session.query(BankAccount).filter_by(account_number="ACC001").first()
        acc2 = session.query(BankAccount).filter_by(account_number="ACC002").first()
        
        print(f"📊 转账后余额:")
        print(f"  👩 Alice ({acc1.account_number}): {acc1.balance}")
        print(f"  👨 Bob ({acc2.account_number}): {acc2.balance}")

# test_basic_transaction()
```

---

## ⚡ **并发问题与解决方案**

### **1. 丢失更新问题演示**

```python
class ConcurrencyTestService:
    """并发测试服务"""
    
    def demonstrate_lost_update_problem(self):
        """演示丢失更新问题"""
        print("=== 丢失更新问题演示 ===")
        
        def concurrent_update(account_num: str, thread_id: int):
            """并发更新函数"""
            with SessionLocal() as session:
                try:
                    # 读取账户
                    account = session.query(BankAccount).filter_by(
                        account_number=account_num
                    ).first()
                    
                    if account:
                        # 模拟业务处理时间
                        time.sleep(0.1)
                        
                        # 更新余额（存在丢失更新风险）
                        new_balance = account.balance + 100
                        account.balance = new_balance
                        
                        session.commit()
                        print(f"🧵 线程 {thread_id} 更新成功: 余额 {new_balance}")
                    
                except Exception as e:
                    session.rollback()
                    print(f"❌ 线程 {thread_id} 更新失败: {e}")
        
        # 创建测试账户
        with SessionLocal() as session:
            test_account = BankAccount(
                account_number="TEST001",
                account_holder="Test User",
                balance=1000.0
            )
            session.add(test_account)
            session.commit()
        
        # 启动多个线程并发更新
        threads = []
        for i in range(5):
            thread = threading.Thread(
                target=concurrent_update,
                args=("TEST001", i)
            )
            threads.append(thread)
            thread.start()
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        # 检查最终结果
        with SessionLocal() as session:
            final_account = session.query(BankAccount).filter_by(
                account_number="TEST001"
            ).first()
            print(f"📊 最终余额: {final_account.balance}")
            print(f"💡 期望余额: {1000.0 + 100 * 5}")
            print(f"🔍 丢失更新量: {1000.0 + 100 * 5 - final_account.balance}")

# 创建测试实例并运行
# test_service = ConcurrencyTestService()
# test_service.demonstrate_lost_update_problem()
```

### **2. 乐观锁解决方案**

```python
class OptimisticLockingService:
    """乐观锁解决方案"""
    
    def transfer_money_optimistic(self, from_account: str, to_account: str, amount: float, max_retries: int = 3) -> bool:
        """使用乐观锁的转账实现"""
        
        for attempt in range(max_retries):
            try:
                with SessionLocal() as session:
                    # 使用版本号进行乐观锁控制
                    stmt = select(BankAccount).where(
                        BankAccount.account_number.in_([from_account, to_account])
                    ).with_for_update()  # 仍然需要悲观锁防止其他并发问题
                    
                    accounts = session.execute(stmt).scalars().all()
                    
                    from_acc = next((acc for acc in accounts if acc.account_number == from_account), None)
                    to_acc = next((acc for acc in accounts if acc.account_number == to_account), None)
                    
                    if not from_acc or not to_acc:
                        raise ValueError("账户不存在")
                    
                    if from_acc.balance < amount:
                        raise ValueError("余额不足")
                    
                    # 检查版本号（乐观锁）
                    current_version_from = from_acc.version
                    current_version_to = to_acc.version
                    
                    # 执行更新
                    from_acc.balance -= amount
                    from_acc.version += 1
                    
                    to_acc.balance += amount
                    to_acc.version += 1
                    
                    # 使用版本号作为条件更新
                    update_from_stmt = (
                        update(BankAccount)
                        .where(
                            and_(
                                BankAccount.account_number == from_account,
                                BankAccount.version == current_version_from
                            )
                        )
                        .values(balance=from_acc.balance, version=from_acc.version)
                    )
                    
                    update_to_stmt = (
                        update(BankAccount)
                        .where(
                            and_(
                                BankAccount.account_number == to_account,
                                BankAccount.version == current_version_to
                            )
                        )
                        .values(balance=to_acc.balance, version=to_acc.version)
                    )
                    
                    # 执行更新
                    session.execute(update_from_stmt)
                    session.execute(update_to_stmt)
                    
                    session.commit()
                    print(f"✅ 转账成功 (尝试 {attempt + 1}): {from_account} -> {to_account} 金额: {amount}")
                    return True
                    
            except Exception as e:
                print(f"⚠️ 转账尝试 {attempt + 1} 失败: {e}")
                if attempt == max_retries - 1:
                    print(f"❌ 转账失败，已达到最大重试次数: {max_retries}")
                    return False
                # 指数退避
                time.sleep(2 ** attempt)
        
        return False
    
    def test_optimistic_lock(self):
        """测试乐观锁"""
        print("=== 乐观锁测试 ===")
        
        # 创建测试账户
        with SessionLocal() as session:
            service = BankTransactionService(session)
            service.create_account("OPT001", "Optimistic User 1", 1000.0)
            service.create_account("OPT002", "Optimistic User 2", 1000.0)
        
        # 模拟并发转账
        def concurrent_transfer(thread_id: int):
            """并发转账函数"""
            success = self.transfer_money_optimistic("OPT001", "OPT002", 100.0)
            if success:
                print(f"🧵 线程 {thread_id} 转账成功")
            else:
                print(f"❌ 线程 {thread_id} 转账失败")
        
        # 启动多个并发线程
        threads = []
        for i in range(5):
            thread = threading.Thread(target=concurrent_transfer, args=(i,))
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        # 验证最终结果
        with SessionLocal() as session:
            acc1 = session.query(BankAccount).filter_by(account_number="OPT001").first()
            acc2 = session.query(BankAccount).filter_by(account_number="OPT002").first()
            
            print(f"📊 最终余额:")
            print(f"  账户1: {acc1.balance}, 版本: {acc1.version}")
            print(f"  账户2: {acc2.balance}, 版本: {acc2.version}")

# 测试乐观锁
# optimistic_service = OptimisticLockingService()
# optimistic_service.test_optimistic_lock()
```

---

## 🏗️ **高级事务模式**

### **1. 嵌套事务与保存点**

```python
class AdvancedTransactionService:
    """高级事务模式"""
    
    @contextmanager
    def transaction_with_savepoint(self, session: Session) -> Generator[Any, None, None]:
        """带保存点的事务上下文管理器"""
        savepoint_name = f"savepoint_{int(time.time())}"
        
        try:
            # 创建保存点
            session.begin_nested()
            print(f"📍 创建保存点: {savepoint_name}")
            yield session
            
            # 提交嵌套事务
            session.commit()
            print(f"✅ 保存点提交: {savepoint_name}")
            
        except Exception as e:
            # 回滚到保存点
            session.rollback()
            print(f"↩️ 回滚到保存点: {savepoint_name}, 原因: {e}")
            raise
    
    def complex_business_operation(self):
        """复杂业务操作演示"""
        print("=== 复杂业务操作演示 ===")
        
        with SessionLocal() as session:
            try:
                # 主事务开始
                session.begin()
                
                # 步骤1: 创建账户
                service = BankTransactionService(session)
                service.create_account("COMPLEX001", "Complex User 1", 2000.0)
                service.create_account("COMPLEX002", "Complex User 2", 1000.0)
                
                # 步骤2: 使用保存点进行复杂操作
                with self.transaction_with_savepoint(session):
                    # 第一次转账
                    service.transfer_money_basic("COMPLEX001", "COMPLEX002", 500.0)
                    
                    # 第二次转账（可能失败）
                    try:
                        service.transfer_money_basic("COMPLEX002", "COMPLEX001", 2000.0)  # 会失败
                    except ValueError as e:
                        print(f"💡 预期中的失败: {e}")
                        # 这里会回滚到保存点，但主事务继续
                
                # 步骤3: 继续其他操作
                service.transfer_money_basic("COMPLEX001", "COMPLEX002", 300.0)
                
                # 提交主事务
                session.commit()
                print("✅ 复杂业务操作完成")
                
            except Exception as e:
                session.rollback()
                print(f"❌ 业务操作失败: {e}")
    
    def demonstrate_transaction_isolation(self):
        """演示事务隔离级别"""
        print("=== 事务隔离级别演示 ===")
        
        def read_uncommitted_reader():
            """读未提交的读取者（模拟）"""
            with SessionLocal() as session:
                # 设置隔离级别（SQLite不支持，这里只是演示）
                # session.connection().execution_options(isolation_level="READ UNCOMMITTED")
                
                account = session.query(BankAccount).filter_by(account_number="ISOLATION001").first()
                if account:
                    print(f"👀 读未提交读取: 余额 {account.balance}")
        
        with SessionLocal() as session:
            # 创建测试账户
            account = BankAccount(
                account_number="ISOLATION001",
                account_holder="Isolation Test",
                balance=1000.0
            )
            session.add(account)
            session.commit()
            
            # 开始事务但未提交
            session.begin()
            account.balance = 1500.0  # 修改但未提交
            
            # 在另一个"会话"中读取（模拟读未提交）
            read_uncommitted_reader()
            
            # 回滚修改
            session.rollback()
            
            # 最终读取
            final_account = session.query(BankAccount).filter_by(account_number="ISOLATION001").first()
            print(f"📊 最终余额: {final_account.balance}")

# 测试高级事务
# advanced_service = AdvancedTransactionService()
# advanced_service.complex_business_operation()
# advanced_service.demonstrate_transaction_isolation()
```

### **2. 分布式事务模式**

```python
class DistributedTransactionCoordinator:
    """分布式事务协调器（简化版）"""
    
    def __init__(self):
        self.participants = []
    
    def prepare_phase(self, services: list) -> bool:
        """准备阶段：所有参与者准备提交"""
        print("🔄 分布式事务准备阶段...")
        
        for service in services:
            try:
                # 模拟准备操作
                if not service.prepare():
                    return False
            except Exception as e:
                print(f"❌ 参与者准备失败: {e}")
                return False
        
        print("✅ 所有参与者准备就绪")
        return True
    
    def commit_phase(self, services: list) -> bool:
        """提交阶段：所有参与者提交"""
        print("🔄 分布式事务提交阶段...")
        
        for service in services:
            try:
                service.commit()
            except Exception as e:
                print(f"❌ 参与者提交失败: {e}")
                # 这里应该进入回滚阶段
                self.rollback_phase(services)
                return False
        
        print("✅ 分布式事务提交完成")
        return True
    
    def rollback_phase(self, services: list) -> bool:
        """回滚阶段：所有参与者回滚"""
        print("🔄 分布式事务回滚阶段...")
        
        for service in services:
            try:
                service.rollback()
            except Exception as e:
                print(f"❌ 参与者回滚失败: {e}")
        
        print("✅ 分布式事务回滚完成")
        return True
    
    def execute_distributed_transaction(self, services: list) -> bool:
        """执行两阶段提交协议"""
        print("🚀 开始分布式事务...")
        
        # 第一阶段：准备
        if not self.prepare_phase(services):
            self.rollback_phase(services)
            return False
        
        # 第二阶段：提交
        if not self.commit_phase(services):
            return False
        
        return True

class MockDistributedService:
    """模拟分布式服务"""
    
    def __init__(self, name: str):
        self.name = name
        self.prepared = False
        self.committed = False
    
    def prepare(self) -> bool:
        """准备阶段"""
        print(f"  准备 {self.name}...")
        # 模拟随机失败
        import random
        if random.random() < 0.3:  # 30%概率失败
            return False
        
        self.prepared = True
        return True
    
    def commit(self):
        """提交"""
        print(f"  提交 {self.name}...")
        self.committed = True
    
    def rollback(self):
        """回滚"""
        print(f"  回滚 {self.name}...")
        self.prepared = False

def test_distributed_transaction():
    """测试分布式事务"""
    print("=== 分布式事务测试 ===")
    
    coordinator = DistributedTransactionCoordinator()
    
    # 创建模拟服务
    services = [
        MockDistributedService("银行服务"),
        MockDistributedService("库存服务"),
        MockDistributedService("物流服务")
    ]
    
    # 执行分布式事务
    success = coordinator.execute_distributed_transaction(services)
    
    print(f"📊 分布式事务结果: {'成功' if success else '失败'}")
    for service in services:
        print(f"  {service.name}: 准备={service.prepared}, 提交={service.committed}")

# test_distributed_transaction()
```

---

## 🎯 **事务最佳实践总结**

### **事务设计原则**

| 原则 | 说明 | 实践建议 |
|------|------|----------|
| **保持事务简短** | 减少锁竞争时间 | 业务逻辑前置验证 |
| **合理设置隔离级别** | 平衡一致性和性能 | 根据业务需求选择 |
| **使用乐观锁** | 高并发读场景 | 版本号或时间戳 |
| **悲观锁谨慎使用** | 避免死锁 | 锁顺序一致性 |

### **并发控制策略选择**

```python
# 策略选择指南
CONCURRENCY_STRATEGIES = {
    "high_read_low_write": "乐观锁",
    "high_write_low_read": "悲观锁", 
    "mixed_workload": "混合策略",
    "distributed_system": "分布式事务"
}

def select_concurrency_strategy(workload_type: str, consistency_requirement: str) -> str:
    """根据工作负载选择并发策略"""
    strategies = {
        ("high_read", "strong"): "乐观锁 + 重试机制",
        ("high_write", "strong"): "悲观锁 + 队列",
        ("balanced", "eventual"): "无锁 + 冲突解决",
        ("distributed", "strong"): "两阶段提交"
    }
    
    return strategies.get((workload_type, consistency_requirement), "默认悲观锁")
```