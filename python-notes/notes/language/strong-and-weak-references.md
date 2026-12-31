# 强引用和弱引用

> 适用版本：Python 3.13 | 最后整理：2026-12

在Python中，强引用和弱引用是管理对象生命周期的两种不同方式，理解它们的区别对于编写高效且内存安全的代码至关重要。以下是它们的核心区别、实现方式及典型应用场景：

---

### **1. 强引用（Strong Reference）**
#### **定义与特性**
- **默认引用方式**：普通变量赋值、容器元素等均为强引用。
- **影响引用计数**：强引用会增加对象的引用计数（`ob_refcnt`），阻止垃圾回收。
- **生命周期控制**：只要存在至少一个强引用，对象就不会被销毁。

#### **示例**
```python
class Node:
    def __init__(self):
        self.child = None

# 创建强引用
parent = Node()
child = Node()
parent.child = child  # child的引用计数变为2

del child  # 引用计数减1 → 仍为1（parent.child仍引用）
# 对象未被回收，需删除parent或parent.child才能释放
```

#### **应用场景**
- 常规对象引用，明确需要长期持有对象的情况。

---

### **2. 弱引用（Weak Reference）**
#### **定义与特性**
- **不增加引用计数**：弱引用不会阻止垃圾回收器回收对象。
- **需显式使用**：通过`weakref`模块创建，如`weakref.ref`、`WeakValueDictionary`等。
- **自动失效**：当对象被回收后，弱引用返回`None`或触发`ReferenceError`。

#### **示例**
```python
import weakref

class Data:
    def __init__(self, value):
        self.value = value

# 创建对象及弱引用
data = Data(42)
weak_ref = weakref.ref(data)

print(weak_ref().value)  # 输出 42
del data  # 删除强引用
print(weak_ref())  # 输出 None（对象已被回收）
```

#### **核心工具**
1. **`weakref.ref(obj)`**：创建单个弱引用。
2. **`WeakValueDictionary`**：键为强引用，值为弱引用的字典。
3. **`WeakKeyDictionary`**：键为弱引用，值为强引用的字典。
4. **`WeakSet`**：存储弱引用的集合。
5. **`weakref.proxy(obj)`**：创建代理对象，直接访问原对象属性和方法。

#### **应用场景**
- **缓存系统**：允许缓存项在无外部引用时自动释放。
  ```python
  from weakref import WeakValueDictionary

  cache = WeakValueDictionary()

  def get_resource(key):
      resource = cache.get(key)
      if resource is None:
          resource = ExpensiveResource()
          cache[key] = resource
      return resource
  ```
- **观察者模式**：避免观察者强制保留被观察对象。
  ```python
  class Observer:
      def __init__(self, target):
          self.target_ref = weakref.ref(target)

      def notify(self):
          target = self.target_ref()
          if target:
              target.handle_event()
  ```
- **循环数据结构辅助**：辅助打破循环引用（需结合其他手段）。

---

### **3. 强引用与弱引用的对比**
| **特性**               | **强引用**                            | **弱引用**                              |
|------------------------|--------------------------------------|----------------------------------------|
| **引用计数影响**        | 增加`ob_refcnt`                      | 不影响`ob_refcnt`                     |
| **阻止垃圾回收**        | 是                                   | 否                                     |
| **创建方式**            | 默认（如`a = obj`）                  | 显式使用`weakref`模块                   |
| **访问对象**            | 直接访问（`obj.method()`）           | 需调用引用（`ref()`或代理）             |
| **适用场景**            | 长期持有对象                         | 缓存、观察者、避免循环引用副作用         |

---

### **4. 注意事项**
#### **不可弱引用的对象**
- **部分内置类型**：如`list`、`dict`、`int`、`str`等。
  ```python
  # 尝试弱引用列表会报错
  lst = [1, 2, 3]
  weak_ref = weakref.ref(lst)  # TypeError
  ```
- **解决方法**：子类化或使用代理。
  ```python
  class WeakList(list):
      pass  # 默认支持弱引用

  weak_list = WeakList([1, 2, 3])
  weak_ref = weakref.ref(weak_list)  # 有效
  ```

#### **`__slots__`与弱引用**
- 若类使用`__slots__`且未包含`__weakref__`，则实例不支持弱引用。
  ```python
  class NoWeakRef:
      __slots__ = ['data']  # 无__weakref__槽

  obj = NoWeakRef()
  weak_ref = weakref.ref(obj)  # TypeError
  ```

#### **回调函数**
- 使用`weakref.finalize`注册对象销毁时的回调。
  ```python
  def cleanup():
      print("资源已释放")

  data = Data(100)
  weakref.finalize(data, cleanup)  # 对象销毁时触发
  ```

---

### **5. 总结**
- **强引用**：默认选择，用于需要明确控制对象生命周期的场景。
- **弱引用**：高级工具，用于减少内存泄漏风险，适用于缓存、观察者等模式。
- **协同使用**：结合强引用确保核心对象存活，弱引用管理辅助引用，实现内存高效利用。