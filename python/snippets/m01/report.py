# report.py: summarize today's orders for store S01 (Chicago).
# Each value is the revenue of one order, in USD.
order_1 = 79.99
order_2 = 249.00
order_3 = 129.95
order_count = 3

total = order_1 + order_2 + order_3
average = total / order_count

print("Store S01 daily report")
print("Orders:", order_count)
print("Total revenue:", round(total, 2))
print("Average order:", round(average, 2))
