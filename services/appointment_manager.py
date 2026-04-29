from datetime import date, time, datetime, timedelta
from typing import List, Dict, Optional, Tuple, Any
from models.appointment import Appointment
from models.room import InterviewRoom
from models.candidate import Candidate
from models.blacklist import Blacklist
from config import DEFAULT_SLOT_DURATION, APPOINTMENT_CONFIG
import logging

logger = logging.getLogger(__name__)


class AppointmentManager:
    
    @staticmethod
    def create_appointment(room_id: int, candidate_id: int, 
                           appointment_date: date, start_time: time, 
                           end_time: time, notify: bool = True) -> Tuple[bool, str, Optional[Appointment]]:
        
        if Blacklist.is_blacklisted(candidate_id):
            return False, "候选人已被加入黑名单，无法预约", None
        
        room = InterviewRoom.get_by_id(room_id)
        if not room:
            return False, "面试间不存在", None
        
        validation_result, validation_msg = AppointmentManager._validate_booking_time(
            appointment_date, start_time, end_time
        )
        if not validation_result:
            return False, validation_msg, None
        
        time_validation_result, time_validation_msg = AppointmentManager._validate_time_slot(
            start_time, end_time
        )
        if not time_validation_result:
            return False, time_validation_msg, None
        
        room_conflicts = Appointment.get_conflicting_appointments(
            room_id, appointment_date, start_time, end_time
        )
        if room_conflicts:
            conflict = room_conflicts[0]
            return False, f"该时段已被预约 ({conflict.start_time} - {conflict.end_time})", None
        
        candidate_conflicts = Appointment.get_candidate_conflicts(
            candidate_id, appointment_date, start_time, end_time
        )
        if candidate_conflicts:
            conflict = candidate_conflicts[0]
            conflict_room = InterviewRoom.get_by_id(conflict.room_id)
            room_name = conflict_room.name if conflict_room else f"ID:{conflict.room_id}"
            return False, f"候选人在同时段已有预约 ({room_name}, {conflict.start_time} - {conflict.end_time})", None
        
        appointment = Appointment.create(
            room_id=room_id,
            candidate_id=candidate_id,
            date=appointment_date,
            start_time=start_time,
            end_time=end_time
        )
        
        if appointment:
            logger.info(f"创建预约成功: ID={appointment.id}, 面试间={room.name}, "
                       f"候选人ID={candidate_id}, 时间={appointment_date} {start_time}-{end_time}")
            return True, "预约成功", appointment
        
        return False, "预约失败，请稍后重试", None
    
    @staticmethod
    def _validate_booking_time(appointment_date: date, start_time: time, end_time: time) -> Tuple[bool, str]:
        now = datetime.now()
        today = now.date()
        
        allow_past = APPOINTMENT_CONFIG.get('allow_past_booking', False)
        max_days = APPOINTMENT_CONFIG.get('max_booking_days', 30)
        
        if not allow_past and appointment_date < today:
            return False, "不能预约过去的日期"
        
        if appointment_date < today:
            return False, "不能预约过去的日期"
        
        max_future_date = today + timedelta(days=max_days)
        if appointment_date > max_future_date:
            return False, f"最多只能提前 {max_days} 天预约"
        
        if appointment_date == today:
            now_time = now.time()
            if start_time < now_time:
                return False, "开始时间已过，请选择稍后的时间"
        
        return True, "时间有效"
    
    @staticmethod
    def _validate_time_slot(start_time: time, end_time: time) -> Tuple[bool, str]:
        if start_time >= end_time:
            return False, "开始时间必须早于结束时间"
        
        min_duration = APPOINTMENT_CONFIG.get('min_slot_duration', 30)
        max_duration = APPOINTMENT_CONFIG.get('max_slot_duration', 240)
        
        start_minutes = start_time.hour * 60 + start_time.minute
        end_minutes = end_time.hour * 60 + end_time.minute
        duration = end_minutes - start_minutes
        
        if duration < min_duration:
            return False, f"预约时长最少 {min_duration} 分钟"
        
        if duration > max_duration:
            return False, f"预约时长最多 {max_duration} 分钟"
        
        if duration % DEFAULT_SLOT_DURATION != 0:
            return False, f"预约时长必须是 {DEFAULT_SLOT_DURATION} 分钟的整数倍"
        
        return True, "时间槽有效"
    
    @staticmethod
    def cancel_appointment(appointment_id: int, reason: str = "", 
                           force: bool = False) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status in ['cancelled', 'completed', 'no_show']:
            return False, f"预约状态为{appointment.status}，无法取消"
        
        if not force:
            min_cancel_hours = APPOINTMENT_CONFIG.get('min_cancel_hours', 24)
            minutes_until_start = appointment.get_minutes_until_start()
            
            if minutes_until_start is not None and minutes_until_start < min_cancel_hours * 60:
                hours_remaining = minutes_until_start // 60
                return False, f"距离预约开始不足 {min_cancel_hours} 小时（还剩 {hours_remaining} 小时），无法取消"
        
        if not appointment.can_transition_to(Appointment.STATUS_CANCELLED):
            return False, f"预约状态 {appointment.get_status_display()} 无法取消"
        
        success = appointment.cancel(reason)
        
        if success:
            logger.info(f"取消预约成功: ID={appointment_id}, 原因: {reason}")
            return True, "预约已取消"
        
        return False, "取消失败"
    
    @staticmethod
    def confirm_appointment(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status == Appointment.STATUS_CONFIRMED:
            return True, "预约已确认"
        
        if not appointment.can_transition_to(Appointment.STATUS_CONFIRMED):
            return False, f"预约状态 {appointment.get_status_display()} 无法确认"
        
        success = appointment.confirm()
        
        if success:
            logger.info(f"确认预约成功: ID={appointment_id}")
            return True, "预约已确认"
        
        return False, "确认失败"
    
    @staticmethod
    def check_in(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status == Appointment.STATUS_IN_PROGRESS:
            return True, "已签到"
        
        if not appointment.can_transition_to(Appointment.STATUS_IN_PROGRESS):
            return False, f"预约状态 {appointment.get_status_display()} 无法签到"
        
        grace_minutes = APPOINTMENT_CONFIG.get('check_in_grace_minutes', 15)
        minutes_until_start = appointment.get_minutes_until_start()
        
        if minutes_until_start is not None:
            if minutes_until_start > 30:
                return False, f"签到时间过早，请在预约开始前 30 分钟内签到"
        else:
            start_datetime = datetime.combine(appointment.date, appointment.start_time)
            minutes_since_start = int((datetime.now() - start_datetime).total_seconds() // 60)
            if minutes_since_start > grace_minutes:
                return False, f"超过签到宽限时间（{grace_minutes} 分钟），无法签到"
        
        success = appointment.check_in()
        
        if success:
            logger.info(f"签到成功: ID={appointment_id}")
            return True, "签到成功"
        
        return False, "签到失败"
    
    @staticmethod
    def check_out(appointment_id: int) -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return False, "预约不存在"
        
        if appointment.status == Appointment.STATUS_COMPLETED:
            return True, "已签出"
        
        if appointment.status != Appointment.STATUS_IN_PROGRESS:
            return False, f"预约状态为{appointment.get_status_display()}，无法签出"
        
        success = appointment.check_out()
        
        if success:
            logger.info(f"签出成功: ID={appointment_id}")
            return True, "签出成功"
        
        return False, "签出失败"
    
    @staticmethod
    def reschedule_appointment(appointment_id: int, new_date: date,
                               new_start_time: time, new_end_time: time,
                               new_room_id: Optional[int] = None) -> Tuple[bool, str, Optional[Appointment]]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return False, "预约不存在", None
        
        if appointment.status not in [Appointment.STATUS_PENDING, Appointment.STATUS_CONFIRMED]:
            return False, f"预约状态 {appointment.get_status_display()} 无法改期", None
        
        target_room_id = new_room_id if new_room_id else appointment.room_id
        
        validation_result, validation_msg = AppointmentManager._validate_booking_time(
            new_date, new_start_time, new_end_time
        )
        if not validation_result:
            return False, validation_msg, None
        
        time_validation_result, time_validation_msg = AppointmentManager._validate_time_slot(
            new_start_time, new_end_time
        )
        if not time_validation_result:
            return False, time_validation_msg, None
        
        room_conflicts = Appointment.get_conflicting_appointments(
            target_room_id, new_date, new_start_time, new_end_time,
            exclude_id=appointment_id
        )
        if room_conflicts:
            conflict = room_conflicts[0]
            return False, f"该时段已被预约 ({conflict.start_time} - {conflict.end_time})", None
        
        candidate_conflicts = Appointment.get_candidate_conflicts(
            appointment.candidate_id, new_date, new_start_time, new_end_time,
            exclude_id=appointment_id
        )
        if candidate_conflicts:
            conflict = candidate_conflicts[0]
            conflict_room = InterviewRoom.get_by_id(conflict.room_id)
            room_name = conflict_room.name if conflict_room else f"ID:{conflict.room_id}"
            return False, f"候选人在同时段已有预约 ({room_name})", None
        
        old_date = appointment.date
        old_start = appointment.start_time
        old_room = InterviewRoom.get_by_id(appointment.room_id)
        
        appointment.date = new_date
        appointment.start_time = new_start_time
        appointment.end_time = new_end_time
        appointment.room_id = target_room_id
        
        success = appointment.update()
        
        if success:
            logger.info(f"改期成功: ID={appointment_id}, "
                       f"原: {old_room.name if old_room else ''} {old_date} {old_start} -> "
                       f"新: {target_room_id} {new_date} {new_start_time}")
            return True, "改期成功", appointment
        
        return False, "改期失败", None
    
    @staticmethod
    def get_available_slots(room_id: int, appointment_date: date, 
                            start_hour: int = 9, end_hour: int = 18,
                            include_booked: bool = False) -> List[Dict]:
        room = InterviewRoom.get_by_id(room_id)
        if not room or room.status != 'available':
            return []
        
        appointments = Appointment.get_by_room_and_date(room_id, appointment_date)
        booked_slots = []
        
        for appt in appointments:
            if appt.status in ['pending', 'confirmed', 'in_progress']:
                booked_slots.append({
                    'id': appt.id,
                    'start': appt.start_time,
                    'end': appt.end_time,
                    'status': appt.status
                })
        
        available_slots = []
        current_time = time(hour=start_hour, minute=0)
        end_day_time = time(hour=end_hour, minute=0)
        
        while current_time < end_day_time:
            slot_end = AppointmentManager._add_minutes(current_time, DEFAULT_SLOT_DURATION)
            
            if slot_end > end_day_time:
                break
            
            is_available = True
            booked_info = None
            
            for booked in booked_slots:
                if not (slot_end <= booked['start'] or current_time >= booked['end']):
                    is_available = False
                    booked_info = booked
                    break
            
            if is_available:
                available_slots.append({
                    'start_time': current_time,
                    'end_time': slot_end,
                    'status': 'available'
                })
            elif include_booked:
                available_slots.append({
                    'start_time': current_time,
                    'end_time': slot_end,
                    'status': 'booked',
                    'appointment_id': booked_info['id'] if booked_info else None
                })
            
            current_time = slot_end
        
        return available_slots
    
    @staticmethod
    def get_all_rooms_available_slots(appointment_date: date, 
                                        start_hour: int = 9, end_hour: int = 18) -> Dict[int, List[Dict]]:
        rooms = InterviewRoom.get_all(status='available')
        
        result = {}
        for room in rooms:
            slots = AppointmentManager.get_available_slots(
                room.id, appointment_date, start_hour, end_hour
            )
            result[room.id] = slots
        
        return result
    
    @staticmethod
    def get_room_booking_summary(room_id: int, start_date: date, 
                                  end_date: date) -> Dict:
        room = InterviewRoom.get_by_id(room_id)
        if not room:
            return {'error': '面试间不存在'}
        
        appointments = Appointment.get_by_status_and_date_range(
            ['pending', 'confirmed', 'in_progress', 'completed', 'no_show'],
            start_date, end_date
        )
        
        room_appointments = [a for a in appointments if a.room_id == room_id]
        
        total = len(room_appointments)
        completed = sum(1 for a in room_appointments if a.status == 'completed')
        cancelled = sum(1 for a in room_appointments if a.status == 'cancelled')
        no_show = sum(1 for a in room_appointments if a.status == 'no_show')
        
        total_duration = sum(a.get_duration_minutes() for a in room_appointments 
                            if a.status in ['completed', 'in_progress'])
        
        days_count = (end_date - start_date).days + 1
        daily_capacity = (18 - 9) * 60
        total_capacity = daily_capacity * days_count
        utilization_rate = (total_duration / total_capacity * 100) if total_capacity > 0 else 0
        
        return {
            'room_id': room_id,
            'room_name': room.name,
            'date_range': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            },
            'summary': {
                'total_appointments': total,
                'completed': completed,
                'cancelled': cancelled,
                'no_show': no_show,
                'total_duration_minutes': total_duration,
                'utilization_rate': round(utilization_rate, 2)
            },
            'appointments': [a.to_dict() for a in room_appointments]
        }
    
    @staticmethod
    def search_appointments(filters: Optional[Dict[str, Any]] = None,
                            page: int = 1, page_size: int = 20) -> Dict:
        if filters is None:
            filters = {}
        
        appointments, total_count = Appointment.search(filters, page, page_size)
        
        result = []
        for appt in appointments:
            appt_dict = appt.to_dict()
            
            room = InterviewRoom.get_by_id(appt.room_id)
            if room:
                appt_dict['room_name'] = room.name
                appt_dict['room_location'] = room.location
            
            candidate = Candidate.get_by_id(appt.candidate_id)
            if candidate:
                appt_dict['candidate_name'] = candidate.name
                appt_dict['candidate_phone'] = candidate.phone
            
            result.append(appt_dict)
        
        return {
            'appointments': result,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': (total_count + page_size - 1) // page_size
            }
        }
    
    @staticmethod
    def get_upcoming_appointments(hours: int = 24) -> List[Dict]:
        now = datetime.now()
        cutoff = now + timedelta(hours=hours)
        
        appointments = Appointment.get_by_status_and_date_range(
            ['pending', 'confirmed'],
            now.date(),
            cutoff.date()
        )
        
        result = []
        for appt in appointments:
            if appt.date == now.date():
                start_datetime = datetime.combine(appt.date, appt.start_time)
                if now <= start_datetime <= cutoff:
                    result.append(appt)
            elif now.date() < appt.date <= cutoff.date():
                result.append(appt)
        
        return [a.to_dict() for a in result]
    
    @staticmethod
    def get_today_appointments() -> List[Appointment]:
        return Appointment.get_by_date(date.today())
    
    @staticmethod
    def get_today_appointments_with_details() -> List[Dict]:
        appointments = Appointment.get_by_date(date.today())
        
        result = []
        for appt in appointments:
            appt_dict = appt.to_dict()
            
            room = InterviewRoom.get_by_id(appt.room_id)
            if room:
                appt_dict['room_name'] = room.name
            
            candidate = Candidate.get_by_id(appt.candidate_id)
            if candidate:
                appt_dict['candidate_name'] = candidate.name
            
            result.append(appt_dict)
        
        return result
    
    @staticmethod
    def get_candidate_appointments(candidate_id: int, status: Optional[str] = None,
                                   include_room_info: bool = False) -> List[Dict]:
        appointments = Appointment.get_by_candidate(candidate_id, status)
        
        result = []
        for appt in appointments:
            appt_dict = appt.to_dict()
            
            if include_room_info:
                room = InterviewRoom.get_by_id(appt.room_id)
                if room:
                    appt_dict['room_name'] = room.name
                    appt_dict['room_location'] = room.location
            
            result.append(appt_dict)
        
        return result
    
    @staticmethod
    def _add_minutes(t: time, minutes: int) -> time:
        total_minutes = t.hour * 60 + t.minute + minutes
        new_hour = total_minutes // 60
        new_minute = total_minutes % 60
        return time(hour=new_hour, minute=new_minute)
    
    @staticmethod
    def get_appointment_details(appointment_id: int) -> Optional[Dict]:
        appointment = Appointment.get_by_id(appointment_id)
        
        if not appointment:
            return None
        
        result = appointment.to_dict()
        
        room = InterviewRoom.get_by_id(appointment.room_id)
        if room:
            result['room'] = room.to_dict()
        
        candidate = Candidate.get_by_id(appointment.candidate_id)
        if candidate:
            result['candidate'] = candidate.to_dict()
        
        return result
    
    @staticmethod
    def bulk_check_status(appointment_ids: List[int]) -> Dict[int, Optional[Dict]]:
        result = {}
        
        for appt_id in appointment_ids:
            details = AppointmentManager.get_appointment_details(appt_id)
            result[appt_id] = details
        
        return result
