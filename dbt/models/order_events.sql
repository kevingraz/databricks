{{ config(materialized='table', file_format='delta') }}

select *
from {{ source('bronze', 'order_events') }}
