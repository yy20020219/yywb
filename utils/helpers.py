import bcrypt
import re
from datetime import datetime
from typing import List, Tuple
import os
from PIL import Image
import io
import base64

def hash_password(password: str) -> str:
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    password_bytes = password.encode('utf-8')
    hashed_bytes = hashed_password.encode('utf-8')
    return bcrypt.checkpw(password_bytes, hashed_bytes)

def format_datetime(dt_str: str) -> str:
    try:
        dt = datetime.fromisoformat(dt_str)
    except ValueError:
        try:
            dt = datetime.strptime(dt_str, '%Y-%m-%d %H:%M:%S')
        except:
            return dt_str
    
    now = datetime.now()
    diff = now - dt
    
    if diff.total_seconds() < 60:
        return "刚刚"
    elif diff.total_seconds() < 3600:
        minutes = int(diff.total_seconds() // 60)
        return f"{minutes}分钟前"
    elif diff.total_seconds() < 86400:
        hours = int(diff.total_seconds() // 3600)
        return f"{hours}小时前"
    elif diff.total_seconds() < 604800:
        days = int(diff.total_seconds() // 86400)
        return f"{days}天前"
    else:
        return dt.strftime('%Y-%m-%d %H:%M')

def extract_tags(content: str) -> List[str]:
    pattern = r'#(\w+)'
    tags = re.findall(pattern, content)
    return list(set(tags))

def extract_mentions(content: str) -> List[str]:
    pattern = r'@(\w+)'
    mentions = re.findall(pattern, content)
    return list(set(mentions))

def validate_username(username: str) -> Tuple[bool, str]:
    if not username:
        return False, "用户名不能为空"
    
    if len(username) < 2:
        return False, "用户名至少需要2个字符"
    
    if len(username) > 20:
        return False, "用户名不能超过20个字符"
    
    if not re.match(r'^[a-zA-Z0-9_\u4e00-\u9fa5]+$', username):
        return False, "用户名只能包含字母、数字、下划线和中文"
    
    return True, ""

def validate_email(email: str) -> Tuple[bool, str]:
    if not email:
        return False, "邮箱不能为空"
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "邮箱格式不正确"
    
    return True, ""

def validate_password(password: str) -> Tuple[bool, str]:
    if not password:
        return False, "密码不能为空"
    
    if len(password) < 6:
        return False, "密码至少需要6个字符"
    
    if len(password) > 32:
        return False, "密码不能超过32个字符"
    
    return True, ""

def validate_post_content(content: str) -> Tuple[bool, str]:
    if not content or content.strip() == "":
        return False, "内容不能为空"
    
    if len(content) > 500:
        return False, "内容不能超过500字"
    
    return True, ""

def validate_comment_content(content: str) -> Tuple[bool, str]:
    if not content or content.strip() == "":
        return False, "评论内容不能为空"
    
    if len(content) > 200:
        return False, "评论内容不能超过200字"
    
    return True, ""

def resize_image(image_data: bytes, max_size: Tuple[int, int] = (800, 800)) -> bytes:
    try:
        img = Image.open(io.BytesIO(image_data))
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        output = io.BytesIO()
        if img.mode == 'RGBA':
            img.save(output, format='PNG')
        else:
            img.save(output, format='JPEG', quality=85)
        
        return output.getvalue()
    except Exception as e:
        print(f"图片处理错误: {e}")
        return image_data

def save_uploaded_image(uploaded_file, upload_dir: str = "data/uploads") -> str:
    if not uploaded_file:
        return ""
    
    os.makedirs(upload_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    original_filename = uploaded_file.name
    extension = os.path.splitext(original_filename)[1].lower()
    
    if extension not in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
        return ""
    
    new_filename = f"img_{timestamp}{extension}"
    file_path = os.path.join(upload_dir, new_filename)
    
    try:
        image_data = uploaded_file.read()
        resized_image = resize_image(image_data)
        
        with open(file_path, 'wb') as f:
            f.write(resized_image)
        
        return file_path
    except Exception as e:
        print(f"图片保存错误: {e}")
        return ""

def get_avatar_path(username: str) -> str:
    return f"https://ui-avatars.com/api/?name={username}&background=random&size=128"

def is_valid_image_file(filename: str) -> bool:
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
    extension = os.path.splitext(filename)[1].lower()
    return extension in allowed_extensions
