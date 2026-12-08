from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserOut(BaseModel):
    id: str
    email: str
    created_at: datetime
    model_config = {"from_attributes": True}

class ConversationCreate(BaseModel):
    title: str = Field(default="新会话", min_length=1, max_length=200)

class ConversationOut(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    created_at: datetime
    model_config = {"from_attributes": True}

class ChatIn(BaseModel):
    content: str = Field(min_length=1, max_length=20000)

class TaskCreate(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)

class TaskOut(BaseModel):
    id: str
    status: str
    result: dict | None
    error: str | None
    created_at: datetime
    model_config = {"from_attributes": True}

class KnowledgeIn(BaseModel):
    source_name: str = Field(max_length=255)
    content: str = Field(min_length=1, max_length=20000)

class KnowledgeSearchIn(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    limit: int = Field(default=5, ge=1, le=20)
