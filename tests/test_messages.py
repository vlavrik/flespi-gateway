import json
import unittest
from unittest.mock import MagicMock, patch

from flespi_gateway.gateway import Device

TOKEN = 'a' * 64
DEVICE_ID = 549341


def _mock_response(payload, status_code=200):
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = payload
    return response


class TestGetMessages(unittest.TestCase):
    def setUp(self):
        self.device = Device(device_number=DEVICE_ID, flespi_token=TOKEN)

    @patch('flespi_gateway.gateway.requests.get')
    def test_passes_data_as_json_query_param(self, mock_get):
        mock_get.return_value = _mock_response({'result': []})

        self.device.get_messages(data={'from': 1000, 'to': 2000, 'count': 100})

        mock_get.assert_called_once()
        call_kwargs = mock_get.call_args
        self.assertEqual(
            call_kwargs[0][0],
            f'https://flespi.io/gw/devices/{DEVICE_ID}/messages',
        )
        self.assertEqual(
            call_kwargs[1]['params'],
            {'data': json.dumps({'from': 1000, 'to': 2000, 'count': 100})},
        )

    @patch('flespi_gateway.gateway.requests.get')
    def test_legacy_params_with_data_key(self, mock_get):
        mock_get.return_value = _mock_response({'result': []})
        params = {'data': '{"from":1,"to":2}'}

        self.device.get_messages(params=params)

        mock_get.assert_called_once()
        self.assertEqual(mock_get.call_args[1]['params'], params)

    @patch('flespi_gateway.gateway.requests.get')
    def test_returns_none_on_http_error(self, mock_get):
        mock_get.return_value = _mock_response({'errors': 'bad'}, status_code=400)

        result = self.device.get_messages(data={'from': 1, 'to': 2})

        self.assertIsNone(result)


class TestIterMessagesSince(unittest.TestCase):
    def setUp(self):
        self.device = Device(device_number=DEVICE_ID, flespi_token=TOKEN)

    @patch.object(Device, 'get_messages')
    def test_paginates_until_batch_smaller_than_count(self, mock_get_messages):
        mock_get_messages.side_effect = [
            {'result': [{'timestamp': 1000 + i} for i in range(1000)]},
            {'result': [{'timestamp': 2000 + i} for i in range(200)]},
        ]

        batches = list(self.device.iter_messages_since(from_ts=1000, to_ts=3000, count=1000))

        self.assertEqual(len(batches), 2)
        self.assertEqual(len(batches[0]), 1000)
        self.assertEqual(len(batches[1]), 200)
        self.assertEqual(mock_get_messages.call_count, 2)
        second_call_data = mock_get_messages.call_args_list[1][1]['data']
        self.assertEqual(second_call_data['from'], 1000 + 999 + 1e-6)
        self.assertEqual(second_call_data['to'], 3000)
        self.assertEqual(second_call_data['count'], 1000)

    @patch.object(Device, 'get_messages')
    def test_includes_fields_when_provided(self, mock_get_messages):
        mock_get_messages.return_value = {'result': [{'timestamp': 1000}]}

        list(self.device.iter_messages_since(
            from_ts=1000, to_ts=2000, count=500, fields='can.*,timestamp',
        ))

        mock_get_messages.assert_called_once_with(data={
            'from': 1000,
            'to': 2000,
            'count': 500,
            'fields': 'can.*,timestamp',
        })

    @patch.object(Device, 'get_messages')
    def test_stops_on_empty_result(self, mock_get_messages):
        mock_get_messages.return_value = {'result': []}

        batches = list(self.device.iter_messages_since(from_ts=1000, to_ts=2000))

        self.assertEqual(batches, [])


if __name__ == '__main__':
    unittest.main()
