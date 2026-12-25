{{config(severity="warn")}}

SELECT
1
FROM
{{ref('silver_obt')}}
WHERE
    product_id IS NULL
OR
    employee_id IS NULL
OR
    store_id IS NULL
or
    order_id IS NULL
or
    order_item_id IS NULL
or
    customer_id IS NULL
    