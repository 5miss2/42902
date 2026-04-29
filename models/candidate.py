from datetime import date, datetime
from typing import Optional, List, Dict
from database import db


class Candidate:
    def __init__(self, id: Optional[int] = None, name: str = "", phone: str = "", 
                 email: str = "", id_card: str = "", company: str = "", 
                 position: str = "", status: str = "active"):
        self.id = id
        self.name = name
        self.phone = phone
        self.email = email
        self.id_card = id_card
        self.company = company
        self.position = position
        self.status = status
        self.created_at: Optional[datetime] = None
        self.updated_at: Optional[datetime] = None
    
    @staticmethod
    def create(name: str, phone: str, email: str = "", id_card: str = "",
               company: str = "", position: str = "") -> "Candidate":
        conn = db.connect()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO candidates (name, phone, email, id_card, company, position, status)
                VALUES (?, ?, ?, ?, ?, ?, 'active')
            ''', (name, phone, email, id_card, company, position))
            
            conn.commit()
            candidate_id = cursor.lastrowid
            
            return Candidate.get_by_id(candidate_id)
        except Exception as e:
            existing = Candidate.get_by_phone_or_email(phone, email)
            if existing:
                return existing
            raise e
    
    @staticmethod
    def get_by_id(candidate_id: int) -> Optional["Candidate"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, phone, email, id_card, company, position, status, created_at, updated_at
            FROM candidates WHERE id = ?
        ''', (candidate_id,))
        
        row = cursor.fetchone()
        
        if row:
            candidate = Candidate()
            candidate.id = row['id']
            candidate.name = row['name']
            candidate.phone = row['phone']
            candidate.email = row['email']
            candidate.id_card = row['id_card']
            candidate.company = row['company']
            candidate.position = row['position']
            candidate.status = row['status']
            candidate.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            candidate.updated_at = datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            return candidate
        
        return None
    
    @staticmethod
    def get_by_phone_or_email(phone: str, email: str = "") -> Optional["Candidate"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        if email:
            cursor.execute('''
                SELECT id, name, phone, email, id_card, company, position, status, created_at, updated_at
                FROM candidates WHERE phone = ? OR email = ?
            ''', (phone, email))
        else:
            cursor.execute('''
                SELECT id, name, phone, email, id_card, company, position, status, created_at, updated_at
                FROM candidates WHERE phone = ?
            ''', (phone,))
        
        row = cursor.fetchone()
        
        if row:
            candidate = Candidate()
            candidate.id = row['id']
            candidate.name = row['name']
            candidate.phone = row['phone']
            candidate.email = row['email']
            candidate.id_card = row['id_card']
            candidate.company = row['company']
            candidate.position = row['position']
            candidate.status = row['status']
            candidate.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            candidate.updated_at = datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            return candidate
        
        return None
    
    @staticmethod
    def get_all(status: Optional[str] = None) -> List["Candidate"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        if status:
            cursor.execute('''
                SELECT id, name, phone, email, id_card, company, position, status, created_at, updated_at
                FROM candidates WHERE status = ?
                ORDER BY name
            ''', (status,))
        else:
            cursor.execute('''
                SELECT id, name, phone, email, id_card, company, position, status, created_at, updated_at
                FROM candidates ORDER BY name
            ''')
        
        rows = cursor.fetchall()
        candidates = []
        
        for row in rows:
            candidate = Candidate()
            candidate.id = row['id']
            candidate.name = row['name']
            candidate.phone = row['phone']
            candidate.email = row['email']
            candidate.id_card = row['id_card']
            candidate.company = row['company']
            candidate.position = row['position']
            candidate.status = row['status']
            candidate.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            candidate.updated_at = datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
            candidates.append(candidate)
        
        return candidates
    
    def update(self) -> bool:
        if not self.id:
            return False
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE candidates
            SET name = ?, phone = ?, email = ?, id_card = ?, company = ?, 
                position = ?, status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (self.name, self.phone, self.email, self.id_card, 
              self.company, self.position, self.status, self.id))
        
        conn.commit()
        return cursor.rowcount > 0
    
    def deactivate(self) -> bool:
        self.status = 'inactive'
        return self.update()
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'phone': self.phone,
            'email': self.email,
            'id_card': self.id_card,
            'company': self.company,
            'position': self.position,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
