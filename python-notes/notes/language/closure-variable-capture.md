# 理解闭包的变量捕获机制

> 适用版本：Python 3.13 | 最后整理：2026-12

在Python中，闭包捕获的是变量的引用而非当前值。当循环结束后，变量`i`的值为2，所有lambda函数调用时都引用了最终的`i`值。以下是详细解释：

---

### **代码行为分析**
```python
funcs = [lambda: i for i in range(3)]
print([f() for f in funcs])  # 输出 [2, 2, 2]
```

#### **原因解析**
1. **变量捕获机制**：
   • `lambda: i` 中的 `i` 是 **自由变量**（未在lambda内定义），其值在函数调用时动态查找。
   • 所有lambda函数共享同一个变量`i`，而`i`在循环结束后变为`2`。

2. **循环执行过程**：
   • 循环结束后，`i` 的最终值为 `2`（`range(3)` 生成 `0, 1, 2`）。
   • 调用 `f()` 时，所有lambda函数访问的是同一个 `i` 的最终值。

---

### **验证与解决方案**
#### **1. 默认参数固化当前值**
通过将`i`的值绑定到lambda的默认参数（默认参数在定义时求值）：
```python
funcs = [lambda i=i: i for i in range(3)]
print([f() for f in funcs])  # 输出 [0, 1, 2]
```

#### **2. 嵌套函数捕获局部变量**
使用闭包隔离作用域，固化每次循环的`i`值：
```python
funcs = []
for i in range(3):
    def make_func(x):
        return lambda: x
    funcs.append(make_func(i))
print([f() for f in funcs])  # 输出 [0, 1, 2]
```

#### **3. 生成器表达式替代循环**
通过立即求值表达式（如生成器）绑定当前值：
```python
funcs = [(lambda x: lambda: x)(i) for i in range(3)]
print([f() for f in funcs])  # 输出 [0, 1, 2]
```

---

### **总结**
• **问题根源**：闭包捕获变量的引用，而非创建时的值。
• **关键点**：循环变量在闭包调用时已改变，导致所有函数共享最终值。
• **解决思路**：通过参数传递或作用域隔离，固化变量当前值。