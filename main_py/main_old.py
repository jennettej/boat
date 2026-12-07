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


class TicketPricing:
    """Calculates ticket prices based on seat location."""

    def __init__(self):
        self.window_price = 12
        self.base_price = 10

    def calculate_price(self, seat):
        """Return the price of a ticket based on its seat number."""

        seat_number = seat[1]

        # Seats 1 and 6 are window seats.
        if seat_number == "1" or seat_number == "6":
            return self.window_price

        # All other seats cost the base price.
        else:
            return self.base_price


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


class SeatSelection:
    """Validates seats and allows customers to select multiple seats."""

    def __init__(self, boat, pricing):
        self.boat = boat
        self.pricing = pricing

    def validate_seat(self, seat, cart):
        """Check if a seat is valid, available, and not in the cart."""

        # Check that the seat contains one letter and one number.
        if len(seat) != 2:
            print("Invalid seat selection.")
            return False

        row = seat[0]
        seat_number = seat[1]

        # Check that the row and seat number exist.
        if row not in self.boat.rows or seat_number not in "123456":
            print("Invalid seat. Choose rows A-Z and seats 1-6.")
            return False

        # Prevent customers from selecting a sold seat.
        if seat in self.boat.sold_seats:
            print("This seat has already been sold.")
            return False

        # Prevent customers from selecting the same seat twice.
        if seat in cart.cart:
            print("This seat is already in your cart.")
            return False

        return True

    def select_seats(self, cart):
        """Allow customers to select multiple seats until DONE."""

        while True:
            cart.display_cart()

            seat = input(
                "Enter a seat (Example: A1), or DONE to finish: "
            ).upper().strip()

            # Stop selecting seats and move to checkout.
            if seat == "DONE":
                break

            # Check whether the selected seat is valid.
            if not self.validate_seat(seat, cart):
                continue

            # Calculate the seat price.
            price = self.pricing.calculate_price(seat)

            # Add the seat and price to the cart.
            cart.add_ticket(seat, price)


class Sales:
    """Tracks completed purchases, revenue, and tour requirements."""

    def __init__(self, boat):
        self.boat = boat
        self.total_revenue = 0

    def complete_purchase(self, cart):
        """Mark cart seats as sold and update total revenue."""

        for seat in cart.cart:
            self.boat.sold_seats.append(seat)

        self.total_revenue += cart.cart_total

        print("Purchase completed!")

    def display_sales(self):
        """Display sales statistics and determine if the tour proceeds."""

        seats_sold = len(self.boat.sold_seats)

        # Calculate the percentage of the boat that has been sold.
        percentage_sold = seats_sold / self.boat.total_seats * 100

        print("\n--- Sales Summary ---")
        print(f"Seats sold: {seats_sold}")
        print(f"Percentage sold: {percentage_sold:.2f}%")
        print(f"Total revenue: ${self.total_revenue}")

        # The tour proceeds when at least 50% of seats are sold.
        if percentage_sold >= 50:
            print("The boat tour will proceed!")
        else:
            print("The boat tour will not proceed unless more tickets are sold.")


class BoatTicketSystem:
    """Connects the classes and runs the ticket purchasing system."""

    def __init__(self):
        # Create the objects needed for the ticket system.
        self.boat = Boat()
        self.pricing = TicketPricing()
        self.sales = Sales(self.boat)
        self.selection = SeatSelection(self.boat, self.pricing)
        self.cart = ShoppingCart()

    def run(self):
        """Run the purchasing process for multiple customers."""

        while True:
            # Display boat seating information.
            self.boat.display_info()

            # Create a new cart for each customer.
            self.cart = ShoppingCart()

            # Allow the customer to select multiple seats.
            self.selection.select_seats(self.cart)

            # Display the cart before checkout.
            self.cart.display_cart()

            # Allow the customer to purchase or cancel.
            if len(self.cart.cart) > 0:
                decision = input(
                    "Enter BUY to purchase or CANCEL to empty cart: "
                ).upper().strip()

                if decision == "BUY":
                    self.sales.complete_purchase(self.cart)

                else:
                    self.cart.empty_cart()
                    print("Purchase canceled. Cart emptied.")

            else:
                print("No tickets were selected.")

            # Display updated sales information.
            self.sales.display_sales()

            # Ask whether another customer will use the system.
            another_customer = input(
                "\nServe another customer? (YES/NO): "
            ).upper().strip()

            if another_customer != "YES":
                break


def main():
    """Create and run the boat ticket purchasing system."""

    system = BoatTicketSystem()
    system.run()


# Run the main function.
if __name__ == "__main__":
    main()
