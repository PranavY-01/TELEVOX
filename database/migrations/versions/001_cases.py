from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
create table operators(login text primary key check(login=lower(login)), password_hash text not null, role text not null check(role in ('viewer','analyst')));
create table sessions(token text primary key, login text references operators not null, created timestamptz default now(), touched timestamptz default now());
create table events(id uuid primary key, run text not null, source text not null, upstream text not null, occurred timestamptz not null, ingested timestamptz default now(), payload jsonb not null, unique(run,source,upstream));
create table incidents(id uuid primary key, run text not null, host text not null, rule text not null, priority text not null, assessment jsonb not null, state text not null default 'open' check(state in ('open','investigating','monitoring','resolved')), revision int not null default 1, created timestamptz default now());
create index incident_queue on incidents(priority,created);
create table evidence(incident uuid references incidents,event uuid references events,primary key(incident,event));
create table audit(id bigint generated always as identity primary key, recorded timestamptz not null default now(), actor text not null, incident uuid references incidents, message text not null, request uuid unique not null);
create table inbox(incident uuid primary key references incidents, created timestamptz default now());
grant select on incidents,events,evidence,audit,inbox to reviewer,analyst_app;
grant select on operators to analyst_app;
grant select,insert,update,delete on sessions to analyst_app;
grant update(state,revision) on incidents to analyst_app;
grant insert on audit to analyst_app,audit_writer;

""")


def downgrade():
    raise RuntimeError("Forward-only. Restore a separate instance.")
