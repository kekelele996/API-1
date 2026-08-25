"""测试数据隔离验证。

验证 conftest 中的 _seed_isolation fixture 能在用例间正确快照/还原内存 seed，
从而保证写操作契约测试不会污染后续用例。这两个用例存在先后依赖关系，
按文件内顺序执行：前者篡改 seed，后者验证已被还原。
"""

import pytest

pytestmark = pytest.mark.existing


def test_mutation_is_visible_within_test(seed):
    seed["evidenceItem"].append({"id": 999, "title": "temp"})
    assert any(row["id"] == 999 for row in seed["evidenceItem"])


def test_mutation_does_not_leak_across_tests(seed):
    # 若隔离生效，上一个用例注入的 id=999 记录不应残留
    assert not any(row.get("id") == 999 for row in seed["evidenceItem"])
    # 原始种子数据仍为 3 条
    assert len(seed["evidenceItem"]) == 3
