"""End-to-end HTTP behaviour against a local server: retries, timeouts, error mapping."""

import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from flespi_gateway import Device, FlespiAPIError, FlespiConnectionError, FlespiError

TOKEN = 'b' * 64
DEVICE_ID = 42


class _Server:
    """Serves a scripted list of (status, body, headers, delay) responses."""

    def __init__(self):
        self.script = []
        self.requests = []
        server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                server.requests.append(self.path)
                status, body, headers, delay = server.script.pop(0) if server.script else (200, {'result': []}, {}, 0)
                if delay:
                    time.sleep(delay)
                payload = body.encode() if isinstance(body, str) else json.dumps(body).encode()
                try:
                    self.send_response(status)
                    for key, value in headers.items():
                        self.send_header(key, value)
                    self.send_header('Content-Length', str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self, *args):
                pass

        self.httpd = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.httpd.server_address[1]}'
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class TestHTTPBehaviour(unittest.TestCase):
    def setUp(self):
        self.server = _Server()
        self.addCleanup(self.server.stop)

    def device(self, **kwargs):
        kwargs.setdefault('backoff_factor', 0)
        return Device(DEVICE_ID, TOKEN, base_url=self.server.url, **kwargs)

    def test_retries_server_errors_then_succeeds(self):
        self.server.script = [(503, {}, {}, 0), (502, {}, {}, 0), (200, {'result': [{'id': DEVICE_ID}]}, {}, 0)]
        with self.device(retries=3) as device:
            self.assertEqual(device.get_telemetry(), {'result': [{'id': DEVICE_ID}]})
        self.assertEqual(len(self.server.requests), 3)

    def test_retries_rate_limit_and_honours_retry_after(self):
        self.server.script = [(429, {'errors': ['slow down']}, {'Retry-After': '1'}, 0), (200, {'result': []}, {}, 0)]
        started = time.monotonic()
        with self.device(retries=2) as device:
            device.get_connections()
        self.assertGreaterEqual(time.monotonic() - started, 0.9)
        self.assertEqual(len(self.server.requests), 2)

    def test_raises_after_retries_exhausted(self):
        self.server.script = [(503, 'maintenance', {}, 0)] * 3
        with self.device(retries=2) as device, self.assertRaises(FlespiAPIError) as ctx:
            device.get_telemetry()
        self.assertEqual(ctx.exception.status_code, 503)
        self.assertIn('maintenance', ctx.exception.reason)
        self.assertEqual(len(self.server.requests), 3)

    def test_auth_errors_are_not_retried(self):
        self.server.script = [(401, {'errors': [{'reason': 'invalid or expired access token'}]}, {}, 0)]
        with self.device(retries=3) as device, self.assertRaises(FlespiAPIError) as ctx:
            device.get_settings()
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertIn('expired', ctx.exception.reason)
        self.assertEqual(len(self.server.requests), 1)

    def test_every_method_raises_instead_of_returning_none(self):
        calls = {
            'get_devices': lambda d: d.get_devices(),
            'get_messages': lambda d: d.get_messages(data={'from': 1, 'to': 2}),
            'get_telemetry': lambda d: d.get_telemetry(),
            'get_connections': lambda d: d.get_connections(),
            'get_logs': lambda d: d.get_logs(),
            'get_packets': lambda d: d.get_packets(),
            'get_settings': lambda d: d.get_settings(),
        }
        with self.device(retries=0) as device:
            for name, call in calls.items():
                self.server.script = [(403, {'errors': ['forbidden']}, {}, 0)]
                with self.subTest(method=name), self.assertRaises(FlespiError):
                    call(device)

    def test_read_timeout_raises_connection_error(self):
        self.server.script = [(200, {'result': []}, {}, 2)]
        with self.device(retries=0, timeout=0.3) as device, self.assertRaises(FlespiConnectionError):
            device.get_telemetry()

    def test_non_json_body_raises(self):
        self.server.script = [(200, '<html>proxy</html>', {}, 0)]
        with self.device(retries=0) as device, self.assertRaises(FlespiAPIError):
            device.get_telemetry()

    def test_logs_default_to_last_24_hours(self):
        with self.device() as device:
            before = time.time()
            device.get_logs(count=5)
        query = parse_qs(urlparse(self.server.requests[0]).query)
        data = json.loads(query['data'][0])
        self.assertEqual(data['count'], 5)
        self.assertAlmostEqual(data['to'] - data['from'], 86400, delta=1)
        self.assertGreaterEqual(data['to'], before)

    def test_logs_explicit_window_and_packets_path(self):
        with self.device() as device:
            device.get_logs(from_ts=100, to_ts=200)
            device.get_packets(from_ts=300, to_ts=400)
        logs, packets = (urlparse(p) for p in self.server.requests)
        self.assertEqual(logs.path, f'/gw/devices/{DEVICE_ID}/logs')
        self.assertEqual(json.loads(parse_qs(logs.query)['data'][0]), {'from': 100, 'to': 200})
        self.assertEqual(packets.path, f'/gw/devices/{DEVICE_ID}/packets')

    def test_settings_by_name(self):
        with self.device() as device:
            device.get_settings()
            device.get_settings(names=['obd.mileage', 'apn'])
        self.assertEqual(
            [urlparse(p).path for p in self.server.requests],
            [f'/gw/devices/{DEVICE_ID}/settings/all', f'/gw/devices/{DEVICE_ID}/settings/obd.mileage,apn'],
        )


class TestUtils(unittest.TestCase):
    def test_round_trip_without_pytz(self):
        from flespi_gateway.utils import convert_human_ts, convert_unix_ts

        self.assertEqual(convert_human_ts('2021-01-02 10:00:00'), 1609578000)
        self.assertEqual(convert_unix_ts(1609578000), '2021-01-02 10:00:00')
        self.assertEqual(convert_unix_ts(1609578000, timezone='UTC'), '2021-01-02 09:00:00')


if __name__ == '__main__':
    unittest.main()
