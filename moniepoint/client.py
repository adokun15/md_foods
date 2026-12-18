import urllib.request
import urllib.error
import json

from config import MONIEPOINT_TOKEN

class MoniepointClient:
    def __init__(self, base_url):
        self.base_url = base_url

    def request(self, method, endpoint, data=None):
        url = self.base_url + endpoint

        headers = {
            "Authorization": f"Bearer {MONIEPOINT_TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        body = None

        if data is not None:
            body = json.dumps(data).encode("utf-8")

        request = urllib.request.Request(
            url=url,
            data=body,
            headers=headers,
            method=method
        )

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                response_body = response.read().decode("utf-8")

                return {
                    "status_code": response.status,
                    "data": json.loads(response_body) if response_body else None
                }

        except urllib.error.HTTPError as error:
            error_body = error.read().decode("utf-8")

            return {
                "status_code": error.code,
                "error": error_body
            }

        except urllib.error.URLError as error:
            return {
                "error": str(error.reason)
            }