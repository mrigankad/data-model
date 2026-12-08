-- Quick draft, not reviewed.

CREATE TABLE Customer (
    customer_id   integer,
    fullName      varchar(120),
    email         varchar(200),
    created       timestamp
);

CREATE TABLE orders (
    id            bigint,
    customerId    integer REFERENCES Customer (customer_id),
    price         float,
    total_amount  double precision,
    status        varchar(20),
    created_at    timestamp
);

CREATE TABLE order_lines (
    order_id      bigint REFERENCES orders (id),
    sku           varchar(40) NOT NULL,
    quantity      integer NOT NULL,
    created_at    timestamp NOT NULL
);

CREATE TABLE payment (
    id            bigint PRIMARY KEY,
    order_id      bigint REFERENCES orders (id) ON DELETE CASCADE,
    paid_at       timestamp,
    created_at    timestamp NOT NULL,
    updated_at    timestamp NOT NULL
);
