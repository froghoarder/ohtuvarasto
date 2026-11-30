"""HTTP tests for the warehouse web interface."""

import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from web import create_server


class TestWarehouseWeb(unittest.TestCase):
    """Verify warehouse management through the web interface."""

    def setUp(self):
        """Start a fresh local server for each test."""
        self.server = create_server(port=0)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        """Stop the local server."""
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

    def post(self, path, values):
        """Submit a form and return its status and response body."""
        request = Request(
            self.url + path,
            data=urlencode(values).encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urlopen(request) as response:
            return response.status, response.read().decode("utf-8")

    def get_page(self):
        """Return the warehouse overview page."""
        with urlopen(self.url) as response:
            return response.read().decode("utf-8")

    def test_page_uses_external_template_and_stylesheet(self):
        """Serve the HTML page and its external stylesheet."""
        page = self.get_page()
        self.assertIn('<link rel="stylesheet" href="/style.css">', page)

        with urlopen(self.url + "/style.css") as response:
            stylesheet = response.read().decode("utf-8")

        self.assertEqual(response.headers.get_content_type(), "text/css")
        self.assertIn("gap: 1rem", stylesheet)
        self.assertIn("padding: 1.5rem", stylesheet)

    def test_create_and_list_warehouses(self):
        """List multiple warehouses and escape their names."""
        self.post("/warehouses", {"name": "<tuore>", "volume": "12.5"})
        self.post("/warehouses", {"name": "Kuiva", "volume": "3"})
        page = self.get_page()

        self.assertIn("&lt;tuore&gt;", page)
        self.assertIn("Kuiva", page)
        self.assertIn("<td>12.5</td>", page)
        self.assertIn("<td>3</td>", page)
        self.assertIn("Vapaata tilaa", page)

    def test_add_and_remove_stock(self):
        """Update the balance using the add and remove forms."""
        self.post("/warehouses", {"name": "Hedelmä", "volume": "10"})
        self.post("/warehouses/1/add", {"amount": "7"})
        self.post("/warehouses/1/remove", {"amount": "2"})

        page = self.get_page()
        self.assertEqual(page.count("<td>5</td>"), 2)

    def test_reject_invalid_stock_amount(self):
        """Reject a negative addition without changing the balance."""
        self.post("/warehouses", {"name": "Testi", "volume": "10"})
        with self.assertRaises(HTTPError) as error:
            self.post("/warehouses/1/add", {"amount": "-2"})

        self.assertEqual(error.exception.code, 400)
        page = self.get_page()
        self.assertIn("<td>0</td>", page)


if __name__ == "__main__":
    unittest.main()
