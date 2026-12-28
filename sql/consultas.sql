SELECT order_status, count(*) AS total
FROM orders
GROUP BY order_status
ORDER BY total DESC;

SELECT
    count(*) AS total,
    count(*) FILTER (WHERE order_delivered_customer_date::date > order_estimated_delivery_date::date) AS atrasados,
    round(100.0 * count(*) FILTER (WHERE order_delivered_customer_date::date > order_estimated_delivery_date::date) / count(*), 1) AS porcentagem
FROM orders
WHERE order_delivered_customer_date IS NOT NULL;

-- faturamento = soma do price, sem frete, todos os status
SELECT c.customer_state, sum(ot.price) AS faturamento
FROM customers AS c
JOIN orders AS o on c.customer_id = o.customer_id
JOIN order_items AS ot on ot.order_id = o.order_id
GROUP BY c.customer_state
ORDER BY faturamento DESC
LIMIT 5;


