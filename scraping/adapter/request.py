import requests
from bs4 import BeautifulSoup
class Request:
    def __init__(self, url: str, headers: dict = None, cookies: dict = None, proxies: dict = None, timeout: int = 10, verify: bool = True):
        self.url = url
        self.headers = headers
        self.cookies = cookies
        self.proxies = proxies
        self.timeout = timeout
        self.verify = verify

    def get(self, url: str, headers: dict = None, cookies: dict = None, proxies: dict = None, timeout: int = 10, verify: bool = True):  
        response = requests.get(url, headers=headers, cookies=cookies, proxies=proxies, timeout=timeout, verify=verify)
        return response
    
    def parse_response(self, response: requests.Response):
        soup = BeautifulSoup(response.text, 'html.parser')
        return soup