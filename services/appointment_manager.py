from datetime import date, time, datetime, timedelta
from typing import List, Dict, Optional, Tuple
from models.appointment import Appointment
from models.room import InterviewRoom
from models.candidate import Candidate
from models.blacklist import Blacklist
from config import DEFAULT_SLOT_DURATION


class AppointmentManager:
    @staticmethod
    def create_appointment(room_id: int, candidate_id: int, 
                           appointment_date: date, start_time: time, 
                           end_time: time) -> Tuple[bool, str, Optional[Appointment]]:
        if Blacklist.is_blacklisted(candidate_id):
            return False, "候选人已被加入黑名单，无法预约", None
        
        room = InterviewRoom.get_by_id(room_id)
        if not room:
            return False, "面试间不存在", None
        
        if not room.is_available(appointment_date, start_time, end_time):
            return False, "该时段已被预约", None
        
        if not AppointmentManager._validate_time_slot(start_time, end_time):
            return False, "时间槽无效", None
        
        appointment = Appointment.create(
            room_id=room_id,
            candidate_id=candidate_id,
            date=appointment_date,
            start_time=start_time,
            end_time=end_time
        )
        
        if appointment:
            return True, "预约成功", appointment
        
        return False, "预约失败，请稍后重试", None
    
    @staticmethod
    def _validate_time_slot(start_time: time, end_time: time) -> bool:
        if start_time >= end_time:
            return False
        
        start_minutes = start_time.hour * 60 + start_time.minute
        end_minutes = end_time.hour * 60 + end_time.minute
        duration = end_minutes - start_minutes
        
        if duration <= 0:
            return False
        
        if duration % DEFAULT_SLOT_DURATION != 0:
            return False
        
        return True
    
    @staticmethod
    def cancel_appointment(appointment_id: int, reason: str = "") -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status in ['cancelled', 'completed', 'no_show']:
            return False, f"预约状态为{appointment.status}，无法取消"
        
        success = appointment.cancel(reason)
        
        if success:
            return True, "预约已取消"
        
        return False, "取消失败"
    
    @staticmethod
    def check_in(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status not in ['pending', 'confirmed']:
            return False, f"预约状态为{appointment.status}，无法签到"
        
        success = appointment.check_in()
        
        if success:
            return True, "签到成功"
        
        return False, "签到失败"
    
    @staticmethod
    def check_out(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status != 'in_progress':
            return False, f"预约状态为{appointment.status}，无法签出"
        
        success = appointment.check_out()
        
        if success:
            return True, "签出成功"
        
        return False, "签出失败"
    
    @staticmethod
    def get_available_slots(room_id: int, appointment_date: date, 
                            start_hour: int = 9, end_hour: int = 18) -> List[Dict]:
        room = InterviewRoom.get_by_id(room_id)
        if not room or room.status != 'available':
            return []
        
        appointments = Appointment.get_by_room_and_date(room_id, appointment_date)
        booked_slots = []
        
        for appt in appointments:
            if appt.status in ['pending', 'confirmed', 'in_progress']:
                booked_slots.append({
                    'start': appt.start_time,
                    'end': appt.end_time
                })
        
        available_slots = []
        current_time = time(hour=start_hour, minute=0)
        end_day_time = time(hour=end_hour, minute=0)
        
        while current_time < end_day_time:
            slot_end = AppointmentManager._add_minutes(current_time, DEFAULT_SLOT_DURATION)
            
            if slot_end > end_day_time:
                break
            
            is_available = True
            for booked in booked_slots:
                if not (slot_end <= booked['start'] or current_time >= booked['end']):
                    is_available = False
                    break
            
            if is_available:
                available_slots.append({
                    'start_time': current_time,
                    'end_time': slot_end,
                    'status': 'available'
                })
            
            current_time = slot_end
        
        return available_slots
    
    @staticmethod
    def _add_minutes(t: time, minutes: int) -> time:
        total_minutes = t.hour * 60 + t.minute + minutes
        new_hour = total_minutes // 60
        new_minute = total_minutes % 60
        return time(hour=new_hour, minute=new_minute)
    
    @staticmethod
    def get_upcoming_appointments(hours: int = 24) -> List[Appointment]:
        now = datetime.now()
        cutoff = now + timedelta(hours=hours)
        
        return Appointment.get_by_status_and_date_range(
            ['pending', 'confirmed'],
            now.date(),
            cutoff.date()
        )
    
    @staticmethod
    def get_today_appointments() -> List[Appointment]:
        return Appointment.get_by_date(date.today())
    
    @staticmethod
    def get_candidate_appointments(candidate_id: int, status: Optional[str] = None) -> List[Appointment]:
        return Appointment.get_by_candidate(candidate_id, status)
