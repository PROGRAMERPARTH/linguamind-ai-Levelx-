from app.services import object_storage


class FakeS3:
    def __init__(self):
        self.uploads: list[dict] = []
        self.deletions: list[dict] = []

    def put_object(self, **kwargs):
        self.uploads.append(kwargs)

    def delete_object(self, **kwargs):
        self.deletions.append(kwargs)


def test_s3_document_storage_upload_and_delete(monkeypatch):
    client = FakeS3()
    monkeypatch.setattr(object_storage, "_client", lambda: (client, "learning-documents"))

    key = object_storage.store_document_object("user-1", "document-1", b"notes", "text/plain")
    assert key == "linguamind/user-1/document-1/source"
    assert client.uploads == [{
        "Bucket": "learning-documents",
        "Key": key,
        "Body": b"notes",
        "ContentType": "text/plain",
    }]

    object_storage.delete_document_object(key)
    assert client.deletions == [{"Bucket": "learning-documents", "Key": key}]
