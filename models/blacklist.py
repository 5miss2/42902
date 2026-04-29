from datetime import date, datetime
from typing import Optional, List, Dict
from database import db


class Blacklist:
    def __init__(self, id: Optional[int] = None, candidate_id: int = 0, 
                 reason: str = "", start_date: Optional[date] = None, 
                 end_date: Optional[date] = None, is_permanent: bool = False, 
                 status: str = "active"):
        self.id = id
        self.candidate_id = candidate_id
        self.reason = reason
        self.start_date = start_date or date.today()
        self.end_date = end_date
        self.is_permanent = is_permanent
        self.status = status
        self.created_at: Optional[datetime] = None
    
    @staticmethod
    def add(candidate_id: int, reason: str, ban_days: int = 30, 
            is_permanent: bool = False) -> "Blacklist":
        conn = db.connect()
        cursor = conn.cursor()
        
        start_date = date.today()
        end_date = None if is_permanent else start_date.replace(day=start_date.day + ban_days) if start_date.day + ban_days <= 31 else start_date
        
        cursor.execute('''
            INSERT INTO blacklist (candidate_id, reason, start_date, end_date, is_permanent, status)
            VALUES (?, ?, ?, ?, ?, 'active')
        ''', (candidate_id, reason, start_date.isoformat(), 
              end_date.isoformat() if end_date else None, 1 if is_permanent else 0))
        
        conn.commit()
        blacklist_id = cursor.lastrowid
        
        return Blacklist.get_by_id(blacklist_id)
    
    @staticmethod
    def get_by_id(blacklist_id: int) -> Optional["Blacklist"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, candidate_id, reason, start_date, end_date, is_permanent, status, created_at
            FROM blacklist WHERE id = ?
        ''', (blacklist_id,))
        
        row = cursor.fetchone()
        
        if row:
            blacklist = Blacklist()
            blacklist.id = row['id']
            blacklist.candidate_id = row['candidate_id']
            blacklist.reason = row['reason']
            blacklist.start_date = date.fromisoformat(row['start_date']) if row['start_date'] else None
            blacklist.end_date = date.fromisoformat(row['end_date']) if row['end_date'] else None
            blacklist.is_permanent = bool(row['is_permanent'])
            blacklist.status = row['status']
            blacklist.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            return blacklist
        
        return None
    
    @staticmethod
    def get_by_candidate(candidate_id: int, active_only: bool = True) -> List["Blacklist"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        if active_only:
            cursor.execute('''
                SELECT id, candidate_id, reason, start_date, end_date, is_permanent, status, created_at
                FROM blacklist 
                WHERE candidate_id = ? AND status = 'active'
                ORDER BY created_at DESC
            ''', (candidate_id,))
        else:
            cursor.execute('''
                SELECT id, candidate_id, reason, start_date, end_date, is_permanent, status, created_at
                FROM blacklist 
                WHERE candidate_id = ?
                ORDER BY created_at DESC
            ''', (candidate_id,))
        
        rows = cursor.fetchall()
        blacklists = []
        
        for row in rows:
            blacklist = Blacklist()
            blacklist.id = row['id']
            blacklist.candidate_id = row['candidate_id']
            blacklist.reason = row['reason']
            blacklist.start_date = date.fromisoformat(row['start_date']) if row['start_date'] else None
            blacklist.end_date = date.fromisoformat(row['end_date']) if row['end_date'] else None
            blacklist.is_permanent = bool(row['is_permanent'])
            blacklist.status = row['status']
            blacklist.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            blacklists.append(blacklist)
        
        return blacklists
    
    @staticmethod
    def is_blacklisted(candidate_id: int) -> bool:
        conn = db.connect()
        cursor = conn.cursor()
        
        today = date.today()
        
        cursor.execute('''
            SELECT id FROM blacklist 
            WHERE candidate_id = ? 
            AND status = 'active'
            AND (is_permanent = 1 OR (end_date IS NULL OR date(end_date) >= date(?)))
        ''', (candidate_id, today.isoformat()))
        
        return cursor.fetchone() is not None
    
    @staticmethod
    def get_all(status: Optional[str] = None) -> List["Blacklist"]:
        conn = db.connect()
        cursor = conn.cursor()
        
        if status:
            cursor.execute('''
                SELECT id, candidate_id, reason, start_date, end_date, is_permanent, status, created_at
                FROM blacklist WHERE status = ?
                ORDER BY created_at DESC
            ''', (status,))
        else:
            cursor.execute('''
                SELECT id, candidate_id, reason, start_date, end_date, is_permanent, status, created_at
                FROM blacklist ORDER BY created_at DESC
            ''')
        
        rows = cursor.fetchall()
        blacklists = []
        
        for row in rows:
            blacklist = Blacklist()
            blacklist.id = row['id']
            blacklist.candidate_id = row['candidate_id']
            blacklist.reason = row['reason']
            blacklist.start_date = date.fromisoformat(row['start_date']) if row['start_date'] else None
            blacklist.end_date = date.fromisoformat(row['end_date']) if row['end_date'] else None
            blacklist.is_permanent = bool(row['is_permanent'])
            blacklist.status = row['status']
            blacklist.created_at = datetime.fromisoformat(row['created_at']) if row['created_at'] else None
            blacklists.append(blacklist)
        
        return blacklists
    
    def release(self) -> bool:
        if not self.id:
            return False
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE blacklist SET status = 'released' WHERE id = ?
        ''', (self.id,))
        
        conn.commit()
        return cursor.rowcount > 0
    
    def update(self) -> bool:
        if not self.id:
            return False
        
        conn = db.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE blacklist
            SET reason = ?, end_date = ?, is_permanent = ?, status = ?
            WHERE id = ?
        ''', (self.reason, self.end_date.isoformat() if self.end_date else None,
              1 if self.is_permanent else 0, self.status, self.id))
        
        conn.commit()
        return cursor.rowcount > 0
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'reason': self.reason,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'is_permanent': self.is_permanent,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
