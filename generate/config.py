class Config:
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://your_username:your_password@localhost/forecast_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = 'your_secret_key'

# API 서버 및 사용자 정보
BIGTORAGE_API_URL = "http://bigtorage.iptime.org:1101"
USER_ID = "iotplus_naju_ai"
USER_PASSWORD = "1234"

# DB 설정
DB_CONFIG = {
    "host": "localhost",
    "user": "your_username",
    "password": "your_password",
    "database": "forecast_db"
}
