import sqlite3
import os
import json
from datetime import datetime
from typing import Optional, List, Dict, Any

class Database:
    def __init__(self, db_path: str = "data/social_platform.db"):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 用户表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                avatar TEXT DEFAULT 'default_avatar.png',
                bio TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 微博表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                images TEXT DEFAULT '[]',
                tags TEXT DEFAULT '[]',
                mentions TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                original_post_id INTEGER DEFAULT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (original_post_id) REFERENCES posts (id)
            )
        ''')
        
        # 关注关系表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS follows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                follower_id INTEGER NOT NULL,
                following_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (follower_id) REFERENCES users (id),
                FOREIGN KEY (following_id) REFERENCES users (id),
                UNIQUE (follower_id, following_id)
            )
        ''')
        
        # 点赞表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS likes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (post_id) REFERENCES posts (id),
                UNIQUE (user_id, post_id)
            )
        ''')
        
        # 评论表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL,
                parent_comment_id INTEGER DEFAULT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (post_id) REFERENCES posts (id),
                FOREIGN KEY (parent_comment_id) REFERENCES comments (id)
            )
        ''')
        
        # 创建索引以提高查询性能
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_user_id ON posts (user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_created_at ON posts (created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_follows_follower_id ON follows (follower_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_follows_following_id ON follows (following_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_likes_post_id ON likes (post_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_comments_post_id ON comments (post_id)')
        
        conn.commit()
        conn.close()
    
    # 用户相关方法
    def create_user(self, username: str, email: str, password_hash: str) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                (username, email, password_hash)
            )
            conn.commit()
            user_id = cursor.lastrowid
        except sqlite3.IntegrityError:
            user_id = -1
        finally:
            conn.close()
        return user_id
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()
        if user:
            return dict(user)
        return None
    
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        if user:
            return dict(user)
        return None
    
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        conn.close()
        if user:
            return dict(user)
        return None
    
    def update_user(self, user_id: int, **kwargs) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        allowed_fields = ['avatar', 'bio']
        update_fields = []
        update_values = []
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                update_fields.append(f'{field} = ?')
                update_values.append(value)
        
        if not update_fields:
            conn.close()
            return False
        
        update_values.append(user_id)
        query = f'UPDATE users SET {", ".join(update_fields)} WHERE id = ?'
        
        try:
            cursor.execute(query, update_values)
            conn.commit()
            success = cursor.rowcount > 0
        except:
            success = False
        finally:
            conn.close()
        
        return success
    
    def search_users(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM users WHERE username LIKE ? OR bio LIKE ? LIMIT ?',
            (f'%{query}%', f'%{query}%', limit)
        )
        users = cursor.fetchall()
        conn.close()
        return [dict(user) for user in users]
    
    # 微博相关方法
    def create_post(self, user_id: int, content: str, images: List[str] = None, 
                    tags: List[str] = None, mentions: List[str] = None, 
                    original_post_id: int = None) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        images_json = json.dumps(images or [])
        tags_json = json.dumps(tags or [])
        mentions_json = json.dumps(mentions or [])
        
        cursor.execute(
            '''INSERT INTO posts (user_id, content, images, tags, mentions, original_post_id)
               VALUES (?, ?, ?, ?, ?, ?)''',
            (user_id, content, images_json, tags_json, mentions_json, original_post_id)
        )
        conn.commit()
        post_id = cursor.lastrowid
        conn.close()
        return post_id
    
    def get_post_by_id(self, post_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM posts WHERE id = ?', (post_id,))
        post = cursor.fetchone()
        conn.close()
        if post:
            post_dict = dict(post)
            post_dict['images'] = json.loads(post_dict['images'])
            post_dict['tags'] = json.loads(post_dict['tags'])
            post_dict['mentions'] = json.loads(post_dict['mentions'])
            return post_dict
        return None
    
    def get_user_posts(self, user_id: int, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM posts WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?',
            (user_id, limit, offset)
        )
        posts = cursor.fetchall()
        conn.close()
        
        result = []
        for post in posts:
            post_dict = dict(post)
            post_dict['images'] = json.loads(post_dict['images'])
            post_dict['tags'] = json.loads(post_dict['tags'])
            post_dict['mentions'] = json.loads(post_dict['mentions'])
            result.append(post_dict)
        
        return result
    
    def get_timeline_posts(self, user_id: int, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 获取用户关注的人的微博，包括自己的
        cursor.execute(
            '''SELECT p.* FROM posts p
               LEFT JOIN follows f ON p.user_id = f.following_id
               WHERE f.follower_id = ? OR p.user_id = ?
               ORDER BY p.created_at DESC LIMIT ? OFFSET ?''',
            (user_id, user_id, limit, offset)
        )
        posts = cursor.fetchall()
        conn.close()
        
        result = []
        for post in posts:
            post_dict = dict(post)
            post_dict['images'] = json.loads(post_dict['images'])
            post_dict['tags'] = json.loads(post_dict['tags'])
            post_dict['mentions'] = json.loads(post_dict['mentions'])
            result.append(post_dict)
        
        return result
    
    def get_all_posts(self, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM posts ORDER BY created_at DESC LIMIT ? OFFSET ?',
            (limit, offset)
        )
        posts = cursor.fetchall()
        conn.close()
        
        result = []
        for post in posts:
            post_dict = dict(post)
            post_dict['images'] = json.loads(post_dict['images'])
            post_dict['tags'] = json.loads(post_dict['tags'])
            post_dict['mentions'] = json.loads(post_dict['mentions'])
            result.append(post_dict)
        
        return result
    
    def search_posts(self, query: str, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT * FROM posts 
               WHERE content LIKE ? 
               ORDER BY created_at DESC LIMIT ? OFFSET ?''',
            (f'%{query}%', limit, offset)
        )
        posts = cursor.fetchall()
        conn.close()
        
        result = []
        for post in posts:
            post_dict = dict(post)
            post_dict['images'] = json.loads(post_dict['images'])
            post_dict['tags'] = json.loads(post_dict['tags'])
            post_dict['mentions'] = json.loads(post_dict['mentions'])
            result.append(post_dict)
        
        return result
    
    def get_posts_by_tag(self, tag: str, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT * FROM posts 
               WHERE tags LIKE ? 
               ORDER BY created_at DESC LIMIT ? OFFSET ?''',
            (f'%{tag}%', limit, offset)
        )
        posts = cursor.fetchall()
        conn.close()
        
        result = []
        for post in posts:
            post_dict = dict(post)
            post_dict['images'] = json.loads(post_dict['images'])
            post_dict['tags'] = json.loads(post_dict['tags'])
            post_dict['mentions'] = json.loads(post_dict['mentions'])
            result.append(post_dict)
        
        return result
    
    # 关注相关方法
    def follow_user(self, follower_id: int, following_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO follows (follower_id, following_id) VALUES (?, ?)',
                (follower_id, following_id)
            )
            conn.commit()
            success = True
        except sqlite3.IntegrityError:
            success = False
        finally:
            conn.close()
        return success
    
    def unfollow_user(self, follower_id: int, following_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'DELETE FROM follows WHERE follower_id = ? AND following_id = ?',
            (follower_id, following_id)
        )
        conn.commit()
        success = cursor.rowcount > 0
        conn.close()
        return success
    
    def is_following(self, follower_id: int, following_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT 1 FROM follows WHERE follower_id = ? AND following_id = ?',
            (follower_id, following_id)
        )
        result = cursor.fetchone()
        conn.close()
        return result is not None
    
    def get_followers(self, user_id: int) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT u.* FROM users u
               JOIN follows f ON u.id = f.follower_id
               WHERE f.following_id = ?
               ORDER BY f.created_at DESC''',
            (user_id,)
        )
        users = cursor.fetchall()
        conn.close()
        return [dict(user) for user in users]
    
    def get_following(self, user_id: int) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT u.* FROM users u
               JOIN follows f ON u.id = f.following_id
               WHERE f.follower_id = ?
               ORDER BY f.created_at DESC''',
            (user_id,)
        )
        users = cursor.fetchall()
        conn.close()
        return [dict(user) for user in users]
    
    def get_follower_count(self, user_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM follows WHERE following_id = ?',
            (user_id,)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count
    
    def get_following_count(self, user_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM follows WHERE follower_id = ?',
            (user_id,)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count
    
    # 点赞相关方法
    def like_post(self, user_id: int, post_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO likes (user_id, post_id) VALUES (?, ?)',
                (user_id, post_id)
            )
            conn.commit()
            success = True
        except sqlite3.IntegrityError:
            success = False
        finally:
            conn.close()
        return success
    
    def unlike_post(self, user_id: int, post_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'DELETE FROM likes WHERE user_id = ? AND post_id = ?',
            (user_id, post_id)
        )
        conn.commit()
        success = cursor.rowcount > 0
        conn.close()
        return success
    
    def has_liked(self, user_id: int, post_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT 1 FROM likes WHERE user_id = ? AND post_id = ?',
            (user_id, post_id)
        )
        result = cursor.fetchone()
        conn.close()
        return result is not None
    
    def get_like_count(self, post_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM likes WHERE post_id = ?',
            (post_id,)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count
    
    def get_users_who_liked(self, post_id: int) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT u.* FROM users u
               JOIN likes l ON u.id = l.user_id
               WHERE l.post_id = ?
               ORDER BY l.created_at DESC''',
            (post_id,)
        )
        users = cursor.fetchall()
        conn.close()
        return [dict(user) for user in users]
    
    def get_user_liked_posts(self, user_id: int, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT p.* FROM posts p
               JOIN likes l ON p.id = l.post_id
               WHERE l.user_id = ?
               ORDER BY l.created_at DESC LIMIT ? OFFSET ?''',
            (user_id, limit, offset)
        )
        posts = cursor.fetchall()
        conn.close()
        
        result = []
        for post in posts:
            post_dict = dict(post)
            post_dict['images'] = json.loads(post_dict['images'])
            post_dict['tags'] = json.loads(post_dict['tags'])
            post_dict['mentions'] = json.loads(post_dict['mentions'])
            result.append(post_dict)
        
        return result
    
    # 评论相关方法
    def create_comment(self, user_id: int, post_id: int, content: str, 
                       parent_comment_id: int = None) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''INSERT INTO comments (user_id, post_id, parent_comment_id, content)
               VALUES (?, ?, ?, ?)''',
            (user_id, post_id, parent_comment_id, content)
        )
        conn.commit()
        comment_id = cursor.lastrowid
        conn.close()
        return comment_id
    
    def get_comment_by_id(self, comment_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM comments WHERE id = ?', (comment_id,))
        comment = cursor.fetchone()
        conn.close()
        if comment:
            return dict(comment)
        return None
    
    def get_post_comments(self, post_id: int) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT * FROM comments 
               WHERE post_id = ? AND parent_comment_id IS NULL
               ORDER BY created_at ASC''',
            (post_id,)
        )
        comments = cursor.fetchall()
        conn.close()
        
        result = []
        for comment in comments:
            comment_dict = dict(comment)
            # 获取子评论
            conn2 = self.get_connection()
            cursor2 = conn2.cursor()
            cursor2.execute(
                '''SELECT * FROM comments 
                   WHERE parent_comment_id = ?
                   ORDER BY created_at ASC''',
                (comment_dict['id'],)
            )
            replies = cursor2.fetchall()
            conn2.close()
            comment_dict['replies'] = [dict(reply) for reply in replies]
            result.append(comment_dict)
        
        return result
    
    def get_comment_count(self, post_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM comments WHERE post_id = ?',
            (post_id,)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count
    
    def get_user_comments(self, user_id: int, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT c.*, p.content as post_content, u.username as post_author
               FROM comments c
               JOIN posts p ON c.post_id = p.id
               JOIN users u ON p.user_id = u.id
               WHERE c.user_id = ?
               ORDER BY c.created_at DESC LIMIT ? OFFSET ?''',
            (user_id, limit, offset)
        )
        comments = cursor.fetchall()
        conn.close()
        return [dict(comment) for comment in comments]
    
    # 统计方法
    def get_post_count(self, user_id: int) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM posts WHERE user_id = ?',
            (user_id,)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count
    
    def get_total_posts(self) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM posts')
        count = cursor.fetchone()[0]
        conn.close()
        return count
    
    def get_total_users(self) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users')
        count = cursor.fetchone()[0]
        conn.close()
        return count
    
    # 获取热门内容（按点赞数排序）
    def get_popular_posts(self, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT p.*, COUNT(l.id) as like_count
               FROM posts p
               LEFT JOIN likes l ON p.id = l.post_id
               GROUP BY p.id
               ORDER BY like_count DESC, p.created_at DESC
               LIMIT ? OFFSET ?''',
            (limit, offset)
        )
        posts = cursor.fetchall()
        conn.close()
        
        result = []
        for post in posts:
            post_dict = dict(post)
            post_dict['images'] = json.loads(post_dict['images'])
            post_dict['tags'] = json.loads(post_dict['tags'])
            post_dict['mentions'] = json.loads(post_dict['mentions'])
            result.append(post_dict)
        
        return result
    
    # 获取推荐用户（关注数最多的用户）
    def get_suggested_users(self, current_user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT u.*, COUNT(f.id) as follower_count
               FROM users u
               LEFT JOIN follows f ON u.id = f.following_id
               WHERE u.id != ? AND u.id NOT IN (
                   SELECT following_id FROM follows WHERE follower_id = ?
               )
               GROUP BY u.id
               ORDER BY follower_count DESC
               LIMIT ?''',
            (current_user_id, current_user_id, limit)
        )
        users = cursor.fetchall()
        conn.close()
        return [dict(user) for user in users]
    
    # 获取用户互动通知（谁赞了我，谁评论了我）
    def get_user_notifications(self, user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # 获取点赞通知
        cursor.execute(
            '''SELECT 
                'like' as type,
                u.id as actor_id,
                u.username as actor_username,
                u.avatar as actor_avatar,
                p.id as post_id,
                p.content as post_content,
                l.created_at as created_at
               FROM likes l
               JOIN posts p ON l.post_id = p.id
               JOIN users u ON l.user_id = u.id
               WHERE p.user_id = ?
               ORDER BY l.created_at DESC
               LIMIT ?''',
            (user_id, limit)
        )
        likes = [dict(row) for row in cursor.fetchall()]
        
        # 获取评论通知
        cursor.execute(
            '''SELECT 
                'comment' as type,
                u.id as actor_id,
                u.username as actor_username,
                u.avatar as actor_avatar,
                p.id as post_id,
                p.content as post_content,
                c.content as comment_content,
                c.created_at as created_at
               FROM comments c
               JOIN posts p ON c.post_id = p.id
               JOIN users u ON c.user_id = u.id
               WHERE p.user_id = ?
               ORDER BY c.created_at DESC
               LIMIT ?''',
            (user_id, limit)
        )
        comments = [dict(row) for row in cursor.fetchall()]
        
        # 合并并按时间排序
        notifications = likes + comments
        notifications.sort(key=lambda x: x['created_at'], reverse=True)
        
        conn.close()
        return notifications[:limit]
