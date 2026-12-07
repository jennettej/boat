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
            raise ValueError("Invalid seat. Choose rows A-Z and seats 1-6")

        # Prevent customers from selecting a sold seat.
        if seat in self.boat.sold_seats:
            raise ValueError("This seat has already been sold.")

        # Prevent customers from selecting the same seat twice.
        if seat in cart.cart:
            raise ValueError("This seat is already in your cart.")

    def select_seats(self, cart):
        """Allow customers to select multiple seats until DONE"""

        while True:
            cart.display_cart()

            seat = input(
                "Enter a seat (Example: A1), or DONE to finish: "
            ).upper().strip()

            # Stop selecting seats and move to checkout.
            if seat == "DONE":
                break

            # Try to validate the seat; show the error and ask again if it fails.
            try:
                self.validate_seat(seat, cart)
            except ValueError as error:
                print(error)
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
