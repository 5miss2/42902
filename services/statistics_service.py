from datetime import date, datetime, timedelta
from typing import Optional, List, Dict, Tuple
from models.statistics import Statistics
from models.appointment import Appointment
from models.room import InterviewRoom
from models.candidate import Candidate
from database import db
import logging

logger = logging.getLogger(__name__)


class StatisticsService:
    @staticmethod
    def generate_daily_report(report_date: Optional[date] = None) -> Dict:
        if report_date is None:
            report_date = date.today()
        
        StatisticsService.generate_daily_statistics(report_date)
        
        stats_list = Statistics.get_by_date_range(report_date, report_date)
        
        total_appointments = sum(s.total_appointments for s in stats_list)
        completed_appointments = sum(s.completed_appointments for s in stats_list)
        cancelled_appointments = sum(s.cancelled_appointments for s in stats_list)
        no_show_appointments = sum(s.no_show_appointments for s in stats_list)
        total_duration = sum(s.total_duration for s in stats_list)
        
        room_count = len(InterviewRoom.get_all())
        daily_capacity = (18 - 9) * 60 * room_count
        utilization_rate = (total_duration / daily_capacity * 100) if daily_capacity > 0 else 0
        
        completion_rate = (completed_appointments / total_appointments * 100) if total_appointments > 0 else 0
        no_show_rate = (no_show_appointments / total_appointments * 100) if total_appointments > 0 else 0
        
        return {
            'date': report_date.isoformat(),
            'summary': {
                'total_appointments': total_appointments,
                'completed_appointments': completed_appointments,
                'cancelled_appointments': cancelled_appointments,
                'no_show_appointments': no_show_appointments,
                'total_duration_minutes': total_duration,
                'utilization_rate': round(utilization_rate, 2),
                'completion_rate': round(completion_rate, 2),
                'no_show_rate': round(no_show_rate, 2)
            },
            'rooms': [s.to_dict() for s in stats_list]
        }
    
    @staticmethod
    def generate_daily_statistics(stat_date: Optional[date] = None) -> bool:
        if stat_date is None:
            stat_date = date.today()
        
        rooms = InterviewRoom.get_all()
        
        for room in rooms:
            appointments = Appointment.get_by_room_and_date(room.id, stat_date)
            
            total = len(appointments)
            completed = sum(1 for a in appointments if a.status == 'completed')
            cancelled = sum(1 for a in appointments if a.status == 'cancelled')
            no_show = sum(1 for a in appointments if a.status == 'no_show')
            
            total_duration = 0
            for appt in appointments:
                if appt.status in ['completed', 'in_progress']:
                    start_minutes = appt.start_time.hour * 60 + appt.start_time.minute
                    end_minutes = appt.end_time.hour * 60 + appt.end_time.minute
                    total_duration += (end_minutes - start_minutes)
            
            daily_capacity = (18 - 9) * 60
            utilization_rate = (total_duration / daily_capacity * 100) if daily_capacity > 0 else 0
            
            existing = Statistics.get_by_date_and_room(stat_date, room.id)
            
            if existing:
                existing.total_appointments = total
                existing.completed_appointments = completed
                existing.cancelled_appointments = cancelled
                existing.no_show_appointments = no_show
                existing.total_duration = total_duration
                existing.utilization_rate = round(utilization_rate, 2)
                existing.update()
            else:
                Statistics.create(
                    stat_date=stat_date,
                    room_id=room.id,
                    total_appointments=total,
                    completed_appointments=completed,
                    cancelled_appointments=cancelled,
                    no_show_appointments=no_show,
                    total_duration=total_duration,
                    utilization_rate=round(utilization_rate, 2)
                )
        
        return True
    
    @staticmethod
    def get_room_utilization(room_id: int, start_date: date, end_date: date) -> Dict:
        stats_list = Statistics.get_by_room_and_date_range(room_id, start_date, end_date)
        room = InterviewRoom.get_by_id(room_id)
        
        if not room:
            return {'error': '面试间不存在'}
        
        total_appointments = sum(s.total_appointments for s in stats_list)
        completed_appointments = sum(s.completed_appointments for s in stats_list)
        total_duration = sum(s.total_duration for s in stats_list)
        
        days_count = (end_date - start_date).days + 1
        daily_capacity = (18 - 9) * 60
        total_capacity = daily_capacity * days_count
        avg_utilization = (total_duration / total_capacity * 100) if total_capacity > 0 else 0
        
        return {
            'room_id': room.id,
            'room_name': room.name,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'summary': {
                'total_appointments': total_appointments,
                'completed_appointments': completed_appointments,
                'total_duration_minutes': total_duration,
                'average_utilization_rate': round(avg_utilization, 2)
            },
            'daily_stats': [s.to_dict() for s in stats_list]
        }
    
    @staticmethod
    def get_overall_statistics(start_date: date, end_date: date) -> Dict:
        stats_list = Statistics.get_by_date_range(start_date, end_date)
        
        total_appointments = sum(s.total_appointments for s in stats_list)
        completed_appointments = sum(s.completed_appointments for s in stats_list)
        cancelled_appointments = sum(s.cancelled_appointments for s in stats_list)
        no_show_appointments = sum(s.no_show_appointments for s in stats_list)
        total_duration = sum(s.total_duration for s in stats_list)
        
        room_count = len(InterviewRoom.get_all())
        days_count = (end_date - start_date).days + 1
        daily_capacity = (18 - 9) * 60
        total_capacity = room_count * days_count * daily_capacity
        
        overall_utilization = (total_duration / total_capacity * 100) if total_capacity > 0 else 0
        completion_rate = (completed_appointments / total_appointments * 100) if total_appointments > 0 else 0
        no_show_rate = (no_show_appointments / total_appointments * 100) if total_appointments > 0 else 0
        
        return {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'total_appointments': total_appointments,
            'completed_appointments': completed_appointments,
            'cancelled_appointments': cancelled_appointments,
            'no_show_appointments': no_show_appointments,
            'total_duration_minutes': total_duration,
            'overall_utilization_rate': round(overall_utilization, 2),
            'completion_rate': round(completion_rate, 2),
            'no_show_rate': round(no_show_rate, 2)
        }
    
    @staticmethod
    def get_monthly_report(year: int, month: int) -> Dict:
        import calendar
        
        _, days_in_month = calendar.monthrange(year, month)
        start_date = date(year, month, 1)
        end_date = date(year, month, days_in_month)
        
        return {
            'report_type': 'monthly',
            'year': year,
            'month': month,
            'summary': StatisticsService.get_overall_statistics(start_date, end_date)
        }
    
    @staticmethod
    def get_weekly_report(year: int, week: int) -> Dict:
        start_date = date(year, 1, 1) + timedelta(weeks=week - 1)
        while start_date.weekday() != 0:
            start_date -= timedelta(days=1)
        
        end_date = start_date + timedelta(days=6)
        
        return {
            'report_type': 'weekly',
            'year': year,
            'week': week,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'summary': StatisticsService.get_overall_statistics(start_date, end_date)
        }
    
    @staticmethod
    def get_top_rooms(start_date: date, end_date: date, limit: int = 5) -> List[Dict]:
        rooms = InterviewRoom.get_all()
        room_stats = []
        
        for room in rooms:
            stats = Statistics.get_by_room_and_date_range(room.id, start_date, end_date)
            total_appointments = sum(s.total_appointments for s in stats)
            total_duration = sum(s.total_duration for s in stats)
            avg_utilization = sum(s.utilization_rate for s in stats) / len(stats) if stats else 0
            
            room_stats.append({
                'room_id': room.id,
                'room_name': room.name,
                'total_appointments': total_appointments,
                'total_duration_minutes': total_duration,
                'avg_utilization_rate': round(avg_utilization, 2)
            })
        
        room_stats.sort(key=lambda x: x['total_appointments'], reverse=True)
        
        return room_stats[:limit]
    
    @staticmethod
    def get_candidate_statistics(candidate_id: int) -> Dict:
        appointments = Appointment.get_by_candidate(candidate_id)
        candidate = Candidate.get_by_id(candidate_id)
        
        if not candidate:
            return {'error': '候选人不存在'}
        
        total = len(appointments)
        completed = sum(1 for a in appointments if a.status == 'completed')
        cancelled = sum(1 for a in appointments if a.status == 'cancelled')
        no_show = sum(1 for a in appointments if a.status == 'no_show')
        
        total_duration = sum(a.get_duration_minutes() for a in appointments if a.status in ['completed', 'in_progress'])
        
        completion_rate = (completed / total * 100) if total > 0 else 0
        no_show_rate = (no_show / total * 100) if total > 0 else 0
        
        return {
            'candidate_id': candidate.id,
            'candidate_name': candidate.name,
            'total_appointments': total,
            'completed_appointments': completed,
            'cancelled_appointments': cancelled,
            'no_show_appointments': no_show,
            'total_duration_minutes': total_duration,
            'completion_rate': round(completion_rate, 2),
            'no_show_rate': round(no_show_rate, 2)
        }
    
    @staticmethod
    def export_statistics_to_dict(start_date: date, end_date: date) -> Dict:
        return {
            'export_date': datetime.now().isoformat(),
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            },
            'overall': StatisticsService.get_overall_statistics(start_date, end_date),
            'top_rooms': StatisticsService.get_top_rooms(start_date, end_date)
        }
