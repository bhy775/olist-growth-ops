with payments as (
    select
        order_id,
        sum(payment_value) as order_value,
        max(installments) as max_installments,
        count(*) as payment_rows
    from {{ ref('stg_payments') }}
    group by order_id
),

items as (
    select
        order_id,
        sum(price) as product_value,
        sum(freight_value) as freight_value,
        count(*) as item_count
    from {{ ref('stg_order_items') }}
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    c.state as customer_state,
    c.city as customer_city,
    o.order_status,
    o.purchased_at,
    o.purchase_date,
    date_trunc('month', o.purchased_at)::date as purchase_month,
    year(o.purchased_at) as purchase_year,
    o.delivered_at,
    o.estimated_delivery_at,
    coalesce(p.order_value, 0) as order_value,
    coalesce(i.product_value, 0) as product_value,
    coalesce(i.freight_value, 0) as freight_value,
    coalesce(i.item_count, 0) as item_count,
    p.max_installments,
    p.payment_rows,
    r.review_score,
    o.order_status = 'delivered' as is_delivered,
    o.order_status not in ('canceled', 'unavailable') as is_valid_order,
    case
        when o.delivered_at is not null
        then date_diff('day', o.purchased_at, o.delivered_at)
    end as delivery_days,
    case
        when o.delivered_at is not null and o.estimated_delivery_at is not null
        then date_diff('day', o.estimated_delivery_at, o.delivered_at)
    end as late_days,
    case
        when o.delivered_at is null or o.estimated_delivery_at is null then null
        when o.delivered_at > o.estimated_delivery_at then true
        else false
    end as is_late
from {{ ref('stg_orders') }} as o
left join {{ ref('stg_customers') }} as c using (customer_id)
left join payments as p using (order_id)
left join items as i using (order_id)
left join {{ ref('stg_reviews') }} as r using (order_id)

