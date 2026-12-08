from business_logic import SeatSelection
from business_logic import Sales
from business_logic import TicketPricing

from data_handling import Boat
from data_handling import ShoppingCart


class TicketSystem:
    """Runs the boat ticket purchasing system."""

    def __init__(self):
        self.boat = Boat()
        self.pricing = TicketPricing()
        self.sales = Sales(self.boat)
        self.selection = SeatSelection(self.boat, self.pricing)

    def run(self):
        """Runs the ticket purchasing process."""

        while True:
            self.boat.display_info()

            cart = ShoppingCart()

            while True:
                cart.display_cart()

                seat = input(
                    "Enter a seat (Example: A1), or DONE to finish: "
                ).upper().strip()

                if seat == "DONE":
                    break

                try:
                    self.selection.validate_seat(seat, cart)
                except ValueError as error:
                    print(error)
                    continue

                price = self.pricing.calculate_price(seat)
                cart.add_ticket(seat, price)

            cart.display_cart()

            if len(cart.cart) > 0:
                decision = input(
                    "Enter BUY to purchase or CANCEL to empty cart: "
                ).upper().strip()

                if decision == "BUY":
                    self.sales.complete_purchase(cart)
                else:
                    cart.empty_cart()
                    print("Purchase canceled. Cart emptied.")

            else:
                print("No tickets were selected.")

            self.sales.display_sales()

            another_customer = input(
                "\nWould you like to serve another customer? (YES/NO): "
            ).upper().strip()

            if another_customer != "YES":
                break


def main():
    """Starts the boat ticket purchasing system."""

    system = TicketSystem()
    system.run()


if __name__ == "__main__":
    main()
