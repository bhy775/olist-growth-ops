select
    case
        when late_days <= 0 then 'on_time_or_early'
        when late_days <= 3 then '1-3 days late'
        when late_days <= 7 then '4-7 days late'
        when late_days <= 14 then '8-14 days late'
        else '15+ days late'
    end as delivery_bucket,
    case
        when late_days <= 0 then 1
        when late_days <= 3 then 2
        when late_days <= 7 then 3
        when late_days <= 14 then 4
        else 5
    end as bucket_order,
    count(*) as orders,
    avg(review_score) as avg_review,
    avg(case when review_score <= 2 then 1.0 else 0.0 end) as low_review_rate,
    avg(late_days) as avg_late_days
from {{ ref('fact_orders') }}
where is_delivered and review_score is not null and late_days is not null
group by all

