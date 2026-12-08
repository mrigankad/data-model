-- Course enrolment schema. Money is integer minor units. All instants are timestamptz.

CREATE TABLE accounts (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email        text NOT NULL UNIQUE,
    display_name text NOT NULL,
    status       text NOT NULL CHECK (status IN ('active', 'suspended', 'closed')),
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now(),
    deleted_at   timestamptz
);

CREATE TABLE courses (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug              text NOT NULL UNIQUE,
    title             text NOT NULL,
    price_minor       bigint NOT NULL CHECK (price_minor >= 0),
    currency          char(3) NOT NULL,
    created_at        timestamptz NOT NULL DEFAULT now(),
    updated_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE enrolments (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id  uuid NOT NULL REFERENCES accounts (id) ON DELETE RESTRICT,
    course_id   uuid NOT NULL REFERENCES courses (id) ON DELETE RESTRICT,
    state       text NOT NULL CHECK (state IN ('requested', 'paid', 'active', 'completed', 'withdrawn')),
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now(),
    deleted_at  timestamptz
);

CREATE INDEX enrolments_course_id_idx ON enrolments (course_id);
CREATE INDEX enrolments_account_state_idx ON enrolments (account_id, state);

-- One live enrolment per account and course. Soft-deleted rows do not count.
CREATE UNIQUE INDEX enrolments_live_unique ON enrolments (account_id, course_id) WHERE deleted_at IS NULL;

CREATE TABLE enrolment_events (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    enrolment_id  uuid NOT NULL,
    from_state    text,
    to_state      text NOT NULL,
    actor_id      uuid REFERENCES accounts (id) ON DELETE SET NULL,
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT enrolment_events_enrolment_fk FOREIGN KEY (enrolment_id) REFERENCES enrolments (id) ON DELETE CASCADE
);

CREATE INDEX enrolment_events_enrolment_id_idx ON enrolment_events (enrolment_id, created_at);
CREATE INDEX enrolment_events_actor_id_idx ON enrolment_events (actor_id);
