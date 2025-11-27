import mysql.connector
import logging
from config import DB_CONFIG

def insert_data_to_db(data):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        logging.info("Connected to the database.")

        query = """
        INSERT INTO real_time_data (
            timestamp, generation, charging, discharging,
            reactive_power, power_factor, frequency,
            rs_voltage, ss_voltage, load_amount
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            data.get("localTime"),
            data["accumulated"].get("todayAccumulateEnergy"),
            data["accumulated"].get("todayAccumulateCharge"),
            data["accumulated"].get("todayAccumulateDischarge"),
            data["energy"].get("reactivePower", 0),
            data["pcs"].get("powerFactor", 0),
            data["pcs"].get("frequency", 0),
            data["meters"]["1"].get("voltagePhaseR", 0),
            data["meters"]["1"].get("voltagePhaseS", 0),
            data["energy"].get("load", 0)
        )

        logging.info(f"Preparing to execute query: {query} with values: {values}")
        cursor.execute(query, values)
        conn.commit()

        logging.info("Data successfully inserted into MySQL.")
        return True
    except mysql.connector.Error as err:
        logging.error(f"MySQL error: {err}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
