# debug_total.py: the average revenue of three order lines. It has a bug.
revenues = [224.1, 29.99, 179.0]


def average(values):
    breakpoint()  # pause here and open the debugger
    for value in values:
        total = 0.0
        total += value
    return total / len(values)


print("Average revenue:", round(average(revenues), 2))
