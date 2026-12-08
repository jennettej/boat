# Setup (macOS/Linux):
# python3 -m venv .venv
# .venv/bin/python -m pip install fastapi==0.141.1 uvicorn==0.52.1

# Start server:
# .venv/bin/python server.py

# data showcase in terminal:
# sqlite3 -readonly -header -column data/boat.sqlite3 "SELECT passenger, party_size, total, created_at FROM bookings; SELECT passenger, seat, price FROM tickets;"


from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
import sqlite3
import sys
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


ROOT = Path(__file__).resolve().parent

sys.path.insert(0, str(ROOT / "main_py"))
from main_py.main import TicketSystem, ShoppingCart

WINDOW_PRICE = 11


class PurchaseRequest(BaseModel):
    passenger: str = Field(min_length=1, max_length=80)
    party_size: int = Field(ge=1, le=156, strict=True)
    seats: list[str] = Field(min_length=1, max_length=156)
    request_id: UUID


class BookingStore:
    """Persist completed sales and commit each whole booking together."""

    def __init__(self, database_path):
        self.database_path = Path(database_path)

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        with self.connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS bookings (
                    request_id TEXT PRIMARY KEY,
                    passenger TEXT NOT NULL,
                    party_size INTEGER NOT NULL,
                    total INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS tickets (
                    seat TEXT PRIMARY KEY,
                    price INTEGER NOT NULL,
                    request_id TEXT NOT NULL REFERENCES bookings(request_id)
                );
            """)

            columns = connection.execute(
                "PRAGMA table_info(tickets)"
            ).fetchall()

            if "passenger" not in [column["name"] for column in columns]:
                connection.execute(
                    "ALTER TABLE tickets ADD COLUMN passenger TEXT NOT NULL DEFAULT ''"
                )

                connection.execute("""
                    UPDATE tickets
                    SET passenger = (
                        SELECT bookings.passenger
                        FROM bookings
                        WHERE bookings.request_id = tickets.request_id
                    )
                """)

    def load_system(self, connection):
        system = TicketSystem()
        system.pricing.window_price = WINDOW_PRICE
        tickets = connection.execute("SELECT seat, price FROM tickets ORDER BY seat").fetchall()
        system.boat.sold_seats = [ticket["seat"] for ticket in tickets]
        system.sales.total_revenue = sum(ticket["price"] for ticket in tickets)
        return system

    def sales_summary(self, system):
        """Expose the team's sales data in the format expected by the website."""
        seats_sold = len(system.boat.sold_seats)
        total_seats = system.boat.total_seats
        minimum_sales = (total_seats + 1) // 2
        return {
            "seats_sold": seats_sold,
            "total_seats": total_seats,
            "percentage_sold": seats_sold / total_seats * 100,
            "total_revenue": system.sales.total_revenue,
            "minimum_sales": minimum_sales,
            "tour_proceeds": seats_sold >= minimum_sales,
        }

    def snapshot(self, connection):
        system = self.load_system(connection)
        boat = system.boat
        summary = self.sales_summary(system)
        seats = []
        for row in boat.rows:
            for number in range(1, boat.seats_per_row + 1):
                seat = row + str(number)
                seats.append({
                    "id": seat,
                    "price": system.pricing.calculate_price(seat),
                    "sold": seat in boat.sold_seats,
                    "window": number in (1, boat.seats_per_row),
                })
        return {
            "config": {
                "rows": boat.rows,
                "seats_per_row": boat.seats_per_row,
                "capacity": boat.total_seats,
                "minimum_sales": summary["minimum_sales"],
                "window_price": system.pricing.window_price,
                "standard_price": system.pricing.base_price,
            },
            "seats": seats,
            "overview": summary,
        }

    def state(self):
        with self.connect() as connection:
            return self.snapshot(connection)

    def complete_purchase(self, purchase):
        passenger = purchase.passenger.strip()
        if not passenger:
            raise HTTPException(422, detail={"message": "Enter a passenger name."})
        selected = [seat.strip().upper() for seat in purchase.seats]
        if len(selected) != purchase.party_size:
            raise HTTPException(422, detail={"message": "Choose one seat for each passenger."})
        if len(set(selected)) != len(selected):
            raise HTTPException(422, detail={"message": "A seat can appear only once in a booking."})
        request_id = str(purchase.request_id)

        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            previous = connection.execute(
                "SELECT * FROM bookings WHERE request_id = ?", (request_id,)
            ).fetchone()
            if previous:
                tickets = connection.execute(
                    "SELECT seat FROM tickets WHERE request_id = ? ORDER BY seat", (request_id,)
                ).fetchall()
                previous_seats = [ticket["seat"] for ticket in tickets]
                if previous["passenger"] != passenger or set(previous_seats) != set(selected):
                    raise HTTPException(409, detail={"message": "This booking request was already used for different tickets."})
                receipt = {
                    "name": passenger, "seats": previous_seats,
                    "total": previous["total"], "request_id": request_id,
                }
                return {"receipt": receipt, **self.snapshot(connection)}

            system = self.load_system(connection)
            cart = ShoppingCart()
            conflicts = [seat for seat in selected if seat in system.boat.sold_seats]
            if conflicts:
                raise HTTPException(409, detail={
                    "message": "Some selected seats have already been sold. Choose available seats again.",
                    "conflicting_seats": conflicts,
                })
            for seat in selected:
                if not system.selection.validate_seat(seat, cart):
                    raise HTTPException(422, detail={"message": "Choose a valid seat from A1 to Z6."})
                price = system.pricing.calculate_price(seat)
                cart.add_ticket(seat, price)

            system.sales.complete_purchase(cart)
            connection.execute(
                "INSERT INTO bookings (request_id, passenger, party_size, total) VALUES (?, ?, ?, ?)",
                (request_id, passenger, purchase.party_size, cart.cart_total),
            )
            connection.executemany(
                "INSERT INTO tickets (seat, price, request_id, passenger) VALUES (?, ?, ?, ?)",
                [
                    (seat, system.pricing.calculate_price(seat), request_id, passenger)
                    for seat in cart.cart
                ],
            )
            receipt = {
                "name": passenger, "seats": cart.cart.copy(),
                "total": cart.cart_total, "request_id": request_id,
            }
            result = {"receipt": receipt, **self.snapshot(connection)}
        return result


def create_app(database_path=None):
    store = BookingStore(database_path or ROOT / "data" / "boat.sqlite3")

    @asynccontextmanager
    async def lifespan(app):
        store.initialize()
        yield

    app = FastAPI(title="BOAT booking API", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        return JSONResponse(status_code=422, content={"detail": {"message": "Check the passenger name, party size, selected seats and booking request."}})

    @app.get("/api/state")
    def get_state():
        return store.state()

    @app.get("/api/seats")
    def get_seats():
        snapshot = store.state()
        return {"config": snapshot["config"], "seats": snapshot["seats"]}

    @app.get("/api/overview")
    def get_overview():
        return store.state()["overview"]

    @app.post("/api/purchase")
    def buy_tickets(purchase: PurchaseRequest):
        return store.complete_purchase(purchase)

    app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="website")
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    print("BOAT is available at http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
