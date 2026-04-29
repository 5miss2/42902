from datetime import datetime, time, date, timedelta
from typing import Optional, Tuple, List, Dict
from models.appointment import Appointment
from models.candidate import Candidate
from models.room import InterviewRoom
from config import ACCESS_CONTROL_CONFIG
import logging

logger = logging.getLogger(__name__)


class AccessControl:
    def __init__(self):
        self.config = ACCESS_CONTROL_CONFIG
    
    @staticmethod
    def grant_access(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        if not appointment:
            return False, "预约不存在"
        
        if appointment.access_granted:
            return True, "门禁权限已授予"
        
        if appointment.status not in ['pending', 'confirmed']:
            return False, f"预约状态为{appointment.status}，无法授权门禁"
        
        success = appointment.grant_access()
        
        if success:
            logger.info(f"门禁权限已授予: 预约ID={appointment_id}, 访问码={appointment.access_token}")
            AccessControl._log_access(appointment_id, 'grant')
            return True, "门禁权限已授予"
        
        return False, "授权失败"
    
    @staticmethod
    def revoke_access(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        if not appointment:
            return False, "预约不存在"
        
        if not appointment.access_granted:
            return True, "门禁权限已撤销"
        
        success = appointment.revoke_access()
        
        if success:
            logger.info(f"门禁权限已撤销: 预约ID={appointment_id}")
            AccessControl._log_access(appointment_id, 'revoke')
            return True, "门禁权限已撤销"
        
        return False, "撤销失败"
    
    @staticmethod
    def verify_access(room_id: int, access_token: str, 
                      candidate_id: Optional[int] = None) -> Tuple[bool, str, Optional[Appointment]]:
        from database import db
        
        conn = db.connect()
        cursor = conn.cursor()
        
        query = '''
            SELECT id, room_id, candidate_id, date, start_time, end_time, status,
                   access_granted, access_token
            FROM appointments 
            WHERE access_token = ? AND room_id = ? AND access_granted = 1
            AND status IN ('pending', 'confirmed', 'in_progress')
        '''
        
        cursor.execute(query, (access_token, room_id))
        row = cursor.fetchone()
        
        if not row:
            return False, "无效的访问码或预约状态", None
        
        appointment = Appointment.get_by_id(row['id'])
        if not appointment:
            return False, "预约不存在", None
        
        if candidate_id and appointment.candidate_id != candidate_id:
            return False, "候选人ID不匹配", None
        
        if not AccessControl._is_in_access_window(appointment):
            return False, "不在访问时间窗口内", appointment
        
        AccessControl._log_access(appointment.id, 'verify', 'success')
        return True, "验证成功", appointment
    
    @staticmethod
    def _is_in_access_window(appointment: Appointment) -> bool:
        now = datetime.now()
        today = now.date()
        
        if appointment.date != today:
            return False
        
        access_duration = ACCESS_CONTROL_CONFIG.get('access_duration', 30)
        release_delay = ACCESS_CONTROL_CONFIG.get('release_delay', 15)
        
        appointment_start = datetime.combine(
            appointment.date,
            appointment.start_time
        )
        
        appointment_end = datetime.combine(
            appointment.date,
            appointment.end_time
        )
        
        access_start = appointment_start - timedelta(minutes=access_duration)
        access_end = appointment_end + timedelta(minutes=release_delay)
        
        return access_start <= now <= access_end
    
    @staticmethod
    def _log_access(appointment_id: int, access_type: str, status: str = 'success'):
        from database import db
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO access_logs (appointment_id, access_type, status)
            VALUES (?, ?, ?)
        ''', (appointment_id, access_type, status))
        
        conn.commit()
    
    @staticmethod
    def get_access_status(appointment_id: int) -> Dict:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return {
                'appointment_id': appointment_id,
                'exists': False,
                'access_granted': False,
                'message': '预约不存在'
            }
        
        in_window = AccessControl._is_in_access_window(appointment)
        
        return {
            'appointment_id': appointment_id,
            'exists': True,
            'access_granted': appointment.access_granted,
            'access_token': appointment.access_token,
            'in_access_window': in_window,
            'status': appointment.status,
            'date': appointment.date.isoformat(),
            'start_time': appointment.start_time.strftime('%H:%M'),
            'end_time': appointment.end_time.strftime('%H:%M')
        }
    
    @staticmethod
    def grant_access_for_upcoming(hours: int = 24) -> int:
        from datetime import timedelta
        
        now = datetime.now()
        cutoff = now + timedelta(hours=hours)
        
        appointments = Appointment.get_by_status_and_date_range(
            ['pending', 'confirmed'],
            now.date(),
            cutoff.date()
        )
        
        granted_count = 0
        for appt in appointments:
            if not appt.access_granted:
                success, _ = AccessControl.grant_access(appt.id)
                if success:
                    granted_count += 1
        
        logger.info(f"已为 {granted_count} 个即将到来的预约授予门禁权限")
        return granted_count
    
    @staticmethod
    def revoke_access_for_expired() -> int:
        from database import db
        
        conn = db.connect()
        cursor = conn.cursor()
        
        today = date.today()
        
        cursor.execute('''
            SELECT id FROM appointments 
            WHERE access_granted = 1 
            AND date < ?
            AND status IN ('pending', 'confirmed', 'in_progress')
        ''', (today.isoformat(),))
        
        rows = cursor.fetchall()
        
        revoked_count = 0
        for row in rows:
            success, _ = AccessControl.revoke_access(row['id'])
            if success:
                revoked_count += 1
        
        logger.info(f"已撤销 {revoked_count} 个过期预约的门禁权限")
        return revoked_count
    
    @staticmethod
    def generate_access_token() -> str:
        import uuid
        import random
        
        chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
        return ''.join(random.choices(chars, k=8))
