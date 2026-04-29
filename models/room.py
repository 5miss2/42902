from datetime import date, datetime, time
from typing import Optional, List, Dict
from database import db


class InterviewRoom:
    def __init__(self, id: Optional[int] = None, name: str = "", location: str = "", 
                 capacity: int = 2, equipment: str = "", status: str = "available"):
        self.id = id
        self.name = name
        self.location = location
        self.capacity = capacity
        self.equipment = equipment
        self.status = status
        self.created_at: Optional[datetime] = None
        self.updated_at: Optional[datetime] = None
    
    @staticmethod
    def create(name: str, location: str = "", capacity: int = 2, 
               equipment: str = "") -> "InterviewRoom":
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO interview_rooms (name, location, capacity, equipment, status)
            VALUES (?, ?, ?, ?, 'available')
        ''', (name, location, capacity, equipment))
        
        conn.commit()
        room_id = cursor.lastrowid
        
        return InterviewRoom.get_by_id(room_id)
    
    @staticmethod
    def get_by_id(room_id: int) -> Optional["InterviewRoom"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, location, capacity, equipment, status, created_at, updated_at
            FROM interview_rooms WHERE id = ?
        ''', (room_id,))
        
        row = cursor.fetchone()
        
        if row:
            room = InterviewRoom()
            room.id = row['id']
            room.name = row['name']
            room.location = row['location']
            room.capacity = row['capacity']
            room.equipment = row['equipment']
            room.status = row['status']
            room.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            room.updated_at = datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            return room
        
        return None
    
    @staticmethod
    def get_by_name(name: str) -> Optional["InterviewRoom"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, location, capacity, equipment, status, created_at, updated_at
            FROM interview_rooms WHERE name = ?
        ''', (name,))
        
        row = cursor.fetchone()
        
        if row:
            room = InterviewRoom()
            room.id = row['id']
            room.name = row['name']
            room.location = row['location']
            room.capacity = row['capacity']
            room.equipment = row['equipment']
            room.status = row['status']
            room.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            room.updated_at = datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            return room
        
        return None
    
    @staticmethod
    def get_all(status: Optional[str] = None) -> List["InterviewRoom"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        if status:
            cursor.execute('''
                SELECT id, name, location, capacity, equipment, status, created_at, updated_at
                FROM interview_rooms WHERE status = ?
                ORDER BY name
            ''', (status,))
        else:
            cursor.execute('''
                SELECT id, name, location, capacity, equipment, status, created_at, updated_at
                FROM interview_rooms ORDER BY name
            ''')
        
        rows = cursor.fetchall()
        rooms = []
        
        for row in rows:
            room = InterviewRoom()
            room.id = row['id']
            room.name = row['name']
            room.location = row['location']
            room.capacity = row['capacity']
            room.equipment = row['equipment']
            room.status = row['status']
            room.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            room.updated_at = datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            rooms.append(room)
        
        return rooms
    
    def update(self) -> bool:
        if not self.id:
            return False
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE interview_rooms
            SET name = ?, location = ?, capacity = ?, equipment = ?, 
                status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (self.name, self.location, self.capacity, self.equipment, 
              self.status, self.id))
        
        conn.commit()
        return cursor.rowcount > 0
    
    def delete(self) -> bool:
        if not self.id:
            return False
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM interview_rooms WHERE id = ?
        ''', (self.id,))
        
        conn.commit()
        return cursor.rowcount > 0
    
    def is_available(self, appointment_date: date, start_time: time, 
                     end_time: time) -> bool:
        if self.status != 'available':
            return False
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id FROM appointments 
            WHERE room_id = ? 
            AND date = ?
            AND status IN ('pending', 'confirmed', 'in_progress')
            AND NOT (end_time <= ? OR start_time >= ?)
        ''', (self.id, appointment_date.isoformat(),
              start_time.strftime('%H:%M'), end_time.strftime('%H:%M')))
        
        return cursor.fetchone() is None
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'location': self.location,
            'capacity': self.capacity,
            'equipment': self.equipment,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
