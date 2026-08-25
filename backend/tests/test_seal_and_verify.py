"""封存与哈希校验：POST /api/evidence/{id}/seal、/verify（契约见 ld-615.md）。

测试数据通过 evidence_factory 直接注入隔离 seed，不依赖登记接口，
每个场景可独立运行。
"""

import copy


def _get_evidence_row(client, evidence_id):
    rows = client.get("/api/evidence-item").json()
    return next((r for r in rows if r["id"] == evidence_id), None)


def test_seal_evidence_success(client, evidence_factory):
    ev = evidence_factory(status="DRAFT")
    resp = client.post(f"/api/evidence/{ev.row['id']}/seal")
    assert resp.status_code == 200, f"封存应成功，实际 {resp.status_code}"
    assert resp.json()["status"] == "SEALED"
    # 封存结果必须能在查询接口观察到
    assert _get_evidence_row(client, ev.row["id"])["status"] == "SEALED"


def test_seal_writes_exactly_one_preservation_record(client, evidence_factory):
    ev = evidence_factory(status="DRAFT")
    before = client.get("/api/preservation-record").json()
    resp = client.post(f"/api/evidence/{ev.row['id']}/seal")
    assert resp.status_code == 200
    after = client.get("/api/preservation-record").json()
    new_records = [r for r in after if r not in before]
    assert len(new_records) == 1, "一次封存必须且仅产生一条保全记录"
    rec = new_records[0]
    assert rec["evidence_id"] == ev.row["id"], "保全记录必须可关联到证据"
    assert rec["hash_after"], "封存记录必须包含 hash_after"


def test_seal_does_not_change_original_hash(client, evidence_factory):
    ev = evidence_factory(status="DRAFT")
    resp = client.post(f"/api/evidence/{ev.row['id']}/seal")
    assert resp.status_code == 200
    row = _get_evidence_row(client, ev.row["id"])
    assert row["sha256_hash"] == ev.digest, "封存不得改写原始 sha256"


def test_seal_duplicate_rejected(client, evidence_factory):
    """对已 SEALED 的证据再次封存属重复封存，必须拒绝且状态不被破坏。"""
    ev = evidence_factory(status="SEALED")
    resp = client.post(f"/api/evidence/{ev.row['id']}/seal")
    assert resp.status_code in (400, 409), (
        f"重复封存应被拒绝，实际 {resp.status_code}"
    )
    body = resp.json()
    assert "code" in body or "message" in body or "detail" in body, (
        "拒绝响应应包含结构化错误信息"
    )
    assert _get_evidence_row(client, ev.row["id"])["status"] == "SEALED"


def test_seal_nonexistent_evidence(client):
    resp = client.post("/api/evidence/999999/seal")
    assert resp.status_code == 404, f"封存不存在证据应 404，实际 {resp.status_code}"
    body = resp.json()
    assert "code" in body or "message" in body, (
        f"404 应返回结构化错误信息（code/message），实际 {body}"
    )


def test_verify_hash_unchanged(client, evidence_factory, seed_isolation):
    ev = evidence_factory(status="SEALED")
    records_before = copy.deepcopy(seed_isolation["preservationRecord"])
    resp = client.post(f"/api/evidence/{ev.row['id']}/verify")
    assert resp.status_code == 200, f"校验应成功，实际 {resp.status_code}"
    body = resp.json()
    assert body.get("match") is True or body.get("result") == "MATCH", (
        f"哈希未变化应判定一致，实际 {body}"
    )
    # 校验是只读操作：不得改写原始哈希
    row = _get_evidence_row(client, ev.row["id"])
    assert row["sha256_hash"] == ev.digest, "校验不得改写原始 sha256"
    # 不得篡改历史保全记录（允许新增校验记录，但历史记录必须原样保留）
    records_after = client.get("/api/preservation-record").json()
    for old in records_before:
        assert old in records_after, f"历史保全记录被篡改: {old}"


def test_verify_hash_tampered(client, evidence_factory):
    ev = evidence_factory(status="SEALED")
    # 篡改文件内容
    with open(ev.path, "wb") as f:
        f.write(ev.content + b" tampered")
    resp = client.post(f"/api/evidence/{ev.row['id']}/verify")
    assert resp.status_code == 200, f"校验应成功，实际 {resp.status_code}"
    body = resp.json()
    assert body.get("match") is False or body.get("result") in ("MISMATCH", "TAMPERED"), (
        f"文件被篡改应判定不一致，实际 {body}"
    )
    # 即使检测到篡改，也不得用篡改后的哈希覆盖原始登记哈希
    row = _get_evidence_row(client, ev.row["id"])
    assert row["sha256_hash"] == ev.digest, "校验不得用篡改后的哈希覆盖原始 sha256"


def test_verify_file_missing(client, evidence_factory):
    ev = evidence_factory(status="SEALED", missing_file=True)
    resp = client.post(f"/api/evidence/{ev.row['id']}/verify")
    if resp.status_code == 200:
        body = resp.json()
        assert body.get("match") is not True and body.get("result") != "MATCH", (
            "文件缺失时不得判定哈希一致"
        )
    else:
        assert resp.status_code in (400, 404, 409, 422, 500), (
            f"文件缺失应返回明确错误，实际 {resp.status_code}"
        )
        body = resp.json()
        # 必须是业务结构化错误（code/message），而非框架默认的路由 404 detail
        assert "code" in body or "message" in body, (
            f"文件缺失应返回结构化错误信息（code/message），实际 {body}"
        )
