import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

# --- Configuration ---
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-this-secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'items.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB

db = SQLAlchemy(app)

# Ensure folders exist
os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, app.config['UPLOAD_FOLDER']), exist_ok=True)

# --- Model ---
class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    contact = db.Column(db.String(120))
    item_type = db.Column(db.String(10), nullable=False)
    image_filename = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# --- Helpers ---
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(file_storage):
    if file_storage and allowed_file(file_storage.filename):
        filename = secure_filename(file_storage.filename)
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S%f')
        name, ext = os.path.splitext(filename)
        unique_filename = f"{name}_{timestamp}{ext}"
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file_storage.save(save_path)
        return unique_filename
    return None

# --- Create DB ---
with app.app_context():
    db.create_all()

# --- Routes ---
@app.route('/')
def index():
    q = request.args.get('q', '').strip()
    filter_type = request.args.get('type', 'all')
    items = Item.query.order_by(Item.created_at.desc())
    if filter_type in ('lost', 'found'):
        items = items.filter_by(item_type=filter_type)
    if q:
        likeq = f"%{q}%"
        items = items.filter(db.or_(Item.title.ilike(likeq), Item.description.ilike(likeq)))
    items = items.all()
    return render_template('index.html', items=items, q=q, filter_type=filter_type)

@app.route('/post', methods=['GET', 'POST'])
def post_item():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        contact = request.form.get('contact', '').strip()
        item_type = request.form.get('item_type', 'lost')
        image = request.files.get('image')

        if not title:
            flash('Title is required.', 'danger')
            return redirect(url_for('post_item'))

        img_filename = save_image(image) if image else None

        item = Item(title=title, description=description, contact=contact,
                    item_type=item_type, image_filename=img_filename)
        db.session.add(item)
        db.session.commit()
        flash('Item posted successfully!', 'success')
        return redirect(url_for('index'))

    return render_template('post.html')

@app.route('/item/<int:item_id>')
def view_item(item_id):
    item = Item.query.get_or_404(item_id)
    return render_template('item.html', item=item)

if __name__ == '__main__':
    app.run(debug=True)

