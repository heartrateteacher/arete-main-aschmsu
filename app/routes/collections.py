from flask import Blueprint, render_template, redirect, request
from flask_login import login_required, current_user
from app.models.collections import get_user_collections, save_collection, get_collection, update_collection, delete_collection

coll_bp = Blueprint('coll', __name__)

@coll_bp.route('/my/collections')
@login_required
def my_collections():
    colls = get_user_collections(current_user.id)
    return render_template('my_collections.html', colls=colls)

@coll_bp.route('/my/collections/save', methods=['POST'])
@login_required
def save_coll_route():
    title = request.form.get('title')
    query = request.form.get('query')
    content = request.form.get('content')
    if title and content:
        collection_id = save_collection(current_user.id, title, query, content)
        return {"success": True, "collection_id": collection_id}
    return {"success": False, "message": "Пустой запрос"}, 400

@coll_bp.route('/my/collections/<int:coll_id>', methods=['GET', 'POST'])
@login_required
def view_collection(coll_id):
    coll = get_collection(coll_id)
    if not coll or coll['user_id'] != current_user.id:
        return "Нет доступа", 403
    if request.method == 'POST':
        new_title = request.form.get('title')
        new_content = request.form.get('content')
        update_collection(coll_id, new_title, new_content)
        coll = get_collection(coll_id)
    return render_template('view_collection.html', coll=coll)

@coll_bp.route('/my/collections/delete/<int:coll_id>')
@login_required
def delete_coll_route(coll_id):
    delete_collection(coll_id)
    return redirect('/my/collections')