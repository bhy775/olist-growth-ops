select
    customer_state,
    count(*) as orders,
    sum(order_value) as revenue,
    avg(order_value) as average_order_value,
    avg(review_score) as avg_review,
    avg(case when is_late then 1.0 else 0.0 end) as late_rate,
    avg(late_days) as avg_late_days
from {{ ref('fact_orders') }}
where is_delivered
group by customer_state

