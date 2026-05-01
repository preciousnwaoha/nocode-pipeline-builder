

# items = [1,2,3,4,5]
# # print(range(len(items)))
# for i, item in enumerate(items):
#     print(i, item)
    
    
# for a, b in zip(xs, ys):
#     print(a, b)



# 3. Unpacking: a, *rest = ...    
# nums = [1, 2, 3, 4]
# first, second = nums[:2]
# head, *middle, tail = nums



# 4. pathlib
# from pathlib import Path

# p = Path("data") / "users.json"
# print(p.exists())
# print(p.read_text())



# # 5. collections
# # defaultdict
# from collections import defaultdict

# groups = defaultdict(list)
# groups["a"].append(1)
# print(groups, groups["b"])

# # Counter
# from collections import Counter

# counts = Counter("banana")
# print(counts["a"])

# # deque - Double-Ended Queue
# from collections import deque

# q = deque()
# q.append(1)
# q.appendleft(0)
# q.popleft()



# # 6. functools
# # lru_cache
# from functools import lru_cache

# @lru_cache(maxsize=None)
# def fib(n):
#     if n < 2:
#         return n
#     return fib(n - 1) + fib(n - 2)

# # partial
# from functools import partial

# int_base2 = partial(int, base=2)
# print(int_base2("1010"))

# # wraps
# from functools import wraps

# def deco(fn):
#     @wraps(fn)
#     def wrapper(*args, **kwargs):
#         return fn(*args, **kwargs)
#     return wrapper



# # 7. itertools
# from itertools import chain, islice, product, combinations, groupby

# list(chain([1, 2], [3, 4]))
# list(islice(range(100), 10))
# list(product([1, 2], ["a", "b"]))
# list(combinations([1, 2, 3], 2))



# # 8. contextlib
# with open("file.txt") as f:
#     data = f.read()

# # use for resource management, temporary state, cleanup logic.
# from contextlib import contextmanager
# # OR
# @contextmanager
# def managed():
#     print("setup")
#     try:
#         yield
#     finally:
#         print("cleanup")



# # 9. json, logging, typing
# # json (serialize/deserialize)
# import json

# obj = json.loads('{"a": 1}')
# text = json.dumps(obj)

# # logging (use this instead of print in real apps.)
# import logging

# logger = logging.getLogger(__name__)
# logger.info("Started")
# logger.exception("Failed")

# # typing
# def greet(name: str) -> str:
#     return f"Hi {name}"
# # list[str], dict[str, int], Optional[str], 
# # Union[int, str], Iterable[int], Callable[[int], str]
# from typing import Any



# # 10. asyncio (For concurrent I/O-heavy work.)
# import asyncio

# async def fetch():
#     await asyncio.sleep(1)
#     return 42

# async def main():
#     result = await fetch()
#     print(result)

# asyncio.run(main())



# # 11. dataclasses (for simple data objects.)
# from dataclasses import dataclass

# @dataclass
# class User:
#     name: str
#     age: int


# 12. enum (For named constants with meaning.)
# from enum import Enum

# class Status(Enum):
#     NEW = "new"
#     DONE = "done"