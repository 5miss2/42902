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

APPOINTMENT_CONFIG = {
    'max_booking_days': 30,  # 最多提前多少天预约
    'min_cancel_hours': 24,  # 最少提前多少小时取消预约
    'check_in_grace_minutes': 15,  # 签到宽限时间（分钟）
    'min_slot_duration': 30,  # 最小预约时长（分钟）
    'max_slot_duration': 240,  # 最大预约时长（分钟）
    'allow_past_booking': False,  # 是否允许预约过去的时间
    'auto_confirm': True,  # 是否自动确认预约
}
