"""共享 pytest fixtures。

设计目标：
- 完全无需 MySQL / Docker / 任何外部服务；直接用 FastAPI TestClient 在进程内驱动应用。
- 测试数据隔离：每个用例前后对内存 seed 做深拷贝快照并还原，避免用例间互相污染。
- 不修改任何生产代码；所有测试专用辅助（哈希、JWT、角色头）都放在测试侧。
"""

from __future__ import annotations

import copy
import hashlib
import importlib

import pytest
from fastapi.testclient import TestClient


# --------------------------------------------------------------------------- #
# 应用与客户端
# --------------------------------------------------------------------------- #
@pytest.fixture(scope="session")
def app():
    """导入并返回 FastAPI 应用实例。

    延迟导入，确保 pytest 的 pythonpath 已就绪。
    """
    module = importlib.import_module("src.main")
    return module.app


@pytest.fixture()
def client(app, _seed_isolation):
    """每个用例一个 TestClient；依赖 _seed_isolation 以保证数据隔离。"""
    with TestClient(app) as c:
        yield c


# --------------------------------------------------------------------------- #
# 测试数据隔离：快照 / 还原内存 seed
# --------------------------------------------------------------------------- #
@pytest.fixture()
def _seed_isolation():
    """在用例执行前后对内存 seed 做深拷贝快照并还原。

    仓储层直接返回 `src.seed.seed` 中的对象，若某个用例（尤其是写操作契约测试）
    修改了 seed，会污染后续用例。此 fixture 通过深拷贝快照 + 还原实现隔离。
    """
    seed_module = importlib.import_module("src.seed")
    snapshot = copy.deepcopy(seed_module.seed)
    try:
        yield seed_module.seed
    finally:
        # 原地还原：既恢复内容，也保持其它模块持有的引用有效
        seed_module.seed.clear()
        seed_module.seed.update(copy.deepcopy(snapshot))


@pytest.fixture()
def seed(_seed_isolation):
    """暴露隔离后的 seed 供用例读取/断言。"""
    return _seed_isolation


# --------------------------------------------------------------------------- #
# SHA-256 辅助
# --------------------------------------------------------------------------- #
@pytest.fixture()
def sha256_of():
    """返回一个函数：对 bytes/str 计算标准 SHA-256 十六进制摘要。"""

    def _hash(data) -> str:
        if isinstance(data, str):
            data = data.encode("utf-8")
        return hashlib.sha256(data).hexdigest()

    return _hash


@pytest.fixture()
def evidence_file(tmp_path):
    """在临时目录创建一份证据文件，返回 (路径, 内容bytes, sha256)。

    用于“哈希未变化 / 文件被篡改 / 文件缺失”场景，全部落在 tmp_path，随用例清理。
    """
    content = b"electronic evidence payload v1\n" + b"x" * 128
    path = tmp_path / "evidence.bin"
    path.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    return path, content, digest


# --------------------------------------------------------------------------- #
# JWT / RBAC 辅助
# --------------------------------------------------------------------------- #
# 测试专用密钥；生产实现应从配置读取自己的密钥，这里仅用于构造/校验测试用 token。
JWT_SECRET = "test-secret-key-for-contract-tests"
JWT_ALG = "HS256"


@pytest.fixture()
def make_token():
    """返回一个函数，生成带指定 role/sub 的 HS256 JWT。"""
    from jose import jwt

    def _make(role: str = "admin", sub: str = "1", **extra) -> str:
        payload = {"sub": sub, "role": role, **extra}
        return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)

    return _make


@pytest.fixture()
def auth_headers(make_token):
    """返回一个函数，生成携带 Bearer token 与 x-role 头的请求头。

    同时提供 Authorization 与 x-role：
    - x-role 对应当前 stub auth 中间件读取的头；
    - Authorization 对应目标契约中应校验的 JWT。
    """

    def _headers(role: str = "admin", sub: str = "1"):
        return {
            "Authorization": f"Bearer {make_token(role=role, sub=sub)}",
            "x-role": role,
        }

    return _headers
