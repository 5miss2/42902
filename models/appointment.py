from datetime import date, datetime, time, timedelta
from typing import Optional, List, Dict
from database import db
import uuid


class Appointment:
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_NO_SHOW = 'no_show'
    
    def __init__(self, id: Optional[int] = None, room_id: int = 0, candidate_id: int = 0,
                 appointment_date: Optional[date] = None, start_time: Optional[time] = None,
                 end_time: Optional[time] = None, status: str = STATUS_PENDING,
                 check_in_time: Optional[datetime] = None, check_out_time: Optional[datetime] = None,
                 access_granted: bool = False, access_token: str = ""):
        self.id = id
        self.room_id = room_id
        self.candidate_id = candidate_id
        self.date = appointment_date or date.today()
        self.start_time = start_time or time(hour=9)
        self.end_time = end_time or time(hour=10)
        self.status = status
        self.check_in_time = check_in_time
        self.check_out_time = check_out_time
        self.access_granted = access_granted
        self.access_token = access_token
        self.created_at: Optional[datetime] = None
        self.updated_at: Optional[datetime] = None
    
    @staticmethod
    def _generate_unique_access_token(conn) -> str:
        max_attempts = 10
        for _ in range(max_attempts):
            token = str(uuid.uuid4())[:8].upper()
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id FROM appointments WHERE access_token = ? 
                AND status IN ('pending', 'confirmed', 'in_progress')
            ''', (token,))
            if cursor.fetchone() is None:
                return token
        return datetime.now().strftime('%H%M%S') + str(uuid.uuid4())[:2].upper()
    
    @staticmethod
    def create(room_id: int, candidate_id: int, date: date, 
               start_time: time, end_time: time) -> "Appointment":
        conn = db.connect()
        
        access_token = Appointment._generate_unique_access_token(conn)
        
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO appointments (room_id, candidate_id, date, start_time, end_time, 
                                      status, access_granted, access_token)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?)
        ''', (room_id, candidate_id, date.isoformat(), 
              start_time.strftime('%H:%M'), end_time.strftime('%H:%M'),
              Appointment.STATUS_PENDING, access_token))
        
        conn.commit()
        appointment_id = cursor.lastrowid
        
        return Appointment.get_by_id(appointment_id)
    
    @staticmethod
    def get_by_id(appointment_id: int) -> Optional["Appointment"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, room_id, candidate_id, date, start_time, end_time, status,
                   check_in_time, check_out_time, access_granted, access_token,
                   created_at, updated_at
            FROM appointments WHERE id = ?
        ''', (appointment_id,))
        
        row = cursor.fetchone()
        
        if row:
            return Appointment._row_to_object(row)
        
        return None
    
    @staticmethod
    def _row_to_object(row) -> "Appointment":
        appointment = Appointment()
        appointment.id = row['id']
        appointment.room_id = row['room_id']
        appointment.candidate_id = row['candidate_id']
        appointment.date = date.fromisoformat(row['date']) if row['date'] else None
        appointment.start_time = time.fromisoformat(row['start_time']) if row['start_time'] else None
        appointment.end_time = time.fromisoformat(row['end_time']) if row['end_time'] else None
        appointment.status = row['status']
        appointment.check_in_time = datetime.fromisoformat(row['check_in_time']) if row['check_in_time'] else None
        appointment.check_out_time = datetime.fromisoformat(row['check_out_time']) if row['check_out_time'] else None
        appointment.access_granted = bool(row['access_granted'])
        appointment.access_token = row['access_token'] or ''
        appointment.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
        appointment.updated_at = datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
        return appointment
    
    @staticmethod
    def get_by_room_and_date(room_id: int, appointment_date: date) -> List["Appointment"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, room_id, candidate_id, date, start_time, end_time, status,
                   check_in_time, check_out_time, access_granted, access_token,
                   created_at, updated_at
            FROM appointments WHERE room_id = ? AND date = ?
            ORDER BY start_time
        ''', (room_id, appointment_date.isoformat()))
        
        rows = cursor.fetchall()
        appointments = []
        
        for row in rows:
            appointments.append(Appointment._row_to_object(row))
        
        return appointments
    
    @staticmethod
    def get_by_candidate(candidate_id: int, status: Optional[str] = None) -> List["Appointment"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        if status:
            cursor.execute('''
                SELECT id, room_id, candidate_id, date, start_time, end_time, status,
                       check_in_time, check_out_time, access_granted, access_token,
                       created_at, updated_at
                FROM appointments WHERE candidate_id = ? AND status = ?
                ORDER BY date DESC, start_time DESC
            ''', (candidate_id, status))
        else:
            cursor.execute('''
                SELECT id, room_id, candidate_id, date, start_time, end_time, status,
                       check_in_time, check_out_time, access_granted, access_token,
                       created_at, updated_at
                FROM appointments WHERE candidate_id = ?
                ORDER BY date DESC, start_time DESC
            ''', (candidate_id,))
        
        rows = cursor.fetchall()
        appointments = []
        
        for row in rows:
            appointments.append(Appointment._row_to_object(row))
        
        return appointments
    
    @staticmethod
    def get_by_date(appointment_date: date) -> List["Appointment"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, room_id, candidate_id, date, start_time, end_time, status,
                   check_in_time, check_out_time, access_granted, access_token,
                   created_at, updated_at
            FROM appointments WHERE date = ?
            ORDER BY room_id, start_time
        ''', (appointment_date.isoformat(),))
        
        rows = cursor.fetchall()
        appointments = []
        
        for row in rows:
            appointments.append(Appointment._row_to_object(row))
        
        return appointments
    
    @staticmethod
    def get_by_status_and_date_range(statuses: List[str], start_date: date, 
                                      end_date: date) -> List["Appointment"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        placeholders = ', '.join(['?' for _ in statuses])
        query = f'''
            SELECT id, room_id, candidate_id, date, start_time, end_time, status,
                   check_in_time, check_out_time, access_granted, access_token,
                   created_at, updated_at
            FROM appointments 
            WHERE status IN ({placeholders}) AND date >= ? AND date <= ?
            ORDER BY date, start_time
        '''
        
        params = statuses + [start_date.isoformat(), end_date.isoformat()]
        cursor.execute(query, params)
        
        rows = cursor.fetchall()
        appointments = []
        
        for row in rows:
            appointments.append(Appointment._row_to_object(row))
        
        return appointments
    
    @staticmethod
    def get_conflicting_appointments(room_id: int, appointment_date: date,
                                      start_time: time, end_time: time) -> List["Appointment"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, room_id, candidate_id, date, start_time, end_time, status,
                   check_in_time, check_out_time, access_granted, access_token,
                   created_at, updated_at
            FROM appointments 
            WHERE room_id = ? 
            AND date = ?
            AND status IN ('pending', 'confirmed', 'in_progress')
            AND NOT (end_time <= ? OR start_time >= ?)
        ''', (room_id, appointment_date.isoformat(),
              start_time.strftime('%H:%M'), end_time.strftime('%H:%M')))
        
        rows = cursor.fetchall()
        appointments = []
        
        for row in rows:
            appointments.append(Appointment._row_to_object(row))
        
        return appointments
    
    def update(self) -> bool:
        if not self.id:
            return False
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE appointments
            SET room_id = ?, candidate_id = ?, date = ?, start_time = ?, end_time = ?,
                status = ?, check_in_time = ?, check_out_time = ?,
                access_granted = ?, access_token = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (self.room_id, self.candidate_id, 
              self.date.isoformat() if self.date else None,
              self.start_time.strftime('%H:%M') if self.start_time else None,
              self.end_time.strftime('%H:%M') if self.end_time else None,
              self.status,
              self.check_in_time.isoformat() if self.check_in_time else None,
              self.check_out_time.isoformat() if self.check_out_time else None,
              1 if self.access_granted else 0,
              self.access_token, self.id))
        
        conn.commit()
        return cursor.rowcount > 0
    
    def confirm(self) -> bool:
        self.status = self.STATUS_CONFIRMED
        return self.update()
    
    def cancel(self, reason: str = "") -> bool:
        self.status = self.STATUS_CANCELLED
        return self.update()
    
    def check_in(self) -> bool:
        self.status = self.STATUS_IN_PROGRESS
        self.check_in_time = datetime.now()
        return self.update()
    
    def check_out(self) -> bool:
        self.status = self.STATUS_COMPLETED
        self.check_out_time = datetime.now()
        return self.update()
    
    def mark_no_show(self) -> bool:
        self.status = self.STATUS_NO_SHOW
        return self.update()
    
    def grant_access(self) -> bool:
        self.access_granted = True
        return self.update()
    
    def revoke_access(self) -> bool:
        self.access_granted = False
        return self.update()
    
    def get_duration_minutes(self) -> int:
        if not self.start_time or not self.end_time:
            return 0
        
        start_minutes = self.start_time.hour * 60 + self.start_time.minute
        end_minutes = self.end_time.hour * 60 + self.end_time.minute
        
        return end_minutes - start_minutes
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'room_id': self.room_id,
            'candidate_id': self.candidate_id,
            'date': self.date.isoformat() if self.date else None,
            'start_time': self.start_time.strftime('%H:%M') if self.start_time else None,
            'end_time': self.end_time.strftime('%H:%M') if self.end_time else None,
            'status': self.status,
            'check_in_time': self.check_in_time.isoformat() if self.check_in_time else None,
            'check_out_time': self.check_out_time.isoformat() if self.check_out_time else None,
            'access_granted': self.access_granted,
            'access_token': self.access_token,
            'duration_minutes': self.get_duration_minutes(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
