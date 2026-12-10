select
    cast(p.product_id as varchar) as product_id,
    coalesce(
        cast(t.product_category_name_english as varchar),
        cast(p.product_category_name as varchar),
        'unknown'
    ) as category,
    cast(p.product_weight_g as integer) as product_weight_g
from {{ source('olist_raw', 'products') }} as p
left join raw.category_translation as t
    on p.product_category_name = t.product_category_name

