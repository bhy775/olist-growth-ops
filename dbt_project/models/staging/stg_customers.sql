select
    cast(customer_id as varchar) as customer_id,
    cast(customer_unique_id as varchar) as customer_unique_id,
    cast(customer_zip_code_prefix as varchar) as zip_code_prefix,
    cast(customer_city as varchar) as city,
    upper(cast(customer_state as varchar)) as state
from {{ source('olist_raw', 'customers') }}

