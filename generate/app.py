from flask import Flask, render_template, redirect, url_for
from apscheduler.schedulers.background import BackgroundScheduler
from config import Config
from database import db
from routes.data_routes import data_blueprint, periodic_task
from routes.log_routes import log_blueprint
import logging

# Flask 설정
app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

# 블루프린트 등록
app.register_blueprint(data_blueprint)
app.register_blueprint(log_blueprint)

# 루트 URL 리디렉션
@app.route('/')
def index():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/logs')
def display_logs():
    return render_template('logs.html')

# 주기적 작업 설정
scheduler = BackgroundScheduler()
scheduler.add_job(periodic_task, 'interval', minutes=5)
scheduler.start()

if __name__ == '__main__':
    try:
        logging.info("Starting Flask app...")
        scheduler.start()
        logging.info("Scheduler started.")
        app.run(debug=True, host='0.0.0.0', port=4000)
    except (KeyboardInterrupt, SystemExit):
        logging.info("Shutting down scheduler...")
        scheduler.shutdown()
