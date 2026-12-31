# __new__

> 适用版本：Python 3.13 | 最后整理：2026-12

在Python中，`__new__`方法是一个特殊方法，用于**创建并返回类的实例**。但在元类（metaclass）的上下文中，`__new__`方法的作用是**创建并返回类对象本身**（而不是类的实例）。当你在元类中定义`__new__`时，它会在类被创建时（即代码中定义`class`语句时）自动调用。

---

### **方法签名**
```python
def __new__(cls, name, bases, namespace):
    # 参数说明：
    # - cls: 元类自身（如你的自定义元类）
    # - name: 要创建的类的名称（字符串）
    # - bases: 类的基类元组（继承的父类）
    # - namespace: 类的命名空间字典（包含类属性和方法）
    # 返回值：创建的类对象
```

---

### **参数详解**
#### 1. **`cls`**
• 表示当前元类本身。例如，如果你定义了一个元类`Meta`，则`cls`就是`Meta`。
• 在调用时，Python会自动传入这个参数。

#### 2. **`name`**
• 要创建的类的名称，以字符串形式传递。
• 例如，`class MyClass:`中的`"MyClass"`。

#### 3. **`bases`**
• 类的基类（父类）元组。例如，`class MyClass(Parent1, Parent2):`中的`(Parent1, Parent2)`。
• 如果没有显式继承，默认为空元组，但Python会隐式继承`object`。

#### 4. **`namespace`**
• 类的命名空间字典，包含类中定义的所有属性、方法和其他成员。
• 例如：
  ```python
  class MyClass:
      x = 10
      def method(self): pass
  ```
  对应的`namespace`为`{'x': 10, 'method': <function method>}`。

---

### **核心作用**
在元类中重写`__new__`方法，可以**在类被创建时动态修改其定义**。常见用途包括：
1. **自动添加属性或方法**：在类中注入新功能。
2. **修改继承关系**：动态调整基类。
3. **验证类结构**：强制要求某些属性或方法的存在。
4. **控制类的生成过程**：例如实现单例模式或注册类到全局管理器。

---

### **工作流程**
1. **调用`__prepare__`**（可选）：
   • 元类可以定义`__prepare__`方法，返回一个自定义的字典对象（如`OrderedDict`），用于存储类的命名空间。
   • 默认使用普通字典`dict`。
2. **填充命名空间**：
   • Python执行类体中的代码，将属性和方法存入`namespace`字典。
3. **调用`__new__`**：
   • 元类的`__new__`方法被调用，传入`cls`（元类自身）、`name`、`bases`和`namespace`。
   • 在此方法中，可以修改`name`、`bases`或`namespace`，最终调用`super().__new__`创建类对象。
4. **调用`__init__`**（可选）：
   • 元类的`__init__`方法用于进一步初始化类对象。

---

### **示例代码**

#### 1. **自动添加版本属性**
```python
class Meta(type):
    def __new__(cls, name, bases, namespace):
        # 添加一个版本属性到类中
        namespace["__version__"] = "1.0"
        return super().__new__(cls, name, bases, namespace)

class MyClass(metaclass=Meta):
    pass

print(MyClass.__version__)  # 输出: 1.0
```

#### 2. **强制类名大写**
```python
class UppercaseMeta(type):
    def __new__(cls, name, bases, namespace):
        # 检查类名是否大写
        if not name.isupper():
            raise TypeError("Class name must be uppercase!")
        return super().__new__(cls, name, bases, namespace)

class HELLOWORLD(metaclass=UppercaseMeta):  # 合法
    pass

# class lowercase(metaclass=UppercaseMeta):  # 抛出TypeError
#     pass
```

#### 3. **动态添加基类**
```python
class Meta(type):
    def __new__(cls, name, bases, namespace):
        # 添加一个额外的基类
        new_bases = bases + (dict,)  # 强制类继承dict
        return super().__new__(cls, name, new_bases, namespace)

class MyDict(metaclass=Meta):
    pass

print(isinstance(MyDict(), dict))  # 输出: True
```

#### 4. **使用`__prepare__`控制命名空间**
```python
from collections import OrderedDict

class OrderedMeta(type):
    @classmethod
    def __prepare__(cls, name, bases):
        # 使用OrderedDict保留属性定义顺序
        return OrderedDict()

    def __new__(cls, name, bases, namespace):
        # 在命名空间中记录属性顺序
        namespace["_order"] = list(namespace.keys())
        return super().__new__(cls, name, bases, namespace)

class MyOrderedClass(metaclass=OrderedMeta):
    x = 10
    y = 20

print(MyOrderedClass._order)  # 输出: ['__module__', '__qualname__', 'x', 'y']
```

---

### **与`__init__`的区别**
| **方法**    | **调用时机**              | **主要用途**                     |
|-------------|-------------------------|---------------------------------|
| `__new__`   | 类创建时（生成类对象前）  | 修改类定义（属性、基类、名称）    |
| `__init__`  | 类创建后（类对象已生成）  | 初始化类对象（无法修改类定义）    |

---

### **总结**
• **`__new__`是类创建的入口点**：在元类中，它控制类的生成过程。
• **灵活修改类定义**：通过操作`name`、`bases`和`namespace`参数，可以动态注入逻辑。
• **高级应用场景**：适合框架开发（如ORM、验证库）或需要严格约束类结构的场景。

理解`__new__`的工作原理，可以让你深入掌握Python的元编程能力，编写更强大和灵活的代码。