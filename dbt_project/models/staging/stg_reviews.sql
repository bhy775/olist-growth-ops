with ranked as (
    select
        cast(review_id as varchar) as review_id,
        cast(order_id as varchar) as order_id,
        cast(review_score as integer) as review_score,
        cast(review_creation_date as timestamp) as review_created_at,
        cast(review_answer_timestamp as timestamp) as review_answered_at,
        row_number() over (
            partition by order_id
            order by review_answer_timestamp desc nulls last, review_creation_date desc nulls last
        ) as review_rank
    from {{ source('olist_raw', 'reviews') }}
)
select
    review_id,
    order_id,
    review_score,
    review_created_at,
    review_answered_at
from ranked
where review_rank = 1

