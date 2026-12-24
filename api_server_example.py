"""
Flask API 服务器示例
用于接收和管理技能商店数据
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import hmac
import json
import os
from datetime import datetime

app = Flask(__name__)

SKILLS_FILE = os.environ.get('SKILL_STORE_FILE', 'skills_store.json')
# 从环境变量读取密钥；未配置时拒绝所有写操作，而非使用弱默认口令
API_KEY = os.environ.get('SKILL_STORE_API_KEY', '').strip()

# 仅在显式配置白名单时启用 CORS，避免对公网任意来源开放写接口
ALLOWED_ORIGINS = [o.strip() for o in os.environ.get('SKILL_STORE_ALLOWED_ORIGINS', '').split(',') if o.strip()]
if ALLOWED_ORIGINS:
    CORS(app, origins=ALLOWED_ORIGINS)


def verify_api_key():
    """使用恒定时间比较验证 API Key"""
    if not API_KEY:
        return False
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return False
    token = auth_header[7:].strip()
    return hmac.compare_digest(token, API_KEY)


def get_json_body():
    """安全读取 JSON 对象请求体，失败返回 None"""
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else None


def load_skills():
    """加载技能数据"""
    if os.path.exists(SKILLS_FILE):
        with open(SKILLS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'skills': [], 'total': 0, 'updated_at': None}


def save_skills(data):
    """保存技能数据"""
    data['updated_at'] = datetime.now().isoformat()
    with open(SKILLS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@app.route('/api/skills', methods=['GET'])
def get_skills():
    """获取所有技能"""
    data = load_skills()
    
    # 支持分页，并对参数做边界校验，避免 per_page=0 除零或负数切片
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    if page is None or page < 1 or per_page is None or per_page < 1:
        return jsonify({'error': 'page and per_page must be positive integers'}), 400
    per_page = min(per_page, 100)

    skills = data['skills']
    total = len(skills)

    start = (page - 1) * per_page
    end = start + per_page
    
    return jsonify({
        'skills': skills[start:end],
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page
    })


@app.route('/api/skills/batch', methods=['POST'])
def batch_import():
    """批量导入技能"""
    if not verify_api_key():
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = get_json_body()
    if data is None:
        return jsonify({'error': 'Invalid or missing JSON object'}), 400

    skills = data.get('skills', [])
    if not isinstance(skills, list) or not skills or not all(isinstance(s, dict) and s.get('name') for s in skills):
        return jsonify({'error': 'No valid skills provided'}), 400
    
    store = load_skills()
    store['skills'] = skills
    store['total'] = len(skills)
    save_skills(store)
    
    return jsonify({
        'success': True,
        'added': len(skills),
        'message': 'Skills imported successfully'
    })


@app.route('/api/skills/<path:skill_name>', methods=['GET'])
def get_skill(skill_name):
    """获取单个技能"""
    store = load_skills()
    
    for skill in store['skills']:
        if skill.get('name') == skill_name:
            return jsonify(skill)

    return jsonify({'error': 'Skill not found'}), 404


@app.route('/api/skills/<path:skill_name>', methods=['PUT'])
def update_skill(skill_name):
    """更新技能"""
    if not verify_api_key():
        return jsonify({'error': 'Unauthorized'}), 401
    
    skill_data = get_json_body()
    if skill_data is None:
        return jsonify({'error': 'Invalid or missing JSON object'}), 400
    skill_data['name'] = skill_name
    store = load_skills()

    # 查找并更新
    for i, skill in enumerate(store['skills']):
        if skill.get('name') == skill_name:
            store['skills'][i] = skill_data
            save_skills(store)
            return jsonify({'success': True, 'updated': True})

    # 不存在则添加
    store['skills'].append(skill_data)
    store['total'] = len(store['skills'])
    save_skills(store)
    return jsonify({'success': True, 'created': True}), 201


@app.route('/api/skills/<path:skill_name>', methods=['DELETE'])
def delete_skill(skill_name):
    """删除技能"""
    if not verify_api_key():
        return jsonify({'error': 'Unauthorized'}), 401
    
    store = load_skills()
    original_count = len(store['skills'])
    store['skills'] = [s for s in store['skills'] if s.get('name') != skill_name]
    
    if len(store['skills']) == original_count:
        return jsonify({'error': 'Skill not found'}), 404
    
    store['total'] = len(store['skills'])
    save_skills(store)
    return jsonify({'success': True, 'deleted': True})


@app.route('/api/skills/search', methods=['GET'])
def search_skills():
    """搜索技能"""
    query = request.args.get('q', '').lower()
    category = request.args.get('category', '')
    
    store = load_skills()
    skills = store['skills']
    
    # 过滤
    if query:
        skills = [s for s in skills if
                  query in str(s.get('name', '')).lower() or
                  query in str(s.get('description', '')).lower()]

    if category:
        skills = [s for s in skills if s.get('category') == category]
    
    return jsonify({
        'skills': skills,
        'total': len(skills)
    })


@app.route('/api/categories', methods=['GET'])
def get_categories():
    """获取所有分类"""
    store = load_skills()
    categories = {}
    
    for skill in store['skills']:
        cat = skill.get('category', 'Other')
        categories[cat] = categories.get(cat, 0) + 1
    
    return jsonify({
        'categories': [
            {'name': name, 'count': count}
            for name, count in sorted(categories.items(), key=lambda x: x[1], reverse=True)
        ]
    })


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """获取统计信息"""
    store = load_skills()
    
    categories = {}
    for skill in store['skills']:
        cat = skill.get('category', 'Other')
        categories[cat] = categories.get(cat, 0) + 1
    
    return jsonify({
        'total_skills': store['total'],
        'total_categories': len(categories),
        'last_updated': store.get('updated_at'),
        'top_categories': sorted(categories.items(), key=lambda x: x[1], reverse=True)[:10]
    })


@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })


if __name__ == '__main__':
    print("=" * 60)
    print("技能商店 API 服务器")
    print("=" * 60)
    print(f"API Key: {'已配置（来自 SKILL_STORE_API_KEY）' if API_KEY else '未配置（写接口将返回 401）'}")
    print("端点:")
    print("  GET    /api/skills          - 获取技能列表")
    print("  POST   /api/skills/batch    - 批量导入技能")
    print("  GET    /api/skills/<name>   - 获取单个技能")
    print("  PUT    /api/skills/<name>   - 更新技能")
    print("  DELETE /api/skills/<name>   - 删除技能")
    print("  GET    /api/skills/search   - 搜索技能")
    print("  GET    /api/categories      - 获取分类")
    print("  GET    /api/stats           - 获取统计")
    print("  GET    /health              - 健康检查")
    print("=" * 60)
    print()
    
    host = os.environ.get('SKILL_STORE_HOST', '127.0.0.1')
    port = int(os.environ.get('SKILL_STORE_PORT', '8000'))
    debug = os.environ.get('SKILL_STORE_DEBUG', 'false').strip().lower() in ('1', 'true', 'yes')
    app.run(host=host, port=port, debug=debug)
