# 自动化测试说明（pytest）

面向「电子证据链保全 API」的进程内自动化测试。**无需 MySQL、Docker 或任何外部服务**：
用例通过 FastAPI `TestClient` 在同一进程内直接驱动 `src.main.app`，数据源为内存 `src/seed.py`。

## 安装依赖

```bash
cd backend
python3.11 -m venv .venv          # 生产模型使用 int | float 语法，需 Python ≥ 3.10
.venv/bin/python -m pip install -r requirements.txt      # 生产依赖（含 fastapi/pydantic/python-jose）
.venv/bin/python -m pip install -r requirements-dev.txt  # 测试依赖（pytest/httpx）
```

## 运行

```bash
cd backend
.venv/bin/python -m pytest                # 全部用例
.venv/bin/python -m pytest -m existing     # 仅已实现行为（应全绿）
.venv/bin/python -m pytest -m contract     # 仅目标契约（脚手架下会失败）
```

## 用例分层

用例分为两类，通过 pytest marker 区分：

- `@pytest.mark.existing` —— 针对**当前已实现**的行为（`/health` 与 5 个 GET 列表接口的
  状态码、响应结构、id 唯一性、数据隔离）。预期全部通过。
- `@pytest.mark.contract` —— 针对**需求要求但生产代码尚未实现**的行为，按目标接口契约
  编写严格断言：登记后状态=DRAFT 且保存的哈希等于文件真实 SHA-256；封存迁移 DRAFT→SEALED
  并生成一条 hash_before/hash_after 保全记录；哈希校验区分 INTACT/TAMPERED/文件缺失且
  **不改写原始登记哈希**；交接仅允许 PENDING→ACCEPTED/REJECTED，终态再操作返回 409；
  JWT 缺失/伪造返回 401、角色越权返回 403；一次写操作**恰好**产生 1 条带 actor_id 与目标
  实体的审计事件；参数错误 / 无效 ID 返回结构化错误（含 `code`+`message`）。
  在当前脚手架上这些用例**会失败**，失败即如实暴露功能缺失——不使用 skip/xfail/mock 掩盖，
  也不降低断言强度。契约断言集中在 `tests/support.py`，失败信息指明具体缺失入口，可独立定位。

## 当前真实运行结果（脚手架现状）

| 命令 | 结果 |
|---|---|
| `pytest`（全部） | **22 passed / 35 failed**（共 57） |
| `pytest -m existing` | **20 passed**，全绿 |
| `pytest -m contract` | 2 passed / 35 failed |

contract 两项通过均为真实通过：`test_read_operation_creates_no_audit_event`（只读不产审计事件）、
`test_chain_query_does_not_mutate_records`（查询证据链不改动原始记录）。其余失败均指向未实现的
写接口 / 鉴权 / 审计 / 证据链聚合 / 结构化错误。

### 证据链契约（tests/test_evidence_chain_contract.py）

约定 `GET /api/evidence/{id}/chain` 聚合同一证据的保全记录与流转交接为统一事件时间线，
每个事件含 `kind`(PRESERVATION|TRANSFER)、`entity_id`、`evidence_id`、`event_at`；按 `event_at`
稳定升序；只返回目标证据事件（含 1 条无关记录做隔离验证）；不存在证据返回结构化 404；
查询为只读不改动原始记录。

## 测试数据隔离

`conftest.py` 的 `_seed_isolation` fixture 在每个用例前后对内存 `seed` 做深拷贝快照并原地
还原，确保写操作用例不会污染后续用例。

## 契约用例约定的接口（供后续实现参考）

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/evidence-item` | 登记证据，201，初始 status=DRAFT |
| GET | `/api/evidence-item/{id}` | 单条查询，404 表示不存在 |
| POST | `/api/evidence-item/{id}/seal` | 封存；重复封存返回 409 |
| POST | `/api/evidence-item/{id}/verify` | 重算 SHA-256 比对：INTACT / TAMPERED / 文件缺失 |
| POST | `/api/custody-transfer` | 发起交接，201，PENDING |
| POST | `/api/custody-transfer/{id}/confirm` | 确认，PENDING→ACCEPTED；非法转换 409 |
| POST | `/api/custody-transfer/{id}/reject` | 拒绝，PENDING→REJECTED |
