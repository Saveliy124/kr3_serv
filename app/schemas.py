from typing import Literal
from pydantic import BaseModel, Field


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)


class User(UserBase):
    password: str = Field(..., min_length=4, max_length=128)


class UserInDB(UserBase):
    hashed_password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class MessageResponse(BaseModel):
    message: str


class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=1000)


class TodoUpdate(TodoCreate):
    completed: bool


class Todo(BaseModel):
    id: int
    title: str
    description: str
    completed: bool


class RoleAssignRequest(BaseModel):
    username: str
    role: Literal['admin', 'user', 'guest']
