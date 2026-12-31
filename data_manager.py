# -*- coding: utf-8 -*-
"""
数据存储和管理模块
"""

import os
import json
import tempfile
import logging
from typing import List, Dict, Optional
from datetime import datetime

from config import DATA_DIR, SKILLS_JSON_PATH, LAST_UPDATE_PATH


class DataManager:
    """数据管理类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._ensure_directories()
    
    def _ensure_directories(self):
        """确保必要的目录存在"""
        os.makedirs(DATA_DIR, exist_ok=True)
        self.logger.info(f"数据目录已准备: {DATA_DIR}")
    
    def _atomic_write(self, path: str, write_fn) -> bool:
        """原子写入：先写同目录临时文件并 fsync，成功后 os.replace 替换目标，避免中途中断截断原文件。"""
        directory = os.path.dirname(os.path.abspath(path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix='.tmp-', dir=directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                write_fn(f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, path)
            return True
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def save_skills(self, skills: List[Dict]) -> bool:
        """原子保存技能数据到 JSON 文件"""
        try:
            payload = {
                'skills': skills,
                'total': len(skills),
                'updated_at': datetime.now().isoformat()
            }
            if self._atomic_write(SKILLS_JSON_PATH, lambda f: json.dump(payload, f, ensure_ascii=False, indent=2)):
                self.logger.info(f"技能数据已保存到: {SKILLS_JSON_PATH}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"保存技能数据失败: {e}")
            return False

    def load_skills(self) -> Optional[List[Dict]]:
        """从 JSON 文件加载技能数据"""
        if not os.path.exists(SKILLS_JSON_PATH):
            self.logger.warning("技能数据文件不存在")
            return None

        try:
            with open(SKILLS_JSON_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, dict) or not isinstance(data.get('skills'), list):
                self.logger.error("技能数据格式无效：顶层应为对象且包含 skills 列表")
                return None

            skills = data['skills']
            self.logger.info(f"已加载 {len(skills)} 个技能")
            return skills
        except Exception as e:
            self.logger.error(f"加载技能数据失败: {e}")
            return None

    def save_update_time(self):
        """原子保存最后更新时间"""
        try:
            self._atomic_write(LAST_UPDATE_PATH, lambda f: f.write(datetime.now().isoformat()))
            self.logger.info("更新时间已记录")
        except Exception as e:
            self.logger.error(f"保存更新时间失败: {e}")
    
    def get_last_update_time(self) -> Optional[datetime]:
        """获取最后更新时间"""
        if not os.path.exists(LAST_UPDATE_PATH):
            return None
        
        try:
            with open(LAST_UPDATE_PATH, 'r', encoding='utf-8') as f:
                time_str = f.read().strip()
            return datetime.fromisoformat(time_str)
        except Exception as e:
            self.logger.error(f"读取更新时间失败: {e}")
            return None
    
    def compare_skills(self, old_skills: List[Dict], new_skills: List[Dict]) -> Dict:
        """比较新旧技能数据，返回变更统计"""
        old_dict = {s['name']: s for s in old_skills if isinstance(s, dict) and s.get('name')}
        new_dict = {s['name']: s for s in new_skills if isinstance(s, dict) and s.get('name')}
        old_names = set(old_dict)
        new_names = set(new_dict)

        added = new_names - old_names
        removed = old_names - new_names

        # 检查描述或链接变更（缺字段按空字符串处理，避免 KeyError）
        modified = []
        for name in old_names & new_names:
            old_s, new_s = old_dict[name], new_dict[name]
            if (old_s.get('description') != new_s.get('description') or
                old_s.get('link') != new_s.get('link')):
                modified.append(name)
        
        changes = {
            'added': list(added),
            'removed': list(removed),
            'modified': modified,
            'total_old': len(old_skills),
            'total_new': len(new_skills)
        }
        
        self.logger.info(f"变更统计: 新增 {len(added)}, 删除 {len(removed)}, 修改 {len(modified)}")
        return changes
    
    def export_to_csv(self, skills: List[Dict], output_path: str) -> bool:
        """导出技能数据为 CSV 格式"""
        try:
            import csv
            
            with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
                if not skills:
                    return False
                
                fieldnames = ['name', 'description', 'link', 'category', 'source']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                
                writer.writeheader()
                for skill in skills:
                    writer.writerow({k: skill.get(k, '') for k in fieldnames})
            
            self.logger.info(f"CSV 导出成功: {output_path}")
            return True
        except Exception as e:
            self.logger.error(f"CSV 导出失败: {e}")
            return False
