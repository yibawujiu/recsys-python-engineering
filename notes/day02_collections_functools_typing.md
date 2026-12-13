# Day 2：`collections`、`functools`、类型注解 & 百万行 CSV 实战

> [!NOTE]
> **今日学习目标**
> 1. 掌握 `collections` 中的 **`Counter`**（自动记分牌）和 **`defaultdict`**（魔法储物柜）。
> 2. 掌握 `functools` 三大高频工具：**`@lru_cache`**、**`partial`**、**`@wraps`**。
> 3. 掌握现代 Python (3.10+) **类型注解**，让代码自带清晰说明书并享受 IDE 静态纠错。
> 4. **收尾验收**：结合 [Day 1 的 `yield` 传送带](day01_comprehensions_and_generators.md)，写出流式统计**百万行 CSV 点击日志**的高活用户脚本。

---

## 一、`collections`：统计与分组的两块黄金积木

想象你在经营一座游乐园，手里有 **100 万张门票**（点击日志），需要统计谁玩得最多、都在哪几天来过。

### 1. `Counter` —— 自动画“正”字的记分牌

普通字典 `dict` 在计数时很啰嗦（必须先判断 `if key not in d: d[key] = 0`）。
`Counter` 天生就是为了**“数数”**而生的：没见过的人自动从 `0` 开始，还能一键求 Top-N 排行榜！

```python
from collections import Counter

clicks = Counter()
for user in ["小明", "小红", "小明", "小刚", "小明"]:
    clicks[user] += 1            # 不用 if 判断，直接 +1！

print(clicks["小明"])            # 3
print(clicks["大雄"])            # 0（不存在就返回 0，不会报错，也不会污染字典）
print(clicks.most_common(2))     # [('小明', 3), ('小红', 1)]  底层用堆求 Top-N

# 还支持直接相加合并两天的统计结果
day1 = Counter(u1=5, u2=2)
day2 = Counter(u1=3, u3=4)
total = day1 + day2              # Counter({'u1': 8, 'u3': 4, 'u2': 2})
```

> [!TIP]
> 只要在做**“统计每个元素出现了多少次”**或**“求 Top-N”**，无脑用 `Counter`。

### 2. `defaultdict` —— 自动弹出空抽屉的魔法柜子

如果你想记录**每个用户都在“哪几天”活跃过**（用 `set` 去重），普通字典每次都得先检查这个用户有没有抽屉；而 `defaultdict(set)` 只要你一喊名字，没有抽屉就**自动变出一个空集合 `set()`**！

```python
from collections import defaultdict

# 括号里填“工厂函数”：set / list / int / Counter 都可以
active_days = defaultdict(set)

active_days["小明"].add("2026-12-01")  # 自动变出空 set，并塞进日期
active_days["小明"].add("2026-12-01")  # set 自动去重
active_days["小明"].add("2026-12-02")

print(len(active_days["小明"]))        # 2（说明小明活跃了 2 天）
```

> [!WARNING]
> **只读查询别用 `[]`！**
> 如果你只是想查一下不存在的 `"大雄"` 而写了 `active_days["大雄"]`，它会真的在字典里插入 `"大雄": set()`，导致字典无端变大、浪费内存。
> **只看不改时，请用 `active_days.get("大雄")` 或 `"大雄" in active_days`！**

---

## 二、`functools`：3 件超好用的偷懒与提速神器

### 1. `@lru_cache` —— 记答案的小抄本
日志里经常有大量重复输入（比如同一秒有几千次点击，时间戳字符串完全一样）。
给纯函数贴上 `@lru_cache(maxsize=...)`，算过一次就记在小抄本上，下次遇到一模一样的输入**直接抄答案**！

```python
from functools import lru_cache

@lru_cache(maxsize=10_000)
def get_day(timestamp: str) -> str:
    return timestamp[:10]   # "2026-12-12T15:30:00Z" -> "2026-12-12"
```
> 处理大日志时**一定要设置 `maxsize` 上限**，不要用无上限的 `@cache`，避免内存无限增长。

### 2. `partial` —— 预设参数快捷键
把固定参数提前“锁死”，造出一个极简的新函数：

```python
from functools import partial

open_csv = partial(open, mode="r", encoding="utf-8", newline="")
```

### 3. `@wraps` —— 写装饰器时保留原函数元数据
写装饰器（比如自动计时器）时，必须给内层函数贴上 `@wraps(func)`，否则原函数的 `__name__` 和 `__doc__` 会被外层 `wrapper` 覆盖掉。

---

## 三、现代 Python 类型注解 (Type Hints)

推荐直接使用 **Python 3.10+** 的现代简洁写法：

| 常见场景 | 现代写法 (3.10+) | 白话解释 |
| :--- | :--- | :--- |
| 基础变量 | `age: int = 18` / `name: str = "小明"` | 整数 / 字符串 |
| 内置容器 | `list[str]`、`dict[str, int]`、`set[str]` | 装满文字的列表、键为文字值为整数的字典 |
| 可选/多类型 | `str \| None`、`str \| Path` | 可能是文字，也可能是空的 (`None`) |
| **生成器返回值** | `Iterator[Ticket]`（来自 `collections.abc`） | 表示这个函数是 `yield` **传送带**，逐个吐出 `Ticket` |
| **函数入参接流** | `Iterable[Ticket]`（来自 `collections.abc`） | 表示“**只要能 `for` 循环的都行**”（列表、传送带皆可） |
| 结构化数据 | `NamedTuple` / `@dataclass(slots=True)` | 既有清晰字段提示，又比普通 `dict` 省内存 |

> [!TIP]
> **类型注解黄金法则**：**入参尽量宽**（用 `Iterable` 接收各种流或列表），**返回值尽量准**（生成器返回 `Iterator`，具体结果返回 `list`/`dict`/`NamedTuple`）。

---

## 四、收尾验收实战：百万行 CSV 点击日志流式统计

```text
[clicks_1m.csv (100万行)]
         │  ① yield 传送带 (read_tickets) —— 每次内存里只拿 1 张门票
         ▼
    [Ticket 对象]
         │  ② @lru_cache 小抄本 (get_day) —— 极速截出日期，命中率 99.9%+
         ▼
    [单遍流式扫描]
         │  ③ Counter 记分牌 + defaultdict 魔法柜子
         ▼
[输出：Top 5 高活用户 + 达标超级 VIP + 耗时与峰值内存报告]
```

完整可运行代码见：
- 生成 100 万行测试数据：[`01_streaming_log_pipeline/make_data.py`](../01_streaming_log_pipeline/make_data.py)
- 流式统计高活用户：[`01_streaming_log_pipeline/find_vip.py`](../01_streaming_log_pipeline/find_vip.py)

> [!TIP]
> **搜广推面试/工程进阶思考**：如果独立用户数高达 **5000 万**，连 `defaultdict[str, set[str]]` 本身也会占满内存怎么办？
> **解法（位图 Bitmask）**：把日期编号为 `0 ~ 10`，用**一个整数**代替 `set[str]`：
> - 某用户第 `d` 天来过：`active_mask[uid] |= (1 << d)`
> - 统计活跃天数：`active_mask[uid].bit_count()`（Python 3.10+）
> - 内存占用直接压缩 **10 倍以上**！

---

## 五、官方文档速查（中文）

- `collections`：https://docs.python.org/zh-cn/3/library/collections.html
- `functools`：https://docs.python.org/zh-cn/3/library/functools.html
- `typing`：https://docs.python.org/zh-cn/3/library/typing.html
- `collections.abc`：https://docs.python.org/zh-cn/3/library/collections.abc.html

---
上一篇：[Day 1：列表/字典推导式与生成器 yield 流式日志处理](day01_comprehensions_and_generators.md) | 下一篇：[Day 3：NumPy 核心——内存布局、切片视图、广播机制与轴向聚合](day03_numpy_memory_broadcasting_axis.md)
