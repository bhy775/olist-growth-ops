select
    category,
    count(distinct order_id) as orders,
    sum(item_revenue) as revenue,
    avg(review_score) as avg_review,
    avg(case when is_late then 1.0 else 0.0 end) as late_rate
from {{ ref('fact_order_items') }}
where is_delivered
group by category

