# check_discount.py: an assert guards a rule inside a pricing function.


def discounted_price(price, discount):
    assert 0 <= discount <= 1, f"discount must be a fraction, got {discount}"
    return round(price * (1 - discount), 2)


print(discounted_price(249.00, 0.1))
print(discounted_price(249.00, 10))  # a typo: 10 instead of 0.10
