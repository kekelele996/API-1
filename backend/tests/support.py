"""契约测试共用断言辅助。

目的：
- 让每个契约用例的失败都能 **独立定位**：当依赖的前置写操作接口尚未实现时，
  不再抛出难懂的 KeyError，而是给出明确断言信息（如“登记接口未实现：期望 201，实际 405”）。
- 统一“结构化错误响应”契约：错误体应包含 `code` 与非空 `message`，
  且 `code` 取自 src/constants/error_codes.py。
- 提供 SHA-256 十六进制格式校验，避免仅断言状态码的宽松判断。
"""

from __future__ import annotations

import re

# 直接复用生产常量，保证契约与代码定义一致
from src.constants.error_codes import ERROR_CODES

SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")


def is_sha256_hex(value) -> bool:
    return isinstance(value, str) and bool(SHA256_HEX.match(value))


def assert_created(resp, what: str) -> dict:
    """断言写操作返回 201 并携带带 id 的 JSON 记录，返回该记录。

    失败信息指明是哪个入口未按契约实现，便于独立定位。
    """
    assert resp.status_code == 201, (
        f"{what} 应返回 201，实际 {resp.status_code}；响应体={resp.text}"
    )
    body = resp.json()
    assert isinstance(body, dict), f"{what} 应返回对象，实际 {type(body).__name__}"
    assert "id" in body, f"{what} 返回体应包含 id，实际键={list(body)}"
    return body


def assert_ok(resp, what: str) -> dict:
    assert resp.status_code == 200, (
        f"{what} 应返回 200，实际 {resp.status_code}；响应体={resp.text}"
    )
    return resp.json()


def assert_structured_error(resp, expected_status: int, expected_code: str, what: str):
    """断言错误响应的状态码与结构：包含 `code`(等于期望错误码) 与非空 `message`。"""
    assert resp.status_code == expected_status, (
        f"{what} 应返回 {expected_status}，实际 {resp.status_code}；响应体={resp.text}"
    )
    body = resp.json()
    assert isinstance(body, dict), f"{what} 错误响应应为对象，实际={body!r}"
    assert body.get("code") == ERROR_CODES[expected_code], (
        f"{what} 错误码应为 {ERROR_CODES[expected_code]}，实际={body.get('code')!r}；体={body}"
    )
    assert isinstance(body.get("message"), str) and body["message"].strip(), (
        f"{what} 错误响应应含非空 message，实际={body.get('message')!r}"
    )


def assert_error_shape(resp, expected_status: int, what: str):
    """断言错误响应状态码，并要求结构化：含非空 `code` 与非空 `message`。

    用于 404/409 等无专属错误码常量的场景，仍强制结构化而非裸字符串/HTML。
    """
    assert resp.status_code == expected_status, (
        f"{what} 应返回 {expected_status}，实际 {resp.status_code}；响应体={resp.text}"
    )
    body = resp.json()
    assert isinstance(body, dict), f"{what} 错误响应应为对象，实际={body!r}"
    assert isinstance(body.get("code"), str) and body["code"].strip(), (
        f"{what} 错误响应应含非空 code，实际={body.get('code')!r}；体={body}"
    )
    assert isinstance(body.get("message"), str) and body["message"].strip(), (
        f"{what} 错误响应应含非空 message，实际={body.get('message')!r}"
    )
