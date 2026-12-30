from collections import deque
from hashlib import sha256
from secrets import compare_digest, token_urlsafe
from threading import Lock
from time import monotonic
from typing import Literal
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .db import engine

app = FastAPI(title="TELEVOX • Replay")
db = engine()
prefix = "/api/v1"
attempts: deque[float] = deque()
lock = Lock()
hasher = PasswordHasher()
dummy = hasher.hash(token_urlsafe())


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


@app.middleware("http")
async def headers(request: Request, call_next):
    rid = str(uuid4())
    if (
        request.method not in ("GET", "HEAD")
        and request.headers.get("origin") != "http://127.0.0.1:5173"
    ):
        response = JSONResponse({"detail": "Origin refused"}, 403)
    else:
        response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff",
            "X-Request-ID": rid,
        }
    )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Invalid fields"}, 422)


@app.exception_handler(SQLAlchemyError)
async def unavailable(request, exc):
    return JSONResponse({"detail": "Database unavailable"}, 503)


@app.get("/health/live")
def live():
    return {"mode": "replay", "enforcement": False}


@app.get("/health/ready")
def ready():
    with db.connect() as c:
        c.execute(text("select id from incidents limit 1"))
    return live()


class Login(BaseModel):
    login: str = Field(max_length=64)
    password: str = Field(max_length=256)


def audit(c, actor, message, incident=None, key=None):
    c.execute(
        text(
            "insert into audit(actor,incident,message,request) values (:actor,:incident,:message,:key)"
        ),
        dict(actor=actor, message=message, incident=incident, key=key or uuid4()),
    )


@app.post(prefix + "/auth/login")
def login(body: Login, response: Response, request: Request):
    with lock:
        now = monotonic()
        while attempts and attempts[0] < now - 60:
            attempts.popleft()
        if len(attempts) >= 10:
            raise HTTPException(429, "Wait one minute")
        attempts.append(now)
    with db.begin() as c:
        row = (
            c.execute(
                text("select * from operators where login=:name"), dict(name=body.login)
            )
            .mappings()
            .first()
        )
        try:
            hasher.verify(row["password_hash"] if row else dummy, body.password)
        except VerifyMismatchError:
            row = None
        if row:
            token = token_urlsafe(32)
            c.execute(
                text("delete from sessions where token=:old"),
                dict(old=digest(request.cookies.get("tv", ""))),
            )
            c.execute(
                text("insert into sessions(token,login) values (:t,:l)"),
                dict(t=digest(token), l=row["login"]),
            )
            response.set_cookie(
                "tv", token, httponly=True, samesite="strict", max_age=28800
            )
            audit(c, body.login, "Signed in")
            return {"ok": True}
        audit(c, "anonymous", "Login refused")
    raise HTTPException(401, "Invalid login")


def current(request: Request):
    token = request.cookies.get("tv", "")
    with db.begin() as c:
        user = (
            c.execute(
                text("""update sessions s set touched=now() from operators o where s.login=o.login and token=:t
        and created>now()-interval '8 hours' and touched>now()-interval '30 minutes' returning o.login,o.role"""),
                dict(t=digest(token)),
            )
            .mappings()
            .first()
        )
        if not user:
            raise HTTPException(401, "Sign in")
        csrf = digest("csrf:" + token)
        if request.method != "GET" and not compare_digest(
            csrf, request.headers.get("x-csrf", "")
        ):
            raise HTTPException(403, "CSRF")
        return dict(user, csrf=csrf)


@app.get(prefix + "/auth/me")
def me(user=Depends(current)):
    return user


@app.post(prefix + "/auth/logout")
def logout(request: Request, response: Response, user=Depends(current)):
    with db.begin() as c:
        c.execute(
            text("delete from sessions where token=:t"),
            dict(t=digest(request.cookies["tv"])),
        )
        audit(c, user["login"], "Signed out")
    response.delete_cookie("tv")
    return {"ok": True}


@app.get(prefix + "/incidents")
def queue(
    user=Depends(current),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    with db.connect() as c:
        return [
            dict(r)
            for r in c.execute(
                text(
                    "select * from incidents order by created desc,id limit :n offset :o"
                ),
                dict(n=limit, o=offset),
            ).mappings()
        ]


@app.get(prefix + "/incidents/{case}")
def detail(case: UUID, user=Depends(current)):
    with db.connect() as c:
        row = (
            c.execute(text("select * from incidents where id=:id"), dict(id=case))
            .mappings()
            .first()
        )
        if not row:
            raise HTTPException(404, "Case missing")

        def rows(query):
            return [dict(r) for r in c.execute(text(query), dict(id=case)).mappings()]

        return dict(
            row,
            events=rows(
                "select e.* from events e join evidence l on l.event=e.id where incident=:id order by occurred,e.id"
            ),
            history=rows(
                "select recorded,actor,message from audit where incident=:id order by id"
            ),
        )


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    revision: int = Field(gt=0)
    state: Literal["investigating", "monitoring", "resolved"]
    reason: str = Field(min_length=5, max_length=500)


@app.patch(prefix + "/incidents/{case}")
def decide(
    case: UUID, body: Decision, idempotency_key: UUID = Header(), user=Depends(current)
):
    if user["role"] != "analyst":
        raise HTTPException(403, "Analyst required")
    with db.begin() as c:
        c.execute(
            text("select pg_advisory_xact_lock(hashtext(:key))"),
            dict(key=str(idempotency_key)),
        )
        message = f"v{body.revision} → {body.state} · {body.reason}"
        old = c.execute(
            text("select actor,incident,message from audit where request=:key"),
            dict(key=idempotency_key),
        ).first()
        if old:
            if tuple(old) != (user["login"], case, message):
                raise HTTPException(409, "Key conflict")
        else:
            changed = c.execute(
                text(
                    "update incidents set state=:state,revision=revision+1 where id=:id and revision=:rev and state!='resolved' returning id"
                ),
                dict(state=body.state, id=case, rev=body.revision),
            ).first()
            if not changed:
                raise HTTPException(409, "Refresh case")
            audit(c, user["login"], message, case, idempotency_key)
    return {"revision": body.revision + 1}
