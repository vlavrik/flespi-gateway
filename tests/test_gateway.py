import unittest
import os
from dotenv import load_dotenv
from flespi_gateway.gateway import Device

# Load environment variables from .env file
load_dotenv()

class TestDevice(unittest.TestCase):
    def setUp(self):
        FLESPI_TOKEN = os.environ.get('FLESPI_TOKEN', None)
        FLESPI_DEVICE_NUMBER = int(os.environ.get('DEVICE', None))
        self.dv = Device(device_number=FLESPI_DEVICE_NUMBER, flespi_token=FLESPI_TOKEN)

    def test_telemetry(self):
        telemetry = self.dv.get_telemetry()
        self.assertIsInstance(telemetry, dict)

    def test_logs(self):
        logs = self.dv.get_logs()
        self.assertIsInstance(logs, dict)

    def test_snapshots(self):
        snapshots = self.dv.get_snapshots()
        print(snapshots)
        self.assertIsInstance(snapshots, dict)


if __name__ == '__main__':
    unittest.main()
