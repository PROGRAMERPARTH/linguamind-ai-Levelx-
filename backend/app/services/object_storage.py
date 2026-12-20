import boto3
from botocore.config import Config
from app.core.config import get_settings


def _client():
    settings = get_settings()
    if not settings.object_storage_bucket:
        return None
    client = boto3.client(
        "s3",
        endpoint_url=settings.object_storage_endpoint_url,
        region_name=settings.object_storage_region,
        aws_access_key_id=settings.object_storage_access_key_id,
        aws_secret_access_key=settings.object_storage_secret_access_key,
        config=Config(signature_version="s3v4"),
    )
    return client, settings.object_storage_bucket


def store_document_object(user_id: str, document_id: str, content: bytes, content_type: str) -> str | None:
    configured = _client()
    if configured is None:
        return None
    client, bucket = configured
    key = f"linguamind/{user_id}/{document_id}/source"
    client.put_object(Bucket=bucket, Key=key, Body=content, ContentType=content_type)
    return key


def delete_document_object(storage_key: str) -> None:
    configured = _client()
    if configured is None:
        raise RuntimeError("Object storage is no longer configured")
    client, bucket = configured
    client.delete_object(Bucket=bucket, Key=storage_key)
