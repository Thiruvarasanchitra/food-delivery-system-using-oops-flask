class Food:
    def __init__(self, id, name, price, quantity=1):
        self.id = id
        self.name = name
        self.price = price
        self.quantity = quantity


class Cart:
    def __init__(self):
        self.items = []

    def add_item(self, food):
        for item in self.items:
            if item.id == food.id:
                item.quantity += food.quantity
                return
        self.items.append(food)

    def total_price(self):
        return sum(item.price * item.quantity for item in self.items)

    def clear(self):
        self.items = []