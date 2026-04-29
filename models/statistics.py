from datetime import date, datetime
from typing import Optional, List, Dict
from database import db


class Statistics:
    def __init__(self, id: Optional[int] = None, stat_date: Optional[date] = None,
                 room_id: int = 0, total_appointments: int = 0,
                 completed_appointments: int = 0, cancelled_appointments: int = 0,
                 no_show_appointments: int = 0, total_duration: int = 0,
                 utilization_rate: float = 0.0):
        self.id = id
        self.date = stat_date or date.today()
        self.room_id = room_id
        self.total_appointments = total_appointments
        self.completed_appointments = completed_appointments
        self.cancelled_appointments = cancelled_appointments
        self.no_show_appointments = no_show_appointments
        self.total_duration = total_duration
        self.utilization_rate = utilization_rate
        self.created_at: Optional[datetime] = None
    
    @staticmethod
    def create(stat_date: date, room_id: int, total_appointments: int = 0,
               completed_appointments: int = 0, cancelled_appointments: int = 0,
               no_show_appointments: int = 0, total_duration: int = 0,
               utilization_rate: float = 0.0) -> "Statistics":
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO statistics (date, room_id, total_appointments, completed_appointments,
                                    cancelled_appointments, no_show_appointments, 
                                    total_duration, utilization_rate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (stat_date.isoformat(), room_id, total_appointments, completed_appointments,
              cancelled_appointments, no_show_appointments, total_duration, utilization_rate))
        
        conn.commit()
        stats_id = cursor.lastrowid
        
        return Statistics.get_by_id(stats_id)
    
    @staticmethod
    def get_by_id(stats_id: int) -> Optional["Statistics"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, date, room_id, total_appointments, completed_appointments,
                   cancelled_appointments, no_show_appointments, total_duration,
                   utilization_rate, created_at
            FROM statistics WHERE id = ?
        ''', (stats_id,))
        
        row = cursor.fetchone()
        
        if row:
            return Statistics._row_to_object(row)
        
        return None
    
    @staticmethod
    def _row_to_object(row) -> "Statistics":
        stats = Statistics()
        stats.id = row['id']
        stats.date = date.fromisoformat(row['date']) if row['date'] else None
        stats.room_id = row['room_id']
        stats.total_appointments = row['total_appointments']
        stats.completed_appointments = row['completed_appointments']
        stats.cancelled_appointments = row['cancelled_appointments']
        stats.no_show_appointments = row['no_show_appointments']
        stats.total_duration = row['total_duration']
        stats.utilization_rate = row['utilization_rate']
        stats.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
        return stats
    
    @staticmethod
    def get_by_date_and_room(stat_date: date, room_id: int) -> Optional["Statistics"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, date, room_id, total_appointments, completed_appointments,
                   cancelled_appointments, no_show_appointments, total_duration,
                   utilization_rate, created_at
            FROM statistics WHERE date = ? AND room_id = ?
        ''', (stat_date.isoformat(), room_id))
        
        row = cursor.fetchone()
        
        if row:
            return Statistics._row_to_object(row)
        
        return None
    
    @staticmethod
    def get_by_room_and_date_range(room_id: int, start_date: date,
                                    end_date: date) -> List["Statistics"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, date, room_id, total_appointments, completed_appointments,
                   cancelled_appointments, no_show_appointments, total_duration,
                   utilization_rate, created_at
            FROM statistics 
            WHERE room_id = ? AND date >= ? AND date <= ?
            ORDER BY date
        ''', (room_id, start_date.isoformat(), end_date.isoformat()))
        
        rows = cursor.fetchall()
        stats_list = []
        
        for row in rows:
            stats_list.append(Statistics._row_to_object(row))
        
        return stats_list
    
    @staticmethod
    def get_by_date_range(start_date: date, end_date: date) -> List["Statistics"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, date, room_id, total_appointments, completed_appointments,
                   cancelled_appointments, no_show_appointments, total_duration,
                   utilization_rate, created_at
            FROM statistics 
            WHERE date >= ? AND date <= ?
            ORDER BY date, room_id
        ''', (start_date.isoformat(), end_date.isoformat()))
        
        rows = cursor.fetchall()
        stats_list = []
        
        for row in rows:
            stats_list.append(Statistics._row_to_object(row))
        
        return stats_list
    
    def update(self) -> bool:
        if not self.id:
            return False
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE statistics
            SET total_appointments = ?, completed_appointments = ?, 
                cancelled_appointments = ?, no_show_appointments = ?,
                total_duration = ?, utilization_rate = ?
            WHERE id = ?
        ''', (self.total_appointments, self.completed_appointments,
              self.cancelled_appointments, self.no_show_appointments,
              self.total_duration, self.utilization_rate, self.id))
        
        conn.commit()
        return cursor.rowcount > 0
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'date': self.date.isoformat() if self.date else None,
            'room_id': self.room_id,
            'total_appointments': self.total_appointments,
            'completed_appointments': self.completed_appointments,
            'cancelled_appointments': self.cancelled_appointments,
            'no_show_appointments': self.no_show_appointments,
            'total_duration_minutes': self.total_duration,
            'utilization_rate': self.utilization_rate,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
