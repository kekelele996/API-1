def create_preservation_record_dto(**overrides):
    row = {"id":1,"evidence_id":1,"action_type":"EMAIL","operator_id":1,"action_at":"2026-06-11T09:00:00Z","hash_before":"hash before 1","hash_after":"hash after 1","note":"note 1"}
    row.update(overrides)
    return row
