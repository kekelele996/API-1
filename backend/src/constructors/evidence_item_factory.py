def create_evidence_item_dto(**overrides):
    row = {"id":1,"evidence_no":"evidence no 1","title":"title 1","evidence_type":"EMAIL","source_desc":"source desc 1","file_path":"file path 1","sha256_hash":"sha256 hash 1","owner_id":1,"status":"SEALED"}
    row.update(overrides)
    return row
