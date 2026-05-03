import streamlit as st
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import Database
from utils import (
    hash_password,
    verify_password,
    validate_username,
    validate_email,
    validate_password,
    format_datetime,
    get_avatar_path
)

st.set_page_config(
    page_title="微博社交平台",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded"
)

def init_session_state():
    if 'user' not in st.session_state:
        st.session_state.user = None
    if 'page' not in st.session_state:
        st.session_state.page = 'home'
    if 'db' not in st.session_state:
        st.session_state.db = Database()

def login_page():
    st.title("欢迎来到微博社交平台")
    st.write("登录或注册以开始使用")
    
    tab1, tab2 = st.tabs(["登录", "注册"])
    
    with tab1:
        st.subheader("用户登录")
        login_input = st.text_input("用户名或邮箱", key="login_input")
        login_password = st.text_input("密码", type="password", key="login_password")
        
        if st.button("登录", key="login_button"):
            if not login_input or not login_password:
                st.error("请填写所有必填字段")
            else:
                db = st.session_state.db
                user = db.get_user_by_username(login_input)
                if not user:
                    user = db.get_user_by_email(login_input)
                
                if user and verify_password(login_password, user['password_hash']):
                    st.session_state.user = user
                    st.success("登录成功！")
                    st.rerun()
                else:
                    st.error("用户名/邮箱或密码错误")
    
    with tab2:
        st.subheader("用户注册")
        reg_username = st.text_input("用户名", key="reg_username")
        reg_email = st.text_input("邮箱", key="reg_email")
        reg_password = st.text_input("密码", type="password", key="reg_password")
        reg_confirm_password = st.text_input("确认密码", type="password", key="reg_confirm_password")
        
        if st.button("注册", key="register_button"):
            db = st.session_state.db
            errors = []
            
            is_valid, msg = validate_username(reg_username)
            if not is_valid:
                errors.append(msg)
            
            is_valid, msg = validate_email(reg_email)
            if not is_valid:
                errors.append(msg)
            
            is_valid, msg = validate_password(reg_password)
            if not is_valid:
                errors.append(msg)
            
            if reg_password != reg_confirm_password:
                errors.append("两次输入的密码不一致")
            
            if db.get_user_by_username(reg_username):
                errors.append("用户名已被注册")
            
            if db.get_user_by_email(reg_email):
                errors.append("邮箱已被注册")
            
            if errors:
                for error in errors:
                    st.error(error)
            else:
                password_hash = hash_password(reg_password)
                user_id = db.create_user(reg_username, reg_email, password_hash)
                if user_id > 0:
                    user = db.get_user_by_id(user_id)
                    st.session_state.user = user
                    st.success("注册成功！")
                    st.rerun()
                else:
                    st.error("注册失败，请稍后重试")

def sidebar():
    user = st.session_state.user
    db = st.session_state.db
    
    with st.sidebar:
        col1, col2 = st.columns([1, 3])
        with col1:
            st.image(get_avatar_path(user['username']), width=50)
        with col2:
            st.write(f"**{user['username']}**")
            st.caption(f"@{user['username']}")
        
        st.divider()
        
        if st.button("🏠 首页", use_container_width=True):
            st.session_state.page = 'home'
            st.rerun()
        
        if st.button("🔍 发现", use_container_width=True):
            st.session_state.page = 'explore'
            st.rerun()
        
        if st.button("➕ 发布", use_container_width=True):
            st.session_state.page = 'post'
            st.rerun()
        
        if st.button("🔔 通知", use_container_width=True):
            st.session_state.page = 'notifications'
            st.rerun()
        
        if st.button("👤 我的", use_container_width=True):
            st.session_state.page = 'profile'
            st.rerun()
        
        st.divider()
        
        if st.button("🔍 搜索用户", use_container_width=True):
            st.session_state.page = 'search'
            st.rerun()
        
        st.divider()
        
        if st.button("🚪 退出登录", use_container_width=True):
            st.session_state.user = None
            st.session_state.page = 'home'
            st.rerun()

def render_post(post, db, user):
    post_user = db.get_user_by_id(post['user_id'])
    if not post_user:
        return
    
    col1, col2 = st.columns([1, 10])
    
    with col1:
        if st.button(f"👤", key=f"user_btn_{post['id']}", help=f"查看 {post_user['username']} 的主页"):
            st.session_state.viewing_user = post_user
            st.session_state.page = 'user_profile'
            st.rerun()
        st.image(get_avatar_path(post_user['username']), width=50)
    
    with col2:
        st.write(f"**{post_user['username']}**")
        st.caption(format_datetime(post['created_at']))
        
        st.write(post['content'])
        
        if post['images']:
            cols = st.columns(min(len(post['images']), 3))
            for i, img_path in enumerate(post['images']):
                if os.path.exists(img_path):
                    with cols[i % 3]:
                        st.image(img_path, width=200)
        
        if post['tags']:
            tag_str = " ".join([f"#{tag}" for tag in post['tags']])
            st.caption(tag_str)
        
        if post['original_post_id']:
            original_post = db.get_post_by_id(post['original_post_id'])
            if original_post:
                original_user = db.get_user_by_id(original_post['user_id'])
                if original_user:
                    st.info(f"转发自 @{original_user['username']}: {original_post['content'][:100]}...")
        
        col_like, col_comment, col_share = st.columns(3)
        
        with col_like:
            has_liked = db.has_liked(user['id'], post['id'])
            like_count = db.get_like_count(post['id'])
            if st.button(f"{'❤️' if has_liked else '🤍'} {like_count}", key=f"like_{post['id']}"):
                if has_liked:
                    db.unlike_post(user['id'], post['id'])
                else:
                    db.like_post(user['id'], post['id'])
                st.rerun()
        
        with col_comment:
            comment_count = db.get_comment_count(post['id'])
            if st.button(f"💬 {comment_count}", key=f"comment_btn_{post['id']}"):
                if 'viewing_post' not in st.session_state:
                    st.session_state.viewing_post = None
                st.session_state.viewing_post = post
                st.session_state.page = 'post_detail'
                st.rerun()
        
        with col_share:
            if st.button(f"🔄", key=f"share_{post['id']}", help="转发"):
                if 'share_post' not in st.session_state:
                    st.session_state.share_post = None
                st.session_state.share_post = post
                st.session_state.page = 'post'
                st.rerun()
    
    st.divider()

def home_page():
    user = st.session_state.user
    db = st.session_state.db
    
    st.title("🏠 首页")
    st.subheader("你的时间线")
    
    if st.button("✏️ 写微博", key="quick_post"):
        st.session_state.page = 'post'
        st.rerun()
    
    st.divider()
    
    if 'home_offset' not in st.session_state:
        st.session_state.home_offset = 0
    
    posts = db.get_timeline_posts(user['id'], limit=10, offset=st.session_state.home_offset)
    
    if not posts and st.session_state.home_offset == 0:
        st.info("还没有内容，去发现页面看看吧！")
    
    for post in posts:
        render_post(post, db, user)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        if st.session_state.home_offset > 0:
            if st.button("上一页", key="home_prev"):
                st.session_state.home_offset = max(0, st.session_state.home_offset - 10)
                st.rerun()
    
    with col3:
        if len(posts) >= 10:
            if st.button("下一页", key="home_next"):
                st.session_state.home_offset += 10
                st.rerun()

def explore_page():
    user = st.session_state.user
    db = st.session_state.db
    
    st.title("🔍 发现")
    
    tab1, tab2, tab3 = st.tabs(["热门内容", "推荐用户", "全部动态"])
    
    with tab1:
        st.subheader("🔥 热门内容")
        if 'popular_offset' not in st.session_state:
            st.session_state.popular_offset = 0
        
        popular_posts = db.get_popular_posts(limit=10, offset=st.session_state.popular_offset)
        
        for post in popular_posts:
            render_post(post, db, user)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.session_state.popular_offset > 0:
                if st.button("上一页", key="popular_prev"):
                    st.session_state.popular_offset = max(0, st.session_state.popular_offset - 10)
                    st.rerun()
        
        with col3:
            if len(popular_posts) >= 10:
                if st.button("下一页", key="popular_next"):
                    st.session_state.popular_offset += 10
                    st.rerun()
    
    with tab2:
        st.subheader("👥 推荐用户")
        suggested_users = db.get_suggested_users(user['id'], limit=10)
        
        if not suggested_users:
            st.info("没有更多推荐用户了")
        
        for suggested_user in suggested_users:
            col1, col2, col3 = st.columns([1, 4, 2])
            
            with col1:
                st.image(get_avatar_path(suggested_user['username']), width=50)
            
            with col2:
                st.write(f"**{suggested_user['username']}**")
                if suggested_user['bio']:
                    st.caption(suggested_user['bio'])
                follower_count = db.get_follower_count(suggested_user['id'])
                st.caption(f"{follower_count} 个粉丝")
            
            with col3:
                if st.button("关注", key=f"follow_suggested_{suggested_user['id']}"):
                    db.follow_user(user['id'], suggested_user['id'])
                    st.success(f"已关注 @{suggested_user['username']}")
                    st.rerun()
            
            st.divider()
    
    with tab3:
        st.subheader("📰 全部动态")
        if 'all_offset' not in st.session_state:
            st.session_state.all_offset = 0
        
        all_posts = db.get_all_posts(limit=10, offset=st.session_state.all_offset)
        
        for post in all_posts:
            render_post(post, db, user)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.session_state.all_offset > 0:
                if st.button("上一页", key="all_prev"):
                    st.session_state.all_offset = max(0, st.session_state.all_offset - 10)
                    st.rerun()
        
        with col3:
            if len(all_posts) >= 10:
                if st.button("下一页", key="all_next"):
                    st.session_state.all_offset += 10
                    st.rerun()

def post_page():
    user = st.session_state.user
    db = st.session_state.db
    
    st.title("➕ 发布微博")
    
    original_post = None
    if 'share_post' in st.session_state and st.session_state.share_post:
        original_post = st.session_state.share_post
        original_user = db.get_user_by_id(original_post['user_id'])
        if original_user:
            st.info(f"转发 @{original_user['username']} 的微博:")
            st.caption(original_post['content'][:200])
    
    content = st.text_area(
        "写点什么...", 
        height=150, 
        max_chars=500,
        key="post_content"
    )
    
    st.caption(f"已输入 {len(content)}/500 字")
    
    uploaded_files = st.file_uploader(
        "添加图片（可选）", 
        type=['jpg', 'jpeg', 'png', 'gif', 'webp'],
        accept_multiple_files=True,
        key="post_images"
    )
    
    col1, col2 = st.columns([1, 5])
    
    with col1:
        if st.button("发布", key="publish_btn", type="primary"):
            from utils import validate_post_content, extract_tags, extract_mentions, save_uploaded_image
            
            is_valid, msg = validate_post_content(content)
            if not is_valid:
                st.error(msg)
            else:
                image_paths = []
                if uploaded_files:
                    for uploaded_file in uploaded_files[:9]:
                        img_path = save_uploaded_image(uploaded_file)
                        if img_path:
                            image_paths.append(img_path)
                
                tags = extract_tags(content)
                mentions = extract_mentions(content)
                
                original_post_id = original_post['id'] if original_post else None
                
                post_id = db.create_post(
                    user_id=user['id'],
                    content=content,
                    images=image_paths,
                    tags=tags,
                    mentions=mentions,
                    original_post_id=original_post_id
                )
                
                if post_id > 0:
                    st.success("发布成功！")
                    if 'share_post' in st.session_state:
                        st.session_state.share_post = None
                    st.session_state.page = 'home'
                    st.rerun()
                else:
                    st.error("发布失败，请稍后重试")
    
    with col2:
        if st.button("取消", key="cancel_btn"):
            if 'share_post' in st.session_state:
                st.session_state.share_post = None
            st.session_state.page = 'home'
            st.rerun()

def post_detail_page():
    user = st.session_state.user
    db = st.session_state.db
    
    if 'viewing_post' not in st.session_state or not st.session_state.viewing_post:
        st.session_state.page = 'home'
        st.rerun()
    
    post = st.session_state.viewing_post
    
    st.title("📝 微博详情")
    
    render_post(post, db, user)
    
    st.subheader("💬 评论")
    
    comments = db.get_post_comments(post['id'])
    
    if not comments:
        st.info("还没有评论，快来抢沙发吧！")
    
    for comment in comments:
        comment_user = db.get_user_by_id(comment['user_id'])
        if comment_user:
            col1, col2 = st.columns([1, 10])
            
            with col1:
                st.image(get_avatar_path(comment_user['username']), width=40)
            
            with col2:
                st.write(f"**{comment_user['username']}**")
                st.caption(format_datetime(comment['created_at']))
                st.write(comment['content'])
                
                if st.button("回复", key=f"reply_{comment['id']}"):
                    if 'replying_to' not in st.session_state:
                        st.session_state.replying_to = None
                    st.session_state.replying_to = comment
                    st.rerun()
                
                if comment['replies']:
                    for reply in comment['replies']:
                        reply_user = db.get_user_by_id(reply['user_id'])
                        if reply_user:
                            st.markdown("---")
                            st.caption(f"回复 @{comment_user['username']}")
                            st.write(f"**{reply_user['username']}**")
                            st.caption(format_datetime(reply['created_at']))
                            st.write(reply['content'])
            
            st.divider()
    
    st.subheader("✏️ 写评论")
    
    replying_to = None
    if 'replying_to' in st.session_state and st.session_state.replying_to:
        replying_to = st.session_state.replying_to
        replying_user = db.get_user_by_id(replying_to['user_id'])
        if replying_user:
            st.info(f"回复 @{replying_user['username']}")
    
    comment_content = st.text_area(
        "评论内容...", 
        height=100, 
        max_chars=200,
        key="comment_content"
    )
    
    col1, col2, col3 = st.columns([1, 1, 4])
    
    with col1:
        if st.button("发送", key="send_comment_btn", type="primary"):
            from utils import validate_comment_content
            
            is_valid, msg = validate_comment_content(comment_content)
            if not is_valid:
                st.error(msg)
            else:
                parent_comment_id = replying_to['id'] if replying_to else None
                comment_id = db.create_comment(
                    user_id=user['id'],
                    post_id=post['id'],
                    content=comment_content,
                    parent_comment_id=parent_comment_id
                )
                
                if comment_id > 0:
                    st.success("评论发送成功！")
                    if 'replying_to' in st.session_state:
                        st.session_state.replying_to = None
                    st.rerun()
                else:
                    st.error("评论发送失败，请稍后重试")
    
    with col2:
        if st.button("取消回复", key="cancel_reply_btn"):
            if 'replying_to' in st.session_state:
                st.session_state.replying_to = None
            st.rerun()
    
    with col3:
        if st.button("返回", key="back_to_home_btn"):
            if 'viewing_post' in st.session_state:
                st.session_state.viewing_post = None
            if 'replying_to' in st.session_state:
                st.session_state.replying_to = None
            st.session_state.page = 'home'
            st.rerun()

def notifications_page():
    user = st.session_state.user
    db = st.session_state.db
    
    st.title("🔔 通知")
    
    notifications = db.get_user_notifications(user['id'], limit=50)
    
    if not notifications:
        st.info("暂无通知")
        return
    
    for notification in notifications:
        col1, col2 = st.columns([1, 10])
        
        with col1:
            st.image(get_avatar_path(notification['actor_username']), width=40)
        
        with col2:
            if notification['type'] == 'like':
                st.write(f"**{notification['actor_username']}** 赞了你的微博")
            elif notification['type'] == 'comment':
                st.write(f"**{notification['actor_username']}** 评论了你的微博")
                st.caption(f"评论内容: {notification['comment_content']}")
            
            st.caption(f"微博: {notification['post_content'][:50]}...")
            st.caption(format_datetime(notification['created_at']))
        
        st.divider()

def profile_page():
    user = st.session_state.user
    db = st.session_state.db
    
    st.title("👤 我的主页")
    
    col1, col2 = st.columns([1, 3])
    
    with col1:
        st.image(get_avatar_path(user['username']), width=150)
    
    with col2:
        st.subheader(user['username'])
        if user['bio']:
            st.write(user['bio'])
        
        col_stats1, col_stats2, col_stats3 = st.columns(3)
        
        with col_stats1:
            post_count = db.get_post_count(user['id'])
            st.metric("微博", post_count)
        
        with col_stats2:
            following_count = db.get_following_count(user['id'])
            st.metric("关注", following_count)
        
        with col_stats3:
            follower_count = db.get_follower_count(user['id'])
            st.metric("粉丝", follower_count)
        
        if st.button("编辑资料", key="edit_profile_btn"):
            st.session_state.page = 'edit_profile'
            st.rerun()
    
    st.divider()
    
    tab1, tab2, tab3 = st.tabs(["我的微博", "我的赞", "我的评论"])
    
    with tab1:
        if 'my_posts_offset' not in st.session_state:
            st.session_state.my_posts_offset = 0
        
        my_posts = db.get_user_posts(user['id'], limit=10, offset=st.session_state.my_posts_offset)
        
        if not my_posts and st.session_state.my_posts_offset == 0:
            st.info("还没有发布过微博")
        
        for post in my_posts:
            render_post(post, db, user)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.session_state.my_posts_offset > 0:
                if st.button("上一页", key="my_posts_prev"):
                    st.session_state.my_posts_offset = max(0, st.session_state.my_posts_offset - 10)
                    st.rerun()
        
        with col3:
            if len(my_posts) >= 10:
                if st.button("下一页", key="my_posts_next"):
                    st.session_state.my_posts_offset += 10
                    st.rerun()
    
    with tab2:
        if 'liked_posts_offset' not in st.session_state:
            st.session_state.liked_posts_offset = 0
        
        liked_posts = db.get_user_liked_posts(user['id'], limit=10, offset=st.session_state.liked_posts_offset)
        
        if not liked_posts and st.session_state.liked_posts_offset == 0:
            st.info("还没有赞过任何微博")
        
        for post in liked_posts:
            render_post(post, db, user)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.session_state.liked_posts_offset > 0:
                if st.button("上一页", key="liked_posts_prev"):
                    st.session_state.liked_posts_offset = max(0, st.session_state.liked_posts_offset - 10)
                    st.rerun()
        
        with col3:
            if len(liked_posts) >= 10:
                if st.button("下一页", key="liked_posts_next"):
                    st.session_state.liked_posts_offset += 10
                    st.rerun()
    
    with tab3:
        if 'my_comments_offset' not in st.session_state:
            st.session_state.my_comments_offset = 0
        
        my_comments = db.get_user_comments(user['id'], limit=10, offset=st.session_state.my_comments_offset)
        
        if not my_comments and st.session_state.my_comments_offset == 0:
            st.info("还没有发表过评论")
        
        for comment in my_comments:
            st.write(f"评论了 @{comment['post_author']} 的微博")
            st.caption(format_datetime(comment['created_at']))
            st.write(f"评论内容: {comment['content']}")
            st.caption(f"原微博: {comment['post_content'][:100]}...")
            st.divider()
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.session_state.my_comments_offset > 0:
                if st.button("上一页", key="my_comments_prev"):
                    st.session_state.my_comments_offset = max(0, st.session_state.my_comments_offset - 10)
                    st.rerun()
        
        with col3:
            if len(my_comments) >= 10:
                if st.button("下一页", key="my_comments_next"):
                    st.session_state.my_comments_offset += 10
                    st.rerun()

def edit_profile_page():
    user = st.session_state.user
    db = st.session_state.db
    
    st.title("✏️ 编辑资料")
    
    new_bio = st.text_area(
        "个人简介", 
        value=user['bio'] if user['bio'] else "",
        height=100,
        max_chars=200,
        key="edit_bio"
    )
    
    col1, col2 = st.columns([1, 5])
    
    with col1:
        if st.button("保存", key="save_profile_btn", type="primary"):
            if db.update_user(user['id'], bio=new_bio):
                st.session_state.user = db.get_user_by_id(user['id'])
                st.success("资料更新成功！")
                st.session_state.page = 'profile'
                st.rerun()
            else:
                st.error("资料更新失败，请稍后重试")
    
    with col2:
        if st.button("取消", key="cancel_edit_btn"):
            st.session_state.page = 'profile'
            st.rerun()

def search_page():
    user = st.session_state.user
    db = st.session_state.db
    
    st.title("🔍 搜索")
    
    tab1, tab2 = st.tabs(["搜索用户", "搜索内容"])
    
    with tab1:
        st.subheader("搜索用户")
        user_query = st.text_input("输入用户名或关键词", key="user_search_query")
        
        if st.button("搜索用户", key="search_user_btn"):
            if user_query:
                users = db.search_users(user_query, limit=20)
                st.session_state.search_results = users
            else:
                st.error("请输入搜索关键词")
        
        if 'search_results' in st.session_state and st.session_state.search_results:
            users = st.session_state.search_results
            
            if not users:
                st.info("没有找到匹配的用户")
            
            for found_user in users:
                col1, col2, col3 = st.columns([1, 4, 2])
                
                with col1:
                    if st.button(f"👤", key=f"search_user_btn_{found_user['id']}"):
                        st.session_state.viewing_user = found_user
                        st.session_state.page = 'user_profile'
                        st.rerun()
                    st.image(get_avatar_path(found_user['username']), width=50)
                
                with col2:
                    st.write(f"**{found_user['username']}**")
                    if found_user['bio']:
                        st.caption(found_user['bio'])
                    follower_count = db.get_follower_count(found_user['id'])
                    st.caption(f"{follower_count} 个粉丝")
                
                with col3:
                    if found_user['id'] != user['id']:
                        is_following = db.is_following(user['id'], found_user['id'])
                        if st.button(
                            f"{'取消关注' if is_following else '关注'}", 
                            key=f"search_follow_{found_user['id']}"
                        ):
                            if is_following:
                                db.unfollow_user(user['id'], found_user['id'])
                                st.success(f"已取消关注 @{found_user['username']}")
                            else:
                                db.follow_user(user['id'], found_user['id'])
                                st.success(f"已关注 @{found_user['username']}")
                            st.rerun()
                
                st.divider()
    
    with tab2:
        st.subheader("搜索内容")
        content_query = st.text_input("输入关键词搜索微博", key="content_search_query")
        
        if st.button("搜索内容", key="search_content_btn"):
            if content_query:
                if 'content_search_offset' not in st.session_state:
                    st.session_state.content_search_offset = 0
                
                posts = db.search_posts(content_query, limit=10, offset=st.session_state.content_search_offset)
                st.session_state.content_search_results = posts
                st.session_state.content_search_query = content_query
            else:
                st.error("请输入搜索关键词")
        
        if 'content_search_results' in st.session_state and st.session_state.content_search_results:
            posts = st.session_state.content_search_results
            
            if not posts and st.session_state.content_search_offset == 0:
                st.info("没有找到匹配的内容")
            
            for post in posts:
                render_post(post, db, user)
            
            col1, col2, col3 = st.columns([1, 2, 1])
            with col1:
                if st.session_state.content_search_offset > 0:
                    if st.button("上一页", key="content_search_prev"):
                        st.session_state.content_search_offset = max(0, st.session_state.content_search_offset - 10)
                        posts = db.search_posts(
                            st.session_state.content_search_query, 
                            limit=10, 
                            offset=st.session_state.content_search_offset
                        )
                        st.session_state.content_search_results = posts
                        st.rerun()
            
            with col3:
                if len(posts) >= 10:
                    if st.button("下一页", key="content_search_next"):
                        st.session_state.content_search_offset += 10
                        posts = db.search_posts(
                            st.session_state.content_search_query, 
                            limit=10, 
                            offset=st.session_state.content_search_offset
                        )
                        st.session_state.content_search_results = posts
                        st.rerun()

def user_profile_page():
    user = st.session_state.user
    db = st.session_state.db
    
    if 'viewing_user' not in st.session_state or not st.session_state.viewing_user:
        st.session_state.page = 'home'
        st.rerun()
    
    viewing_user = st.session_state.viewing_user
    
    st.title(f"👤 {viewing_user['username']} 的主页")
    
    col1, col2 = st.columns([1, 3])
    
    with col1:
        st.image(get_avatar_path(viewing_user['username']), width=150)
    
    with col2:
        st.subheader(viewing_user['username'])
        if viewing_user['bio']:
            st.write(viewing_user['bio'])
        
        col_stats1, col_stats2, col_stats3 = st.columns(3)
        
        with col_stats1:
            post_count = db.get_post_count(viewing_user['id'])
            st.metric("微博", post_count)
        
        with col_stats2:
            following_count = db.get_following_count(viewing_user['id'])
            st.metric("关注", following_count)
        
        with col_stats3:
            follower_count = db.get_follower_count(viewing_user['id'])
            st.metric("粉丝", follower_count)
        
        if viewing_user['id'] != user['id']:
            is_following = db.is_following(user['id'], viewing_user['id'])
            if st.button(
                f"{'取消关注' if is_following else '关注'}", 
                key=f"user_profile_follow_btn",
                type="primary"
            ):
                if is_following:
                    db.unfollow_user(user['id'], viewing_user['id'])
                    st.success(f"已取消关注 @{viewing_user['username']}")
                else:
                    db.follow_user(user['id'], viewing_user['id'])
                    st.success(f"已关注 @{viewing_user['username']}")
                st.rerun()
        
        if st.button("返回", key="back_from_user_profile"):
            if 'viewing_user' in st.session_state:
                st.session_state.viewing_user = None
            st.session_state.page = 'home'
            st.rerun()
    
    st.divider()
    
    tab1, tab2 = st.tabs(["Ta的微博", "Ta的粉丝"])
    
    with tab1:
        if 'user_posts_offset' not in st.session_state:
            st.session_state.user_posts_offset = 0
        
        user_posts = db.get_user_posts(
            viewing_user['id'], 
            limit=10, 
            offset=st.session_state.user_posts_offset
        )
        
        if not user_posts and st.session_state.user_posts_offset == 0:
            st.info("还没有发布过微博")
        
        for post in user_posts:
            render_post(post, db, user)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if st.session_state.user_posts_offset > 0:
                if st.button("上一页", key="user_posts_prev"):
                    st.session_state.user_posts_offset = max(0, st.session_state.user_posts_offset - 10)
                    st.rerun()
        
        with col3:
            if len(user_posts) >= 10:
                if st.button("下一页", key="user_posts_next"):
                    st.session_state.user_posts_offset += 10
                    st.rerun()
    
    with tab2:
        followers = db.get_followers(viewing_user['id'])
        
        if not followers:
            st.info("还没有粉丝")
        
        for follower in followers:
            col1, col2, col3 = st.columns([1, 4, 2])
            
            with col1:
                if st.button(f"👤", key=f"follower_btn_{follower['id']}"):
                    st.session_state.viewing_user = follower
                    st.rerun()
                st.image(get_avatar_path(follower['username']), width=50)
            
            with col2:
                st.write(f"**{follower['username']}**")
                if follower['bio']:
                    st.caption(follower['bio'])
            
            with col3:
                if follower['id'] != user['id']:
                    is_following = db.is_following(user['id'], follower['id'])
                    if st.button(
                        f"{'取消关注' if is_following else '关注'}", 
                        key=f"follower_follow_{follower['id']}"
                    ):
                        if is_following:
                            db.unfollow_user(user['id'], follower['id'])
                            st.success(f"已取消关注 @{follower['username']}")
                        else:
                            db.follow_user(user['id'], follower['id'])
                            st.success(f"已关注 @{follower['username']}")
                        st.rerun()
            
            st.divider()

def main():
    init_session_state()
    
    if st.session_state.user is None:
        login_page()
    else:
        sidebar()
        
        page = st.session_state.page
        
        if page == 'home':
            home_page()
        elif page == 'explore':
            explore_page()
        elif page == 'post':
            post_page()
        elif page == 'notifications':
            notifications_page()
        elif page == 'profile':
            profile_page()
        elif page == 'edit_profile':
            edit_profile_page()
        elif page == 'search':
            search_page()
        elif page == 'user_profile':
            user_profile_page()
        elif page == 'post_detail':
            post_detail_page()
        else:
            home_page()

if __name__ == "__main__":
    main()
