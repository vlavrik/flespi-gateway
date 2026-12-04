import unittest
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from flespi_gateway.gateway import Device


@unittest.skipUnless(
    os.environ.get('FLESPI_TOKEN') and os.environ.get('DEVICE'),
    'FLESPI_TOKEN and DEVICE env vars required for integration tests',
)
class TestDevice(unittest.TestCase):
    def setUp(self):
        flespi_token = os.environ['FLESPI_TOKEN']
        device_number = int(os.environ['DEVICE'])
        self.dv = Device(device_number=device_number, flespi_token=flespi_token)
        self.addCleanup(self.dv.close)

    def test_telemetry(self):
        telemetry = self.dv.get_telemetry()
        self.assertIsInstance(telemetry, dict)

    def test_logs(self):
        logs = self.dv.get_logs()
        self.assertIsInstance(logs, dict)


if __name__ == '__main__':
    unittest.main()
