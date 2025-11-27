from flask import Blueprint, jsonify
import logging  # logging 모듈 임포트
from services.data_service import get_access_token, get_current_data
from services.db_service import insert_data_to_db

data_blueprint = Blueprint('data', __name__)

@data_blueprint.route('/api/data', methods=['GET'])
def fetch_and_display_data():
    access_token = get_access_token()
    if not access_token:
        return jsonify({"error": "Failed to fetch access token"}), 500

    data = get_current_data(access_token)
    if not data:
        return jsonify({"error": "Failed to fetch current data"}), 500

    return jsonify(data), 200

def periodic_task():
    logging.info("Executing periodic task...")
    access_token = get_access_token()
    if not access_token:
        logging.error("Failed to fetch access token.")
        return

    data = get_current_data(access_token)
    if not data:
        logging.error("Failed to fetch current data.")
        return

    if insert_data_to_db(data):
        logging.info(f"Data successfully saved to database: {data}")
    else:
        logging.error("Failed to save data to database.")

