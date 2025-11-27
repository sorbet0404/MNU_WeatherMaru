import requests
import logging
from config import BIGTORAGE_API_URL, USER_ID, USER_PASSWORD

def get_access_token():
    url = f"{BIGTORAGE_API_URL}/ai/token"
    headers = {"Content-Type": "application/json"}
    body = {
        "user": {
            "userId": USER_ID,
            "userPassword": USER_PASSWORD
        }
    }

    try:
        response = requests.post(url, headers=headers, json=body)
        response.raise_for_status()
        token_data = response.json()
        return token_data["accessToken"]
    except requests.exceptions.RequestException as e:
        logging.error(f"Error fetching token: {e}")
        return None

def get_current_data(access_token):
    url = f"{BIGTORAGE_API_URL}/ai/data/current"
    headers = {
        "accessToken": access_token
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        response_data = response.json()
        logging.info(f"Data fetched successfully: {response_data}")
        return response_data
    except requests.exceptions.RequestException as e:
        logging.error(f"Error fetching data: {e}")
        return None

