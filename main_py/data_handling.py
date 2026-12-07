class Boat:
    """Stores the boat's seating information and sold seats."""

    def __init__(self):
        self.rows = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        self.seats_per_row = 6
        self.total_seats = 26 * 6
        self.aisles_per_row = 2
        self.sold_seats = []

    def display_info(self):
        """Display the boat seating information."""

        print("\nWelcome to the Boat Ticket Purchasing System!")
        print("Available rows: A-Z (26 rows)")
        print("Seats per row: 6")
        print("Total capacity: 156 seats")
        print("Window seats (1 and 6): $12")
        print("All other seats: $10")

class ShoppingCart:
    """Stores selected seats and calculates the cart total."""

    def __init__(self):
        self.cart = []
        self.cart_total = 0

    def add_ticket(self, seat, price):
        """Add a seat to the cart and update the total."""

        self.cart.append(seat)
        self.cart_total += price

        print(f"Added seat: {seat}")
        print(f"Ticket price: ${price}")
        print(f"Updated total: ${self.cart_total}")

    def display_cart(self):
        """Display the seats currently selected and cart total."""

        print("\nCurrent cart:", self.cart)
        print(f"Current cart total: ${self.cart_total}")

    def empty_cart(self):
        """Remove all seats from the cart and reset the total."""

        self.cart = []
        self.cart_total = 0
