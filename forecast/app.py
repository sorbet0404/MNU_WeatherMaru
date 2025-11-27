from flask import Flask, request, jsonify, render_template
from db_config import db  # MySQL 연결 설정
from models import ForecastData  # 테이블 모델
import chromedriver_autoinstaller
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException
from datetime import datetime, timedelta
import pytz
import pandas as pd
from time import sleep
from apscheduler.schedulers.background import BackgroundScheduler  # 스케줄러 추가

app = Flask(__name__)

# MySQL 데이터베이스 설정
app.config['SQLALCHEMY_DATABASE_URI'] = "mysql+pymysql://your_username:your_password@localhost/forecast_db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 데이터베이스 초기화
db.init_app(app)

# 한국 시간대 설정
KST = pytz.timezone("Asia/Seoul")

def kst(year, month, day, hour=7, min=0, sec=0):
    """
    KST 시간대 설정 함수.

    :param year: 연도 (int)
    :param month: 월 (int)
    :param day: 일 (int)
    :param hour: 시간 (int, 기본값: 7)
    :param min: 분 (int, 기본값: 0)
    :param sec: 초 (int, 기본값: 0)
    :return: KST 시간대의 datetime 객체
    """
    return KST.localize(datetime(year, month, day, hour, min, sec))

def download_pvsim(now=None):
    """
    기상청 웹사이트에서 데이터를 수집하여 DataFrame으로 반환.

    :param now: 수집 기준 시간 (datetime 객체, 기본값: None)
    :return: 오늘과 내일의 데이터를 포함하는 pandas DataFrame
    :raises TimeoutException: 데이터 로드 실패 시 예외 발생
    """
    chromedriver_autoinstaller.install()
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=chrome_options)
    driver.implicitly_wait(2)

    driver.get(url='https://bd.kma.go.kr/kma2020/fs/energySelect2.do?menuCd=F050702000')

    if not now is None:
        new_date = now.strftime('%Y%m%d')  # 날짜 형식: YYYYMMDD
        new_time = now.strftime('%H%M')    # 시간 형식: HHMM
        driver.execute_script(f"document.getElementById('testYmd').value = '{new_date}';")
        driver.execute_script(f"document.getElementById('testTime').value = '{new_time}';")
    else:
        now = datetime.now()

    driver.find_element(By.XPATH, '//*[@id="txtLat"]').send_keys('35.0606')  # 위도
    driver.find_element(By.XPATH, '//*[@id="txtLon"]').send_keys('126.749')  # 경도
    driver.find_element(By.XPATH, '//*[@id="search_btn"]').send_keys(Keys.RETURN)

    element = driver.find_element(By.ID, 'toEnergy')
    response_ok = False

    # 데이터를 기다리며 최대 20초 대기
    for _ in range(20):
        lines = element.text.strip().split('\n')[12:]
        if len(lines) > 0 and len(lines[0].strip()) > 10:
            response_ok = True
            break
        sleep(1)

    if not response_ok:
        driver.quit()
        raise TimeoutException("download_pvsim(): query response timeout")

    lines = element.text.strip().split('\n')
    today_data = []
    tomorrow_data = []

    today_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow_date = today_date + timedelta(days=1)

    # 데이터를 시간 단위로 분리
    for line in lines:
        parts = line.split()
        hour = parts[0][:-1]  # 시간에서 '시' 제거
        if len(hour) == 1:
            hour = f"0{hour}"  # 한 자리 숫자를 두 자리로 보정

        today_time = today_date + timedelta(hours=int(hour))
        tomorrow_time = tomorrow_date + timedelta(hours=int(hour))

        if parts[1] != '-':
            today_entry = [today_time.strftime("%Y%m%d %H%M")] + parts[1:6]
            today_data.append(today_entry)

        if parts[6] != '-':
            tomorrow_entry = [tomorrow_time.strftime("%Y%m%d %H%M")] + parts[6:]
            tomorrow_data.append(tomorrow_entry)

    columns = ["fcstDateTime", "powergen", "cum_powergen", "irrad", "temp", "wind"]
    today_df = pd.DataFrame(today_data, columns=columns)
    tomorrow_df = pd.DataFrame(tomorrow_data, columns=columns)

    for col in columns[1:]:
        today_df[col] = pd.to_numeric(today_df[col])
        tomorrow_df[col] = pd.to_numeric(tomorrow_df[col])

    df = pd.concat([today_df, tomorrow_df]).reset_index(drop=True)
    driver.quit()

    return df

def save_to_db(data):
    """
    DataFrame 데이터를 forecast_data 테이블에 저장.

    :param data: pandas DataFrame 형태의 데이터
    """
    for record in data:
        entry = ForecastData(
            fcstDateTime=datetime.strptime(record['fcstDateTime'], "%Y%m%d %H%M"),
            powergen=record['powergen'],
            cum_powergen=record['cum_powergen'],
            irrad=record['irrad'],
            temp=record['temp'],
            wind=record['wind']
        )
        db.session.add(entry)
    db.session.commit()

@app.route('/')
def index():
    """
    기본 페이지 렌더링.
    
    :return: HTML 페이지
    """
    return render_template('index.html')

@app.route('/pvsim', methods=['GET'])
def get_pvsim_data():
    """
    /pvsim 엔드포인트: 기상청 데이터를 수집하고 DB에 저장.

    :return: JSON 응답 (성공 또는 실패 메시지 포함)
    """
    try:
        now = kst(datetime.now().year, datetime.now().month, datetime.now().day)
        df = download_pvsim(now)
        result = df.to_dict(orient='records')

        # 데이터베이스에 저장
        save_to_db(result)

        return jsonify({"status": "success", "data": result})
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500

def scheduled_task():
    """
    매일 아침 7시에 데이터 수집 및 저장 작업 수행.
    """
    print("Scheduled task running...")
    try:
        now = kst(datetime.now().year, datetime.now().month, datetime.now().day)
        df = download_pvsim(now)
        save_to_db(df.to_dict(orient='records'))
        print("Data successfully saved.")
    except Exception as e:
        print(f"Error during scheduled task: {e}")

if __name__ == "__main__":
    """
    Flask 애플리케이션 실행 및 스케줄러 시작.
    """
    with app.app_context():
        db.create_all()  # 테이블 생성

    # 스케줄러 설정
    scheduler = BackgroundScheduler()
    scheduler.add_job(scheduled_task, 'cron', hour=7, minute=0, timezone="Asia/Seoul")  # 아침 7시로 설정
    scheduler.start()

    print("Scheduler started. Running Flask app...")
    app.run(host='0.0.0.0', port=5000, debug=False)
