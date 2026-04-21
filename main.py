import secrets
import sqlite3

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings
from app.database import (
    create_todo,
    create_user,
    delete_todo,
    get_todo,
    get_user_by_username,
    init_db,
    list_todos,
    update_todo,
)
from app.schemas import (
    MessageResponse,
    RoleAssignRequest,
    Todo,
    TodoCreate,
    TodoUpdate,
    TokenResponse,
    User,
)
from app.security import (
    USER_ROLES,
    authenticate_user,
    basic_auth_user,
    basic_security,
    create_access_token,
    hash_password,
    require_roles,
)

settings = get_settings()
mode = settings.normalized_mode()

app = FastAPI(
    title='KR3 FastAPI Project',
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


def row_to_todo(row) -> Todo:
    return Todo(
        id=row['id'],
        title=row['title'],
        description=row['description'],
        completed=bool(row['completed']),
    )


@app.on_event('startup')
def startup_event() -> None:
    init_db()
    for username, password, role in [
        ('admin', 'admin123', 'admin'),
        ('guest', 'guest123', 'guest'),
    ]:
        if get_user_by_username(username) is None:
            create_user(username, hash_password(password))
        USER_ROLES[username] = role


@app.exception_handler(ValueError)
async def value_error_handler(_: Request, exc: ValueError):
    return JSONResponse(status_code=500, content={'detail': str(exc)})


@app.get('/', response_model=MessageResponse)
def root() -> MessageResponse:
    return MessageResponse(message='Service is running')


@app.post('/register', status_code=status.HTTP_201_CREATED)
@limiter.limit('1/minute')
def register(request: Request, user: User) -> MessageResponse:
    if get_user_by_username(user.username) is not None:
        raise HTTPException(status_code=409, detail='User already exists')
    try:
        create_user(user.username, hash_password(user.password))
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail='User already exists') from exc
    USER_ROLES[user.username] = 'user'
    return MessageResponse(message='New user created')


@app.get('/login', response_model=MessageResponse)
def basic_login(user=Depends(basic_auth_user)) -> MessageResponse:
    return MessageResponse(message=f'Welcome, {user.username}!')


@app.post('/login', response_model=TokenResponse)
@limiter.limit('5/minute')
def jwt_login(request: Request, user: User) -> TokenResponse:
    db_user = get_user_by_username(user.username)
    if db_user is None:
        raise HTTPException(status_code=404, detail='User not found')
    authenticated = authenticate_user(user.username, user.password)
    if not authenticated:
        raise HTTPException(status_code=401, detail='Authorization failed')
    role = USER_ROLES.get(user.username, 'user')
    access_token = create_access_token({'sub': user.username, 'role': role})
    return TokenResponse(access_token=access_token)


@app.get('/protected_resource', response_model=MessageResponse)
def protected_resource(current_user=Depends(require_roles('admin', 'user'))) -> MessageResponse:
    return MessageResponse(message=f'Access granted for {current_user["username"]}')


@app.get('/admin/resource', response_model=MessageResponse)
def admin_resource(current_user=Depends(require_roles('admin'))) -> MessageResponse:
    return MessageResponse(message=f'Admin CRUD access granted to {current_user["username"]}')


@app.get('/user/resource', response_model=MessageResponse)
def user_resource(current_user=Depends(require_roles('admin', 'user'))) -> MessageResponse:
    return MessageResponse(message=f'Read/update access granted to {current_user["username"]}')


@app.get('/guest/resource', response_model=MessageResponse)
def guest_resource(current_user=Depends(require_roles('admin', 'user', 'guest'))) -> MessageResponse:
    return MessageResponse(message=f'Read-only access granted to {current_user["username"]}')


@app.post('/roles/assign', response_model=MessageResponse)
def assign_role(
    payload: RoleAssignRequest,
    current_user=Depends(require_roles('admin')),
) -> MessageResponse:
    if get_user_by_username(payload.username) is None:
        raise HTTPException(status_code=404, detail='User not found')
    USER_ROLES[payload.username] = payload.role
    return MessageResponse(message=f'Role {payload.role} assigned to {payload.username}')


@app.post('/todos', response_model=Todo, status_code=status.HTTP_201_CREATED)
def create_todo_endpoint(
    payload: TodoCreate,
    current_user=Depends(require_roles('admin', 'user')),
) -> Todo:
    row = create_todo(payload.title, payload.description)
    return row_to_todo(row)


@app.get('/todos', response_model=list[Todo])
def list_todos_endpoint(current_user=Depends(require_roles('admin', 'user', 'guest'))) -> list[Todo]:
    return [row_to_todo(row) for row in list_todos()]


@app.get('/todos/{todo_id}', response_model=Todo)
def read_todo(todo_id: int, current_user=Depends(require_roles('admin', 'user', 'guest'))) -> Todo:
    row = get_todo(todo_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Todo not found')
    return row_to_todo(row)


@app.put('/todos/{todo_id}', response_model=Todo)
def update_todo_endpoint(
    todo_id: int,
    payload: TodoUpdate,
    current_user=Depends(require_roles('admin', 'user')),
) -> Todo:
    if get_todo(todo_id) is None:
        raise HTTPException(status_code=404, detail='Todo not found')
    row = update_todo(todo_id, payload.title, payload.description, payload.completed)
    return row_to_todo(row)


@app.delete('/todos/{todo_id}', response_model=MessageResponse)
def delete_todo_endpoint(todo_id: int, current_user=Depends(require_roles('admin'))) -> MessageResponse:
    deleted = delete_todo(todo_id)
    if not deleted:
        raise HTTPException(status_code=404, detail='Todo not found')
    return MessageResponse(message='Todo deleted successfully')



def docs_basic_auth(credentials: HTTPBasicCredentials = Depends(HTTPBasic())) -> str:
    correct_username = secrets.compare_digest(credentials.username, settings.docs_user)
    correct_password = secrets.compare_digest(credentials.password, settings.docs_password)
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=401,
            detail='Invalid docs credentials',
            headers={'WWW-Authenticate': 'Basic'},
        )
    return credentials.username


if mode == 'DEV':

    @app.get('/openapi.json', include_in_schema=False)
    def openapi_endpoint(_: str = Depends(docs_basic_auth)):
        return app.openapi()


    @app.get('/docs', include_in_schema=False)
    def overridden_swagger(_: str = Depends(docs_basic_auth)):
        return get_swagger_ui_html(openapi_url='/openapi.json', title=f'{app.title} - Docs')
