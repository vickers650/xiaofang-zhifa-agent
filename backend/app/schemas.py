# backend/app/schemas.py
from pydantic import BaseModel

# 1. 注册时接收的数据模型
class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "inspector" # 👈 默认是执法员，注册时可以指定大队长(captain)

# 2. 注册/获取用户信息时返回的数据模型
class UserResponse(BaseModel):
    id: str
    username: str
    role: str # 👈 加上 role
    class Config:
        from_attributes = True

# 3. 登录成功时返回的 Token 模型
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str # 👈 登录返回的 Token 里必须带上角色，前端才能判断权限