CREATE TABLE customers (
    customer_id        text PRIMARY KEY,
    customer_unique_id text NOT NULL,
    customer_city      text NOT NULL,
    customer_state     text NOT NULL
);

CREATE TABLE orders (
    order_id                      text PRIMARY KEY,
    customer_id                   text NOT NULL REFERENCES customers (customer_id),
    order_status                  text NOT NULL,
    order_purchase_timestamp      timestamp NOT NULL,
    order_delivered_customer_date timestamp,
    order_estimated_delivery_date timestamp NOT NULL
);

CREATE TABLE order_items (
    order_id                      text NOT NULL REFERENCES orders (order_id),
    order_item_id                 integer NOT NULL,
    product_id                    text NOT NULL,
    price                         numeric(10,2) NOT NULL,
    freight_value                 numeric(10,2) NOT NULL,
    PRIMARY KEY                   (order_id, order_item_id)
);