select
    oi.order_id,
    oi.order_item_id,
    oi.product_id,
    oi.seller_id,
    p.category,
    o.customer_unique_id,
    o.customer_state,
    o.purchase_date,
    o.purchase_month,
    o.order_status,
    o.is_delivered,
    o.review_score,
    o.is_late,
    oi.price,
    oi.freight_value,
    oi.price + oi.freight_value as item_revenue
from {{ ref('stg_order_items') }} as oi
left join {{ ref('fact_orders') }} as o using (order_id)
left join {{ ref('stg_products') }} as p using (product_id)

