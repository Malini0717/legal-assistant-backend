"""
Firebase Chat History Service
Stores all conversations in Firestore with auto-categorization
FIXED VERSION with proper credential handling
"""

import firebase_admin
from firebase_admin import credentials, firestore
from typing import List, Optional, Dict
from datetime import datetime
import re
import os

class FirebaseChatHistoryService:
    """Service for managing chat history in Firestore"""
    
    def __init__(self):
        """Initialize Firebase connection"""
        self._db = None
        self._chats_collection = None
        self._initialize_firebase()
    
    def _initialize_firebase(self):
        """Initialize Firebase with proper error handling"""
        try:
            # Check if Firebase is already initialized
            firebase_admin.get_app()
            print("✅ Firebase already initialized")
        except ValueError:
            # Initialize Firebase if not already done
            # Option 1: Using service account JSON file (multiple paths)
            possible_paths = [
                os.path.join(os.path.dirname(__file__), "..", "..", "firebase-credentials.json"),
                "firebase-credentials.json",
                os.path.join(os.getcwd(), "firebase-credentials.json"),
            ]
            
            cred_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    cred_path = path
                    break
            
            if cred_path:
                print(f"✅ Using Firebase credentials from: {cred_path}")
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
            # Option 2: Using environment variable path
            elif os.getenv('GOOGLE_APPLICATION_CREDENTIALS'):
                cred_env_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
                print(f"✅ Using GOOGLE_APPLICATION_CREDENTIALS: {cred_env_path}")
                firebase_admin.initialize_app()
            else:
                error_msg = (
                    "\n" + "="*60 + "\n"
                    "❌ Firebase credentials not found!\n"
                    "\n"
                    "Please do ONE of the following:\n"
                    "\n"
                    "1. Download firebase-credentials.json:\n"
                    "   - Go to Firebase Console → Project Settings → Service Accounts\n"
                    "   - Click 'Generate New Private Key'\n"
                    "   - Save as 'firebase-credentials.json' in your backend root\n"
                    f"   - Expected location: {os.path.join(os.getcwd(), 'firebase-credentials.json')}\n"
                    "\n"
                    "2. Set environment variable:\n"
                    "   - Set GOOGLE_APPLICATION_CREDENTIALS to path of your credentials file\n"
                    "\n"
                    "="*60
                )
                raise Exception(error_msg)
    
    @property
    def db(self):
        """Lazy load Firestore client"""
        if self._db is None:
            self._db = firestore.client()
        return self._db
    
    @property
    def chats_collection(self):
        """Lazy load chats collection"""
        if self._chats_collection is None:
            self._chats_collection = self.db.collection('chat_history')
        return self._chats_collection
    
    def generate_title_from_message(self, first_message: str, dispute_type: str = None) -> str:
        """Generate a meaningful title from the first user message"""
        # Clean the message
        message = first_message.strip()
        
        # If message is too short, use dispute type
        if len(message) < 10 and dispute_type:
            type_titles = {
                'family': 'Family Law Matter',
                'employment': 'Employment Dispute',
                'tenancy': 'Tenancy Issue',
                'check_bounce': 'Check Bounce Case',
                'consumer': 'Consumer Complaint'
            }
            return type_titles.get(dispute_type, 'Legal Consultation')
        
        # Extract key phrases for title
        if len(message) > 60:
            # Try to get first sentence
            sentences = re.split(r'[.!?]', message)
            if sentences and len(sentences[0]) > 0:
                title = sentences[0].strip()
                if len(title) > 60:
                    title = title[:57] + "..."
                return title
            else:
                return message[:57] + "..."
        
        return message
    
    def save_or_update_chat(
        self,
        session_id: str,
        messages: List[Dict],
        dispute_type: Optional[str] = None,
        claim_amount: Optional[int] = None,
        evidence_count: int = 0,
        is_analyzed: bool = False,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """Save new chat or update existing one in Firestore"""
        try:
            chat_ref = self.chats_collection.document(session_id)
            chat_doc = chat_ref.get()
            
            current_time = firestore.SERVER_TIMESTAMP
            
            if chat_doc.exists:
                # Update existing chat
                update_data = {
                    'messages': messages,
                    'updated_at': current_time,
                    'message_count': len(messages)
                }
                
                # Update optional fields if provided
                if dispute_type:
                    update_data['dispute_type'] = dispute_type
                if claim_amount is not None:
                    update_data['claim_amount'] = claim_amount
                if evidence_count > 0:
                    update_data['evidence_count'] = evidence_count
                if is_analyzed:
                    update_data['is_analyzed'] = is_analyzed
                if metadata:
                    update_data['metadata'] = metadata
                
                chat_ref.update(update_data)
                
                # Get updated document
                updated_doc = chat_ref.get()
                return updated_doc.to_dict()
                
            else:
                # Create new chat
                # Generate title from first user message
                first_user_message = next(
                    (msg['content'] for msg in messages if msg.get('role') == 'user'),
                    "New Conversation"
                )
                
                title = self.generate_title_from_message(first_user_message, dispute_type)
                
                chat_data = {
                    'session_id': session_id,
                    'title': title,
                    'dispute_type': dispute_type,
                    'messages': messages,
                    'claim_amount': claim_amount,
                    'evidence_count': evidence_count,
                    'is_analyzed': is_analyzed,
                    'metadata': metadata or {},
                    'created_at': current_time,
                    'updated_at': current_time,
                    'message_count': len(messages)
                }
                
                chat_ref.set(chat_data)
                
                # Get created document
                created_doc = chat_ref.get()
                return created_doc.to_dict()
            
        except Exception as e:
            print(f"❌ Error saving chat to Firebase: {str(e)}")
            raise
    
    def get_chat(self, session_id: str) -> Optional[Dict]:
        """Get a specific chat by session_id"""
        try:
            chat_ref = self.chats_collection.document(session_id)
            chat_doc = chat_ref.get()
            
            if chat_doc.exists:
                return chat_doc.to_dict()
            return None
            
        except Exception as e:
            print(f"❌ Error getting chat from Firebase: {str(e)}")
            return None
    
    def get_all_chats(self, limit: int = 100) -> List[Dict]:
        """Get all chats, sorted by most recent"""
        try:
            chats_query = self.chats_collection\
                .order_by('updated_at', direction=firestore.Query.DESCENDING)\
                .limit(limit)
            
            chats = []
            for doc in chats_query.stream():
                chat_data = doc.to_dict()
                chat_data['id'] = doc.id
                chats.append(chat_data)
            
            return chats
            
        except Exception as e:
            print(f"❌ Error getting all chats from Firebase: {str(e)}")
            return []
    
    def get_chats_by_type(self, dispute_type: str, limit: int = 50) -> List[Dict]:
        """Get chats filtered by dispute type"""
        try:
            chats_query = self.chats_collection\
                .where('dispute_type', '==', dispute_type)\
                .order_by('updated_at', direction=firestore.Query.DESCENDING)\
                .limit(limit)
            
            chats = []
            for doc in chats_query.stream():
                chat_data = doc.to_dict()
                chat_data['id'] = doc.id
                chats.append(chat_data)
            
            return chats
            
        except Exception as e:
            print(f"❌ Error getting chats by type from Firebase: {str(e)}")
            return []
    
    def search_chats(self, query: str, limit: int = 20) -> List[Dict]:
        """
        Search chats by title
        Note: Firestore doesn't support full-text search natively
        This is a basic implementation
        """
        try:
            # Get all chats and filter in Python
            all_chats = self.get_all_chats(limit=200)
            
            query_lower = query.lower()
            matching_chats = [
                chat for chat in all_chats
                if query_lower in chat.get('title', '').lower()
            ]
            
            return matching_chats[:limit]
            
        except Exception as e:
            print(f"❌ Error searching chats: {str(e)}")
            return []
    
    def delete_chat(self, session_id: str) -> bool:
        """Delete a chat"""
        try:
            chat_ref = self.chats_collection.document(session_id)
            chat_ref.delete()
            return True
            
        except Exception as e:
            print(f"❌ Error deleting chat from Firebase: {str(e)}")
            return False
    
    def update_title(self, session_id: str, new_title: str) -> bool:
        """Update chat title"""
        try:
            chat_ref = self.chats_collection.document(session_id)
            chat_ref.update({
                'title': new_title,
                'updated_at': firestore.SERVER_TIMESTAMP
            })
            return True
            
        except Exception as e:
            print(f"❌ Error updating title in Firebase: {str(e)}")
            return False
    
    def get_chats_grouped_by_type(self) -> Dict[str, List[Dict]]:
        """Get all chats grouped by dispute type for sidebar"""
        try:
            all_chats = self.get_all_chats(limit=200)
            
            grouped = {
                'family': [],
                'employment': [],
                'tenancy': [],
                'check_bounce': [],
                'consumer': [],
                'uncategorized': []
            }
            
            for chat in all_chats:
                # Create preview
                preview = {
                    'session_id': chat.get('session_id'),
                    'title': chat.get('title'),
                    'dispute_type': chat.get('dispute_type'),
                    'created_at': chat.get('created_at'),
                    'updated_at': chat.get('updated_at'),
                    'message_count': chat.get('message_count', 0),
                    'is_analyzed': chat.get('is_analyzed', False)
                }
                
                dispute_type = chat.get('dispute_type') or 'uncategorized'
                
                if dispute_type in grouped:
                    grouped[dispute_type].append(preview)
                else:
                    grouped['uncategorized'].append(preview)
            
            return grouped
            
        except Exception as e:
            print(f"❌ Error grouping chats: {str(e)}")
            return {
                'family': [],
                'employment': [],
                'tenancy': [],
                'check_bounce': [],
                'consumer': [],
                'uncategorized': []
            }
    
    def mark_as_analyzed(self, session_id: str) -> bool:
        """Mark chat as analyzed (user clicked 'Check Analysis')"""
        try:
            chat_ref = self.chats_collection.document(session_id)
            chat_ref.update({
                'is_analyzed': True,
                'updated_at': firestore.SERVER_TIMESTAMP
            })
            return True
            
        except Exception as e:
            print(f"❌ Error marking as analyzed in Firebase: {str(e)}")
            return False
    
    def get_chat_preview(self, session_id: str) -> Optional[Dict]:
        """Get lightweight preview of a chat for sidebar"""
        try:
            chat = self.get_chat(session_id)
            if not chat:
                return None
            
            # Get last user message for preview
            last_message = ""
            messages = chat.get('messages', [])
            if messages:
                for msg in reversed(messages):
                    if msg.get("role") == "user":
                        last_message = msg.get("content", "")[:100]
                        break
            
            return {
                'session_id': chat.get('session_id'),
                'title': chat.get('title'),
                'dispute_type': chat.get('dispute_type'),
                'created_at': chat.get('created_at'),
                'updated_at': chat.get('updated_at'),
                'message_count': len(messages),
                'last_message_preview': last_message,
                'is_analyzed': chat.get('is_analyzed', False)
            }
            
        except Exception as e:
            print(f"❌ Error getting chat preview: {str(e)}")
            return None


# Singleton instance - will be created when first imported
firebase_chat_history = FirebaseChatHistoryService()