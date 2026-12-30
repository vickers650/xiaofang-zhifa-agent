from minio import Minio

minio_client = Minio("127.0.0.1:9000", access_key="admin", secret_key="password", secure=False)

def upload_file(file_data, file_name):
    # 确保 bucket 存在...
    minio_client.put_object("fire-bucket", file_name, file_data, length=-1, part_size=10*1024*1024)
    return f"http://127.0.0.1:9000/fire-bucket/{file_name}"