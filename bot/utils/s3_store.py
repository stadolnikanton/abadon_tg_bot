import os
from contextlib import asynccontextmanager
import aioboto3

class S3Storage:
    def __init__(self):
        # Внутри сети Docker бот видит MinIO по имени сервиса
        self.endpoint_url = os.getenv("MINIO_ENDPOINT_URL", "http://minio:9000")
        self.aws_access_key_id = os.getenv("MINIO_ACCESS_KEY")
        self.aws_secret_access_key = os.getenv("MINIO_SECRET_KEY")
        self.bucket_name = os.getenv("MINIO_BUCKET_NAME", "audio-books")
        
        self.session = aioboto3.Session()

    @asynccontextmanager
    async def _get_client(self):
        async with self.session.client(
            "s3",
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.aws_access_key_id,
            aws_secret_access_key=self.aws_secret_access_key,
        ) as client:
            yield client

    async def init_bucket(self):
        async with self._get_client() as client:
            try:
                await client.head_bucket(Bucket=self.bucket_name)
            except Exception:
                await client.create_bucket(Bucket=self.bucket_name)

    async def get_presigned_url(self, file_key: str, expires_in: int = 3600) -> str:
        """Генерирует локальную ссылку (используется только если нет telegram_file_id)"""
        async with self._get_client() as client:
            return await client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': file_key},
                ExpiresIn=expires_in
            )
