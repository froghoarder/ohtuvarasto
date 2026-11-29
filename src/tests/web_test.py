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
        self.server = create_server(port=0)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

    def post(self, path, values):
        request = Request(
            self.url + path,
            data=urlencode(values).encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urlopen(request) as response:
            return response.status, response.read().decode("utf-8")

    def test_create_and_list_warehouses(self):
        self.post("/warehouses", {"name": "<tuore>", "volume": "12.5"})
        with urlopen(self.url) as response:
            page = response.read().decode("utf-8")

        self.assertIn("&lt;tuore&gt;", page)
        self.assertIn("<td>12.5</td>", page)
        self.assertIn("<td>0</td>", page)
        self.assertIn("Vapaata tilaa", page)

    def test_add_and_remove_stock(self):
        self.post("/warehouses", {"name": "Hedelmä", "volume": "10"})
        self.post("/warehouses/1/add", {"amount": "7"})
        self.post("/warehouses/1/remove", {"amount": "2"})

        with urlopen(self.url) as response:
            page = response.read().decode("utf-8")

        self.assertIn("<td>5</td>", page)
        self.assertIn("<td>5</td>", page)

    def test_reject_invalid_stock_amount(self):
        self.post("/warehouses", {"name": "Testi", "volume": "10"})
        with self.assertRaises(HTTPError) as error:
            self.post("/warehouses/1/add", {"amount": "-2"})

        self.assertEqual(error.exception.code, 400)
        with urlopen(self.url) as response:
            page = response.read().decode("utf-8")
        self.assertIn("<td>0</td>", page)


if __name__ == "__main__":
    unittest.main()
