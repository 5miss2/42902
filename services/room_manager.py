from typing import List, Optional, Dict, Tuple
from models.room import InterviewRoom


class RoomManager:
    @staticmethod
    def add_room(name: str, location: str = "", capacity: int = 2,
                 equipment: str = "") -> Tuple[bool, str, Optional[InterviewRoom]]:
        existing = InterviewRoom.get_by_name(name)
        if existing:
            return False, f"面试间 '{name}' 已存在", existing
        
        room = InterviewRoom.create(name, location, capacity, equipment)
        
        if room:
            return True, "面试间创建成功", room
        
        return False, "创建失败，请稍后重试", None
    
    @staticmethod
    def update_room(room_id: int, name: Optional[str] = None,
                    location: Optional[str] = None, capacity: Optional[int] = None,
                    equipment: Optional[str] = None, status: Optional[str] = None) -> Tuple[bool, str]:
        room = InterviewRoom.get_by_id(room_id)
        
        if not room:
            return False, "面试间不存在"
        
        if name:
            existing = InterviewRoom.get_by_name(name)
            if existing and existing.id != room_id:
                return False, f"面试间名称 '{name}' 已被使用"
            room.name = name
        
        if location is not None:
            room.location = location
        
        if capacity is not None and capacity > 0:
            room.capacity = capacity
        
        if equipment is not None:
            room.equipment = equipment
        
        if status:
            valid_statuses = ['available', 'maintenance', 'unavailable']
            if status not in valid_statuses:
                return False, f"无效的状态: {status}。有效状态: {valid_statuses}"
            room.status = status
        
        success = room.update()
        
        if success:
            return True, "面试间更新成功"
        
        return False, "更新失败"
    
    @staticmethod
    def remove_room(room_id: int) -> Tuple[bool, str]:
        room = InterviewRoom.get_by_id(room_id)
        
        if not room:
            return False, "面试间不存在"
        
        success = room.delete()
        
        if success:
            return True, "面试间已删除"
        
        return False, "删除失败"
    
    @staticmethod
    def get_room(room_id: int) -> Optional[InterviewRoom]:
        return InterviewRoom.get_by_id(room_id)
    
    @staticmethod
    def get_room_by_name(name: str) -> Optional[InterviewRoom]:
        return InterviewRoom.get_by_name(name)
    
    @staticmethod
    def list_rooms(status: Optional[str] = None) -> List[InterviewRoom]:
        return InterviewRoom.get_all(status)
    
    @staticmethod
    def list_available_rooms() -> List[InterviewRoom]:
        return InterviewRoom.get_all('available')
    
    @staticmethod
    def set_room_maintenance(room_id: int) -> Tuple[bool, str]:
        return RoomManager.update_room(room_id, status='maintenance')
    
    @staticmethod
    def set_room_available(room_id: int) -> Tuple[bool, str]:
        return RoomManager.update_room(room_id, status='available')
    
    @staticmethod
    def set_room_unavailable(room_id: int) -> Tuple[bool, str]:
        return RoomManager.update_room(room_id, status='unavailable')
    
    @staticmethod
    def get_room_info(room_id: int) -> Optional[Dict]:
        room = InterviewRoom.get_by_id(room_id)
        
        if not room:
            return None
        
        return room.to_dict()
    
    @staticmethod
    def get_all_rooms_info() -> List[Dict]:
        rooms = InterviewRoom.get_all()
        return [room.to_dict() for room in rooms]
