# Day 1：列表/字典推导式 & 生成器 `yield` 处理大文件流式日志

> [!NOTE]
> **今日学习目标**
> 1. 熟练使用**列表推导式**和**字典推导式**进行简洁、高效的数据清洗与转换。
> 2. 理解**即时求值 vs 惰性求值**的本质区别，彻底搞懂 `yield` 的暂停与恢复机制。
> 3. 能够用**生成器管道**像 Linux 流水线一样，以恒定低内存（`O(1)`）处理 GB 级大日志文件。

---

## 一、先懂核心心法：一次性全搬 vs 传送带

在搜广推日常开发中，经常要处理动辄几个 GB 的曝光/点击日志。写 Python 时，最容易踩的坑就是把所有数据一次性塞进内存导致 **OOM（内存溢出）**。

先用一张表记住今天两个主角的本质区别：

| 对比维度 | 列表 / 字典推导式 (`[]` / `{}`) | 生成器表达式 (`()`) / `yield` 函数 |
| :--- | :--- | :--- |
| **生活比喻** | 一次性把 100 万张门票全抱在怀里 | 站在**传送带**旁，一张一张拿，看完就丢 |
| **求值方式** | **即时求值 (Eager)**：立刻全部算完存进内存 | **惰性求值 (Lazy)**：要一个算一个，用完即释放 |
| **内存占用** | `O(N)`，文件越大内存越炸 | `O(1)`，10MB 和 100GB 占用的内存几乎一样 |
| **能否复用** | 可以反复遍历、支持下标索引 (`lst[0]`) | **一次性消费**，遍历完就空了 |
| **适用场景** | 中小规模数据转换、需要多次读取或随机访问 | 大文件读取、实时日志流、多阶段数据处理管道 |

---

## 二、列表推导式 & 字典推导式

推导式本质上是「创建新容器 + `for` 循环 + 条件筛选」的紧凑写法，在 CPython 底层比手写 `for` + `append` 更快、更易读。

### 1. 列表推导式：4 种高频模板

```python
# ① 基础转换：[新元素 for 变量 in 原数据]
squares = [x * x for x in range(5)]
# 结果：[0, 1, 4, 9, 16]

# ② 带过滤条件：[新元素 for 变量 in 原数据 if 条件]
# 场景：只挑出包含 ERROR 的日志并去掉首尾空格
errors = [line.strip() for line in lines if "ERROR" in line]

# ③ 带 if-else 分支（⚠️ 注意：if-else 要写在 for 前面！）
# 场景：把耗时大于 500ms 的请求标为 slow，否则标为 ok
labels = ["slow" if ms > 500 else "ok" for ms in latencies]

# ④ 进阶：配合海象运算符 (:=) 避免重复计算
# 场景：正则匹配一次，既用来判断是否匹配成功，又直接取值
import re
pattern = re.compile(r"latency=(\d+)ms")
slow_ms = [
    int(m.group(1))
    for line in lines
    if (m := pattern.search(line)) and int(m.group(1)) > 500
]
```

### 2. 字典推导式：快速构建/过滤映射表

语法：`{键: 值 for 变量 in 原数据 if 条件}`

```python
# 场景 1：把 HTTP 请求头字符串解析成字典
raw_headers = ["Host: api.example.com", "Status: 200", "无效行"]
headers = {
    k.strip(): v.strip()
    for item in raw_headers
    if ":" in item
    for k, v in [item.split(":", 1)]
}
# 结果：{'Host': 'api.example.com', 'Status': '200'}

# 场景 2：过滤出点击率高于阈值的物料（搜广推常见）
ctr_map = {"item_1": 0.08, "item_2": 0.01, "item_3": 0.12}
high_ctr = {k: v for k, v in ctr_map.items() if v >= 0.05}
# 结果：{'item_1': 0.08, 'item_3': 0.12}
```

### 3. 避坑指南：什么时候**不要**用推导式？

> [!WARNING]
> **推导式三大反模式**
> 1. **超过两层嵌套**：写成一坨天书，可读性极差，老老实实写普通 `for` 循环。
> 2. **为了执行副作用**：例如 `[print(x) for x in items]` 会白白在内存里造一个全是 `None` 的垃圾列表。
> 3. **处理大文件/百万级数据**：请立刻改用下面的**生成器**！

---

## 三、生成器 (`yield`) 与生成器表达式

### 1. `yield` 到底是怎么工作的？

可以把普通函数和生成器函数想象成：
- **普通函数 (`return`)**：一口气干完所有活，把结果打包交给你，然后**立刻下班**（清空所有局部变量）。
- **生成器函数 (`yield`)**：像一个**带“暂停键”的传送带工人**：
  1. 调用函数时，**根本不会开始执行代码**，而是先交给你一个“传送带遥控器”（生成器对象）。
  2. 每当你按一次 `next()`（或 `for` 循环要下一个元素），工人就开始干活，一遇到 `yield` 就**按暂停键**，把当前做好的东西递给你。
  3. 此时工人手里的所有**局部变量和当前行号都被原地冻结**。
  4. 下次你再要东西，工人直接从 `yield` 的**下一行继续干**，直到函数结束。

```python
def read_lines(filepath):
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        # 文件对象 f 本身就是按行惰性读取的，千万别写 f.readlines()！
        for line in f:
            yield line.rstrip("\n")

gen = read_lines("huge.log")  # 此时还没读文件，几乎 0 内存占用
print(next(gen))              # 只读第 1 行，然后暂停
print(next(gen))              # 继续读第 2 行，然后暂停
```

### 2. 生成器表达式：把 `[]` 换成 `()`

如果逻辑很简单，连 `def` 都不用写，直接把列表推导式的方括号 `[]` 换成圆括号 `()` 就变成了**懒加载传送带**：

```python
# ❌ 笨办法：先把所有行长度存成一个巨大列表，再求和（极耗内存）
total_bytes = sum([len(line) for line in open("access.log")])

# ✅ 聪明办法：流式逐行累加，内存恒定（作为函数唯一参数时外层括号可省略）
with open("access.log", "rb") as f:
    total_bytes = sum(len(line) for line in f)
```

### 3. `yield from`：把多条传送带无缝接在一起

当你要依次读取文件夹里几十个日志文件时，`yield from` 可以直接把子生成器的产出透传出来，省去一层 `for` 循环：

```python
from pathlib import Path

def read_all_logs(log_dir):
    for path in sorted(Path(log_dir).glob("*.log")):
        yield from read_lines(path)  # 等价于 for line in read_lines(path): yield line
```

---

## 四、实战：用生成器管道流式处理 GB 级日志

最优雅的写法是模仿 Linux 管道（`cat *.log | grep ERROR | awk ... | sort`），把任务拆成多个**单一职责的小生成器**串起来：

```text
[多个 .log / .gz 文件]
       │  阶段 1: open_files()    —— 逐行吐出原始文本
       ▼
  [原始日志行]
       │  阶段 2: filter_errors() —— 快速过滤，扔掉 95% 无关行
       ▼
  [ERROR 日志行]
       │  阶段 3: parse_logs()    —— 正则解析成结构化字典
       ▼
  [结构化记录]
       │  阶段 4: Counter 聚合    —— 边流边统计 Top 10 慢错误接口
       ▼
  [最终统计结果]
```

完整可运行代码见：[`01_streaming_log_pipeline/log_pipeline_demo.py`](../01_streaming_log_pipeline/log_pipeline_demo.py)

---

## 五、实战常见坑总结

> [!TIP]
> **必记两条铁律**
> 1. **生成器只能消费一次**：如果对同一个 `records` 先做 `sum()` 再做 `max()`，第二次会拿到空结果！需要同时算多个指标时，在**同一个 `for r in records:` 循环**里一起累加。
> 2. **善用 `itertools.islice` 调试**：写大文件脚本时，千万别用 `list(records)[:5]` 预览（这会把整个文件全读进内存再切前 5 个），一定要用 `islice(records, 5)`！

---

## 六、延伸学习资料

- **封神必看**：David Beazley — *Generator Tricks for Systems Programmers*（专门讲用生成器管道处理海量系统日志）：https://www.dabeaz.com/generators/
- **Real Python 图文精讲**：
  - 生成器与 `yield`：https://realpython.com/introduction-to-python-generators/
  - 何时使用列表推导式：https://realpython.com/list-comprehension-python/
- **Python 官方文档（中文）**：
  - 列表推导式：https://docs.python.org/zh-cn/3/tutorial/datastructures.html#list-comprehensions
  - 生成器：https://docs.python.org/zh-cn/3/tutorial/classes.html#generators
  - `itertools` 流式工具箱：https://docs.python.org/zh-cn/3/library/itertools.html

---
下一篇：[Day 2：collections、functools、类型注解与百万行 CSV 流式统计](day02_collections_functools_typing.md)
