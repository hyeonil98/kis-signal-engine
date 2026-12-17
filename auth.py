import json
import logging
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
import requests

from common_utils import log_config

load_dotenv()

class AuthMonitor:
    def __init__(self):
        self.id = os.getenv("LOGIN_ID")
        self.appkey = os.getenv("APP_KEY")
        self.secretkey = os.getenv("SECRET_KEY")
        self.account = os.getenv("ACCOUNT_NUMBER")
        self.token_path = Path(__file__).parent / f"{datetime.now().strftime('%Y%m%d')}_token.json"
        self.token_pub_url = os.getenv("API_URL") + "/oauth2/tokenP"

    def _progress(self):
        self.__check_token()

    def __check_token(self):
        if self.token_path.exists():
            with open(self.token_path, "r") as f:
                token = json.load(f)
                logging.info(f"Token loaded from {self.token_path}")
        else:
            self.__pub_token()
            logging.info(f"Token loaded from {self.token_path}")

    def __pub_token(self):
        body = self.__get_pub_token_body()
        response = requests.post(url=self.token_pub_url, json=body)
        with open(self.token_path, "w") as f:
            json.dump(response.json(), f)


    def __get_pub_token_body(self):
        return {
            "grant_type": "client_credentials",
            "appkey": self.appkey,
            "appsecret": self.secretkey,
        }

log_config.config()
authMonitor = AuthMonitor()
authMonitor._progress()