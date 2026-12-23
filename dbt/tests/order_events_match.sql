-- EXCEPT ALL compares duplicate counts as well as values, including nulls.
with bronze_rows as (
    select * from {{ source('bronze', 'order_events') }}
),
silver_rows as (
    select * from {{ ref('order_events') }}
),
missing as (
    select * from bronze_rows except all select * from silver_rows
),
extra as (
    select * from silver_rows except all select * from bronze_rows
)
select 'missing in silver' as issue from missing
union all
select 'extra in silver' from extra
union all
select 'empty sample' where not exists (select 1 from bronze_rows)
union all
select 'column names, order or types differ'
where (select typeof(struct(*)) from bronze_rows limit 1)
   <> (select typeof(struct(*)) from silver_rows limit 1)
