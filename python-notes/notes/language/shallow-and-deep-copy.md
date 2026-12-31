# 深拷贝和浅拷贝

> 适用版本：Python 3.13 | 最后整理：2026-12

在Python中，深拷贝和浅拷贝是用于复制对象的两种不同方式。它们的主要区别在于新创建的对象与原对象之间的关系。

### 浅拷贝（Shallow Copy）

浅拷贝创建一个新对象，但是它会将原对象中的所有非基本类型的数据（如列表、字典等）进行引用而不是复制。这意味着如果你修改了原对象中的某个可变元素，这个改变也会反映在浅拷贝的新对象中。

#### 实现方法

- 使用 `copy` 模块中的 `copy()` 函数：
  ```python
  import copy

  original_list = [1, 2, [3, 4]]
  shallow_copied_list = copy.copy(original_list)
  ```

- 对于某些数据结构，还可以使用切片操作或特定的方法来实现浅拷贝：
  ```python
  original_list = [1, 2, 3]
  shallow_copied_list = original_list[:]  # 切片操作实现浅拷贝
  ```

### 深拷贝（Deep Copy）

深拷贝创建的是一个完全独立的新对象，包括所有嵌套的对象。因此，对原对象的任何修改都不会影响到深拷贝后的新对象。

#### 实现方法

- 使用 `copy` 模块中的 `deepcopy()` 函数：
  ```python
  import copy

  original_list = [1, 2, [3, 4]]
  deep_copied_list = copy.deepcopy(original_list)
  ```

### 示例

这里有一个具体的例子来展示浅拷贝和深拷贝的区别：

```python
import copy

original_list = [1, 2, [3, 4]]

# 浅拷贝
shallow_copied_list = copy.copy(original_list)

# 深拷贝
deep_copied_list = copy.deepcopy(original_list)

# 修改原始列表中的嵌套列表
original_list[2][0] = 'changed'

print("Original List:", original_list)         # 输出: Original List: [1, 2, ['changed', 4]]
print("Shallow Copied List:", shallow_copied_list)  # 输出: Shallow Copied List: [1, 2, ['changed', 4]]
print("Deep Copied List:", deep_copied_list)    # 输出: Deep Copied List: [1, 2, [3, 4]]
```

在这个例子中，当你修改原始列表中的嵌套列表时，你会发现浅拷贝后的列表也发生了变化，而深拷贝后的列表保持不变。这是因为浅拷贝只复制了最外层的对象，对于内部的复杂对象只是复制了引用；而深拷贝则递归地复制了所有的对象。