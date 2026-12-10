# Synthetic e-commerce orders

`orders.csv` contains one row per order in a single category. All dates from April 1 through June 30, 2025 are covered in the store's business calendar. The currency is USD. The records are synthetic.

| Column | Definition |
| --- | --- |
| `order_id` | Unique order identifier |
| `order_date` | Order date in the store's business calendar |
| `category` | Order's product category |
| `order_status` | `paid` or `cancelled` |
| `quantity` | Number of units in the order |
| `unit_price_cents` | List price per unit, in cents |
| `discount_cents` | Total discount for the order, in cents |

GMV in this example is the sum of `quantity × unit_price_cents − discount_cents` over paid orders. Order volume is the number of distinct paid orders. Average order value (AOV) is GMV divided by paid order volume. Refunds, shipping charges and costs are outside this dataset.
