WITH valid_payments AS (
    SELECT order_id, SUM(amount_cents) AS paid_cents
    FROM payments
    WHERE state = $payment_state
    GROUP BY order_id
)
SELECT CAST(DATE_TRUNC('week', o.order_date) AS DATE) AS week_start,
       COUNT(*) AS orders,
       COUNT(DISTINCT o.buyer_id) AS weekly_buyers,
       COALESCE(SUM(p.paid_cents), 0) AS paid_cents
FROM orders AS o
LEFT JOIN valid_payments AS p ON o.order_id = p.order_id
WHERE o.status = $order_status
  AND o.order_date >= CAST($start AS DATE) AND o.order_date < CAST($end AS DATE)
GROUP BY week_start
ORDER BY week_start
