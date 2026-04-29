from datetime import datetime, time, date, timedelta
from typing import Optional, Tuple, List, Dict
from models.appointment import Appointment
from models.candidate import Candidate
from models.room import InterviewRoom
from models.blacklist import Blacklist
from config import TIMEOUT_CONFIG, BLACKLIST_CONFIG
from services.notification_service import NotificationService
from services.access_control import AccessControl
import logging
import threading

logger = logging.getLogger(__name__)


class TimeoutManager:
    def __init__(self):
        self.check_interval = TIMEOUT_CONFIG.get('check_interval', 60)
        self.release_threshold = TIMEOUT_CONFIG.get('release_threshold', 30)
        self._running = False
        self._thread: Optional[threading.Thread] = None
    
    @staticmethod
    def check_timeouts() -> Dict:
        now = datetime.now()
        today = now.date()
        
        result = {
            'released_appointments': [],
            'no_show_appointments': [],
            'revoked_access': []
        }
        
        appointments = Appointment.get_by_date(today)
        
        for appt in appointments:
            if appt.status in ['cancelled', 'completed', 'no_show']:
                continue
            
            end_time = datetime.combine(appt.date, appt.end_time)
            threshold_time = end_time + timedelta(minutes=TimeoutManager._get_release_threshold())
            
            if now > threshold_time:
                if appt.status == 'in_progress':
                    success, message = TimeoutManager.force_checkout(appt.id)
                    if success:
                        result['released_appointments'].append({
                            'id': appt.id,
                            'action': 'force_checkout',
                            'message': message
                        })
                elif appt.status in ['pending', 'confirmed']:
                    check_in_deadline = datetime.combine(appt.date, appt.start_time)
                    check_in_deadline += timedelta(minutes=15)
                    
                    if now > check_in_deadline:
                        success, message = TimeoutManager.mark_as_no_show(appt.id)
                        if success:
                            result['no_show_appointments'].append({
                                'id': appt.id,
                                'action': 'mark_no_show',
                                'message': message
                            })
        
        result['revoked_access'] = TimeoutManager.revoke_expired_access()
        
        return result
    
    @staticmethod
    def _get_release_threshold() -> int:
        return TIMEOUT_CONFIG.get('release_threshold', 30)
    
    @staticmethod
    def force_checkout(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status not in ['in_progress', 'confirmed']:
            return False, f"预约状态为{appointment.status}，无法强制签出"
        
        success = appointment.check_out()
        
        if success:
            logger.info(f"已强制签出预约: ID={appointment_id}")
            AccessControl.revoke_access(appointment_id)
            return True, "已强制签出"
        
        return False, "签出失败"
    
    @staticmethod
    def mark_as_no_show(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status in ['cancelled', 'completed', 'no_show']:
            return False, f"预约状态为{appointment.status}，无法标记为未到"
        
        success = appointment.mark_no_show()
        
        if success:
            logger.info(f"已标记预约为未到: ID={appointment_id}")
            
            NotificationService.send_no_show_warning(appointment_id)
            
            AccessControl.revoke_access(appointment_id)
            
            TimeoutManager._check_blacklist_trigger(appointment.candidate_id)
            
            return True, "已标记为未到"
        
        return False, "标记失败"
    
    @staticmethod
    def _check_blacklist_trigger(candidate_id: int):
        appointments = Appointment.get_by_candidate(candidate_id)
        
        no_show_count = sum(1 for a in appointments if a.status == 'no_show')
        
        threshold = BLACKLIST_CONFIG.get('no_show_threshold', 2)
        
        if no_show_count >= threshold:
            reason = f"累计 {no_show_count} 次未到面试"
            ban_days = BLACKLIST_CONFIG.get('default_ban_days', 30)
            
            Blacklist.add(candidate_id, reason, ban_days)
            logger.warning(f"候选人 {candidate_id} 因未到次数过多被加入黑名单")
    
    @staticmethod
    def revoke_expired_access() -> List[Dict]:
        from database import db
        
        conn = db.connect()
        cursor = conn.cursor()
        
        now = datetime.now()
        today = now.date()
        
        cursor.execute('''
            SELECT id, room_id, candidate_id, date, start_time, end_time, status, access_token
            FROM appointments 
            WHERE access_granted = 1
            AND date = ?
        ''', (today.isoformat(),))
        
        rows = cursor.fetchall()
        
        revoked = []
        for row in rows:
            end_time = datetime.combine(
                date.fromisoformat(row['date']),
                time.fromisoformat(row['end_time'])
            )
            
            release_delay = TIMEOUT_CONFIG.get('release_delay', 15)
            revoke_time = end_time + timedelta(minutes=release_delay)
            
            if now > revoke_time:
                success, message = AccessControl.revoke_access(row['id'])
                if success:
                    revoked.append({
                        'id': row['id'],
                        'action': 'revoke_access',
                        'message': '门禁权限已过期撤销'
                    })
                    logger.info(f"已撤销过期门禁权限: 预约ID={row['id']}")
        
        return revoked
    
    @staticmethod
    def release_overdue_appointments() -> Dict:
        return TimeoutManager.check_timeouts()
    
    @staticmethod
    def get_overdue_appointments() -> List[Dict]:
        now = datetime.now()
        today = now.date()
        
        appointments = Appointment.get_by_date(today)
        
        overdue = []
        threshold = TimeoutManager._get_release_threshold()
        
        for appt in appointments:
            if appt.status not in ['in_progress', 'confirmed', 'pending']:
                continue
            
            end_time = datetime.combine(appt.date, appt.end_time)
            threshold_time = end_time + timedelta(minutes=threshold)
            
            if now > threshold_time:
                overdue.append({
                    'id': appt.id,
                    'room_id': appt.room_id,
                    'candidate_id': appt.candidate_id,
                    'status': appt.status,
                    'end_time': appt.end_time.strftime('%H:%M'),
                    'overdue_minutes': int((now - end_time).total_seconds() // 60)
                })
        
        return overdue
    
    def start_monitoring(self):
        if self._running:
            logger.warning("超时监控已经在运行中")
            return
        
        self._running = True
        
        def monitor_loop():
            while self._running:
                try:
                    result = self.check_timeouts()
                    if result['released_appointments'] or result['no_show_appointments']:
                        logger.info(f"超时检查完成: 释放 {len(result['released_appointments'])} 个预约, "
                                   f"标记 {len(result['no_show_appointments'])} 个未到")
                except Exception as e:
                    logger.error(f"超时监控错误: {str(e)}")
                
                import time
                time.sleep(self.check_interval)
        
        self._thread = threading.Thread(target=monitor_loop, daemon=True)
        self._thread.start()
        logger.info(f"超时监控已启动, 检查间隔: {self.check_interval} 秒")
    
    def stop_monitoring(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("超时监控已停止")
