import unittest

import requests
import responses

from dnsimple.extra import return_list_of
from dnsimple.response import Response, Pagination
from dnsimple.struct import Whoami, Domain, ZoneRecord
from tests.helpers import DNSimpleMockResponse


class ResponseTest(unittest.TestCase):
    @responses.activate
    def setUp(self) -> None:
        responses.add(DNSimpleMockResponse(method=responses.GET,
                                           url='https://api.sandbox.dnsimple.com/v2/whoami',
                                           fixture_name='whoami/success-user'))

        self.http_response = requests.get('https://api.sandbox.dnsimple.com/v2/whoami')
        self.dnsimple_response = Response(self.http_response, Whoami)

    def test_contains_the_response_object(self):
        self.assertIsInstance(self.dnsimple_response.data, Whoami)

    def test_contains_the_http_response(self):
        self.assertEqual(self.http_response, self.dnsimple_response.http_response)

    def test_contains_the_http_headers(self):
        self.assertEqual(self.http_response.headers, self.dnsimple_response.headers)

    def test_contains_the_rate_limit(self):
        self.assertEqual(4000, self.dnsimple_response.rate_limit)

    def test_contains_the_rate_limit_remaining(self):
        self.assertEqual(3991, self.dnsimple_response.rate_limit_remaining)

    def test_contains_the_rate_limit_reset(self):
        self.assertEqual(1450451976, self.dnsimple_response.rate_limit_reset)

    @responses.activate
    def test_contains_a_pagination_object(self):
        responses.add(DNSimpleMockResponse(method=responses.GET,
                                           url='https://api.sandbox.dnsimple.com/v2/1010/domains',
                                           fixture_name='listDomains/success'))
        http_response = requests.get('https://api.sandbox.dnsimple.com/v2/1010/domains')
        dnsimple_response = Response(http_response, Domain)
        pagination = Pagination({'current_page': 1, 'per_page': 30, 'total_entries': 2, 'total_pages': 1})

        self.assertEqual(pagination.current_page, dnsimple_response.pagination.current_page)
        self.assertEqual(pagination.per_page, dnsimple_response.pagination.per_page)
        self.assertEqual(pagination.total_entries, dnsimple_response.pagination.total_entries)
        self.assertEqual(pagination.total_pages, dnsimple_response.pagination.total_pages)

    @responses.activate
    def test_keeps_its_own_state_after_another_response(self):
        responses.add(DNSimpleMockResponse(method=responses.GET,
                                           url='https://api.sandbox.dnsimple.com/v2/1010/domains/1',
                                           fixture_name='getDomain/success'))
        Response(requests.get('https://api.sandbox.dnsimple.com/v2/1010/domains/1'), Domain)

        self.assertIsInstance(self.dnsimple_response.data, Whoami)
        self.assertEqual(self.http_response, self.dnsimple_response.http_response)
        self.assertEqual(self.http_response.headers, self.dnsimple_response.headers)
        self.assertEqual(4000, self.dnsimple_response.rate_limit)
        self.assertEqual(3991, self.dnsimple_response.rate_limit_remaining)
        self.assertEqual(1450451976, self.dnsimple_response.rate_limit_reset)

    @responses.activate
    def test_has_no_pagination_when_the_response_is_empty(self):
        responses.add(DNSimpleMockResponse(method=responses.GET,
                                           url='https://api.sandbox.dnsimple.com/v2/1010/domains',
                                           fixture_name='listDomains/success'))
        responses.add(DNSimpleMockResponse(method=responses.DELETE,
                                           url='https://api.sandbox.dnsimple.com/v2/1010/zones/example.com/records/5',
                                           fixture_name='deleteZoneRecord/success'))
        list_response = Response(requests.get('https://api.sandbox.dnsimple.com/v2/1010/domains'), Domain)
        empty_response = Response(requests.delete('https://api.sandbox.dnsimple.com/v2/1010/zones/example.com/records/5'))

        self.assertIsNone(empty_response.pagination)
        self.assertEqual(2, list_response.pagination.total_entries)

    @responses.activate
    def test_list_keeps_its_data_and_pagination_after_other_responses(self):
        responses.add(DNSimpleMockResponse(method=responses.GET,
                                           url='https://api.sandbox.dnsimple.com/v2/1010/domains',
                                           fixture_name='listDomains/success'))
        responses.add(DNSimpleMockResponse(method=responses.GET,
                                           url='https://api.sandbox.dnsimple.com/v2/1010/zones/example.com/records',
                                           fixture_name='listZoneRecords/success'))
        responses.add(DNSimpleMockResponse(method=responses.GET,
                                           url='https://api.sandbox.dnsimple.com/v2/1010/domains/1',
                                           fixture_name='getDomain/success'))
        list_response = Response(requests.get('https://api.sandbox.dnsimple.com/v2/1010/domains'), Domain)
        Response(requests.get('https://api.sandbox.dnsimple.com/v2/1010/zones/example.com/records'), ZoneRecord)
        single_response = Response(requests.get('https://api.sandbox.dnsimple.com/v2/1010/domains/1'), Domain)

        self.assertEqual([181984, 181985], [domain.id for domain in list_response.data])
        self.assertEqual(2, list_response.pagination.total_entries)
        self.assertIsNone(single_response.pagination)


if __name__ == '__main__':
    unittest.main()
