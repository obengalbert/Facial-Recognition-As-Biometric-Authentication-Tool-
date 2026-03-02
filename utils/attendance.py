"""
Attendance module - Compatible with optimized face recognition system.
No major changes needed, works with both old and new encodings.
"""

from datetime import datetime
import uuid
from utils.firebase_service import FirebaseService


class AttendanceManager:
    """Handles attendance operations for the face recognition system."""
    
    @staticmethod
    def mark_attendance(student_id, course="default", session_id=None):
        """
        Mark attendance for a student.
        
        Args:
            student_id: Student identifier
            course: Course identifier
            session_id: Session identifier (optional, generates one if not provided)
        
        Returns:
            dict: Attendance record or None if error
        """
        if not session_id:
            session_id = str(uuid.uuid4())
        
        date = datetime.now().strftime('%Y-%m-%d')
        time = datetime.now().strftime('%H:%M:%S')
        
        attendance_data = {
            'student_id': student_id,
            'course': course,
            'session_id': session_id,
            'date': date,
            'time': time,
            'timestamp': datetime.now().isoformat(),
            'method': 'face_recognition',  # Updated from face_login
            'system': 'BlazeFace+ArcFace'   # Added system identifier
        }
        
        if FirebaseService.mark_attendance(date, course, student_id, session_id, attendance_data):
            print(f"✅ Attendance marked: {student_id} ({course})")
            return attendance_data
        
        print(f"❌ Failed to mark attendance: {student_id}")
        return None
    
    @staticmethod
    def get_student_attendance(student_id, date=None, course=None):
        """
        Get attendance records for a student.
        
        Args:
            student_id: Student identifier
            date: Date filter (optional)
            course: Course filter (optional)
        
        Returns:
            dict: Attendance records
        """
        attendance_data = FirebaseService.get_attendance(
            date=date, 
            course=course, 
            student_id=student_id
        )
        
        if attendance_data:
            count = sum(len(sessions) for sessions in attendance_data.values()) \
                   if isinstance(attendance_data, dict) else 0
            print(f"📊 Retrieved {count} attendance records for: {student_id}")
        
        return attendance_data
    
    @staticmethod
    def get_course_attendance(course, date=None):
        """
        Get attendance records for a course.
        
        Args:
            course: Course identifier
            date: Date filter (optional)
        
        Returns:
            dict: Attendance records
        """
        attendance_data = FirebaseService.get_attendance(date=date, course=course)
        
        if attendance_data:
            print(f"📊 Retrieved attendance for course: {course}")
        
        return attendance_data
    
    @staticmethod
    def get_todays_attendance_list(course):
        """
        Get list of students who attended today for a course.
        
        Args:
            course: Course identifier
        
        Returns:
            list: List of student IDs who attended today
        """
        date = datetime.now().strftime('%Y-%m-%d')
        attendance_data = FirebaseService.get_attendance(date=date, course=course)
        
        student_list = []
        if attendance_data and isinstance(attendance_data, dict):
            # Extract unique student IDs
            for key, value in attendance_data.items():
                if isinstance(value, dict):
                    # Could be student_id -> sessions or course -> students
                    for subkey, subvalue in value.items():
                        if isinstance(subvalue, dict) and 'student_id' in subvalue:
                            sid = subvalue['student_id']
                            if sid not in student_list:
                                student_list.append(sid)
                        elif subkey not in student_list:
                            student_list.append(subkey)
        
        print(f"📊 {len(student_list)} students attended today ({course})")
        return student_list
    
    @staticmethod
    def create_session(lecturer_id, course, session_name=None):
        """
        Create a class session.
        
        Args:
            lecturer_id: Lecturer identifier
            course: Course identifier
            session_name: Session name (optional)
        
        Returns:
            str: Session ID
        """
        session_data = {
            'lecturer_id': lecturer_id,
            'course': course,
            'session_name': session_name or f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            'start_time': datetime.now().isoformat(),
            'status': 'active',
            'system': 'BlazeFace+ArcFace'  # Added system identifier
        }
        
        session_id = FirebaseService.create_session(lecturer_id, course, session_data)
        
        if session_id:
            print(f"✅ Session created: {session_id} ({course})")
        else:
            print(f"❌ Failed to create session for: {course}")
        
        return session_id
    
    @staticmethod
    def stop_session(lecturer_id, course, session_id):
        """
        Stop a class session.
        
        Args:
            lecturer_id: Lecturer identifier
            course: Course identifier
            session_id: Session identifier
        
        Returns:
            bool: True if successful
        """
        try:
            sessions_ref = FirebaseService.get_ref('sessions') \
                .child(lecturer_id).child(course).child(session_id)
            
            sessions_ref.update({
                'status': 'ended',
                'end_time': datetime.now().isoformat()
            })
            
            print(f"✅ Session stopped: {session_id} ({course})")
            return True
            
        except Exception as e:
            print(f"❌ Error stopping session: {e}")
            return False
    
    @staticmethod
    def get_active_sessions(lecturer_id=None):
        """
        Get active sessions.
        
        Args:
            lecturer_id: Lecturer identifier (optional)
        
        Returns:
            dict: Active sessions
        """
        sessions = FirebaseService.get_active_sessions(lecturer_id=lecturer_id)
        
        # Filter for active sessions
        active_sessions = {}
        
        if lecturer_id and isinstance(sessions, dict):
            # Single lecturer
            for course, course_sessions in sessions.items():
                if isinstance(course_sessions, dict):
                    for sid, session_data in course_sessions.items():
                        if isinstance(session_data, dict) and \
                           session_data.get('status') == 'active':
                            if course not in active_sessions:
                                active_sessions[course] = {}
                            active_sessions[course][sid] = session_data
        elif isinstance(sessions, dict):
            # All lecturers
            for lid, lecturer_sessions in sessions.items():
                if isinstance(lecturer_sessions, dict):
                    for course, course_sessions in lecturer_sessions.items():
                        if isinstance(course_sessions, dict):
                            for sid, session_data in course_sessions.items():
                                if isinstance(session_data, dict) and \
                                   session_data.get('status') == 'active':
                                    if lid not in active_sessions:
                                        active_sessions[lid] = {}
                                    if course not in active_sessions[lid]:
                                        active_sessions[lid][course] = {}
                                    active_sessions[lid][course][sid] = session_data
        
        active_count = sum(
            len(sessions) for sessions in active_sessions.values()
        ) if isinstance(active_sessions, dict) else 0
        
        print(f"📊 {active_count} active sessions found")
        return active_sessions