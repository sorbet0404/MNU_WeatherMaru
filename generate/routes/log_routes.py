from flask import Blueprint, jsonify
import mysql.connector
import logging
from config import DB_CONFIG

log_blueprint = Blueprint('logs', __name__)

@log_blueprint.route('/api/logs', methods=['GET'])
def logs():
    """
    Endpoint to display logs or check MySQL database status.
    """
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM real_time_data ORDER BY id DESC LIMIT 10;")
        rows = cursor.fetchall()

        # Convert rows to JSON format
        results = [
            {
                "id": row[0],
                "timestamp": row[1],
                "generation": row[2],
                "charging": row[3],
                "discharging": row[4],
                "reactive_power": row[5],
                "power_factor": row[6],
                "frequency": row[7],
                "rs_voltage": row[8],
                "ss_voltage": row[9],
                "load_amount": row[10]
            }
            for row in rows
        ]

        logging.info(f"Latest data from database: {results}")
        return jsonify(results), 200
    except mysql.connector.Error as err:
        logging.error(f"MySQL error: {err}")
        return jsonify({"error": "Failed to fetch logs from database"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
