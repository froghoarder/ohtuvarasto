"""Web interface for managing warehouse stock."""

from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from math import isfinite
from urllib.parse import parse_qs, urlsplit

from varasto import Varasto


class WarehouseApp:
    """Keep track of warehouses and their storage balances."""

    def __init__(self):
        self.warehouses = {}
        self.next_id = 1

    def create_warehouse(self, name, volume):
        """Create a named warehouse with the given positive volume."""
        name = name.strip()
        if not name or not isfinite(volume) or volume <= 0:
            raise ValueError("Anna nimi ja positiivinen tilavuus.")

        warehouse_id = self.next_id
        self.next_id += 1
        self.warehouses[warehouse_id] = (name, Varasto(volume))
        return warehouse_id

    def change_stock(self, warehouse_id, amount, add):
        """Add stock to or remove stock from an existing warehouse."""
        if warehouse_id not in self.warehouses:
            raise KeyError(warehouse_id)
        if not isfinite(amount) or amount <= 0:
            raise ValueError("Määrän täytyy olla positiivinen luku.")

        storage = self.warehouses[warehouse_id][1]
        if add:
            storage.lisaa_varastoon(amount)
        else:
            storage.ota_varastosta(amount)


def render_page(app, message=""):
    """Render the warehouse overview and its management forms."""
    rows = []
    for warehouse_id, (name, storage) in app.warehouses.items():
        safe_name = escape(name)
        rows.append(
            "<tr>"
            f"<td>{safe_name}</td>"
            f"<td>{storage.tilavuus:g}</td>"
            f"<td>{storage.saldo:g}</td>"
            f"<td>{storage.paljonko_mahtuu():g}</td>"
            "<td>"
            f'<form method="post" action="/warehouses/{warehouse_id}/add">'
            '<label>Lisää <input type="number" name="amount" min="0" '
            'step="any" required></label> '
            '<button type="submit">Lisää varastoon</button>'
            "</form>"
            f'<form method="post" action="/warehouses/{warehouse_id}/remove">'
            '<label>Ota <input type="number" name="amount" min="0" '
            'step="any" required></label> '
            '<button type="submit">Ota varastosta</button>'
            "</form>"
            "</td>"
            "</tr>"
        )

    status = f"<p>{escape(message)}</p>" if message else ""
    return (
        "<!doctype html><html lang=\"fi\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" "
        'content="width=device-width, initial-scale=1">'
        "<title>Varastot</title></head><body>"
        "<h1>Varastot</h1>"
        f"{status}"
        "<form method=\"post\" action=\"/warehouses\">"
        "<label>Varaston nimi "
        '<input type="text" name="name" required></label> '
        "<label>Tilavuus "
        '<input type="number" name="volume" min="0" step="any" '
        'required></label> '
        '<button type="submit">Luo varasto</button>'
        "</form>"
        "<table><thead><tr><th>Nimi</th><th>Tilavuus</th><th>Saldo</th>"
        "<th>Vapaata tilaa</th><th>Varaston hallinta</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
        "</body></html>"
    )


class WarehouseRequestHandler(BaseHTTPRequestHandler):
    """Handle warehouse pages and form submissions."""

    def do_GET(self):  # pylint: disable=invalid-name
        """Show the warehouse overview."""
        if urlsplit(self.path).path != "/":
            self.send_error(404)
            return
        self._send_page()

    def do_POST(self):  # pylint: disable=invalid-name
        """Process warehouse creation and stock changes."""
        try:
            self._handle_post()
        except KeyError:
            self.send_error(404)
        except (UnicodeDecodeError, ValueError):
            self._send_page("Tarkista lomakkeen tiedot.", status=400)

    def _handle_post(self):
        """Read a submitted form, apply it, and display the result."""
        form = self._read_form()
        if form is None:
            return
        message = self._process_form(form)
        if message is not None:
            self._send_page(message)

    def _read_form(self):
        """Read and decode the submitted form fields."""
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > 10000:
            self.send_error(413)
            return None
        body = self.rfile.read(length).decode("utf-8")
        return parse_qs(body, keep_blank_values=True)

    def _process_form(self, form):
        """Apply a valid form to the warehouse collection."""
        path = urlsplit(self.path).path
        if path == "/warehouses":
            self.server.app.create_warehouse(
                self._value(form, "name"),
                float(self._value(form, "volume")),
            )
            return "Varasto luotu."
        return self._process_stock_form(path, form)

    def _process_stock_form(self, path, form):
        """Apply a stock change addressed to a warehouse."""
        parts = path.strip("/").split("/")
        if (
            len(parts) != 3
            or parts[0] != "warehouses"
            or parts[2] not in ("add", "remove")
        ):
            self.send_error(404)
            return None
        self.server.app.change_stock(
            int(parts[1]),
            float(self._value(form, "amount")),
            parts[2] == "add",
        )
        return "Varaston saldo päivitetty."

    @staticmethod
    def _value(form, name):
        """Return the first submitted value for a form field."""
        values = form.get(name, [""])
        return values[0]

    def _send_page(self, message="", status=200):
        """Send a rendered HTML page."""
        body = render_page(self.server.app, message).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)


def create_server(host="127.0.0.1", port=8000):
    """Create an HTTP server with a fresh warehouse collection."""
    server = HTTPServer((host, port), WarehouseRequestHandler)
    server.app = WarehouseApp()
    return server


def main():
    """Run the warehouse web application."""
    server = create_server()
    print("Varastot käytettävissä osoitteessa http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
