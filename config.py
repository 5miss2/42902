import os
from datetime import timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'interview_room.db')

DEFAULT_START_TIME = "09:00"
DEFAULT_END_TIME = "18:00"
DEFAULT_SLOT_DURATION = 60  # 分钟

NOTIFICATION_CONFIG = {
    'email': {
        'enabled': False,
        'smtp_server': 'smtp.example.com',
        'smtp_port': 587,
        'sender_email': 'no-reply@example.com',
        'sender_password': 'password'
    },
    'sms': {
        'enabled': False,
        'api_key': 'your_api_key',
        'api_secret': 'your_api_secret'
    }
}

ACCESS_CONTROL_CONFIG = {
    'enabled': False,
    'access_duration': 30,  # 预约开始前多少分钟开始授权
    'release_delay': 15  # 预约结束后多少分钟取消授权
}

TIMEOUT_CONFIG = {
    'check_interval': 60,  # 秒
    'release_threshold': 30  # 超时多少分钟后释放
}

BLACKLIST_CONFIG = {
    'default_ban_days': 30,
    'no_show_threshold': 2,  # 多少次未到进入黑名单
    'late_threshold': 3,  # 多少次迟到进入黑名单
    'violation_threshold': 3  # 多少次违规进入黑名单
}
