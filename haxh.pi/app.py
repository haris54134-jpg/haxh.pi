import os
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.utils import secure_filename
from PIL import Image

from extensions import db
from models import User, Profile, Post, Prompt, Like, Comment, Reply, Collection, CollectionItem, Tag, Category
from ai_engine import GeminiEngine

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', '00FF_NEON_VOID_SYS_ALPHA_9982')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///haxh_pi.db').replace("postgres://", "postgresql://")
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # Strict 16MB boundary payload capping

db.init_app(app)
csrf = CSRFProtect(app)
ai_nexus = GeminiEngine()

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'api_login_fallback'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Core UI Root Entry
@app.route('/')
def index():
    return render_template('index.html')

# COMPLETE AUTHENTICATION BACKEND CONTROLLERS
@app.route('/api/auth/register', methods=['POST'])
def api_register():
    data = request.get_json() or request.form
    username = data.get('username', '').strip().replace(" ", "_")
    email = data.get('email', '').strip()
    password = data.get('password')
    
    if not username or not email or not password:
        return jsonify({'success': False, 'message': 'Missing mandatory registration fields.'}), 400
    if User.query.filter((User.username == username) | (User.email == email)).first():
        return jsonify({'success': False, 'message': 'Identity tokens or email address conflict detected.'}), 400
        
    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    
    profile = Profile(user_id=user.id)
    db.session.add(profile)
    db.session.commit()
    
    login_user(user, remember=True)
    return jsonify({'success': True, 'username': user.username})

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.get_json() or request.form
    identity = data.get('identity', '').strip() # Can be username or email matching targets
    password = data.get('password')
    remember = bool(data.get('remember', False))
    
    user = User.query.filter((User.username == identity) | (User.email == identity)).first()
    if not user or not user.check_password(password):
        return jsonify({'success': False, 'message': 'Invalid operational credentials provided.'}), 401
        
    login_user(user, remember=remember)
    return jsonify({'success': True, 'username': user.username})

@app.route('/api/auth/logout', methods=['POST'])
@login_required
def api_logout():
    logout_user()
    return jsonify({'success': True})

@app.route('/api/auth/session', methods=['GET'])
def api_session():
    if current_user.is_authenticated:
        return jsonify({
            'authenticated': True,
            'username': current_user.username,
            'is_admin': current_user.is_admin,
            'avatar_url': current_user.profile.avatar_url if current_user.profile else ''
        })
    return jsonify({'authenticated': False})

# CORE DISCOVER / SEARCH / TRENDING REST REPOSITORIES
@app.route('/api/posts', methods=['GET'])
def get_posts():
    feed_type = request.args.get('view', 'feed')
    search_query = request.args.get('search', '').strip()
    
    query = Post.query.filter_by(visibility='public')
    
    if search_query:
        query = query.join(Prompt).filter(
            (Post.title.ilike(f'%{search_query}%')) | 
            (Prompt.raw_prompt.ilike(f'%{search_query}%')) |
            (Prompt.model_name.ilike(f'%{search_query}%'))
        )
        
    if feed_type == 'trending':
        # High performance algorithmic read metrics fallback optimization order
        posts = query.all()
        posts.sort(key=lambda p: (p.likes.count() * 5) / ((os.time() - p.created_at.timestamp())/3600 + 2)**1.8, reverse=True)
    else:
        posts = query.order_by(Post.created_at.desc()).all()
        
    output = []
    for p in posts:
        output.append({
            'id': p.id,
            'title': p.title,
            'imageUrl': p.image_url,
            'authorName': p.author.username,
            'modelName': p.prompt.model_name if p.prompt else 'Unknown',
            'prompt': p.prompt.raw_prompt if p.prompt else '',
            'negativePrompt': p.prompt.negative_prompt if p.prompt else '',
            'likesCount': p.likes.count(),
            'commentsCount': p.comments.count(),
            '_liked': current_user.is_authenticated and Like.query.filter_by(user_id=current_user.id, post_id=p.id).first() is not None
        })
    return jsonify(output)

# PRODUCTION IMAGE SUBMISSION & AI LAB CONTROLLERS
@app.route('/api/upload', methods=['POST'])
@login_required
def upload_artifact():
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': 'No asset package delivered.'}), 400
        
    file = request.files['image']
    title = request.form.get('title', 'Untitled Creation').strip()
    raw_prompt = request.form.get('prompt', '').strip()
    
    if file.filename == '' or not raw_prompt:
        return jsonify({'success': False, 'message': 'Validation specifications failure parameters.'}), 400
        
    filename = secure_filename(file.filename)
    unique_name = f"{current_user.id}_{int(os.time())}_{filename}"
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
    file.save(file_path)
    
    # Image pipeline physical sizing optimizations
    with Image.open(file_path) as img:
        img.thumbnail((1200, 1600))
        img.save(file_path, optimize=True, quality=85)
        
    web_url = f"/static/uploads/{unique_name}"
    
    post = Post(user_id=current_user.id, title=title, image_url=web_url)
    db.session.add(post)
    db.session.commit()
    
    prompt_record = Prompt(
        post_id=post.id,
        raw_prompt=raw_prompt,
        negative_prompt=request.form.get('negativePrompt', ''),
        model_name=request.form.get('modelName', 'Unknown'),
        sampler=request.form.get('sampler', ''),
        cfg_scale=float(request.form.get('cfgScale')) if request.form.get('cfgScale') else None,
        steps=int(request.form.get('steps')) if request.form.get('steps') else None,
        seed=int(request.form.get('seed')) if request.form.get('seed') else None
    )
    db.session.add(prompt_record)
    db.session.commit()
    
    return jsonify({'success': True, 'postId': post.id})

@app.route('/api/ai/optimize', methods=['POST'])
@login_required
def ai_optimize():
    data = request.get_json()
    raw = data.get('prompt', '').strip()
    if not raw:
        return jsonify({'error': 'Empty prompt'}), 400
    res = ai_nexus.optimize_prompt(raw)
    return jsonify(res)

@app.route('/api/ai/deconstruct', methods=['POST'])
@login_required
def ai_deconstruct():
    if 'image' not in request.files:
        return jsonify({'error': 'No asset payload'}), 400
    file = request.files['image']
    img_bytes = file.read()
    res = ai_nexus.deconstruct_image(img_bytes, file.content_type)
    return jsonify(res)

@app.route('/api/posts/<int:post_id>/like', methods=['POST'])
@login_required
def toggle_like(post_id):
    like = Like.query.filter_by(user_id=current_user.id, post_id=post_id).first()
    if like:
        db.session.delete(like)
        liked = False
    else:
        db.session.add(Like(user_id=current_user.id, post_id=post_id))
        liked = True
    db.session.commit()
    return jsonify({'success': True, 'liked': liked, 'count': Like.query.filter_by(post_id=post_id).count()})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)